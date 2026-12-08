# Veritabanı Şeması

> Bu dosya `backend/scripts/generate_docs.py` ile **SQLAlchemy modellerinden otomatik üretilir**; elle düzenlemeyin. Şemanın kaynağı Alembic migration'larıdır (`backend/alembic/versions`); modeller ile migration'ların uyumu `alembic check` ile doğrulanır.

- PostgreSQL 16 · kimlikler UUID (audit_logs: BIGINT) · zaman damgaları `timestamptz` (UTC saklanır, TR saatiyle gösterilir)
- Durum alanları VARCHAR + CHECK (PostgreSQL ENUM yerine; bkz. dokümantasyon Ek A19)

## İlişki diyagramı

```mermaid
erDiagram
    users ||--o{ audit_logs : "actor_id"
    cafeterias ||--o{ cafeteria_service_windows : "cafeteria_id"
    student_registry ||--o{ email_verifications : "registry_id"
    users ||--o{ email_verifications : "user_id"
    cafeterias ||--o{ meal_listings : "cafeteria_id"
    users ||--o{ meal_listings : "created_by"
    cafeterias ||--o{ qr_tokens : "cafeteria_id"
    suspended_meal_claims ||--o{ qr_tokens : "claim_id"
    reservations ||--o{ qr_tokens : "reservation_id"
    users ||--o{ qr_tokens : "used_by"
    users ||--o{ refresh_tokens : "user_id"
    users ||--o{ reservations : "excused_by"
    meal_listings ||--o{ reservations : "listing_id"
    users ||--o{ reservations : "picked_up_by"
    users ||--o{ reservations : "student_id"
    users ||--o{ sponsors : "user_id"
    cafeterias ||--o{ staff_assignments : "cafeteria_id"
    users ||--o{ staff_assignments : "user_id"
    users ||--o{ support_applications : "decided_by"
    users ||--o{ support_applications : "student_id"
    cafeterias ||--o{ suspended_meal_claims : "cafeteria_id"
    users ||--o{ suspended_meal_claims : "student_id"
    suspended_meals ||--o{ suspended_meal_claims : "suspended_meal_id"
    users ||--o{ suspended_meal_claims : "used_by"
    users ||--o{ suspended_meal_donations : "recorded_by"
    sponsors ||--o{ suspended_meal_donations : "sponsor_id"
    suspended_meal_donations ||--o{ suspended_meals : "donation_id"
    users ||--o{ system_settings : "updated_by"
    users ||--o{ user_restrictions : "created_by"
    users ||--o{ user_restrictions : "lifted_by"
    users ||--o{ user_restrictions : "user_id"
    student_registry ||--o{ users : "registry_id"
```

## Tablolar (18)

### `audit_logs`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `id` | bigint | hayır | Identity() | PK |
| `actor_id` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `action` | varchar(64) | hayır |  |  |
| `entity_type` | varchar(64) | evet |  |  |
| `entity_id` | varchar(64) | evet |  |  |
| `details` | jsonb | evet |  |  |
| `ip_address` | varchar(45) | evet |  |  |
| `created_at` | timestamp with time zone | hayır | now() |  |

**Kısıtlar ve indeksler**

- INDEX `ix_audit_logs_created_at` (created_at)
- INDEX `ix_audit_logs_entity` (entity_type, entity_id)

### `cafeteria_service_windows`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `cafeteria_id` | uuid | hayır |  | FK → `cafeterias.id` (CASCADE) |
| `label` | varchar(40) | evet |  |  |
| `start_time` | time without time zone | hayır |  |  |
| `end_time` | time without time zone | hayır |  |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_cafeteria_service_windows_window_order`: `end_time > start_time`
- INDEX `ix_cafeteria_service_windows_cafeteria_id` (cafeteria_id)

### `cafeterias`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `name` | varchar(120) | hayır |  |  |
| `location` | varchar(200) | evet |  |  |
| `is_active` | boolean | hayır | true |  |
| `id` | uuid | hayır |  | PK |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `updated_at` | timestamp with time zone | hayır | now() |  |

**Kısıtlar ve indeksler**

- UNIQUE `uq_cafeterias_name` (name)

### `email_verifications`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `registry_id` | uuid | evet |  | FK → `student_registry.id` (CASCADE) |
| `user_id` | uuid | evet |  | FK → `users.id` (CASCADE) |
| `purpose` | varchar(32) | hayır |  |  |
| `code_hash` | varchar(64) | hayır |  |  |
| `expires_at` | timestamp with time zone | hayır |  |  |
| `attempts` | integer | hayır | 0 |  |
| `consumed_at` | timestamp with time zone | evet |  |  |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_email_verifications_attempts_non_negative`: `attempts >= 0`
- CHECK `ck_email_verifications_exactly_one_subject`: `num_nonnulls(registry_id, user_id) = 1`
- CHECK `ck_email_verifications_verification_purpose`: `email_verifications.purpose IN (__[POSTCOMPILE_param_1])`
- INDEX `ix_email_verifications_registry_created` (registry_id, created_at)
- INDEX `ix_email_verifications_user_created` (user_id, created_at)

### `meal_listings`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `cafeteria_id` | uuid | hayır |  | FK → `cafeterias.id` (RESTRICT) |
| `created_by` | uuid | hayır |  | FK → `users.id` (RESTRICT) |
| `name` | varchar(120) | hayır |  |  |
| `description` | varchar(500) | evet |  |  |
| `allergens` | varchar(300) | evet |  |  |
| `normal_price` | numeric(10, 2) | hayır |  |  |
| `discount_rate` | numeric(5, 2) | hayır |  |  |
| `discounted_price` | numeric(10, 2) | hayır |  |  |
| `total_portions` | integer | hayır |  |  |
| `remaining_portions` | integer | hayır |  |  |
| `portion_weight_kg` | numeric(5, 3) | hayır |  |  |
| `portion_weight_measured` | boolean | hayır | false |  |
| `pickup_start` | timestamp with time zone | hayır |  |  |
| `pickup_end` | timestamp with time zone | hayır |  |  |
| `status` | varchar(32) | hayır | ACTIVE |  |
| `closed_at` | timestamp with time zone | evet |  |  |
| `id` | uuid | hayır |  | PK |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `updated_at` | timestamp with time zone | hayır | now() |  |

**Kısıtlar ve indeksler**

- CHECK `ck_meal_listings_discount_rate_range`: `discount_rate >= 0 AND discount_rate <= 100`
- CHECK `ck_meal_listings_discount_valid`: `discounted_price >= 0 AND discounted_price <= normal_price`
- CHECK `ck_meal_listings_listing_status`: `meal_listings.status IN (__[POSTCOMPILE_param_1])`
- CHECK `ck_meal_listings_normal_price_positive`: `normal_price > 0`
- CHECK `ck_meal_listings_pickup_window`: `pickup_end > pickup_start`
- CHECK `ck_meal_listings_remaining_within_total`: `remaining_portions >= 0 AND remaining_portions <= total_portions`
- CHECK `ck_meal_listings_total_range`: `total_portions > 0 AND total_portions <= 2000`
- CHECK `ck_meal_listings_weight_positive`: `portion_weight_kg > 0`
- INDEX `ix_meal_listings_cafeteria_status` (cafeteria_id, status)
- INDEX `ix_meal_listings_status_pickup_end` (status, pickup_end)

### `qr_tokens`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `kind` | varchar(32) | hayır |  |  |
| `reservation_id` | uuid | evet |  | FK → `reservations.id` (RESTRICT) |
| `claim_id` | uuid | evet |  | FK → `suspended_meal_claims.id` (RESTRICT) |
| `cafeteria_id` | uuid | hayır |  | FK → `cafeterias.id` (RESTRICT) |
| `nonce` | varchar(32) | hayır |  |  |
| `token_hash` | varchar(64) | hayır |  |  |
| `manual_code_hash` | varchar(64) | hayır |  |  |
| `expires_at` | timestamp with time zone | hayır |  |  |
| `used_at` | timestamp with time zone | evet |  |  |
| `used_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `revoked_at` | timestamp with time zone | evet |  |  |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_qr_tokens_qr_kind`: `qr_tokens.kind IN (__[POSTCOMPILE_param_1])`
- CHECK `ck_qr_tokens_subject_by_kind`: `(kind = 'RESERVATION' AND reservation_id IS NOT NULL AND claim_id IS NULL) OR (kind = 'SUSPENDED_MEAL' AND claim_id IS NOT NULL AND reservation_id IS NULL)`
- CHECK `ck_qr_tokens_used_by_required`: `used_at IS NULL OR used_by IS NOT NULL`
- UNIQUE `uq_qr_tokens_claim_id` (claim_id)
- UNIQUE `uq_qr_tokens_reservation_id` (reservation_id)
- UNIQUE `uq_qr_tokens_token_hash` (token_hash)
- INDEX `ix_qr_tokens_manual_code_hash` (manual_code_hash)
- UNIQUE INDEX `uq_qr_tokens_active_manual_code` (manual_code_hash) WHERE `used_at IS NULL AND revoked_at IS NULL`

### `refresh_tokens`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `user_id` | uuid | hayır |  | FK → `users.id` (CASCADE) |
| `token_hash` | varchar(64) | hayır |  |  |
| `expires_at` | timestamp with time zone | hayır |  |  |
| `revoked_at` | timestamp with time zone | evet |  |  |
| `revoked_reason` | varchar(32) | evet |  |  |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_refresh_tokens_revoke_reason`: `refresh_tokens.revoked_reason IN (__[POSTCOMPILE_param_1])`
- UNIQUE `uq_refresh_tokens_token_hash` (token_hash)
- INDEX `ix_refresh_tokens_user_id` (user_id)

### `reservations`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `listing_id` | uuid | hayır |  | FK → `meal_listings.id` (RESTRICT) |
| `student_id` | uuid | hayır |  | FK → `users.id` (RESTRICT) |
| `status` | varchar(32) | hayır |  |  |
| `normal_price_snapshot` | numeric(10, 2) | hayır |  |  |
| `price_snapshot` | numeric(10, 2) | hayır |  |  |
| `reserved_at` | timestamp with time zone | hayır |  |  |
| `expires_at` | timestamp with time zone | hayır |  |  |
| `picked_up_at` | timestamp with time zone | evet |  |  |
| `picked_up_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `cancelled_at` | timestamp with time zone | evet |  |  |
| `cancel_reason` | varchar(32) | evet |  |  |
| `no_show_excused` | boolean | hayır | false |  |
| `excused_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `excused_at` | timestamp with time zone | evet |  |  |
| `excuse_note` | varchar(300) | evet |  |  |
| `id` | uuid | hayır |  | PK |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `updated_at` | timestamp with time zone | hayır | now() |  |

**Kısıtlar ve indeksler**

- CHECK `ck_reservations_cancel_consistency`: `(status = 'CANCELLED') = (cancel_reason IS NOT NULL AND cancelled_at IS NOT NULL)`
- CHECK `ck_reservations_cancel_reason`: `reservations.cancel_reason IN (__[POSTCOMPILE_param_1])`
- CHECK `ck_reservations_excuse_only_expired`: `NOT no_show_excused OR (status = 'EXPIRED' AND excused_at IS NOT NULL)`
- CHECK `ck_reservations_expiry_after_reservation`: `expires_at > reserved_at`
- CHECK `ck_reservations_pickup_consistency`: `status <> 'PICKED_UP' OR picked_up_at IS NOT NULL`
- CHECK `ck_reservations_reservation_status`: `reservations.status IN (__[POSTCOMPILE_param_1])`
- INDEX `ix_reservations_listing_status` (listing_id, status)
- INDEX `ix_reservations_status_expires` (status, expires_at)
- INDEX `ix_reservations_status_picked_up` (status, picked_up_at)
- INDEX `ix_reservations_student_reserved` (student_id, reserved_at)

### `sponsors`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `name` | varchar(150) | hayır |  |  |
| `type` | varchar(32) | hayır |  |  |
| `is_anonymous` | boolean | hayır | false |  |
| `contact_note` | varchar(300) | evet |  |  |
| `user_id` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `id` | uuid | hayır |  | PK |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `updated_at` | timestamp with time zone | hayır | now() |  |

**Kısıtlar ve indeksler**

- CHECK `ck_sponsors_sponsor_type`: `sponsors.type IN (__[POSTCOMPILE_param_1])`

### `staff_assignments`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `user_id` | uuid | hayır |  | PK; FK → `users.id` (CASCADE) |
| `cafeteria_id` | uuid | hayır |  | PK; FK → `cafeterias.id` (CASCADE) |
| `created_at` | timestamp with time zone | hayır | now() |  |

### `student_registry`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `student_no` | varchar(20) | hayır |  |  |
| `full_name` | varchar(150) | hayır |  |  |
| `university_email` | varchar(254) | hayır |  |  |
| `is_active` | boolean | hayır | true |  |
| `id` | uuid | hayır |  | PK |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `updated_at` | timestamp with time zone | hayır | now() |  |

**Kısıtlar ve indeksler**

- UNIQUE `uq_student_registry_student_no` (student_no)
- UNIQUE `uq_student_registry_university_email` (university_email)

### `support_applications`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `student_id` | uuid | hayır |  | FK → `users.id` (RESTRICT) |
| `status` | varchar(32) | hayır |  |  |
| `statement` | varchar(1000) | evet |  |  |
| `submitted_at` | timestamp with time zone | hayır |  |  |
| `decided_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `decided_at` | timestamp with time zone | evet |  |  |
| `decision_note` | varchar(500) | evet |  |  |
| `valid_until` | date | evet |  |  |
| `expired_at` | timestamp with time zone | evet |  |  |
| `anonymized_at` | timestamp with time zone | evet |  |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_support_applications_approved_has_validity`: `(status = 'APPROVED') <= (valid_until IS NOT NULL)`
- CHECK `ck_support_applications_decision_recorded`: `(status IN ('APPROVED', 'REJECTED')) <= (decided_at IS NOT NULL)`
- CHECK `ck_support_applications_support_application_status`: `support_applications.status IN (__[POSTCOMPILE_param_1])`
- INDEX `ix_support_applications_status_submitted` (status, submitted_at)
- UNIQUE INDEX `uq_support_applications_one_active` (student_id) WHERE `status IN ('PENDING', 'APPROVED')`

### `suspended_meal_claims`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `suspended_meal_id` | uuid | hayır |  | FK → `suspended_meals.id` (RESTRICT) |
| `student_id` | uuid | hayır |  | FK → `users.id` (RESTRICT) |
| `cafeteria_id` | uuid | hayır |  | FK → `cafeterias.id` (RESTRICT) |
| `status` | varchar(32) | hayır |  |  |
| `claimed_at` | timestamp with time zone | hayır |  |  |
| `expires_at` | timestamp with time zone | hayır |  |  |
| `used_at` | timestamp with time zone | evet |  |  |
| `used_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `cancelled_at` | timestamp with time zone | evet |  |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_suspended_meal_claims_claim_status`: `suspended_meal_claims.status IN (__[POSTCOMPILE_param_1])`
- CHECK `ck_suspended_meal_claims_expiry_after_claim`: `expires_at > claimed_at`
- CHECK `ck_suspended_meal_claims_used_consistency`: `status <> 'USED' OR used_at IS NOT NULL`
- INDEX `ix_suspended_meal_claims_status_expires` (status, expires_at)
- INDEX `ix_suspended_meal_claims_status_used` (status, used_at)
- INDEX `ix_suspended_meal_claims_student_claimed` (student_id, claimed_at)
- UNIQUE INDEX `uq_suspended_meal_claims_unit_active` (suspended_meal_id) WHERE `status IN ('CLAIMED', 'USED')`

### `suspended_meal_donations`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `sponsor_id` | uuid | evet |  | FK → `sponsors.id` (RESTRICT) |
| `meal_count` | integer | hayır |  |  |
| `amount_tl` | numeric(12, 2) | evet |  |  |
| `note` | varchar(300) | evet |  |  |
| `donated_on` | date | hayır |  |  |
| `recorded_by` | uuid | hayır |  | FK → `users.id` (RESTRICT) |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_suspended_meal_donations_amount_non_negative`: `amount_tl IS NULL OR amount_tl >= 0`
- CHECK `ck_suspended_meal_donations_meal_count_range`: `meal_count > 0 AND meal_count <= 10000`

### `suspended_meals`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `donation_id` | uuid | hayır |  | FK → `suspended_meal_donations.id` (RESTRICT) |
| `status` | varchar(32) | hayır | AVAILABLE |  |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `used_at` | timestamp with time zone | evet |  |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_suspended_meals_suspended_meal_status`: `suspended_meals.status IN (__[POSTCOMPILE_param_1])`
- INDEX `ix_suspended_meals_status_created` (status, created_at)

### `system_settings`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `key` | varchar(64) | hayır |  | PK |
| `value` | jsonb | hayır |  |  |
| `updated_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `updated_at` | timestamp with time zone | hayır | now() |  |

### `user_restrictions`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `user_id` | uuid | hayır |  | FK → `users.id` (CASCADE) |
| `reason` | varchar(32) | hayır |  |  |
| `starts_at` | timestamp with time zone | hayır |  |  |
| `ends_at` | timestamp with time zone | hayır |  |  |
| `no_show_count` | integer | evet |  |  |
| `created_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `note` | varchar(300) | evet |  |  |
| `lifted_by` | uuid | evet |  | FK → `users.id` (SET NULL) |
| `lifted_at` | timestamp with time zone | evet |  |  |
| `lift_note` | varchar(300) | evet |  |  |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `id` | uuid | hayır |  | PK |

**Kısıtlar ve indeksler**

- CHECK `ck_user_restrictions_lift_consistency`: `(lifted_at IS NULL) = (lifted_by IS NULL)`
- CHECK `ck_user_restrictions_period_order`: `ends_at > starts_at`
- CHECK `ck_user_restrictions_restriction_reason`: `user_restrictions.reason IN (__[POSTCOMPILE_param_1])`
- INDEX `ix_user_restrictions_user_ends` (user_id, ends_at)

### `users`

| Sütun | Tür | Boş olabilir | Varsayılan | Anahtar |
|---|---|---|---|---|
| `role` | varchar(32) | hayır |  |  |
| `status` | varchar(32) | hayır | ACTIVE |  |
| `email` | varchar(254) | evet |  |  |
| `full_name` | varchar(150) | evet |  |  |
| `registry_id` | uuid | evet |  | FK → `student_registry.id` (RESTRICT) |
| `password_hash` | varchar(255) | hayır |  |  |
| `email_verified_at` | timestamp with time zone | evet |  |  |
| `failed_login_attempts` | integer | hayır | 0 |  |
| `locked_until` | timestamp with time zone | evet |  |  |
| `last_login_at` | timestamp with time zone | evet |  |  |
| `token_version` | integer | hayır | 0 |  |
| `id` | uuid | hayır |  | PK |
| `created_at` | timestamp with time zone | hayır | now() |  |
| `updated_at` | timestamp with time zone | hayır | now() |  |

**Kısıtlar ve indeksler**

- CHECK `ck_users_failed_login_attempts_non_negative`: `failed_login_attempts >= 0`
- CHECK `ck_users_identity_by_role`: `(role = 'student' AND registry_id IS NOT NULL AND email IS NULL AND full_name IS NULL) OR (role <> 'student' AND registry_id IS NULL AND email IS NOT NULL AND full_name IS NOT NULL)`
- CHECK `ck_users_user_role`: `users.role IN (__[POSTCOMPILE_param_1])`
- CHECK `ck_users_user_status`: `users.status IN (__[POSTCOMPILE_param_1])`
- UNIQUE `uq_users_email` (email)
- UNIQUE `uq_users_registry_id` (registry_id)
