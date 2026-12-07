"""S5: dönemsel rapor; önlenen israfta ölçülmüş ve tahmini kg ayrımı; CSV çıktısı."""

from datetime import time, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models import (
    AuditLog,
    CafeteriaServiceWindow,
    Reservation,
    ReservationStatus,
    UserRole,
)
from tests.factories import make_cafeteria, make_listing, make_staff, make_student, token, tr
from tests.test_support import approve_direct, claim, claim_qr, donate, verify

REP = "/api/v1/admin/reports"


def add_res(db, listing, student, staff, status, at):
    r = Reservation(
        listing_id=listing.id,
        student_id=student.id,
        status=status,
        normal_price_snapshot=listing.normal_price,
        price_snapshot=listing.discounted_price,
        reserved_at=at - timedelta(minutes=5),
        expires_at=at + timedelta(minutes=10),
    )
    if status == ReservationStatus.PICKED_UP:
        r.picked_up_at, r.picked_up_by = at, staff.id
    db.add(r)


@pytest.fixture
def world(db, client, fake_clock):
    """
    Yemekhane A: ölçülmemiş 0,4 kg; 7 Aralık'ta 99, 8 Aralık 00:30'da (TR) 1 teslim → 100 × 0,4
                 = 40 kg TAHMİNİ. Ayrıca 3 no-show (kg'ye girmez).
    Yemekhane B (adı formül enjeksiyonu denemesi): ölçülmüş 0,5 kg; 4 teslim → 2 kg ÖLÇÜLMÜŞ.
    8 Aralık'ta A'da 1 askıda öğün teslimi (kg'ye girmez, toplam porsiyona girer).
    """
    fake_clock.set_istanbul(2026, 12, 7, 12, 0)
    a = make_cafeteria(db, "Örnek Yemekhane A")
    b = make_cafeteria(db, '=HYPERLINK("http://x")')
    db.add(
        CafeteriaServiceWindow(
            cafeteria_id=a.id, label="Öğle", start_time=time(11, 0), end_time=time(14, 0)
        )
    )
    db.commit()
    staff = make_staff(db, cafeterias=[a, b])
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    student = make_student(db)
    la = make_listing(
        db, a, staff, portions=120, start=tr(2026, 12, 7, 11), end=tr(2026, 12, 7, 14)
    )
    lb = make_listing(db, b, staff, portions=10, start=tr(2026, 12, 7, 11), end=tr(2026, 12, 7, 14))
    lb.portion_weight_kg, lb.portion_weight_measured = Decimal("0.5"), True
    db.commit()
    for _ in range(99):
        add_res(db, la, student, staff, ReservationStatus.PICKED_UP, tr(2026, 12, 7, 12, 30))
    add_res(db, la, student, staff, ReservationStatus.PICKED_UP, tr(2026, 12, 8, 0, 30))
    for _ in range(3):
        add_res(db, la, student, staff, ReservationStatus.EXPIRED, tr(2026, 12, 7, 13))
    for _ in range(4):
        add_res(db, lb, student, staff, ReservationStatus.PICKED_UP, tr(2026, 12, 7, 12, 45))
    db.commit()
    # Askıda öğün: gerçek akışla teslim
    fake_clock.set_istanbul(2026, 12, 8, 12, 30)
    donate(client, admin, meals=1)
    s2 = make_student(db, "9990000002")
    approve_direct(db, s2)
    c = claim(client, s2, a).json()
    code = claim_qr(client, s2, c["id"])["qr_payload"]
    assert verify(client, staff, a, code).status_code == 200
    return a, b, staff, admin


def get(client, admin, **params):
    q = {"from": "2026-12-07", "to": "2026-12-08", "granularity": "day", **params}
    return client.get(REP, params=q, headers=token(admin))


def test_waste_measured_and_estimated_kept_separate(client, db, world):
    *_, admin = world
    r = get(client, admin)
    assert r.status_code == 200, r.text
    w = r.json()["waste"]
    assert w["kg_estimated"] == "40.000"  # 100 porsiyon × 0,4 kg (tahmini, tartım DEĞİL)
    assert w["kg_measured"] == "2.000"  # 4 × 0,5 kg (gerçek tartım)
    assert w["kg_total"] == "42.000"
    assert w["portions_estimated"] == 100 and w["portions_measured"] == 4
    assert w["is_estimate"] is True and "tahmini" in w["method"].lower()
    d = r.json()["discounted"]
    assert d["delivered"] == 104 and d["no_shows"] == 3 and d["offered_portions"] == 130
    assert d["student_savings_tl"] == "6240.00"  # 104 × (100 − 40)
    assert r.json()["suspended"]["delivered"] == 1
    assert r.json()["total_portions_delivered"] == 105


def test_series_uses_istanbul_days(client, db, world):
    *_, admin = world
    s = get(client, admin).json()["series"]
    assert [x["period"] for x in s] == ["2026-12-07", "2026-12-08"]
    # 8 Aralık 00:30 TR (UTC'de hâlâ 7 Aralık) teslimi 8 Aralık'a yazılır
    assert s[0]["discounted_delivered"] == 103 and s[1]["discounted_delivered"] == 1
    assert s[0]["kg_estimated"] == "39.600" and s[0]["kg_measured"] == "2.000"
    assert s[1]["suspended_delivered"] == 1 and s[0]["no_shows"] == 3


def test_month_and_week_granularity(client, db, world):
    *_, admin = world
    m = get(client, admin, granularity="month").json()["series"]
    assert len(m) == 1 and m[0]["period"] == "2026-12-01" and m[0]["discounted_delivered"] == 104
    w = get(client, admin, granularity="week").json()["series"]
    assert [x["period"] for x in w] == ["2026-12-07"]  # Pazartesi


def test_cafeteria_filter_and_comparison(client, db, world):
    a, b, _, admin = world
    rows = {c["name"]: c for c in get(client, admin).json()["by_cafeteria"]}
    assert rows["Örnek Yemekhane A"]["kg_estimated"] == "40.000"
    assert rows["Örnek Yemekhane A"]["suspended_delivered"] == 1
    assert rows['=HYPERLINK("http://x")']["kg_measured"] == "2.000"
    assert rows["Örnek Yemekhane A"]["rescue_rate"] == round(100 / 120, 4)
    only_a = get(client, admin, cafeteria_id=str(a.id)).json()
    assert only_a["waste"]["kg_measured"] == "0.000" and only_a["discounted"]["delivered"] == 100
    assert [c["name"] for c in only_a["by_cafeteria"]] == ["Örnek Yemekhane A"]


def test_report_validation(client, db, world):
    *_, admin = world
    assert get(client, admin, to="2026-12-01").status_code == 422
    r = get(client, admin, **{"from": "2026-01-01", "to": "2026-12-31"})
    assert r.status_code == 422 and r.json()["code"] == "too_many_buckets"
    assert get(client, admin, granularity="year").status_code == 422
    r = get(client, admin, **{"from": "2025-01-01", "to": "2026-12-31"}, granularity="month")
    assert r.status_code == 422 and r.json()["code"] == "range_too_long"


def test_csv_export(client, db, world):
    _, _, staff, admin = world
    q = {"from": "2026-12-07", "to": "2026-12-08", "granularity": "day"}
    r = client.get(f"{REP}.csv", params=q, headers=token(admin))
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    text = r.content.decode("utf-8")
    assert text.startswith("﻿")  # Excel UTF-8 BOM
    assert "Tahmini (kg) – gerçek tartım değildir;40,000" in text
    assert "Ölçülmüş (kg);2,000" in text
    assert "'=HYPERLINK" in text  # formül enjeksiyonu etkisizleştirildi
    assert db.scalar(select(AuditLog).where(AuditLog.action == "REPORT_EXPORTED")) is not None
    assert client.get(f"{REP}.csv", params=q, headers=token(staff)).status_code == 403
