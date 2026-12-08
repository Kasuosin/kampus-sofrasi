# Yapay Zekâ, MCP ve Skills Kullanım Kaydı

Bu dosya, projede **gerçekten kullanılan** yapay zekâ araçlarının kaydıdır. Dokümantasyonun §24 ve §25 bölümleri bu kayda dayanır.

**Kurallar**
- Yalnızca gerçekten çağrılan araçlar yazılır. Ortamda bağlı olması "kullanıldı" anlamına gelmez.
- Her oturum için tarih, araç, amaç ve sonuç yazılır.
- YZ'nin önerip ekibin **karar verdiği** konular ayrıca belirtilir.

---

## 08.12.2026 – S6 sonrası: "Kampüs Sofrası" adı, demo isimleri, GitHub ve canlı demo

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | — | **Kullanılmadı** |
| Yerleşik araçlar | Read / Write / Edit / Grep / Bash / PowerShell | Ad değişikliği, belge güncellemeleri, pytest, build, lint, canlı ortamda uçtan uca giriş testi (`curl`) |
| Yerleşik araçlar | AskUserQuestion | Eski test hesapları ve isimler için kullanıcıya soru |
| Komut satırı araçları | `winget` ile GitHub CLI (`gh`); `npm -g` ile Vercel CLI ve `neonctl` | Depo oluşturma, frontend yayını, Neon veritabanı oluşturma. Girişleri (`gh auth login`, `vercel login`, `neonctl auth`) kullanıcı kendisi yaptı |
| Web paneli | Render (kullanıcı tarafından) | Blueprint ile backend kurulumu; gizli değerleri kullanıcı girdi |

**Ekibin verdiği kararlar:**
- Sistemin görünen adı "Kampüs Sofrası" oldu.
- Demo isimleri: yönetici Şimal Yaren Akdağ, görevli Selin Ervanur Özdoğan, öğrenci `9990000001` Utku Balcıoğlu.
- Eski 17 Postman/görsel test görevli hesabı (yerel veritabanı) silinmeden askıya alındı.
- GitHub deposu açıldı ve **herkese açık** yapıldı; canlı demo CLI ile kuruldu (amaç: sunum/demo). Veritabanı olarak Neon seçildi (YZ, Supabase ile karşılaştırıp önerdi).

**YZ'nin önerip uyguladığı kararlar:**
- Vercel'in `/api` isteklerini Render'a aktarması (`SameSite=strict` çerez nedeniyle; kod değişikliği gerekmedi).
- Render için `render.yaml` Blueprint; gizli değerler `sync: false`, `SECRET_KEY` Render'da üretilir.
- Canlıda yerelden farklı, yeni üretilmiş parolalar; 5 demo öğrenci hesabının doğrudan oluşturulması (örnek e-postalar sahte olduğu için).
- Göndermeden önce Git geçmişinde `.env` dosyası ve gerçek gizli değer taraması (bulunmadı).

**YZ'nin kendi hataları / tespit edilen sorunlar:**
- Daha önceki bir oturumda giriş hatası, backend 8001 portunda başlatılarak geçici olarak "çözülmüştü"; asıl neden `frontend/.env.local` içindeki proxy hedefinin 8001 olmasıydı. Backend 8000'de açılınca "Bir hata oluştu" hatası geri geldi. Proxy 8000'e çevrildi (Git dışı dosya).
- `vercel link`, `frontend/.gitignore`'a `.env*` ekledi; bu kural `.env.example`'ı da kapsıyordu → `!.env.example` istisnası eklendi. İlk düzeltme denemesi CRLF satır sonu yüzünden eşleşmedi, ikinci denemede düzeltildi.
- Yardımcı betiklerde yanlış modül adı (`app.db`, `app.database`, `app.core.clock`) ile iki başarısız deneme; veriye etkisi olmadı.

**Doğrulama:** pytest 384/384 (iki kez; hiçbir test değiştirilmedi), `npm run build` ve oxlint temiz. Canlı adreste (Vercel → Render → Neon) yönetici, görevli ve öğrenci girişi, oturum çerezi ve yenileme başarılı; yanlış parola 401. Canlıda ilan → rezervasyon → QR teslimat akışı **denenmedi**; telefon kamerası **denenmedi**.

---

## 07–08.12.2026 – S6: Final test, güvenlik, performans, hata düzeltme ve teslim hazırlığı

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | — | **Kullanılmadı** |
| Yerleşik araçlar | Read / Write / Edit / Grep | Kod incelemesi (SQL, XSS, CSRF, oturum, hata yanıtları), düzeltmeler, dokümanlar; Read ile ekran görüntüleri incelendi |
| Yerleşik araçlar | PowerShell | pytest (eşzamanlılık 10 tekrar), Alembic, ruff, oxlint, build, Docker (ayrı performans veritabanı ve temiz kurulum ortamı), Git geçmişi taraması |
| Tarayıcı otomasyonu | `playwright-core` + Microsoft Edge (headless), geçici klasörde | S6 tüm rotalar (94 adım), hata durumları (13), S2–S5 regresyonu (94); API yanıtlarını yapay 500'e çevirme |
| Komut satırı aracı | Newman (`npx`) | Postman koleksiyonu, iki kez |
| Yardımcı betikler | Depoda: `backend/scripts/generate_docs.py` (API ve şema dokümanını koddan üretir). Geçici: performans verisi (SQL) ve ölçüm betiği, sayfalama/docstring/yükleme durumu yamaları, Postman yaması, doküman güncelleme betiği, görsel test çalıştırıcısı | Tutarlı ve denetlenebilir değişiklik |

**Ekibin verdiği kararlar:** S5'teki dört öneri onaylandı (tarayıcı ile PDF, askıda öğünün israf hesabı dışında tutulması, mazeretin kısıtlamayı otomatik kaldırmaması, bellek içi hız sınırı). S6 kapsamı: yeni büyük özellik eklemeden sağlamlaştırma ve akademik teslim belgeleri.

**YZ'nin önerip uyguladığı (onaya sunulan) kararlar:**
- Uç noktaları OpenAPI'den okuyan otomatik yetki matrisi testi.
- Standart 404/405/500 yanıtları; `/health/db` sürümünün yalnızca geliştirmede verilmesi; üretim korumalarına hız sınırı ve HTTPS-CORS eklenmesi.
- Refresh (600/dk) ve rapor (30/dk) hız sınırları; ilk denenen 60/dk'lık refresh sınırının oturumları düşürdüğü görsel testte görülünce gevşetilmesi.
- İki rapor indeksi (ölçümle gerekçelendirildi) ve listelerde `limit/offset` sayfalaması.
- Yönetici panelinde standart yüklenme/hata durumu; görevli sekmesinin adreste tutulması; örnek görevli/yönetici adlarının rol adından ayrılması; `/durum` metninin güncellenmesi.
- Onaylı metin gelene kadar kayıt ekranında kısa kişisel veri bilgilendirmesi (hukuki metin **yazılmadı**).
- API ve veritabanı şeması dokümanlarının elle değil koddan üretilmesi.

**Testlerin/incelemenin yakaladığı ve düzeltilen hatalar:** Refresh hız sınırının oturumları düşürmesi (S6'da YZ'nin kendi eklediği hata, görsel testte bulundu); standart dışı hata yanıtları; `/health/db` sürüm sızıntısı; LIKE joker karakterleri; sessizce kesilen listeler; eskimiş `/durum` metni; yenilemede kaybolan görevli sekmesi; hata yakalamayan yönetici yüklemeleri; OpenAPI'de İngilizce otomatik özetler (38 uç noktaya Türkçe açıklama eklendi).

**YZ'nin kendi hataları (uygulama hatası değil, düzeltildi):** `ratelimit.py`'deki bir metin değişikliğinin eşleşmemesi (test yakaladı); Postman isteğinde boş `status` parametresi (422); görsel testlerde S3 betiğinin 4 numara kullandığının gözden kaçması (zaten kayıtlı numarayla kod beklenmesi); arka plan logunun tamponlanması; S3/S4 kararlarından sonra güncellenmemiş eski test betiği beklentileri; sonuç çıktısı JSON olan betiklerin yanlış filtrelenmesi (bu yüzden bazı görsel testler yeni numaralarla tekrarlandı); test raporu taslağında test edilmemiş bir erişilebilirlik iddiası (düzeltildi); sunum özetinde yanlış tablo sayısı (16 → 18).

**Bilerek değiştirilen önceki test:** S0 `/health/db` testi (sürüm yalnızca geliştirmede). S3 görsel betiğindeki teslimat geçmişi beklentisi (S4 kararıyla yemek adı yok) ve S2 görsel betiğindeki görevli sekmesi adımı.

**Doğrulama (S6):** pytest 384/384, eşzamanlılık 14 test × 10 tekrar, `alembic check` temiz, Postman 174/174 (iki kez), görsel test 201/201, ruff/oxlint temiz, build başarılı, temiz ortam kurulumu başarılı, tüm Git geçmişinde gizli bilgi yok.

**Not:** Çalışma, kullanım sınırı nedeniyle bir kez kesildi ve ertesi gün kaldığı yerden sürdürüldü; arada bilgisayar yeniden başladığı için Docker Desktop ve geliştirme sunucuları yeniden başlatıldı.

---

## 07.12.2026 – S5: No-show, raporlama, suistimal önleme, KVKK anonimleştirme

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | **`dataviz`** | Grafik kodundan **önce** yüklendi; grafik türü, tek eksen, sabit seri rengi, lejant + tablo görünümü, işaret ölçüleri bu Skill'in yöntemine göre belirlendi. Skill'in renk doğrulayıcı betiği (`scripts/validate_palette.js`) iki renk çifti için **çalıştırıldı** (ikisi de geçti; kontrast uyarısı nedeniyle tablo görünümü eklendi). Koyu tema olmadığından koyu mod doğrulaması yapılmadı |
| Yerleşik araçlar | Read / Write / Edit / Grep | Kod, test, doküman; Read ile ekran görüntüleri incelendi |
| Yerleşik araçlar | PowerShell | Alembic, pytest (eşzamanlılık 10 tekrar), ruff, oxlint, build, `npm install recharts`, sunucular |
| Tarayıcı otomasyonu | `playwright-core` + Microsoft Edge (headless), geçici klasörde | 30 adımlık görsel test (mobil + masaüstü), CSV indirme, yazdırma görünümü ve `page.pdf` ile PDF üretimi |
| Python kütüphanesi (geçici kontrol) | `pypdf` | Üretilen PDF'in sayfa sayısı ve Türkçe metninin kontrolü (pdftoppm kurulu olmadığından görüntü olarak okunamadı) |
| Komut satırı aracı | Newman (`npx`) | Postman koleksiyonu, iki kez |
| Yardımcı betikler (geçici) | Gösterim verisi betiği ("[Görsel test]" etiketli sahte veri; kısıtlama uygulamanın servis fonksiyonuyla), uç noktalara hız sınırı ekleme betiği, Postman üretici + S5 yaması, doküman güncelleme betiği, PDF metin koruma denetimi | Tutarlı ve denetlenebilir değişiklik |

**Ekibin verdiği kararlar:** No-show uyarısı öğrenci ana sayfasında sürekli görünür (sayaç, başlangıç/bitiş, kalan süre); yaptırım **Askıda Öğün'ü engellemez**, yalnızca indirimli rezervasyonu kapsar; başvuru gerekçeleri 1 yıl sonra otomatik anonimleştirilir, işlem kaydı tutulur, iş idempotent olur, istatistikler korunur; Recharts onaylandı; önlenen israfta **ölçülmüş ve tahmini kg ayrı** raporlanır, tahmini değer gerçek tartım gibi sunulmaz.

**YZ'nin önerip uyguladığı (onaya sunulan) kararlar:**
- PDF'in sunucu kütüphanesi yerine tarayıcının yazdırma özelliğiyle üretilmesi (yeni bağımlılık ve yazı tipi gömme gerekmez).
- Askıda öğünlerin önlenen israf (kg) hesabına **dahil edilmemesi** (günün normal menüsünden verildiği için).
- Çift sayımı önlemek için sayımın son otomatik kısıtlamanın başlangıcından sonraki no-show'larla yapılması.
- Mazeretin mevcut kısıtlamayı otomatik kaldırmaması (yönetici ayrıca, gerekçeyle kaldırır).
- Hız sınırının bellek içi kayan pencereyle (ek altyapı olmadan) yapılması; `X-Forwarded-For`'a varsayılan olarak güvenilmemesi.
- Saklama süresinin yönetici tarafından değiştirilebilir bir ayar (`statement_retention_days`, 30–1095 gün) olması.

**Testlerin/incelemenin yakaladığı ve düzeltilen hatalar:** `/reservations/me`'ye `no_show` alanının eklenmemiş olması (YZ'nin kullandığı Python betiği dosyaları Windows'ta CRLF satır sonuyla yazmış, sonraki metin değişikliği eşleşmemişti; dosyalar LF'ye döndürüldü); testler arasında taşınan hız sınırı sayaçları; anonimleştirilmiş başvurunun "gerekçe yazılmamış" görünmesi; Recharts lejantının alfabetik sıralanması; `<label>` içindeki `<select>`'in erişilebilir adı; lejant taşması ve yazdırmada yinelenen satır. YZ'nin kendi test betiği hataları (belirsiz seçici, audit kaydında kimliğin metin olarak saklandığının gözden kaçması, ayar uç noktasının yöntemi/gövdesi) — uygulama hatası değil, düzeltildi.

**Bilerek değiştirilen önceki test:** S2 zamanlayıcı testi (bakım işinin yeni `anonymized` sonuç alanı). Gerekçe: yeni iş, sonuç sözlüğüne alan ekledi.

**Doğrulama (S5):** pytest 249/249, eşzamanlılık 10/10 tekrar, migration ileri/geri + `alembic check` temiz, Postman 161/161 (iki kez), görsel test 30/30, ruff/oxlint temiz, build başarılı, `npm audit` 0 açık.

---

## 07.12.2026 – S4: Askıda Öğün ve yönetici paneli

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | — | **Kullanılmadı** |
| Yerleşik araçlar | Read / Write / Edit / Grep | Kod, test, doküman; Read ile ekran görüntüleri incelendi |
| Yerleşik araçlar | PowerShell | Alembic, pytest (eşzamanlılık 10 tekrar), ruff, oxlint, build, seed, sunucular |
| Tarayıcı otomasyonu | `playwright-core` + Microsoft Edge (headless), geçici klasörde | 24 adımlık görsel test (mobil + masaüstü), hata anında ekran görüntüsü |
| Komut satırı aracı | Newman (`npx`) | Postman koleksiyonu, iki kez |
| Yardımcı betikler (geçici) | Postman üretici, doküman güncelleme betiği, yönetici bileşen dosyası bölme betiği, PDF metin koruma denetimi | Tutarlı ve denetlenebilir değişiklik |

**Ekibin verdiği kararlar:** Servis saati alanı ve servis saati dışında kod oluşturulamaması; başvuru geçerliliği (varsayılan akademik dönem sonu, sistem ayarı, otomatik pasifleştirme, yeniden başvuru, geçmiş); görevlinin askıda öğünü ayırt edememesi (raporlarda ayrı); yönetici kullanıcı yönetimi kapsamı. S3'teki dört karar onaylandı.

**YZ'nin önerip uyguladığı (onaya sunulan) kararlar:**
- Onayın öğün ayırmaması; öğünün talep anında ayrılması ve iade kuralları tablosu.
- Görevli teslimat yanıtından yemek adı/fiyatın **tüm teslimatlar için** kaldırılması (ödünleşim: B18).
- Menü etiketi "Destek" ve aktif kod ekranının nötr başlığı.
- Görevli hesabının bilinmeyen parolayla oluşturulup parolanın sıfırlama akışıyla belirlenmesi.
- Askıda öğün günlük limitine yalnızca aktif ve teslim edilen taleplerin sayılması.

**Testlerin/incelemenin yakaladığı ve düzeltilen hatalar:** Aylık istatistikte `GroupingError`; onay/ret sırasında gereksiz "gerekçe görüntülendi" kaydı; çoklu ayar güncellemesinde yarım yazma; görsel testte yemekhane düzenleme panelinin kapanması ve test verisi kalabalığı; build'de paket boyutu. YZ'nin kendi test betiği hataları (belirsiz seçiciler, CSS ile büyük harfe çevrilen metin, zamanlama, örnek listede olmayan numara, Postman'da eski alan adı, test öğrencisinin günlük limite ulaşması) — uygulama hatası değil, düzeltildi.

**Bilerek değiştirilen önceki testler:** S3 teslimat testi (yemek adı/fiyat artık **olmamalı**) ve S2 zamanlayıcı testi (yeni sonuç alanları). Gerekçe: ekip kararıyla değişen davranış.

**Doğrulama (S4):** pytest 218/218, eşzamanlılık 10/10 tekrar, `alembic check` temiz, Postman 128/128 (iki kez), görsel test 24/24, ruff/oxlint temiz, build başarılı.

---

## 07.12.2026 – S3: QR kod sistemi ve görevli teslimat ekranı

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | — | **Kullanılmadı** |
| Yerleşik araçlar | Read / Write / Edit / Grep | Kod, test, doküman; Read ile ekran görüntüleri incelendi |
| Yerleşik araçlar | PowerShell | Alembic, pytest (eşzamanlılık 10 tekrar), ruff, oxlint, build, sunucular, seed |
| Tarayıcı otomasyonu | `playwright-core` + Microsoft Edge (headless), geçici klasörde | 19 adımlık görsel test; Edge'in sahte kamera özelliği (`--use-file-for-fake-video-capture`) ile kamera okuması |
| npm paketi (geçici, projeye eklenmedi) | `qrcode` | Sahte kamera videosuna (Y4M) öğrencinin gerçek QR'ını çizmek için |
| Komut satırı aracı | Newman (`npx`) | Postman koleksiyonu, iki kez |
| Yardımcı betikler (geçici) | Postman üretici, doküman güncelleme betiği, PDF metin koruma denetimi | Tutarlı ve denetlenebilir değişiklik |

**Ekibin verdiği kararlar:** S2'deki üç karar onaylandı (süre teslim başlangıcından, bitişi aşmaz; öğrenci satırı kilidi; API S2'de). `qrcode.react` ve `html5-qrcode` onaylandı. Telefon testi yerine bilgisayar kamerası + elle giriş; HTTPS kurulumu yapılmayacak.

**YZ'nin önerip uyguladığı (onaya sunulan) kararlar:**
- QR token'ın nonce + HMAC(SECRET_KEY) ile türetilmesi (yeniden gösterilebilir QR, DB'de yalnızca özet).
- 8 karakterlik kısa kod + görevli başına hatalı deneme sınırı.
- Kilit sırası (rezervasyon → QR) tüm işlemlerde aynı.
- Yanlış yemekhane için 409, atanmamış görevli için 403.
- QR okuma kodunun ayrı pakete bölünmesi (lazy loading).

**Testlerin/incelemenin yakaladığı ve düzeltilen hatalar:**
- Görsel test: süresi dolan rezervasyon zamanlayıcıdan önce ekrandan sessizce kayboluyordu → `/reservations/me` satır içi süre aşımı + regresyon testi.
- pytest: hatalı deneme sınırında veritabanı saati ile uygulama saatinin karıştırılması.
- Build: 500 KB üzeri paket uyarısı.
- Görsel test: mobilde teslimat geçmişi satır kırılması.
- YZ'nin kendi test betiği hataları (belirsiz seçici, örnek listede olmayan numara, Postman'da sorgu parametresinin aktarılmaması, eski "20 satır" beklentisi) — uygulama hatası değil, düzeltildi.

**Doğrulama (S3):** pytest 174/174, eşzamanlılık 10/10 tekrar, `alembic check` temiz, Postman 102/102 (iki kez), görsel test 19/19, ruff/oxlint temiz, build başarılı.

---

## 07.12.2026 – S2: Dinamik yemek rezervasyonu, zamanlayıcı, parola sıfırlama

**Asistan:** Claude Code (CLI), model: Claude Sonnet 5.5

| Tür | Araç | Kullanım amacı |
|---|---|---|
| MCP sunucusu | — | **Kullanılmadı** |
| Skill | `claude-in-chrome` | **Çağrıldı ama kullanılamadı.** Görsel test için yüklendi; kullanıcı Chrome eklentisini kurmamayı tercih etti. Bu Skill ile **hiçbir tarayıcı işlemi yapılmadı** |
| Yerleşik araçlar | Read / Write / Edit / Grep | Kod, test, doküman. Read aracı ayrıca ekran görüntülerini (PNG) incelemek için kullanıldı |
| Yerleşik araçlar | PowerShell | Alembic, pytest (eşzamanlılık testleri 10 tekrar), ruff, oxlint, build, seed, sunucuları başlatma |
| Tarayıcı otomasyonu | `playwright-core` (geçici klasörde; projeye **eklenmedi**) + Microsoft Edge (bilgisayarda kurulu, headless) | 21 adımlık görsel kabul testi ve 19 ekran görüntüsü |
| Komut satırı aracı | Newman (`npx`, projeye eklenmedi) | Postman koleksiyonu (iki kez) |
| Yardımcı betikler (geçici) | Postman koleksiyon üretici, doküman güncelleme betiği, PDF metin koruma denetimi | Tutarlı ve denetlenebilir değişiklik |

**Ekibin verdiği kararlar:** Parola sıfırlama S2'ye eklendi; örnek yemekhane adları; varsayılan porsiyon 0,4 kg ama yönetici ayarı ve "tahmini" etiketi; günlük limit Türkiye saatiyle 00:00'da sıfırlanır.

**YZ'nin önerip uyguladığı (onaya sunulan) kararlar:**
- 15 dakikanın teslim başlangıcından sayılması (erken rezervasyon teslim başlamadan dolmasın).
- Tek aktif rezervasyonun kısmi unique index yerine öğrenci satırı kilidiyle uygulanması (limit ayarlanabilsin).
- Zamanlayıcıda advisory lock ile süreçler arası tekillik.
- Yemekhane/atama/ayar API'sinin S4 yerine S2'de yapılması (arayüz S4'te).

**Testlerin/incelemenin yakaladığı ve düzeltilen hatalar:**
- Pydantic'in JSON `true` değerini sessizce `1`'e çevirmesi → ayar şeması katı tiplere çevrildi.
- Dünden kalan ilan kapatıldığında 500 hatası verecek bir yardımcı fonksiyon (kod incelemesinde fark edildi).
- API alan adı ile servis alan adı uyuşmazlığı; yanıtlarda ondalık biçim tutarsızlığı (`60` / `60.00`, `0.4` / `0.400`).
- Alembic otomatik üretiminin kaçırdığı 2 CHECK kısıtı değişikliği.
- Görsel testte 3 kullanılabilirlik sorunu (bkz. dok. §23.5).
- YZ'nin kendi test betiği hataları (belirsiz seçici, PowerShell'in `${...}` ifadesini değiştirmesi, Postman ortamında `Intl` olmaması) — uygulama hatası değil, düzeltildi.

**Doğrulama (S2):** pytest 145/145, eşzamanlılık testleri 10/10 tekrar, `alembic check` temiz, Postman 79/79 (iki kez), görsel test 21/21, ruff/oxlint temiz, build başarılı, gerçek sunucuda zamanlayıcının süresi dolan rezervasyonu iptal ettiği gözlendi.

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
