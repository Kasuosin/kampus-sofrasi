"""Dönemsel rapor: sosyal etki, israf önleme, Askıda Öğün ve bağış istatistikleri (dok. §11).

ÖNLENEN İSRAF HESABI
- Yalnızca teslim edilen İNDİRİMLİ (kapanış artığı) porsiyonlar sayılır. Askıda öğünler günün normal
  menüsünden verildiği için israf kurtarma DEĞİLDİR ve kg hesabına girmez. Teslim alınmayan
  (no-show) rezervasyonlar da girmez: o yemek kurtarılmamıştır.
- kg = Σ (teslim edilen porsiyon × o ilanın porsiyon ağırlığı).
- Ölçülmüş kg: görevlinin ilana gerçek tartım girdiği porsiyonlar (portion_weight_measured = true).
- Tahmini kg: ağırlık girilmemiş ilanlarda sistem varsayılanı (ör. 0,4 kg) ile hesaplanır ve
  raporlarda açıkça "tahmini" olarak gösterilir. Varsayılan sonradan değişse bile her ilan kendi
  değerini sakladığı için geçmiş raporlar değişmez.

Tüm tarih ve gruplamalar Türkiye saatine (Europe/Istanbul) göredir.
"""

import csv
import io
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import Date, case, cast, func, literal_column, select
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.errors import AppError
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

GRANULARITIES = ("day", "week", "month")
MAX_DAYS = 366
MAX_DAY_BUCKETS = 92
ZERO = Decimal("0")
KG = Decimal("0.001")


@dataclass
class ReportParams:
    date_from: date
    date_to: date
    cafeteria_id: uuid.UUID | None
    granularity: str


def validate(p: ReportParams) -> tuple[datetime, datetime]:
    if p.granularity not in GRANULARITIES:
        raise AppError(422, "invalid_granularity", "Gruplama gün, hafta veya ay olmalıdır.")
    if p.date_to < p.date_from:
        raise AppError(422, "invalid_range", "Bitiş tarihi başlangıçtan önce olamaz.")
    days = (p.date_to - p.date_from).days + 1
    if days > MAX_DAYS:
        raise AppError(422, "range_too_long", f"En fazla {MAX_DAYS} günlük rapor alınabilir.")
    if p.granularity == "day" and days > MAX_DAY_BUCKETS:
        raise AppError(
            422,
            "too_many_buckets",
            f"Günlük gruplama en fazla {MAX_DAY_BUCKETS} gün için kullanılabilir.",
        )
    start = clock.istanbul_local_to_utc(p.date_from, datetime.min.time())
    end = clock.istanbul_local_to_utc(p.date_to + timedelta(days=1), datetime.min.time())
    return start, end


def _bucket(col, granularity: str):
    # Sabitler SQL'e doğrudan yazılır (parametre olsalar GROUP BY eşleşmez); granularity beyaz
    # listeden gelir, kullanıcı girdisi SQL'e ulaşmaz.
    if granularity not in GRANULARITIES:  # savunma: SQL'e yalnızca beyaz listedeki değer yazılır
        raise ValueError(granularity)
    local = func.timezone(literal_column("'Europe/Istanbul'"), col)
    return cast(func.date_trunc(literal_column(f"'{granularity}'"), local), Date)


def _bucket_keys(p: ReportParams) -> list[date]:
    keys, d = [], p.date_from
    if p.granularity == "week":
        d = d - timedelta(days=d.weekday())  # ISO hafta başı (Pazartesi)
    elif p.granularity == "month":
        d = d.replace(day=1)
    while d <= p.date_to:
        keys.append(d)
        if p.granularity == "day":
            d += timedelta(days=1)
        elif p.granularity == "week":
            d += timedelta(days=7)
        else:
            d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return keys


def build(db: Session, p: ReportParams) -> dict:
    start, end = validate(p)
    cafe_filter_listing = [MealListing.cafeteria_id == p.cafeteria_id] if p.cafeteria_id else []
    cafe_filter_claim = (
        [SuspendedMealClaim.cafeteria_id == p.cafeteria_id] if p.cafeteria_id else []
    )

    measured_kg = func.coalesce(
        func.sum(
            case(
                (MealListing.portion_weight_measured.is_(True), MealListing.portion_weight_kg),
                else_=0,
            )
        ),
        0,
    )
    estimated_kg = func.coalesce(
        func.sum(
            case(
                (MealListing.portion_weight_measured.is_(False), MealListing.portion_weight_kg),
                else_=0,
            )
        ),
        0,
    )
    measured_portions = func.coalesce(
        func.sum(case((MealListing.portion_weight_measured.is_(True), 1), else_=0)), 0
    )

    # --- indirimli teslimatlar (israf önleme) ---
    delivered_q = (
        select(
            func.count(Reservation.id),
            measured_portions,
            measured_kg,
            estimated_kg,
            func.coalesce(
                func.sum(Reservation.normal_price_snapshot - Reservation.price_snapshot), 0
            ),
            func.count(func.distinct(Reservation.student_id)),
        )
        .join(MealListing, MealListing.id == Reservation.listing_id)
        .where(
            Reservation.status == ReservationStatus.PICKED_UP,
            Reservation.picked_up_at >= start,
            Reservation.picked_up_at < end,
            *cafe_filter_listing,
        )
    )
    delivered, m_portions, kg_m, kg_e, savings, students_discounted = db.execute(delivered_q).one()

    offered = db.scalar(
        select(func.coalesce(func.sum(MealListing.total_portions), 0)).where(
            MealListing.pickup_start >= start, MealListing.pickup_start < end, *cafe_filter_listing
        )
    )
    res_rows = dict(
        db.execute(
            select(Reservation.status, func.count())
            .join(MealListing, MealListing.id == Reservation.listing_id)
            .where(
                Reservation.reserved_at >= start,
                Reservation.reserved_at < end,
                *cafe_filter_listing,
            )
            .group_by(Reservation.status)
        ).all()
    )
    no_show, excused = db.execute(
        select(
            func.count(),
            func.coalesce(func.sum(case((Reservation.no_show_excused, 1), else_=0)), 0),
        )
        .join(MealListing, MealListing.id == Reservation.listing_id)
        .where(
            Reservation.status == ReservationStatus.EXPIRED,
            Reservation.expires_at >= start,
            Reservation.expires_at < end,
            *cafe_filter_listing,
        )
    ).one()

    # --- askıda öğün ---
    suspended, students_supported = db.execute(
        select(func.count(), func.count(func.distinct(SuspendedMealClaim.student_id))).where(
            SuspendedMealClaim.status == ClaimStatus.USED,
            SuspendedMealClaim.used_at >= start,
            SuspendedMealClaim.used_at < end,
            *cafe_filter_claim,
        )
    ).one()
    don_count, don_meals, don_tl = db.execute(
        select(
            func.count(),
            func.coalesce(func.sum(SuspendedMealDonation.meal_count), 0),
            func.coalesce(func.sum(SuspendedMealDonation.amount_tl), 0),
        ).where(
            SuspendedMealDonation.donated_on >= p.date_from,
            SuspendedMealDonation.donated_on <= p.date_to,
        )
    ).one()
    apps = dict(
        db.execute(
            select(SupportApplication.status, func.count())
            .where(SupportApplication.submitted_at >= start, SupportApplication.submitted_at < end)
            .group_by(SupportApplication.status)
        ).all()
    )

    # --- zaman serisi ---
    b_res = _bucket(Reservation.picked_up_at, p.granularity)
    series_discounted = {
        k: (n, Decimal(m), Decimal(e))
        for k, n, m, e in db.execute(
            select(b_res, func.count(Reservation.id), measured_kg, estimated_kg)
            .join(MealListing, MealListing.id == Reservation.listing_id)
            .where(
                Reservation.status == ReservationStatus.PICKED_UP,
                Reservation.picked_up_at >= start,
                Reservation.picked_up_at < end,
                *cafe_filter_listing,
            )
            .group_by(b_res)
        ).all()
    }
    b_claim = _bucket(SuspendedMealClaim.used_at, p.granularity)
    series_suspended = dict(
        db.execute(
            select(b_claim, func.count())
            .where(
                SuspendedMealClaim.status == ClaimStatus.USED,
                SuspendedMealClaim.used_at >= start,
                SuspendedMealClaim.used_at < end,
                *cafe_filter_claim,
            )
            .group_by(b_claim)
        ).all()
    )
    b_ns = _bucket(Reservation.expires_at, p.granularity)
    series_no_show = dict(
        db.execute(
            select(b_ns, func.count())
            .join(MealListing, MealListing.id == Reservation.listing_id)
            .where(
                Reservation.status == ReservationStatus.EXPIRED,
                Reservation.no_show_excused.is_(False),
                Reservation.expires_at >= start,
                Reservation.expires_at < end,
                *cafe_filter_listing,
            )
            .group_by(b_ns)
        ).all()
    )
    series = []
    for k in _bucket_keys(p):
        n, m, e = series_discounted.get(k, (0, ZERO, ZERO))
        series.append(
            {
                "period": k.isoformat(),
                "discounted_delivered": n,
                "suspended_delivered": series_suspended.get(k, 0),
                "kg_measured": str(m.quantize(KG)),
                "kg_estimated": str(e.quantize(KG)),
                "no_shows": series_no_show.get(k, 0),
            }
        )

    # --- yemekhane karşılaştırması ---
    by_cafe = []
    cafes = db.scalars(select(Cafeteria).order_by(Cafeteria.name)).all()
    offered_c = dict(
        db.execute(
            select(MealListing.cafeteria_id, func.sum(MealListing.total_portions))
            .where(MealListing.pickup_start >= start, MealListing.pickup_start < end)
            .group_by(MealListing.cafeteria_id)
        ).all()
    )
    deliv_c = {
        c: (n, Decimal(m), Decimal(e))
        for c, n, m, e in db.execute(
            select(MealListing.cafeteria_id, func.count(Reservation.id), measured_kg, estimated_kg)
            .join(MealListing, MealListing.id == Reservation.listing_id)
            .where(
                Reservation.status == ReservationStatus.PICKED_UP,
                Reservation.picked_up_at >= start,
                Reservation.picked_up_at < end,
            )
            .group_by(MealListing.cafeteria_id)
        ).all()
    }
    susp_c = dict(
        db.execute(
            select(SuspendedMealClaim.cafeteria_id, func.count())
            .where(
                SuspendedMealClaim.status == ClaimStatus.USED,
                SuspendedMealClaim.used_at >= start,
                SuspendedMealClaim.used_at < end,
            )
            .group_by(SuspendedMealClaim.cafeteria_id)
        ).all()
    )
    for c in cafes:
        if p.cafeteria_id and c.id != p.cafeteria_id:
            continue
        o = int(offered_c.get(c.id) or 0)
        n, m, e = deliv_c.get(c.id, (0, ZERO, ZERO))
        s = susp_c.get(c.id, 0)
        if not (c.is_active or o or n or s):
            continue  # pasif ve dönemde hareketsiz yemekhaneler raporu kalabalıklaştırmasın
        by_cafe.append(
            {
                "cafeteria_id": str(c.id),
                "name": c.name,
                "offered_portions": o,
                "discounted_delivered": n,
                "rescue_rate": round(n / o, 4) if o else None,
                "kg_measured": str(m.quantize(KG)),
                "kg_estimated": str(e.quantize(KG)),
                "kg_total": str((m + e).quantize(KG)),
                "suspended_delivered": s,
            }
        )

    kg_m, kg_e = Decimal(kg_m), Decimal(kg_e)
    reserved_total = sum(res_rows.values())
    return {
        "params": {
            "from": p.date_from.isoformat(),
            "to": p.date_to.isoformat(),
            "cafeteria_id": str(p.cafeteria_id) if p.cafeteria_id else None,
            "granularity": p.granularity,
        },
        "waste": {
            "kg_total": str((kg_m + kg_e).quantize(KG)),
            "kg_measured": str(kg_m.quantize(KG)),
            "kg_estimated": str(kg_e.quantize(KG)),
            "portions_measured": int(m_portions),
            "portions_estimated": int(delivered) - int(m_portions),
            "is_estimate": kg_e > 0,
            "method": "Önlenen israf = teslim edilen indirimli porsiyon × porsiyon ağırlığı. "
            "Tahmini kısım gerçek tartım değildir; varsayılan porsiyon ağırlığıyla "
            "hesaplanmıştır. Askıda öğünler ve teslim alınmayan rezervasyonlar dahil "
            "değildir.",
        },
        "discounted": {
            "offered_portions": int(offered),
            "reservations": reserved_total,
            "delivered": int(delivered),
            "no_shows": int(no_show) - int(excused),
            "no_shows_excused": int(excused),
            "cancelled": res_rows.get(ReservationStatus.CANCELLED, 0),
            "rescue_rate": round(int(delivered) / int(offered), 4) if offered else None,
            "pickup_rate": round(int(delivered) / reserved_total, 4) if reserved_total else None,
            "student_savings_tl": str(Decimal(savings).quantize(Decimal("0.01"))),
            "unique_students": int(students_discounted),
        },
        "suspended": {
            "delivered": int(suspended),
            "unique_students": int(students_supported),
            "applications_submitted": sum(apps.values()),
            "applications_approved": apps.get(SupportApplicationStatus.APPROVED, 0)
            + apps.get(SupportApplicationStatus.EXPIRED, 0),
            "applications_rejected": apps.get(SupportApplicationStatus.REJECTED, 0),
            "applications_pending": apps.get(SupportApplicationStatus.PENDING, 0),
        },
        "donations": {
            "count": int(don_count),
            "meals": int(don_meals),
            "amount_tl": str(Decimal(don_tl).quantize(Decimal("0.01"))),
        },
        "total_portions_delivered": int(delivered) + int(suspended),
        "series": series,
        "by_cafeteria": by_cafe,
    }


# ------------------------------------------------------------------ CSV


def _safe(value) -> str:
    """CSV/formül enjeksiyonuna karşı: =, +, -, @ ile başlayan metinler etkisizleştirilir."""
    s = "" if value is None else str(value)
    if s and s[0] in "=+-@\t\r" and not _is_number(s):
        return "'" + s
    return s


def _is_number(s: str) -> bool:
    try:
        Decimal(s.replace(",", "."))
        return True
    except Exception:  # noqa: BLE001
        return False


def _num(value) -> str:
    """Türkçe Excel için ondalık virgül."""
    return "" if value is None else str(value).replace(".", ",")


def to_csv(r: dict) -> str:
    """Türkçe Excel uyumlu CSV: noktalı virgül ayırıcı, ondalık virgül, UTF-8 BOM."""
    out = io.StringIO()
    w = csv.writer(out, delimiter=";", lineterminator="\r\n")
    p = r["params"]
    w.writerow(["Dinamik Yemek İsrafı ve Askıda Öğün Ağı – Rapor"])
    w.writerow(["Dönem", f"{p['from']} – {p['to']}", "Gruplama", p["granularity"]])
    w.writerow([])
    w.writerow(["ÖZET", "Değer"])
    wst, d, s, don = r["waste"], r["discounted"], r["suspended"], r["donations"]
    rows = [
        ("Önlenen israf – toplam (kg)", _num(wst["kg_total"])),
        ("  Ölçülmüş (kg)", _num(wst["kg_measured"])),
        ("  Tahmini (kg) – gerçek tartım değildir", _num(wst["kg_estimated"])),
        ("Teslim edilen toplam porsiyon", r["total_portions_delivered"]),
        ("İndirimli: sunulan porsiyon", d["offered_portions"]),
        ("İndirimli: teslim edilen", d["delivered"]),
        ("İndirimli: kurtarma oranı", _num(d["rescue_rate"])),
        ("İndirimli: teslim alınmayan (no-show)", d["no_shows"]),
        ("İndirimli: öğrenci tasarrufu (TL)", _num(d["student_savings_tl"])),
        ("Askıda öğün: dağıtılan", s["delivered"]),
        ("Askıda öğün: desteklenen öğrenci", s["unique_students"]),
        ("Bağış: adet", don["count"]),
        ("Bağış: öğün", don["meals"]),
        ("Bağış: tutar (TL)", _num(don["amount_tl"])),
    ]
    for row in rows:
        w.writerow([_safe(row[0]), row[1]])
    w.writerow(["Yöntem", _safe(wst["method"])])
    w.writerow([])
    w.writerow(
        ["ZAMAN SERİSİ", "İndirimli teslim", "Askıda öğün", "Ölçülmüş kg", "Tahmini kg", "No-show"]
    )
    for x in r["series"]:
        w.writerow(
            [
                x["period"],
                x["discounted_delivered"],
                x["suspended_delivered"],
                _num(x["kg_measured"]),
                _num(x["kg_estimated"]),
                x["no_shows"],
            ]
        )
    w.writerow([])
    w.writerow(
        [
            "YEMEKHANE",
            "Sunulan",
            "İndirimli teslim",
            "Kurtarma oranı",
            "Ölçülmüş kg",
            "Tahmini kg",
            "Askıda öğün",
        ]
    )
    for c in r["by_cafeteria"]:
        w.writerow(
            [
                _safe(c["name"]),
                c["offered_portions"],
                c["discounted_delivered"],
                _num(c["rescue_rate"]),
                _num(c["kg_measured"]),
                _num(c["kg_estimated"]),
                c["suspended_delivered"],
            ]
        )
    return "﻿" + out.getvalue()
