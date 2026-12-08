# Bilinen Sorunlar ve Sınırlamalar (S6 – final)

Bu liste S1–S6 boyunca kaydedilen tüm bulguların **son durumudur**. Numaralar sprint raporlarıyla aynıdır (PROJECT_DOCUMENTATION §23). Hiçbir açık sorun "çözüldü" olarak gösterilmemiştir.

**Önem:** 🔴 teslimden önce ekip kararı gerekir · 🟠 pilottan önce ele alınmalı · 🟡 kabul edilebilir / izlenmeli · ⚪ yalnızca geliştirme ortamı

## 1. Açık sorunlar

| # | Önem | Konu | Etki | Öneri |
|---|---|---|---|---|
| B35 | 🔴 | **Onaylı KVKK aydınlatma metni yok.** Kayıt ekranında yalnızca kısa bir bilgilendirme var (S6) | Gerçek kullanıma geçilemez | Metin üniversitenin hukuk birimince hazırlanıp onaylanmalı |
| B6 | 🔴 | DEÜ öğrenci e-posta uzantısı (`ogr.deu.edu.tr`) **varsayımdır** | Yanlışsa gerçek liste içe aktarılamaz | Üniversiteyle teyit; `.env` ile değiştirilebilir |
| B13 | 🟠 | Gerçek telefon kamerasıyla QR okuma test edilmedi (ekip kararı) | Odak/ışık sorunları bilinmiyor; elle kod girişi yedek yol | Canlı demo adresinde (HTTPS) telefonla deneme |
| B38 | 🟠 | Çok kullanıcılı eşzamanlı **yük testi** ve gerçek sunucu donanımında ölçüm yapılmadı | Yoğun öğle saatindeki davranış ölçülmedi | Pilot öncesi yük testi (ör. k6/Locust) |
| B34 | 🟠 | **Üretim (pilot) ortamı kurulmadı** (üniversite SMTP'si, yedekleme, kalıcı sunucu). 08.12.2026'da yalnızca ücretsiz planlarla bir **canlı demo** kuruldu (Vercel + Render + Neon, HTTPS) | Demo ortamında yedekleme ve izleme yok; ücretsiz plan uyur | Kurulum rehberi §8 kontrol listesi; demo ortamı §10 |
| B39 | 🟡 | **Canlı demo sınırlamaları:** kayıt ve parola sıfırlama çalışmaz (örnek e-postalar sahte); Render ücretsiz planında ilk istek 30–60 sn; uykuda zamanlayıcı durur; frontend GitHub'dan otomatik yayınlanmaz | Yalnızca demo | Hazır demo hesapları; sunum öncesi siteyi uyandırma (kurulum rehberi §10) |
| B24 | 🟠 | Hız sınırı sayaçları uygulama sürecinin belleğinde | Çok süreçli kurulumda süreç başına sayılır; yeniden başlatmada sıfırlanır | Üretimde ters vekilde de sınır |
| B25 | 🟠 | Kampüs ağında (NAT) çok öğrenci aynı IP'yi paylaşabilir | Yoğun anlarda meşru kullanıcı 429 alabilir. S6'da refresh sınırı bu nedenle 600/dk'ya çıkarıldı | Pilotta işlem kayıtlarıyla izlenip ayarlanmalı |
| B4 | 🟡 | Hesap kilidi (5 hatalı giriş) bir saldırganca bilerek tetiklenebilir | 15 dk hizmet engeli; parola sıfırlama kilidi kaldırır; IP sınırı denemeleri yavaşlatır | Kabul edildi |
| B14 | 🟡 | `html5-qrcode` 2023'ten beri güncellenmiyor | Uzun vadede tarayıcı uyumluluğu riski | İzlenecek; okuma tek bileşende soyutlandı |
| B37 | 🟡 | Python bağımlılıkları için otomatik açık taraması (pip-audit vb.) yapılmadı (`npm audit`: 0 açık) | Bilinen bir açık gözden kaçabilir | Teslim/pilot öncesi çalıştırılmalı |
| B11 | 🟡 | Görsel (Playwright) test betikleri depoya eklenmedi; onaylı yığında frontend test aracı yok | Görsel regresyon tekrar çalıştırılamaz | Ekip onaylarsa `frontend/e2e` altına eklenebilir |
| B33 | 🟡 | Sürekli entegrasyon (CI) yok. GitHub deposu 08.12.2026'da açıldı (`Kasuosin/kampus-sofrasi`, herkese açık) | Testler elle çalıştırılıyor | GitHub Actions ile pytest + lint + build |
| B18 | 🟡 | Görevli, indirimli teslimatta yemek adını görmüyor (damgalanmayı önleme kararı) | Aynı anda birden fazla ilan varsa öğrencinin ekranına bakılır | Kabul edilen ödünleşim |
| B19 | 🟡 | Görevli, ilan kartındaki teslim sayılarından askıda öğün teslimatını dolaylı çıkarabilir | Düşük | Kabul edildi |
| B20 | 🟡 | Servis saatleri her gün aynı; hafta sonu/tatil tanımlanamaz | Kapalı günlerde de kod oluşturulabilir (yemekhane pasifleştirilmedikçe) | Gerekirse gün bazlı aralık |
| B26 | 🟡 | PDF, tarayıcının yazdırma özelliğiyle üretilir | Görünüm tarayıcıya göre biraz değişebilir; zamanlanmış PDF yok | Kabul edildi (ekip kararı) |
| B27 | 🟡 | No-show eşiği/süresi değişince sayaç geriye dönük değerlendirilmez; mazeret kısıtlamayı otomatik kaldırmaz | Tasarım gereği | Belgelendi (ekip kararı) |
| B16 | 🟡 | QR kodları `SECRET_KEY`'e bağlı | Anahtar değişince aktif kodlar (en fazla 15 dk'lık) geçersizleşir | Anahtar değişimi servis dışı saatte |
| B10, B15 | 🟡 | Yeni ilanlar 30 sn, teslim bildirimi 5 sn'lik yoklamayla gelir | Küçük gecikme | Kabul edildi; anlık bildirim kapsam dışı |
| B28 | 🟡 | Koyu tema yok; grafik renkleri yalnızca açık zemin için doğrulandı | — | Koyu tema eklenirse renkler yeniden doğrulanmalı |
| B31 | 🟡 | Bir liste yüklenemediğinde hata mesajının altında boş tablo ("Kayıt yok") da görünüyor | Kozmetik | Hata durumunda tablo gizlenebilir |
| B32 | 🟡 | `docs/api.md` ve `docs/veritabani-semasi.md` koddan üretilir; değişiklikten sonra `python -m scripts.generate_docs` elle çalıştırılmalı | Doküman eskiyebilir | CI'da kontrol edilebilir |
| B36 | 🟡 | `docker-compose.yml`'de konteyner adı sabit (`yemek_db`) | Aynı makinede ikinci kurulum ad çakışmasına girer | Gerekirse override dosyası |
| B7 | 🟡 | Test istemcisi `httpx` için kullanımdan kaldırma uyarısı veriyor | Yalnızca test uyarısı | Kütüphane güncellemesiyle |
| B22 | ⚪ | Postman'da askıda öğün talebinin uçtan uca akışı yok (servis saati ve günlük limite bağlı); pytest ve görsel testte kapsanıyor. Aynı Postman öğrencisiyle günde ~5 koşu yapılabilir | — | README'de açıklandı |
| B17, B23, B29, B30 | ⚪ | Geliştirme veritabanında test koşularından kalan örnek ilanlar, pasif test yemekhaneleri ve sahte kayıtlar var; askıda öğün teslim verisi yok | Yalnızca yerel geliştirme verisi | `docker compose down -v` + migration + seed ile sıfırlanır |

## 2. Çözülen sorunlar

| # | Konu | Çözüldüğü sprint |
|---|---|---|
| B1 | Frontend tarayıcıda test edilmemişti | S2 (S6'da 201 adımlık regresyon) |
| B2 | IP bazlı hız sınırı yoktu | S5 (S6'da refresh ve rapor uçlarına genişletildi) |
| B3 | Parola sıfırlama yoktu | S2 |
| B5 | Yönetici/görevli arayüzü yoktu | S4 |
| B8 | No-show yaptırımı uygulanmıyordu | S5 |
| B9 | QR teslimat yoktu | S3 |
| B12 | Görevli üst çubuğunda "Yemekhane Görevlisi · Yemekhane Görevlisi" | S6 (örnek adlar değiştirildi) |
| B21 | Gerekçe anonimleştirme elle takip ediliyordu | S5 |
| S6 bulguları | Refresh sınırının oturumları düşürmesi; standart dışı 404/405/500 yanıtları; `/health/db`'de sürüm sızıntısı; LIKE joker karakterleri; üretimde kapatılabilen hız sınırı ve HTTPS olmayan CORS; sessizce kesilen listeler (sayfalama); eskimiş `/durum` metni; görevli sekmesinin yenilemede kaybolması; yönetici panelinde hata/yükleniyor durumu olmayan yüklemeler | S6 |

## 3. Varsayımlar (kesinleşmesi gerekenler)

- Ekip üyeleri, proje lideri ve sayısı (4 kişi varsayımı), sprint süresi (2 hafta) ve teslim tarihi.
- Akademik dönem sonu (31.01.2027) ve başvuru gerekçesi saklama süresi (1 yıl).
- Yemekhane adları ve servis saatleri (örnek veri).
- Maliyet tahminleri (PROJECT_DOCUMENTATION §21).
- İndirimli satışın tahsil yöntemi (kurumun kararı; kapsam dışı).
