import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, Request, Response, UploadFile, status
from fastapi.responses import JSONResponse

from app.core.errors import AppError
from app.deps import AdminUser, DbSession, client_ip, rate_limit
from app.schemas.meals import (
    CafeteriaCreate,
    CafeteriaOut,
    CafeteriaUpdate,
    SettingOut,
    SettingsUpdate,
    StaffUserOut,
)
from app.schemas.registry import ImportResultOut
from app.schemas.support import ServiceWindowsUpdate
from app.services import audit
from app.services import cafeterias as cafeteria_service
from app.services import reports as report_service
from app.services import settings as settings_service
from app.services import stats as stats_service
from app.services import support as support_service
from app.services.registry_import import import_students_csv

router = APIRouter(prefix="/admin", tags=["admin"])

MAX_CSV_BYTES = 5 * 1024 * 1024


# ------------------------------------------------------------------ öğrenci listesi


@router.post(
    "/registry/import",
    response_model=ImportResultOut,
    responses={422: {"description": "Dosyada hatalı satırlar var; hiçbir kayıt yazılmadı"}},
)
def import_registry(
    request: Request,
    db: DbSession,
    admin: AdminUser,
    file: Annotated[UploadFile, File(description="student_no, full_name, email [, is_active]")],
    dry_run: Annotated[bool, Query(description="Yalnızca doğrula, kaydetme")] = False,
    deactivate_missing: Annotated[
        bool, Query(description="Dosyada olmayan öğrencileri pasifleştir")
    ] = False,
):
    """Üniversite öğrenci listesini içe aktarır (ya hep ya hiç)."""
    content = file.file.read(MAX_CSV_BYTES + 1)
    if len(content) > MAX_CSV_BYTES:
        raise AppError(413, "file_too_large", "Dosya en fazla 5 MB olabilir.")

    result = import_students_csv(
        db,
        content,
        actor_id=admin.id,
        filename=file.filename,
        dry_run=dry_run,
        deactivate_missing=deactivate_missing,
        ip=client_ip(request),
    )
    out = ImportResultOut.model_validate(result, from_attributes=True)
    if result.error_count:
        return JSONResponse(status_code=422, content=out.model_dump())
    return out


# ------------------------------------------------------------------ yemekhaneler


@router.get("/cafeterias", response_model=list[CafeteriaOut])
def list_cafeterias(db: DbSession, _: AdminUser):
    """Tüm yemekhaneler (pasifler dahil) ve servis saatleri."""
    return cafeteria_service.list_all(db)


@router.post("/cafeterias", status_code=status.HTTP_201_CREATED, response_model=CafeteriaOut)
def create_cafeteria(body: CafeteriaCreate, request: Request, db: DbSession, admin: AdminUser):
    """Yemekhane ekler (ad benzersiz; büyük/küçük harf duyarsız)."""
    return cafeteria_service.create(db, body.name, body.location, admin.id, client_ip(request))


@router.patch("/cafeterias/{cafeteria_id}", response_model=CafeteriaOut)
def update_cafeteria(
    cafeteria_id: uuid.UUID,
    body: CafeteriaUpdate,
    request: Request,
    db: DbSession,
    admin: AdminUser,
):
    """Ad/konum düzenleme ve pasifleştirme (is_active=false). Yemekhaneler silinmez."""
    changes = body.model_dump(exclude_unset=True)
    if changes.get("name", "") is None or changes.get("is_active", True) is None:
        raise AppError(422, "validation_error", "Ad ve aktiflik alanı boş bırakılamaz.")
    return cafeteria_service.update(db, cafeteria_id, changes, admin.id, client_ip(request))


@router.get("/staff-users", response_model=list[StaffUserOut])
def list_staff_users(db: DbSession, _: AdminUser):
    """Atanabilir görevli hesapları."""
    return [
        StaffUserOut(id=u.id, full_name=u.full_name, email=u.email)
        for u in cafeteria_service.list_staff_users(db)
    ]


@router.get("/cafeterias/{cafeteria_id}/staff", response_model=list[StaffUserOut])
def cafeteria_staff(cafeteria_id: uuid.UUID, db: DbSession, _: AdminUser):
    """Yemekhaneye atanmış görevliler."""
    return [
        StaffUserOut(id=u.id, full_name=u.full_name, email=u.email)
        for u in cafeteria_service.staff_of(db, cafeteria_id)
    ]


@router.put("/cafeterias/{cafeteria_id}/staff/{user_id}", status_code=204)
def assign_staff(
    cafeteria_id: uuid.UUID,
    user_id: uuid.UUID,
    request: Request,
    db: DbSession,
    admin: AdminUser,
):
    """Görevliyi yemekhaneye atar."""
    cafeteria_service.assign_staff(db, cafeteria_id, user_id, admin.id, client_ip(request))
    return Response(status_code=204)


@router.delete("/cafeterias/{cafeteria_id}/staff/{user_id}", status_code=204)
def unassign_staff(
    cafeteria_id: uuid.UUID,
    user_id: uuid.UUID,
    request: Request,
    db: DbSession,
    admin: AdminUser,
):
    """Görevlinin yemekhane atamasını kaldırır."""
    cafeteria_service.unassign_staff(db, cafeteria_id, user_id, admin.id, client_ip(request))
    return Response(status_code=204)


@router.put("/cafeterias/{cafeteria_id}/service-windows", response_model=CafeteriaOut)
def set_service_windows(
    cafeteria_id: uuid.UUID,
    body: ServiceWindowsUpdate,
    request: Request,
    db: DbSession,
    admin: AdminUser,
):
    """Servis aralıklarını (TR saati, her gün) TOPTAN değiştirir. Askıda öğün QR'ı yalnızca bu
    aralıklarda oluşturulabilir."""
    return support_service.set_service_windows(
        db,
        admin,
        cafeteria_id,
        [(w.label, w.start_time, w.end_time) for w in body.windows],
        client_ip(request),
    )


@router.get("/stats/overview")
def stats_overview(db: DbSession, _: AdminUser):
    """Bağış, havuz, başvuru ve dağıtım istatistikleri. İndirimli ve askıda öğün AYRI sayılır."""
    return stats_service.overview(db)


# ------------------------------------------------------------------ sistem ayarları


def _settings_out(values: dict) -> list[SettingOut]:
    return [
        SettingOut(
            key=k,
            label=r.label,
            kind=r.kind.__name__,
            value=values[k],
            minimum=r.minimum,
            maximum=r.maximum,
        )
        for k, r in settings_service.RULES.items()
    ]


@router.get("/settings", response_model=list[SettingOut])
def get_settings_(db: DbSession, _: AdminUser):
    """Sistem ayarları (limitler, oranlar, süreler) ve geçerli aralıkları."""
    return _settings_out(settings_service.get_all(db))


@router.patch("/settings", response_model=list[SettingOut])
def update_settings(body: SettingsUpdate, request: Request, db: DbSession, admin: AdminUser):
    """Ayarları değiştirir; tümü önce doğrulanır, değişiklik işlem kaydına yazılır."""
    values = settings_service.update(db, body.values, admin.id, client_ip(request))
    return _settings_out(values)


def _report_params(
    date_from: Annotated[date, Query(alias="from")],
    date_to: Annotated[date, Query(alias="to")],
    cafeteria_id: uuid.UUID | None = None,
    granularity: Annotated[str, Query(pattern="^(day|week|month)$")] = "day",
) -> report_service.ReportParams:
    return report_service.ReportParams(date_from, date_to, cafeteria_id, granularity)


ReportQuery = Annotated[report_service.ReportParams, Depends(_report_params)]


@router.get("/reports", dependencies=[rate_limit("admin_reports")])
def report(params: ReportQuery, db: DbSession, _: AdminUser):
    """Dönemsel rapor (TR saati). Önlenen israf: ölçülmüş ve tahmini kg AYRI verilir."""
    return report_service.build(db, params)


@router.get("/reports.csv", dependencies=[rate_limit("admin_reports")])
def report_csv(params: ReportQuery, request: Request, db: DbSession, admin: AdminUser):
    """Dönem raporunu Türkçe Excel uyumlu CSV olarak indirir (kişisel veri içermez; indirme
    kaydedilir).
    """
    data = report_service.build(db, params)
    audit.record(
        db,
        "REPORT_EXPORTED",
        actor_id=admin.id,
        details={"format": "csv", **data["params"]},
        ip_address=client_ip(request),
    )
    db.commit()
    name = f"rapor_{params.date_from}_{params.date_to}.csv"
    return Response(
        content=report_service.to_csv(data).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"'},
    )
