"""Öğrenci: Askıda Öğün başvurusu ve öğün talebi."""

import uuid

from fastapi import APIRouter, Request, Response, status
from sqlalchemy import select

from app.core import time as clock
from app.deps import DbSession, StudentUser, client_ip, rate_limit
from app.models import Cafeteria, SuspendedMealClaim
from app.schemas.support import (
    ApplicationCreate,
    ClaimCreate,
    ClaimOut,
    ClaimQrOut,
    MyApplicationOut,
    ServiceWindowOut,
    SupportCafeteriaOut,
    SupportMeOut,
)
from app.services import qr as qr_service
from app.services import support as support_service

router = APIRouter(prefix="/support", tags=["support"])


def claim_out(item: SuspendedMealClaim | None) -> ClaimOut | None:
    if item is None:
        return None
    return ClaimOut(
        id=item.id,
        status=item.status,
        cafeteria_id=item.cafeteria_id,
        cafeteria_name=item.cafeteria.name,
        claimed_at=item.claimed_at,
        expires_at=item.expires_at,
        used_at=item.used_at,
    )


@router.get("/me", response_model=SupportMeOut)
def my_support(db: DbSession, student: StudentUser):
    """Öğrencinin Askıda Öğün durumu: başvurular, geçerlilik, aktif kod, havuzda öğün var mı."""
    v = support_service.student_view(db, student)
    return SupportMeOut(
        server_time=clock.utcnow(),
        applications=[MyApplicationOut.model_validate(a) for a in v.applications],
        eligible_until=v.eligible_until,
        active_claim=claim_out(v.active_claim),
        last_claim=claim_out(v.last_claim),
        today_used=v.today_used,
        daily_limit=v.daily_limit,
        pool_has_meals=v.pool_has_meals,
    )


@router.post("/applications", status_code=status.HTTP_201_CREATED, response_model=MyApplicationOut)
def apply(body: ApplicationCreate, request: Request, db: DbSession, student: StudentUser):
    """Askıda Öğün başvurusu (gerekçe isteğe bağlı; aynı anda tek bekleyen/geçerli başvuru)."""
    return support_service.submit_application(db, student, body.statement, client_ip(request))


@router.get("/cafeterias", response_model=list[SupportCafeteriaOut])
def cafeterias(db: DbSession, _: StudentUser):
    """Yemekhaneler, servis saatleri ve şu an açık olup olmadıkları."""
    now = clock.utcnow()
    items = db.scalars(
        select(Cafeteria).where(Cafeteria.is_active.is_(True)).order_by(Cafeteria.name)
    ).all()
    return [
        SupportCafeteriaOut(
            id=c.id,
            name=c.name,
            location=c.location,
            service_windows=[ServiceWindowOut.model_validate(w) for w in c.service_windows],
            open_now=support_service.current_window(c, now) is not None,
        )
        for c in items
    ]


@router.post(
    "/claims",
    status_code=status.HTTP_201_CREATED,
    response_model=ClaimOut,
    dependencies=[rate_limit("support_claim")],
)
def create_claim(body: ClaimCreate, request: Request, db: DbSession, student: StudentUser):
    """Servis saatinde havuzdan bir öğün ayırır ve tek kullanımlık QR üretir."""
    return claim_out(support_service.claim(db, student, body.cafeteria_id, client_ip(request)))


@router.get("/claims/{claim_id}/qr", response_model=ClaimQrOut)
def claim_qr(claim_id: uuid.UUID, db: DbSession, student: StudentUser):
    """Askıda öğün kodunun QR içeriği ve kısa kodu (410: kullanılmış / süresi dolmuş / iptal)."""
    item, view = qr_service.for_student_claim(db, student, claim_id)
    return ClaimQrOut(
        claim=claim_out(item),
        qr_payload=view.payload,
        manual_code=view.manual_code,
        server_time=clock.utcnow(),
    )


@router.post("/claims/{claim_id}/cancel", status_code=204)
def cancel(claim_id: uuid.UUID, request: Request, db: DbSession, student: StudentUser):
    """Öğrencinin aktif askıda öğün kodunu iptal eder; öğün havuza döner (no-show sayılmaz)."""
    support_service.cancel_claim(db, student, claim_id, client_ip(request))
    return Response(status_code=204)
