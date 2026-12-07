"""Öğrenci rezervasyonları: atomiklik, limitler, iptal, süre aşımı, gün sınırı, eşzamanlılık."""

import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.jobs.maintenance import run_maintenance
from app.main import app
from app.models import (
    Cafeteria,
    CancelReason,
    ListingStatus,
    MealListing,
    Reservation,
    ReservationStatus,
    UserRole,
)
from tests.factories import (
    assert_invariant,
    make_cafeteria,
    make_listing,
    make_staff,
    make_student,
    token,
    tr,
)

RES = "/api/v1/reservations"


@pytest.fixture
def world(db, fake_clock):
    """Saat 19:05 TR; teslim 19:00–19:45 aralığında açık, 5 porsiyonluk ilan."""
    fake_clock.set_istanbul(2026, 12, 7, 19, 5)
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    listing = make_listing(
        db, cafe, staff, portions=5, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45)
    )
    return cafe, staff, listing


def reserve(client, student, listing):
    return client.post(RES, headers=token(student), json={"listing_id": str(listing.id)})


def cancel(client, student, reservation_id):
    return client.post(f"{RES}/{reservation_id}/cancel", headers=token(student))


# ------------------------------------------------------------------ görünürlük


def test_student_sees_only_reservable_listings(client, db, world, fake_clock):
    cafe, staff, listing = world
    now = fake_clock.now
    make_listing(
        db, cafe, staff, status=ListingStatus.SOLD_OUT, start=now, end=now + timedelta(hours=1)
    )
    make_listing(
        db, cafe, staff, status=ListingStatus.CLOSED, start=now, end=now + timedelta(hours=1)
    )
    make_listing(db, cafe, staff, start=now - timedelta(hours=2), end=now - timedelta(minutes=1))
    inactive = make_cafeteria(db, name="Pasif Yemekhane", active=False)
    make_listing(db, inactive, staff, start=now, end=now + timedelta(hours=1))

    r = client.get("/api/v1/listings", headers=token(make_student(db)))
    assert r.status_code == 200
    assert [x["id"] for x in r.json()] == [str(listing.id)]
    assert r.json()[0]["discounted_price"] == "40.00"
    assert r.json()[0]["cafeteria"]["name"] == "Örnek Yemekhane A"


def test_staff_and_admin_cannot_reserve(client, db, world):
    _, staff, listing = world
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    assert reserve(client, staff, listing).status_code == 403
    assert reserve(client, admin, listing).status_code == 403


# ------------------------------------------------------------------ temel akış


def test_reservation_decrements_portion_and_snapshots_price(client, db, world, fake_clock):
    _, _, listing = world
    r = reserve(client, make_student(db), listing)
    assert r.status_code == 201, r.text
    b = r.json()
    assert b["status"] == "RESERVED"
    assert (b["normal_price_snapshot"], b["price_snapshot"]) == ("100.00", "40.00")
    # Teslim başlamış (19:05) → 15 dk sonra 19:20
    assert datetime.fromisoformat(b["expires_at"]) == tr(2026, 12, 7, 19, 20)
    db.expire_all()
    assert db.get(MealListing, listing.id).remaining_portions == 4
    assert_invariant(db, listing.id)


def test_early_reservation_expiry_starts_at_pickup_start(client, db, world, fake_clock):
    _, _, listing = world
    fake_clock.set_istanbul(2026, 12, 7, 18, 35)
    b = reserve(client, make_student(db), listing).json()
    assert datetime.fromisoformat(b["expires_at"]) == tr(2026, 12, 7, 19, 15)


def test_last_portion_marks_listing_sold_out_and_rejects_next(client, db, world):
    cafe, staff, _ = world
    one = make_listing(
        db, cafe, staff, portions=1, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45)
    )
    assert reserve(client, make_student(db, "9990000001"), one).status_code == 201
    db.expire_all()
    assert db.get(MealListing, one.id).status == ListingStatus.SOLD_OUT
    r = reserve(client, make_student(db, "9990000002"), one)
    assert r.status_code == 409 and r.json()["code"] == "sold_out"
    assert_invariant(db, one.id)


def test_cannot_reserve_closed_past_or_unknown_listing(client, db, world, fake_clock):
    cafe, staff, _ = world
    student = make_student(db)
    closed = make_listing(
        db,
        cafe,
        staff,
        status=ListingStatus.CLOSED,
        start=fake_clock.now,
        end=fake_clock.now + timedelta(hours=1),
    )
    assert reserve(client, student, closed).json()["code"] == "sold_out"
    past = make_listing(
        db,
        cafe,
        staff,
        start=fake_clock.now - timedelta(hours=1),
        end=fake_clock.now - timedelta(seconds=1),
    )
    assert reserve(client, student, past).status_code == 409
    r = client.post(
        RES, headers=token(student), json={"listing_id": "00000000-0000-0000-0000-000000000000"}
    )
    assert r.status_code == 404


def test_cannot_reserve_when_cafeteria_deactivated(client, db, world):
    cafe, _, listing = world
    db.execute(update(Cafeteria).where(Cafeteria.id == cafe.id).values(is_active=False))
    db.commit()
    r = reserve(client, make_student(db), listing)
    assert r.status_code == 409 and r.json()["code"] == "listing_unavailable"


# ------------------------------------------------------------------ limitler


def test_only_one_active_reservation(client, db, world):
    cafe, staff, listing = world
    other = make_listing(db, cafe, staff, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45))
    student = make_student(db)
    assert reserve(client, student, listing).status_code == 201
    r = reserve(client, student, other)
    assert r.status_code == 409 and r.json()["code"] == "active_reservation_exists"


def test_daily_limit_counts_student_cancellations(client, db, world):
    _, _, listing = world
    student = make_student(db)
    for _ in range(2):
        rid = reserve(client, student, listing).json()["id"]
        assert cancel(client, student, rid).status_code == 200
    r = reserve(client, student, listing)
    assert r.status_code == 429 and r.json()["code"] == "daily_limit_reached"
    assert "00:00" in r.json()["detail"]
    assert_invariant(db, listing.id)


def test_staff_or_admin_cancellations_do_not_count(client, db, world, fake_clock):
    _, _, listing = world
    student = make_student(db)
    for reason in (CancelReason.STAFF, CancelReason.ADMIN, CancelReason.LISTING_CLOSED):
        db.add(
            Reservation(
                listing_id=listing.id,
                student_id=student.id,
                status=ReservationStatus.CANCELLED,
                normal_price_snapshot=100,
                price_snapshot=40,
                reserved_at=fake_clock.now,
                expires_at=fake_clock.now + timedelta(minutes=15),
                cancelled_at=fake_clock.now,
                cancel_reason=reason,
            )
        )
    db.commit()
    assert reserve(client, student, listing).status_code == 201


def test_expired_reservation_counts_toward_daily_limit(client, db, world, fake_clock):
    _, _, listing = world
    student = make_student(db)
    assert reserve(client, student, listing).status_code == 201  # 19:05, 19:20'de biter
    fake_clock.advance(minutes=16)  # 19:21
    # ilki satır içi süre aşımıyla EXPIRED olur; teslim alınmadığı için günlük hakkı tüketmiştir
    assert reserve(client, student, listing).status_code == 201
    fake_clock.advance(minutes=16)  # 19:37
    r = reserve(client, student, listing)
    assert r.status_code == 429 and r.json()["code"] == "daily_limit_reached"


def test_daily_limit_resets_at_istanbul_midnight(client, db, fake_clock):
    fake_clock.set_istanbul(2026, 12, 7, 23, 40)
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    listing = make_listing(
        db, cafe, staff, portions=10, start=tr(2026, 12, 7, 23), end=tr(2026, 12, 8, 1)
    )
    student = make_student(db)
    for _ in range(2):
        cancel(client, student, reserve(client, student, listing).json()["id"])

    fake_clock.set_istanbul(2026, 12, 7, 23, 59, 59)
    assert reserve(client, student, listing).json()["code"] == "daily_limit_reached"

    fake_clock.set_istanbul(2026, 12, 8, 0, 0, 1)  # TR gece yarısı = 21:00 UTC
    assert reserve(client, student, listing).status_code == 201


def test_utc_midnight_does_not_reset_limit(client, db, fake_clock):
    """UTC 00:00 = TR 03:00; limit UTC'ye göre değil TR'ye göre sıfırlanmalı."""
    fake_clock.now = datetime(2026, 12, 7, 23, 50, tzinfo=UTC)  # TR 02:50
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    listing = make_listing(
        db, cafe, staff, portions=10, start=fake_clock.now, end=fake_clock.now + timedelta(hours=3)
    )
    student = make_student(db)
    for _ in range(2):
        cancel(client, student, reserve(client, student, listing).json()["id"])
    fake_clock.now = datetime(2026, 12, 8, 0, 10, tzinfo=UTC)  # UTC'de yeni gün, TR'de aynı gün
    assert reserve(client, student, listing).json()["code"] == "daily_limit_reached"


def test_daily_limit_setting_change_applies_immediately(client, db, world):
    _, _, listing = world
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    client.patch(
        "/api/v1/admin/settings",
        headers=token(admin),
        json={"values": {"daily_reservation_limit": 1}},
    )
    student = make_student(db)
    cancel(client, student, reserve(client, student, listing).json()["id"])
    assert reserve(client, student, listing).status_code == 429


# ------------------------------------------------------------------ iptal


def test_cancel_returns_portion_and_reopens_sold_out(client, db, world):
    cafe, staff, _ = world
    one = make_listing(
        db, cafe, staff, portions=1, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45)
    )
    a, b = make_student(db, "9990000001"), make_student(db, "9990000002")
    rid = reserve(client, a, one).json()["id"]
    r = cancel(client, a, rid)
    assert r.json()["status"] == "CANCELLED" and r.json()["cancel_reason"] == "STUDENT"
    db.expire_all()
    assert db.get(MealListing, one.id).status == ListingStatus.ACTIVE
    assert reserve(client, b, one).status_code == 201  # iade edilen porsiyon tekrar satışta
    assert_invariant(db, one.id)


def test_cannot_cancel_others_or_twice(client, db, world):
    _, _, listing = world
    a, b = make_student(db, "9990000001"), make_student(db, "9990000002")
    rid = reserve(client, a, listing).json()["id"]
    assert cancel(client, b, rid).status_code == 404
    assert cancel(client, a, rid).status_code == 200
    assert cancel(client, a, rid).status_code == 409
    assert_invariant(db, listing.id)


def test_cancel_after_expiry_marks_expired(client, db, world, fake_clock):
    _, _, listing = world
    student = make_student(db)
    rid = reserve(client, student, listing).json()["id"]
    fake_clock.advance(minutes=16)
    r = cancel(client, student, rid)
    assert r.status_code == 409 and r.json()["code"] == "reservation_expired"
    db.expire_all()
    assert db.get(Reservation, rid).status == ReservationStatus.EXPIRED
    assert_invariant(db, listing.id)


# ------------------------------------------------------------------ süre aşımı


def test_scheduler_job_expires_and_returns_portion(client, db, world, fake_clock):
    _, _, listing = world
    student = make_student(db)
    rid = reserve(client, student, listing).json()["id"]
    fake_clock.advance(minutes=14, seconds=59)
    assert run_maintenance(fake_clock.now)["expired"] == 0
    fake_clock.advance(seconds=1)
    assert run_maintenance(fake_clock.now)["expired"] == 1
    db.expire_all()
    assert db.get(Reservation, rid).status == ReservationStatus.EXPIRED
    assert db.get(MealListing, listing.id).remaining_portions == 5
    assert_invariant(db, listing.id)


def test_overdue_reservation_does_not_block_new_one_before_job_runs(client, db, world, fake_clock):
    cafe, staff, listing = world
    student = make_student(db)
    reserve(client, student, listing)
    fake_clock.advance(minutes=16)  # zamanlayıcı henüz çalışmadı
    me = client.get(f"{RES}/me", headers=token(student)).json()
    assert me["active"] is None  # süresi geçmiş rezervasyon aktif gösterilmez
    assert reserve(client, student, listing).status_code == 201
    assert_invariant(db, listing.id)


def test_my_reservations_summary(client, db, world):
    _, _, listing = world
    student = make_student(db)
    rid = reserve(client, student, listing).json()["id"]
    me = client.get(f"{RES}/me", headers=token(student)).json()
    assert me["active"]["id"] == rid
    assert (me["today_used"], me["daily_limit"]) == (1, 2)
    assert [h["id"] for h in me["history"]] == [rid]
    assert me["active"]["listing"]["cafeteria"]["name"] == "Örnek Yemekhane A"


# ------------------------------------------------------------------ eşzamanlılık


def _parallel(n, fn):
    results, barrier = [], threading.Barrier(n)

    def worker(i):
        barrier.wait()  # tüm istekler aynı anda başlasın
        results.append(fn(i))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_last_portion_concurrent_only_one_wins(db, world):
    cafe, staff, _ = world
    one = make_listing(
        db, cafe, staff, portions=1, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45)
    )
    students = [make_student(db, f"99900001{i:02d}") for i in range(10)]

    def attempt(i):
        with TestClient(app) as c:
            return reserve(c, students[i], one).status_code

    codes = _parallel(10, attempt)
    assert sorted(codes) == [201] + [409] * 9
    db.expire_all()
    listing = db.get(MealListing, one.id)
    assert (listing.remaining_portions, listing.status) == (0, ListingStatus.SOLD_OUT)
    assert_invariant(db, one.id)


def test_many_students_never_overbook(db, world):
    cafe, staff, _ = world
    five = make_listing(
        db, cafe, staff, portions=5, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45)
    )
    students = [make_student(db, f"99900002{i:02d}") for i in range(20)]

    def attempt(i):
        with TestClient(app) as c:
            return reserve(c, students[i], five).status_code

    codes = _parallel(20, attempt)
    assert codes.count(201) == 5 and codes.count(409) == 15
    assert_invariant(db, five.id)


def test_same_student_parallel_requests_get_one_active(db, world):
    _, _, listing = world
    student = make_student(db)

    def attempt(_):
        with TestClient(app) as c:
            return reserve(c, student, listing).status_code

    codes = _parallel(6, attempt)
    assert codes.count(201) == 1
    assert len(db.scalars(select(Reservation)).all()) == 1
    assert_invariant(db, listing.id)


def test_same_student_parallel_cannot_exceed_daily_limit(client, db, world):
    """max_active=3 olsa bile eşzamanlı isteklerle günlük 2 limiti aşılamaz."""
    _, _, listing = world
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    client.patch(
        "/api/v1/admin/settings",
        headers=token(admin),
        json={"values": {"max_active_reservations": 3}},
    )
    student = make_student(db)

    def attempt(_):
        with TestClient(app) as c:
            return reserve(c, student, listing).status_code

    codes = _parallel(6, attempt)
    assert codes.count(201) == 2 and codes.count(429) == 4
    assert_invariant(db, listing.id)


def test_cancel_and_expiry_job_race_returns_portion_once(db, world, fake_clock):
    _, _, listing = world
    students = [make_student(db, f"99900003{i:02d}") for i in range(4)]
    ids = []
    with TestClient(app) as c:
        for s in students:
            ids.append(reserve(c, s, listing).json()["id"])
    fake_clock.advance(minutes=16)

    def act(i):
        if i < 4:
            with TestClient(app) as c:
                return cancel(c, students[i], ids[i]).status_code
        return run_maintenance(fake_clock.now)

    _parallel(6, act)
    db.expire_all()
    statuses = {db.get(Reservation, r).status for r in ids}
    assert statuses == {ReservationStatus.EXPIRED}
    assert db.get(MealListing, listing.id).remaining_portions == 5
    assert_invariant(db, listing.id)
