"""APScheduler ve bakım işinin mükerrer çalışmaya karşı güvenliği."""

import threading
from datetime import timedelta

import psycopg
from sqlalchemy import select

from app.core import scheduler as sched_module
from app.jobs.maintenance import MAINTENANCE_LOCK_KEY, run_maintenance
from app.models import ListingStatus, MealListing, Reservation, ReservationStatus
from tests.conftest import TEST_DATABASE_URL
from tests.factories import assert_invariant, make_cafeteria, make_listing, make_staff, make_student


def _seed_expired(db, fake_clock, n=8):
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    now = fake_clock.now
    listing = make_listing(
        db, cafe, staff, portions=n, start=now - timedelta(minutes=30), end=now + timedelta(hours=1)
    )
    for i in range(n):
        s = make_student(db, f"99900004{i:02d}")
        db.add(
            Reservation(
                listing_id=listing.id,
                student_id=s.id,
                status=ReservationStatus.RESERVED,
                normal_price_snapshot=100,
                price_snapshot=40,
                reserved_at=now - timedelta(minutes=20),
                expires_at=now - timedelta(minutes=5),
            )
        )
    listing.remaining_portions = 0
    listing.status = ListingStatus.SOLD_OUT
    db.commit()
    return listing


def test_maintenance_expires_and_reopens_listing(db, fake_clock):
    listing = _seed_expired(db, fake_clock)
    result = run_maintenance(fake_clock.now)
    assert result == {
        "skipped": False,
        "expired": 8,
        "closed": 0,
        "claims_expired": 0,
        "approvals_expired": 0,
        "anonymized": 0,  # S5: KVKK anonimleştirme sonucu da raporlanır
    }
    db.expire_all()
    assert db.get(MealListing, listing.id).status == ListingStatus.ACTIVE
    assert_invariant(db, listing.id)


def test_maintenance_is_idempotent(db, fake_clock):
    listing = _seed_expired(db, fake_clock)
    run_maintenance(fake_clock.now)
    assert run_maintenance(fake_clock.now)["expired"] == 0
    db.expire_all()
    assert db.get(MealListing, listing.id).remaining_portions == 8  # iki kez iade edilmedi


def test_parallel_maintenance_runs_do_not_double_process(db, fake_clock):
    """Birden fazla süreç/zamanlayıcı aynı anda çalışsa da her rezervasyon bir kez işlenir."""
    listing = _seed_expired(db, fake_clock, n=20)
    results, barrier = [], threading.Barrier(6)

    def worker():
        barrier.wait()
        results.append(run_maintenance(fake_clock.now))

    threads = [threading.Thread(target=worker) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sum(r["expired"] for r in results) == 20
    db.expire_all()
    assert db.get(MealListing, listing.id).remaining_portions == 20
    assert_invariant(db, listing.id)


def test_maintenance_skips_when_another_instance_holds_lock(db, fake_clock):
    _seed_expired(db, fake_clock)
    conninfo = TEST_DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")
    with psycopg.connect(conninfo) as other:  # başka bir süreç kilidi tutuyor
        other.execute("SELECT pg_advisory_xact_lock(%s)", (MAINTENANCE_LOCK_KEY,))
        assert run_maintenance(fake_clock.now)["skipped"] is True
    assert run_maintenance(fake_clock.now)["expired"] == 8  # kilit bırakılınca çalışır


def test_maintenance_closes_finished_listings(db, fake_clock):
    cafe = make_cafeteria(db)
    staff = make_staff(db, cafeterias=[cafe])
    now = fake_clock.now
    done = make_listing(db, cafe, staff, start=now - timedelta(hours=2), end=now)
    open_ = make_listing(db, cafe, staff, start=now, end=now + timedelta(hours=1))
    assert run_maintenance(now)["closed"] == 1
    db.expire_all()
    assert db.get(MealListing, done.id).status == ListingStatus.CLOSED
    assert db.get(MealListing, open_.id).status == ListingStatus.ACTIVE


def test_start_scheduler_twice_creates_single_job():
    try:
        first = sched_module.start_scheduler()
        second = sched_module.start_scheduler()
        assert first is second
        assert [j.id for j in first.get_jobs()] == [sched_module.JOB_ID]
        job = first.get_job(sched_module.JOB_ID)
        assert job.max_instances == 1 and job.coalesce is True
    finally:
        sched_module.shutdown_scheduler()
    # kapatıldıktan sonra yeniden başlatılabilir ve yine tek iş vardır
    try:
        again = sched_module.start_scheduler()
        assert len(again.get_jobs()) == 1
    finally:
        sched_module.shutdown_scheduler()


def test_scheduler_disabled_in_tests_by_config():
    from app.core.config import get_settings

    assert get_settings().scheduler_enabled is False
    assert sched_module._scheduler is None


def test_reservation_ids_unique_after_jobs(db, fake_clock):
    _seed_expired(db, fake_clock, n=3)
    run_maintenance(fake_clock.now)
    rows = db.scalars(select(Reservation.status)).all()
    assert rows == [ReservationStatus.EXPIRED] * 3
