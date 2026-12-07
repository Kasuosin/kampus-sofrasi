"""Görevli: kalan porsiyon ilanı oluşturma, porsiyon ekleme, kapatma ve yetki sınırları."""

from datetime import UTC, datetime, timedelta

import pytest

from app.models import ListingStatus, MealListing, UserRole
from tests.factories import (
    assert_invariant,
    make_cafeteria,
    make_listing,
    make_staff,
    make_student,
    token,
)

STAFF = "/api/v1/staff"


@pytest.fixture
def setup(db, fake_clock):
    fake_clock.set_istanbul(2026, 12, 7, 18, 30)  # kapanıştan ~1 saat önce
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    return cafe, staff


def new_listing(cafe, **overrides):
    body = {
        "cafeteria_id": str(cafe.id),
        "name": "Kuru fasulye + pilav",
        "allergens": "Gluten",
        "normal_price": "100.00",
        "total_portions": 25,
        "pickup_start": "19:00",
        "pickup_end": "19:45",
    }
    return body | overrides


def test_staff_creates_listing_with_backend_computed_price_and_tr_times(client, db, setup):
    cafe, staff = setup
    r = client.post(f"{STAFF}/listings", headers=token(staff), json=new_listing(cafe))
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["discounted_price"] == "40.00" and b["discount_rate"] == "60.00"
    assert b["remaining_portions"] == b["total_portions"] == 25
    # 19:00 TR = 16:00 UTC
    assert datetime.fromisoformat(b["pickup_start"]) == datetime(2026, 12, 7, 16, 0, tzinfo=UTC)
    assert b["portion_weight_kg"] == "0.400" and b["portion_weight_measured"] is False
    assert b["counts"] == {"reserved": 0, "picked_up": 0, "expired": 0, "cancelled": 0}


def test_client_cannot_set_discount_or_discounted_price(client, db, setup):
    cafe, staff = setup
    body = new_listing(cafe, discounted_price="1.00", discount_rate=99)
    r = client.post(f"{STAFF}/listings", headers=token(staff), json=body)
    assert r.json()["discounted_price"] == "40.00"  # bilinmeyen alanlar yok sayılır


def test_measured_weight_is_marked(client, db, setup):
    cafe, staff = setup
    r = client.post(
        f"{STAFF}/listings", headers=token(staff), json=new_listing(cafe, portion_weight_kg="0.350")
    )
    assert r.json()["portion_weight_kg"] == "0.350" and r.json()["portion_weight_measured"] is True


def test_discount_setting_is_snapshotted_per_listing(client, db, setup):
    cafe, staff = setup
    first = client.post(f"{STAFF}/listings", headers=token(staff), json=new_listing(cafe)).json()
    a = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    client.patch("/api/v1/admin/settings", headers=token(a), json={"values": {"discount_rate": 50}})
    second = client.post(f"{STAFF}/listings", headers=token(staff), json=new_listing(cafe)).json()
    assert (first["discounted_price"], second["discounted_price"]) == ("40.00", "50.00")
    db.expire_all()
    assert db.get(MealListing, first["id"]).discounted_price == 40  # eski ilan değişmedi


@pytest.mark.parametrize(
    ("start", "end", "code"),
    [
        ("19:45", "19:00", "invalid_pickup_window"),
        ("17:00", "18:00", "pickup_in_past"),  # şimdi 18:30
        ("18:45", "23:59", "pickup_window_too_long"),  # 6 saatten uzun aralık değil ama...
    ],
)
def test_invalid_pickup_times(client, db, setup, start, end, code):
    cafe, staff = setup
    if code == "pickup_window_too_long":
        start = "08:00"  # 08:00–23:59 > 6 saat
    r = client.post(
        f"{STAFF}/listings",
        headers=token(staff),
        json=new_listing(cafe, pickup_start=start, pickup_end=end),
    )
    assert r.status_code == 422 and r.json()["code"] == code


@pytest.mark.parametrize(
    "override",
    [
        {"normal_price": "0"},
        {"normal_price": "-5"},
        {"total_portions": 0},
        {"total_portions": 5000},
        {"name": "A"},
        {"normal_price": "10.999"},
    ],
)
def test_invalid_listing_fields(client, db, setup, override):
    cafe, staff = setup
    r = client.post(f"{STAFF}/listings", headers=token(staff), json=new_listing(cafe, **override))
    assert r.status_code == 422


def test_staff_cannot_create_for_unassigned_or_inactive_cafeteria(client, db, setup):
    cafe, staff = setup
    other = make_cafeteria(db, name="Örnek Yemekhane B")
    r = client.post(f"{STAFF}/listings", headers=token(staff), json=new_listing(other))
    assert r.status_code == 403 and r.json()["code"] == "not_assigned"

    inactive = make_cafeteria(db, name="Örnek Yemekhane C", active=False)
    staff2 = make_staff(db, email="g2@example.edu.tr", cafeterias=[inactive])
    r = client.post(f"{STAFF}/listings", headers=token(staff2), json=new_listing(inactive))
    assert r.status_code == 409 and r.json()["code"] == "cafeteria_inactive"


def test_admin_and_student_cannot_use_staff_endpoints(client, db, setup):
    cafe, _ = setup
    a = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    s = make_student(db)
    for user in (a, s):
        assert (
            client.post(
                f"{STAFF}/listings", headers=token(user), json=new_listing(cafe)
            ).status_code
            == 403
        )
        assert client.get(f"{STAFF}/listings", headers=token(user)).status_code == 403


def test_staff_context_lists_only_active_assigned_cafeterias(client, db, setup):
    cafe, staff = setup
    inactive = make_cafeteria(db, name="Örnek Yemekhane Z", active=False)
    from app.models import StaffAssignment

    db.add(StaffAssignment(user_id=staff.id, cafeteria_id=inactive.id))
    db.commit()
    make_cafeteria(db, name="Atanmamış Yemekhane")
    ctx = client.get(f"{STAFF}/context", headers=token(staff)).json()
    assert [c["name"] for c in ctx["cafeterias"]] == ["Örnek Yemekhane A"]
    assert ctx["discount_rate"] == 60 and ctx["default_portion_weight_kg"] == 0.4


def test_add_portions_reopens_sold_out_listing(client, db, setup, fake_clock):
    cafe, staff = setup
    listing = make_listing(
        db,
        cafe,
        staff,
        portions=1,
        status=ListingStatus.SOLD_OUT,
        start=fake_clock.now,
        end=fake_clock.now + timedelta(hours=1),
    )
    r = client.post(
        f"{STAFF}/listings/{listing.id}/add-portions", headers=token(staff), json={"count": 3}
    )
    assert r.status_code == 200
    assert (r.json()["total_portions"], r.json()["remaining_portions"]) == (4, 3)
    assert r.json()["status"] == "ACTIVE"


def test_add_portions_rules(client, db, setup, fake_clock):
    cafe, staff = setup
    listing = make_listing(
        db, cafe, staff, start=fake_clock.now, end=fake_clock.now + timedelta(hours=1)
    )
    other_staff = make_staff(db, email="baska@example.edu.tr")
    url = f"{STAFF}/listings/{listing.id}/add-portions"
    # Başka yemekhanenin görevlisi ilanı "göremez"
    assert client.post(url, headers=token(other_staff), json={"count": 1}).status_code == 404
    # Azaltma yok (geçici karar §7.5): negatif/sıfır reddedilir
    assert client.post(url, headers=token(staff), json={"count": 0}).status_code == 422
    assert client.post(url, headers=token(staff), json={"count": -2}).status_code == 422
    client.post(f"{STAFF}/listings/{listing.id}/close", headers=token(staff))
    r = client.post(url, headers=token(staff), json={"count": 1})
    assert r.status_code == 409 and r.json()["code"] == "listing_closed"


def test_close_listing_hides_it_but_keeps_existing_reservation(client, db, setup, fake_clock):
    cafe, staff = setup
    listing = make_listing(
        db, cafe, staff, start=fake_clock.now, end=fake_clock.now + timedelta(hours=1)
    )
    student = make_student(db)
    res = client.post(
        "/api/v1/reservations", headers=token(student), json={"listing_id": str(listing.id)}
    ).json()

    r = client.post(f"{STAFF}/listings/{listing.id}/close", headers=token(staff))
    assert r.json()["status"] == "CLOSED" and r.json()["counts"]["reserved"] == 1
    assert client.get("/api/v1/listings", headers=token(student)).json() == []
    me = client.get("/api/v1/reservations/me", headers=token(student)).json()
    assert me["active"]["id"] == res["id"]  # mevcut rezervasyon geçerli kalır
    assert_invariant(db, listing.id)


def test_close_old_listing_from_yesterday_works(client, db, setup, fake_clock):
    """Dünden kalan açık ilan kapatılabilmeli (sayımlar ilan bazında hesaplanır)."""
    cafe, staff = setup
    listing = make_listing(
        db,
        cafe,
        staff,
        start=fake_clock.now - timedelta(hours=2),
        end=fake_clock.now + timedelta(hours=1),
    )
    db.query(MealListing).filter_by(id=listing.id).update(
        {"created_at": fake_clock.now - timedelta(days=1)}
    )
    db.commit()
    r = client.post(f"{STAFF}/listings/{listing.id}/close", headers=token(staff))
    assert r.status_code == 200 and r.json()["status"] == "CLOSED"
