"""Yönetici istatistikleri (S4: Askıda Öğün odaklı; tam istatistik paneli S5).

İndirimli rezervasyon teslimatları ile Askıda Öğün teslimatları AYRI sayılır. Bu ayrım yalnızca
yönetici raporlarında görünür; görevli ekranında yoktur (dok. §9.4).
Aylar Türkiye saatine göre gruplanır.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, literal_column, select
from sqlalchemy.orm import Session

from app.core import time as clock
from app.models import (
    Cafeteria,
    ClaimStatus,
    MealListing,
    Reservation,
    ReservationStatus,
    SupportApplication,
    SupportApplicationStatus,
    SuspendedMealClaim,
    SuspendedMealDonation,
)
from app.services import support

TR = "Europe/Istanbul"


def _month(col):
    # Sabitler SQL'e doğrudan yazılır: parametre olsalar PostgreSQL SELECT ve GROUP BY'daki
    # ifadeleri farklı sayar (GroupingError)
    return func.to_char(func.timezone(literal_column(f"'{TR}'"), col), literal_column("'YYYY-MM'"))


_donation_month = func.to_char(SuspendedMealDonation.donated_on, literal_column("'YYYY-MM'"))


def overview(db: Session, months: int = 6) -> dict:
    today = clock.istanbul_today()
    donated_meals, donated_amount, donation_count = db.execute(
        select(
            func.coalesce(func.sum(SuspendedMealDonation.meal_count), 0),
            func.coalesce(func.sum(SuspendedMealDonation.amount_tl), 0),
            func.count(SuspendedMealDonation.id),
        )
    ).one()
    pool = support.pool_counts(db)

    app_counts = dict(
        db.execute(
            select(SupportApplication.status, func.count()).group_by(SupportApplication.status)
        ).all()
    )
    active_approved = db.scalar(
        select(func.count()).where(
            SupportApplication.status == SupportApplicationStatus.APPROVED,
            SupportApplication.valid_until >= today,
        )
    )

    # Yemekhane bazlı dağıtım (iki tür ayrı)
    suspended_by_cafe = dict(
        db.execute(
            select(SuspendedMealClaim.cafeteria_id, func.count())
            .where(SuspendedMealClaim.status == ClaimStatus.USED)
            .group_by(SuspendedMealClaim.cafeteria_id)
        ).all()
    )
    discounted_by_cafe = dict(
        db.execute(
            select(MealListing.cafeteria_id, func.count())
            .join(Reservation, Reservation.listing_id == MealListing.id)
            .where(Reservation.status == ReservationStatus.PICKED_UP)
            .group_by(MealListing.cafeteria_id)
        ).all()
    )
    cafeterias = db.scalars(select(Cafeteria).order_by(Cafeteria.name)).all()

    # Aylık dağıtım (son N ay, TR)
    suspended_monthly = dict(
        db.execute(
            select(_month(SuspendedMealClaim.used_at), func.count())
            .where(SuspendedMealClaim.status == ClaimStatus.USED)
            .group_by(_month(SuspendedMealClaim.used_at))
        ).all()
    )
    discounted_monthly = dict(
        db.execute(
            select(_month(Reservation.picked_up_at), func.count())
            .where(Reservation.status == ReservationStatus.PICKED_UP)
            .group_by(_month(Reservation.picked_up_at))
        ).all()
    )
    donated_monthly = dict(
        db.execute(
            select(_donation_month, func.sum(SuspendedMealDonation.meal_count)).group_by(
                _donation_month
            )
        ).all()
    )
    month_keys = []
    y, m = today.year, today.month
    for _ in range(months):
        month_keys.append(f"{y:04d}-{m:02d}")
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    month_keys.reverse()

    return {
        "generated_for": date.isoformat(today),
        "donations": {
            "count": donation_count,
            "meals": int(donated_meals),
            "amount_tl": str(Decimal(donated_amount).quantize(Decimal("0.01"))),
        },
        "pool": {
            "available": pool["AVAILABLE"],
            "allocated": pool["ALLOCATED"],
            "distributed": pool["USED"],
        },
        "applications": {
            "pending": app_counts.get(SupportApplicationStatus.PENDING, 0),
            "approved_active": active_approved,
            "approved_total": app_counts.get(SupportApplicationStatus.APPROVED, 0)
            + app_counts.get(SupportApplicationStatus.EXPIRED, 0),
            "rejected": app_counts.get(SupportApplicationStatus.REJECTED, 0),
            "expired": app_counts.get(SupportApplicationStatus.EXPIRED, 0),
        },
        "by_cafeteria": [
            {
                "cafeteria_id": str(c.id),
                "name": c.name,
                "suspended_meals": suspended_by_cafe.get(c.id, 0),
                "discounted_meals": discounted_by_cafe.get(c.id, 0),
            }
            for c in cafeterias
            # Pasif ve hiç dağıtım yapmamış yemekhaneler raporu kalabalıklaştırmasın
            if c.is_active or suspended_by_cafe.get(c.id) or discounted_by_cafe.get(c.id)
        ],
        "monthly": [
            {
                "month": k,
                "suspended_meals": suspended_monthly.get(k, 0),
                "discounted_meals": discounted_monthly.get(k, 0),
                "donated_meals": int(donated_monthly.get(k, 0) or 0),
            }
            for k in month_keys
        ],
    }
