from typing import Annotated

from fastapi import APIRouter, File, Query, Request, UploadFile
from fastapi.responses import JSONResponse

from app.core.errors import AppError
from app.deps import AdminUser, DbSession, client_ip
from app.schemas.registry import ImportResultOut
from app.services.registry_import import import_students_csv

router = APIRouter(prefix="/admin", tags=["admin"])

MAX_CSV_BYTES = 5 * 1024 * 1024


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
