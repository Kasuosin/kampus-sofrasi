"""Askıda Öğün: başvuru, havuz (sponsor/bağış), servis saatleri ve öğün talebi (dok. §9).

Hak ve öğün ayrımı (iade kuralları):
- Onay öğrenciye öğün AYIRMAZ; yalnızca geçerlilik tarihine kadar talep etme HAKKI verir.
- Öğün, öğrenci servis saatinde talep ettiği an havuzdan bir birim ayrılarak (ALLOCATED)
  tahsis edilir.
- QR süresi dolarsa (EXPIRED) veya öğrenci iptal ederse (CANCELLED) birim havuza döner
  (AVAILABLE).
  Bu durum no-show SAYILMAZ.
- Onayın süresi dolduğunda (EXPIRED) iade edilecek öğün yoktur; öğünler ortak havuzdadır.
- Havuzda AVAILABLE birim yoksa talep reddedilir: olmayan öğün dağıtılamaz.

Eşzamanlılık:
- Birim seçimi FOR UPDATE SKIP LOCKED: aynı birimi iki öğrenci alamaz; ayrıca kısmi unique index
  (bir birim tek aktif/kullanılmış talebe bağlı) veritabanı güvencesidir.
- Aynı öğrencinin eşzamanlı istekleri users satırı kilidiyle sıraya girer
  (limitler yarışa açık değil).
- Kilit sırası: talep → QR → birim (teslimat, iptal ve süre aşımı aynı sırayı izler).
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.errors import AppError
from app.models import (
    Cafeteria,
    CafeteriaServiceWindow,
    ClaimStatus,
    Sponsor,
    SponsorType,
    StudentRegistry,
    SupportApplication,
    SupportApplicationStatus,
    SuspendedMeal,
    SuspendedMealClaim,
    SuspendedMealDonation,
    SuspendedMealStatus,
    User,
)
from app.services import audit
from app.services import qr as qr_service
from app.services import settings as settings_service

ACTIVE_APPLICATION = (SupportApplicationStatus.PENDING, SupportApplicationStatus.APPROVED)
MAX_WINDOWS = 6


# =============================================================================== başvurular


def expire_approvals(db: Session, now: datetime, student_id: uuid.UUID | None = None) -> int:
    """Geçerlilik tarihi geçen onayları EXPIRED yapar (commit etmez).

    student_id verilirse yalnızca o öğrencinin kayıtları; toplu işlemi zamanlayıcı yapar.
    """
    today = clock.istanbul_today(now)
    conditions = [
        SupportApplication.status == SupportApplicationStatus.APPROVED,
        SupportApplication.valid_until < today,
    ]
    if student_id is not None:
        conditions.append(SupportApplication.student_id == student_id)
    result = db.execute(
        update(SupportApplication)
        .where(*conditions)
        .values(status=SupportApplicationStatus.EXPIRED, expired_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount or 0


def active_approval(db: Session, student_id: uuid.UUID, now: datetime) -> SupportApplication | None:
    return db.scalar(
        select(SupportApplication).where(
            SupportApplication.student_id == student_id,
            SupportApplication.status == SupportApplicationStatus.APPROVED,
            SupportApplication.valid_until >= clock.istanbul_today(now),
        )
    )


def submit_application(
    db: Session, student: User, statement: str | None, ip: str | None
) -> SupportApplication:
    now = clock.utcnow()
    db.execute(select(User.id).where(User.id == student.id).with_for_update())
    expire_approvals(db, now, student_id=student.id)
    existing = db.scalar(
        select(SupportApplication.status).where(
            SupportApplication.student_id == student.id,
            SupportApplication.status.in_(ACTIVE_APPLICATION),
        )
    )
    if existing is not None:
        db.rollback()
        msg = (
            "Değerlendirme bekleyen bir başvurunuz zaten var."
            if existing == SupportApplicationStatus.PENDING
            else "Geçerli bir Askıda Öğün hakkınız zaten var."
        )
        raise AppError(409, "active_application_exists", msg)
    app = SupportApplication(
        student_id=student.id,
        status=SupportApplicationStatus.PENDING,
        statement=statement or None,
        submitted_at=now,
    )
    db.add(app)
    try:
        db.flush()
    except IntegrityError as exc:  # eşzamanlı ikinci başvuru (kısmi unique index)
        db.rollback()
        raise AppError(409, "active_application_exists", "Aktif bir başvurunuz zaten var.") from exc
    # Gerekçe metni işlem kaydına YAZILMAZ
    audit.record(
        db,
        "SUPPORT_APPLICATION_SUBMITTED",
        actor_id=student.id,
        entity_type="support_application",
        entity_id=app.id,
        ip_address=ip,
    )
    db.commit()
    return app


def applications_of(db: Session, student: User) -> list[SupportApplication]:
    return list(
        db.scalars(
            select(SupportApplication)
            .where(SupportApplication.student_id == student.id)
            .order_by(SupportApplication.submitted_at.desc())
        ).all()
    )


@dataclass
class ApplicationRow:
    application: SupportApplication
    student_no: str
    student_name: str


def admin_list_applications(
    db: Session, status: SupportApplicationStatus | None, limit: int = 50, offset: int = 0
) -> list[ApplicationRow]:
    stmt = (
        select(SupportApplication, StudentRegistry.student_no, StudentRegistry.full_name)
        .join(User, User.id == SupportApplication.student_id)
        .join(StudentRegistry, StudentRegistry.id == User.registry_id)
        .order_by(SupportApplication.submitted_at.desc(), SupportApplication.id)
        .limit(limit)
        .offset(offset)
    )
    if status is not None:
        stmt = stmt.where(SupportApplication.status == status)
    return [ApplicationRow(a, no, name) for a, no, name in db.execute(stmt).all()]


def admin_get_application(
    db: Session, admin: User, application_id: uuid.UUID, ip: str | None, log_view: bool = True
) -> ApplicationRow:
    row = db.execute(
        select(SupportApplication, StudentRegistry.student_no, StudentRegistry.full_name)
        .join(User, User.id == SupportApplication.student_id)
        .join(StudentRegistry, StudentRegistry.id == User.registry_id)
        .where(SupportApplication.id == application_id)
    ).first()
    if row is None:
        raise AppError(404, "application_not_found", "Başvuru bulunamadı.")
    if not log_view:
        return ApplicationRow(row[0], row[1], row[2])
    # Hassas gerekçenin görüntülenmesi kayıt altına alınır (kimin ne zaman baktığı)
    audit.record(
        db,
        "SUPPORT_APPLICATION_VIEWED",
        actor_id=admin.id,
        entity_type="support_application",
        entity_id=application_id,
        ip_address=ip,
    )
    db.commit()
    return ApplicationRow(row[0], row[1], row[2])


def _pending_for_update(db: Session, application_id: uuid.UUID) -> SupportApplication:
    app = db.scalar(
        select(SupportApplication).where(SupportApplication.id == application_id).with_for_update()
    )
    if app is None:
        db.rollback()
        raise AppError(404, "application_not_found", "Başvuru bulunamadı.")
    if app.status != SupportApplicationStatus.PENDING:
        db.rollback()
        raise AppError(409, "application_already_decided", "Bu başvuru zaten sonuçlandırılmış.")
    return app


def approve(
    db: Session,
    admin: User,
    application_id: uuid.UUID,
    valid_until: date | None,
    note: str | None,
    ip: str | None,
) -> SupportApplication:
    now = clock.utcnow()
    app = _pending_for_update(db, application_id)
    until = valid_until or settings_service.get_date(db, "academic_term_end")
    if until < clock.istanbul_today(now):
        db.rollback()
        raise AppError(422, "invalid_valid_until", "Geçerlilik bitiş tarihi geçmiş olamaz.")
    app.status = SupportApplicationStatus.APPROVED
    app.valid_until = until
    app.decided_by = admin.id
    app.decided_at = now
    app.decision_note = note or None
    audit.record(
        db,
        "SUPPORT_APPLICATION_APPROVED",
        actor_id=admin.id,
        entity_type="support_application",
        entity_id=app.id,
        details={"valid_until": until.isoformat()},
        ip_address=ip,
    )
    db.commit()
    return app


def reject(
    db: Session, admin: User, application_id: uuid.UUID, note: str | None, ip: str | None
) -> SupportApplication:
    now = clock.utcnow()
    app = _pending_for_update(db, application_id)
    app.status = SupportApplicationStatus.REJECTED
    app.decided_by = admin.id
    app.decided_at = now
    app.decision_note = note or None
    audit.record(
        db,
        "SUPPORT_APPLICATION_REJECTED",
        actor_id=admin.id,
        entity_type="support_application",
        entity_id=app.id,
        ip_address=ip,
    )
    db.commit()
    return app


def anonymize_statements(db: Session, now: datetime, batch: int = 500) -> int:
    """KVKK: saklama süresi dolan başvuruların gerekçe ve karar notunu siler (commit etmez).

    - Süre, kararın (veya onay süresinin dolmasının) üzerinden `statement_retention_days` gündür.
    - Beklemedeki ve halen geçerli onaylara dokunulmaz.
    - Durum, tarihler ve öğrenci bağlantısı korunur: istatistikler değişmez.
    - İdempotent: anonymized_at dolu kayıtlar seçilmez; FOR UPDATE SKIP LOCKED ile eşzamanlı iki
      çalıştırma aynı kaydı işlemez.
    """
    days = int(settings_service.get(db, "statement_retention_days"))
    cutoff = now - timedelta(days=days)
    ids = db.scalars(
        select(SupportApplication.id)
        .where(
            SupportApplication.anonymized_at.is_(None),
            SupportApplication.status.in_(
                [SupportApplicationStatus.REJECTED, SupportApplicationStatus.EXPIRED]
            ),
            func.coalesce(SupportApplication.expired_at, SupportApplication.decided_at) < cutoff,
        )
        .limit(batch)
        .with_for_update(skip_locked=True)
    ).all()
    if not ids:
        return 0
    db.execute(
        update(SupportApplication)
        .where(SupportApplication.id.in_(ids), SupportApplication.anonymized_at.is_(None))
        .values(statement=None, decision_note=None, anonymized_at=now)
        .execution_options(synchronize_session=False)
    )
    # Tek toplu kayıt; içerik veya kimlik YAZILMAZ
    audit.record(
        db,
        "SUPPORT_APPLICATIONS_ANONYMIZED",
        entity_type="support_application",
        details={"count": len(ids), "retention_days": days},
    )
    return len(ids)


# =============================================================================== havuz


def list_sponsors(db: Session) -> list[Sponsor]:
    return list(db.scalars(select(Sponsor).order_by(Sponsor.name)).all())


def create_sponsor(
    db: Session,
    admin: User,
    name: str,
    type_: SponsorType,
    is_anonymous: bool,
    contact_note: str | None,
    ip: str | None,
) -> Sponsor:
    sponsor = Sponsor(
        name=name, type=type_, is_anonymous=is_anonymous, contact_note=contact_note or None
    )
    db.add(sponsor)
    db.flush()
    audit.record(
        db,
        "SPONSOR_CREATED",
        actor_id=admin.id,
        entity_type="sponsor",
        entity_id=sponsor.id,
        ip_address=ip,
    )
    db.commit()
    return sponsor


def update_sponsor(
    db: Session, admin: User, sponsor_id: uuid.UUID, changes: dict, ip: str | None
) -> Sponsor:
    sponsor = db.get(Sponsor, sponsor_id)
    if sponsor is None:
        raise AppError(404, "sponsor_not_found", "Sponsor bulunamadı.")
    for field, value in changes.items():
        setattr(sponsor, field, value)
    audit.record(
        db,
        "SPONSOR_UPDATED",
        actor_id=admin.id,
        entity_type="sponsor",
        entity_id=sponsor.id,
        details={"fields": sorted(changes)},
        ip_address=ip,
    )
    db.commit()
    return sponsor


def record_donation(
    db: Session,
    admin: User,
    sponsor_id: uuid.UUID | None,
    meal_count: int,
    amount_tl: Decimal | None,
    note: str | None,
    donated_on: date | None,
    ip: str | None,
) -> SuspendedMealDonation:
    """Bağışı kaydeder ve havuza meal_count adet öğün birimi ekler (tek transaction)."""
    if sponsor_id is not None and db.get(Sponsor, sponsor_id) is None:
        raise AppError(404, "sponsor_not_found", "Sponsor bulunamadı.")
    donation = SuspendedMealDonation(
        sponsor_id=sponsor_id,
        meal_count=meal_count,
        amount_tl=amount_tl,
        note=note or None,
        donated_on=donated_on or clock.istanbul_today(),
        recorded_by=admin.id,
    )
    db.add(donation)
    db.flush()
    db.execute(
        insert(SuspendedMeal),
        [{"id": uuid.uuid4(), "donation_id": donation.id} for _ in range(meal_count)],
    )
    audit.record(
        db,
        "DONATION_RECORDED",
        actor_id=admin.id,
        entity_type="donation",
        entity_id=donation.id,
        details={
            "meal_count": meal_count,
            "amount_tl": str(amount_tl) if amount_tl is not None else None,
            "sponsor_id": str(sponsor_id) if sponsor_id else None,
        },
        ip_address=ip,
    )
    db.commit()
    return donation


def list_donations(db: Session, limit: int = 50, offset: int = 0) -> list[SuspendedMealDonation]:
    return list(
        db.scalars(
            select(SuspendedMealDonation)
            .order_by(
                SuspendedMealDonation.donated_on.desc(),
                SuspendedMealDonation.created_at.desc(),
                SuspendedMealDonation.id,
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )


def pool_counts(db: Session) -> dict[str, int]:
    counts = dict(
        db.execute(select(SuspendedMeal.status, func.count()).group_by(SuspendedMeal.status)).all()
    )
    return {s.value: counts.get(s, 0) for s in SuspendedMealStatus}


# =============================================================================== servis saatleri


def set_service_windows(
    db: Session,
    admin: User,
    cafeteria_id: uuid.UUID,
    windows: Sequence[tuple[str | None, time, time]],
    ip: str | None,
) -> Cafeteria:
    cafeteria = db.get(Cafeteria, cafeteria_id)
    if cafeteria is None:
        raise AppError(404, "cafeteria_not_found", "Yemekhane bulunamadı.")
    if len(windows) > MAX_WINDOWS:
        raise AppError(422, "too_many_windows", f"En fazla {MAX_WINDOWS} servis aralığı olabilir.")
    ordered = sorted(windows, key=lambda w: w[1])
    for _label, start, end in ordered:
        if end <= start:
            raise AppError(422, "invalid_window", "Servis bitişi başlangıçtan sonra olmalıdır.")
    for (_, _, prev_end), (_, next_start, _) in zip(ordered, ordered[1:], strict=False):
        if next_start < prev_end:
            raise AppError(422, "overlapping_windows", "Servis aralıkları çakışamaz.")
    cafeteria.service_windows.clear()
    db.flush()
    for label, start, end in ordered:
        cafeteria.service_windows.append(
            CafeteriaServiceWindow(label=label or None, start_time=start, end_time=end)
        )
    audit.record(
        db,
        "SERVICE_WINDOWS_UPDATED",
        actor_id=admin.id,
        entity_type="cafeteria",
        entity_id=cafeteria.id,
        details={"windows": [f"{s:%H:%M}-{e:%H:%M}" for _, s, e in ordered]},
        ip_address=ip,
    )
    db.commit()
    db.refresh(cafeteria)
    return cafeteria


def current_window(cafeteria: Cafeteria, now: datetime) -> tuple[datetime, datetime] | None:
    """Şu an içinde bulunulan servis aralığı (UTC başlangıç, UTC bitiş) veya None."""
    local = now.astimezone(clock.TR_TZ)
    for w in cafeteria.service_windows:
        if w.start_time <= local.time() < w.end_time:
            return (
                clock.istanbul_local_to_utc(local.date(), w.start_time),
                clock.istanbul_local_to_utc(local.date(), w.end_time),
            )
    return None


def windows_text(cafeteria: Cafeteria) -> str:
    return ", ".join(f"{w.start_time:%H:%M}–{w.end_time:%H:%M}" for w in cafeteria.service_windows)


# =============================================================================== talepler


def _today_claim_count(db: Session, student_id: uuid.UUID, now: datetime) -> int:
    start, end = clock.istanbul_day_bounds(now)
    # Yalnızca aktif ve teslim edilen talepler sayılır; süresi dolan/iptal edilen sayılmaz
    return db.scalar(
        select(func.count()).where(
            SuspendedMealClaim.student_id == student_id,
            SuspendedMealClaim.claimed_at >= start,
            SuspendedMealClaim.claimed_at < end,
            SuspendedMealClaim.status.in_([ClaimStatus.CLAIMED, ClaimStatus.USED]),
        )
    )


def expire_due_claims(
    db: Session, now: datetime, student_id: uuid.UUID | None = None, batch: int = 500
) -> int:
    """Süresi dolan talepleri EXPIRED yapar, öğünleri havuza iade eder (commit etmez)."""
    stmt = (
        select(SuspendedMealClaim.id, SuspendedMealClaim.suspended_meal_id)
        .where(
            SuspendedMealClaim.status == ClaimStatus.CLAIMED, SuspendedMealClaim.expires_at <= now
        )
        .order_by(SuspendedMealClaim.expires_at)
        .limit(batch)
        .with_for_update(skip_locked=True)
    )
    if student_id is not None:
        stmt = stmt.where(SuspendedMealClaim.student_id == student_id)
    rows = db.execute(stmt).all()
    if not rows:
        return 0
    ids = [r.id for r in rows]
    db.execute(
        update(SuspendedMealClaim)
        .where(SuspendedMealClaim.id.in_(ids), SuspendedMealClaim.status == ClaimStatus.CLAIMED)
        .values(status=ClaimStatus.EXPIRED)
        .execution_options(synchronize_session=False)
    )
    qr_service.revoke_for_claims(db, ids, now)
    _return_units(db, [r.suspended_meal_id for r in rows])
    for cid in ids:
        audit.record(
            db, "SUSPENDED_MEAL_CLAIM_EXPIRED", entity_type="suspended_meal_claim", entity_id=cid
        )
    return len(rows)


def _return_units(db: Session, unit_ids: list[uuid.UUID]) -> None:
    db.execute(
        update(SuspendedMeal)
        .where(
            SuspendedMeal.id.in_(unit_ids), SuspendedMeal.status == SuspendedMealStatus.ALLOCATED
        )
        .values(status=SuspendedMealStatus.AVAILABLE)
        .execution_options(synchronize_session=False)
    )


def claim(
    db: Session, student: User, cafeteria_id: uuid.UUID, ip: str | None
) -> SuspendedMealClaim:
    now = clock.utcnow()
    rules = settings_service.get_all(db)
    db.execute(select(User.id).where(User.id == student.id).with_for_update())
    expire_due_claims(db, now, student_id=student.id)
    expire_approvals(db, now, student_id=student.id)

    if active_approval(db, student.id, now) is None:
        db.rollback()
        raise AppError(
            403, "not_eligible", "Geçerli bir Askıda Öğün hakkınız yok. Başvuru yapabilirsiniz."
        )
    cafeteria = db.get(Cafeteria, cafeteria_id)
    if cafeteria is None or not cafeteria.is_active:
        db.rollback()
        raise AppError(404, "cafeteria_not_found", "Yemekhane bulunamadı veya hizmet dışı.")
    window = current_window(cafeteria, now)
    if window is None:
        db.rollback()
        hours = windows_text(cafeteria) or "tanımlı değil"
        raise AppError(
            409,
            "outside_service_hours",
            f"{cafeteria.name} şu an servis saatleri dışında. Servis saatleri: {hours}.",
        )
    active = db.scalar(
        select(func.count()).where(
            SuspendedMealClaim.student_id == student.id,
            SuspendedMealClaim.status == ClaimStatus.CLAIMED,
        )
    )
    if active:
        db.rollback()
        raise AppError(409, "active_claim_exists", "Kullanılmamış bir öğün kodunuz zaten var.")
    if _today_claim_count(db, student.id, now) >= rules["daily_suspended_meal_limit"]:
        db.rollback()
        raise AppError(
            429,
            "daily_limit_reached",
            "Bugünkü Askıda Öğün hakkınızı kullandınız. Hak Türkiye saatiyle 00:00'da yenilenir.",
        )

    unit_id = db.scalar(
        select(SuspendedMeal.id)
        .where(SuspendedMeal.status == SuspendedMealStatus.AVAILABLE)
        .order_by(SuspendedMeal.created_at, SuspendedMeal.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if unit_id is None:
        db.rollback()
        raise AppError(
            409,
            "pool_empty",
            "Şu an havuzda kullanılabilir askıda öğün yok. Lütfen daha sonra tekrar deneyin.",
        )
    db.execute(
        update(SuspendedMeal)
        .where(SuspendedMeal.id == unit_id)
        .values(status=SuspendedMealStatus.ALLOCATED)
        .execution_options(synchronize_session=False)
    )
    item = SuspendedMealClaim(
        suspended_meal_id=unit_id,
        student_id=student.id,
        cafeteria_id=cafeteria.id,
        status=ClaimStatus.CLAIMED,
        claimed_at=now,
        expires_at=min(now + timedelta(minutes=rules["reservation_ttl_minutes"]), window[1]),
    )
    db.add(item)
    db.flush()
    qr_service.create_for_claim(db, item)
    audit.record(
        db,
        "SUSPENDED_MEAL_CLAIMED",
        actor_id=student.id,
        entity_type="suspended_meal_claim",
        entity_id=item.id,
        details={"cafeteria_id": str(cafeteria.id)},
        ip_address=ip,
    )
    db.commit()
    db.refresh(item)
    return item


def cancel_claim(db: Session, student: User, claim_id: uuid.UUID, ip: str | None) -> None:
    now = clock.utcnow()
    item = db.scalar(
        select(SuspendedMealClaim)
        .where(SuspendedMealClaim.id == claim_id)
        .with_for_update(of=SuspendedMealClaim)
    )
    if item is None or item.student_id != student.id:
        db.rollback()
        raise AppError(404, "claim_not_found", "Kayıt bulunamadı.")
    if item.status != ClaimStatus.CLAIMED:
        db.rollback()
        raise AppError(409, "not_cancellable", "Bu öğün kodu iptal edilemez.")
    if item.expires_at <= now:
        expire_due_claims(db, now, student_id=student.id)
        db.commit()
        raise AppError(409, "claim_expired", "Öğün kodunun süresi dolmuş.")
    item.status = ClaimStatus.CANCELLED
    item.cancelled_at = now
    qr_service.revoke_for_claims(db, [item.id], now)
    _return_units(db, [item.suspended_meal_id])
    audit.record(
        db,
        "SUSPENDED_MEAL_CLAIM_CANCELLED",
        actor_id=student.id,
        entity_type="suspended_meal_claim",
        entity_id=item.id,
        ip_address=ip,
    )
    db.commit()


@dataclass
class StudentSupportView:
    applications: list[SupportApplication]
    eligible_until: date | None
    active_claim: SuspendedMealClaim | None
    last_claim: SuspendedMealClaim | None
    today_used: int
    daily_limit: int
    pool_has_meals: bool


def student_view(db: Session, student: User) -> StudentSupportView:
    now = clock.utcnow()
    changed = expire_due_claims(db, now, student_id=student.id) + expire_approvals(
        db, now, student_id=student.id
    )
    if changed:
        db.commit()
    approval = active_approval(db, student.id, now)
    active = db.scalar(
        select(SuspendedMealClaim).where(
            SuspendedMealClaim.student_id == student.id,
            SuspendedMealClaim.status == ClaimStatus.CLAIMED,
        )
    )
    last = db.scalar(
        select(SuspendedMealClaim)
        .where(SuspendedMealClaim.student_id == student.id)
        .order_by(SuspendedMealClaim.claimed_at.desc())
        .limit(1)
    )
    available = db.scalar(
        select(func.count()).select_from(
            select(SuspendedMeal.id)
            .where(SuspendedMeal.status == SuspendedMealStatus.AVAILABLE)
            .limit(1)
            .subquery()
        )
    )
    return StudentSupportView(
        applications=applications_of(db, student),
        eligible_until=approval.valid_until if approval else None,
        active_claim=active,
        last_claim=last,
        today_used=_today_claim_count(db, student.id, now),
        daily_limit=int(settings_service.get(db, "daily_suspended_meal_limit")),
        # Öğrenciye havuzdaki SAYI değil, yalnızca öğün olup olmadığı gösterilir
        pool_has_meals=bool(available),
    )
