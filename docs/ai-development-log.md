# Yapay Zekâ, MCP ve Skills Kullanım Kaydı

Bu dosya, projede **gerçekten kullanılan** yapay zekâ araçlarının kaydıdır. Dokümantasyonun §24 ve §25 bölümleri bu kayda dayanır.

**Kurallar**
- Yalnızca gerçekten çağrılan araçlar yazılır. Ortamda bağlı olması "kullanıldı" anlamına gelmez.
- Her oturum için tarih, araç, amaç ve sonuç yazılır.
- YZ'nin önerip ekibin **karar verdiği** konular ayrıca belirtilir.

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

**Doğrulama:** pytest 2/2, Postman koleksiyonu Newman ile 5/5 (Newman `npx` ile geçici çalıştırıldı, projeye bağımlılık olarak eklenmedi), ruff temiz, oxlint temiz, `npm run build` başarılı, `npm audit` 0 açık, uçtan uca istek zinciri çalışıyor.
