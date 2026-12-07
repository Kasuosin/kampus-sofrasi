"""QR kodlu teslimat (dok. §8).

Token üretimi
- nonce: 128 bit rastgele (secrets.token_hex(16)), veritabanında saklanır.
- token = base64url(HMAC-SHA256(SECRET_KEY, "qr:v1:" + nonce))  → 256 bit, 43 karakter
- kısa kod = Crockford base32(HMAC-SHA256(SECRET_KEY, "manual:v1:" + nonce))[:8] → 40 bit
- Veritabanında yalnızca SHA-256(token) ve SHA-256(kısa kod) saklanır. SECRET_KEY bilinmeden
  nonce'tan token üretilemez; veritabanı sızıntısı tek başına sahte QR üretmeye yetmez.
- QR içeriği: "YD1." + token. Öğrenci numarası, e-posta veya başka kişisel veri İÇERMEZ.

Teslimat (verify_and_deliver)
- Kilit sırası HER YERDE aynıdır: önce konu satırı (rezervasyon veya askıda öğün talebi), sonra QR
  satırı. İptal ve süre aşımı işleri de bu sırayı izler; böylece kilitlenme (deadlock) oluşmaz.
- Askıda öğün ve indirimli rezervasyon AYNI doğrulama akışını ve AYNI görevli yanıtını kullanır.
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
    ClaimStatus,
    QrKind,
    QrToken,
    Reservation,
    ReservationStatus,
    SuspendedMeal,
    SuspendedMealClaim,
    SuspendedMealStatus,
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


def _new_qr(db: Session, **fields) -> None:
    """QR satırını ekler (commit etmez). Kısa kod çakışması son derece düşük olasılıklıdır;
    yine de birkaç kez yeniden denenir."""
    for _ in range(5):
        nonce = secrets.token_hex(16)
        qr = QrToken(
            nonce=nonce,
            token_hash=_sha256(derive_token(nonce)),
            manual_code_hash=_sha256(derive_manual_code(nonce)),
            **fields,
        )
        try:
            with db.begin_nested():
                db.add(qr)
            return
        except IntegrityError:
            continue
    raise AppError(503, "qr_unavailable", "QR kod oluşturulamadı. Lütfen tekrar deneyin.")


def create_for_reservation(db: Session, reservation: Reservation, cafeteria_id: uuid.UUID) -> None:
    """Rezervasyonla AYNI transaction içinde QR oluşturur (commit etmez)."""
    _new_qr(
        db,
        kind=QrKind.RESERVATION,
        reservation_id=reservation.id,
        cafeteria_id=cafeteria_id,
        expires_at=reservation.expires_at,
    )


def create_for_claim(db: Session, claim: SuspendedMealClaim) -> None:
    """Askıda öğün talebiyle AYNI transaction içinde QR oluşturur (commit etmez)."""
    _new_qr(
        db,
        kind=QrKind.SUSPENDED_MEAL,
        claim_id=claim.id,
        cafeteria_id=claim.cafeteria_id,
        expires_at=claim.expires_at,
    )


def _revoke(db: Session, column, ids: list[uuid.UUID], now: datetime) -> None:
    if not ids:
        return
    db.execute(
        update(QrToken)
        .where(column.in_(ids), QrToken.used_at.is_(None), QrToken.revoked_at.is_(None))
        .values(revoked_at=now)
        .execution_options(synchronize_session=False)
    )


def revoke_for_reservations(db: Session, reservation_ids: list[uuid.UUID], now: datetime) -> None:
    """İptal/süre aşımında QR'ları geçersiz kılar (commit etmez)."""
    _revoke(db, QrToken.reservation_id, reservation_ids, now)


def revoke_for_claims(db: Session, claim_ids: list[uuid.UUID], now: datetime) -> None:
    _revoke(db, QrToken.claim_id, claim_ids, now)


# ------------------------------------------------------------------ öğrenci


@dataclass
class QrView:
    payload: str
    manual_code: str


def _view(qr: QrToken) -> QrView:
    return QrView(
        payload=QR_PREFIX + derive_token(qr.nonce),
        manual_code=format_manual_code(derive_manual_code(qr.nonce)),
    )


def for_student(
    db: Session, student: User, reservation_id: uuid.UUID
) -> tuple[Reservation, QrView]:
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
    return reservation, _view(qr)


def for_student_claim(
    db: Session, student: User, claim_id: uuid.UUID
) -> tuple[SuspendedMealClaim, QrView]:
    now = clock.utcnow()
    item = db.get(SuspendedMealClaim, claim_id)
    if item is None or item.student_id != student.id:
        raise AppError(404, "claim_not_found", "Kayıt bulunamadı.")
    if item.status == ClaimStatus.USED:
        raise AppError(410, "already_picked_up", "Öğün teslim alındı; QR artık kullanılamaz.")
    if item.status == ClaimStatus.CANCELLED:
        raise AppError(410, "reservation_cancelled", "Öğün kodu iptal edildi; QR geçersiz.")
    if item.status == ClaimStatus.EXPIRED or item.expires_at <= now:
        raise AppError(
            410, "qr_expired", "Öğün kodunun süresi doldu; QR geçersiz. Öğün havuza geri döndü."
        )
    qr = db.scalar(select(QrToken).where(QrToken.claim_id == item.id))
    return item, _view(qr)


# ------------------------------------------------------------------ görevli


@dataclass
class Delivery:
    """Görevliye dönen teslimat sonucu. Teslimat TÜRÜ (indirimli / askıda öğün), yemek adı ve fiyat
    BİLEREK yoktur: görevli, öğrencinin destek alıp almadığını ayırt edememelidir (dok. §9.4)."""

    delivery_id: uuid.UUID
    delivered_at: datetime


# Durumlar iki tür için ortak bir dile çevrilir; görevliye giden mesajlar tür bilgisi taşımaz
_ACTIVE, _USED, _CANCELLED, _EXPIRED = "ACTIVE", "USED", "CANCELLED", "EXPIRED"
_RES_STATE = {
    ReservationStatus.RESERVED: _ACTIVE,
    ReservationStatus.PICKED_UP: _USED,
    ReservationStatus.CANCELLED: _CANCELLED,
    ReservationStatus.EXPIRED: _EXPIRED,
}
_CLAIM_STATE = {
    ClaimStatus.CLAIMED: _ACTIVE,
    ClaimStatus.USED: _USED,
    ClaimStatus.CANCELLED: _CANCELLED,
    ClaimStatus.EXPIRED: _EXPIRED,
}


def _fail(
    db: Session,
    staff: User,
    cafeteria_id: uuid.UUID,
    reason: str,
    error: AppError,
    ip: str | None,
    qr_id: uuid.UUID | None = None,
) -> AppError:
    """Başarısız denemeyi kaydeder (token/kod LOGLANMAZ) ve hatayı döndürür."""
    db.rollback()
    audit.record(
        db,
        "QR_VERIFY_FAILED",
        actor_id=staff.id,
        entity_type="qr_token" if qr_id else "cafeteria",
        entity_id=qr_id or cafeteria_id,
        details={"reason": reason, "cafeteria_id": str(cafeteria_id)},
        ip_address=ip,
    )
    db.commit()
    return error


def _flag_suspicious_scanning(db: Session, staff: User, cafeteria_id: uuid.UUID, ip: str | None):
    """Hatalı okutma sınırına ulaşan görevliyi şüpheli işlem olarak bir kez kaydeder."""
    already = db.scalar(
        select(func.count()).where(
            AuditLog.action == "SUSPICIOUS_QR_SCANNING",
            AuditLog.actor_id == staff.id,
            AuditLog.created_at > func.now() - FAILED_WINDOW,
        )
    )
    if not already:
        audit.record(
            db,
            "SUSPICIOUS_QR_SCANNING",
            actor_id=staff.id,
            entity_type="cafeteria",
            entity_id=cafeteria_id,
            details={"failed_attempts_window_minutes": int(FAILED_WINDOW.total_seconds() // 60)},
            ip_address=ip,
        )
        db.commit()


def verify_and_deliver(
    db: Session, staff: User, cafeteria_id: uuid.UUID, raw_code: str, ip: str | None
) -> Delivery:
    """Tek doğrulama akışı: hem indirimli rezervasyon hem askıda öğün QR'ları için.

    Kilit sırası: önce konu satırı (rezervasyon veya talep), sonra QR, sonra (askıda öğünde) birim.
    """
    now = clock.utcnow()

    if cafeteria_id not in cafeteria_service.assigned_cafeteria_ids(db, staff.id):
        raise AppError(403, "not_assigned", "Bu yemekhanede teslimat yapma yetkiniz yok.")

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
        _flag_suspicious_scanning(db, staff, cafeteria_id, ip)
        raise AppError(
            429,
            "too_many_failed_scans",
            "Çok fazla geçersiz okutma yapıldı. Lütfen birkaç dakika sonra tekrar deneyin.",
        )

    method, value = normalize_input(raw_code)
    lookup = select(QrToken.id, QrToken.reservation_id, QrToken.claim_id)
    if method == "token":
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
    if found is None:
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "unknown_code",
            AppError(404, "qr_invalid", "Geçersiz QR kod."),
            ip,
        )

    # 1) konu satırı kilidi
    if found.reservation_id is not None:
        subject = db.scalar(
            select(Reservation)
            .where(Reservation.id == found.reservation_id)
            .with_for_update(of=Reservation)
        )
        state = _RES_STATE[subject.status]
        used_at = subject.picked_up_at
    else:
        subject = db.scalar(
            select(SuspendedMealClaim)
            .where(SuspendedMealClaim.id == found.claim_id)
            .with_for_update(of=SuspendedMealClaim)
        )
        state = _CLAIM_STATE[subject.status]
        used_at = subject.used_at
    # 2) QR kilidi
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
            qr.id,
        )
    if qr.used_at is not None or state == _USED:
        when = (qr.used_at or used_at).astimezone(clock.TR_TZ).strftime("%H:%M")
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "already_used",
            AppError(409, "qr_already_used", f"Bu QR daha önce kullanıldı (teslim saati {when})."),
            ip,
            qr.id,
        )
    if state == _CANCELLED:
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "cancelled",
            AppError(410, "reservation_cancelled", "Bu teslimat kodu iptal edilmiş; QR geçersiz."),
            ip,
            qr.id,
        )
    if state == _EXPIRED or subject.expires_at <= now:
        if state == _ACTIVE:
            # Zamanlayıcı henüz işlemediyse süre aşımı burada uygulanır (porsiyon/öğün iadesi)
            if found.reservation_id is not None:
                from app.services.reservations import expire_due

                expire_due(db, now, student_id=subject.student_id)
            else:
                from app.services.support import expire_due_claims

                expire_due_claims(db, now, student_id=subject.student_id)
            db.commit()
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "expired",
            AppError(410, "qr_expired", "Teslimat kodunun süresi dolmuş; QR geçersiz."),
            ip,
            qr.id,
        )
    if qr.revoked_at is not None:  # durum tutarlılığı için son güvence
        raise _fail(
            db,
            staff,
            cafeteria_id,
            "revoked",
            AppError(410, "qr_revoked", "QR kod geçersiz kılınmış."),
            ip,
            qr.id,
        )

    # Tüm kontroller başarılı → atomik teslimat
    if found.reservation_id is not None:
        subject.status = ReservationStatus.PICKED_UP
        subject.picked_up_at = now
        subject.picked_up_by = staff.id
        entity_type = "reservation"
    else:
        subject.status = ClaimStatus.USED
        subject.used_at = now
        subject.used_by = staff.id
        db.execute(
            update(SuspendedMeal)
            .where(
                SuspendedMeal.id == subject.suspended_meal_id,
                SuspendedMeal.status == SuspendedMealStatus.ALLOCATED,
            )
            .values(status=SuspendedMealStatus.USED, used_at=now)
            .execution_options(synchronize_session=False)
        )
        entity_type = "suspended_meal_claim"
    qr.used_at = now
    qr.used_by = staff.id
    # İşlem kaydı yalnızca yöneticiye açıktır; tür bilgisi raporlama için burada tutulur
    audit.record(
        db,
        "DELIVERY_COMPLETED",
        actor_id=staff.id,
        entity_type=entity_type,
        entity_id=subject.id,
        details={"cafeteria_id": str(cafeteria_id), "method": method},
        ip_address=ip,
    )
    db.commit()
    return Delivery(delivery_id=qr.id, delivered_at=now)


@dataclass
class DeliveryRow:
    delivery_id: uuid.UUID
    delivered_at: datetime
    delivered_by: str | None


def deliveries_today(db: Session, staff: User, cafeteria_id: uuid.UUID) -> list[DeliveryRow]:
    """Bugünün teslimatları. Tür, yemek, fiyat ve öğrenci kimliği İÇERMEZ."""
    if cafeteria_id not in cafeteria_service.assigned_cafeteria_ids(db, staff.id):
        raise AppError(403, "not_assigned", "Bu yemekhane için yetkiniz yok.")
    start, end = clock.istanbul_day_bounds(clock.utcnow())
    rows = db.execute(
        select(QrToken.id, QrToken.used_at, User.full_name)
        .outerjoin(User, User.id == QrToken.used_by)
        .where(
            QrToken.cafeteria_id == cafeteria_id, QrToken.used_at >= start, QrToken.used_at < end
        )
        .order_by(QrToken.used_at.desc())
    ).all()
    return [DeliveryRow(r[0], r[1], r[2]) for r in rows]
