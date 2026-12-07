"""Yöneticinin değiştirebildiği iş kuralı ayarları (dok. §10.1).

Her ayarın tipi ve geçerli aralığı RULES içinde tanımlıdır. Veritabanında olmayan anahtar için
kod içindeki varsayılan kullanılır (migration varsayılanları zaten ekler; bu yalnızca güvenlik ağı).
"""

import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import SystemSetting
from app.services import audit


@dataclass(frozen=True)
class Rule:
    kind: type
    default: int | float
    minimum: int | float
    maximum: int | float
    label: str


RULES: dict[str, Rule] = {
    "discount_rate": Rule(int, 60, 0, 90, "İndirim oranı (%)"),
    "reservation_ttl_minutes": Rule(int, 15, 5, 60, "Rezervasyon geçerlilik süresi (dk)"),
    "daily_reservation_limit": Rule(int, 2, 1, 10, "Günlük rezervasyon limiti"),
    "max_active_reservations": Rule(int, 1, 1, 3, "Aynı anda aktif rezervasyon"),
    "default_portion_weight_kg": Rule(float, 0.4, 0.05, 2.0, "Varsayılan porsiyon ağırlığı (kg)"),
    "no_show_window_days": Rule(int, 30, 7, 180, "No-show sayım penceresi (gün)"),
    "no_show_threshold": Rule(int, 3, 1, 10, "Kısıtlama için no-show sayısı"),
    "restriction_days": Rule(int, 7, 1, 60, "Kısıtlama süresi (gün)"),
    "daily_suspended_meal_limit": Rule(int, 1, 1, 3, "Günlük askıda öğün limiti"),
}


def get_all(db: Session) -> dict[str, int | float]:
    stored = {s.key: s.value for s in db.scalars(select(SystemSetting)).all()}
    return {key: rule.kind(stored.get(key, rule.default)) for key, rule in RULES.items()}


def get(db: Session, key: str) -> int | float:
    rule = RULES[key]
    value = db.scalar(select(SystemSetting.value).where(SystemSetting.key == key))
    return rule.kind(rule.default if value is None else value)


def get_decimal(db: Session, key: str) -> Decimal:
    return Decimal(str(get(db, key)))


def update(
    db: Session, changes: dict[str, int | float], actor_id: uuid.UUID, ip: str | None
) -> dict[str, int | float]:
    if not changes:
        raise AppError(400, "no_changes", "Değiştirilecek ayar belirtilmedi.")
    old = get_all(db)
    for key, value in changes.items():
        rule = RULES.get(key)
        if rule is None:
            raise AppError(400, "unknown_setting", f"Bilinmeyen ayar: {key}")
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise AppError(422, "invalid_setting", f"{rule.label} sayısal olmalıdır.")
        if rule.kind is int and value != int(value):
            raise AppError(422, "invalid_setting", f"{rule.label} tam sayı olmalıdır.")
        if not rule.minimum <= value <= rule.maximum:
            raise AppError(
                422,
                "invalid_setting",
                f"{rule.label} {rule.minimum} ile {rule.maximum} arasında olmalıdır.",
            )
        row = db.get(SystemSetting, key)
        typed = rule.kind(value)
        if row is None:
            db.add(SystemSetting(key=key, value=typed, updated_by=actor_id))
        else:
            row.value = typed
            row.updated_by = actor_id
    audit.record(
        db,
        "SETTINGS_UPDATED",
        actor_id=actor_id,
        entity_type="system_settings",
        details={k: {"old": old[k], "new": RULES[k].kind(v)} for k, v in changes.items()},
        ip_address=ip,
    )
    db.commit()
    return get_all(db)
