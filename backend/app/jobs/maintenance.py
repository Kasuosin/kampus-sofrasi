"""Periyodik bakım işi: süresi dolan rezervasyonlar ve teslim süresi biten ilanlar.

Mükerrer çalışmaya karşı katmanlar:
- Süreçler arası: PostgreSQL advisory lock (pg_try_advisory_xact_lock). Birden fazla uvicorn
  süreci/sunucu aynı anda çalışırsa yalnızca biri işi yapar, diğerleri o turu atlar.
- Satır düzeyi: expire_due FOR UPDATE SKIP LOCKED + durum koşulu kullanır; aynı rezervasyon iki
  kez iade edilmez (advisory lock olmasa bile).
"""

import logging
from datetime import datetime

from sqlalchemy import func, select

from app.core import time as clock
from app.core.database import SessionLocal
from app.services import reservations, support

logger = logging.getLogger("app.jobs")

# Uygulamaya özgü sabit kilit anahtarı (64 bit tamsayı)
MAINTENANCE_LOCK_KEY = 7_420_026_001


def run_maintenance(now: datetime | None = None) -> dict:
    now = now or clock.utcnow()
    with SessionLocal() as db:
        acquired = db.scalar(select(func.pg_try_advisory_xact_lock(MAINTENANCE_LOCK_KEY)))
        if not acquired:
            db.rollback()
            return {
                "skipped": True,
                "expired": 0,
                "closed": 0,
                "claims_expired": 0,
                "approvals_expired": 0,
                "anonymized": 0,
            }
        expired = 0
        while True:  # büyük birikimlerde toplu (500'lük) işle
            n = reservations.expire_due(db, now)
            expired += n
            if n < 500:
                break
        closed = reservations.close_finished_listings(db, now)
        claims_expired = 0
        while True:  # askıda öğün kodları: süre dolunca öğün havuza döner
            n = support.expire_due_claims(db, now)
            claims_expired += n
            if n < 500:
                break
        approvals_expired = support.expire_approvals(db, now)
        anonymized = 0
        while True:  # KVKK: saklama süresi dolan başvuru gerekçeleri
            n = support.anonymize_statements(db, now)
            anonymized += n
            if n < 500:
                break
        db.commit()  # advisory xact lock da burada serbest kalır
    if expired or closed or claims_expired or approvals_expired or anonymized:
        logger.info(
            "Bakım: %d rezervasyon süresi doldu, %d ilan kapandı, %d askıda öğün kodu doldu, "
            "%d onayın süresi bitti, %d başvuru gerekçesi anonimleştirildi",
            expired,
            closed,
            claims_expired,
            approvals_expired,
            anonymized,
        )
    return {
        "skipped": False,
        "expired": expired,
        "closed": closed,
        "claims_expired": claims_expired,
        "approvals_expired": approvals_expired,
        "anonymized": anonymized,
    }
