# Test Raporu (S6 – final)

**Tarih:** 08.12.2026 · **Kapsam:** S0–S6'da geliştirilen tüm özellikler · **Ortam:** Windows 11, Python 3.14, Node 20+, PostgreSQL 16.16 (Docker), Microsoft Edge (headless)

> Bu rapordaki tüm sayılar gerçek komut çıktılarından alınmıştır. Başarısız olan testler ve nedenleri aşağıda **gizlenmeden** listelenmiştir. Performans ölçümlerinde kullanılan veri **sahtedir** ve yalnızca sorgu süresini ölçmek içindir; gerçek kullanım, bağış veya israf verisi değildir.

## 1. Özet

| Test türü | Araç | Sonuç (S6 final) |
|---|---|---|
| Birim + entegrasyon | pytest (gerçek PostgreSQL) | **384/384 geçti** (~75–145 sn) |
| Yetki matrisi | pytest, 64 uç nokta × 4 kimlik | **110/110** (otomatik; yeni uç nokta sınıflandırılmazsa kırılır) |
| Güvenlik | pytest | **19/19** (S6) + önceki sprintlerin güvenlik testleri |
| Eşzamanlılık | pytest, çoklu thread | 14 test × **10 tekrar = 140/140** |
| Performans | pytest (N+1) + yük verisiyle ölçüm | 5/5; ölçümler §6 |
| API | Postman / Newman | **96 istek, 174/174 kontrol**, art arda 2 kez |
| Tarayıcı (görsel) | Playwright + Edge, mobil 390 px + masaüstü 1280 px | **201/201 adım** (6 betik) |
| Migration | Alembic | 7 migration; upgrade → downgrade → upgrade; `alembic check` temiz |
| Statik analiz | ruff, oxlint | Temiz |
| Build | Vite | Başarılı |
| Temiz ortam kurulumu | Boş klasör + yeni veritabanı | Kurulum, migration, seed, 384 test, lint, build ve çalışan sunucu **başarılı** |
| Gizli bilgi taraması | `git grep` (tüm geçmiş) | 6 commit'te gizli değer veya `.env` **yok** |

## 2. Sprintlere göre gelişim

| Sprint | pytest | Postman (kontrol) | Görsel test | Öne çıkan |
|---|---|---|---|---|
| S0 | sağlık testleri | 5/5 | — | İskelet, Docker, migration altyapısı |
| S1 | 66/66 | 31/31 | yapılmadı (B1) | Kayıt, e-posta doğrulama, JWT, CSV içe aktarma |
| S2 | 145/145 | 79/79 | 21 adım | Atomik rezervasyon, limitler, süre aşımı, parola sıfırlama |
| S3 | 174/174 | 102/102 | 19/19 | QR teslimat, sahte kamera ile gerçek okuma |
| S4 | 218/218 | 128/128 | 24/24 | Askıda Öğün, yönetici paneli |
| S5 | 249/249 | 161/161 | 30/30 | No-show, raporlar, hız sınırı, KVKK anonimleştirme |
| **S6** | **384/384** | **174/174** | **201/201** | Yetki matrisi, güvenlik, performans, regresyon |

## 3. pytest dağılımı (384)

| Dosya | Test | Kapsam |
|---|---|---|
| `test_s6_authorization_matrix.py` | 110 | Tüm uç noktalar: oturumsuz/geçersiz token 401, yetkisiz rol 403 |
| `test_support.py` | 44 | Askıda Öğün başvuru, havuz, servis saati, QR, damgalanmayı önleme |
| `test_qr_delivery.py` | 29 | QR üretimi/doğrulama, tek kullanım, yanlış yemekhane, deneme sınırı |
| `test_reservations.py` | 25 | Atomik rezervasyon, limitler, iptal, süre aşımı, gün sınırı |
| `test_staff_listings.py` | 20 | İlan oluşturma, fiyat hesabı, porsiyon ekleme, kapatma |
| `test_s6_security.py` | 19 | Hata yanıtlarında sızıntı, token sahteciliği, CORS, LIKE, hız sınırı, üretim korumaları |
| `test_registration.py` | 18 | Kayıt, kod, parola kuralları, eşzamanlı doğrulama |
| `test_no_show.py` | 15 | 30 günde 3 → 7 gün, çift sayım yok, Askıda Öğün muafiyeti, düzeltme |
| `test_registry_import.py` | 13 | CSV içe aktarma, deneme modu, ya hep ya hiç |
| `test_login.py` | 12 | Giriş, kilit, askıya alınan kullanıcı |
| `test_password_reset.py`, `test_tokens.py` | 11 + 11 | Parola sıfırlama, refresh rotation, tekrar kullanım tespiti |
| `test_s5_security_privacy.py` | 10 | KVKK anonimleştirme (idempotent), IP hız sınırı, güvenlik başlıkları |
| `test_security.py` | 10 | Parola özeti, JWT, doğrulama kodu |
| `test_admin_cafeterias.py`, `test_scheduler.py` | 8 + 8 | Yemekhane yönetimi; zamanlayıcı (paralel çalıştırma) |
| `test_time_rules.py` | 7 | Türkiye saati / gün sınırı |
| `test_reports.py` | 6 | **100 × 0,4 kg = 40 kg tahmini** + ölçülmüş kg ayrı; CSV |
| `test_s6_performance.py` | 5 | Sayfalama, sorgu sayısının veri miktarıyla artmaması (N+1) |
| `test_health.py` | 3 | Sağlık; sürüm bilgisinin yalnızca geliştirmede verilmesi |

## 4. Güvenlik denetimi (S6)

| Konu | İnceleme yöntemi | Sonuç |
|---|---|---|
| SQL injection | Tüm ham SQL ve dinamik sorgular tarandı | ORM/parametreli sorgular; tek dinamik parça (rapor gruplaması) beyaz listeden + savunma kontrolü eklendi. **Düzeltildi:** kullanıcı aramasında `%`/`_` joker karakterleri düz metin olarak aranıyor |
| XSS | Frontend'de ham HTML, `eval`, token saklama tarandı | `dangerouslySetInnerHTML` yok (React kaçışlar). Access token yalnızca bellekte; `localStorage` kullanılmıyor. Güvenlik başlıkları (`nosniff`, `X-Frame-Options: DENY`) |
| CSRF | Cookie kullanımı incelendi | Refresh cookie httpOnly + SameSite=Strict + dar yol; diğer istekler `Authorization` başlığıyla → CSRF uygulanamaz. İzinsiz CORS kökeni reddi testli |
| Kimlik / oturum | Kod incelemesi + testler | JWT algoritması sabit, `exp/iat/sub/type` zorunlu; `alg=none`, başka anahtar, değiştirilmiş rol, süresi dolmuş token reddi testli. Refresh rotation + tekrar kullanımda tüm oturumların kapanması. Rol her istekte veritabanından |
| Parola özeti | Kod incelemesi | Argon2id (pwdlib önerilen ayarlar); 10–128 karakter; giriş hatasında hesap varlığı belli edilmez |
| QR güvenliği | S3 testleri + inceleme | Rastgele nonce + HMAC(SECRET_KEY); veritabanında yalnızca özet; tek kullanım (satır kilidi); süre ve yemekhane kontrolü; görevli başına hatalı okutma sınırı + şüpheli kaydı |
| Yetkisiz rol erişimi | Otomatik matris (110 test) | Tüm uç noktalarda doğru 401/403 |
| Hız sınırı | Eksik analizi | S5'teki 7 kovaya **refresh** (600/dk) ve **raporlar** (30/dk) eklendi. **S6'da bulunan hata:** refresh için ilk konan 60/dk sınırı normal kullanımda oturumları düşürüyordu (her sayfa açılışı 1 refresh) → 600/dk'ya çıkarıldı, regresyon testiyle korunuyor |
| Gizli bilgiler | Tüm Git geçmişi tarandı | `.env` dosyası ve gizli değer **hiçbir commit'te yok**; özel anahtar/API anahtarı örüntüsü yok |
| Hata mesajlarında sızıntı | Testler | **Düzeltildi:** beklenmeyen hatalar artık iç bilgi (SQL, yığın) içermeyen standart Türkçe 500 yanıtı; 404/405 standart biçimde; doğrulama hataları girilen değeri yansıtmıyor. **Düzeltildi:** herkese açık `/health/db` PostgreSQL sürümünü yalnızca `DEBUG=true` iken veriyor |
| Üretim yapılandırması | Testler | Üretimde DEBUG, console e-posta, güvensiz cookie, varsayılan anahtar, **kapalı hız sınırı** ve **HTTPS olmayan CORS** ile açılış reddediliyor (son ikisi S6'da eklendi) |
| Bağımlılıklar | `npm audit` | 0 açık. Python için otomatik açık taraması (ör. pip-audit) **yapılmadı** (bilinen sorun B37) |

## 5. Frontend / görsel test (Edge, headless)

| Betik | Adım | Kapsam |
|---|---|---|
| S6 – tüm rotalar | 94/94 | Anonim + öğrenci/görevli/yönetici, mobil ve masaüstü: başlık, yatay taşma, yetkisiz rol yönlendirmeleri, giriş sonrası hedefe dönüş, çıkış, tüm yönetici/görevli sekmeleri (bozuk metin taraması), boş listeler, bozuk bağlantı taraması, 404, hatalı giriş/kayıt mesajları |
| S6 – hata durumları | 13/13 | API 500 dönerken 6 yönetici sekmesi Türkçe hata + **Tekrar dene** ile toparlanıyor |
| S2 regresyon | 21/21 | Kayıt → doğrulama → giriş, ilan, rezervasyon, geri sayım, iptal, parola sıfırlama, 404, durum sayfası |
| S3 regresyon | 19/19 | QR, **sahte kamera videosuyla gerçek okuma**, elle kod, tekrar kullanım/iptal/süre hataları |
| S4 regresyon | 24/24 | Askıda Öğün başvuru → onay → bağış → kod → teslim; görevlinin türü ayırt edememesi; yönetici sekmeleri |
| S5 regresyon | 30/30 | No-show kutusunun 3 durumu, raporlar, CSV, yazdırma/PDF, no-show yönetimi, 429 mesajı |
| **Toplam** | **201/201** | Tarayıcı konsolunda JavaScript hatası yok (yalnızca testlerin bilerek ürettiği HTTP 401/404/409/410 kayıtları) |

**Regresyonda bulunan ve düzeltilen sorunlar (S6):**
1. Refresh hız sınırı oturumları düşürüyordu (yukarıda).
2. `/durum` sayfası "S0 iskeleti, özellikler sonraki sprintlerde" diyordu → güncellendi.
3. Görevli üst çubuğunda "Yemekhane Görevlisi · Yemekhane Görevlisi" (örnek ad = rol adı; B12) → örnek adlar "Örnek Görevli/Yönetici" yapıldı.
4. Görevli paneli yenilenince seçili sekme kayboluyordu → sekme adreste tutuluyor (yönetici paneliyle tutarlı).
5. Yönetici panelinde ~10 veri yüklemesinde hata yakalama ve yüklenme göstergesi yoktu (API hatasında sessiz boş ekran) → standart yüklenme/hata durumu + "Tekrar dene".
6. Kayıt ekranında kişisel veri bilgilendirmesi yoktu → kısa bilgilendirme eklendi (onaylı KVKK metni hâlâ bekleniyor, B35).

**Test betiklerindeki eskimiş beklentiler (uygulama hatası değil, düzeltildi):** S2 betiği görevli panelinin S3'te sekmeli hale geldiğini bilmiyordu; S3 betiği S4 kararıyla kaldırılan yemek adını teslimat geçmişinde arıyordu; arka plan logunun tamponlanması kod okumayı geciktiriyordu.

## 6. Performans

**Yük verisi (SAHTE, ayrı veritabanında):** 3 yemekhane, 3.000 öğrenci, 365 gün × 6 ilan = 2.190 ilan, **262.800 rezervasyon**, 20.000 askıda öğün. Her senaryo 5 kez; medyan:

| Senaryo | Süre (ms) | SQL sorgusu |
|---|---|---|
| Rapor – 365 gün / aylık | ~255 | 15 |
| Rapor – 365 gün / haftalık | ~256 | 15 |
| Rapor – 92 gün / günlük | ~115 | 15 |
| Rapor – 30 gün / günlük / 1 yemekhane | 72 → **51** (S6 indeksiyle) | 15 |
| Özet istatistik | ~77 | 11 |
| Öğrenci no-show durumu | ~6 | 5 |
| Yönetici öğrenci arama | ~7 | 1 |

- **Sorgu sayısı veri miktarından bağımsızdır** (N+1 yok); ilan ve rapor uçları için testle korunuyor.
- **Eklenen indeksler (S6 migration):** `reservations(status, picked_up_at)`, `suspended_meal_claims(status, used_at)`. Kısa dönem raporlarında tam tablo taraması yerine indeks kullanılıyor; 1 yıllık raporda fark yok (tablonun çoğu okunuyor, beklenen durum).
- **Sayfalama:** başvurular, bağışlar ve kullanıcılar için `limit/offset` (önceden 200/100 kayıtta sessizce kesiliyordu); arayüzde sayfa düğmeleri.
- **Gereksiz API çağrıları:** görsel testte her tam sayfa yüklemesinin 1 refresh yaptığı görüldü (token bellekte tutulduğu için tasarım gereği). Öğrenci ekranındaki 5/30 sn'lik yoklama (B10/B15) bilinçli tercih olarak korundu.
- **Ölçülmeyenler:** eşzamanlı çok kullanıcılı yük testi (ör. 1.000 eşzamanlı istek) ve gerçek sunucu donanımında ölçüm yapılmadı (B38).

## 7. Temiz ortamda kurulum (tekrarlanabilirlik)

Depo dosyaları (Git'in izleyeceği 166 dosya; `.env`, `.venv`, `node_modules` hariç) boş bir klasöre kopyalandı; yeni rastgele parolalarla ortam dosyaları oluşturuldu; ayrı Docker projesiyle **boş** veritabanı (5433 portu) açıldı:

| Adım | Sonuç |
|---|---|
| `pip install -r requirements-dev.txt` (yeni sanal ortam) | Başarılı |
| `alembic upgrade head` / `alembic check` | 7 migration / temiz |
| `python -m scripts.seed` | 3 yemekhane, servis saatleri, görevli ataması, 60 sahte öğrenci |
| `ruff check` / `pytest` | Temiz / **384/384** (test veritabanı otomatik oluştu) |
| `npm ci` / `npm run lint` / `npm run build` | Başarılı |
| Sunucu başlatma + `/health`, `/health/db`, korumalı uç nokta | 200, 200, 401 |

Tek gözlem: `docker-compose.yml`'deki sabit konteyner adı aynı makinede ikinci kurulumla çakışıyor; test için yalnızca konteyner adı bir override dosyasıyla değiştirildi (B36).

## 8. Yapılmayan / sınırlı testler

| Test | Durum |
|---|---|
| Gerçek telefon kamerası | Yapılmadı (ekip kararı; bilgisayar ve sahte kamera ile test edildi) |
| Üretim ortamı (HTTPS, ters vekil, SMTP) | Kurulmadı; yalnızca yapılandırma korumaları testli |
| Çok kullanıcılı yük testi | Yapılmadı; sorgu süreleri tek istemciyle ölçüldü |
| Ekran okuyucu ve klavye ile erişilebilirlik | Yapılmadı. Görsel testler öğeleri erişilebilir adları ve rolleriyle (etiket, düğme adı, `role="tab"`, `role="alert"`) bulduğu için bu adların varlığı dolaylı olarak doğrulandı; her sayfada `h1` başlığı kontrol edildi |
| Python bağımlılık açık taraması | Yapılmadı |
| Görsel test betiklerinin depoya eklenmesi | Eklenmedi (B11); betikler geliştirme sırasında geçici klasörde tutuldu |

## 9. Nasıl tekrar çalıştırılır?

```bash
cd backend && pytest                              # 384 test
cd backend && pytest -k "concurren or parallel or race or simultaneous or eszaman"   # eşzamanlılık
cd backend && ruff check app tests alembic scripts && alembic check
cd frontend && npm run lint && npm run build
npx newman run postman/YemekDayanisma.postman_collection.json -e postman/local.postman_environment.json \
  --env-var adminPassword=<...> --env-var staffPassword=<...> \
  --env-var studentUsername=<öğrenci no> --env-var studentPassword=<...> --working-dir .
cd backend && python -m scripts.generate_docs     # docs/api.md ve veritabani-semasi.md'yi koddan yeniden üretir
```
