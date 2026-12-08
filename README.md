# Kampüs Sofrası

> Dinamik Yemek İsrafı ve Askıda Öğün Ağı

Dokuz Eylül Üniversitesi yemekhanelerinde gün sonunda artan yemekleri doğrulanmış öğrencilere **%60 indirimle** ulaştıran ve ihtiyaç sahibi öğrencilere **Askıda Öğün** desteği sağlayan bir sosyal fayda platformu.

**Durum (08.12.2026):** S0–S6 tamamlandı. Akademik teslim ve demo için hazır; gerçek kullanıma (pilot) geçiş için açık konular [`docs/bilinen-sorunlar.md`](docs/bilinen-sorunlar.md) dosyasındadır. Geliştirme ve testlerde yalnızca **sahte** veri kullanılmıştır.

**Canlı demo:** https://kampus-sofrasi.vercel.app (Vercel + Render + Neon, ücretsiz planlar; ilk açılış 30–60 sn sürebilir). Ayrıntılar: [kurulum-rehberi.md §10](docs/kurulum-rehberi.md#10-canlı-demo-ortamı-vercel--render--neon).

| Belge | İçerik |
|---|---|
| [PROJECT_DOCUMENTATION.md](docs/PROJECT_DOCUMENTATION.md) | Gereksinimler, mimari, iş kuralları, güvenlik/KVKK, sprint planı ve sonuçları, maliyet ve sürdürülebilirlik |
| [kurulum-rehberi.md](docs/kurulum-rehberi.md) | Ayrıntılı kurulum (temiz ortamda doğrulandı), üretim kontrol listesi |
| [kullanici-rehberi.md](docs/kullanici-rehberi.md) · [yonetici-rehberi.md](docs/yonetici-rehberi.md) | Öğrenci, görevli ve yönetici rehberleri |
| [api.md](docs/api.md) · [veritabani-semasi.md](docs/veritabani-semasi.md) | API ve veritabanı şeması (koddan üretilir: `cd backend && python -m scripts.generate_docs`) |
| [test-raporu.md](docs/test-raporu.md) · [bilinen-sorunlar.md](docs/bilinen-sorunlar.md) | Final test raporu ve bilinen sorunlar |
| [sunum-ozeti.md](docs/sunum-ozeti.md) | Proje özeti ve demo akışı |
| [ai-development-log.md](docs/ai-development-log.md) | Gerçekten kullanılan YZ / MCP / Skill araçları |

| Katman | Teknoloji |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy (senkron), Alembic, APScheduler |
| Frontend | React (JavaScript), Vite, Tailwind CSS |
| Veritabanı | PostgreSQL 16 (Docker) |
| Test | pytest, Postman |

## Gereksinimler

- Docker Desktop
- Python 3.12+ (geliştirmede 3.14 kullanılıyor)
- Node.js 20+ ve npm

## Kurulum

```bash
# 1) Ortam dosyaları (gerçek parolaları yalnızca .env dosyalarına yazın; Git'e eklenmez)
cp .env.example .env
cp backend/.env.example backend/.env       # POSTGRES_PASSWORD ile aynı parolayı DATABASE_URL'e yazın
cp frontend/.env.example frontend/.env.local

# 2) Veritabanı
docker compose up -d                        # durum: docker compose ps  -> healthy

# 3) Backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m scripts.seed                       # SAHTE örnek veri: 1 yönetici, 1 görevli, 3 yemekhane, 60 öğrenci
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# 4) Frontend (yeni terminal)
cd frontend
npm install
npm run dev                                  # http://localhost:5173
```

> **Windows notu:** Veritabanı adresinde `localhost` yerine `127.0.0.1` kullanın. `localhost` önce IPv6 (`::1`) adresine çözülür. Docker ise yalnızca IPv4'te dinler, bu yüzden bağlantı zaman aşımına kadar bekler.

## Geliştirmede Giriş Yapma

| Kullanıcı | Giriş | Parola |
|---|---|---|
| Yönetici (Şimal Yaren Akdağ) | `admin@example.edu.tr` | `backend/.env` → `SEED_ADMIN_PASSWORD` (boşsa seed betiği rastgele üretip bir kez yazdırır) |
| Görevli (Selin Ervanur Özdoğan) | `gorevli@example.edu.tr` (seed ile "Örnek Merkez Yemekhanesi"ne atanır) | `backend/.env` → `SEED_STAFF_PASSWORD` |
| Öğrenci | Önce http://localhost:5173/kayit üzerinden kayıt olun (ör. `9990000001`) | Doğrulama kodu **backend konsoluna** yazılır (`EMAIL_BACKEND=console`) |

Örnek öğrenciler `backend/scripts/sample_students.csv` dosyasındadır. Numaralar ve e-postalar **sahtedir**; `9990000001` numarası demo için proje ekibinden Utku Balcıoğlu adına ayrılmıştır, diğer adlar uydurmadır. `9990000020` pasif öğrencidir; kayıt olamaz. Yemekhane adları da **örnektir** (gerçek DEÜ yemekhane adları kesinleşmedi).

**Deneme akışı:** Görevli olarak giriş yapıp "İlanlar" sekmesinden kalan porsiyon ilanı açın → başka bir tarayıcı/gizli pencerede öğrenci olarak giriş yapıp rezerve edin → öğrencinin ekranındaki QR'ı görevli panelindeki "QR ile teslimat" sekmesinde bilgisayar kamerasıyla okutun ya da QR'ın altındaki 8 karakterlik kodu elle girin. Kamera yalnızca `localhost` veya HTTPS üzerinde çalışır (telefonla deneme için HTTPS gerekir). Parolasını unutan kullanıcı giriş sayfasındaki "Parolamı unuttum" bağlantısını kullanır (kod yine backend konsoluna yazılır).

**Askıda Öğün:** Öğrenci "Destek" menüsünden başvurur → yönetici panelinde (`/yonetici`, "Başvurular") onaylar → "Askıda Öğün havuzu" sekmesinden bağış ekler → öğrenci, yemekhanenin **servis saatleri içinde** (örnek: 11:30–14:00, 17:00–19:30; "Yemekhaneler" sekmesinden değiştirilebilir) öğün kodu oluşturur → görevli aynı teslimat ekranında okutur.

**Görevli hesabı:** Yönetici panelinde "Kullanıcılar" sekmesinden oluşturulur. Parola belirlenmez; görevli giriş sayfasındaki "Parolamı unuttum" ile e-postasına gelen kodla kendi parolasını belirler.

**Zamanlayıcı:** Backend başlarken APScheduler da başlar (her 60 sn: süresi dolan rezervasyon ve öğün kodlarını kapatır, teslim süresi biten ilanları kapatır, süresi dolan onayları pasifleştirir, no-show kısıtlamalarını uygular, saklama süresi dolan başvuru gerekçelerini anonimleştirir). Kapatmak için `SCHEDULER_ENABLED=false`.

## Doğrulama

| Komut | Beklenen |
|---|---|
| `curl http://127.0.0.1:8000/api/v1/health` | `{"status":"ok"}` |
| `curl http://127.0.0.1:8000/api/v1/health/db` | `status: ok` (sürüm ve `UTC` yalnızca `DEBUG=true` iken) |
| `cd backend && pytest` | 384 test geçer (ayrı `<db>_test` veritabanı otomatik oluşturulur) |
| `cd backend && alembic check` | `No new upgrade operations detected.` |
| `cd backend && ruff check app tests alembic scripts` | Temiz |
| `cd frontend && npm run lint && npm run build` | Temiz / başarılı |
| http://localhost:5173/durum | Backend ve PostgreSQL "Çalışıyor" |
| http://127.0.0.1:8000/docs | API dokümantasyonu (yalnızca `DEBUG=true`) |

**Postman:** `postman/` klasöründeki koleksiyonu ve `local` ortam dosyasını içe aktarın. Parolaları (`adminPassword`, `staffPassword`, `studentPassword`) **dosyaya yazmayın**, Postman'da yerel olarak girin. `studentUsername` için önceden kayıt olmuş bir sahte öğrenci kullanın. Koleksiyon tekrar çalıştırılabilir: günlük limiti test başında geçici olarak 10'a çıkarır, sonunda 2'ye geri alır. Her koşu öğrenci başına 2 rezervasyon kullandığından aynı sahte öğrenciyle günde en fazla ~5 koşu yapılabilir; sonrasında farklı bir sahte öğrenci kullanın. Askıda öğün talebinin uçtan uca akışı (günlük limit ve servis saatine bağlı) pytest ve görsel testte sınanır. IP hız sınırı (S5) giriş için IP başına 5 dakikada 20 istektir; koleksiyonu kısa aralıklarla çok kez çalıştırırsanız `429 rate_limited` alabilirsiniz (birkaç dakika bekleyin veya geliştirmede backend'i yeniden başlatın; sayaçlar bellektedir). Hız sınırının kendisi pytest ve görsel testte sınanır. Komut satırından:

```bash
npx newman run postman/YemekDayanisma.postman_collection.json -e postman/local.postman_environment.json \
  --env-var adminPassword=<...> --env-var staffPassword=<...> \
  --env-var studentUsername=<öğrenci no> --env-var studentPassword=<...> --working-dir .
```

## Proje Yapısı

```
backend/    FastAPI uygulaması (app/), Alembic migration'ları, pytest testleri
frontend/   React + Vite + Tailwind arayüzü
postman/    API test koleksiyonu
docs/       Proje dokümantasyonu, rehberler, API/şema, test raporu, Jira içe aktarma dosyası, YZ kullanım kaydı, orijinal PDF
```

## Katkı Kuralları

- Dal adı Jira kimliğini içerir: `feature/YDA-17-atomik-rezervasyon`
- `main` dalına doğrudan commit yapılmaz. Pull request ve en az 1 inceleme gerekir.
- `.env` dosyaları ve gerçek öğrenci verileri **asla** commit edilmez.
