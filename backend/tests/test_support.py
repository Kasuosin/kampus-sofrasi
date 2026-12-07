"""S4: Askıda Öğün başvurusu, havuz, servis saatleri, QR teslimat, damgalanmayı önleme, yönetici."""

import threading
from datetime import date, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.jobs.maintenance import run_maintenance
from app.main import app
from app.models import (
    AuditLog,
    CafeteriaServiceWindow,
    ClaimStatus,
    QrToken,
    SupportApplication,
    SupportApplicationStatus,
    SuspendedMeal,
    SuspendedMealClaim,
    SuspendedMealStatus,
    UserRole,
)
from tests.factories import make_cafeteria, make_listing, make_staff, make_student, token, tr

S = "/api/v1/support"
A = "/api/v1/admin"
VERIFY = "/api/v1/staff/deliveries/verify"


@pytest.fixture
def world(db, fake_clock):
    """12:30 TR; yemekhanenin servis saatleri 11:30–14:00 ve 17:00–19:30; havuzda 5 öğün."""
    fake_clock.set_istanbul(2026, 12, 7, 12, 30)
    cafe = make_cafeteria(db)
    db.add_all(
        [
            CafeteriaServiceWindow(
                cafeteria_id=cafe.id, label="Öğle", start_time=time(11, 30), end_time=time(14, 0)
            ),
            CafeteriaServiceWindow(
                cafeteria_id=cafe.id, label="Akşam", start_time=time(17, 0), end_time=time(19, 30)
            ),
        ]
    )
    db.commit()
    staff = make_staff(db, cafeterias=[cafe])
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    return cafe, staff, admin


def donate(client, admin, meals=5, **extra):
    r = client.post(f"{A}/donations", headers=token(admin), json={"meal_count": meals, **extra})
    assert r.status_code == 201, r.text
    return r.json()


def approve_direct(db, student, until=date(2027, 1, 31)):
    db.add(
        SupportApplication(
            student_id=student.id,
            status=SupportApplicationStatus.APPROVED,
            submitted_at=func.now(),
            decided_at=func.now(),
            valid_until=until,
        )
    )
    db.commit()


def claim(client, student, cafe):
    return client.post(f"{S}/claims", headers=token(student), json={"cafeteria_id": str(cafe.id)})


def claim_qr(client, student, claim_id):
    r = client.get(f"{S}/claims/{claim_id}/qr", headers=token(student))
    assert r.status_code == 200, r.text
    return r.json()


def verify(client, staff, cafe, code):
    return client.post(
        VERIFY, headers=token(staff), json={"cafeteria_id": str(cafe.id), "code": code}
    )


def pool(db) -> dict:
    rows = dict(
        db.execute(select(SuspendedMeal.status, func.count()).group_by(SuspendedMeal.status)).all()
    )
    return {s.value: rows.get(s, 0) for s in SuspendedMealStatus}


# =============================================================================== başvurular


def test_student_applies_and_tracks_status(client, db, world):
    student = make_student(db)
    r = client.post(
        f"{S}/applications", headers=token(student), json={"statement": "Burs ödemem gecikti."}
    )
    assert r.status_code == 201 and r.json()["status"] == "PENDING"
    me = client.get(f"{S}/me", headers=token(student)).json()
    assert me["applications"][0]["statement"] == "Burs ödemem gecikti."  # kendi gerekçesi
    assert me["eligible_until"] is None
    # Gerekçe metni işlem kaydına yazılmaz
    for log in db.scalars(select(AuditLog)).all():
        assert "Burs" not in str(log.details)


def test_only_one_active_application(client, db, world):
    student = make_student(db)
    assert client.post(f"{S}/applications", headers=token(student), json={}).status_code == 201
    r = client.post(f"{S}/applications", headers=token(student), json={})
    assert r.status_code == 409 and r.json()["code"] == "active_application_exists"


def test_concurrent_applications_only_one_created(db, world):
    student = make_student(db)
    results, barrier = [], threading.Barrier(5)

    def worker():
        barrier.wait()
        with TestClient(app) as c:
            results.append(c.post(f"{S}/applications", headers=token(student), json={}).status_code)

    threads = [threading.Thread(target=worker) for _ in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == [201, 409, 409, 409, 409]


def test_admin_list_hides_statement_detail_shows_and_logs_view(client, db, world):
    _, _, admin = world
    student = make_student(db)
    client.post(f"{S}/applications", headers=token(student), json={"statement": "Gizli gerekçe"})
    rows = client.get(f"{A}/support-applications?status=PENDING", headers=token(admin)).json()
    assert len(rows) == 1 and rows[0]["has_statement"] is True
    assert "statement" not in rows[0] and "Gizli" not in str(rows)
    detail = client.get(f"{A}/support-applications/{rows[0]['id']}", headers=token(admin)).json()
    assert detail["statement"] == "Gizli gerekçe"
    assert db.scalar(select(AuditLog).where(AuditLog.action == "SUPPORT_APPLICATION_VIEWED"))


def test_approve_defaults_to_academic_term_end_and_custom_date(client, db, world):
    _, _, admin = world
    a, b = make_student(db, "9990000001"), make_student(db, "9990000002")
    ida = client.post(f"{S}/applications", headers=token(a), json={}).json()["id"]
    idb = client.post(f"{S}/applications", headers=token(b), json={}).json()["id"]
    r = client.post(f"{A}/support-applications/{ida}/approve", headers=token(admin), json={})
    assert r.status_code == 200 and r.json()["valid_until"] == "2027-01-31"
    r = client.post(
        f"{A}/support-applications/{idb}/approve",
        headers=token(admin),
        json={"valid_until": "2026-12-20"},
    )
    assert r.json()["valid_until"] == "2026-12-20"
    assert client.get(f"{S}/me", headers=token(b)).json()["eligible_until"] == "2026-12-20"
    # Tekrar karar verilemez
    r = client.post(f"{A}/support-applications/{ida}/reject", headers=token(admin), json={})
    assert r.status_code == 409


def test_approve_with_past_date_rejected(client, db, world):
    _, _, admin = world
    sid = client.post(f"{S}/applications", headers=token(make_student(db)), json={}).json()["id"]
    r = client.post(
        f"{A}/support-applications/{sid}/approve",
        headers=token(admin),
        json={"valid_until": "2026-12-06"},
    )
    assert r.status_code == 422


def test_academic_term_end_setting_drives_default(client, db, world):
    _, _, admin = world
    r = client.patch(
        f"{A}/settings", headers=token(admin), json={"values": {"academic_term_end": "2027-06-15"}}
    )
    assert r.status_code == 200
    sid = client.post(f"{S}/applications", headers=token(make_student(db)), json={}).json()["id"]
    r = client.post(f"{A}/support-applications/{sid}/approve", headers=token(admin), json={})
    assert r.json()["valid_until"] == "2027-06-15"
    for bad in ["2026-01-01", "15.06.2027", 20270615]:
        r = client.patch(
            f"{A}/settings", headers=token(admin), json={"values": {"academic_term_end": bad}}
        )
        assert r.status_code == 422, bad


def test_reject_and_reapply_history_kept(client, db, world, fake_clock):
    _, _, admin = world
    student = make_student(db)
    sid = client.post(f"{S}/applications", headers=token(student), json={}).json()["id"]
    client.post(
        f"{A}/support-applications/{sid}/reject", headers=token(admin), json={"note": "Eksik bilgi"}
    )
    me = client.get(f"{S}/me", headers=token(student)).json()
    assert me["applications"][0]["status"] == "REJECTED"
    assert me["applications"][0]["decision_note"] == "Eksik bilgi"
    fake_clock.advance(minutes=1)
    assert client.post(f"{S}/applications", headers=token(student), json={}).status_code == 201
    statuses = [
        a["status"] for a in client.get(f"{S}/me", headers=token(student)).json()["applications"]
    ]
    assert statuses == ["PENDING", "REJECTED"]  # geçmiş korunur


def test_approval_expires_automatically_and_student_can_reapply(client, db, world, fake_clock):
    cafe, _, admin = world
    student = make_student(db)
    approve_direct(db, student, until=date(2026, 12, 7))
    donate(client, admin)
    fake_clock.set_istanbul(2026, 12, 8, 12, 0)  # ertesi gün
    result = run_maintenance(fake_clock.now)
    assert result["approvals_expired"] == 1
    assert db.scalar(select(SupportApplication.status)) == SupportApplicationStatus.EXPIRED
    r = claim(client, student, cafe)
    assert r.status_code == 403 and r.json()["code"] == "not_eligible"
    assert client.post(f"{S}/applications", headers=token(student), json={}).status_code == 201


def test_approval_valid_through_its_last_day(client, db, world):
    cafe, _, admin = world
    student = make_student(db)
    approve_direct(db, student, until=date(2026, 12, 7))  # bugün son gün
    donate(client, admin)
    assert claim(client, student, cafe).status_code == 201


# =============================================================================== havuz ve talep


def test_claim_requires_approval(client, db, world):
    cafe, _, admin = world
    donate(client, admin)
    r = claim(client, make_student(db), cafe)
    assert r.status_code == 403 and r.json()["code"] == "not_eligible"


def test_donation_adds_units_and_pool_is_consistent(client, db, world):
    _, _, admin = world
    s = client.post(
        f"{A}/sponsors", headers=token(admin), json={"name": "Örnek Derneği", "type": "CORPORATE"}
    ).json()
    d = donate(client, admin, meals=7, sponsor_id=s["id"], amount_tl="1050.00")
    assert d["sponsor_name"] == "Örnek Derneği" and d["meal_count"] == 7
    donate(client, admin, meals=3)  # anonim
    assert pool(db) == {"AVAILABLE": 10, "ALLOCATED": 0, "USED": 0}
    p = client.get(f"{A}/suspended-meals/pool", headers=token(admin)).json()
    assert p == {"available": 10, "allocated": 0, "distributed": 0}
    log = db.scalar(select(AuditLog).where(AuditLog.action == "DONATION_RECORDED"))
    assert log.details["meal_count"] == 7


def test_anonymous_sponsor_name_hidden_in_donation_list(client, db, world):
    _, _, admin = world
    s = client.post(
        f"{A}/sponsors",
        headers=token(admin),
        json={"name": "Gizli Kişi", "type": "INDIVIDUAL", "is_anonymous": True},
    ).json()
    donate(client, admin, meals=1, sponsor_id=s["id"])
    rows = client.get(f"{A}/donations", headers=token(admin)).json()
    assert rows[0]["sponsor_name"] == "Anonim bağışçı"


@pytest.mark.parametrize(
    "body", [{"meal_count": 0}, {"meal_count": 10001}, {"meal_count": 1, "amount_tl": "-5"}]
)
def test_invalid_donations_rejected(client, db, world, body):
    _, _, admin = world
    assert client.post(f"{A}/donations", headers=token(admin), json=body).status_code == 422


def test_empty_pool_cannot_distribute(client, db, world):
    cafe, _, _ = world
    student = make_student(db)
    approve_direct(db, student)
    r = claim(client, student, cafe)
    assert r.status_code == 409 and r.json()["code"] == "pool_empty"
    assert db.scalar(select(func.count()).select_from(SuspendedMealClaim)) == 0
    me = client.get(f"{S}/me", headers=token(student)).json()
    assert me["pool_has_meals"] is False


def test_claim_allocates_unit_and_creates_qr(client, db, world):
    cafe, _, admin = world
    donate(client, admin, meals=2)
    student = make_student(db)
    approve_direct(db, student)
    r = claim(client, student, cafe)
    assert r.status_code == 201
    c = r.json()
    assert c["status"] == "CLAIMED" and c["cafeteria_name"] == "Örnek Yemekhane A"
    assert pool(db) == {"AVAILABLE": 1, "ALLOCATED": 1, "USED": 0}
    qr = claim_qr(client, student, c["id"])
    assert qr["qr_payload"].startswith("YD1.") and "9990000001" not in qr["qr_payload"]
    me = client.get(f"{S}/me", headers=token(student)).json()
    assert me["active_claim"]["id"] == c["id"] and me["pool_has_meals"] is True
    assert "available" not in me  # öğrenciye havuz SAYISI gösterilmez


def test_service_hours_enforced(client, db, world, fake_clock):
    cafe, _, admin = world
    donate(client, admin)
    student = make_student(db)
    approve_direct(db, student)
    fake_clock.set_istanbul(2026, 12, 7, 15, 0)  # öğle ile akşam arası
    r = claim(client, student, cafe)
    assert r.status_code == 409 and r.json()["code"] == "outside_service_hours"
    assert "11:30–14:00" in r.json()["detail"] and "17:00–19:30" in r.json()["detail"]
    fake_clock.set_istanbul(2026, 12, 7, 14, 0)  # bitiş anı dahil değil
    assert claim(client, student, cafe).status_code == 409
    fake_clock.set_istanbul(2026, 12, 7, 17, 0)
    assert claim(client, student, cafe).status_code == 201


def test_claim_expiry_capped_at_service_window_end(client, db, world, fake_clock):
    cafe, _, admin = world
    donate(client, admin)
    student = make_student(db)
    approve_direct(db, student)
    fake_clock.set_istanbul(2026, 12, 7, 13, 55)
    c = claim(client, student, cafe).json()
    from datetime import datetime

    assert datetime.fromisoformat(c["expires_at"]) == tr(2026, 12, 7, 14, 0)


def test_cafeteria_without_service_windows_rejects(client, db, world):
    _, _, admin = world
    other = make_cafeteria(db, name="Saatsiz Yemekhane")
    donate(client, admin)
    student = make_student(db)
    approve_direct(db, student)
    r = claim(client, student, other)
    assert r.status_code == 409 and "tanımlı değil" in r.json()["detail"]


def test_daily_limit_one_meal(client, db, world):
    cafe, staff, admin = world
    donate(client, admin, meals=3)
    student = make_student(db)
    approve_direct(db, student)
    c = claim(client, student, cafe).json()
    assert (
        verify(client, staff, cafe, claim_qr(client, student, c["id"])["qr_payload"]).status_code
        == 200
    )
    r = claim(client, student, cafe)
    assert r.status_code == 429 and r.json()["code"] == "daily_limit_reached"


def test_expired_or_cancelled_claim_does_not_use_daily_limit(client, db, world, fake_clock):
    cafe, _, admin = world
    donate(client, admin, meals=3)
    student = make_student(db)
    approve_direct(db, student)
    c = claim(client, student, cafe).json()
    assert client.post(f"{S}/claims/{c['id']}/cancel", headers=token(student)).status_code == 204
    claim(client, student, cafe)
    fake_clock.advance(minutes=16)
    assert claim(client, student, cafe).status_code == 201  # süresi dolan sayılmadı
    assert pool(db) == {"AVAILABLE": 2, "ALLOCATED": 1, "USED": 0}


def test_only_one_active_claim(client, db, world):
    cafe, _, admin = world
    donate(client, admin, meals=3)
    student = make_student(db)
    approve_direct(db, student)
    claim(client, student, cafe)
    r = claim(client, student, cafe)
    assert r.status_code == 409 and r.json()["code"] == "active_claim_exists"


def test_cancel_returns_meal_and_revokes_qr(client, db, world):
    cafe, staff, admin = world
    donate(client, admin, meals=1)
    student = make_student(db)
    approve_direct(db, student)
    c = claim(client, student, cafe).json()
    payload = claim_qr(client, student, c["id"])["qr_payload"]
    client.post(f"{S}/claims/{c['id']}/cancel", headers=token(student))
    assert pool(db)["AVAILABLE"] == 1
    r = verify(client, staff, cafe, payload)
    assert r.status_code == 410 and r.json()["code"] == "reservation_cancelled"
    assert db.scalar(select(QrToken.revoked_at).where(QrToken.claim_id == c["id"]))


def test_expired_claim_returns_meal_via_job_and_qr_rejected(client, db, world, fake_clock):
    cafe, staff, admin = world
    donate(client, admin, meals=1)
    student = make_student(db)
    approve_direct(db, student)
    c = claim(client, student, cafe).json()
    payload = claim_qr(client, student, c["id"])["qr_payload"]
    fake_clock.advance(minutes=15)
    assert run_maintenance(fake_clock.now)["claims_expired"] == 1
    assert pool(db)["AVAILABLE"] == 1
    assert verify(client, staff, cafe, payload).json()["code"] == "qr_expired"
    # no-show sayılmaz: askıda öğün süre aşımı rezervasyonlardan tamamen ayrıdır
    assert db.scalar(select(SuspendedMealClaim.status)) == ClaimStatus.EXPIRED


def test_expired_claim_rejected_inline_before_job(client, db, world, fake_clock):
    cafe, staff, admin = world
    donate(client, admin, meals=1)
    student = make_student(db)
    approve_direct(db, student)
    c = claim(client, student, cafe).json()
    code = claim_qr(client, student, c["id"])["manual_code"]
    fake_clock.advance(minutes=20)
    assert verify(client, staff, cafe, code).status_code == 410
    assert pool(db)["AVAILABLE"] == 1


# =============================================================================== QR teslimat


def test_claim_qr_delivery_and_double_use_blocked(client, db, world):
    cafe, staff, admin = world
    donate(client, admin, meals=2)
    student = make_student(db)
    approve_direct(db, student)
    c = claim(client, student, cafe).json()
    qr = claim_qr(client, student, c["id"])
    assert verify(client, staff, cafe, qr["manual_code"]).status_code == 200
    r = verify(client, staff, cafe, qr["qr_payload"])
    assert r.status_code == 409 and r.json()["code"] == "qr_already_used"
    assert pool(db) == {"AVAILABLE": 1, "ALLOCATED": 0, "USED": 1}
    assert db.scalar(select(SuspendedMealClaim.status)) == ClaimStatus.USED
    r = client.get(f"{S}/claims/{c['id']}/qr", headers=token(student))
    assert r.status_code == 410
    assert client.get(f"{S}/me", headers=token(student)).json()["last_claim"]["status"] == "USED"


def test_claim_qr_wrong_cafeteria(client, db, world):
    cafe, _, admin = world
    other = make_cafeteria(db, name="Örnek Yemekhane B")
    staff_b = make_staff(db, email="b@example.edu.tr", cafeterias=[other])
    donate(client, admin, meals=1)
    student = make_student(db)
    approve_direct(db, student)
    c = claim(client, student, cafe).json()
    r = verify(client, staff_b, other, claim_qr(client, student, c["id"])["qr_payload"])
    assert r.status_code == 409 and r.json()["code"] == "wrong_cafeteria"


def test_staff_cannot_distinguish_support_from_discounted(client, db, world, fake_clock):
    """Görevli yanıtı ve geçmişi iki tür için birebir aynı yapıda/metinde olmalı."""
    cafe, staff, admin = world
    donate(client, admin, meals=1)
    supported = make_student(db, "9990000001")
    approve_direct(db, supported)
    regular = make_student(db, "9990000002")
    listing = make_listing(
        db, cafe, staff, start=fake_clock.now, end=fake_clock.now + timedelta(hours=1)
    )
    rid = client.post(
        "/api/v1/reservations", headers=token(regular), json={"listing_id": str(listing.id)}
    ).json()["id"]
    res_qr = client.get(f"/api/v1/reservations/{rid}/qr", headers=token(regular)).json()
    cid = claim(client, supported, cafe).json()["id"]
    sup_qr = claim_qr(client, supported, cid)

    a = verify(client, staff, cafe, res_qr["qr_payload"]).json()
    b = verify(client, staff, cafe, sup_qr["qr_payload"]).json()
    strip = lambda d: {k: v for k, v in d.items() if k not in ("delivery_id", "delivered_at")}  # noqa: E731
    assert strip(a) == strip(b)  # aynı alanlar, aynı mesaj
    for text in ("askıda", "Askıda", "ücretsiz", "0.00", "40.00", "Kuru fasulye"):
        assert text not in str(a) + str(b)

    # Tekrar okutma hataları da aynı
    e1 = verify(client, staff, cafe, res_qr["qr_payload"]).json()
    e2 = verify(client, staff, cafe, sup_qr["qr_payload"]).json()
    assert e1["code"] == e2["code"] and e1["detail"][:30] == e2["detail"][:30]

    hist = client.get(
        f"/api/v1/staff/deliveries?cafeteria_id={cafe.id}", headers=token(staff)
    ).json()
    assert len(hist) == 2 and {tuple(sorted(h)) for h in hist} == {
        ("delivered_at", "delivered_by", "delivery_id")
    }


def test_concurrent_claims_never_exceed_pool(db, world):
    cafe, _, _ = world
    from app.services import support as support_service

    students = [make_student(db, f"99900080{i:02d}") for i in range(10)]
    for s in students:
        approve_direct(db, s)
    a = make_staff(db, email="admin2@example.edu.tr", role=UserRole.ADMIN)
    support_service.record_donation(db, a, None, 3, None, None, None, None)
    results, barrier = [], threading.Barrier(10)

    def worker(i):
        barrier.wait()
        with TestClient(app) as c:
            results.append(claim(c, students[i], cafe).status_code)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results.count(201) == 3 and results.count(409) == 7
    assert pool(db) == {"AVAILABLE": 0, "ALLOCATED": 3, "USED": 0}
    units = db.scalars(select(SuspendedMealClaim.suspended_meal_id)).all()
    assert len(units) == len(set(units)) == 3  # bir öğün iki kişiye verilmedi


def test_same_student_parallel_claims_one_wins(client, db, world):
    cafe, _, admin = world
    donate(client, admin, meals=5)
    student = make_student(db)
    approve_direct(db, student)
    results, barrier = [], threading.Barrier(5)

    def worker():
        barrier.wait()
        with TestClient(app) as c:
            results.append(claim(c, student, cafe).status_code)

    threads = [threading.Thread(target=worker) for _ in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results.count(201) == 1
    assert pool(db)["ALLOCATED"] == 1


def test_concurrent_scan_of_claim_qr_one_delivery(client, db, world):
    cafe, staff, admin = world
    donate(client, admin, meals=1)
    student = make_student(db)
    approve_direct(db, student)
    payload = claim_qr(client, student, claim(client, student, cafe).json()["id"])["qr_payload"]
    results, barrier = [], threading.Barrier(6)

    def worker():
        barrier.wait()
        with TestClient(app) as c:
            results.append(verify(c, staff, cafe, payload).status_code)

    threads = [threading.Thread(target=worker) for _ in range(6)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(results) == [200] + [409] * 5
    assert pool(db) == {"AVAILABLE": 0, "ALLOCATED": 0, "USED": 1}


# =============================================================================== yönetici


def test_service_windows_admin(client, db, world):
    cafe, staff, admin = world
    url = f"{A}/cafeterias/{cafe.id}/service-windows"
    r = client.put(
        url,
        headers=token(admin),
        json={
            "windows": [
                {"label": "Akşam", "start_time": "17:00", "end_time": "19:30"},
                {"label": "Öğle", "start_time": "11:30", "end_time": "14:00"},
            ]
        },
    )
    assert r.status_code == 200
    assert [w["start_time"] for w in r.json()["service_windows"]] == ["11:30:00", "17:00:00"]
    bad = [
        [{"start_time": "14:00", "end_time": "13:00"}],
        [
            {"start_time": "11:00", "end_time": "13:00"},
            {"start_time": "12:30", "end_time": "14:00"},
        ],
    ]
    for windows in bad:
        assert client.put(url, headers=token(admin), json={"windows": windows}).status_code == 422
    assert client.put(url, headers=token(staff), json={"windows": []}).status_code == 403
    assert (
        client.put(url, headers=token(admin), json={"windows": []}).json()["service_windows"] == []
    )


def test_admin_support_endpoints_require_admin(client, db, world):
    _, staff, _ = world
    student = make_student(db)
    for user in (student, staff):
        h = token(user)
        assert client.get(f"{A}/support-applications", headers=h).status_code == 403
        assert client.post(f"{A}/donations", headers=h, json={"meal_count": 1}).status_code == 403
        assert client.get(f"{A}/suspended-meals/pool", headers=h).status_code == 403
        assert client.get(f"{A}/stats/overview", headers=h).status_code == 403
        assert client.get(f"{A}/users", headers=h).status_code == 403
    assert client.post(f"{S}/applications", headers=token(staff), json={}).status_code == 403


def test_student_cannot_see_other_students_applications(client, db, world):
    a, b = make_student(db, "9990000001"), make_student(db, "9990000002")
    client.post(f"{S}/applications", headers=token(a), json={"statement": "A'nın gerekçesi"})
    me_b = client.get(f"{S}/me", headers=token(b)).json()
    assert me_b["applications"] == [] and "A'nın" not in str(me_b)


def test_stats_overview_separates_support_and_discounted(client, db, world, fake_clock):
    cafe, staff, admin = world
    donate(client, admin, meals=4, amount_tl="600.00")
    supported = make_student(db, "9990000001")
    approve_direct(db, supported)
    regular = make_student(db, "9990000002")
    client.post(f"{S}/applications", headers=token(make_student(db, "9990000003")), json={})
    listing = make_listing(
        db, cafe, staff, start=fake_clock.now, end=fake_clock.now + timedelta(hours=1)
    )
    rid = client.post(
        "/api/v1/reservations", headers=token(regular), json={"listing_id": str(listing.id)}
    ).json()["id"]
    verify(
        client,
        staff,
        cafe,
        client.get(f"/api/v1/reservations/{rid}/qr", headers=token(regular)).json()["qr_payload"],
    )
    cid = claim(client, supported, cafe).json()["id"]
    verify(client, staff, cafe, claim_qr(client, supported, cid)["qr_payload"])

    s = client.get(f"{A}/stats/overview", headers=token(admin)).json()
    assert s["donations"] == {"count": 1, "meals": 4, "amount_tl": "600.00"}
    assert s["pool"] == {"available": 3, "allocated": 0, "distributed": 1}
    assert s["applications"]["pending"] == 1 and s["applications"]["approved_active"] == 1
    cafe_row = next(c for c in s["by_cafeteria"] if c["cafeteria_id"] == str(cafe.id))
    assert (cafe_row["suspended_meals"], cafe_row["discounted_meals"]) == (1, 1)
    this_month = s["monthly"][-1]
    assert this_month["month"] == "2026-12"
    assert (this_month["suspended_meals"], this_month["discounted_meals"]) == (1, 1)
    # Tutarlılık: bağışlanan = kullanılabilir + ayrılmış + dağıtılan
    assert s["donations"]["meals"] == sum(s["pool"].values())


# =============================================================================== kullanıcı yönetimi


def test_create_staff_with_unknown_password_and_assign(client, db, world, outbox):
    cafe, _, admin = world
    r = client.post(
        f"{A}/staff",
        headers=token(admin),
        json={
            "full_name": "Yeni Görevli",
            "email": "Yeni.Gorevli@example.edu.tr",
            "cafeteria_ids": [str(cafe.id)],
        },
    )
    assert r.status_code == 201
    staff = r.json()
    assert staff["email"] == "yeni.gorevli@example.edu.tr"
    assert staff["cafeteria_ids"] == [str(cafe.id)]
    # Kimse parolayı bilmez → parola sıfırlama ile belirlenir
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"username": "yeni.gorevli@example.edu.tr", "password": "Guclu-Parola-2026"},
        ).status_code
        == 401
    )
    client.post(
        "/api/v1/auth/password-reset/request", json={"username": "yeni.gorevli@example.edu.tr"}
    )
    client.post(
        "/api/v1/auth/password-reset/confirm",
        json={
            "username": "yeni.gorevli@example.edu.tr",
            "code": outbox.last_code(),
            "new_password": "Gorevli-Yeni-Parola-1",
        },
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"username": "yeni.gorevli@example.edu.tr", "password": "Gorevli-Yeni-Parola-1"},
        ).status_code
        == 200
    )
    dup = client.post(
        f"{A}/staff",
        headers=token(admin),
        json={"full_name": "Kopya", "email": "yeni.gorevli@example.edu.tr"},
    )
    assert dup.status_code == 409


def test_update_staff(client, db, world):
    _, staff, admin = world
    r = client.patch(
        f"{A}/staff/{staff.id}", headers=token(admin), json={"full_name": "Ad Değişti"}
    )
    assert r.status_code == 200 and r.json()["display_name"] == "Ad Değişti"
    student = make_student(db)
    assert (
        client.patch(
            f"{A}/staff/{student.id}", headers=token(admin), json={"full_name": "X Y"}
        ).status_code
        == 404
    )


def test_suspend_and_activate_student(client, db, world):
    _, _, admin = world
    student = make_student(db)
    h = token(student)
    assert client.get("/api/v1/auth/me", headers=h).status_code == 200
    r = client.post(
        f"{A}/users/{student.id}/suspend",
        headers=token(admin),
        json={"reason": "Kural ihlali incelemesi"},
    )
    assert r.status_code == 200 and r.json()["status"] == "SUSPENDED"
    assert client.get("/api/v1/auth/me", headers=h).status_code == 401  # oturum anında bitti
    assert (
        client.post(
            f"{A}/users/{student.id}/suspend", headers=token(admin), json={"reason": "tekrar"}
        ).status_code
        == 409
    )
    r = client.post(f"{A}/users/{student.id}/activate", headers=token(admin))
    assert r.json()["status"] == "ACTIVE"
    logs = client.get(f"{A}/users/{student.id}/audit-logs", headers=token(admin)).json()
    assert {"USER_SUSPENDED", "USER_ACTIVATED"} <= {log["action"] for log in logs}
    assert (
        next(lg for lg in logs if lg["action"] == "USER_SUSPENDED")["actor_name"] == "Görevli Test"
    )


def test_admin_cannot_be_suspended(client, db, world):
    _, _, admin = world
    other_admin = make_staff(db, email="admin3@example.edu.tr", role=UserRole.ADMIN)
    for target in (admin, other_admin):
        r = client.post(
            f"{A}/users/{target.id}/suspend", headers=token(admin), json={"reason": "deneme"}
        )
        assert r.status_code == 403


def test_user_search(client, db, world):
    _, _, admin = world
    make_student(db, "9990000123")
    rows = client.get(f"{A}/users?role=student&q=000123", headers=token(admin)).json()
    assert len(rows) == 1 and rows[0]["student_no"] == "9990000123"
    staff_rows = client.get(f"{A}/users?role=staff", headers=token(admin)).json()
    assert staff_rows[0]["cafeteria_ids"]


def test_global_audit_log_filter(client, db, world):
    _, _, admin = world
    donate(client, admin, meals=1)
    rows = client.get(f"{A}/audit-logs?action=DONATION_RECORDED", headers=token(admin)).json()
    assert len(rows) == 1 and rows[0]["details"]["meal_count"] == 1


def test_qr_check_constraint_requires_exactly_one_subject(db, world):
    """Veritabanı: QR ya rezervasyona ya talebe bağlı olmalı."""
    import sqlalchemy.exc

    cafe, _, _ = world
    with pytest.raises(sqlalchemy.exc.IntegrityError):
        db.add(
            QrToken(
                kind="SUSPENDED_MEAL",
                cafeteria_id=cafe.id,
                nonce="x" * 32,
                token_hash="a" * 64,
                manual_code_hash="b" * 64,
                expires_at=func.now(),
            )
        )
        db.flush()
    db.rollback()
