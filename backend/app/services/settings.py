"""Yöneticinin değiştirebildiği iş kuralı ayarları (dok. §10.1).

Her ayarın tipi ve geçerli aralığı RULES içinde tanımlıdır. Veritabanında olmayan anahtar için
kod içindeki varsayılan kullanılır (migration varsayılanları zaten ekler; bu yalnızca güvenlik ağı).
Tarih ayarları ISO biçiminde ("2027-01-31") saklanır.
"""

import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.errors import AppError
from app.models import SystemSetting
from app.services import audit

SettingValue = int | float | str


@dataclass(frozen=True)
class Rule:
    kind: type  # int | float | date
    default: SettingValue
    minimum: int | float | None
    maximum: int | float | None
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
    # KVKK: Askıda Öğün başvuru gerekçeleri bu kadar gün sonra otomatik anonimleştirilir
    # (geçici varsayım: 1 yıl)
    "statement_retention_days": Rule(int, 365, 30, 1095, "Başvuru gerekçesi saklama süresi (gün)"),
    # VARSAYIM: güz dönemi sonu; Askıda Öğün onaylarının varsayılan bitiş tarihi
    "academic_term_end": Rule(date, "2027-01-31", None, None, "Akademik dönem sonu"),
}


def _typed(rule: Rule, raw: SettingValue) -> SettingValue:
    if rule.kind is date:
        return date.fromisoformat(str(raw)).isoformat()
    return rule.kind(raw)


def get_all(db: Session) -> dict[str, SettingValue]:
    stored = {s.key: s.value for s in db.scalars(select(SystemSetting)).all()}
    return {key: _typed(rule, stored.get(key, rule.default)) for key, rule in RULES.items()}


def get(db: Session, key: str) -> SettingValue:
    rule = RULES[key]
    value = db.scalar(select(SystemSetting.value).where(SystemSetting.key == key))
    return _typed(rule, rule.default if value is None else value)


def get_decimal(db: Session, key: str) -> Decimal:
    return Decimal(str(get(db, key)))


def get_date(db: Session, key: str) -> date:
    return date.fromisoformat(str(get(db, key)))


def _validate(key: str, rule: Rule, value: SettingValue) -> SettingValue:
    if rule.kind is date:
        try:
            parsed = date.fromisoformat(value) if isinstance(value, str) else None
        except ValueError:
            parsed = None
        if parsed is None:
            raise AppError(422, "invalid_setting", f"{rule.label} YYYY-AA-GG biçiminde olmalıdır.")
        if parsed < clock.istanbul_today():
            raise AppError(422, "invalid_setting", f"{rule.label} geçmiş bir tarih olamaz.")
        return parsed.isoformat()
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
    return rule.kind(value)


def update(
    db: Session, changes: dict[str, SettingValue], actor_id: uuid.UUID, ip: str | None
) -> dict[str, SettingValue]:
    if not changes:
        raise AppError(400, "no_changes", "Değiştirilecek ayar belirtilmedi.")
    old = get_all(db)
    typed_changes = {}
    for key, value in changes.items():
        rule = RULES.get(key)
        if rule is None:
            raise AppError(400, "unknown_setting", f"Bilinmeyen ayar: {key}")
        typed_changes[key] = _validate(key, rule, value)
    for key, typed in typed_changes.items():
        row = db.get(SystemSetting, key)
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
        details={k: {"old": old[k], "new": v} for k, v in typed_changes.items()},
        ip_address=ip,
    )
    db.commit()
    return get_all(db)
