"""Yönetici: Askıda Öğün başvuruları, sponsorlar, bağışlar ve havuz."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request, status

from app.deps import AdminUser, DbSession, client_ip
from app.models import SupportApplicationStatus
from app.schemas.support import (
    AdminApplicationDetail,
    AdminApplicationRow,
    ApproveRequest,
    DonationCreate,
    DonationOut,
    PoolOut,
    RejectRequest,
    SponsorCreate,
    SponsorOut,
    SponsorUpdate,
)
from app.services import support as support_service

router = APIRouter(prefix="/admin", tags=["admin-support"])


def _row(r: support_service.ApplicationRow) -> AdminApplicationRow:
    a = r.application
    return AdminApplicationRow(
        id=a.id,
        status=a.status,
        student_no=r.student_no,
        student_name=r.student_name,
        has_statement=bool(a.statement),
        submitted_at=a.submitted_at,
        decided_at=a.decided_at,
        valid_until=a.valid_until,
        anonymized_at=a.anonymized_at,
    )


def _detail(r: support_service.ApplicationRow) -> AdminApplicationDetail:
    return AdminApplicationDetail(
        **_row(r).model_dump(),
        statement=r.application.statement,
        decision_note=r.application.decision_note,
    )


@router.get("/support-applications", response_model=list[AdminApplicationRow])
def list_applications(
    db: DbSession,
    _: AdminUser,
    status_: Annotated[SupportApplicationStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Liste görünümünde gerekçe metni YOKTUR; yalnızca ayrıntı uç noktası (kayıt altına alınarak)
    gösterir."""
    return [_row(r) for r in support_service.admin_list_applications(db, status_, limit, offset)]


@router.get("/support-applications/{application_id}", response_model=AdminApplicationDetail)
def application_detail(
    application_id: uuid.UUID, request: Request, db: DbSession, admin: AdminUser
):
    """Başvuru ayrıntısı ve gerekçesi; her görüntüleme işlem kaydına yazılır."""
    return _detail(
        support_service.admin_get_application(db, admin, application_id, client_ip(request))
    )


@router.post("/support-applications/{application_id}/approve", response_model=AdminApplicationRow)
def approve(
    application_id: uuid.UUID,
    body: ApproveRequest,
    request: Request,
    db: DbSession,
    admin: AdminUser,
):
    """Başvuruyu onaylar (geçerlilik varsayılanı akademik dönem sonu)."""
    support_service.approve(
        db, admin, application_id, body.valid_until, body.note, client_ip(request)
    )
    return _row(
        support_service.admin_get_application(
            db, admin, application_id, client_ip(request), log_view=False
        )
    )


@router.post("/support-applications/{application_id}/reject", response_model=AdminApplicationRow)
def reject(
    application_id: uuid.UUID,
    body: RejectRequest,
    request: Request,
    db: DbSession,
    admin: AdminUser,
):
    """Başvuruyu reddeder (not öğrenciye gösterilir)."""
    support_service.reject(db, admin, application_id, body.note, client_ip(request))
    return _row(
        support_service.admin_get_application(
            db, admin, application_id, client_ip(request), log_view=False
        )
    )


@router.get("/sponsors", response_model=list[SponsorOut])
def list_sponsors(db: DbSession, _: AdminUser):
    """Sponsorlar."""
    return support_service.list_sponsors(db)


@router.post("/sponsors", status_code=status.HTTP_201_CREATED, response_model=SponsorOut)
def create_sponsor(body: SponsorCreate, request: Request, db: DbSession, admin: AdminUser):
    """Sponsor ekler (sponsorlar sisteme giriş yapmaz)."""
    return support_service.create_sponsor(
        db, admin, body.name, body.type, body.is_anonymous, body.contact_note, client_ip(request)
    )


@router.patch("/sponsors/{sponsor_id}", response_model=SponsorOut)
def update_sponsor(
    sponsor_id: uuid.UUID, body: SponsorUpdate, request: Request, db: DbSession, admin: AdminUser
):
    """Sponsor bilgilerini günceller."""
    changes = {
        k: v
        for k, v in body.model_dump(exclude_unset=True).items()
        if v is not None or k == "contact_note"
    }
    return support_service.update_sponsor(db, admin, sponsor_id, changes, client_ip(request))


def _donation_out(d) -> DonationOut:
    name = None
    if d.sponsor is not None:
        name = "Anonim bağışçı" if d.sponsor.is_anonymous else d.sponsor.name
    return DonationOut(
        id=d.id,
        sponsor_name=name,
        meal_count=d.meal_count,
        amount_tl=d.amount_tl,
        note=d.note,
        donated_on=d.donated_on,
        created_at=d.created_at,
    )


@router.get("/donations", response_model=list[DonationOut])
def list_donations(
    db: DbSession,
    _: AdminUser,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    """Bağışlar (sayfalı; anonim sponsor adı gizlenir)."""
    return [_donation_out(d) for d in support_service.list_donations(db, limit, offset)]


@router.post("/donations", status_code=status.HTTP_201_CREATED, response_model=DonationOut)
def create_donation(body: DonationCreate, request: Request, db: DbSession, admin: AdminUser):
    """Bağışı kaydeder ve havuza meal_count adet öğün ekler (tek transaction)."""
    d = support_service.record_donation(
        db,
        admin,
        body.sponsor_id,
        body.meal_count,
        body.amount_tl,
        body.note,
        body.donated_on,
        client_ip(request),
    )
    db.refresh(d)
    return _donation_out(d)


@router.get("/suspended-meals/pool", response_model=PoolOut)
def pool(db: DbSession, _: AdminUser):
    """Askıda Öğün havuzu: kullanılabilir, aktif kodda ayrılmış ve dağıtılan öğün sayıları."""
    c = support_service.pool_counts(db)
    return PoolOut(available=c["AVAILABLE"], allocated=c["ALLOCATED"], distributed=c["USED"])
