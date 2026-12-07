"""S3: QR oluşturma, doğrulama, teslimat, eşzamanlılık ve yetki."""

import hashlib
import threading

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.jobs.maintenance import run_maintenance
from app.main import app
from app.models import AuditLog, MealListing, QrToken, Reservation, ReservationStatus, UserRole
from app.services.qr import MAX_FAILED_VERIFICATIONS
from tests.factories import (
    assert_invariant,
    make_cafeteria,
    make_listing,
    make_staff,
    make_student,
    token,
    tr,
)

VERIFY = "/api/v1/staff/deliveries/verify"


@pytest.fixture
def world(db, fake_clock):
    fake_clock.set_istanbul(2026, 12, 7, 19, 5)
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    listing = make_listing(
        db, cafe, staff, portions=5, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45)
    )
    return cafe, staff, listing


def reserve_and_qr(client, student, listing):
    rid = client.post(
        "/api/v1/reservations", headers=token(student), json={"listing_id": str(listing.id)}
    ).json()["id"]
    qr = client.get(f"/api/v1/reservations/{rid}/qr", headers=token(student))
    assert qr.status_code == 200, qr.text
    return rid, qr.json()


def verify(client, staff, cafe, code):
    return client.post(
        VERIFY, headers=token(staff), json={"cafeteria_id": str(cafe.id), "code": code}
    )


# ------------------------------------------------------------------ QR oluşturma


def test_qr_is_created_with_reservation_and_contains_no_personal_data(client, db, world):
    _, _, listing = world
    student = make_student(db, "9990000123")
    rid, qr = reserve_and_qr(client, student, listing)

    payload, manual = qr["qr_payload"], qr["manual_code"]
    assert payload.startswith("YD1.") and len(payload) == 4 + 43  # 256 bit base64url
    assert len(manual) == 9 and manual[4] == "-"
    for secret in ("9990000123", "ogr.deu.edu.tr", rid):
        assert secret not in payload  # öğrenci no, e-posta, rezervasyon kimliği yok
    assert qr["reservation"]["id"] == rid

    row = db.scalar(select(QrToken).where(QrToken.reservation_id == rid))
    token_value = payload[4:]
    assert row.token_hash == hashlib.sha256(token_value.encode()).hexdigest()
    # Veritabanının hiçbir sütununda token veya kısa kod düz metin olarak yok
    dump = str(db.execute(text("SELECT * FROM qr_tokens")).all())
    assert token_value not in dump and manual.replace("-", "") not in dump


def test_qr_is_stable_across_requests_and_unique_per_reservation(client, db, world):
    cafe, staff, _ = world
    big = make_listing(
        db, cafe, staff, portions=40, start=tr(2026, 12, 7, 19), end=tr(2026, 12, 7, 19, 45)
    )
    payloads = set()
    for i in range(30):
        student = make_student(db, f"99900050{i:02d}")
        rid, qr = reserve_and_qr(client, student, big)
        again = client.get(f"/api/v1/reservations/{rid}/qr", headers=token(student)).json()
        assert again["qr_payload"] == qr["qr_payload"]  # yenilemede aynı QR
        payloads.add(qr["qr_payload"])
    assert len(payloads) == 30


def test_only_owner_student_can_see_qr(client, db, world):
    _, staff, listing = world
    owner, other = make_student(db, "9990000001"), make_student(db, "9990000002")
    rid, _ = reserve_and_qr(client, owner, listing)
    assert client.get(f"/api/v1/reservations/{rid}/qr", headers=token(other)).status_code == 404
    assert client.get(f"/api/v1/reservations/{rid}/qr", headers=token(staff)).status_code == 403
    assert client.get(f"/api/v1/reservations/{rid}/qr").status_code == 401


def test_qr_not_shown_after_cancel_or_expiry(client, db, world, fake_clock):
    _, _, listing = world
    student = make_student(db)
    rid, _ = reserve_and_qr(client, student, listing)
    client.post(f"/api/v1/reservations/{rid}/cancel", headers=token(student))
    r = client.get(f"/api/v1/reservations/{rid}/qr", headers=token(student))
    assert r.status_code == 410 and r.json()["code"] == "reservation_cancelled"
    assert db.scalar(select(QrToken.revoked_at).where(QrToken.reservation_id == rid)) is not None

    rid2, _ = reserve_and_qr(client, student, listing)
    fake_clock.advance(minutes=16)
    r = client.get(f"/api/v1/reservations/{rid2}/qr", headers=token(student))
    assert r.status_code == 410 and r.json()["code"] == "qr_expired"
    assert "teslim alınmadı" in r.json()["detail"]


# ------------------------------------------------------------------ geçerli teslimat


def test_valid_qr_delivers_and_updates_state(client, db, world):
    cafe, staff, listing = world
    student = make_student(db)
    rid, qr = reserve_and_qr(client, student, listing)

    r = verify(client, staff, cafe, qr["qr_payload"])
    assert r.status_code == 200, r.text
    # S4: görevli yanıtı teslimat türünü ele vermemeli → yemek adı ve fiyat YOK
    body = r.json()
    assert set(body) == {"delivery_id", "delivered_at", "portions", "message"}
    assert body["message"] == "Teslim edilebilir: 1 porsiyon" and body["portions"] == 1
    assert "Kuru fasulye" not in r.text and "40.00" not in r.text

    db.expire_all()
    res = db.get(Reservation, rid)
    assert res.status == ReservationStatus.PICKED_UP
    assert res.picked_up_by == staff.id and res.picked_up_at is not None
    qr_row = db.scalar(select(QrToken).where(QrToken.reservation_id == rid))
    assert qr_row.used_by == staff.id and qr_row.used_at is not None
    # Porsiyon zaten rezervasyonda düşülmüştü; teslimat kalanı değiştirmez
    assert db.get(MealListing, listing.id).remaining_portions == 4
    assert_invariant(db, listing.id)
    assert db.scalar(select(AuditLog).where(AuditLog.action == "DELIVERY_COMPLETED"))

    counts = client.get("/api/v1/staff/listings", headers=token(staff)).json()[0]["counts"]
    assert counts == {"reserved": 0, "picked_up": 1, "expired": 0, "cancelled": 0}
    me = client.get("/api/v1/reservations/me", headers=token(student)).json()
    assert me["active"] is None and me["history"][0]["status"] == "PICKED_UP"


@pytest.mark.parametrize(
    "transform",
    [
        lambda m: m,
        lambda m: m.lower(),
        lambda m: m.replace("-", ""),
        lambda m: f"  {m.replace('-', ' ')}  ",
    ],
)
def test_manual_code_delivers(client, db, world, transform):
    cafe, staff, listing = world
    _, qr = reserve_and_qr(client, make_student(db), listing)
    r = verify(client, staff, cafe, transform(qr["manual_code"]))
    assert r.status_code == 200, r.text


def test_delivery_history_lists_today_without_student_identity(client, db, world):
    cafe, staff, listing = world
    _, qr = reserve_and_qr(client, make_student(db, "9990000777"), listing)
    verify(client, staff, cafe, qr["qr_payload"])
    hist = client.get(
        f"/api/v1/staff/deliveries?cafeteria_id={cafe.id}", headers=token(staff)
    ).json()
    assert len(hist) == 1 and hist[0]["delivered_by"] == "Görevli Test"
    assert "9990000777" not in str(hist)


# ------------------------------------------------------------------ geçersiz durumlar


@pytest.mark.parametrize(
    "code", ["YD1.uydurma-token", "ABCD-EFGH", "tamamen rastgele metin", "YD1." + "A" * 43]
)
def test_invalid_qr_rejected(client, db, world, code):
    cafe, staff, _ = world
    r = verify(client, staff, cafe, code)
    assert r.status_code == 404 and r.json()["code"] == "qr_invalid"
    log = db.scalar(select(AuditLog).where(AuditLog.action == "QR_VERIFY_FAILED"))
    assert log.details["reason"] == "unknown_code"
    assert code not in str(log.details)  # okutulan değer loglanmaz


def test_second_scan_rejected_as_already_used(client, db, world):
    cafe, staff, listing = world
    _, qr = reserve_and_qr(client, make_student(db), listing)
    assert verify(client, staff, cafe, qr["qr_payload"]).status_code == 200
    r = verify(client, staff, cafe, qr["qr_payload"])
    assert r.status_code == 409 and r.json()["code"] == "qr_already_used"
    assert "19:05" in r.json()["detail"]  # teslim saati TR
    r = verify(client, staff, cafe, qr["manual_code"])  # kısa kodla da aynı sonuç
    assert r.status_code == 409 and r.json()["code"] == "qr_already_used"


def test_expired_qr_rejected_and_reservation_marked_expired(client, db, world, fake_clock):
    cafe, staff, listing = world
    rid, qr = reserve_and_qr(client, make_student(db), listing)
    fake_clock.advance(minutes=15)  # tam sınır: 19:20
    r = verify(client, staff, cafe, qr["qr_payload"])
    assert r.status_code == 410 and r.json()["code"] == "qr_expired"
    db.expire_all()
    assert db.get(Reservation, rid).status == ReservationStatus.EXPIRED
    assert_invariant(db, listing.id)


def test_qr_valid_one_second_before_expiry(client, db, world, fake_clock):
    cafe, staff, listing = world
    _, qr = reserve_and_qr(client, make_student(db), listing)
    fake_clock.advance(minutes=14, seconds=59)
    assert verify(client, staff, cafe, qr["qr_payload"]).status_code == 200


def test_qr_rejected_after_scheduler_expired_it(client, db, world, fake_clock):
    cafe, staff, listing = world
    _, qr = reserve_and_qr(client, make_student(db), listing)
    fake_clock.advance(minutes=16)
    run_maintenance(fake_clock.now)
    r = verify(client, staff, cafe, qr["qr_payload"])
    assert r.status_code == 410 and r.json()["code"] == "qr_expired"


def test_cancelled_reservation_qr_rejected(client, db, world):
    cafe, staff, listing = world
    student = make_student(db)
    rid, qr = reserve_and_qr(client, student, listing)
    client.post(f"/api/v1/reservations/{rid}/cancel", headers=token(student))
    r = verify(client, staff, cafe, qr["qr_payload"])
    assert r.status_code == 410 and r.json()["code"] == "reservation_cancelled"
    assert_invariant(db, listing.id)


def test_wrong_cafeteria_rejected(client, db, world):
    cafe_a, _, listing = world
    cafe_b = make_cafeteria(db, name="Örnek Yemekhane B")
    staff_b = make_staff(db, email="b@example.edu.tr", cafeterias=[cafe_b])
    _, qr = reserve_and_qr(client, make_student(db), listing)

    r = verify(client, staff_b, cafe_b, qr["qr_payload"])  # B görevlisi, B yemekhanesinde
    assert r.status_code == 409 and r.json()["code"] == "wrong_cafeteria"
    r = verify(client, staff_b, cafe_a, qr["qr_payload"])  # B görevlisi A'yı seçerse
    assert r.status_code == 403 and r.json()["code"] == "not_assigned"
    db.expire_all()
    assert db.scalar(select(Reservation.status)) == ReservationStatus.RESERVED  # dokunulmadı


def test_staff_assigned_to_both_can_deliver_only_at_correct_one(client, db, world):
    cafe_a, staff, listing = world
    cafe_b = make_cafeteria(db, name="Örnek Yemekhane B")
    from app.models import StaffAssignment

    db.add(StaffAssignment(user_id=staff.id, cafeteria_id=cafe_b.id))
    db.commit()
    _, qr = reserve_and_qr(client, make_student(db), listing)
    assert verify(client, staff, cafe_b, qr["qr_payload"]).json()["code"] == "wrong_cafeteria"
    assert verify(client, staff, cafe_a, qr["qr_payload"]).status_code == 200


def test_unauthorized_roles_cannot_deliver(client, db, world):
    cafe, _, listing = world
    student = make_student(db)
    _, qr = reserve_and_qr(client, student, listing)
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    body = {"cafeteria_id": str(cafe.id), "code": qr["qr_payload"]}
    assert client.post(VERIFY, json=body).status_code == 401
    assert client.post(VERIFY, headers=token(student), json=body).status_code == 403
    assert client.post(VERIFY, headers=token(admin), json=body).status_code == 403
    unassigned = make_staff(db, email="atanmamis@example.edu.tr")
    assert client.post(VERIFY, headers=token(unassigned), json=body).status_code == 403
    assert (
        client.get(
            f"/api/v1/staff/deliveries?cafeteria_id={cafe.id}", headers=token(unassigned)
        ).status_code
        == 403
    )


def test_failed_scan_rate_limit(client, db, world):
    cafe, staff, listing = world
    for _ in range(MAX_FAILED_VERIFICATIONS):
        verify(client, staff, cafe, "ZZZZ-ZZZZ")
    _, qr = reserve_and_qr(client, make_student(db), listing)
    r = verify(client, staff, cafe, qr["qr_payload"])
    assert r.status_code == 429 and r.json()["code"] == "too_many_failed_scans"


# ------------------------------------------------------------------ eşzamanlılık


def _parallel(n, fn):
    results, barrier = [], threading.Barrier(n)

    def worker(i):
        barrier.wait()
        results.append(fn(i))

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_same_qr_scanned_concurrently_only_one_succeeds(client, db, world):
    cafe, staff, listing = world
    staff2 = make_staff(db, email="g2@example.edu.tr", cafeterias=[cafe])
    _, qr = reserve_and_qr(client, make_student(db), listing)

    def scan(i):
        with TestClient(app) as c:
            return verify(c, staff if i % 2 else staff2, cafe, qr["qr_payload"]).status_code

    codes = _parallel(8, scan)
    assert sorted(codes) == [200] + [409] * 7
    assert (
        len(db.scalars(select(AuditLog).where(AuditLog.action == "DELIVERY_COMPLETED")).all()) == 1
    )
    assert_invariant(db, listing.id)


def test_cancel_and_scan_race_exactly_one_wins(client, db, world):
    cafe, staff, listing = world
    for attempt in range(5):  # yarışı birkaç kez dene
        student = make_student(db, f"99900060{attempt:02d}")
        rid, qr = reserve_and_qr(client, student, listing)

        def act(i, rid=rid, qr=qr, student=student):
            with TestClient(app) as c:
                if i == 0:
                    return c.post(
                        f"/api/v1/reservations/{rid}/cancel", headers=token(student)
                    ).status_code
                return verify(c, staff, cafe, qr["qr_payload"]).status_code

        codes = _parallel(2, act)
        db.expire_all()
        status = db.get(Reservation, rid).status
        if status == ReservationStatus.PICKED_UP:
            assert 200 in codes and 409 in codes  # iptal reddedildi
        else:
            assert status == ReservationStatus.CANCELLED and codes.count(200) == 1
        assert_invariant(db, listing.id)


def test_expiry_job_and_scan_race_consistent(client, db, world, fake_clock):
    cafe, staff, listing = world
    _, qr = reserve_and_qr(client, make_student(db), listing)
    fake_clock.advance(minutes=16)

    def act(i):
        if i == 0:
            return run_maintenance(fake_clock.now)
        with TestClient(app) as c:
            return verify(c, staff, cafe, qr["qr_payload"]).status_code

    results = _parallel(2, act)
    assert 410 in results  # süresi geçmiş QR asla teslim edilmez
    db.expire_all()
    assert db.scalar(select(Reservation.status)) == ReservationStatus.EXPIRED
    assert db.get(MealListing, listing.id).remaining_portions == 5
    assert_invariant(db, listing.id)


def test_expired_qr_never_delivered_even_before_job(client, db, world, fake_clock):
    cafe, staff, listing = world
    _, qr = reserve_and_qr(client, make_student(db), listing)
    fake_clock.advance(minutes=20)
    assert verify(client, staff, cafe, qr["manual_code"]).status_code == 410


def test_my_reservations_marks_overdue_as_expired_before_job(client, db, world, fake_clock):
    """Görsel testte bulunan hata: süre dolduktan sonra zamanlayıcı çalışmadan önce
    /reservations/me aktif rezervasyonu gizliyor ama geçmişte RESERVED gösteriyordu; arayüz
    "süre doldu" mesajını gösteremiyordu."""
    _, _, listing = world
    student = make_student(db)
    rid, _ = reserve_and_qr(client, student, listing)
    fake_clock.advance(minutes=16)  # zamanlayıcı çalışmadı
    me = client.get("/api/v1/reservations/me", headers=token(student)).json()
    assert me["active"] is None
    assert me["history"][0]["id"] == rid and me["history"][0]["status"] == "EXPIRED"
    assert db.scalar(select(QrToken.revoked_at).where(QrToken.reservation_id == rid))
    assert_invariant(db, listing.id)


def test_many_deliveries_keep_counts_consistent(client, db, world):
    cafe, staff, listing = world
    delivered = 0
    for i in range(5):
        student = make_student(db, f"99900070{i:02d}")
        rid, qr = reserve_and_qr(client, student, listing)
        if i % 2 == 0:
            assert verify(client, staff, cafe, qr["qr_payload"]).status_code == 200
            delivered += 1
        else:
            client.post(f"/api/v1/reservations/{rid}/cancel", headers=token(student))
        assert_invariant(db, listing.id)
    counts = client.get("/api/v1/staff/listings", headers=token(staff)).json()[0]
    assert counts["counts"]["picked_up"] == delivered == 3
    assert counts["remaining_portions"] == 5 - delivered
