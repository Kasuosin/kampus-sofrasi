# Kurulum Rehberi

Bu rehberdeki adımlar **S6'da temiz bir ortamda baştan sona doğrulanmıştır** (08.12.2026): depodaki dosyalar boş bir klasöre kopyalandı, yeni ve boş bir veritabanı oluşturuldu, bağımlılıklar sıfırdan kuruldu; 7 migration, seed, 384 pytest testi, lint ve build hatasız tamamlandı (ayrıntı: [test-raporu.md](test-raporu.md)).

## 1. Gereksinimler

| Araç | Sürüm | Not |
|---|---|---|
| Docker Desktop | güncel | PostgreSQL 16 konteyneri için |
| Python | 3.12 veya üstü | Geliştirme ve doğrulama 3.14 ile yapıldı |
| Node.js + npm | 20 veya üstü | Frontend |
| Git | güncel | |

İnternet bağlantısı yalnızca bağımlılıkların ilk kurulumu için gerekir.

## 2. Kaynak kodu ve ortam dosyaları

```bash
git clone <depo-adresi> YemekDayanisma
cd YemekDayanisma

cp .env.example .env                        # Docker (PostgreSQL) ayarları
cp backend/.env.example backend/.env        # Backend ayarları
cp frontend/.env.example frontend/.env.local
```

`.env` dosyalarını düzenleyin:

| Dosya | Değişken | Ne yazılmalı |
|---|---|---|
| `.env` | `POSTGRES_PASSWORD` | Güçlü bir parola |
| `backend/.env` | `DATABASE_URL` | Aynı parola: `postgresql+psycopg://yemek:<parola>@127.0.0.1:5432/yemek_dayanisma` |
| `backend/.env` | `SECRET_KEY` | En az 32 karakter rastgele değer: `python -c "import secrets; print(secrets.token_urlsafe(64))"` |
| `backend/.env` | `SEED_ADMIN_PASSWORD`, `SEED_STAFF_PASSWORD` | Örnek yönetici/görevli parolası (boş bırakılırsa seed betiği rastgele üretip **bir kez** ekrana yazar) |

> ⚠️ `.env` dosyaları **Git'e eklenmez** (`.gitignore`). Depoda yalnızca `.env.example` dosyaları bulunur. `frontend/.env.local` içine asla gizli bilgi yazmayın: `VITE_` değişkenleri tarayıcıya gömülür.

> **Windows notu:** Veritabanı adresinde `localhost` yerine `127.0.0.1` kullanın. `localhost` önce IPv6'ya çözülür; Docker yalnızca IPv4'te dinlediği için bağlantı zaman aşımına kadar bekler.

## 3. Veritabanı

```bash
docker compose up -d
docker compose ps          # STATUS: healthy
```

Port yalnızca `127.0.0.1`'e açılır (dışarıdan erişilemez). Farklı port için kök `.env`'de `POSTGRES_PORT`'u ve `DATABASE_URL`'i birlikte değiştirin.

## 4. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt      # yalnızca çalıştırmak için: requirements.txt
alembic upgrade head                     # 7 migration (S1 … S6)
python -m scripts.seed                   # SAHTE örnek veri
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Seed betiği şunları oluşturur (varsa dokunmaz, tekrar çalıştırılabilir):
- 1 yönetici (`admin@example.edu.tr`) ve 1 görevli (`gorevli@example.edu.tr`)
- 3 **örnek** yemekhane ve servis saatleri (11:30–14:00, 17:00–19:30); görevli ilk yemekhaneye atanır
- `scripts/sample_students.csv` içindeki **60 sahte öğrenci** (9990000001–9990000060; `9990000020` pasiftir ve kayıt olamaz). Gerçek kişi verisi yoktur.

Zamanlanmış işler (süresi dolan rezervasyon/kod, ilan kapatma, onay süresi, no-show kısıtlaması, KVKK anonimleştirme) backend ile birlikte başlar. Kapatmak için `SCHEDULER_ENABLED=false`.

## 5. Frontend

```bash
cd frontend
npm ci                                   # package-lock.json'daki sürümlerle
npm run dev                              # http://localhost:5173
```

Geliştirmede Vite, `/api` isteklerini `http://127.0.0.1:8000`'e yönlendirir (`VITE_DEV_API_PROXY`).

## 6. Kurulumu doğrulama

| Kontrol | Komut / adres | Beklenen |
|---|---|---|
| API | `curl http://127.0.0.1:8000/api/v1/health` | `{"status":"ok"}` |
| Veritabanı | `curl http://127.0.0.1:8000/api/v1/health/db` | `"status":"ok"` (sürüm yalnızca `DEBUG=true` iken) |
| Arayüz | http://localhost:5173/durum | Backend ve PostgreSQL "Çalışıyor" |
| Migration | `cd backend && alembic current` / `alembic check` | `0aac37d956c9 (head)` / `No new upgrade operations detected.` |
| Testler | `cd backend && pytest` | 384 test geçer (~1,5–2,5 dk). Ayrı `<db>_test` veritabanını kendisi oluşturur |
| Lint | `ruff check app tests alembic scripts` ve `cd frontend && npm run lint` | Temiz |
| Build | `cd frontend && npm run build` | Başarılı |
| API testleri | Postman/Newman (bkz. [README](../README.md#doğrulama)) | 174/174 kontrol |

## 7. İlk kullanım

1. **Yönetici:** http://localhost:5173/giris → `admin@example.edu.tr` + `SEED_ADMIN_PASSWORD`. Bkz. [yonetici-rehberi.md](yonetici-rehberi.md).
2. **Görevli:** `gorevli@example.edu.tr` + `SEED_STAFF_PASSWORD`.
3. **Öğrenci:** http://localhost:5173/kayit → örnek numara (ör. `9990000001`). Geliştirmede (`EMAIL_BACKEND=console`) doğrulama kodu **backend konsoluna** yazılır. Bkz. [kullanici-rehberi.md](kullanici-rehberi.md).

## 8. Üretime geçiş notları (yapılmadı; kontrol listesi)

Bu proje kapsamında **üretim ortamına kurulum yapılmamıştır**. Üretime geçerken:

| Konu | Yapılacak |
|---|---|
| Ortam | `APP_ENV=production`, `DEBUG=false` |
| E-posta | `EMAIL_BACKEND=smtp` + üniversite SMTP bilgileri |
| HTTPS | Ters vekil (ör. Nginx) + sertifika (Let's Encrypt). `COOKIE_SECURE=true`. Kamera ile QR okuma HTTPS ister |
| CORS | `CORS_ORIGINS` yalnızca `https://` adres(ler) |
| Hız sınırı | `RATE_LIMIT_ENABLED=true`; ters vekilde de `limit_req`; vekil arkasındaysa `TRUST_PROXY_HEADERS=true` |
| Gizli anahtar | Yeni `SECRET_KEY` (değişirse aktif QR kodları ve oturumlar geçersizleşir) |
| Öğrenci listesi | Gerçek liste yalnızca üretimde, yönetici panelinden CSV ile yüklenir; geliştirme ortamına alınmaz |
| Yedekleme | Günlük `pg_dump` + geri yükleme denemesi |
| Frontend | `npm run build` çıktısı (`frontend/dist`) statik olarak sunulur; `/api` ters vekille backend'e yönlendirilir |

Uygulama, üretimde güvensiz ayarla (DEBUG açık, console e-posta, güvensiz cookie, varsayılan gizli anahtar, kapalı hız sınırı, HTTPS olmayan CORS) **açılmayı reddeder**.

## 9. Sık karşılaşılan sorunlar

| Belirti | Neden / çözüm |
|---|---|
| Backend açılırken bağlantı uzun süre bekliyor | `DATABASE_URL`'de `localhost` → `127.0.0.1` yapın |
| `password authentication failed` | `.env` ve `backend/.env` parolaları farklı; konteyner ilk oluşturulduğu parolayı korur (`docker compose down -v` veriyi siler) |
| Doğrulama kodu gelmiyor | Geliştirmede kod backend konsolundadır. Numara listede değilse veya hesap zaten varsa yanıt aynıdır ama kod gönderilmez (numara taramasına karşı) |
| `429 Çok fazla istek` | IP hız sınırı; mesajdaki süre kadar bekleyin. Geliştirmede backend'i yeniden başlatmak sayaçları sıfırlar |
| Kamera açılmıyor | Kamera yalnızca `localhost` veya HTTPS'te çalışır; tarayıcı izni gerekir. Kısa kod ile elle giriş her zaman kullanılabilir |
| Aynı makinede ikinci kurulum | `docker-compose.yml` konteyner adı sabittir (`yemek_db`); ikinci kopya için ayrı proje adı, port ve konteyner adı gerekir |
