"""Üniversite öğrenci listesinin CSV'den içe aktarılması (dok. §6.3).

Beklenen başlıklar: student_no, full_name, email  [, is_active]
Ayırıcı: virgül veya noktalı virgül (Türkçe Excel). Kodlama: UTF-8 (BOM'lu da olabilir).

Ya hep ya hiç: dosyada tek bir hatalı satır varsa HİÇBİR kayıt yazılmaz; hatalar satır numarasıyla
raporlanır. dry_run=True ile yazmadan doğrulama yapılır.
"""

import csv
import io
import re
import uuid
from dataclasses import dataclass, field

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import StudentRegistry
from app.services import audit

MAX_ROWS = 50_000
MAX_REPORTED_ERRORS = 100
STUDENT_NO_RE = re.compile(r"^\d{5,15}$")
REQUIRED_COLUMNS = {"student_no", "full_name", "email"}
TRUE_VALUES = {"1", "true", "evet", "aktif", "yes"}
FALSE_VALUES = {"0", "false", "hayir", "hayır", "pasif", "no"}


@dataclass
class RowError:
    line: int
    error: str


@dataclass
class ImportResult:
    dry_run: bool
    total_rows: int = 0
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    deactivated: int = 0
    errors: list[RowError] = field(default_factory=list)
    error_count: int = 0


@dataclass
class _Row:
    line: int
    student_no: str
    full_name: str
    email: str
    is_active: bool


def _parse_rows(content: bytes, result: ImportResult) -> list[_Row]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise AppError(400, "invalid_encoding", "Dosya UTF-8 kodlamasında olmalıdır.") from exc

    first_line = text.split("\n", 1)[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if reader.fieldnames is None:
        raise AppError(400, "empty_file", "Dosya boş.")
    reader.fieldnames = [(h or "").strip().lower() for h in reader.fieldnames]
    missing = REQUIRED_COLUMNS - set(reader.fieldnames)
    if missing:
        raise AppError(
            400,
            "missing_columns",
            "Eksik sütun(lar): "
            + ", ".join(sorted(missing))
            + ". Gerekli başlıklar: student_no, full_name, email",
        )

    domain = get_settings().university_email_domain.lower()
    rows: list[_Row] = []
    seen_no: dict[str, int] = {}
    seen_email: dict[str, int] = {}

    def add_error(line: int, msg: str) -> None:
        result.error_count += 1
        if len(result.errors) < MAX_REPORTED_ERRORS:
            result.errors.append(RowError(line, msg))

    for raw in reader:
        line = reader.line_num
        result.total_rows += 1
        if result.total_rows > MAX_ROWS:
            raise AppError(413, "too_many_rows", f"En fazla {MAX_ROWS} satır içe aktarılabilir.")

        student_no = (raw.get("student_no") or "").strip()
        full_name = " ".join((raw.get("full_name") or "").split())
        email_raw = (raw.get("email") or "").strip()
        active_raw = (raw.get("is_active") or "").strip().lower()

        if not student_no and not full_name and not email_raw:
            result.total_rows -= 1  # tamamen boş satır yok sayılır
            continue
        if not STUDENT_NO_RE.match(student_no):
            add_error(line, "Öğrenci numarası 5-15 haneli ve yalnızca rakamlardan oluşmalıdır.")
            continue
        if not 2 <= len(full_name) <= 150:
            add_error(line, "Ad soyad 2-150 karakter olmalıdır.")
            continue
        try:
            email = validate_email(email_raw, check_deliverability=False).normalized.lower()
        except EmailNotValidError:
            add_error(line, "Geçersiz e-posta adresi.")
            continue
        if email.rsplit("@", 1)[1] != domain:
            add_error(line, f"E-posta adresi @{domain} uzantılı olmalıdır.")
            continue
        if active_raw and active_raw not in TRUE_VALUES | FALSE_VALUES:
            add_error(line, "is_active değeri true/false (veya evet/hayır) olmalıdır.")
            continue
        if student_no in seen_no:
            add_error(
                line, f"Öğrenci numarası dosyada tekrar ediyor (satır {seen_no[student_no]})."
            )
            continue
        if email in seen_email:
            add_error(line, f"E-posta adresi dosyada tekrar ediyor (satır {seen_email[email]}).")
            continue

        seen_no[student_no] = line
        seen_email[email] = line
        rows.append(_Row(line, student_no, full_name, email, active_raw not in FALSE_VALUES))

    if result.total_rows == 0 and not result.errors:
        raise AppError(400, "empty_file", "Dosyada öğrenci satırı bulunamadı.")
    return rows


def import_students_csv(
    db: Session,
    content: bytes,
    *,
    actor_id: uuid.UUID,
    filename: str | None,
    dry_run: bool,
    deactivate_missing: bool,
    ip: str | None,
) -> ImportResult:
    result = ImportResult(dry_run=dry_run)
    rows = _parse_rows(content, result)

    existing = {r.student_no: r for r in db.scalars(select(StudentRegistry)).all()}
    file_nos = {r.student_no for r in rows}

    # E-posta çakışması: içe aktarma sonrası durumda aynı e-posta iki farklı numarada olamaz
    final_email_owner = {r.university_email: no for no, r in existing.items() if no not in file_nos}
    for r in rows:
        owner = final_email_owner.get(r.email)
        if owner is not None and owner != r.student_no:
            result.error_count += 1
            if len(result.errors) < MAX_REPORTED_ERRORS:
                result.errors.append(
                    RowError(
                        r.line, "Bu e-posta adresi sistemde başka bir öğrenci numarasına kayıtlı."
                    )
                )

    if result.error_count:
        db.rollback()
        result.errors.sort(key=lambda e: e.line)
        return result

    to_create: list[_Row] = []
    to_update: list[tuple[StudentRegistry, _Row]] = []
    for r in rows:
        current = existing.get(r.student_no)
        if current is None:
            to_create.append(r)
        elif (current.full_name, current.university_email, current.is_active) != (
            r.full_name,
            r.email,
            r.is_active,
        ):
            to_update.append((current, r))
        else:
            result.unchanged += 1
    result.created = len(to_create)
    result.updated = len(to_update)

    if not dry_run:
        # 1. aşama: e-postası değişen kayıtlara geçici benzersiz değer (yer değiştirme durumunda
        # UNIQUE kısıtının ara adımda ihlal edilmemesi için)
        email_changes = [(c, r) for c, r in to_update if c.university_email != r.email]
        for current, _ in email_changes:
            current.university_email = f"tmp-{uuid.uuid4().hex}@invalid.local"
        if email_changes:
            db.flush()
        # 2. aşama: asıl değerler
        for current, r in to_update:
            current.full_name = r.full_name
            current.university_email = r.email
            current.is_active = r.is_active
        for r in to_create:
            db.add(
                StudentRegistry(
                    student_no=r.student_no,
                    full_name=r.full_name,
                    university_email=r.email,
                    is_active=r.is_active,
                )
            )

    if deactivate_missing:
        for no, current in existing.items():
            if no not in file_nos and current.is_active:
                result.deactivated += 1
                if not dry_run:
                    current.is_active = False

    if dry_run:
        db.rollback()
        return result

    db.flush()
    audit.record(
        db,
        "REGISTRY_IMPORT",
        actor_id=actor_id,
        entity_type="student_registry",
        details={
            "filename": filename,
            "total_rows": result.total_rows,
            "created": result.created,
            "updated": result.updated,
            "unchanged": result.unchanged,
            "deactivated": result.deactivated,
            "deactivate_missing": deactivate_missing,
        },
        ip_address=ip,
    )
    db.commit()
    return result
