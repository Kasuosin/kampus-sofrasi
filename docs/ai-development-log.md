# Yapay Zekâ, MCP ve Skills Kullanım Kaydı

Bu dosya, projede **gerçekten kullanılan** yapay zekâ araçlarının kaydıdır. Dokümantasyonun §24 ve §25 bölümleri bu kayda dayanır.

**Kurallar**
- Yalnızca gerçekten çağrılan araçlar yazılır. Ortamda bağlı olması "kullanıldı" anlamına gelmez.
- Her oturum için tarih, araç, amaç ve sonuç yazılır.
- YZ'nin önerip ekibin **karar verdiği** konular ayrıca belirtilir.

---

## 07.12.2026 – S1: Backend altyapısı, öğrenci kayıt ve doğrulama

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | — | **Kullanılmadı** |
| Yerleşik araçlar | Read / Write / Edit / Grep | Model, servis, API, test, frontend ve doküman dosyaları |
| Yerleşik araçlar | PowerShell | Alembic (revision/upgrade/downgrade/check), pytest, ruff, oxlint, build, seed, gerçek sunucuyla uçtan uca testler |
| Yerleşik araçlar | TaskStop | Takılan bir arka plan komutunu durdurma (S0'dan) |
| Komut satırı aracı | Newman (`npx newman@6`, projeye eklenmedi) | Postman koleksiyonunun çalıştırılması |
| Yardımcı betik (geçici) | Postman koleksiyon üretici | Koleksiyon JSON'unun elle yazım hatası olmadan üretilmesi |

**Ekibin verdiği kararlar:** §7.5 yorumu geçici karar; günlük limitte öğrencinin kendi iptalleri sayılır; askıda öğün QR'ı 15 dk ve süre dolunca öğün havuza döner (no-show sayılmaz); gerekçeler 1 akademik yıl sonra anonimleştirilir (geçici varsayım) ve yalnızca yöneticiye açıktır; GitHub uzak deposu şimdilik bağlanmayacak.

**YZ'nin önerip uyguladığı tasarım kararları** (raporda gerekçeleriyle sunuldu, ekip onayına açık):
- Parolanın kayıt isteğinde değil, kod doğrulanırken belirlenmesi (başkasının numarasıyla önceden parola belirlemeyi engeller).
- Kayıt isteğine her durumda aynı yanıt (numara taramasını engeller).
- Doğrulama kodunun HMAC ile saklanması; durum alanlarında VARCHAR + CHECK; öğrenci kişisel verisinin tek tabloda tutulması.
- Refresh token rotation + yeniden kullanım tespiti + iki sekme yarışı için 30 sn tolerans.

**YZ'nin tespit edip düzelttiği sorunlar:**
- `User.registry` ilişki adının SQLAlchemy'nin iç `registry` özniteliğiyle çakışması (uyarı) → `student_record` olarak yeniden adlandırıldı.
- CSV içe aktarmada iki öğrencinin e-postaları yer değiştirdiğinde UNIQUE kısıtının ara adımda ihlali → iki aşamalı güncelleme.
- İki sekme aynı anda oturum yenilediğinde tüm oturumların yanlışlıkla kapanması → 30 sn tolerans + frontend'de yeniden deneme.
- Seed betiği çıktısında parolaları maskelediğim için rastgele üretilen yönetici/görevli parolalarına erişilemez hale geldi (YZ hatası) → iki hesap silinip, parolalar yerel `.env` dosyasına (Git dışı) yazılarak yeniden oluşturuldu.

**Doğrulama (S1):** pytest 66/66, `alembic check` temiz, Postman 31/31 (Newman), ruff/oxlint temiz, build başarılı, gerçek sunucu ve Vite proxy üzerinden uçtan uca akış çalışıyor. **Frontend tarayıcıda görsel olarak test edilmedi.**

---

## 07.12.2026 – S0: Gereksinim analizi, mimari ve altyapı

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | — | **Kullanılmadı** |
| Yerleşik araçlar | Read / Write / Edit | Dosya okuma ve oluşturma (doküman, backend, frontend iskeleti) |
| Yerleşik araçlar | PowerShell | Docker, pip/npm kurulumu, Alembic, pytest, ruff, build, uçtan uca testler |
| Yerleşik araçlar | AskUserQuestion | Teknoloji seçimleri için kullanıcıya soru (kullanıcı soruları reddedip kararları yazılı verdi) |
| Python kütüphanesi | pypdf | PDF metninin çıkarılması. Read aracı PDF'i okuyamadı, çünkü sistemde `pdftoppm` yok |
| Yardımcı betik | Jira görev üretici (geçici) | `docs/jira-import.csv` ve §19 tablolarının tek kaynaktan, tutarlı üretilmesi |
| Yardımcı betik | Metin koruma denetimi (geçici) | PDF'teki 196 cümle/maddenin Markdown'da korunduğunun denetlenmesi |

**Ekibin verdiği kararlar (YZ yalnızca önerdi):**
- Teknoloji yığını: FastAPI, senkron SQLAlchemy, APScheduler, React + Vite (JS), Tailwind, PostgreSQL (Docker), Alembic, pytest, Postman. YZ'nin ilk önerisi NestJS/TypeScript idi; ekip reddetti.
- Ödeme kapsam dışı, kasada ödeme yok.
- Sponsor giriş yapmaz, bağışları yönetici girer.
- Askıda Öğün: başvuru + yönetici onayı.
- Suistimal limitleri: 1 aktif, günde 2, 30 günde 3 no-show → 7 gün, günde 1 askıda öğün.
- 4 kişilik ekip ve 2 haftalık sprint: **varsayım**.

**YZ'nin tespit edip düzelttiği sorunlar:**
- PDF'in §7.5'te kesik olduğu ve §8–§28'in metninin bulunmadığı.
- Windows'ta `localhost` → IPv6 nedeniyle veritabanı bağlantısının süresiz beklemesi. Adres `127.0.0.1` yapıldı ve `connect_timeout` eklendi.
- npm kurulumunda geçici ağ hatası (`ECONNRESET`). Yeniden deneme ayarlarıyla çözüldü.

**Doğrulama (S0):** pytest 2/2, Postman koleksiyonu Newman ile 5/5 (Newman `npx` ile geçici çalıştırıldı, projeye bağımlılık olarak eklenmedi), ruff temiz, oxlint temiz, `npm run build` başarılı, `npm audit` 0 açık, uçtan uca istek zinciri çalışıyor.
