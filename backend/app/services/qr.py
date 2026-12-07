"""QR kodlu teslimat (dok. §8).

Token üretimi
- nonce: 128 bit rastgele (secrets.token_hex(16)), veritabanında saklanır.
- token = base64url(HMAC-SHA256(SECRET_KEY, "qr:v1:" + nonce))  → 256 bit, 43 karakter
- kısa kod = Crockford base32(HMAC-SHA256(SECRET_KEY, "manual:v1:" + nonce))[:8] → 40 bit
- Veritabanında yalnızca SHA-256(token) ve SHA-256(kısa kod) saklanır. SECRET_KEY bilinmeden
  nonce'tan token üretilemez; veritabanı sızıntısı tek başına sahte QR üretmeye yetmez.
- QR içeriği: "YD1." + token. Öğrenci numarası, e-posta veya başka kişisel veri İÇERMEZ.

Teslimat (verify_and_deliver)
- Kilit sırası HER YERDE aynıdır: önce rezervasyon satırı, sonra QR satırı. İptal ve süre aşımı
  işleri de bu sırayı izler; böylece kilitlenme (deadlock) oluşmaz.
- Aynı QR'ı iki görevli aynı anda okutursa ikinci işlem ilkinin bitmesini bekler ve "daha önce
  kullanıldı" yanıtı alır.
"""

import base64
import hashlib
import hmac
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.config import get_settings
from app.core.errors import AppError
from app.models import (
    AuditLog,
    QrKind,
    QrToken,
    Reservation,
    ReservationStatus,
    User,
)
from app.services import audit
from app.services import cafeterias as cafeteria_service

QR_PREFIX = "YD1."
_CROCKFORD = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # I, L, O, U yok (karışmasın)
MAX_FAILED_VERIFICATIONS = 30
FAILED_WINDOW = timedelta(minutes=5)


def _hmac(label: str, nonce: str) -> bytes:
    key = get_settings().secret_key.encode()
    return hmac.new(key, f"{label}:{nonce}".encode(), hashlib.sha256).digest()


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def derive_token(nonce: str) -> str:
    return base64.urlsafe_b64encode(_hmac("qr:v1", nonce)).rstrip(b"=").decode()


def derive_manual_code(nonce: str) -> str:
    digest = int.from_bytes(_hmac("manual:v1", nonce)[:5], "big")  # 40 bit
    return "".join(_CROCKFORD[(digest >> (5 * i)) & 31] for i in reversed(range(8)))


def format_manual_code(code: str) -> str:
    return f"{code[:4]}-{code[4:]}"


def normalize_input(raw: str) -> tuple[str, str]:
    """Okutulan/girilen değeri ("token" | "manual", normalleştirilmiş değer) olarak döndürür."""
    value = raw.strip()
    if value.startswith(QR_PREFIX):
        return "token", value[len(QR_PREFIX) :]
    compact = value.replace("-", "").replace(" ", "").upper()
    # Crockford: kolay karışan harfleri düzelt
    compact = compact.translate(str.maketrans({"O": "0", "I": "1", "L": "1"}))
    if len(compact) == 8 and all(ch in _CROCKFORD for ch in compact):
        return "manual", compact
    return "token", value  # önekli olmayan ham token da kabul edilir


def create_for_reservation(db: Session, reservation: Reservation, cafeteria_id: uuid.UUID) -> None:
    """Rezervasyonla AYNI transaction içinde QR oluşturur (commit etmez)."""
    for _ in range(5):  # kısa kod çakışması son derece düşük olasılıklı; yine de yeniden denenir
        nonce = secrets.token_hex(16)
        qr = QrToken(
            kind=QrKind.RESERVATION,
            reservation_id=reservation.id,
            cafeteria_id=cafeteria_id,
            nonce=nonce,
            token_hash=_sha256(derive_token(nonce)),
            manual_code_hash=_sha256(derive_manual_code(nonce)),
            expires_at=reservation.expires_at,
        )
        try:
            with db.begin_nested():
                db.add(qr)
            return
        except IntegrityError:
            continue
    raise AppError(503, "qr_unavailable", "QR kod oluşturulamadı. Lütfen tekrar deneyin.")


def revoke_for_reservations(db: Session, reservation_ids: list[uuid.UUID], now: datetime) -> None:
    """İptal/süre aşımında QR'ları geçersiz kılar (commit etmez)."""
    if not reservation_ids:
        return
    db.execute(
        update(QrToken)
        .where(
            QrToken.reservation_id.in_(reservation_ids),
            QrToken.used_at.is_(None),
            QrToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
        .execution_options(synchronize_session=False)
    )


# ------------------------------------------------------------------ öğrenci


@dataclass
class QrView:
    reservation: Reservation
    payload: str
    manual_code: str


def for_student(db: Session, student: User, reservation_id: uuid.UUID) -> QrView:
    now = clock.utcnow()
    reservation = db.get(Reservation, reservation_id)
    if reservation is None or reservation.student_id != student.id:
        raise AppError(404, "reservation_not_found", "Rezervasyon bulunamadı.")
    if reservation.status == ReservationStatus.PICKED_UP:
        raise AppError(
            410, "already_picked_up", "Bu rezervasyon teslim alındı; QR artık kullanılamaz."
        )
    if reservation.status == ReservationStatus.CANCELLED:
        raise AppError(410, "reservation_cancelled", "Rezervasyon iptal edildi; QR geçersiz.")
    if reservation.status == ReservationStatus.EXPIRED or reservation.expires_at <= now:
        raise AppError(
            410,
            "qr_expired",
            "Rezervasyonun süresi doldu; QR geçersiz. Teslim alınmayan rezervasyonlar "
            "'teslim alınmadı' olarak kaydedilir.",
        )
    qr = db.scalar(select(QrToken).where(QrToken.reservation_id == reservation.id))
    if qr is None:
        # S3 öncesinde oluşturulmuş aktif rezervasyonlar için bir kez üretilir
        create_for_reservation(db, reservation, reservation.listing.cafeteria_id)
        db.commit()
        qr = db.scalar(select(QrToken).where(QrToken.reservation_id == reservation.id))
    return QrView(
        reservation=reservation,
        payload=QR_PREFIX + derive_token(qr.nonce),
        manual_code=format_manual_code(derive_manual_code(qr.nonce)),
    )


# ------------------------------------------------------------------ görevli


@dataclass
class Delivery:
    reservation: Reservation
    delivered_at: datetime


def _fail(
    db: Session,
    staff: User,
    cafeteria_id: uuid.UUID,
    reason: str,
    error: AppError,
    ip: str | None,
    reservation_id: uuid.UUID | None = None,
) -> AppError:
    """Başarısız denemeyi kaydeder (token/kod LOGLANMAZ) ve hatayı döndürür."""
    db.rollback()
    audit.record(
        db,
        "QR_VERIFY_FAILED",
        actor_id=staff.id,
        entity_type="reservation" if reservation_id else "cafeteria",
        entity_id=reservation_id or cafeteria_id,
        details={"reason": reason, "cafeteria_id": str(cafeteria_id)},
        ip_address=ip,
    )
    db.commit()
    return error


def verify_and_deliver(
    db: Session, staff: User, cafeteria_id: uuid.UUID, raw_code: str, ip: str | None
) -> Delivery:
    now = clock.utcnow()

    # Yetki: görevli bu yemekhaneye atanmış olmalı
    if cafeteria_id not in cafeteria_service.assigned_cafeteria_ids(db, staff.id):
        raise AppError(403, "not_assigned", "Bu yemekhanede teslimat yapma yetkiniz yok.")

    # Kaba kuvvet sınırı (görevli başına)
    recent_failures = db.scalar(
        select(func.count()).where(
            AuditLog.action == "QR_VERIFY_FAILED",
            AuditLog.actor_id == staff.id,
            # audit_logs.created_at veritabanı saatiyle yazılır →
            # yine veritabanı saatiyle karşılaştırılır
            AuditLog.created_at > func.now() - FAILED_WINDOW,
        )
    )
    if recent_failures >= MAX_FAILED_VERIFICATIONS:
        raise AppError(
            429,
            "too_many_failed_scans",
            "Çok fazla geçersiz okutma yapıldı. Lütfen birkaç dakika sonra tekrar deneyin.",
        )

    kind, value = normalize_input(raw_code)
    lookup = select(QrToken.id, QrToken.reservation_id)
    if kind == "token":
        lookup = lookup.where(QrToken.token_hash == _sha256(value))
    else:
        # Kısa kod: önce kullanılabilir olanı, yoksa en son oluşturulanı (kullanılmış/iptal) bul
        lookup = (
            lookup.where(QrToken.manual_code_hash == _sha256(value))
            .order_by(
                QrToken.used_at.is_(None).desc(),
                QrToken.revoked_at.is_(None).desc(),
                QrToken.created_at.desc(),
            )
            .limit(1)
        )
    found = db.execute(lookup).first()
    if found is None or found.reservation_id is None:
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "unknown_code",
            AppError(404, "qr_invalid", "Geçersiz QR kod."),
            ip,
        )

    # Kilit sırası: önce rezervasyon, sonra QR
    reservation = db.scalar(
        select(Reservation)
        .where(Reservation.id == found.reservation_id)
        .with_for_update(of=Reservation)
    )
    qr = db.scalar(select(QrToken).where(QrToken.id == found.id).with_for_update())

    if qr.cafeteria_id != cafeteria_id:
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "wrong_cafeteria",
            AppError(
                409,
                "wrong_cafeteria",
                "Bu QR başka bir yemekhaneye ait. Öğrenciyi doğru yemekhaneye yönlendirin.",
            ),
            ip,
            reservation.id,
        )
    if qr.used_at is not None or reservation.status == ReservationStatus.PICKED_UP:
        local = clock.TR_TZ
        when = (qr.used_at or reservation.picked_up_at).astimezone(local).strftime("%H:%M")
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "already_used",
            AppError(409, "qr_already_used", f"Bu QR daha önce kullanıldı (teslim saati {when})."),
            ip,
            reservation.id,
        )
    if reservation.status == ReservationStatus.CANCELLED:
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "cancelled",
            AppError(410, "reservation_cancelled", "Rezervasyon iptal edilmiş; QR geçersiz."),
            ip,
            reservation.id,
        )
    if reservation.status == ReservationStatus.EXPIRED or reservation.expires_at <= now:
        if reservation.status == ReservationStatus.RESERVED:
            # Zamanlayıcı henüz işlemediyse süre aşımı burada uygulanır
            from app.services.reservations import expire_due

            expire_due(db, now, student_id=reservation.student_id)
            db.commit()
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "expired",
            AppError(410, "qr_expired", "Rezervasyonun süresi dolmuş; QR geçersiz."),
            ip,
            reservation.id,
        )
    if qr.revoked_at is not None:  # durum tutarlılığı için son güvence
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "revoked",
            AppError(410, "qr_revoked", "QR kod geçersiz kılınmış."),
            ip,
            reservation.id,
        )

    # Tüm kontroller başarılı → atomik teslimat
    reservation.status = ReservationStatus.PICKED_UP
    reservation.picked_up_at = now
    reservation.picked_up_by = staff.id
    qr.used_at = now
    qr.used_by = staff.id
    audit.record(
        db,
        "DELIVERY_COMPLETED",
        actor_id=staff.id,
        entity_type="reservation",
        entity_id=reservation.id,
        details={"cafeteria_id": str(cafeteria_id), "method": kind},
        ip_address=ip,
    )
    db.commit()
    db.refresh(reservation)
    return Delivery(reservation=reservation, delivered_at=now)


def deliveries_today(db: Session, staff: User, cafeteria_id: uuid.UUID) -> list[Reservation]:
    if cafeteria_id not in cafeteria_service.assigned_cafeteria_ids(db, staff.id):
        raise AppError(403, "not_assigned", "Bu yemekhane için yetkiniz yok.")
    start, end = clock.istanbul_day_bounds(clock.utcnow())
    return list(
        db.scalars(
            select(Reservation)
            .join(QrToken, QrToken.reservation_id == Reservation.id)
            .where(
                QrToken.cafeteria_id == cafeteria_id,
                Reservation.status == ReservationStatus.PICKED_UP,
                Reservation.picked_up_at >= start,
                Reservation.picked_up_at < end,
            )
            .order_by(Reservation.picked_up_at.desc())
        ).all()
    )
