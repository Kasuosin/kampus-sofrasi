"""Yönetici: yemekhane yönetimi, görevli ataması, sistem ayarları ve rol ayrımı."""

from sqlalchemy import select

from app.models import AuditLog, UserRole
from tests.factories import make_cafeteria, make_staff, make_student, token

API = "/api/v1/admin"


def admin(db):
    return make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)


def test_admin_creates_lists_updates_and_deactivates_cafeteria(client, db):
    h = token(admin(db))
    r = client.post(
        f"{API}/cafeterias",
        headers=h,
        json={"name": "  Örnek Yemekhane A ", "location": "Örnek Kampüs"},
    )
    assert r.status_code == 201
    cid = r.json()["id"]
    assert r.json()["name"] == "Örnek Yemekhane A" and r.json()["is_active"] is True

    r = client.patch(f"{API}/cafeterias/{cid}", headers=h, json={"name": "Örnek Yemekhane B"})
    assert r.status_code == 200 and r.json()["name"] == "Örnek Yemekhane B"

    r = client.patch(f"{API}/cafeterias/{cid}", headers=h, json={"is_active": False})
    assert r.json()["is_active"] is False
    assert [c["is_active"] for c in client.get(f"{API}/cafeterias", headers=h).json()] == [False]
    actions = db.scalars(select(AuditLog.action)).all()
    assert {"CAFETERIA_CREATED", "CAFETERIA_UPDATED"} <= set(actions)


def test_duplicate_cafeteria_name_rejected_case_insensitive(client, db):
    h = token(admin(db))
    client.post(f"{API}/cafeterias", headers=h, json={"name": "Örnek Yemekhane"})
    r = client.post(f"{API}/cafeterias", headers=h, json={"name": "örnek yemekhane"})
    assert r.status_code == 409


def test_null_name_or_active_rejected(client, db):
    h = token(admin(db))
    cid = client.post(f"{API}/cafeterias", headers=h, json={"name": "Örnek"}).json()["id"]
    assert (
        client.patch(f"{API}/cafeterias/{cid}", headers=h, json={"name": None}).status_code == 422
    )


def test_staff_and_student_cannot_manage_cafeterias(client, db):
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    student = make_student(db)
    for user in (staff, student):
        h = token(user)
        assert client.get(f"{API}/cafeterias", headers=h).status_code == 403
        assert client.post(f"{API}/cafeterias", headers=h, json={"name": "X Y"}).status_code == 403
        assert client.get(f"{API}/settings", headers=h).status_code == 403


def test_assign_and_unassign_staff(client, db):
    h = token(admin(db))
    cafe = make_cafeteria(db)
    staff = make_staff(db)
    url = f"{API}/cafeterias/{cafe.id}/staff/{staff.id}"
    assert client.put(url, headers=h).status_code == 204
    assert client.put(url, headers=h).status_code == 204  # idempotent
    listed = client.get(f"{API}/cafeterias/{cafe.id}/staff", headers=h).json()
    assert [s["id"] for s in listed] == [str(staff.id)]
    assert client.delete(url, headers=h).status_code == 204
    assert client.get(f"{API}/cafeterias/{cafe.id}/staff", headers=h).json() == []


def test_only_staff_role_can_be_assigned(client, db):
    a = admin(db)
    cafe = make_cafeteria(db)
    student = make_student(db)
    r = client.put(f"{API}/cafeterias/{cafe.id}/staff/{student.id}", headers=token(a))
    assert r.status_code == 422 and r.json()["code"] == "not_staff"
    r = client.put(f"{API}/cafeterias/{cafe.id}/staff/{a.id}", headers=token(a))
    assert r.status_code == 422  # yönetici de görevli olarak atanamaz


def test_settings_defaults_and_update(client, db):
    h = token(admin(db))
    settings = {s["key"]: s["value"] for s in client.get(f"{API}/settings", headers=h).json()}
    assert settings["discount_rate"] == 60
    assert settings["reservation_ttl_minutes"] == 15
    assert settings["daily_reservation_limit"] == 2
    assert settings["max_active_reservations"] == 1
    assert settings["default_portion_weight_kg"] == 0.4

    r = client.patch(
        f"{API}/settings", headers=h, json={"values": {"default_portion_weight_kg": 0.35}}
    )
    assert r.status_code == 200
    assert {s["key"]: s["value"] for s in r.json()}["default_portion_weight_kg"] == 0.35
    log = db.scalar(select(AuditLog).where(AuditLog.action == "SETTINGS_UPDATED"))
    assert log.details["default_portion_weight_kg"] == {"old": 0.4, "new": 0.35}


def test_invalid_settings_rejected(client, db):
    h = token(admin(db))
    cases = [
        ({"discount_rate": 150}, 422),
        ({"daily_reservation_limit": 1.5}, 422),
        ({"daily_reservation_limit": True}, 422),
        ({"bilinmeyen_ayar": 1}, 400),
        ({}, 400),
    ]
    for values, expected in cases:
        r = client.patch(f"{API}/settings", headers=h, json={"values": values})
        assert r.status_code == expected, (values, r.text)
