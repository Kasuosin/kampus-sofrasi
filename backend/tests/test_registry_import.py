"""Yönetici CSV içe aktarma ve rol bazlı yetki senaryoları."""

from sqlalchemy import select

from app.models import AuditLog, StudentRegistry, UserRole
from tests.conftest import (
    add_student_to_registry,
    auth_header,
    create_staff_user,
    login,
    register_student,
)

IMPORT = "/api/v1/admin/registry/import"
HEADER = "student_no,full_name,email,is_active\n"


def admin_token(client, db) -> str:
    create_staff_user(db, role=UserRole.ADMIN, email="admin@example.edu.tr")
    return login(client, "admin@example.edu.tr").json()["access_token"]


def upload(client, token, content: str | bytes, **params):
    data = content.encode("utf-8") if isinstance(content, str) else content
    return client.post(
        IMPORT,
        headers=auth_header(token),
        params=params,
        files={"file": ("ogrenciler.csv", data, "text/csv")},
    )


def registry(db) -> dict[str, StudentRegistry]:
    db.expire_all()
    return {r.student_no: r for r in db.scalars(select(StudentRegistry)).all()}


# ---------------------------------------------------------------- yetki


def test_only_admin_can_import(client, outbox, db):
    csv = HEADER + "9990000001,Ayşe Örnek,a@ogr.deu.edu.tr,true\n"
    assert client.post(IMPORT, files={"file": ("x.csv", csv, "text/csv")}).status_code == 401

    create_staff_user(db)
    staff = login(client, "gorevli@example.edu.tr").json()["access_token"]
    assert upload(client, staff, csv).status_code == 403

    add_student_to_registry(db, "9990000099")
    register_student(client, outbox, "9990000099")
    student = login(client, "9990000099").json()["access_token"]
    assert upload(client, student, csv).status_code == 403

    assert upload(client, admin_token(client, db), csv).status_code == 200


# ---------------------------------------------------------------- başarılı içe aktarma


def test_import_creates_students_and_writes_audit_log(client, db):
    token = admin_token(client, db)
    csv = HEADER + (
        "9990000001,Ayşe Örnek,ayse@ogr.deu.edu.tr,true\n"
        "9990000002,Mehmet Deneme,MEHMET@OGR.DEU.EDU.TR,\n"
        "9990000003,Zeynep Test,zeynep@ogr.deu.edu.tr,false\n"
    )
    r = upload(client, token, csv)
    assert r.status_code == 200
    assert r.json() | {"errors": []} == {
        "dry_run": False,
        "total_rows": 3,
        "created": 3,
        "updated": 0,
        "unchanged": 0,
        "deactivated": 0,
        "error_count": 0,
        "errors": [],
    }
    reg = registry(db)
    assert reg["9990000002"].university_email == "mehmet@ogr.deu.edu.tr"  # küçük harfe çevrilir
    assert reg["9990000002"].is_active is True  # boş = aktif
    assert reg["9990000003"].is_active is False

    log = db.scalar(select(AuditLog).where(AuditLog.action == "REGISTRY_IMPORT"))
    assert log.details["created"] == 3
    assert "ayse" not in str(log.details)  # kişisel veri log'a yazılmaz


def test_reimport_is_idempotent_and_updates_changes(client, db):
    token = admin_token(client, db)
    csv = HEADER + "9990000001,Ayşe Örnek,ayse@ogr.deu.edu.tr,true\n"
    upload(client, token, csv)
    again = upload(client, token, csv).json()
    assert (again["created"], again["updated"], again["unchanged"]) == (0, 0, 1)

    changed = upload(client, token, HEADER + "9990000001,Ayşe Yeni,ayse@ogr.deu.edu.tr,true\n")
    assert changed.json()["updated"] == 1
    assert registry(db)["9990000001"].full_name == "Ayşe Yeni"


def test_semicolon_delimiter_and_bom_supported(client, db):
    token = admin_token(client, db)
    content = "﻿student_no;full_name;email\n9990000001;Ayşe Örnek;ayse@ogr.deu.edu.tr\n"
    r = upload(client, token, content)
    assert r.status_code == 200 and r.json()["created"] == 1


def test_dry_run_writes_nothing(client, db):
    token = admin_token(client, db)
    r = upload(client, token, HEADER + "9990000001,Ayşe,ayse@ogr.deu.edu.tr,true\n", dry_run=True)
    assert r.status_code == 200 and r.json()["created"] == 1 and r.json()["dry_run"] is True
    assert registry(db) == {}


def test_deactivate_missing(client, db):
    token = admin_token(client, db)
    upload(
        client,
        token,
        HEADER + "9990000001,Ayşe,a@ogr.deu.edu.tr,\n9990000002,Can,c@ogr.deu.edu.tr,\n",
    )
    r = upload(
        client, token, HEADER + "9990000001,Ayşe,a@ogr.deu.edu.tr,\n", deactivate_missing=True
    )
    assert r.json()["deactivated"] == 1
    assert registry(db)["9990000002"].is_active is False


def test_email_swap_between_two_students(client, db):
    token = admin_token(client, db)
    upload(
        client,
        token,
        HEADER + "9990000001,Ali Veli,a@ogr.deu.edu.tr,\n9990000002,Berk Can,b@ogr.deu.edu.tr,\n",
    )
    r = upload(
        client,
        token,
        HEADER + "9990000001,Ali Veli,b@ogr.deu.edu.tr,\n9990000002,Berk Can,a@ogr.deu.edu.tr,\n",
    )
    assert r.status_code == 200 and r.json()["updated"] == 2
    reg = registry(db)
    assert reg["9990000001"].university_email == "b@ogr.deu.edu.tr"
    assert reg["9990000002"].university_email == "a@ogr.deu.edu.tr"


# ---------------------------------------------------------------- hatalı dosyalar


def test_any_invalid_row_rejects_whole_file(client, db):
    token = admin_token(client, db)
    csv = HEADER + (
        "9990000001,Ayşe Örnek,ayse@ogr.deu.edu.tr,true\n"  # satır 2 – geçerli
        "12AB,Hatalı Numara,x@ogr.deu.edu.tr,true\n"  # satır 3
        "9990000003,Yanlış Alan,z@gmail.com,true\n"  # satır 4
        "9990000001,Tekrar,baska@ogr.deu.edu.tr,true\n"  # satır 5
        "9990000005,E-posta Tekrar,ayse@ogr.deu.edu.tr,true\n"  # satır 6
        "9990000006,X,x6@ogr.deu.edu.tr,belki\n"  # satır 7 (ad kısa + is_active)
    )
    r = upload(client, token, csv)
    assert r.status_code == 422
    body = r.json()
    assert body["error_count"] == 5
    assert [e["line"] for e in body["errors"]] == [3, 4, 5, 6, 7]
    assert registry(db) == {}  # geçerli satır da yazılmadı


def test_email_owned_by_another_existing_student_rejected(client, db):
    token = admin_token(client, db)
    upload(client, token, HEADER + "9990000001,Ali Veli,a@ogr.deu.edu.tr,\n")
    r = upload(client, token, HEADER + "9990000002,Berk Can,a@ogr.deu.edu.tr,\n")
    assert r.status_code == 422
    assert "başka bir öğrenci" in r.json()["errors"][0]["error"]


def test_missing_columns_rejected(client, db):
    r = upload(client, admin_token(client, db), "student_no,name\n9990000001,Ayşe\n")
    assert r.status_code == 400 and r.json()["code"] == "missing_columns"


def test_non_utf8_file_rejected(client, db):
    content = (HEADER + "9990000001,Ayşe,a@ogr.deu.edu.tr,\n").encode("cp1254")
    r = upload(client, admin_token(client, db), content)
    assert r.status_code == 400 and r.json()["code"] == "invalid_encoding"


def test_empty_file_rejected(client, db):
    r = upload(client, admin_token(client, db), HEADER)
    assert r.status_code == 400 and r.json()["code"] == "empty_file"


def test_file_too_large_rejected(client, db):
    big = HEADER + ("9990000001,Ayşe,a@ogr.deu.edu.tr,true\n" * 150_000)
    r = upload(client, admin_token(client, db), big)
    assert r.status_code == 413
