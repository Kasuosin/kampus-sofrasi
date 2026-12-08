# API Dokümantasyonu

Toplam **64** uç nokta.

> Bu dosya `backend/scripts/generate_docs.py` ile **koddan otomatik üretilir**; elle düzenlemeyin.
> Makinece okunabilir tam şema: [`openapi.json`](openapi.json) (Postman/Swagger'a içe aktarılabilir).
> Geliştirme modunda (`DEBUG=true`) etkileşimli belge: `http://127.0.0.1:8000/docs`.

- **Taban yol:** `/api/v1` · **Biçim:** JSON · **Kimlik:** `Authorization: Bearer <access_token>`
- **Refresh token:** httpOnly, SameSite=Strict cookie (`/api/v1/auth` yolunda).
- **Hata biçimi:** `{"detail": "<Türkçe mesaj>", "code": "<makine kodu>"}`; doğrulama hatalarında ek `fields` listesi (gönderilen değer yansıtılmaz). 404/405/500 de aynı biçimdedir.
- **Yetki:** Rol her istekte veritabanından okunur. Rolü uymayan istek `403 forbidden`, oturumsuz istek `401` alır (tüm uç noktalar için otomatik testle doğrulanır: `tests/test_s6_authorization_matrix.py`).
- **Hız sınırı:** Bazı uç noktalar IP başına sınırlıdır; aşılırsa `429 rate_limited` + `Retry-After` (bkz. PROJECT_DOCUMENTATION §10.3).
- **Sayfalama:** Listeler `limit` ve `offset` sorgu parametreleriyle sayfalanır.

## Sağlık

| Yöntem | Yol | Rol | Sorgu | Gövde alanları | Açıklama |
|---|---|---|---|---|---|
| `GET` | `/health` | Herkes |  |  | Uygulamanın ayakta olduğunu doğrular (veritabanına dokunmaz). |
| `GET` | `/health/db` | Herkes |  |  | Veritabanı bağlantısını doğrular. |

## Kimlik doğrulama

| Yöntem | Yol | Rol | Sorgu | Gövde alanları | Açıklama |
|---|---|---|---|---|---|
| `POST` | `/auth/login` | Herkes |  | {username, password} | Öğrenci numarası veya e-posta + parola ile giriş. Access token döner; refresh token httpOnly cookie'ye yazılır. |
| `POST` | `/auth/logout` | Herkes |  |  | Oturumu kapatır: refresh token iptal edilir ve cookie silinir. |
| `GET` | `/auth/me` | Giriş yapmış |  |  | Giriş yapmış kullanıcının bilgileri (rol, görünen ad, e-posta, öğrenci numarası). |
| `POST` | `/auth/password-reset/confirm` | Herkes |  | {username, code, new_password} | Kodu doğrular ve yeni parolayı belirler. Tüm açık oturumlar sonlandırılır. |
| `POST` | `/auth/password-reset/request` | Herkes |  | {username} | Parola sıfırlama kodu ister. Yanıt, hesabın var olup olmamasından bağımsız olarak AYNIDIR. |
| `POST` | `/auth/refresh` | Herkes |  |  | httpOnly cookie'deki refresh token ile yeni access token alınır (token döndürülür). |
| `POST` | `/auth/register` | Herkes |  | {student_no} | 1. adım: Öğrenci numarası listede ise üniversite e-postasına kod gönderilir. |
| `POST` | `/auth/verify-email` | Herkes |  | {student_no, code, password} | 2. adım: Kod doğrulanır, parola belirlenir ve hesap etkinleştirilir. |

## Öğrenci – ilan ve rezervasyon

| Yöntem | Yol | Rol | Sorgu | Gövde alanları | Açıklama |
|---|---|---|---|---|---|
| `GET` | `/listings` | Öğrenci |  |  | Şu an rezerve edilebilir ilanlar (aktif yemekhane, porsiyon > 0, teslim süresi bitmemiş). |
| `GET` | `/listings/{listing_id}` | Öğrenci |  |  | Tek ilanın ayrıntısı (yalnızca şu an öğrencilere görünen ilanlar). |

| `POST` | `/reservations` | Öğrenci |  | {listing_id} | İndirimli rezervasyon oluşturur (porsiyon atomik düşülür; limitler ve no-show kısıtlaması uygulanır). |
| `GET` | `/reservations/me` | Öğrenci |  |  | Aktif rezervasyon, geçmiş, günlük kullanım, sunucu saati ve no-show durumu. |
| `POST` | `/reservations/{reservation_id}/cancel` | Öğrenci |  |  | Öğrencinin kendi aktif rezervasyonunu iptal eder; porsiyon iade edilir, QR geçersizleşir. |
| `GET` | `/reservations/{reservation_id}/qr` | Öğrenci |  |  | Aktif rezervasyonun teslimat QR'ı. İptal edilmiş/süresi dolmuş/teslim alınmış ise 410. |

| `GET` | `/me/no-show` | Öğrenci |  |  | No-show sayacı ve (varsa) aktif indirimli rezervasyon kısıtlaması. |

## Öğrenci – Askıda Öğün

| Yöntem | Yol | Rol | Sorgu | Gövde alanları | Açıklama |
|---|---|---|---|---|---|
| `POST` | `/support/applications` | Öğrenci |  | {statement} | Askıda Öğün başvurusu (gerekçe isteğe bağlı; aynı anda tek bekleyen/geçerli başvuru). |
| `GET` | `/support/cafeterias` | Öğrenci |  |  | Yemekhaneler, servis saatleri ve şu an açık olup olmadıkları. |
| `POST` | `/support/claims` | Öğrenci |  | {cafeteria_id} | Servis saatinde havuzdan bir öğün ayırır ve tek kullanımlık QR üretir. |
| `POST` | `/support/claims/{claim_id}/cancel` | Öğrenci |  |  | Öğrencinin aktif askıda öğün kodunu iptal eder; öğün havuza döner (no-show sayılmaz). |
| `GET` | `/support/claims/{claim_id}/qr` | Öğrenci |  |  | Askıda öğün kodunun QR içeriği ve kısa kodu (410: kullanılmış / süresi dolmuş / iptal). |
| `GET` | `/support/me` | Öğrenci |  |  | Öğrencinin Askıda Öğün durumu: başvurular, geçerlilik, aktif kod, havuzda öğün var mı. |

## Görevli

| Yöntem | Yol | Rol | Sorgu | Gövde alanları | Açıklama |
|---|---|---|---|---|---|
| `GET` | `/staff/context` | Görevli |  |  | Görevlinin aktif yemekhaneleri ve ilan formunda gösterilecek fiyat/ağırlık ayarları. |
| `GET` | `/staff/deliveries` | Görevli | `cafeteria_id` |  | Bugünün (TR) teslimatları. Öğrenci kimliği ve teslimat türü gösterilmez. |
| `POST` | `/staff/deliveries/verify` | Görevli |  | {cafeteria_id, code} | QR'ı (veya kısa kodu) doğrular; tüm kontroller geçerse teslimatı atomik olarak tamamlar. |
| `GET` | `/staff/listings` | Görevli |  |  | Görevlinin atandığı yemekhanelerin bugünkü ilanları ve rezervasyon/teslim sayıları. |
| `POST` | `/staff/listings` | Görevli |  | {cafeteria_id, name, description, allergens, normal_price, total_portions, pickup_start, pickup_end, portion_weight_kg} | Kalan porsiyon ilanı oluşturur (indirimli fiyat sunucuda hesaplanır; saatler TR saatidir). |
| `POST` | `/staff/listings/{listing_id}/add-portions` | Görevli |  | {count} | İlana porsiyon ekler (porsiyon yalnızca artırılabilir). |
| `POST` | `/staff/listings/{listing_id}/close` | Görevli |  |  | İlanı erken kapatır; aktif rezervasyonlar iptal edilir (öğrencinin hakkından sayılmaz). |

## Yönetici

| Yöntem | Yol | Rol | Sorgu | Gövde alanları | Açıklama |
|---|---|---|---|---|---|
| `GET` | `/admin/audit-logs` | Yönetici | `action`?, `suspicious`?, `limit`?, `offset`? |  | İşlem geçmişi (sayfalı; işlem türü ve 'yalnızca şüpheli' filtresi). |
| `GET` | `/admin/cafeterias` | Yönetici |  |  | Tüm yemekhaneler (pasifler dahil) ve servis saatleri. |
| `POST` | `/admin/cafeterias` | Yönetici |  | {name, location} | Yemekhane ekler (ad benzersiz; büyük/küçük harf duyarsız). |
| `PATCH` | `/admin/cafeterias/{cafeteria_id}` | Yönetici |  | {name, location, is_active} | Ad/konum düzenleme ve pasifleştirme (is_active=false). Yemekhaneler silinmez. |
| `PUT` | `/admin/cafeterias/{cafeteria_id}/service-windows` | Yönetici |  | {windows} | Servis aralıklarını (TR saati, her gün) TOPTAN değiştirir. Askıda öğün QR'ı yalnızca bu aralıklarda oluşturulabilir. |
| `GET` | `/admin/cafeterias/{cafeteria_id}/staff` | Yönetici |  |  | Yemekhaneye atanmış görevliler. |
| `PUT` | `/admin/cafeterias/{cafeteria_id}/staff/{user_id}` | Yönetici |  |  | Görevliyi yemekhaneye atar. |
| `DELETE` | `/admin/cafeterias/{cafeteria_id}/staff/{user_id}` | Yönetici |  |  | Görevlinin yemekhane atamasını kaldırır. |
| `GET` | `/admin/donations` | Yönetici | `limit`?, `offset`? |  | Bağışlar (sayfalı; anonim sponsor adı gizlenir). |
| `POST` | `/admin/donations` | Yönetici |  | {sponsor_id, meal_count, amount_tl, note, donated_on} | Bağışı kaydeder ve havuza meal_count adet öğün ekler (tek transaction). |
| `POST` | `/admin/registry/import` | Yönetici | `dry_run`?, `deactivate_missing`? | dosya (multipart) | Üniversite öğrenci listesini içe aktarır (ya hep ya hiç). |
| `GET` | `/admin/reports` | Yönetici | `from`, `to`, `cafeteria_id`?, `granularity`? |  | Dönemsel rapor (TR saati). Önlenen israf: ölçülmüş ve tahmini kg AYRI verilir. |
| `GET` | `/admin/reports.csv` | Yönetici | `from`, `to`, `cafeteria_id`?, `granularity`? |  | Dönem raporunu Türkçe Excel uyumlu CSV olarak indirir (kişisel veri içermez; indirme kaydedilir). |
| `POST` | `/admin/reservations/{reservation_id}/excuse` | Yönetici |  | {note} | Hatalı no-show kaydını mazeretli sayar (sayaçtan düşer). Aktif kısıtlamayı kaldırmaz. |
| `POST` | `/admin/restrictions/{restriction_id}/lift` | Yönetici |  | {note} | Aktif no-show kısıtlamasını gerekçeyle kaldırır (kayıt silinmez). |
| `GET` | `/admin/settings` | Yönetici |  |  | Sistem ayarları (limitler, oranlar, süreler) ve geçerli aralıkları. |
| `PATCH` | `/admin/settings` | Yönetici |  | {values} | Ayarları değiştirir; tümü önce doğrulanır, değişiklik işlem kaydına yazılır. |
| `GET` | `/admin/sponsors` | Yönetici |  |  | Sponsorlar. |
| `POST` | `/admin/sponsors` | Yönetici |  | {name, type, is_anonymous, contact_note} | Sponsor ekler (sponsorlar sisteme giriş yapmaz). |
| `PATCH` | `/admin/sponsors/{sponsor_id}` | Yönetici |  | {name, type, is_anonymous, contact_note} | Sponsor bilgilerini günceller. |
| `POST` | `/admin/staff` | Yönetici |  | {full_name, email, cafeteria_ids} | Görevli hesabı oluşturur. Görevli parolasını "Parolamı unuttum" ile kendisi belirler. |
| `GET` | `/admin/staff-users` | Yönetici |  |  | Atanabilir görevli hesapları. |
| `PATCH` | `/admin/staff/{user_id}` | Yönetici |  | {full_name, email} | Görevlinin adını ve e-postasını günceller. |
| `GET` | `/admin/stats/overview` | Yönetici |  |  | Bağış, havuz, başvuru ve dağıtım istatistikleri. İndirimli ve askıda öğün AYRI sayılır. |
| `GET` | `/admin/support-applications` | Yönetici | `status`?, `limit`?, `offset`? |  | Liste görünümünde gerekçe metni YOKTUR; yalnızca ayrıntı uç noktası (kayıt altına alınarak) gösterir. |
| `GET` | `/admin/support-applications/{application_id}` | Yönetici |  |  | Başvuru ayrıntısı ve gerekçesi; her görüntüleme işlem kaydına yazılır. |
| `POST` | `/admin/support-applications/{application_id}/approve` | Yönetici |  | {valid_until, note} | Başvuruyu onaylar (geçerlilik varsayılanı akademik dönem sonu). |
| `POST` | `/admin/support-applications/{application_id}/reject` | Yönetici |  | {note} | Başvuruyu reddeder (not öğrenciye gösterilir). |
| `GET` | `/admin/suspended-meals/pool` | Yönetici |  |  | Askıda Öğün havuzu: kullanılabilir, aktif kodda ayrılmış ve dağıtılan öğün sayıları. |
| `GET` | `/admin/users` | Yönetici | `role`?, `q`?, `limit`?, `offset`? |  | Kullanıcı listesi ve arama (rol, öğrenci no, ad, e-posta; sayfalı). |
| `POST` | `/admin/users/{user_id}/activate` | Yönetici |  |  | Askıya alınmış kullanıcıyı yeniden etkinleştirir. |
| `GET` | `/admin/users/{user_id}/audit-logs` | Yönetici | `limit`?, `offset`? |  | Kullanıcının yaptığı ve kullanıcı üzerinde yapılan işlemler. |
| `GET` | `/admin/users/{user_id}/no-shows` | Yönetici |  |  | Son 90 günün teslim alınmayan rezervasyonları ve kısıtlama geçmişi. |
| `POST` | `/admin/users/{user_id}/suspend` | Yönetici |  | {reason} | Hesabı askıya alır; kullanıcının tüm oturumları anında sonlanır. |
