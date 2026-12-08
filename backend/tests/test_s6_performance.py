"""S6: sayfalama ve sorgu sayısı (N+1) gerileme testleri.

Sorgu sayısının VERİ MİKTARIYLA ARTMADIĞI doğrulanır: aynı uç nokta 1 ve 10 kayıtla çağrılır.
"""

from contextlib import contextmanager
from datetime import date, timedelta

import pytest
from sqlalchemy import event, func

from app.core.database import engine
from app.models import SupportApplication, SupportApplicationStatus, UserRole
from tests.factories import make_cafeteria, make_listing, make_staff, make_student, token


@contextmanager
def count_queries():
    n = {"q": 0}

    def _cb(*_a, **_k):
        n["q"] += 1

    event.listen(engine, "before_cursor_execute", _cb)
    try:
        yield n
    finally:
        event.remove(engine, "before_cursor_execute", _cb)


@pytest.fixture
def admin(db):
    return make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)


# ------------------------------------------------------------------ sayfalama


def test_applications_paginated(client, db, admin):
    for i in range(7):
        s = make_student(db, f"99900001{i:02d}")
        db.add(
            SupportApplication(
                student_id=s.id, status=SupportApplicationStatus.PENDING, submitted_at=func.now()
            )
        )
    db.commit()
    url = "/api/v1/admin/support-applications"
    p1 = client.get(url, params={"limit": 3, "offset": 0}, headers=token(admin)).json()
    p2 = client.get(url, params={"limit": 3, "offset": 3}, headers=token(admin)).json()
    p3 = client.get(url, params={"limit": 3, "offset": 6}, headers=token(admin)).json()
    ids = [x["id"] for x in p1 + p2 + p3]
    assert [len(p1), len(p2), len(p3)] == [3, 3, 1] and len(set(ids)) == 7  # örtüşme/kayıp yok
    assert client.get(url, params={"limit": 500}, headers=token(admin)).status_code == 422


def test_donations_and_users_paginated(client, db, admin):
    for _ in range(5):
        assert (
            client.post(
                "/api/v1/admin/donations", headers=token(admin), json={"meal_count": 1}
            ).status_code
            == 201
        )
    d = [
        client.get(
            "/api/v1/admin/donations", params={"limit": 2, "offset": o}, headers=token(admin)
        ).json()
        for o in (0, 2, 4)
    ]
    assert [len(x) for x in d] == [2, 2, 1] and len({y["id"] for x in d for y in x}) == 5
    for i in range(3):
        make_student(db, f"99900002{i:02d}")
    u = [
        client.get(
            "/api/v1/admin/users",
            params={"role": "student", "limit": 2, "offset": o},
            headers=token(admin),
        ).json()
        for o in (0, 2)
    ]
    assert [len(x) for x in u] == [2, 1]


# ------------------------------------------------------------------ N+1


def _add_listings(db, cafe, staff, now, n):
    for _ in range(n):
        make_listing(
            db, cafe, staff, start=now - timedelta(minutes=5), end=now + timedelta(minutes=40)
        )


@pytest.mark.parametrize(
    ("path", "role"), [("/api/v1/listings", "student"), ("/api/v1/staff/listings", "staff")]
)
def test_listing_endpoints_query_count_constant(client, db, fake_clock, path, role):
    fake_clock.set_istanbul(2026, 12, 7, 19, 5)
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    user = make_student(db) if role == "student" else staff
    _add_listings(db, cafe, staff, fake_clock.now, 1)
    with count_queries() as one:
        assert client.get(path, headers=token(user)).status_code == 200
    _add_listings(db, cafe, staff, fake_clock.now, 9)
    with count_queries() as ten:
        r = client.get(path, headers=token(user))
    assert r.status_code == 200 and len(r.json()) == 10
    assert ten["q"] <= one["q"] + 1, f"{path}: 1 ilan {one['q']} sorgu, 10 ilan {ten['q']} sorgu"


def test_report_query_count_independent_of_range(client, db, admin):
    q = {"granularity": "day"}
    with count_queries() as short:
        client.get(
            "/api/v1/admin/reports",
            params={**q, "from": "2026-12-01", "to": "2026-12-07"},
            headers=token(admin),
        )
    with count_queries() as long:
        client.get(
            "/api/v1/admin/reports",
            params={
                **q,
                "from": (date(2026, 12, 7) - timedelta(days=91)).isoformat(),
                "to": "2026-12-07",
            },
            headers=token(admin),
        )
    assert short["q"] == long["q"]
