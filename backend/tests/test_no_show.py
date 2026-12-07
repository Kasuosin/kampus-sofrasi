"""S5: no-show sayımı, otomatik kısıtlama, Askıda Öğün muafiyeti, yönetici düzeltmesi."""

import threading
from datetime import time, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.jobs.maintenance import run_maintenance
from app.models import (
    AuditLog,
    CafeteriaServiceWindow,
    CancelReason,
    Reservation,
    ReservationStatus,
    UserRestriction,
    UserRole,
)
from app.services import abuse
from tests.factories import make_cafeteria, make_listing, make_staff, make_student, token

RES = "/api/v1/reservations"
A = "/api/v1/admin"


@pytest.fixture
def world(db, fake_clock):
    fake_clock.set_istanbul(2026, 12, 1, 19, 5)
    cafe = make_cafeteria(db)
    db.add(
        CafeteriaServiceWindow(
            cafeteria_id=cafe.id, label="Tüm gün", start_time=time(8, 0), end_time=time(23, 0)
        )
    )
    db.commit()
    staff = make_staff(db, cafeterias=[cafe])
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    return cafe, staff, admin


def open_listing(db, cafe, staff, fake_clock, portions=5):
    """Şu andan itibaren 40 dk teslim aralığı olan ilan."""
    now = fake_clock.now
    return make_listing(
        db,
        cafe,
        staff,
        portions=portions,
        start=now - timedelta(minutes=5),
        end=now + timedelta(minutes=40),
    )


def reserve(client, student, listing):
    return client.post(RES, headers=token(student), json={"listing_id": str(listing.id)})


def no_show_on(client, db, world, fake_clock, student, day):
    """Belirtilen gün 19:05'te rezervasyon yap; teslim alma; zamanlayıcı süreyi doldursun."""
    cafe, staff, _ = world
    fake_clock.set_istanbul(2026, 12, day, 19, 5)
    listing = open_listing(db, cafe, staff, fake_clock)
    r = reserve(client, student, listing)
    assert r.status_code == 201, r.text
    fake_clock.advance(minutes=16)  # TTL 15 dk
    run_maintenance(fake_clock.now)
    return r.json()["id"]


def restrictions(db, student):
    db.expire_all()
    return db.scalars(select(UserRestriction).where(UserRestriction.user_id == student.id)).all()


# ------------------------------------------------------------------ kural


def test_three_no_shows_in_30_days_restrict_for_7_days(client, db, world, fake_clock):
    student = make_student(db)
    for day in (1, 2, 3):
        no_show_on(client, db, world, fake_clock, student, day)
    rs = restrictions(db, student)
    assert len(rs) == 1
    r = rs[0]
    assert r.reason == "NO_SHOW_LIMIT" and r.no_show_count == 3
    assert r.ends_at - r.starts_at == timedelta(days=7)
    assert r.starts_at == fake_clock.now  # süre aşımının işlendiği an
    # Rezervasyon reddedilir, mesaj bitiş tarihini ve Askıda Öğün'ün etkilenmediğini söyler
    cafe, staff, _ = world
    fake_clock.advance(hours=1)
    listing = open_listing(db, cafe, staff, fake_clock)
    resp = reserve(client, student, listing)
    assert resp.status_code == 403
    assert resp.json()["code"] == "reservation_restricted"
    assert "10.12.2026" in resp.json()["detail"] and "Askıda Öğün" in resp.json()["detail"]
    log = db.scalar(select(AuditLog).where(AuditLog.action == "RESTRICTION_APPLIED"))
    assert log.entity_id == str(student.id) and log.details["no_show_count"] == 3


def test_two_no_shows_do_not_restrict(client, db, world, fake_clock):
    student = make_student(db)
    for day in (1, 2):
        no_show_on(client, db, world, fake_clock, student, day)
    assert restrictions(db, student) == []
    st = client.get("/api/v1/me/no-show", headers=token(student)).json()
    assert st["count"] == 2 and st["threshold"] == 3 and st["restriction"] is None
    assert st["window_days"] == 30 and st["restriction_days"] == 7
    assert len(st["counted_at"]) == 2 and st["next_drop_at"] is not None


def test_no_shows_outside_window_not_counted(client, db, world, fake_clock):
    student = make_student(db)
    no_show_on(client, db, world, fake_clock, student, 1)
    no_show_on(client, db, world, fake_clock, student, 2)
    # 31 gün sonra 3. no-show: ilk ikisi pencerenin dışında
    cafe, staff, _ = world
    fake_clock.set_istanbul(2027, 1, 2, 19, 30)
    listing = open_listing(db, cafe, staff, fake_clock)
    assert reserve(client, student, listing).status_code == 201
    fake_clock.advance(minutes=16)
    run_maintenance(fake_clock.now)
    assert restrictions(db, student) == []
    st = client.get("/api/v1/me/no-show", headers=token(student)).json()
    assert st["count"] == 1


def test_cancellations_are_not_no_shows(client, db, world, fake_clock):
    cafe, staff, admin = world
    student = make_student(db)
    # Öğrencinin kendi iptali (2 kez: günlük limit 2)
    for day in (1, 2):
        fake_clock.set_istanbul(2026, 12, day, 19, 5)
        listing = open_listing(db, cafe, staff, fake_clock)
        rid = reserve(client, student, listing).json()["id"]
        assert client.post(f"{RES}/{rid}/cancel", headers=token(student)).status_code == 200
    # Görevli / yönetici / ilan kapanışı iptalleri (doğrudan kayıt)
    listing = open_listing(db, cafe, staff, fake_clock, portions=10)
    for reason in (CancelReason.STAFF, CancelReason.ADMIN, CancelReason.LISTING_CLOSED):
        db.add(
            Reservation(
                listing_id=listing.id,
                student_id=student.id,
                status=ReservationStatus.CANCELLED,
                normal_price_snapshot=Decimal("100"),
                price_snapshot=Decimal("40"),
                reserved_at=fake_clock.now - timedelta(minutes=1),
                expires_at=fake_clock.now - timedelta(seconds=1) + timedelta(minutes=15),
                cancelled_at=fake_clock.now,
                cancel_reason=reason,
            )
        )
    db.commit()
    fake_clock.advance(hours=1)
    run_maintenance(fake_clock.now)
    assert abuse.status_for(db, student.id).count == 0
    assert restrictions(db, student) == []


def test_restriction_expires_and_same_no_shows_do_not_retrigger(client, db, world, fake_clock):
    cafe, staff, _ = world
    student = make_student(db)
    for day in (1, 2, 3):
        no_show_on(client, db, world, fake_clock, student, day)
    assert len(restrictions(db, student)) == 1
    # 7 gün + 1 dk sonra: aynı 3 no-show hâlâ 30 günlük pencerede ama yeni yasak DOĞURMAZ
    fake_clock.set_istanbul(2026, 12, 10, 19, 25)
    run_maintenance(fake_clock.now)
    listing = open_listing(db, cafe, staff, fake_clock)
    r = reserve(client, student, listing)
    assert r.status_code == 201, r.text
    assert len(restrictions(db, student)) == 1
    st = client.get("/api/v1/me/no-show", headers=token(student)).json()
    assert st["count"] == 0 and st["restriction"] is None  # sayaç sıfırdan başlar


def test_new_no_shows_after_restriction_can_restrict_again(client, db, world, fake_clock):
    student = make_student(db)
    for day in (1, 2, 3):
        no_show_on(client, db, world, fake_clock, student, day)
    for day in (11, 12, 13):
        no_show_on(client, db, world, fake_clock, student, day)
    rs = sorted(restrictions(db, student), key=lambda x: x.starts_at)
    assert len(rs) == 2 and rs[1].no_show_count == 3


def test_suspended_meal_not_blocked_by_restriction(client, db, world, fake_clock):
    from tests.test_support import approve_direct, claim, donate

    cafe, _, admin = world
    student = make_student(db)
    for day in (1, 2, 3):
        no_show_on(client, db, world, fake_clock, student, day)
    assert len(restrictions(db, student)) == 1
    donate(client, admin, meals=1)
    approve_direct(db, student)
    r = claim(client, student, cafe)
    assert r.status_code == 201, r.text


def test_expired_suspended_claim_is_not_a_no_show(client, db, world, fake_clock):
    from tests.test_support import approve_direct, claim, donate

    cafe, _, admin = world
    student = make_student(db)
    donate(client, admin, meals=3)
    approve_direct(db, student)
    for _ in range(3):
        assert claim(client, student, cafe).status_code == 201
        fake_clock.advance(minutes=16)
        run_maintenance(fake_clock.now)
    assert abuse.status_for(db, student.id).count == 0
    assert restrictions(db, student) == []


def test_inline_expiry_on_reserve_applies_restriction(client, db, world, fake_clock):
    """Zamanlayıcı çalışmadan da (satır içi süre aşımı) 3. no-show kısıtlamayı tetikler."""
    cafe, staff, _ = world
    student = make_student(db)
    no_show_on(client, db, world, fake_clock, student, 1)
    no_show_on(client, db, world, fake_clock, student, 2)
    fake_clock.set_istanbul(2026, 12, 3, 19, 5)
    listing = open_listing(db, cafe, staff, fake_clock)
    assert reserve(client, student, listing).status_code == 201
    fake_clock.advance(minutes=16)  # zamanlayıcı ÇALIŞMIYOR
    resp = reserve(client, student, open_listing(db, cafe, staff, fake_clock))
    assert resp.status_code == 403 and resp.json()["code"] == "reservation_restricted"
    assert len(restrictions(db, student)) == 1  # 403 dönse de kısıtlama kaydedildi


def test_evaluate_is_idempotent_and_concurrency_safe(client, db, world, fake_clock):
    student = make_student(db)
    no_show_on(client, db, world, fake_clock, student, 1)
    no_show_on(client, db, world, fake_clock, student, 2)
    # 3. no-show'u doğrudan oluştur, sonra iki eşzamanlı değerlendirme
    cafe, staff, _ = world
    listing = open_listing(db, cafe, staff, fake_clock)
    db.add(
        Reservation(
            listing_id=listing.id,
            student_id=student.id,
            status=ReservationStatus.EXPIRED,
            normal_price_snapshot=Decimal("100"),
            price_snapshot=Decimal("40"),
            reserved_at=fake_clock.now - timedelta(minutes=20),
            expires_at=fake_clock.now - timedelta(minutes=5),
        )
    )
    db.commit()
    barrier = threading.Barrier(4)
    results = []

    def worker():
        s = SessionLocal()
        try:
            barrier.wait()
            results.append(abuse.evaluate(s, [student.id], fake_clock.now))
            s.commit()
        finally:
            s.close()

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [0, 0, 0, 1]
    assert len(restrictions(db, student)) == 1
    run_maintenance(fake_clock.now)
    assert len(restrictions(db, student)) == 1


def test_reservation_expires_only_once(client, db, world, fake_clock):
    """Aynı rezervasyon iki kez no-show sayılmaz: zamanlayıcı tekrar çalışınca değişiklik yok."""
    student = make_student(db)
    no_show_on(client, db, world, fake_clock, student, 1)
    for _ in range(3):
        run_maintenance(fake_clock.now)
    assert abuse.status_for(db, student.id).count == 1
    n = db.scalar(select(func.count()).where(AuditLog.action == "RESERVATION_EXPIRED"))
    assert n == 1


def test_me_endpoint_includes_no_show_and_restriction(client, db, world, fake_clock):
    student = make_student(db)
    for day in (1, 2, 3):
        no_show_on(client, db, world, fake_clock, student, day)
    me = client.get(f"{RES}/me", headers=token(student)).json()
    ns = me["no_show"]
    assert ns["restriction"] is not None
    assert ns["restriction"]["no_show_count"] == 3
    assert ns["restriction"]["ends_at"].startswith("2026-12-10")


# ------------------------------------------------------------------ yönetici


def test_admin_excuse_and_lift(client, db, world, fake_clock):
    cafe, staff, admin = world
    student = make_student(db)
    ids = [no_show_on(client, db, world, fake_clock, student, d) for d in (1, 2, 3)]
    view = client.get(f"{A}/users/{student.id}/no-shows", headers=token(admin)).json()
    assert len(view["no_shows"]) == 3 and view["restrictions"][0]["active"] is True
    # Düzeltme: not zorunlu
    r = client.post(f"{A}/reservations/{ids[0]}/excuse", headers=token(admin), json={"note": ""})
    assert r.status_code == 422
    r = client.post(
        f"{A}/reservations/{ids[0]}/excuse",
        headers=token(admin),
        json={"note": "Yemekhane erken kapandı"},
    )
    assert r.status_code == 200
    assert [x["excused"] for x in r.json()["no_shows"] if x["reservation_id"] == ids[0]] == [True]
    # İki kez düzeltilemez
    r2 = client.post(
        f"{A}/reservations/{ids[0]}/excuse", headers=token(admin), json={"note": "Tekrar"}
    )
    assert r2.status_code == 409 and r2.json()["code"] == "already_excused"
    # Kısıtlama düzeltmeyle otomatik kalkmaz
    assert r.json()["restrictions"][0]["active"] is True
    rid = r.json()["restrictions"][0]["id"]
    r3 = client.post(
        f"{A}/restrictions/{rid}/lift",
        headers=token(admin),
        json={"note": "Düzeltme sonrası kaldırıldı"},
    )
    assert r3.status_code == 200 and r3.json()["restrictions"][0]["active"] is False
    assert (
        client.post(
            f"{A}/restrictions/{rid}/lift", headers=token(admin), json={"note": "Tekrar"}
        ).status_code
        == 409
    )
    # Öğrenci yeniden rezervasyon yapabilir
    fake_clock.advance(hours=1)
    assert reserve(client, student, open_listing(db, cafe, staff, fake_clock)).status_code == 201
    actions = set(db.scalars(select(AuditLog.action)).all())
    assert {"NO_SHOW_EXCUSED", "RESTRICTION_LIFTED"} <= actions


def test_excuse_only_for_expired_reservations(client, db, world, fake_clock):
    cafe, staff, admin = world
    student = make_student(db)
    listing = open_listing(db, cafe, staff, fake_clock)
    rid = reserve(client, student, listing).json()["id"]
    r = client.post(
        f"{A}/reservations/{rid}/excuse", headers=token(admin), json={"note": "Deneme notu"}
    )
    assert r.status_code == 409 and r.json()["code"] == "not_a_no_show"


def test_no_show_admin_endpoints_require_admin(client, db, world):
    _, staff, _ = world
    student = make_student(db)
    for who in (staff, student):
        assert client.get(f"{A}/users/{student.id}/no-shows", headers=token(who)).status_code == 403
