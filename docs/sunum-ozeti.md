# Kampüs Sofrası — Proje Özeti

> Dinamik Yemek İsrafı ve Askıda Öğün Ağı

**Dokuz Eylül Üniversitesi · Akademik proje · Durum: S0–S6 tamamlandı (08.12.2026)**

> Bu özet yalnızca **gerçekleştirilmiş ve test edilmiş** işleri "yapıldı" olarak sunar. Sistem henüz gerçek kullanıcılarla çalıştırılmamıştır. Bu nedenle bu belgede **hiçbir gerçek kullanıcı, bağış, israf azaltımı veya performans rakamı yoktur**. Geliştirme ve testlerde yalnızca **sahte** öğrenci verisi kullanılmıştır. Ekip, tarih ve maliyet bilgileri **varsayımdır**.

---

## 1. Kamu sorunu

İki kamusal sorun aynı yerde, üniversite yemekhanesinde buluşur:

1. **Gıda israfı:** Kamu kaynağıyla üretilen yemeğin bir kısmı gün sonunda tüketilmeden kalabilir ve imha edilebilir. Bu durum BM Sürdürülebilir Kalkınma Amacı **12.3** (gıda israfını yarıya indirme) ile doğrudan ilgilidir.
2. **Öğrencinin beslenmeye erişimi:** Ekonomik zorluk yaşayan öğrenciler düzenli beslenmekte güçlük çekebilir. Bu konu BM SKA **2** (Açlığa Son) kapsamındadır.

Bu iki sorun arasında bir **dijital buluşma mekanizması** yoktur: kalan yemekten öğrencinin haberi olmaz, ihtiyaç sahibine onurlu bir destek kanalı da bulunmaz. DEÜ'ye özgü israf verisi de tutulmamaktadır.

> Kaynak notu: Genel gıda israfı rakamları (FAO, UNEP *Food Waste Index Report*) sunumdan önce ekip tarafından güncel kaynaklardan doğrulanmalıdır; bu belgede doğrulanmamış rakam kullanılmamıştır.

## 2. Çözüm yaklaşımı

| İlke | Uygulama |
|---|---|
| **Tahmin değil, anlık arz** | Görevli, kapanıştan yaklaşık 1 saat önce **gerçekten kalan** porsiyonu ilan eder |
| **Doğrulanmış erişim** | Yalnızca üniversite listesinde bulunan ve üniversite e-postasını doğrulayan öğrenciler hesap açabilir |
| **Adil dağıtım** | %60 indirim; aynı anda 1 aktif ve günde 2 rezervasyon; 15 dakikalık geçerlilik; 30 günde 3 kez teslim alınmazsa 7 gün kısıtlama |
| **Güvenli teslimat** | Tek kullanımlık QR veya 8 karakterlik kod, görevli ekranında birkaç saniyede okunur |
| **Onurlu destek (Askıda Öğün)** | Başvuru + yönetici onayı; sponsor bağışlarıyla beslenen öğün havuzu; görevli, öğrencinin destek aldığını **ayırt edemez** |
| **Ölçülebilir etki** | Her porsiyonun yolculuğu kaydedilir; önlenen israf **ölçülmüş** ve **tahmini** kg olarak **ayrı** raporlanır |

```mermaid
flowchart LR
    G[Görevli<br/>kalan porsiyonu ilan eder] --> L[İlan<br/>%60 indirim]
    L --> O[Doğrulanmış öğrenci<br/>rezerve eder]
    O --> Q[QR / kısa kod<br/>15 dk]
    Q --> T[Görevli okutur<br/>teslim]
    S[Sponsor bağışı] --> H[Askıda Öğün havuzu]
    B[Öğrenci başvurusu] --> Y[Yönetici onayı] --> K[Servis saatinde<br/>öğün kodu]
    H --> K --> T
    T --> R[Raporlar: porsiyon,<br/>ölçülmüş / tahmini kg]
```

## 3. Sosyal fayda (beklenen; henüz ölçülmedi)

| Paydaş | Beklenen fayda |
|---|---|
| Öğrenci | Uygun fiyatlı sıcak yemek; ihtiyaç sahibine ücretsiz öğün, damgalanmadan |
| Yemekhane / üniversite | Atılacak yemeğin değerlendirilmesi; **ilk kez düzenli israf verisi** (üretim planlamasına girdi) |
| Sponsorlar | Bağışın kaç öğüne dönüştüğünü gösteren şeffaf rapor |
| Toplum / çevre | Önlenen gıda israfı; SKA 2 ve 12'ye katkı |

Etki göstergeleri sistemde hazırdır: kurtarılan porsiyon, kurtarma oranı, önlenen israf (ölçülmüş/tahmini kg), öğrenci tasarrufu, desteklenen öğrenci sayısı, bağış → öğün dönüşümü. **Gerçek değerler ancak pilot uygulamadan sonra raporlanabilir.**

Önlenen israf hesabı: `teslim edilen indirimli porsiyon × porsiyon ağırlığı`. Örneğin 100 porsiyon × 0,4 kg = **40 kg tahmini** sonucu çıkar. Bu, gerçek tartım değil, varsayılan ağırlığa dayalı bir tahmindir ve raporlarda böyle etiketlenir. Askıda öğünler ve teslim alınmayan rezervasyonlar bu hesaba dahil edilmez.

## 4. Teknik mimari

```mermaid
flowchart LR
    U[Tarayıcı<br/>React + Vite + Tailwind] -- "HTTPS / JSON<br/>JWT (bellekte) + httpOnly refresh cookie" --> A[FastAPI<br/>REST API /api/v1]
    A --> S[Servis katmanı<br/>iş kuralları]
    S --> D[(PostgreSQL 16<br/>Docker)]
    J[APScheduler<br/>süre aşımı, no-show,<br/>KVKK anonimleştirme] --> D
```

| Katman | Teknoloji | Not |
|---|---|---|
| Frontend | React (JavaScript), Vite, Tailwind CSS, React Router, Recharts, qrcode.react, html5-qrcode | Mobil öncelikli; rol bazlı paneller |
| Backend | Python, FastAPI, SQLAlchemy (senkron), Alembic, APScheduler, Pydantic | 64 REST uç noktası |
| Veritabanı | PostgreSQL 16 (Docker) | 18 tablo, CHECK kısıtları, 7 migration |
| Test | pytest, Postman/Newman, Playwright + Edge (görsel) | |
| Süreç | Git, Jira (CSV içe aktarma), 7 sprint | |

**Öne çıkan teknik kararlar:**
- **Atomik rezervasyon:** Porsiyon koşullu `UPDATE` ile düşülür, öğrenci satırı kilitlenir. Son porsiyona aynı anda gelen 10 istekten tam olarak 1'i başarılı olur (testli).
- **QR güvenliği:** Rastgele nonce + HMAC. Veritabanında yalnızca özet saklanır. Kod tek kullanımlıktır, süresi ve yemekhanesi denetlenir.
- **Güvenlik:**
  - Parolalar Argon2id ile saklanır.
  - Access token 15 dakikalıktır ve yalnızca bellekte tutulur.
  - Refresh token rotation ile tekrar kullanım tespit edilir.
  - Rol her istekte veritabanından okunur.
  - IP bazlı hız sınırı ve şüpheli işlem kayıtları vardır.
  - Uygulama üretimde güvensiz ayarlarla açılmayı reddeder.
- **KVKK:**
  - En az veri ilkesi uygulanır.
  - Başvuru gerekçesini yalnızca yönetici görür ve her görüntüleme kaydedilir.
  - Gerekçeler 1 yıl sonra otomatik ve idempotent olarak silinir.
  - Raporlar kişisel veri içermez.
- **Türkiye saati:** Gün sınırı, limitler ve raporlar Europe/Istanbul saatine göredir; veri UTC saklanır.

## 5. Gerçekleştirilen özellikler (test edildi)

| Alan | Özellik | Sprint |
|---|---|---|
| Kimlik | CSV öğrenci listesi; e-posta kodu ile kayıt; giriş, kilit, parola sıfırlama; rol bazlı yetki | S1–S2 |
| İndirimli yemek | Görevli ilanı (%60 otomatik fiyat, ölçülmüş/tahmini ağırlık); atomik rezervasyon; limitler; 15 dk süre; iptal | S2 |
| Teslimat | QR + kısa kod; bilgisayar kamerasıyla okuma; elle giriş; günlük teslimat listesi | S3 |
| Askıda Öğün | Başvuru ve onay; sponsor ve bağış; öğün havuzu; servis saati; görevlinin türü ayırt edememesi | S4 |
| Yönetim | 8 sekmeli panel: özet, raporlar, başvurular, havuz, yemekhaneler, kullanıcılar, ayarlar, işlem geçmişi | S4–S5 |
| Suistimal | No-show → 7 gün kısıtlama (Askıda Öğün muaf), yönetici düzeltmesi; IP hız sınırı; şüpheli işlem filtresi | S5–S6 |
| Raporlama | Gün/hafta/ay ve yemekhane filtreli raporlar; ölçülmüş/tahmini kg ayrımı; grafikler; CSV; yazdır/PDF | S5 |
| KVKK | Gerekçe anonimleştirme işi; görüntüleme kaydı; kişisel veri içermeyen raporlar | S4–S5 |
| Sağlamlaştırma | Yetki matrisi, güvenlik denetimi, performans indeksleri, sayfalama, standart hata ve yüklenme durumları | S6 |

**Kalite kanıtı (S6 final):**
- pytest **384/384** geçti; 14 eşzamanlılık testi **10 tekrarda** kararlı.
- Postman **174/174** kontrol.
- Tarayıcı testi **201/201** adım (mobil ve masaüstü).
- Temiz ortamda sıfırdan kurulum başarılı.
- Git geçmişinde gizli bilgi yok.

Ayrıntı: [test-raporu.md](test-raporu.md).

## 6. Planlanan, gerçekleştirilmeyen özellikler

| Özellik | Durum |
|---|---|
| Pilot uygulama, gerçek kullanıcılar ve gerçek etki ölçümü | Yapılmadı (üniversite onayı ve üretim kurulumu gerekir) |
| Üretim kurulumu (HTTPS, sunucu, üniversite SMTP) | Yapılmadı; kontrol listesi hazır |
| Onaylı KVKK aydınlatma metni | Hukuk birimi onayı bekleniyor |
| Gerçek telefon kamerasıyla test, çok kullanıcılı yük testi | Yapılmadı |
| Push bildirim, harita, sponsor paneli, ödeme entegrasyonu, SSO/OBS entegrasyonu, yemek görseli, mobil uygulama, israf tahmini (makine öğrenmesi) | Gelecek sürüm (kapsam dışı) |

Bilinen sorunların tam listesi: [bilinen-sorunlar.md](bilinen-sorunlar.md).

## 7. Sürdürülebilirlik ve maliyet (⚠️ tahmin)

- **Kâr amacı yoktur.** Üniversite altyapısında (sunucu, alan adı, SMTP) barındırılırsa yazılımın doğrudan yıllık maliyeti **sıfıra yakındır**. Başlıca maliyetler görevli cihazı (mevcut cihaz kullanılabilir) ve bakım emeğidir.
- Askıda Öğün havuzu kurumsal sponsorlar, mezun dernekleri ve sivil toplum kuruluşlarıyla beslenebilir.
- Açık kaynak ve yaygın teknolojiler, migration'larla sürümlenen şema, otomatik testler ve güncel dokümantasyon sayesinde proje devredilebilir.
- Ayrıntı ve tahmini tutarlar: PROJECT_DOCUMENTATION §21–22. Tutarlar teslimden önce güncel fiyatlarla doğrulanmalıdır.

## 8. Geliştirme süreci

- 7 sprint (S0–S6) planlandı; sprint planı Jira CSV olarak hazırlandı (`docs/jira-import.csv`). Ekip ve tarihler **varsayımdır**.
- Kodlamada yapay zekâ asistanı (Claude Code) kullanıldı. Teknoloji, mimari ve iş kuralı kararlarını **ekip verdi**; her adım gerçek testlerle doğrulandı. Gerçekten kullanılan araçlar `docs/ai-development-log.md` dosyasında kayıtlıdır.
  - **MCP sunucusu:** kullanılmadı.
  - **Skill:** grafik tasarımı için `dataviz` kullanıldı. `claude-in-chrome` Skill'i S2'de bir kez çağrıldı ancak kullanılmadı.

## 9. Demo akışı (önerilen, ~10 dk)

1. **Görevli** (telefon görünümü): kalan porsiyon ilanı → %60 fiyatın otomatik hesaplanması.
2. **Öğrenci:** ilanı görür → rezerve eder → QR ve geri sayım → no-show bilgi kutusu.
3. **Görevli:** QR'ı kamerayla veya kısa kodla okutur → "TESLİM EDİN · 1 porsiyon" → aynı kodun ikinci kez reddedilmesi.
4. **Askıda Öğün:** öğrenci başvurusu → yönetici onayı → bağış → öğün kodu → görevlinin aynı ekranı görmesi (tür ayırt edilemez).
5. **Yönetici:** raporlar (ölçülmüş/tahmini kg, grafikler, CSV/PDF), no-show düzeltmesi, şüpheli işlemler.

> Demo, **sahte** örnek veriyle yapılır; ekranda görülen sayılar gerçek kullanım verisi değildir.
