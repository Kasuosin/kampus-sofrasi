# Kampüs Sofrası — Dinamik Yemek İsrafı ve Askıda Öğün Ağı

> İsraf edilen her öğün, bir öğrencinin ulaşamadığı fırsattır. Teknolojiyle yemeği kurtar, dayanışmayı büyüt.

<p align="center">
Sosyal Fayda • Gıda İsrafını Önleme • Dijital Dayanışma
</p>

| Doküman bilgisi | |
|---|---|
| Sürüm | **v3.0** (S6 sprinti sonu – final) |
| Durum | Final taslak – ekip ve danışman onayına açık (S0–S6 tamamlandı; açık konular: [bilinen-sorunlar.md](bilinen-sorunlar.md)) |
| Son güncelleme | 08.12.2026 |
| Kaynak | `docs/source/PROJECT_DOCUMENTATION.md.pdf` (v1.0, değiştirilmeden saklanır) |
| Uygulama alanı | Dokuz Eylül Üniversitesi (DEÜ) |

### Belge dizini (S6)

| Belge | İçerik |
|---|---|
| [`../README.md`](../README.md) | Kısa tanıtım, hızlı başlangıç, doğrulama komutları |
| [`kurulum-rehberi.md`](kurulum-rehberi.md) | Temiz ortamda doğrulanmış kurulum, üretim kontrol listesi, sık sorunlar |
| [`kullanici-rehberi.md`](kullanici-rehberi.md) | Öğrenci ve yemekhane görevlisi rehberi |
| [`yonetici-rehberi.md`](yonetici-rehberi.md) | Yönetim paneli, raporlar, ayarlar, CSV, gizlilik |
| [`api.md`](api.md) + [`openapi.json`](openapi.json) | 64 uç noktalı API dokümantasyonu (**koddan üretilir**) |
| [`veritabani-semasi.md`](veritabani-semasi.md) | 18 tablonun sütun, kısıt ve indeksleri + ER diyagramı (**koddan üretilir**) |
| [`test-raporu.md`](test-raporu.md) | S6 final test raporu (pytest, Postman, görsel, güvenlik, performans, temiz kurulum) |
| [`bilinen-sorunlar.md`](bilinen-sorunlar.md) | Açık ve çözülen sorunlar, varsayımlar |
| [`sunum-ozeti.md`](sunum-ozeti.md) | Danışmana sunulabilecek proje özeti (gerçekleşen / planlanan ayrımıyla) |
| [`ai-development-log.md`](ai-development-log.md) | Gerçekten kullanılan YZ, MCP ve Skill araçlarının kaydı |
| [`jira-import.csv`](jira-import.csv) | Jira'ya içe aktarılacak 46 görev |

### Bu doküman nasıl okunmalı?

- §1–§7 PDF'teki (v1.0) orijinal metni **aynen** korur. v1.0 PDF, §7.5'in ortasında kesildiği için §7.5'in devamı ve §8 sonrası v2.0'da yazılmıştır.
- v1.0'daki bir bilgi değiştiyse orijinal metin silinmez. Hemen altına **"Güncelleme (v2.0)"** notu eklenir. Tüm değişikliklerin listesi [Ek A](#ek-a-v10--v20-değişiklik-kaydı)'dadır.
- **⚠️ VARSAYIM** etiketi taşıyan bilgiler (ekip, proje lideri, tarihler, maliyetler) **kesinleşmemiştir**. Kesinleştiğinde güncellenecektir.

---

## İçindekiler

1. [Proje Hakkında (Başlık ve Amaç)](#1-proje-hakkında)
2. [Çözülen Kamu Sorunu ve Çözüm Yaklaşımı](#2-çözülen-kamu-sorunu-ve-çözüm-yaklaşımı)
3. [Projenin Amacı, Kapsamı ve Hedefleri](#3-projenin-amacı-kapsamı-ve-hedefleri)
4. [Sistem Genel Bakışı](#4-sistem-genel-bakışı)
5. [Kullanıcı Rolleri ve Yetkiler](#5-kullanıcı-rolleri-ve-yetkiler)
6. [Öğrenci Kimlik Doğrulama Sistemi](#6-öğrenci-kimlik-doğrulama-sistemi)
7. [Dinamik Yemek Rezervasyon Sistemi](#7-dinamik-yemek-rezervasyon-sistemi)
8. [QR Kod ve Rezervasyon Akışı](#8-qr-kod-ve-rezervasyon-akışı)
9. [Askıda Öğün Sistemi](#9-askıda-öğün-sistemi)
10. [Güvenlik ve Suistimal Önleme](#10-güvenlik-ve-suistimal-önleme)
11. [İstatistik ve Raporlama](#11-istatistik-ve-raporlama)
12. [Temel Kullanım Senaryoları](#12-temel-kullanım-senaryoları)
13. [Kullanılan Teknolojiler](#13-kullanılan-teknolojiler)
14. [Sistem Mimarisi](#14-sistem-mimarisi)
15. [Veritabanı Tasarımı](#15-veritabanı-tasarımı)
16. [API Tasarımı (Taslak)](#16-api-tasarımı-taslak)
17. [Ekip Görev Dağılımı](#17-ekip-görev-dağılımı)
18. [Proje Liderinin Sorumlulukları](#18-proje-liderinin-sorumlulukları)
19. [Jira Sprint Planı](#19-jira-sprint-planı)
20. [Zaman Çizelgesi](#20-zaman-çizelgesi)
21. [Tahmini Maliyetler](#21-tahmini-maliyetler)
22. [Kazanç ve Sürdürülebilirlik Modeli](#22-kazanç-ve-sürdürülebilirlik-modeli)
23. [Test ve Kalite Güvence Süreci](#23-test-ve-kalite-güvence-süreci)
24. [MCP ve Skills Kullanımı](#24-mcp-ve-skills-kullanımı)
25. [Yapay Zekâ Destekli Geliştirme Süreci](#25-yapay-zekâ-destekli-geliştirme-süreci)
26. [Kapsam Dışı Konular ve Gelecek Sürümler](#26-kapsam-dışı-konular-ve-gelecek-sürümler)
27. [Sonuç](#27-sonuç)
- [Ek A: v1.0 → v2.0 Değişiklik Kaydı](#ek-a-v10--v20-değişiklik-kaydı)
- [Ek B: v1.0 İçindekiler Eşlemesi](#ek-b-v10-içindekiler-eşlemesi)

---

## 1. Proje Hakkında

### 1.1. Proje Adı

Kampüs ve Şehir İçi Dinamik Yemek İsrafı & Askıda Öğün Ağı

> **Güncelleme (v2.0):** Proje adı **"Dinamik Yemek İsrafı ve Askıda Öğün Ağı"** olarak kesinleşmiştir. İlk sürümün kapsamı DEÜ yemekhaneleridir. "Şehir içi" işletmeler gelecek sürümlere bırakılmıştır (bkz. §26).

> **Güncelleme (08.12.2026):** Sistemin kullanıcıya görünen adı **"Kampüs Sofrası"** olarak değiştirilmiştir. "Dinamik Yemek İsrafı ve Askıda Öğün Ağı" proje tanımı olarak kullanılmaya devam eder.

### 1.2. Proje Tanımı

Bu proje, üniversite yemekhanelerinde ve kampüs çevresindeki anlaşmalı yemek tesislerinde gün sonunda tüketilmeyen yemeklerin çöpe gitmesini önlemeyi ve ekonomik zorluk yaşayan öğrencilerin uygun fiyatlı veya ücretsiz yemeklere erişmesini sağlamayı amaçlayan dijital bir sosyal fayda platformudur.

Projenin ilk uygulama alanı Dokuz Eylül Üniversitesi olarak belirlenmiştir.

Platform, iki temel sistemi bir araya getirir:

1. **Dinamik Yemek İsrafı Önleme:** Gün sonunda artan yemeklerin indirimli fiyatlarla öğrencilere sunulması.
2. **Askıda Öğün:** Öğrencilerin, destekçilerin ve sponsorların ihtiyaç sahibi öğrenciler için ücretsiz yemek hakkı oluşturabilmesi.

Platform klasik bir stok takip sistemi değildir. Temel amacı, gerçek zamanlı yemek arzını öğrencilerle buluşturmak ve sosyal dayanışmayı dijital ortamda sürdürülebilir hale getirmektir.

> **Güncelleme (v2.0):** İlk sürümde kapsam **DEÜ yemekhaneleri** ile sınırlıdır. Kampüs çevresindeki anlaşmalı tesisler kapsam dışıdır. Askıda Öğün desteği ilk sürümde yalnızca **sponsor ve destekçi bağışlarıyla** oluşur. Bağışları yönetici sisteme girer (bkz. §9). Öğrencilerin bağış yapması, ödeme altyapısı gerektirdiği için gelecek sürüme bırakılmıştır.

### 1.3. Projenin Temel Felsefesi

- İsraf edilmek üzere olan yemekleri değerlendirmek.
- Ekonomik zorluk yaşayan öğrencilere destek olmak.
- Öğrenciler arasında dayanışmayı artırmak.
- Yemekhanelerin fazla yemeklerini daha verimli yönetmesini sağlamak.
- Gıda israfına ilişkin ölçülebilir veriler oluşturmak.
- Üniversite ve özel sektör arasında sosyal sorumluluk iş birlikleri geliştirmek.

### 1.4. Hedef Kitle

- Dokuz Eylül Üniversitesi öğrencileri
- Üniversite yemekhaneleri
- Kampüs çevresindeki anlaşmalı yemek işletmeleri
- Yemekhane görevlileri
- Üniversite yönetimi
- Kurumsal sponsorlar
- Sosyal sorumluluk kuruluşları

> **Güncelleme (v2.0):** İlk sürümde **sisteme giriş yapan** kullanıcılar öğrenciler, yemekhane görevlileri ve yöneticilerdir. Kurumsal sponsorlar ve sosyal sorumluluk kuruluşları hedef kitlede kalır, ancak sisteme giriş yapmazlar. Katkıları yönetici tarafından kaydedilir ve onlara rapor olarak sunulur. Kampüs çevresindeki anlaşmalı işletmeler gelecek sürümün hedef kitlesidir.

---

## 2. Çözülen Kamu Sorunu ve Çözüm Yaklaşımı

### 2.0. Kamu Sorunu Olarak Çerçeveleme (v2.0)

Bu proje iki **kamusal** sorunun kesişimine odaklanır:

1. **Gıda israfı:** Kamu kaynağıyla (üniversite bütçesi ve öğrenci katkısı) üretilen yemeğin tüketilmeden imha edilmesi kaynak, çevre ve ekonomi açısından kayıptır. Birleşmiş Milletler Sürdürülebilir Kalkınma Amacı **12.3**, 2030'a kadar perakende ve tüketici düzeyinde kişi başı gıda israfının yarıya indirilmesini hedefler. Türkiye'de Tarım ve Orman Bakanlığı da gıda kaybı ve israfını azaltmaya yönelik ulusal bir kampanya yürütmektedir ("Gıdanı Koru").
2. **Öğrencilerin beslenmeye erişimi:** Ekonomik zorluk yaşayan öğrenciler düzenli ve dengeli beslenmekte güçlük çekebilir. Bu, akademik başarıyı ve sağlığı doğrudan etkileyen bir sosyal eşitlik sorunudur (BM SKA **2 – Açlığa Son**).

> 📌 **Kaynak notu:** Genel gıda israfı verileri için FAO ve UNEP *Food Waste Index Report* yayınları kaynak gösterilecektir. Teslimden önce güncel sürümleri ve rakamları **ekip tarafından doğrulanıp** kaynakçaya eklenmelidir. Bu dokümanda doğrulanmamış rakam kullanılmamıştır. DEÜ'ye özgü israf verisi bulunmamaktadır. Bu verinin üretilmesi projenin çıktılarından biridir (bkz. §11).

Proje bu nedenle klasik bir bilgi veya stok takip sistemi değildir. Ölçülebilir bir kamu yararı (kurtarılan porsiyon, önlenen israf, desteklenen öğrenci) üreten bir **sosyal etki platformudur**.

### 2.1. Problem Tanımı

Üniversite yemekhanelerinde günlük yemek üretimi yapılırken tüketim miktarı her zaman kesin olarak tahmin edilememektedir.

Bunun sonucunda gün sonunda tüketilmeyen yemekler kalabilmektedir.

Aynı zamanda ekonomik zorluk yaşayan öğrenciler, günlük yemek ihtiyaçlarını karşılamakta güçlük çekebilmektedir.

Bu iki problem birbiriyle doğrudan bağlantılı olmasına rağmen aralarında etkili bir dijital iletişim mekanizması bulunmamaktadır.

### 2.2. Mevcut Problemler

- Yemekhanelerde fazla yemek oluşması.
- Tüketilmeyen yemeklerin değerlendirilmeden imha edilmesi.
- Öğrencilerin uygun fiyatlı yemeğe erişimde zorlanması.
- Yemek fazlası ile yemek ihtiyacının buluşturulamaması.
- Askıda yemek uygulamalarının yeterince yaygın olmaması.
- Yemekhanelerdeki yemek fazlasına ilişkin düzenli veri tutulmaması.
- Öğrencilerin yemek fırsatlarından zamanında haberdar olamaması.

### 2.3. Önerilen Çözüm (Çözüm Yaklaşımı)

Yemekhane görevlileri kapanıştan yaklaşık bir saat önce kalan porsiyon miktarını sisteme girer.

Sistem, bu bilgiyi uygun öğrencilere gerçek zamanlı olarak iletir.

Öğrenciler uygulamadan yemekleri görüntüler, indirimli fiyat üzerinden rezervasyon yapar ve QR kod aracılığıyla teslim alır.

Buna ek olarak Askıda Öğün sistemi sayesinde destekçiler, ekonomik zorluk yaşayan öğrencilerin ücretsiz yemek ihtiyaçlarına katkıda bulunabilir.

> **Güncelleme (v2.0): Çözüm yaklaşımının temel ilkeleri**
>
> | İlke | Açıklama |
> |---|---|
> | Tahmin değil, anlık arz | Sistem stok tahmini yapmaz. Görevlinin o an girdiği **gerçek kalan porsiyon** verisiyle çalışır. |
> | Sürtünmesiz erişim | Doğrulanmış öğrenci birkaç dokunuşla rezervasyon yapar. Teslimat QR ile birkaç saniye sürer. |
> | Adil dağıtım | Tek aktif rezervasyon, günlük limit, 15 dakikalık süre ve no-show kısıtlaması sayesinde porsiyonlar ihtiyaç sahiplerine dağılır. |
> | Onurlu destek | Askıda Öğün kullanan öğrencinin kimliği ve başvuru gerekçesi yalnızca yöneticiye görünür. |
> | Ölçülebilir etki | Her porsiyonun yolculuğu (ilan → rezervasyon → teslim veya süre aşımı) kaydedilir. Önlenen israf raporlanır. |
> | Ödeme kapsam dışı | İlk sürümde para tahsilatı yapılmaz. Sistem yalnızca rezervasyon ve teslimat akışını yönetir (bkz. §7.2). |
>
> "Gerçek zamanlı iletme" ilk sürümde **anlık güncellenen ilan listesi** ile sağlanır. Push bildirim gelecek sürüme bırakılmıştır (bkz. §26).

---

## 3. Projenin Amacı, Kapsamı ve Hedefleri

### 3.1. Temel Amaçlar

- Gıda israfını azaltmak.
- Öğrencilerin yemek maliyetlerini düşürmek.
- Ücretsiz yemek desteğini yaygınlaştırmak.
- Yemekhanelerdeki fazla yemekleri değerlendirmek.
- Dijital sosyal dayanışma ağı oluşturmak.
- Üniversite genelinde ölçülebilir bir sosyal fayda sistemi kurmak.

### 3.2. Ölçülebilir Hedefler

Proje kapsamında aşağıdaki hedefler takip edilecektir:

- Kurtarılan yemek porsiyonu sayısını artırmak.
- Rezervasyonların teslimata dönüşme oranını yükseltmek.
- Teslim alınmayan rezervasyonları azaltmak.
- Askıda öğün kullanımını yaygınlaştırmak.
- Yemekhanelerin günlük yemek fazlasını analiz etmek.
- Öğrenci memnuniyetini artırmak.
- Sponsor katkılarını ölçülebilir hale getirmek.

### 3.3. Kapsam (v2.0)

| İlk sürümde KAPSAM İÇİ | İlk sürümde KAPSAM DIŞI (bkz. §26) |
|---|---|
| CSV öğrenci listesi + üniversite e-postası ile doğrulama | Üniversite SSO/OBS entegrasyonu |
| Görevlinin kalan porsiyon girişi (birden fazla DEÜ yemekhanesi) | Kampüs dışı anlaşmalı işletmeler |
| %60 indirimli, 15 dk geçerli rezervasyon | Ödeme alma / ödeme entegrasyonu |
| Tek kullanımlık QR ile teslimat | Push bildirim, SMS |
| Askıda Öğün: bağış havuzu, başvuru-onay, ücretsiz öğün | Sponsorların kendi paneli, öğrenci bağışı |
| No-show ve suistimal önleme | Harita ile yemek keşfi |
| Yönetici ve yemekhane görevlisi panelleri | Native mobil uygulama |
| İstatistik ve raporlama (gün/hafta/ay) | Yemek görseli yükleme |

---

## 4. Sistem Genel Bakışı

Platformun iki temel yemek erişim mekanizması vardır.

### 4.1. Dinamik Yemek İsrafı Önleme

Çalışma akışı:

1. Yemekhane görevlisi kalan porsiyonları belirler.
2. Görevli yemek bilgilerini sisteme girer.
3. Sistem ilanı aktif hale getirir.
4. Uygun öğrencilere bildirim gönderilir.
5. Öğrenciler yemekleri listeden veya haritadan görüntüler.
6. Öğrenci indirimli yemek için rezervasyon oluşturur.
7. Sistem rezervasyonu geçici olarak ayırır.
8. Öğrenci QR kod alır.
9. Yemekhane görevlisi QR kodu doğrular.
10. Yemek öğrenciye teslim edilir.

Varsayılan indirim oranı %60 olarak belirlenmiştir.

> **Güncelleme (v2.0):**
> - Adım 4: İlk sürümde push bildirim yoktur. İlan, öğrenci ana ekranındaki listede anında görünür.
> - Adım 5: İlk sürümde harita yoktur, yalnızca liste görünümü vardır.
> - Adım 7: Ayırma süresi **15 dakikadır**. Teslim alınmazsa rezervasyon otomatik iptal edilir ve porsiyon tekrar rezervasyona açılır.
> - Adım 10: Teslimatta para tahsil edilmez (bkz. §7.2).

### 4.2. Askıda Öğün

Çalışma akışı:

1. Öğrenci, destekçi veya sponsor öğün desteği oluşturur.
2. Desteklenen öğün askıda öğün havuzuna eklenir.
3. Öğrenciler kullanılabilir ücretsiz öğün haklarını görüntüler.
4. Öğrenci uygun bir öğün hakkını talep eder.
5. Sistem öğünü öğrenciye tahsis eder.
6. Öğrenci QR kod alır.
7. Yemekhane görevlisi QR kodu doğrular.
8. Öğün ücretsiz olarak teslim edilir.

> **Güncelleme (v2.0):**
> - Adım 1: Desteği **yalnızca yönetici**, sponsor veya destekçi adına sisteme girer. Öğrenci bağışı ilk sürümde yoktur.
> - Adım 3 öncesi: Öğrenci Askıda Öğün'den yararlanmak için **başvuru yapar** ve **yönetici onayı** alır (bkz. §9.3).
> - Adım 4: Bir öğrenci günde en fazla **1** askıda öğün talep edebilir.

### 4.3. İki Sistemin Temel Farkı

| Özellik | Dinamik Yemek | Askıda Öğün |
|---|---|---|
| Amaç | Gıda israfını azaltmak | Sosyal destek sağlamak |
| Yemek kaynağı | Gün sonunda kalan yemek | Bağış ve sponsor desteği |
| Ücret | İndirimli | Ücretsiz |
| Zaman | Belirli teslim aralığı | Daha esnek |
| Rezervasyon | Kısa süreli | Tahsis ve kullanım kurallı |
| Hedef | Yemek fazlasını değerlendirmek | Öğrenciye ücretsiz yemek sağlamak |

Bu iki modül aynı kullanıcı, bildirim ve QR altyapısını kullanabilir ancak stok, ödeme ve hak tahsisi kuralları ayrı tutulmalıdır.

> **Güncelleme (v2.0):** İki modül **aynı kullanıcı ve QR altyapısını** kullanır. Stokları birbirinden tamamen bağımsızdır: askıda öğünler kapanış porsiyonlarından düşülmez. "Daha esnek" zaman ifadesi şöyle netleştirilmiştir: askıda öğün yemekhanenin normal servis saatleri içinde talep edilebilir. Talepten sonra QR kod **15 dakika** geçerlidir.

---

## 5. Kullanıcı Rolleri ve Yetkiler

Sistemde dört temel kullanıcı rolü bulunacaktır.

> **Güncelleme (v2.0):** İlk sürümde **üç giriş yapan rol** vardır: öğrenci, yemekhane görevlisi ve yönetici. Sponsor/destekçi giriş yapmayan bir kayıt olarak tutulur. Veritabanı, ileride sponsor paneli eklenebilecek şekilde tasarlanmıştır (bkz. §5.4 ve §15).

### 5.1. Öğrenci

Platformun temel kullanıcı grubudur.

Yetkileri:

- Öğrenci hesabıyla giriş yapmak.
- Yemekleri görüntülemek.
- İndirimli yemek rezerve etmek.
- Rezervasyon iptal etmek.
- QR kod görüntülemek.
- Askıda öğün talep etmek.
- Rezervasyon geçmişini incelemek.
- Bildirim almak.
- Geri bildirim bırakmak.
- Profil ayarlarını yönetmek.

> **Güncelleme (v2.0):** Öğrenci ek olarak **Askıda Öğün başvurusu** yapabilir ve başvurusunun durumunu görebilir. "Bildirim almak" ve "geri bildirim bırakmak" ilk sürümde kapsam dışıdır.

### 5.2. Yemekhane Görevlisi

Yemek ilanlarını ve teslimat süreçlerini yönetir.

Yetkileri:

- Yemek ilanı oluşturmak.
- Porsiyon sayısı girmek.
- Fiyat bilgisi girmek.
- Teslim alma saatlerini belirlemek.
- Rezervasyonları görüntülemek.
- QR kod doğrulamak.
- Teslimat işlemini tamamlamak.
- Günlük işlem geçmişini görüntülemek.

Görevli yalnızca yetkilendirildiği yemekhane üzerinde işlem yapabilmelidir.

> **Güncelleme (v2.0):** Görevli, panelindeki **kamera tabanlı QR okuyucu** ile hem indirimli rezervasyon hem de askıda öğün QR'larını okutur. Görevlinin ekranında öğrencinin kimlik bilgileri ve askıda öğün hak sahipliği gösterilmez. Yalnızca "teslim edilebilir / reddedildi (neden)" bilgisi ve teslim edilecek yemek görünür (bkz. §10.4).

### 5.3. Sistem Yöneticisi

Platformun genel yönetiminden sorumludur.

Yetkileri:

- Öğrenci hesaplarını yönetmek.
- Görevli hesaplarını yönetmek.
- Yemekhaneleri yönetmek.
- Sponsor hesaplarını yönetmek.
- Rezervasyonları incelemek.
- Askıda öğün hareketlerini takip etmek.
- Kullanıcı yaptırımlarını yönetmek.
- İstatistikleri görüntülemek.
- Sistem ayarlarını düzenlemek.
- İşlem kayıtlarını incelemek.

> **Güncelleme (v2.0):** Yönetici ek olarak şunları yapar:
> - Öğrenci listesini **CSV olarak içe aktarır**.
> - **Sponsor bağışlarını sisteme girer**.
> - **Askıda Öğün başvurularını onaylar veya reddeder**.
> - Hatalı **no-show kayıtlarını düzeltir**.
> - **Suistimal limitlerini** değiştirir.
>
> "Sponsor hesaplarını yönetmek" ilk sürümde "sponsor kayıtlarını yönetmek" anlamına gelir, çünkü sponsorlar giriş yapmaz.

### 5.4. Sponsor / Destekçi

Öğrencilerin ücretsiz yemek erişimini destekler.

Yetkileri:

- Askıda öğün desteği oluşturmak.
- Destek miktarını belirlemek.
- Bağış geçmişini görüntülemek.
- Desteklenen öğün sayısını takip etmek.
- Kurumsal katkı raporlarını görüntülemek.

Sponsor hesabı öğrenci hesabından ayrı bir hesap türü olmalıdır.

> **Güncelleme (v2.0):** İlk sürümde sponsorlar **sisteme giriş yapmaz**. Yukarıdaki işlemleri sponsor adına **yönetici** yapar: bağışı ve destek miktarını girer, sponsor bazlı katkı raporunu alır. Genişletilebilirlik için `sponsors` tablosunda boş bırakılabilen bir `user_id` alanı ve kullanıcı rol listesinde ayrılmış bir `sponsor` değeri bulunur. Sponsor paneli eklendiğinde mevcut veriler taşınmadan kullanılabilir.

### 5.5. Paneller (v2.0)

| Panel | Kullanıcı | Ana ekranlar |
|---|---|---|
| Öğrenci arayüzü | Öğrenci | Aktif ilanlar, rezervasyon ve QR, askıda öğün başvurusu ve talebi, geçmiş |
| Yemekhane paneli | Görevli | İlan oluşturma, QR okuyucu, günlük ilan/rezervasyon/teslimat takibi |
| Yönetim paneli | Yönetici | Kullanıcılar, CSV içe aktarma, yemekhaneler ve görevli ataması, sponsor ve bağışlar, başvurular, no-show düzeltme, limitler, istatistikler, işlem kayıtları |

---

## 6. Öğrenci Kimlik Doğrulama Sistemi

### 6.1. Amaç

Platform yalnızca doğrulanmış üniversite öğrencilerinin yemek rezervasyonu yapabilmesine izin vermelidir.

### 6.2. Giriş Sistemi

Öğrenciler sisteme öğrenci numarası ve güvenli kimlik doğrulama bilgileriyle giriş yapmalıdır.

Temel kurallar:

- Her öğrenci numarası benzersiz olmalıdır.
- Öğrenci hesabı doğrulanmadan rezervasyon yapılamamalıdır.
- Her öğrencinin kendisine ait profili bulunmalıdır.
- Yetkisiz kullanıcıların öğrenci işlemlerine erişmesi engellenmelidir.
- Öğrenci numarası diğer kullanıcılara gösterilmemelidir.

### 6.3. Doğrulama Yöntemleri

Değerlendirilebilecek yöntemler:

1. Üniversitenin resmi kimlik doğrulama servisi.
2. Üniversite tarafından sağlanan öğrenci listesi.
3. Üniversite e-posta adresi doğrulaması.
4. Yetkili yönetici tarafından öğrenci hesabı onayı.

**Önemli:** Öğrenci numarası tek başına gerçek öğrenci statüsünü kanıtlamaz. Üniversiteyle doğrulama entegrasyonu yapılmadan sistemde tam doğrulama sağlandığı iddia edilmemelidir.

> **Güncelleme (v2.0): Seçilen yöntem, 2 ve 3 numaralı yöntemlerin birlikte kullanılmasıdır.**
>
> 1. Yönetici, üniversitenin sağladığı öğrenci listesini **CSV** olarak içe aktarır (`student_registry` tablosu).
> 2. Öğrenci **yalnızca öğrenci numarasını** girer. Numara listede ve aktifse, sistem listede o numaraya kayıtlı **üniversite e-posta adresine** 6 haneli bir doğrulama kodu gönderir. E-posta adresini öğrenci girmez, listeden alınır.
> 3. Öğrenci kodu girer ve **parolasını bu adımda belirler**. Kod doğruysa hesap `ACTIVE` olarak oluşturulur.
> 4. Kod doğrulanmadan **hesap oluşturulmaz**, dolayısıyla giriş yapılamaz.
>
> **Neden parola 2. adımda? (S1 tasarım kararı):** Parola kayıt isteğinde alınsaydı, bir saldırgan başkasının öğrenci numarasıyla kayıt olup kendi parolasını belirleyebilirdi. Gerçek öğrenci daha sonra e-postasındaki kodu girdiğinde hesap saldırganın parolasıyla aktifleşmiş olurdu. Parolanın kodla birlikte belirlenmesi, hesabı **yalnızca üniversite e-postasına erişimi olan kişinin** oluşturabilmesini sağlar.
>
> **Numara taramasının engellenmesi:** Kayıt isteğine verilen yanıt, numaranın listede olup olmamasından bağımsız olarak **her zaman aynıdır** ("Numaranız listede kayıtlıysa e-postanıza kod gönderildi"). Böylece sistem, bir numaranın DEÜ öğrencisine ait olup olmadığını öğrenmek için kullanılamaz. Hesabı zaten olan öğrenciye kod yerine "hesabınız zaten mevcut" bilgilendirme e-postası gider.
>
> **Kod kuralları:**
> - 6 hane, kriptografik rastgele, **10 dakika** geçerli.
> - En fazla **5 hatalı deneme**; sonra kod geçersizleşir.
> - Yeni kod istenince önceki kodlar geçersiz olur.
> - Kod isteme sınırı: **60 saniyede 1**, **saatte en fazla 5**.
> - Kod veritabanında **HMAC-SHA256** özeti olarak saklanır. 6 haneli bir kodun düz SHA-256 özeti, veritabanı sızarsa saniyeler içinde kırılabilir; HMAC'te gizli anahtar bilinmeden bu mümkün değildir.
>
> **Geliştirme dönemi:** Gerçek öğrenci verisi kullanılmaz. Sahte verilerden oluşan `backend/scripts/sample_students.csv` kullanılır. E-posta kodları sunucu konsoluna yazdırılır (`EMAIL_BACKEND=console`).
>
> **Parola sıfırlama (S2):** Kullanıcı öğrenci numarasını (görevli/yönetici e-postasını) girer. Hesap varsa ve kullanılabilir durumdaysa, kayıtlı e-postaya (öğrenciler için **üniversite e-postası**) 6 haneli kod gönderilir. Yanıt, hesabın var olup olmamasından bağımsız olarak **aynıdır**. Kod kuralları kayıt akışıyla **ortaktır** (aynı kod modülü: 10 dk, 5 deneme, 60 sn bekleme, saatte 5 kod). Kayıt kodu parola sıfırlamada, bir kullanıcının kodu başka kullanıcıda geçmez. Parola değişince:
> - Tüm refresh token'lar iptal edilir (`revoked_reason = PASSWORD_RESET`).
> - `users.token_version` artırılır: daha önce verilmiş access token'lar **15 dakikalık süreleri dolmadan hemen** geçersizleşir.
> - Hesap kilidi kaldırılır (e-posta sahipliği kanıtlanmıştır) ve kullanıcıya "parolanız değiştirildi" bilgilendirme e-postası gönderilir.
> - Askıya alınmış/devre dışı hesaplara sıfırlama kodu gönderilmez.
>
> **Sınırlılık:** Bu yöntem, CSV listesinin doğruluğuna ve üniversite e-posta hesabına erişime dayanır. SSO/OBS entegrasyonu olmadığı için "tam entegrasyon" iddiasında bulunulmaz.

---

## 7. Dinamik Yemek Rezervasyon Sistemi

### 7.1. Çalışma Mantığı

Yemekhane görevlisi kapanışa yaklaşık bir saat kala kalan porsiyonları sisteme girer.

Sisteme girilecek bilgiler:

- Yemek adı
- Yemek açıklaması
- Yemek görseli
- Normal fiyat
- İndirim oranı
- İndirimli fiyat
- Kalan porsiyon sayısı
- Teslim alma noktası
- Teslim alma başlangıç saati
- Son teslim alma saati
- Son rezervasyon zamanı
- Alerjen bilgileri

> **Güncelleme (v2.0):**
> - **Yemek görseli** ilk sürümde yoktur (bkz. §26).
> - **İndirim oranı** görevli tarafından girilmez. Sistem ayarlarındaki değer (varsayılan %60) kullanılır.
> - **İndirimli fiyat** backend tarafından hesaplanır.
> - **Porsiyon başına tahmini ağırlık (kg)** alanı eklenmiştir (varsayılan 0,4 kg). Önlenen israf hesabında kullanılır (bkz. §11).
> - Sistem tahmini stok değil, görevlinin girdiği **anlık arz** verisiyle çalışır.

### 7.2. Fiyatlandırma

Varsayılan indirim oranı %60'tır.

Örnek:

| Bilgi | Değer |
|---|---|
| Normal fiyat | 100 TL |
| İndirim oranı | %60 |
| Öğrenci fiyatı | 40 TL |
| Öğrencinin tasarrufu | 60 TL |

İndirimli fiyat sistem tarafından otomatik hesaplanmalıdır.

> **Güncelleme (v2.0) – Ödeme kapsam dışı:** İlk sürümde **ödeme entegrasyonu ve kasada ödeme yoktur**. Fiyat bilgisi öğrenciye gösterilir ve rezervasyon anındaki değeriyle kaydedilir (`price_snapshot`). Bu kayıt, öğrenci tasarrufu ve sosyal etki raporlarında kullanılır. Para tahsilatı uygulamanın kapsamı dışındadır. Teslimat yalnızca QR doğrulamasıyla yapılır.

### 7.3. Rezervasyon Süreci

1. Öğrenci yemek ilanını açar.
2. Yemek detaylarını inceler.
3. Rezervasyon oluşturur.
4. Sistem mevcut porsiyonu kontrol eder.
5. Porsiyon atomik olarak rezerve edilir.
6. Rezervasyon başarılıysa QR kod oluşturulur.
7. Öğrenci rezervasyon süresini görüntüler.
8. Yemek teslim alındığında işlem tamamlanır.

> **Güncelleme (v2.0):** Adım 4'ten önce şu kontroller yapılır:
> - Öğrencinin aktif bir kısıtlaması var mı?
> - Aktif rezervasyonu var mı? (en fazla 1)
> - Günlük rezervasyon limitine ulaştı mı? (en fazla 2)
>
> Adım 5'in teknik karşılığı §8.3'te açıklanmıştır. Adım 7'de gösterilen süre **15 dakikadır**.
>
> ⏳ **Süre başlangıcı (S2 yorumu, ekip onayına sunuldu):** İlan, teslim başlamadan önce (ör. 18:30) yayınlanabildiği için 15 dakika **teslim başlangıcından** itibaren sayılır ve teslim bitişini aşamaz: `bitiş = min(max(şimdi, teslim_başlangıcı) + 15 dk, teslim_bitişi)`. Örnek: teslim 19:00–19:45, rezervasyon 18:35 → 19:15'e kadar geçerli. Aksi halde 18:35'teki rezervasyon, yemekhane teslime başlamadan (18:50) dolardı.

### 7.4. Rezervasyon Durumları

| Durum | Açıklama |
|---|---|
| AVAILABLE | Rezerve edilebilir |
| RESERVED | Geçici olarak ayrıldı |
| CONFIRMED | Rezervasyon onaylandı |
| PICKED_UP | Teslim alındı |
| EXPIRED | Süresi doldu |
| CANCELLED | İptal edildi |
| NO_SHOW | Teslim alınmadı |

> **Güncelleme (v2.0) – Durum modeli sadeleştirildi.** `AVAILABLE` aslında bir **ilan** durumudur, rezervasyon durumu değildir. `CONFIRMED` ile `RESERVED` arasında işlevsel bir fark yoktur, çünkü ödeme veya ek onay adımı yoktur. `NO_SHOW` ile `EXPIRED` aynı olayı anlatır.
>
> **İlan (`meal_listings.status`):**
>
> | Durum | Açıklama |
> |---|---|
> | `ACTIVE` | Rezerve edilebilir porsiyon var |
> | `SOLD_OUT` | Kalan porsiyon 0. İptal veya süre aşımında tekrar `ACTIVE` olur |
> | `CLOSED` | Son teslim saati geçti veya görevli kapattı |
>
> **Rezervasyon (`reservations.status`):**
>
> | Durum | Açıklama | Porsiyon |
> |---|---|---|
> | `RESERVED` | 15 dk boyunca öğrenciye ayrıldı, QR geçerli | Düşüldü |
> | `PICKED_UP` | QR okutuldu, teslim edildi | — |
> | `CANCELLED` | Öğrenci, görevli veya yönetici iptal etti (`cancel_reason` alanında) | İade edildi |
> | `EXPIRED` | 15 dk içinde teslim alınmadı (**no-show**) | İade edildi |
>
> `EXPIRED` kayıtları varsayılan olarak no-show sayılır. Yönetici mazeret kabul ederse kayıt `no_show_excused = true` olur ve sayaçtan düşer (bkz. §10.2).

### 7.5. Porsiyon Yönetimi

- Porsiyon sayısı sıfır olduğunda ilan kapanmalıdır.
- Aynı porsiyon birden fazla kullanıcıya verilememelidir.
- İptal edilen rezervasyonlar kurallara göre yeniden satışa açılmalıdır.
- Süresi dolan rezervasyonların porsiyonları otomatik serbest bırakılmalıdır.
- Görevli stok miktarını gün…

> 📄 *v1.0 PDF bu cümlenin ortasında sona ermektedir. Aşağıdaki maddeler v2.0'da eklenmiştir.*

- *(v2.0)* ⏳ **GEÇİCİ KARAR – kesin gereksinim değildir:** Görevli, ilan aktifken kalan porsiyon sayısını **yalnızca artırabilir** (ör. ek porsiyon çıktıysa) veya ilanı erken kapatabilir. Azaltma işlemi, rezerve edilmiş porsiyonları etkileyemez. *Bu madde, PDF'te yarım kalan "Görevli stok miktarını gün…" cümlesinin yorumudur. Asıl gereksinim netleşene kadar geçici olarak uygulanır (ekip kararı, 07.12.2026).*
- *(v2.0)* İlan kapatılırsa veya son teslim saati geçerse yeni rezervasyon alınmaz. Mevcut `RESERVED` kayıtlar kendi 15 dakikalık süreleri boyunca geçerliliğini korur.
- *(v2.0)* Görevlinin ilanı iptal etmesi gibi öğrenciden kaynaklanmayan iptaller **no-show sayılmaz** ve **günlük limitten düşülmez**.
- *(v2.0)* Tüm porsiyon değişiklikleri işlem kaydına (`audit_logs`) yazılır.

---

## 8. QR Kod ve Rezervasyon Akışı

### 8.1. Uçtan Uca Akış

```mermaid
sequenceDiagram
    actor O as Öğrenci
    participant F as Frontend
    participant B as Backend (FastAPI)
    participant D as PostgreSQL
    actor G as Görevli

    O->>F: "Rezerve et"
    F->>B: POST /reservations {listing_id}
    B->>D: kısıtlama / aktif rezervasyon / günlük limit kontrolü
    B->>D: UPDATE meal_listings SET remaining = remaining-1 WHERE ... AND remaining > 0
    D-->>B: 1 satır güncellendi (porsiyon ayrıldı)
    B->>D: INSERT reservation + qr_token (nonce, token özeti, kısa kod özeti) – aynı transaction
    B-->>F: rezervasyon
    F->>B: GET /reservations/{id}/qr
    B-->>F: "YD1.<token>" + kısa kod (sunucu, nonce + SECRET_KEY ile yeniden üretir)
    F-->>O: QR + kısa kod + geri sayım
    O->>G: QR'ı gösterir (veya kısa kodu söyler)
    G->>B: POST /staff/deliveries/verify {cafeteria_id, code}
    B->>D: özetle QR bul → rezervasyon FOR UPDATE → QR FOR UPDATE
    B->>B: yemekhane / kullanılmış / iptal / süre kontrolleri
    B->>D: reservation → PICKED_UP, qr.used_at, audit_log (tek transaction)
    B-->>G: "Teslim edilebilir: <yemek adı>"
    F->>B: (5 sn'de bir) GET /reservations/me
    F-->>O: "Teslimat tamamlandı. Afiyet olsun!"
```

### 8.2. QR Token Güvenliği

| Gereksinim | Uygulama |
|---|---|
| Benzersiz ve tahmin edilemez | Her QR için 128 bit rastgele `nonce`; token = `base64url(HMAC-SHA256(SECRET_KEY, "qr:v1:" + nonce))` → 256 bit, 43 karakter. *(S3: v2.0'daki "yalnızca rastgele token + özet" tasarımı, QR'ın sayfa yenilenince yeniden gösterilebilmesi için bu şekilde uygulandı.)* |
| Kişisel veri içermez | QR içinde **yalnızca rastgele token** bulunur. Öğrenci numarası, ad veya rezervasyon kimliği yoktur |
| Veritabanı sızıntısına dayanıklı | Token'ın kendisi değil, **SHA-256 özeti** ve `nonce` saklanır. `SECRET_KEY` bilinmeden nonce'tan token üretilemez; veritabanı sızıntısı tek başına sahte QR üretmeye yetmez. *(Sınırlılık: veritabanı ve `SECRET_KEY` birlikte ele geçirilirse aktif QR'lar yeniden üretilebilir; bu durumda zaten tüm oturum güvenliği de kaybedilmiş olur.)* |
| Elle giriş | Kamera okuyamazsa 8 karakterlik kısa kod (Crockford base32, 40 bit, ör. `K7QM-3XWA`) kullanılır. Kod yine HMAC ile türetilir, yalnızca özeti saklanır; yalnızca **kullanılabilir** QR'lar arasında benzersizdir (kısmi unique index). Kısa kod daha az rastgeledir; bu nedenle yalnızca **atanmış görevli**, yalnızca **o yemekhanede** ve süre içinde kullanabilir; görevli başına **5 dakikada 30 hatalı deneme** sınırı vardır |
| Tek kullanımlık | Teslimat tek transaction'dır: önce rezervasyon, sonra QR satırı `FOR UPDATE` ile kilitlenir. Aynı QR'ı ikinci okutan işlem birincinin bitmesini bekler ve "daha önce kullanıldı" yanıtı alır (8 eşzamanlı okutmayla test edildi). İptal ve zamanlayıcı da **aynı kilit sırasını** izler; kilitlenme (deadlock) oluşmaz |
| Süreli ve iptalde geçersiz | Rezervasyon iptal edilince veya süresi dolunca QR `revoked_at` ile geçersiz kılınır. Doğrulama ayrıca `expires_at`'i kontrol eder; zamanlayıcı henüz çalışmamış olsa bile süresi geçmiş QR reddedilir |
| Doğru yerde kullanım | Görevli, bulunduğu yemekhaneyi seçer; yalnızca **atandığı** yemekhanede ve yalnızca **o yemekhanenin** QR'larını teslim edebilir |
| İşlem kaydı | Her başarılı teslimat (`DELIVERY_COMPLETED`) ve her başarısız deneme (`QR_VERIFY_FAILED`, neden ile) kaydedilir. Okutulan token/kod **kaydedilmez** |
| Rol | Teslimatı yalnızca `staff` rolü yapabilir; öğrenci ve yönetici 403 alır |
| Doğrulama backend'de | Frontend QR'ı yalnızca okur ve iletir. Geçerlilik kararını her zaman backend verir |

### 8.3. Eşzamanlılık: Aynı Porsiyonun İki Kişiye Verilmemesi

1. **Koşullu atomik güncelleme:** `UPDATE meal_listings SET remaining_portions = remaining_portions - 1 WHERE id = :id AND status = 'ACTIVE' AND remaining_portions > 0 RETURNING remaining_portions`. PostgreSQL satır kilidi sayesinde aynı anda gelen isteklerden en fazla "kalan porsiyon" kadarı başarılı olur.
2. **Veritabanı kısıtı (ikinci savunma hattı):** `CHECK (remaining_portions >= 0 AND remaining_portions <= total_portions)`.
3. **Tek aktif rezervasyon ve günlük limit (S2):** Rezervasyon işlemi önce öğrencinin `users` satırını `FOR UPDATE` ile kilitler. Aynı öğrencinin eşzamanlı istekleri (ör. iki sekme) sıraya girer; "aktif rezervasyon" ve "günlük limit" sayımları yarışa açık değildir. *(v2.0'da planlanan kısmi unique index kullanılmadı: limit yönetici tarafından değiştirilebilir olmalıdır, index bunu engellerdi. Eşzamanlılık testleriyle doğrulandı.)*
4. Porsiyon düşme ve rezervasyon kaydı **tek bir transaction** içindedir. Herhangi bir adım başarısız olursa hepsi geri alınır.

### 8.4. 15 Dakikalık Süre ve Otomatik İptal

- APScheduler her **1 dakikada** bir bakım işini çalıştırır: süresi dolan `RESERVED` kayıtları `EXPIRED` yapar, porsiyonlarını ilana iade eder (tükenmiş ilan yeniden `ACTIVE` olur) ve teslim süresi biten ilanları `CLOSED` yapar.
- **Mükerrer çalışmaya karşı üç katman (S2):** (1) Süreç içinde zamanlayıcı ikinci kez başlatılırsa mevcut olan döner; iş sabit kimlikle (`replace_existing`), `max_instances=1` ve `coalesce=True` ile kaydedilir. (2) Birden fazla sunucu süreci varsa PostgreSQL **advisory lock** (`pg_try_advisory_xact_lock`) sayesinde aynı anda yalnızca biri çalışır, diğerleri o turu atlar. (3) Satırlar `FOR UPDATE SKIP LOCKED` ve durum koşuluyla işlenir: bir rezervasyon hiçbir koşulda iki kez iade edilmez. Paralel 6 bakım işiyle test edildi.
- **Satır içi süre aşımı:** Öğrenci yeni rezervasyon yaparken, zamanlayıcının henüz işlemediği kendi süresi dolmuş rezervasyonları aynı işlemde kapatılır; zamanlayıcı gecikmesi öğrenciyi engellemez.
- Zamanlayıcı en fazla 1 dakika gecikebilir. Bu nedenle QR doğrulaması `expires_at` değerini **ayrıca kontrol eder**. Süresi geçmiş QR, zamanlayıcı henüz çalışmamış olsa bile reddedilir.
- Tüm zamanlar veritabanında **UTC** saklanır. Arayüz Europe/Istanbul saatine göre gösterir.

### 8.5. Hata Senaryoları

| Durum | HTTP | Kullanıcıya mesaj |
|---|---|---|
| Porsiyon kalmadı | 409 | "Bu yemek için porsiyon kalmadı." |
| Zaten aktif rezervasyon var | 409 | "Aktif bir rezervasyonunuz bulunuyor." |
| Günlük limit doldu | 429 | "Bugünkü rezervasyon hakkınızı kullandınız." |
| Öğrenci kısıtlı | 403 | "Rezervasyon kısıtlamanız <tarih> tarihine kadar sürüyor." |
| QR geçersiz (`qr_invalid`) | 404 | "Geçersiz QR kod." |
| QR daha önce kullanılmış (`qr_already_used`) | 409 | "Bu QR daha önce kullanıldı (teslim saati 19:05)." |
| QR süresi dolmuş (`qr_expired`) | 410 | "Rezervasyonun süresi dolmuş; QR geçersiz." |
| Rezervasyon iptal edilmiş (`reservation_cancelled`) | 410 | "Rezervasyon iptal edilmiş; QR geçersiz." |
| QR başka yemekhanenin (`wrong_cafeteria`) | 409 | "Bu QR başka bir yemekhaneye ait. Öğrenciyi doğru yemekhaneye yönlendirin." *(v2.0'da 403 planlanmıştı; görevlinin yetkisi değil QR'ın yeri hatalı olduğu için 409)* |
| Görevli bu yemekhaneye atanmamış (`not_assigned`) | 403 | "Bu yemekhanede teslimat yapma yetkiniz yok." |
| Çok fazla hatalı okutma (`too_many_failed_scans`) | 429 | "Çok fazla geçersiz okutma yapıldı…" |

---

## 9. Askıda Öğün Sistemi

### 9.1. Genel İlkeler

- Askıda Öğün, indirimli rezervasyondan **ayrı bir modüldür**. Kapanış porsiyonlarından bağımsız bir **havuzda** yönetilir.
- Havuz, sponsor ve destekçi bağışlarıyla dolar. Bağışları **yönetici** sisteme girer.
- Ücretsiz öğünden yalnızca **başvurusu yönetici tarafından onaylanmış**, doğrulanmış öğrenciler yararlanabilir.
- Ücretsiz öğün için **ayrı bir QR** üretilir. Kullanılan öğün tekrar kullanılamaz.

### 9.2. Bağış ve Havuz

1. Yönetici sponsoru kaydeder: ad, tür (bireysel/kurumsal), anonim olup olmadığı.
2. Yönetici bağışı girer, örneğin "X Derneği – 50 öğün".
3. Sistem her bağış için N adet **askıda öğün birimi** (`suspended_meals`) oluşturur. Böylece her öğünün hangi bağıştan geldiği ve ne zaman kullanıldığı izlenebilir. Sponsorlara "bağışınızın 42'si kullanıldı" gibi şeffaf raporlar verilebilir.

### 9.3. Başvuru ve Onay

| Adım | Açıklama |
|---|---|
| 1. Başvuru | Öğrenci kısa bir başvuru formu doldurur. Gerekçe isteğe bağlıdır ve **en az bilgi** ilkesine göre serbest metin olarak alınır. Belge yüklenmez. |
| 2. İnceleme | Yönetici başvuruyu onaylar veya reddeder ve karar notu ekleyebilir. |
| 3. Geçerlilik | Onay bir **geçerlilik tarihiyle** verilir (ör. dönem sonu). Süre dolunca yeniden başvuru gerekir. |
| 4. Geçmiş | Başvurular ve kararlar **silinmez ve üzerine yazılmaz**. Her yeni başvuru yeni bir kayıttır. Kararlar ayrıca işlem kaydına yazılır. |

**Hassas veri koruması:** Başvuru gerekçesi ve hak sahipliği bilgisi yalnızca **yönetici** rolü tarafından görülebilir. Görevli ekranında ve istatistiklerde kişi bazında gösterilmez. Raporlarda yalnızca toplam sayılar kullanılır.

### 9.4. Ücretsiz Öğün Kullanımı

1. Onaylı öğrenci, servis saatlerinde yemekhaneyi seçip "Askıda öğün kullan" der.
2. Sistem havuzdan bir birimi `FOR UPDATE SKIP LOCKED` ile kilitler ve öğrenciye tahsis eder (`ALLOCATED`).
3. Ayrı bir **QR** üretilir. QR **15 dakika** geçerlidir.
4. Görevli QR'ı okutur. Birim `USED` olur ve tekrar kullanılamaz.
5. QR süresi dolarsa talep `EXPIRED` olur ve birim **havuza geri döner** (`AVAILABLE`).
6. Bir öğrenci günde en fazla **1** askıda öğün kullanabilir.

> **Not (onaylandı, 07.12.2026):** Askıda öğün QR'ı 15 dakika geçerlidir. Süresi dolan ve kullanılmayan öğün havuza geri döner. Bu durum indirimli rezervasyondaki **no-show sayacını artırmaz**. Bu durum ayrıca kaydedilir ve yöneticiye raporlanır. Sık tekrarlanırsa yönetici başvuruyu yeniden değerlendirebilir.

---

### 9.5. S4 Uygulama Ayrıntıları ve İş Kuralları (onaylandı, 07.12.2026)

**Servis saatleri.** Her yemekhanenin bir veya daha fazla günlük servis aralığı vardır (Türkiye saati, her gün geçerli; ör. öğle 11:30–14:00, akşam 17:00–19:30). Aralıkları yönetici düzenler; aralıklar çakışamaz, en fazla 6 aralık tanımlanabilir. Askıda öğün kodu (QR) **yalnızca servis saati içinde** oluşturulabilir. Kodun süresi `min(oluşturma + 15 dk, aralığın bitişi)`'dir; servis saati bittikten sonra geçerli kod kalmaz. Aralık bitiş anı dahil değildir (14:00'te kod oluşturulamaz).

**Başvuru ve hak.**

| Kural | Uygulama |
|---|---|
| Aynı anda tek aktif başvuru | Beklemede (`PENDING`) veya onaylı (`APPROVED`) başvurusu olan öğrenci yeni başvuru yapamaz. Veritabanında kısmi unique index ile de güvence altındadır (eşzamanlı 5 istekte yalnızca 1 başvuru) |
| Geçerlilik | Yönetici onaylarken bitiş tarihi seçer; varsayılan **akademik dönem sonu** (`academic_term_end` sistem ayarı, ⚠️ VARSAYIM: 31.01.2027). Bitiş günü dahil geçerlidir (Türkiye günü) |
| Otomatik pasifleştirme | Süresi geçen onaylar zamanlayıcı tarafından `EXPIRED` yapılır; öğrenci yeniden başvurabilir |
| Ret | Ret notu öğrenciye gösterilir; öğrenci hemen yeniden başvurabilir |
| Geçmiş | Başvurular silinmez ve üzerine yazılmaz; her başvuru ayrı kayıttır |
| Gerekçe gizliliği | Gerekçe metni yalnızca yöneticinin **ayrıntı** ekranında görünür; listelerde yalnızca "var/yok" bilgisi bulunur. Her görüntüleme `SUPPORT_APPLICATION_VIEWED` olarak kaydedilir. Gerekçe işlem kayıtlarına **yazılmaz**. Öğrenci yalnızca kendi başvurularını görür |

**Hak ile öğün ayrımı ve iade kuralları.**

| Durum | Ne olur? | Havuza etkisi |
|---|---|---|
| Başvuru onaylanır | Öğrenci **talep etme hakkı** kazanır; öğün ayrılmaz | Yok |
| Öğrenci servis saatinde kod oluşturur | Havuzdan bir öğün birimi ayrılır (`ALLOCATED`) ve QR üretilir | −1 kullanılabilir |
| Görevli QR'ı okutur | Öğün `USED`, talep `USED` | Dağıtılan +1 |
| Öğrenci kodu iptal eder | Talep `CANCELLED` | Öğün havuza döner |
| 15 dk dolar (veya servis saati biter) | Talep `EXPIRED` (zamanlayıcı ya da ilk erişimde) | Öğün havuza döner; **no-show sayılmaz** |
| Onayın süresi dolar | Başvuru `EXPIRED` | **Yok** — onay öğün ayırmadığı için iade edilecek öğün yoktur |
| Havuz boş | Kod oluşturulamaz (`pool_empty`) | Olmayan öğün dağıtılamaz |

**Limitler.** Günde en fazla **1** askıda öğün (`daily_suspended_meal_limit`); sayıma yalnızca **aktif ve teslim edilen** talepler girer, iptal edilen ve süresi dolanlar girmez. Aynı anda tek aktif kod. İndirimli rezervasyon ve askıda öğün limitleri birbirinden bağımsızdır.

**Damgalanmayı önleme (onaylandı).**
- Görevlinin teslimat yanıtı iki tür için **birebir aynıdır**: "TESLİM EDİN · 1 porsiyon · saat". *Bu nedenle S3'teki görevli yanıtından yemek adı ve fiyat kaldırıldı (bkz. Ek A, A29).*
- Hata mesajları da tür bilgisi taşımaz (ör. "Bu teslimat kodu iptal edilmiş").
- Görevlinin günlük teslimat geçmişinde yalnızca saat, "1 porsiyon" ve teslim eden görevli görünür.
- Öğrencinin aktif kod ekranının başlığı "Öğün teslim kodu"dur; menü etiketi "Destek"tir; kod kartında "askıda" / "ücretsiz" sözcükleri geçmez (görsel testle doğrulandı).
- Öğrenciye havuzdaki öğün **sayısı** değil, yalnızca öğün olup olmadığı gösterilir.
- Ayrım **yalnızca yönetici raporlarında** yapılır (askıda öğün ve indirimli teslimatlar ayrı istatistiklerde).

**QR altyapısı.** Yeni bir QR sistemi kurulmadı: aynı `qr_tokens` tablosu (`kind = SUSPENDED_MEAL`, `claim_id`) ve aynı doğrulama ucu (`POST /staff/deliveries/verify`) kullanılır. Tek kullanım, eşzamanlı okutma, yanlış yemekhane, süre ve iptal kontrolleri iki tür için ortaktır.

**Sponsor ve bağış.** Sponsorlar giriş yapmaz; yönetici sponsor kaydı (ad, tür, anonimlik, isteğe bağlı kısa not) ve bağış (öğün sayısı, isteğe bağlı TL tutarı, tarih, not) girer. Her bağış, öğün sayısı kadar havuz birimi oluşturur (tek transaction). Anonim sponsorların adı listelerde "Anonim bağışçı" olarak görünür.

**Kullanıcı yönetimi.** Yönetici görevli hesabı oluşturur/düzenler ve yemekhaneye atar. Görevli hesabı **kimsenin bilmediği rastgele bir parolayla** oluşturulur; görevli ilk girişten önce "Parolamı unuttum" ile e-postasına gelen kodla parolasını kendisi belirler (parola yöneticide veya bir kanalda düz metin dolaşmaz). Öğrenci ve görevli hesapları gerekçe girilerek askıya alınabilir; tüm oturumlar anında sonlanır. Yönetici hesapları askıya alınamaz. Her kullanıcının işlem geçmişi (yaptığı ve üzerinde yapılan işlemler) görüntülenebilir.

## 10. Güvenlik ve Suistimal Önleme

### 10.1. Suistimal Önleme Kuralları (onaylanmış varsayılanlar)

| Kural | Varsayılan | Ayar anahtarı (`system_settings`) |
|---|---|---|
| Rezervasyon geçerlilik süresi | 15 dk | `reservation_ttl_minutes` |
| Aynı anda aktif rezervasyon | 1 | `max_active_reservations` (öğrenci satırı kilidiyle uygulanır) |
| Günlük normal rezervasyon | 2 | `daily_reservation_limit` |
| No-show kısıtlaması | Son **30 günde 3** mazeretsiz no-show → **7 gün** rezervasyon yasağı | `no_show_window_days`, `no_show_threshold`, `restriction_days` |
| Günlük askıda öğün | 1 | `daily_suspended_meal_limit` (yalnızca aktif + teslim edilen sayılır) |
| Akademik dönem sonu | ⚠️ VARSAYIM: 31.01.2027 | `academic_term_end` (tarih; onayların varsayılan bitişi; geçmiş tarih girilemez) |
| İndirim oranı | %60 | `discount_rate` (ilan anında ilana kopyalanır; sonraki değişiklik eski ilanları etkilemez) |
| Varsayılan porsiyon ağırlığı | 0,4 kg | `default_portion_weight_kg` (yalnızca görevli ölçüm girmezse; **tahmini** olarak işaretlenir) |
| Başvuru gerekçesi saklama süresi | ⚠️ GEÇİCİ VARSAYIM: 365 gün | `statement_retention_days` (30–1095; S5) |
| IP bazlı hız sınırı | Bkz. §10.3 | Uygulama ayarı (`RATE_LIMIT_ENABLED`); sınırlar `core/ratelimit.py` |
| QR tek kullanım | Her zaman | (değiştirilemez) |

Tüm limitler veritabanındaki `system_settings` tablosundan okunur. Yönetici panelinden **uygulama yeniden başlatılmadan** değiştirilebilir. Her değişiklik işlem kaydına yazılır.

**Günlük limitin sayımı (onaylandı, 07.12.2026):** Öğrencinin o gün (Europe/Istanbul takvim günü) oluşturduğu rezervasyonlar sayılır. Öğrencinin **kendi isteğiyle** yaptığı iptaller de sayılır, böylece "rezerve et, iptal et" döngüsüyle limit aşılamaz. Görevli veya yöneticiden kaynaklanan iptaller (`cancel_reason` = `STAFF`, `ADMIN`, `LISTING_CLOSED`) **sayılmaz**.

### 10.2. No-Show ve Düzeltme

- Süresi dolarak `EXPIRED` olan rezervasyon **mazeretsiz no-show** olarak sayılır.
- Yönetici geçerli bir mazeret kabul ederse kaydı **mazeretli** olarak işaretler. Mazeret gerekçesi, işlemi yapan kişi ve zaman kaydedilir. Kayıt silinmez.
- Düzeltmeden sonra sayaç yeniden hesaplanır. Kısıtlama artık gerekmiyorsa yönetici kısıtlamayı kaldırabilir. Kaldırma işlemi de gerekçesiyle kaydedilir.
- Kısıtlamalar `user_restrictions` tablosunda başlangıç ve bitiş tarihiyle tutulur. Süre bitince kendiliğinden sona erer.

**S5 uygulama kuralları (onaylandı, 07.12.2026):**

| Kural | Uygulama |
|---|---|
| No-show nedir? | Süresi dolarak `EXPIRED` olan ve mazeretli sayılmamış **indirimli** rezervasyon. Öğrencinin kendi iptali, görevli/yönetici iptali ve ilan kapanışı (`CANCELLED`) **no-show değildir** |
| Askıda Öğün | Yaptırımın **dışındadır**: kısıtlı öğrenci Askıda Öğün kodu alabilir; süresi dolan veya iptal edilen askıda öğün kodu no-show sayılmaz |
| Eşik | Son `no_show_window_days` (30) gün içinde `no_show_threshold` (3) no-show → `restriction_days` (7) gün **yalnızca indirimli rezervasyon** yasağı |
| Ne zaman değerlendirilir? | Rezervasyon `EXPIRED` olduğu anda: zamanlayıcıda (her dakika) **ve** öğrenci sayfayı açtığında/yeni rezervasyon denediğinde (satır içi süre aşımı). Kısıtlama, süre aşımının işlendiği andan başlar |
| Çift sayım yok | Bir rezervasyon yalnızca bir kez `EXPIRED` olur (koşullu durum geçişi). Sayım, öğrencinin **son otomatik kısıtlamasının başladığı andan sonraki** no-show'lara bakar; yasak bittiğinde aynı 3 kayıt yeni yasak doğurmaz |
| Eşzamanlılık | Öğrenci başına PostgreSQL advisory lock: zamanlayıcı ve satır içi değerlendirme aynı anda çalışsa da tek kısıtlama oluşur (4 paralel değerlendirme testi) |
| Düzeltme | Yönetici bir `EXPIRED` kaydı gerekçeyle **mazeretli** sayar (`no_show_excused`, `excused_by`, `excused_at`, `excuse_note`); kayıt silinmez, iki kez düzeltilemez. Mevcut kısıtlama düzeltmeyle **otomatik kalkmaz**; yönetici ayrıca gerekçeyle kaldırır (`lifted_*`). İkisi de işlem kaydına yazılır |
| Öğrenciye bilgi | Ana sayfada **her zaman** görünen kutu: 0 ise kısa bilgi (0/3), 1–2 ise sarı uyarı (sayaç, kalan hak, en eski kaydın sayımdan düşeceği tarih, "iptal no-show sayılmaz"), kısıtlıysa kırmızı uyarı (başlangıç, bitiş, canlı **kalan süre**, Askıda Öğün'ün etkilenmediği). Rezervasyon düğmeleri "Rezervasyon kısıtlaması" olarak pasifleşir; sunucu da 403 `reservation_restricted` ile reddeder |

### 10.3. Uygulama Güvenliği

| Alan | Önlem |
|---|---|
| Parolalar | Argon2 ile özetlenir. Düz metin hiçbir yerde saklanmaz veya loglanmaz |
| Oturum | Kısa ömürlü JWT access token (15 dk, HS256). Frontend'de **yalnızca bellekte** tutulur, `localStorage`'a yazılmaz. Refresh token (7 gün) **httpOnly, Secure, SameSite=Strict** cookie'de, yalnızca `/api/v1/auth` yolunda tutulur. Veritabanında SHA-256 özeti saklanır |
| Refresh token rotation | Her yenilemede token değişir. **İptal edilmiş bir token tekrar kullanılırsa** (çalınma belirtisi) kullanıcının **tüm oturumları kapatılır**. İstisna: aynı anda açılan iki sekmenin yarışında, 30 saniye içinde döndürülmüş token tekrar gelirse yeni token verilmez ama oturumlar da kapatılmaz |
| Parola değişikliği | Parola sıfırlanınca tüm oturumlar kapanır; `token_version` sayesinde eski access token'lar da hemen geçersizleşir |
| Yetki kaynağı | Rol, token'daki bilgiden değil, **her istekte veritabanından** okunur. Askıya alınan, devre dışı bırakılan veya öğrenci kaydı pasifleşen kullanıcı, token süresini beklemeden erişimini kaybeder |
| Hesap varlığının gizlenmesi | Kayıt isteği her durumda aynı yanıtı verir. Giriş hatasında "kullanıcı yok" ile "parola yanlış" ayırt edilemez; kullanıcı bulunmadığında da parola özeti hesaplanır (zamanlama farkı gizlenir). Hesap durumu (askıda vb.) ancak doğru parola girildiğinde açıklanır |
| Yetkilendirme | Her uç noktada rol kontrolü. Görevli yalnızca atandığı yemekhane, öğrenci yalnızca kendi kayıtları (IDOR koruması) |
| Girdi doğrulama | Tüm istekler Pydantic şemalarıyla doğrulanır. SQL, ORM ve parametreli sorgularla çalıştırılır |
| Kaba kuvvet (brute force) | Doğrulama kodunda 5 deneme sınırı. Girişte **hesap başına 5 hatalı denemede 15 dk kilit**. Kod gönderiminde 60 sn bekleme ve saatlik 5 sınırı. **IP bazlı hız sınırı (S5)**: aşağıdaki tabloya bakınız |
| Parola politikası | En az 10, en fazla 128 karakter (uzun parola cümlesi desteklenir; üst sınır, argon2'ye aşırı uzun girdiyle yük bindirilmesini önler). Öğrenci numarasını içeremez. Argon2id ile özetlenir |
| CORS | Yalnızca tanımlı frontend adresleri |
| Gizli bilgiler | `.env` dosyalarında tutulur ve **Git'e eklenmez**. Depoda yalnızca `.env.example` bulunur |
| Veritabanı | Docker portu yalnızca `127.0.0.1`'e açık |
| Üretim | HTTPS zorunlu (kamera erişimi de bunu gerektirir). API dokümantasyon sayfası kapalı |
| İşlem kaydı | Rezervasyon, teslimat, iptal, no-show düzeltme, başvuru kararı, limit değişikliği ve CSV içe aktarma `audit_logs` tablosuna yazılır. Kayıtlar uygulama içinden değiştirilemez |
| Güvenlik başlıkları (S5) | Tüm yanıtlarda `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`; API yanıtlarında `Cache-Control: no-store` (kişisel veri önbelleğe alınmaz) |
| CSV formül enjeksiyonu (S5) | Rapor CSV'sinde `=`, `+`, `-`, `@` ile başlayan metinler (ör. yemekhane adı) başına `'` eklenerek etkisizleştirilir |

**IP bazlı hız sınırı (S5).** Kayan pencere; aşılırsa `429 rate_limited` + `Retry-After` başlığı ve Türkçe mesaj ("… saniye sonra tekrar deneyin").

| Kova | Uç noktalar | Sınır (IP başına) |
|---|---|---|
| `auth_login` | `POST /auth/login` | 20 / 5 dk |
| `auth_register` | `POST /auth/register` | 10 / 15 dk |
| `auth_verify` | `POST /auth/verify-email`, `POST /auth/password-reset/confirm` | 20 / 15 dk |
| `auth_reset_request` | `POST /auth/password-reset/request` | 10 / 15 dk |
| `reservation_create` | `POST /reservations` | 30 / 1 dk |
| `support_claim` | `POST /support/claims` | 20 / 1 dk |
| `delivery_verify` | `POST /staff/deliveries/verify` | 120 / 1 dk (yoğun servis) |
| `auth_refresh` (S6) | `POST /auth/refresh` | 600 / 1 dk — her sayfa açılışı bir refresh yapar ve kampüs ağı IP paylaştırır; yalnızca yük amaçlı kötüye kullanıma karşı |
| `admin_reports` (S6) | `GET /admin/reports`, `GET /admin/reports.csv` | 30 / 1 dk (ağır sorgular) |

- Sayaçlar uygulama sürecinin belleğindedir; ek altyapı (Redis vb.) eklenmedi. **Sınırlılık:** birden fazla süreç/sunucu çalışırsa her biri ayrı sayar; üretimde ters vekil sunucuda (ör. Nginx `limit_req`) da sınır uygulanmalıdır.
- `X-Forwarded-For` başlığına **varsayılan olarak güvenilmez** (doğrudan erişimde sahtelenebilir). Uygulama güvenilir bir ters vekil arkasındaysa `TRUST_PROXY_HEADERS=true` yapılır.
- Engelleme dönemi başladığında **bir kez** `RATE_LIMITED` işlem kaydı yazılır (IP ve kova); kayıtlar sel gibi büyümez.

**Şüpheli işlem kayıtları (S5).** Yönetici "İşlem geçmişi"nde *Yalnızca şüpheli işlemler* filtresiyle şunları görür: `RATE_LIMITED`, `LOGIN_LOCKED`, `REFRESH_TOKEN_REUSE`, `SUSPICIOUS_QR_SCANNING` (görevli 5 dk'da 30 hatalı okutma sınırına ulaştığında, pencere başına bir kez), `RESTRICTION_APPLIED`.

**S6 güvenlik denetimi (OWASP API Top 10 odaklı; ayrıntı: [test-raporu.md §4](test-raporu.md)):**

| Bulgu | Düzeltme |
|---|---|
| Beklenmeyen hatalar ve bilinmeyen adresler standart biçim dışında yanıt veriyordu | 404/405/500 de `{detail, code}` biçiminde ve Türkçe; 500 yanıtı iç bilgi (SQL, yığın) içermez, ayrıntı yalnızca sunucu loguna yazılır |
| Herkese açık `/health/db` PostgreSQL sürümünü veriyordu | Sürüm ve saat dilimi yalnızca `DEBUG=true` iken |
| Kullanıcı aramasında `%`/`_` joker karakter olarak yorumlanıyordu | Düz metin olarak aranıyor (`ESCAPE`) |
| Üretimde hız sınırı kapatılabiliyor, CORS'a HTTPS olmayan adres yazılabiliyordu | Üretim korumalarına eklendi (uygulama açılmaz) |
| Refresh ve rapor uçlarında hız sınırı yoktu | Eklendi; refresh için ilk denenen 60/dk sınırının **normal kullanımda oturumları düşürdüğü** görsel testte bulundu ve 600/dk yapıldı |
| Yetki kontrolü uç nokta bazında elle test ediliyordu | **Otomatik yetki matrisi:** 64 uç nokta OpenAPI'den okunur; oturumsuz/geçersiz token 401, yetkisiz rol 403 (110 test). Sınıflandırılmamış yeni uç nokta testi kırar |

**Mevcut güvenlik önlemlerinin S5 gözden geçirmesi:** Rezervasyon (öğrenci satırı kilidi + günlük/aktif limit + no-show kısıtlaması + IP sınırı), QR (tek kullanım, HMAC, görevli başına hatalı okutma sınırı + şüpheli kayıt + IP sınırı), kimlik (hesap kilidi + kod deneme sınırı + IP sınırı) katmanlı hâle getirildi. Yeni yönetici uçlarının tamamı yönetici rolü ister (pytest ve Postman ile 403 doğrulandı). `npm install` sonrası `npm audit`: 0 açık. Kalan riskler §23.8'de.

### 10.4. KVKK ve Kişisel Verilerin Korunması

- **En az veri ilkesi:** Öğrenci için yalnızca numara, ad-soyad ve üniversite e-postası tutulur. T.C. kimlik numarası, adres veya gelir bilgisi **istenmez**.
- **Amaçla sınırlılık:** Veriler yalnızca doğrulama, rezervasyon ve teslimat amacıyla işlenir.
- **Erişim kısıtı:** Öğrenci numarası başka kullanıcılara gösterilmez. Askıda Öğün hak sahipliği yalnızca yöneticiye görünür. İstatistikler anonim ve toplam düzeyindedir.
- **Geliştirme verisi:** Gerçek öğrenci verisi geliştirme ortamına **alınmaz**. Örnek veri sahtedir.
- **Aydınlatma metni:** Kayıt ekranında KVKK aydınlatma metni gösterilecektir. Metin, üniversitenin hukuk birimince onaylanmalıdır.
- **Saklama süresi:** Askıda Öğün başvuru gerekçeleri, karar verildikten sonra belirli bir süre sonunda anonimleştirilir. Süre üniversiteyle kararlaştırılacaktır. ⚠️ **GEÇİCİ VARSAYIM (ekip kararı, 07.12.2026):** 1 yıl (`statement_retention_days` = 365; yönetici 30–1095 gün arasında değiştirebilir).
- **Otomatik anonimleştirme (S5):** Bakım işi her çalıştığında, kararı (`decided_at`) veya onay süresinin dolması (`expired_at`) saklama süresinden eski olan **reddedilmiş veya süresi dolmuş** başvuruların `statement` ve `decision_note` alanlarını siler ve `anonymized_at` doldurur. Bekleyen ve **halen geçerli** onaylara dokunulmaz. Durum, tarihler ve öğrenci bağlantısı korunduğu için **istatistikler değişmez** (testle doğrulandı). İşlem **idempotent**tir: `anonymized_at` dolu kayıtlar seçilmez, `FOR UPDATE SKIP LOCKED` ile iki eşzamanlı çalıştırma aynı kaydı işlemez. Her çalıştırma için içerik ve kimlik içermeyen **tek** işlem kaydı yazılır (`SUPPORT_APPLICATIONS_ANONYMIZED`: sayı ve süre). Yönetici ayrıntı ekranında "saklama süresi dolduğu için … tarihinde silindi (KVKK)" görür.
- **Başvuru gerekçelerine erişim:** Yalnızca **yönetici** rolündeki yetkili kullanıcılar erişebilir. Görevli ve öğrenci (başvuru sahibi dışında) erişemez. Gerekçe alanı isteğe bağlıdır. Belge, gelir bilgisi veya sağlık bilgisi gibi **gereksiz kişisel veri istenmez ve saklanmaz**.

---

## 11. İstatistik ve Raporlama

| Metrik | Hesaplama | Kırılım |
|---|---|---|
| Artan yemek sayısı | Σ `meal_listings.total_portions` | Tesis, gün/hafta/ay |
| Rezerve edilen porsiyon | Rezervasyon sayısı | Tesis, dönem |
| Teslim edilen porsiyon | `PICKED_UP` sayısı | Tesis, dönem |
| Teslim alınmayan | `EXPIRED` sayısı (mazeretli ve mazeretsiz ayrı) | Tesis, dönem |
| Teslimata dönüşme oranı | Teslim edilen ÷ rezerve edilen | Tesis, dönem |
| Kurtarma oranı | Teslim edilen ÷ artan | Tesis, dönem |
| **Önlenen tahmini gıda israfı (kg)** | Σ (teslim edilen porsiyon × `portion_weight_kg`) | Tesis, dönem |
| Öğrenci tasarrufu (TL) | Σ (normal fiyat − indirimli fiyat), teslim edilenler | Dönem |
| Dağıtılan askıda öğün | `USED` askıda öğün sayısı | Tesis, dönem, sponsor |
| Havuzdaki askıda öğün | `AVAILABLE` birim sayısı | Anlık |

- İstatistikler doğrudan işlem tablolarından, SQL `date_trunc('day' | 'week' | 'month')` ile hesaplanır. Ayrıca tutulan bir özet tablo yoktur, bu nedenle veri tutarsızlığı riski yoktur. Performans gerekirse ileride materialized view eklenebilir.
- **Önlenen israf bir tahmindir.** Her ilan, ağırlığın **ölçülmüş** mü (görevli girdi) yoksa **tahmini** mi (sistem ayarı, varsayılan 0,4 kg) olduğunu `portion_weight_measured` alanında saklar. Varsayılan değer sabit kodlanmamıştır; yönetici değiştirebilir.

### 11.1. Önlenen Gıda İsrafı Hesabı (S5, uygulandı)

```
önlenen israf (kg) = Σ teslim edilen İNDİRİMLİ porsiyon × o ilanın porsiyon ağırlığı
  ölçülmüş kg  = yalnızca portion_weight_measured = true olan ilanlar   (gerçek tartım)
  tahmini kg   = portion_weight_measured = false olan ilanlar          (varsayılan ağırlık)
```

**Örnek (pytest ile doğrulanan senaryo):** Yemekhane A'da ağırlığı girilmemiş ilandan **100** porsiyon teslim edildi, varsayılan ağırlık **0,4 kg** → **40 kg tahmini**. Yemekhane B'de görevlinin 0,5 kg olarak tarttığı ilandan 4 porsiyon teslim edildi → **2 kg ölçülmüş**. Rapor: toplam 42 kg = **2 kg ölçülmüş + 40 kg tahmini**. Aynı dönemde 3 teslim alınmayan rezervasyon ve 1 askıda öğün **kg hesabına girmez**.

| Kural | Gerekçe |
|---|---|
| Yalnızca **teslim edilen** porsiyon | Teslim alınmayan (no-show) yemek kurtarılmamıştır |
| **Askıda öğün dahil değil** | Askıda öğün günün normal menüsünden verilir; israftan kurtarılan yemek değildir. Dahil edilseydi etki şişirilmiş olurdu |
| Ölçülmüş ve tahmini **ayrı** alanlar | Gerçek tartım verisi ile varsayıma dayalı değer karıştırılmaz |
| Her ilan kendi ağırlığını saklar | Varsayılan ağırlık sonradan değişse bile geçmiş raporlar değişmez |
| Etiketleme | API `kg_measured`, `kg_estimated`, `kg_total`, `portions_measured`, `portions_estimated`, `is_estimate` ve `method` (açıklama metni) döner. Yönetici ekranı, CSV ve PDF'te "Tahmini (kg) – gerçek tartım değildir" ifadesi açıkça yazılır |

### 11.2. Rapor ve Çıktılar (S5)

- `GET /admin/reports?from=&to=&cafeteria_id=&granularity=day|week|month`: Türkiye günü sınırlarıyla dönem; gün/hafta (ISO, Pazartesi)/ay serisi (boş dönemler 0 ile doldurulur); yemekhane karşılaştırması (sunulan, indirimli teslim, kurtarma oranı, ölçülmüş/tahmini kg, askıda öğün); indirimli (sunulan, rezervasyon, teslim, no-show, mazeretli, iptal, kurtarma ve teslim oranı, öğrenci tasarrufu, farklı öğrenci); Askıda Öğün (dağıtılan, desteklenen öğrenci, başvurular); bağış (adet, öğün, TL). En fazla 366 gün; günlük gruplama en fazla 92 gün.
- **CSV** (`GET /admin/reports.csv`): Türkçe Excel uyumlu (UTF-8 BOM, `;` ayırıcı, ondalık virgül); kişisel veri içermez; indirme işlem kaydına yazılır.
- **PDF:** Sunucuda PDF kütüphanesi **eklenmedi** (ekip ilkesi: gereksiz teknoloji eklememek; Türkçe yazı tipi gömme ihtiyacı). Rapor sayfası yazdırmaya uygun tasarlandı (menü/filtre/düğmeler gizlenir, rapor başlığı eklenir); "Yazdır / PDF" düğmesi tarayıcının **PDF olarak kaydet** özelliğini kullanır. Grafikler ve Türkçe karakterler korunur (Edge ile üretilen PDF'te doğrulandı).
- **Grafikler (Recharts):** teslim edilen porsiyon (indirimli + askıda öğün, yığılmış), önlenen israf (ölçülmüş + tahmini, yığılmış), yemekhane karşılaştırması (yatay). Tasarım `dataviz` Skill'inin yöntemiyle yapıldı (bkz. §24): tek eksen, ince işaretler, sabit seri renkleri (filtre rengi değiştirmez), **doğrulayıcı betikle denetlenen** renk çiftleri (renk körlüğü ayrımı ve normal görüş eşiği geçti), her grafikte lejant + "Tablo" görünümü (değer hiçbir zaman yalnızca renge veya ipucuna bağlı değildir), mobilde taşma yok. Grafik kütüphanesi yalnızca Raporlar sekmesi açıldığında yüklenir.
- Sosyal etki göstergeleri (v1.0 §22) bu metriklerden türetilir: kurtarılan porsiyon, önlenen israf (kg), öğrenci tasarrufu, desteklenen öğrenci sayısı.

---

## 12. Temel Kullanım Senaryoları

**Senaryo 1 – Kayıt ve doğrulama**
Ayşe (sahte örnek öğrenci) öğrenci numarasıyla kayıt olur. Sistem numarayı listede bulur ve listedeki `@ogr.deu.edu.tr` adresine kod gönderir. Ayşe kodu girer, hesabı aktifleşir ve giriş yapar.

**Senaryo 2 – Kapanış öncesi ilan**
Saat 18:30'da görevli Mehmet "Kuru fasulye + pilav, 25 porsiyon, normal fiyat 100 TL, teslim 19:00–19:45" ilanını açar. Sistem indirimli fiyatı 40 TL olarak hesaplar ve ilan öğrencilere görünür.

**Senaryo 3 – Rezervasyon ve teslim**
Ayşe ilanı görür ve rezerve eder. Kalan porsiyon 24'e düşer. Ekranında QR kod ve 15:00'dan geriye sayan süre çıkar. 10 dakika sonra yemekhaneye gelir. Mehmet QR'ı okutur, ekranda "Teslim edilebilir: Kuru fasulye + pilav" yazar ve teslim tamamlanır.

**Senaryo 4 – No-show**
Can rezervasyon yapar ama gelmez. 15 dakika sonra rezervasyon `EXPIRED` olur ve porsiyon ilana döner. Bu, Can'ın son 30 gündeki 3. mazeretsiz no-show'udur. Sistem Can'a 7 günlük rezervasyon kısıtlaması uygular.

**Senaryo 5 – No-show düzeltme**
Can, yemekhanenin erken kapandığını bildirir. Yönetici durumu doğrular, kaydı "mazeretli" olarak işaretler ve kısıtlamayı kaldırır. Her iki işlem de gerekçesiyle kayda geçer.

**Senaryo 6 – Askıda Öğün**
Yönetici "X Derneği – 50 öğün" bağışını girer. Zeynep Askıda Öğün başvurusu yapar ve yönetici dönem sonuna kadar geçerli olacak şekilde onaylar. Zeynep öğle servisinde "Askıda öğün kullan" der ve QR alır. Görevli QR'ı okutur ve öğün ücretsiz teslim edilir. Havuz 49'a düşer.

**Senaryo 7 – Tekrar kullanım girişimi**
Ayşe aynı QR'ın ekran görüntüsünü bir arkadaşına verir. Arkadaşı QR'ı okutur ve sistem "Bu QR kod daha önce kullanıldı" diyerek reddeder.

**Senaryo 8 – Raporlama**
Yönetici aylık raporda tesis bazında artan, rezerve edilen ve teslim edilen porsiyonları, no-show oranını, önlenen yaklaşık israfı (kg) ve dağıtılan askıda öğün sayısını görür.

---

## 13. Kullanılan Teknolojiler

| Katman | Teknoloji | Sürüm (S0'da kurulan) | Kullanım amacı |
|---|---|---|---|
| Backend dili | Python | 3.14.0 | Ana programlama dili |
| Web çatısı | FastAPI | 0.165 | REST API, otomatik OpenAPI dokümantasyonu |
| ASGI sunucu | Uvicorn | 0.55 | FastAPI'yi çalıştırma |
| ORM | SQLAlchemy (**senkron**) | 2.1 | Veritabanı modelleri ve sorgular |
| PostgreSQL sürücüsü | psycopg | 3.3 | SQLAlchemy ↔ PostgreSQL bağlantısı |
| Migration | Alembic | 1.20 | Şema sürümleme |
| Doğrulama / ayarlar | Pydantic v2, pydantic-settings | 2.14 / 2.16 | İstek doğrulama, `.env` okuma |
| Kimlik doğrulama | PyJWT, pwdlib[argon2] | 2.15 / 0.4 | JWT, parola özetleme |
| Zamanlanmış işler | APScheduler | 3.11 | 15 dk süre aşımı, kısıtlamalar |
| Dosya yükleme | python-multipart | 0.0.34 | CSV içe aktarma |
| Frontend | React | 19.3 | Kullanıcı arayüzü (JavaScript) |
| Derleme aracı | Vite | 8.4 | Geliştirme sunucusu, derleme |
| Stil | Tailwind CSS | 4.3 | Arayüz tasarımı |
| Yönlendirme | React Router | 7.18 | Sayfa ve rol bazlı rotalar |
| HTTP istemcisi | axios | 1.22 | API çağrıları |
| QR | qrcode.react, html5-qrcode | 4.2 / 2.3.9 | QR gösterme (SVG) ve kamera ile okuma. Okuma kodu yalnızca görevli teslimat sekmesinde yüklenir (ayrı paket) |
| Grafik | Recharts | 3.11 | Yönetici raporları (yalnızca Raporlar sekmesinde yüklenir; S5) |
| Tarayıcı testi (geliştirme aracı) | playwright-core + Microsoft Edge (headless) | — | Görsel kabul/regresyon testleri (S2–S6). **Projeye bağımlılık olarak eklenmedi**; betikler geçici klasörde tutuldu (B11) |
| Veritabanı | PostgreSQL (Docker) | 16.16 | Ana veritabanı |
| Konteyner | Docker / Docker Compose | 29.10 | Veritabanı ortamı |
| Backend testleri | pytest, httpx | 9.2 / 0.29 | Birim ve entegrasyon testleri |
| API testleri | Postman | — | Koleksiyon: `postman/` |
| Kod kalitesi | ruff (Python), oxlint (JS) | 0.17 / 1.97 | Lint ve biçimlendirme |
| Versiyon kontrolü | Git + GitHub | 2.54 | Kaynak kod yönetimi |
| Proje yönetimi | Jira | — | Sprint ve görev takibi |

> **Not:** Python 3.12 önerilmişti. Ancak bilgisayarda Python 3.14 kurulu ve tüm bağımlılıklar 3.14 ile sorunsuz kuruldu ve test edildi. Bu yüzden 3.14 kullanılmaktadır. Kodun en az 3.12 uyumlu olması hedeflenir (`requires-python >= 3.12`). Vite şablonu ESLint yerine **oxlint** ile geldiğinden, ek bağımlılık getirmemek için oxlint korunmuştur.

---

## 14. Sistem Mimarisi

### 14.1. Genel Görünüm

```mermaid
flowchart LR
    subgraph İstemci["Tarayıcı (mobil uyumlu)"]
        S[Öğrenci arayüzü]
        G[Yemekhane paneli<br/>QR okuyucu]
        Y[Yönetim paneli]
    end
    subgraph Sunucu["Backend – FastAPI"]
        R[API katmanı<br/>api/v1]
        SV[Servis katmanı<br/>iş kuralları]
        M[SQLAlchemy modelleri]
        J[APScheduler işleri]
    end
    DB[(PostgreSQL 16<br/>Docker)]
    E[E-posta<br/>konsol / SMTP]

    S & G & Y -- "HTTPS / JSON<br/>JWT" --> R
    R --> SV --> M --> DB
    J --> SV
    SV --> E
```

### 14.2. Katmanlar ve Sorumluluklar

| Katman | Klasör | Sorumluluk | Kural |
|---|---|---|---|
| API | `backend/app/api/v1/` | URL, HTTP kodu, girdi/çıktı şeması, yetki bağımlılıkları | İş kuralı içermez |
| Şemalar | `backend/app/schemas/` | Pydantic istek ve yanıt modelleri | Veritabanı modeli dışarı sızdırılmaz |
| Servis | `backend/app/services/` | İş kuralları, transaction sınırları, audit log | Tek yerde, test edilebilir |
| Model | `backend/app/models/` | SQLAlchemy tabloları ve kısıtlar | Kısıtlar veritabanında da uygulanır |
| İşler | `backend/app/jobs/` | Süre aşımı, kısıtlama | İdempotent |
| Çekirdek | `backend/app/core/` | Ayarlar, DB oturumu, güvenlik araçları | — |

### 14.3. Klasör Yapısı

```
YemekDayanisma/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI uygulaması, CORS, router'lar
│   │   ├── deps.py              # ortak bağımlılıklar (DB oturumu; S1: aktif kullanıcı, rol)
│   │   ├── core/                # config.py, database.py (S1: security.py, scheduler.py; S5: ratelimit.py)
│   │   ├── models/              # SQLAlchemy modelleri (base.py: isimlendirme kuralları)
│   │   ├── schemas/             # Pydantic şemaları
│   │   ├── api/v1/              # health.py (S1+: auth, listings, reservations, qr, ...)
│   │   ├── services/            # iş kuralları (S5: abuse.py no-show/kısıtlama, reports.py rapor + CSV)
│   │   └── jobs/                # APScheduler işleri
│   ├── alembic/ + alembic.ini   # migration'lar (bağlantı adresi .env'den okunur)
│   ├── tests/                   # pytest
│   ├── scripts/                 # (S1) seed.py, sample_students.csv – SAHTE veri
│   ├── requirements.txt / requirements-dev.txt / pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/                 # axios istemcisi + uç nokta fonksiyonları
│   │   ├── components/          # ortak bileşenler
│   │   ├── pages/               # HomePage, NotFoundPage; auth/ student/ staff/ admin/
│   │   ├── context/             # (S1) AuthContext
│   │   ├── routes/              # (S1) rol korumalı rotalar
│   │   └── utils/
│   ├── vite.config.js           # Tailwind eklentisi, /api proxy
│   └── .env.example
├── postman/                     # koleksiyon + ortam dosyası
├── docs/
│   ├── PROJECT_DOCUMENTATION.md # bu doküman
│   ├── jira-import.csv          # Jira'ya içe aktarılacak görevler
│   ├── ai-development-log.md    # gerçek MCP/Skill/YZ kullanım kaydı
│   └── source/                  # orijinal v1.0 PDF (değiştirilmez)
├── docker-compose.yml           # PostgreSQL 16
├── .env.example                 # Docker için
└── README.md                    # kurulum ve çalıştırma
```

### 14.4. Arayüz (UI/UX) İlkeleri

- **Mobil öncelikli:** Öğrenci ve görevli ekranları telefonda kullanılacağı için 360 px genişlikten itibaren tasarlanır.
- **Az adım:** Rezervasyon en fazla 2 dokunuş, teslimat tek okutma ile tamamlanır.
- **Açık durum bilgisi:** Kalan porsiyon, geri sayım ve QR sonucu (yeşil/kırmızı ve neden) her zaman görünür.
- **Türkçe ve sade dil:** Hata mesajları ne olduğunu ve ne yapılması gerektiğini söyler.
- **Erişilebilirlik:** Yeterli renk kontrastı. Durum yalnızca renkle değil, metinle de belirtilir.

---

## 15. Veritabanı Tasarımı

PostgreSQL 16 ve SQLAlchemy 2 (senkron) kullanılır. Ortak kurallar:
- Birincil anahtarlar UUID'dir (`gen_random_uuid()`). Sıralı kimlik tahmin edilerek başka kayıtlara erişilmesi zorlaşır.
- Para alanları `NUMERIC(10,2)`, zaman alanları `TIMESTAMPTZ` (UTC) türündedir.
- Kısıt adları sabit bir isimlendirme kuralıyla üretilir (`app/models/base.py`).
- Durum alanları **VARCHAR + CHECK kısıtı** olarak tanımlanır (SQLAlchemy `Enum(native_enum=False)`). *(S1'de değiştirildi: PostgreSQL yerel `ENUM` tipine yeni değer eklemek `ALTER TYPE` gerektirir ve geri alınması zordur. CHECK kısıtı aynı veri bütünlüğünü sağlar ve normal migration ile değiştirilebilir.)*

### 15.1. ER Diyagramı

```mermaid
erDiagram
    student_registry ||--o| users : "öğrenci hesabı"
    users ||--o{ email_verifications : ""
    users ||--o{ refresh_tokens : ""
    users ||--o{ staff_assignments : "görevli"
    cafeterias ||--o{ staff_assignments : ""
    cafeterias ||--o{ meal_listings : ""
    users ||--o{ meal_listings : "oluşturan görevli"
    meal_listings ||--o{ reservations : ""
    users ||--o{ reservations : "öğrenci"
    reservations ||--o| qr_tokens : ""
    sponsors ||--o{ suspended_meal_donations : ""
    suspended_meal_donations ||--o{ suspended_meals : "N birim"
    suspended_meals ||--o{ suspended_meal_claims : ""
    users ||--o{ suspended_meal_claims : "öğrenci"
    cafeterias ||--o{ suspended_meal_claims : ""
    suspended_meal_claims ||--o| qr_tokens : ""
    users ||--o{ support_applications : "başvuran"
    users ||--o{ user_restrictions : ""
    users ||--o{ audit_logs : "işlemi yapan"
    users |o--o| sponsors : "gelecek: sponsor paneli"
```

### 15.2. Tablolar

✅ = veritabanında oluşturuldu (migration'ı yazıldı ve test edildi). İşaretsiz tablolar ilgili sprintte oluşturulacak.

**Kimlik ve erişim**

| Tablo | Alanlar | Kısıtlar / notlar |
|---|---|---|
| `student_registry` ✅ | id, student_no, full_name, university_email, is_active, imported_at, updated_at | `student_no` UNIQUE, `university_email` UNIQUE. CSV'den beslenir |
| `users` ✅ | id, role (`student`/`staff`/`admin`/`sponsor`*), status (`ACTIVE`/`SUSPENDED`/`DISABLED`), email, full_name, registry_id → student_registry, password_hash, email_verified_at, failed_login_attempts, locked_until, last_login_at, **token_version** (S2), created_at, updated_at | `email` UNIQUE, `registry_id` UNIQUE. CHECK `identity_by_role`: öğrencide registry_id dolu, email ve full_name **boş** (ad ve e-posta yalnızca `student_registry`'de tutulur, kişisel veri tekrarlanmaz); diğer rollerde tersi. Öğrenci satırı **yalnızca e-posta doğrulandıktan sonra** oluşturulur. *`sponsor` ilk sürümde kullanılmaz |
| `email_verifications` ✅ | id, registry_id → student_registry, **user_id → users** (S2), purpose (`REGISTER`/`PASSWORD_RESET`), code_hash (HMAC), expires_at, attempts, consumed_at, created_at | CHECK `exactly_one_subject`: kayıt kodu öğrenci listesine, parola sıfırlama kodu hesaba bağlıdır. INDEX (registry_id, created_at), (user_id, created_at) |
| `refresh_tokens` ✅ | id, user_id → users, token_hash, expires_at, revoked_at, revoked_reason (`ROTATED`/`LOGOUT`/`REUSE_DETECTED`/`PASSWORD_RESET`), created_at | `token_hash` UNIQUE. INDEX (user_id) |

**Yemekhane ve dinamik rezervasyon**

| Tablo | Alanlar | Kısıtlar / notlar |
|---|---|---|
| `cafeterias` ✅ | id, name, location, is_active, created_at, updated_at | `name` UNIQUE (büyük/küçük harf duyarsız kontrol). Silinmez, pasifleştirilir |
| `cafeteria_service_windows` ✅ (S4) | id, cafeteria_id → cafeterias, label, start_time, end_time (TR saati, `TIME`) | CHECK end_time > start_time; çakışma ve en fazla 6 aralık kuralı serviste |
| `staff_assignments` ✅ | user_id → users, cafeteria_id → cafeterias, created_at | PK (user_id, cafeteria_id). Yalnızca `staff` rolü atanabilir |
| `meal_listings` ✅ | id, cafeteria_id, created_by → users, name, description, allergens, normal_price, discount_rate (ilan anındaki ayar), discounted_price (backend hesaplar), total_portions, remaining_portions, portion_weight_kg, **portion_weight_measured**, pickup_start, pickup_end, status (`ACTIVE`/`SOLD_OUT`/`CLOSED`), closed_at, created_at, updated_at | CHECK `0 <= remaining <= total`, `0 < total <= 2000`, `normal_price > 0`, `0 <= discounted_price <= normal_price`, `pickup_end > pickup_start`. INDEX (cafeteria_id, status), (status, pickup_end) |
| `reservations` ✅ | id, listing_id → meal_listings, student_id → users, status (`RESERVED`/`PICKED_UP`/`CANCELLED`/`EXPIRED`), normal_price_snapshot, price_snapshot, reserved_at, expires_at, picked_up_at, picked_up_by → users, cancelled_at, cancel_reason (`STUDENT`/`STAFF`/`ADMIN`/`LISTING_CLOSED`), **no_show_excused, excused_by → users, excused_at, excuse_note** (S5), created_at, updated_at | CHECK: iptal durumu ⇔ cancel_reason ve cancelled_at dolu; PICKED_UP ⇒ picked_up_at dolu; expires_at > reserved_at; `excuse_only_expired`: mazeret yalnızca EXPIRED kayıtta ve excused_at dolu. INDEX (status, expires_at), (student_id, reserved_at), (listing_id, status). Tek aktif rezervasyon kısmi index ile değil öğrenci satırı kilidiyle (bkz. §8.3) |

**QR (iki modül için ortak)**

| Tablo | Alanlar | Kısıtlar / notlar |
|---|---|---|
| `qr_tokens` ✅ | id, kind (`RESERVATION`/`SUSPENDED_MEAL`), reservation_id → reservations, **claim_id → suspended_meal_claims (S4)**, cafeteria_id → cafeterias, nonce, token_hash, manual_code_hash, expires_at, used_at, used_by → users, revoked_at, created_at | `token_hash`, `reservation_id`, `claim_id` UNIQUE; kısmi UNIQUE (manual_code_hash) WHERE used_at IS NULL AND revoked_at IS NULL. CHECK `subject_by_kind`: RESERVATION ⇒ yalnızca reservation_id, SUSPENDED_MEAL ⇒ yalnızca claim_id; used_at ⇒ used_by |

**Askıda Öğün**

| Tablo | Alanlar | Kısıtlar / notlar |
|---|---|---|
| `sponsors` ✅ | id, name, type (`INDIVIDUAL`/`CORPORATE`), is_anonymous, contact_note, user_id → users (NULL; gelecekteki sponsor paneli), created_at, updated_at | — |
| `suspended_meal_donations` ✅ | id, sponsor_id → sponsors (NULL = anonim), meal_count, amount_tl, note, donated_on, recorded_by → users, created_at | CHECK 0 < meal_count ≤ 10000, amount_tl ≥ 0 |
| `suspended_meals` ✅ | id, donation_id → donations, status (`AVAILABLE`/`ALLOCATED`/`USED`), created_at, used_at | INDEX (status, created_at). Birim seçimi `FOR UPDATE SKIP LOCKED` |
| `support_applications` ✅ | id, student_id → users, status (`PENDING`/`APPROVED`/`REJECTED`/`EXPIRED`), statement (hassas, ≤1000), submitted_at, decided_by → users, decided_at, decision_note (öğrenciye gösterilir), valid_until (DATE), expired_at, **anonymized_at** (S5) | Kayıt silinmez; gerekçe ve karar notu saklama süresi sonunda NULL yapılır (§10.4). Kısmi UNIQUE (student_id) WHERE status IN ('PENDING','APPROVED'). CHECK: APPROVED ⇒ valid_until dolu; karar ⇒ decided_at dolu |
| `suspended_meal_claims` ✅ | id, suspended_meal_id → suspended_meals, student_id → users, cafeteria_id → cafeterias, status (`CLAIMED`/`USED`/`EXPIRED`/`CANCELLED`), claimed_at, expires_at, used_at, used_by → users, cancelled_at | Kısmi UNIQUE (suspended_meal_id) WHERE status IN ('CLAIMED','USED') — bir öğün iki kişiye verilemez. CHECK expires_at > claimed_at; USED ⇒ used_at |

**Suistimal, kayıt ve ayarlar**

| Tablo | Alanlar | Kısıtlar / notlar |
|---|---|---|
| `user_restrictions` ✅ (S5) | id, user_id → users, reason (`NO_SHOW_LIMIT`/`MANUAL`), starts_at, ends_at, no_show_count, created_by → users (NULL = sistem), note, lifted_by → users, lifted_at, lift_note, created_at | CHECK ends_at > starts_at; `lift_consistency` (lifted_at ⇔ lifted_by). INDEX (user_id, ends_at). Kayıt silinmez; yalnızca **indirimli** rezervasyonu kısıtlar |
| `audit_logs` ✅ | id (BIGINT identity), actor_id → users (NULL = sistem), action, entity_type, entity_id, details (JSONB), ip_address, created_at | Yalnızca ekleme yapılır. INDEX (entity_type, entity_id), INDEX (created_at) |
| `system_settings` ✅ | key (PK), value (JSONB), updated_by → users, updated_at | 10 varsayılan değer migration'larla eklenir (bkz. §10.1; S5: `statement_retention_days`). Her anahtarın tipi ve geçerli aralığı kodda tanımlıdır; geçersiz değer reddedilir |

> **S6:** Tüm tabloların güncel ve koddan üretilmiş ayrıntısı (sütun türleri, kısıtlar, indeksler, ER diyagramı): [`veritabani-semasi.md`](veritabani-semasi.md). S6 migration'ı (`0aac37d956c9`) rapor sorguları için iki indeks ekler: `reservations(status, picked_up_at)`, `suspended_meal_claims(status, used_at)`.

### 15.3. Migration Stratejisi

- Her şema değişikliği bir Alembic migration'ıdır. Veritabanına elle DDL uygulanmaz.
- Migration'lar `alembic revision --autogenerate` ile üretilir. Kısmi index ve CHECK gibi otomatik algılanamayan kısımlar **elle gözden geçirilir**.
- Her migration için `upgrade` ve `downgrade` test edilir.

---

## 16. API Tasarımı (Taslak)

Taban yol: `/api/v1`. Tüm yanıtlar JSON. Kimlik doğrulama `Authorization: Bearer <access_token>` başlığıyla yapılır.

**Hata yanıtı biçimi (S1):** Tüm hatalar `{"detail": "<Türkçe mesaj>", "code": "<makine kodu>"}` biçimindedir. Doğrulama hatalarında ek olarak `fields: [{"field", "error"}]` döner; gönderilen değer (ör. parola) yanıta **yansıtılmaz**. Örnek kodlar: `invalid_credentials`, `account_locked`, `invalid_code`, `too_many_attempts`, `invalid_session`, `refresh_race`, `forbidden`, `student_inactive`, `validation_error`; S5: `rate_limited` (429 + `Retry-After`), `reservation_restricted` (403), `not_a_no_show`, `already_excused`, `already_lifted`, `invalid_range`, `range_too_long`, `too_many_buckets`.

| Grup | Uç nokta | Rol | Sprint |
|---|---|---|---|
| Sağlık | `GET /health`, `GET /health/db` | Herkes | S0 ✅ |
| Kimlik | `POST /auth/register` (kodu yeniden göndermek için de kullanılır), `POST /auth/verify-email`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` | Herkes / giriş yapmış | S1 ✅ |
| Yönetici – öğrenci listesi | `POST /admin/registry/import?dry_run=&deactivate_missing=` (CSV, en fazla 5 MB, ya hep ya hiç) | Yönetici | S1 ✅ (yalnızca API; arayüz S4) |
| İlanlar | `GET /listings` (aktif), `GET /listings/{id}` | Öğrenci | S2 ✅ |
| Rezervasyon | `POST /reservations`, `GET /reservations/me` (aktif + geçmiş + günlük kullanım + sunucu saati + **no_show** durumu, S5), `POST /reservations/{id}/cancel` | Öğrenci | S2 ✅ |
| No-show durumu | `GET /me/no-show` (sayaç, eşik, pencere, sayılan anlar, sayımdan düşme tarihi, aktif kısıtlama) | Öğrenci | S5 ✅ |
| Rezervasyon QR | `GET /reservations/{id}/qr` (410: iptal / süresi dolmuş / teslim alınmış) | Öğrenci | S3 ✅ |
| Parola sıfırlama | `POST /auth/password-reset/request`, `POST /auth/password-reset/confirm` | Herkes | S2 ✅ |
| Görevli | `GET /staff/context`, `GET /staff/listings`, `POST /staff/listings`, `POST /staff/listings/{id}/add-portions`, `POST /staff/listings/{id}/close` | Görevli | S2 ✅ |
| Görevli – teslimat | `POST /staff/deliveries/verify` {cafeteria_id, code: QR içeriği veya kısa kod}, `GET /staff/deliveries?cafeteria_id=` (bugünün teslimatları, öğrenci kimliği olmadan) | Görevli | S3 ✅ |
| Yönetici – yemekhane ve ayarlar | `GET/POST /admin/cafeterias`, `PATCH /admin/cafeterias/{id}`, `GET /admin/staff-users`, `GET /admin/cafeterias/{id}/staff`, `PUT/DELETE /admin/cafeterias/{id}/staff/{user_id}`, `GET/PATCH /admin/settings` | Yönetici | S2 ✅ (yalnızca API; arayüz S4) |
| Askıda Öğün (öğrenci) | `GET /support/me`, `POST /support/applications`, `GET /support/cafeterias` (servis saatleri + şu an açık mı), `POST /support/claims`, `GET /support/claims/{id}/qr`, `POST /support/claims/{id}/cancel` | Öğrenci | S4 ✅ |
| Yönetici – Askıda Öğün | `GET /admin/support-applications?status=`, `GET /admin/support-applications/{id}` (gerekçe; görüntüleme kaydedilir), `POST …/{id}/approve` {valid_until?, note?}, `POST …/{id}/reject` {note?}, `GET/POST /admin/sponsors`, `PATCH /admin/sponsors/{id}`, `GET/POST /admin/donations`, `GET /admin/suspended-meals/pool` | Yönetici | S4 ✅ |
| Yönetici – yemekhane saatleri | `PUT /admin/cafeterias/{id}/service-windows` (toptan değiştirir) | Yönetici | S4 ✅ |
| Yönetici – kullanıcılar | `GET /admin/users?role=&q=`, `POST /admin/staff` {full_name, email, cafeteria_ids}, `PATCH /admin/staff/{id}`, `POST /admin/users/{id}/suspend` {reason}, `POST /admin/users/{id}/activate`, `GET /admin/users/{id}/audit-logs`, `GET /admin/audit-logs?action=&limit=&offset=` | Yönetici | S4 ✅ |
| Yönetici – no-show düzeltme, kısıtlamalar | `GET /admin/users/{id}/no-shows` (son 90 gün + kısıtlama geçmişi), `POST /admin/reservations/{id}/excuse` {note}, `POST /admin/restrictions/{id}/lift` {note} | Yönetici | S5 ✅ |
| İstatistik (S4 özeti) | `GET /admin/stats/overview`: bağış (adet, öğün, TL), havuz, başvurular, yemekhane bazlı ve aylık (son 6 ay, TR) dağıtım — **askıda öğün ve indirimli ayrı** | Yönetici | S4 ✅ |
| İstatistik (tam panel) | `GET /admin/reports?from=&to=&cafeteria_id=&granularity=`, `GET /admin/reports.csv` (bkz. §11.1–11.2); `GET /admin/audit-logs?suspicious=true` | Yönetici | S5 ✅ |

Ayrıntılı istek ve yanıt şemaları FastAPI'nin ürettiği OpenAPI belgesinde (`/docs`, yalnızca geliştirmede) ve Postman koleksiyonunda tutulur.

> **S6:** Tüm uç noktaların koddan üretilmiş güncel listesi (rol, sorgu parametreleri, gövde alanları, açıklama): [`api.md`](api.md); makinece okunabilir şema: [`openapi.json`](openapi.json). Başvuru, bağış, kullanıcı ve işlem geçmişi listeleri `limit`/`offset` ile sayfalanır.

---

## 17. Ekip Görev Dağılımı

> ⚠️ **VARSAYIM:** Ekip üyeleri ve sayısı **henüz kesinleşmemiştir**. Aşağıdaki dağılım **4 kişilik** bir ekip varsayımıyla hazırlanmıştır. İsimler kesinleştiğinde bu tablo güncellenecektir.
>
> **Gerçekleşen durum (S6):** S0–S6'daki kod, test ve dokümanlar, ekip kesinleşmeden proje sahibinin kararlarıyla ve yapay zekâ asistanı (Claude Code) kullanılarak hazırlandı (bkz. §25). Aşağıdaki tablo **planlanan** rol dağılımıdır; gerçek görev dağılımı ve kod incelemesi ekip kurulduğunda yapılmalıdır.

| Rol | Kişi | Ana sorumluluklar |
|---|---|---|
| Proje Lideri (Scrum Master) | *Belirlenecek* | Planlama, Jira, koordinasyon, dokümantasyon bütünlüğü, kod incelemesi onayı, risk yönetimi (bkz. §18) |
| Backend Geliştirici | *Belirlenecek* | FastAPI uç noktaları, servis katmanı, veritabanı modelleri ve migration'lar, zamanlanmış işler, güvenlik |
| Frontend Geliştirici | *Belirlenecek* | React sayfaları, Tailwind arayüzü, QR gösterme ve okuma, yönetim ve görevli panelleri, istatistik grafikleri |
| Test ve Dokümantasyon Sorumlusu | *Belirlenecek* | pytest ve Postman testleri, kabul kriterlerinin doğrulanması, hata kayıtları, kullanıcı ve teknik dokümantasyon |

**Çalışma kuralları:**
- Her görev bir Jira kaydına bağlıdır. Dal adı Jira kimliğini içerir (`feature/YDA-17-atomik-rezervasyon`).
- `main` dalına doğrudan commit yapılmaz. Her değişiklik pull request ve en az 1 inceleme ile birleştirilir.
- Bir görev ancak kabul kriterleri karşılandığında ve testleri geçtiğinde "Done" olur.

---

## 18. Proje Liderinin Sorumlulukları

> ⚠️ **VARSAYIM:** Proje lideri henüz belirlenmemiştir.

| Alan | Sorumluluk |
|---|---|
| Planlama | Sprint planlaması, görevlerin önceliklendirilmesi ve dağıtımı, sprint hedeflerinin belirlenmesi |
| Takip | Jira panosunun güncel tutulması, haftalık ilerleme kontrolü, engellerin kaldırılması |
| Toplantılar | Sprint planlama, kısa haftalık durum toplantıları, sprint değerlendirmesi ve retrospektif |
| Kalite | Pull request'lerin incelenmesi ve birleştirilmesi, "Done" tanımının uygulanması |
| Mimari bütünlük | Onaylanan teknoloji ve mimari kararlarının korunması, değişikliklerin belgelenmesi |
| Risk yönetimi | Risk listesinin güncel tutulması, kapsam kaymasının önlenmesi |
| Paydaş iletişimi | Danışman, yemekhane ve üniversite birimleriyle iletişim, CSV öğrenci listesi ve KVKK onay süreçleri |
| YZ kullanımı | Yapay zekâ araçlarıyla üretilen çıktıların ekip tarafından incelenmesini sağlamak, kullanım kaydının (`ai-development-log.md`) doğruluğu |
| Teslim | Dokümantasyonun son hali, demo ve sunumun hazırlanması |

---

## 19. Jira Sprint Planı

> ⚠️ **VARSAYIM:** Sprint süresi **2 hafta** (S0 hariç, 1 hafta) ve ekip **4 kişi** olarak varsayılmıştır. Başlangıç tarihi olarak S0'ın başladığı **07.12.2026** alınmıştır. Teslim tarihi **henüz belli değildir**. Kesinleştiğinde sprintler yeniden düzenlenecektir.
>
> Jira'ya bağlı bir MCP sunucusu olmadığından görevler Jira'ya doğrudan aktarılmamıştır. Aşağıdaki görevlerin tamamı `docs/jira-import.csv` dosyasındadır ve Jira'nın **CSV içe aktarma** özelliğiyle yüklenebilir. Sorumlu rol `Labels` sütunundadır.
>
> Roller: Proje Lideri (PL), Backend Geliştirici (BE), Frontend Geliştirici (FE), Test ve Dokümantasyon Sorumlusu (QA).

#### S0 — Gereksinim analizi, teknik mimari, veritabanı tasarımı

**Tarih (varsayım):** 07.12.2026 – 13.12.2026 (1 hafta) · **Sprint hedefi:** Dokümantasyon ve geliştirme ortamı hazır; backend ve frontend iskeleti çalışıyor. · **Toplam tahmin:** 27 saat

| ID | Görev | Sorumlu rol | Süre | Kabul kriterleri |
|---|---|---|---|---|
| YDA-1 | PDF dokümanını Markdown'a aktarma ve eksik bölümleri tamamlama | Proje Lideri | 10 sa | PDF'teki tüm gereksinimler korunmuş; istenen 21 başlık mevcut; değişiklikler Ek A'da listelenmiş. |
| YDA-2 | Git deposu, .gitignore ve .env.example hazırlığı | Proje Lideri | 2 sa | .env dosyaları Git'te izlenmiyor; .env.example dosyaları gizli bilgi içermiyor. |
| YDA-3 | Docker ile PostgreSQL 16 ortamı | Backend Geliştirici | 2 sa | docker compose up -d sonrası konteyner 'healthy'; port yalnızca 127.0.0.1'de açık. |
| YDA-4 | FastAPI iskeleti, ayarlar, DB bağlantısı ve Alembic kurulumu | Backend Geliştirici | 5 sa | /api/v1/health ve /api/v1/health/db 200 döner; alembic current veritabanına bağlanır; pytest geçer. |
| YDA-5 | React + Vite + Tailwind iskeleti ve backend sağlık kontrolü ekranı | Frontend Geliştirici | 4 sa | npm run build hatasız; geliştirme sunucusu açılıyor; ana sayfa backend durumunu gösteriyor. |
| YDA-6 | Postman koleksiyon iskeleti ve ortam dosyası | Test ve Dokümantasyon Sorumlusu | 2 sa | Sağlık kontrolü istekleri testleriyle birlikte koleksiyonda; ortam dosyasında gizli bilgi yok. |
| YDA-7 | Jira projesi, epic'ler ve sprintlerin oluşturulması (CSV içe aktarma) | Proje Lideri | 2 sa | Jira'da 7 sprint ve tüm görevler görünüyor; roller etiket olarak atanmış. |

#### S1 — Backend altyapısı + öğrenci kayıt ve doğrulama

**Tarih (varsayım):** 14.12.2026 – 27.12.2026 · **Sprint hedefi:** Yalnızca CSV listesinde bulunan ve e-postasını doğrulayan öğrenciler giriş yapabiliyor. · **Toplam tahmin:** 47 saat

| ID | Görev | Sorumlu rol | Süre | Kabul kriterleri |
|---|---|---|---|---|
| YDA-8 | Kullanıcı, öğrenci listesi, doğrulama kodu ve refresh token modelleri + ilk migration | Backend Geliştirici | 6 sa | alembic upgrade head boş veritabanında hatasız; downgrade geri alıyor; kısıtlar şemadaki gibi. |
| YDA-9 | Yönetici için öğrenci listesi CSV içe aktarma servisi | Backend Geliştirici | 6 sa | Geçerli satırlar eklenir/güncellenir; hatalı satırlar satır numarasıyla raporlanır; tekrar yükleme kopya oluşturmaz. |
| YDA-10 | Öğrenci kaydı: numara listede mi kontrolü + e-posta doğrulama kodu | Backend Geliştirici | 8 sa | Listede olmayan numara reddedilir; kod 10 dk geçerli, en fazla 5 deneme; doğrulanmayan hesap giriş yapamaz. |
| YDA-11 | Giriş, JWT access/refresh, çıkış ve rol bazlı yetki bağımlılıkları | Backend Geliştirici | 8 sa | Yanlış parola 401; pasif/doğrulanmamış hesap 403; refresh token iptal edilebiliyor; rol dışı uç noktaya 403. |
| YDA-12 | Örnek (sahte) öğrenci CSV'si ve seed betiği | Backend Geliştirici | 3 sa | Gerçek kişi verisi yok; seed ile 1 yönetici, 1 görevli, 1 yemekhane ve örnek öğrenciler oluşuyor. |
| YDA-13 | Kayıt, e-posta doğrulama ve giriş sayfaları + AuthContext + korumalı rotalar | Frontend Geliştirici | 10 sa | Akış uçtan uca çalışıyor; rol bazlı yönlendirme yapılıyor; hata mesajları Türkçe ve anlaşılır. |
| YDA-14 | Kimlik doğrulama için pytest ve Postman testleri | Test ve Dokümantasyon Sorumlusu | 6 sa | Başarılı ve başarısız tüm senaryolar test edilmiş; testler CI'da olmadan yerelde geçiyor. |

#### S2 — Dinamik yemek rezervasyonu

**Tarih (varsayım):** 28.12.2026 – 10.01.2027 · **Sprint hedefi:** Görevli ilan açıyor, öğrenci %60 indirimli ve 15 dk geçerli rezervasyon yapabiliyor. · **Toplam tahmin:** 47 saat

| ID | Görev | Sorumlu rol | Süre | Kabul kriterleri |
|---|---|---|---|---|
| YDA-15 | Yemekhane, görevli ataması, ilan ve rezervasyon modelleri + migration | Backend Geliştirici | 5 sa | CHECK (0 <= kalan <= toplam) ve öğrenci başına tek aktif rezervasyon kısmi unique index mevcut. |
| YDA-16 | Görevli ilan oluşturma (indirimli fiyat backend'de hesaplanır) | Backend Geliştirici | 5 sa | Görevli yalnızca atandığı yemekhanede ilan açabiliyor; fiyat = normal × (1 − 0,60), 2 ondalık. |
| YDA-17 | Atomik rezervasyon servisi (koşullu UPDATE) + günlük limit + aktif kısıtlama kontrolü | Backend Geliştirici | 10 sa | Aynı anda 50 istek ile 10 porsiyona tam 10 başarılı rezervasyon; 2. aktif rezervasyon ve günlük 3. rezervasyon reddedilir. |
| YDA-18 | Rezervasyon iptali ve APScheduler ile 15 dk süre aşımı işi | Backend Geliştirici | 6 sa | Süresi dolan rezervasyon 1 dk içinde EXPIRED olur ve porsiyon ilana geri döner; iş tekrar çalışınca çift iade olmaz. |
| YDA-19 | Öğrenci: ilan listesi, ilan detayı, rezervasyon ve geri sayım ekranı | Frontend Geliştirici | 10 sa | Kalan porsiyon ve indirimli fiyat görünüyor; geri sayım sunucudaki expires_at değerine göre. |
| YDA-20 | Görevli: ilan oluşturma formu | Frontend Geliştirici | 5 sa | Zorunlu alanlar doğrulanıyor; indirimli fiyat önizlemesi gösteriliyor. |
| YDA-21 | Eşzamanlılık ve süre aşımı testleri (pytest) + Postman | Test ve Dokümantasyon Sorumlusu | 6 sa | Fazla rezervasyon (overbooking) testi her çalıştırmada geçiyor. |

#### S3 — QR kod sistemi + yemekhane görevlisi paneli

**Tarih (varsayım):** 11.01.2027 – 24.01.2027 · **Sprint hedefi:** Teslimat tek kullanımlık QR ile yapılıyor; görevli günlük akışı panelden yönetiyor. · **Toplam tahmin:** 35 saat

| ID | Görev | Sorumlu rol | Süre | Kabul kriterleri |
|---|---|---|---|---|
| YDA-22 | QR token üretimi (token_urlsafe, SHA-256 özeti) ve qr_tokens tablosu | Backend Geliştirici | 5 sa | QR içinde kişisel veri yok; veritabanında yalnızca özet var; token tahmin edilemez (256 bit). |
| YDA-23 | QR doğrulama ve teslimat (atomik tek kullanım) | Backend Geliştirici | 8 sa | Geçerli QR 1 kez kabul edilir; tekrar, süresi dolmuş, geçersiz veya başka yemekhanenin QR'ı açık bir hata koduyla reddedilir. |
| YDA-24 | Öğrenci: QR kod gösterimi (qrcode.react) | Frontend Geliştirici | 3 sa | QR ve kalan süre görünüyor; süre bitince QR gizleniyor. |
| YDA-25 | Görevli: kamera ile QR okuma (html5-qrcode) + elle kod girişi | Frontend Geliştirici | 8 sa | Okutma sonucu net (başarılı/neden reddedildi); kamera yoksa elle giriş çalışıyor. |
| YDA-26 | Görevli: günlük ilan ve teslimat takip ekranı | Frontend Geliştirici | 6 sa | Rezerve, teslim edilen ve süresi dolan sayıları anlık güncelleniyor. |
| YDA-27 | QR güvenlik ve tekrar kullanım testleri | Test ve Dokümantasyon Sorumlusu | 5 sa | Aynı QR ile eşzamanlı 2 okutmada yalnızca 1 teslimat kaydı oluşuyor. |

#### S4 — Askıda Öğün + yönetici paneli

**Tarih (varsayım):** 25.01.2027 – 07.02.2027 · **Sprint hedefi:** Bağış havuzu, başvuru-onay süreci ve ücretsiz öğün teslimi çalışıyor. · **Toplam tahmin:** 53 saat

| ID | Görev | Sorumlu rol | Süre | Kabul kriterleri |
|---|---|---|---|---|
| YDA-28 | Sponsor, bağış, askıda öğün birimi ve başvuru modelleri + migration | Backend Geliştirici | 6 sa | Her bağış N adet askıda öğün birimi üretir; sponsor tablosunda ileride kullanılacak user_id alanı mevcut. |
| YDA-29 | Askıda Öğün başvurusu ve yönetici onay/ret (geçmiş korunur) | Backend Geliştirici | 8 sa | Başvuru ve kararlar silinmez; gerekçe yalnızca yöneticiye görünür; onaylı öğrenci hak kazanır. |
| YDA-30 | Askıda öğün talebi (FOR UPDATE SKIP LOCKED), QR ve teslimat | Backend Geliştirici | 8 sa | Günde en fazla 1; süresi dolan talep birimi havuza döner; kullanılmış öğün tekrar kullanılamaz. |
| YDA-31 | Yönetici API'leri: kullanıcı, yemekhane, görevli ataması, sponsor/bağış girişi | Backend Geliştirici | 8 sa | Tüm yönetici işlemleri audit_logs tablosuna yazılıyor. |
| YDA-32 | Öğrenci: Askıda Öğün başvurusu, durum ve talep ekranları | Frontend Geliştirici | 6 sa | Başvuru durumu (beklemede/onaylandı/reddedildi) açıkça görünüyor. |
| YDA-33 | Yönetici paneli: kullanıcı, yemekhane, başvuru ve bağış yönetimi | Frontend Geliştirici | 12 sa | Listeleme, filtreleme ve onay/ret işlemleri çalışıyor. |
| YDA-34 | Askıda Öğün uçtan uca testleri | Test ve Dokümantasyon Sorumlusu | 5 sa | Bağış → başvuru → onay → talep → QR → teslim akışı Postman ile otomatik doğrulanıyor. |

#### S5 — Suistimal önleme + istatistik ve raporlama

**Tarih (varsayım):** 08.02.2027 – 21.02.2027 · **Sprint hedefi:** No-show kısıtlaması otomatik, raporlar günlük/haftalık/aylık alınabiliyor. · **Toplam tahmin:** 37 saat

| ID | Görev | Sorumlu rol | Süre | Kabul kriterleri |
|---|---|---|---|---|
| YDA-35 | No-show sayacı, 30 gün/3 kez → 7 gün kısıtlama işi | Backend Geliştirici | 6 sa | Yalnızca mazeretsiz süre aşımları sayılıyor; kısıtlama otomatik başlıyor ve süresi bitince kalkıyor. |
| YDA-36 | Yönetici: no-show düzeltme (mazeretli sayma) ve kısıtlama kaldırma | Backend Geliştirici | 4 sa | Düzeltme gerekçesi ve yapan kişi kaydediliyor; sayaç ve kısıtlama yeniden hesaplanıyor. |
| YDA-37 | system_settings: limitlerin yönetici tarafından değiştirilmesi | Backend Geliştirici | 4 sa | Limit değişikliği yeniden başlatma olmadan geçerli oluyor ve audit log'a yazılıyor. |
| YDA-38 | İstatistik API'leri (tesis, dönem: gün/hafta/ay) | Backend Geliştirici | 8 sa | Artan, rezerve, teslim, no-show, önlenen israf (kg) ve askıda öğün sayıları seed verisiyle elle hesaplananla aynı. |
| YDA-39 | Yönetici: istatistik paneli (recharts) ve audit log görüntüleme | Frontend Geliştirici | 10 sa | Grafikler tesis ve dönem filtresine göre güncelleniyor. |
| YDA-40 | Suistimal kuralı ve istatistik doğruluk testleri | Test ve Dokümantasyon Sorumlusu | 5 sa | Kısıtlama sınır değerleri (2., 3., 4. no-show) test edilmiş. |

#### S6 — Test, güvenlik ve hata düzeltmeleri

**Tarih (varsayım):** 22.02.2027 – 07.03.2027 · **Sprint hedefi:** Tüm kabul kriterleri doğrulanmış, sürüm teslime hazır. · **Toplam tahmin:** 38 saat

| ID | Görev | Sorumlu rol | Süre | Kabul kriterleri |
|---|---|---|---|---|
| YDA-41 | Postman koleksiyonunun tamamlanması ve Newman ile tek komutla çalıştırılması | Test ve Dokümantasyon Sorumlusu | 6 sa | Tüm uç noktalar en az bir başarılı ve bir başarısız senaryoyla test edilmiş. |
| YDA-42 | Güvenlik gözden geçirmesi (OWASP API Top 10 kontrol listesi) | Backend Geliştirici | 6 sa | Yetki atlatma (IDOR), brute-force ve hassas veri sızıntısı kontrolleri belgelenmiş. |
| YDA-43 | Erişilebilirlik ve mobil uyumluluk düzeltmeleri | Frontend Geliştirici | 6 sa | Tüm öğrenci ekranları 360 px genişlikte kullanılabilir. |
| YDA-44 | Hata düzeltme ve regresyon testi | Proje Lideri | 10 sa | Açık kritik/yüksek öncelikli hata kalmadı. |
| YDA-45 | Dokümantasyonun son hali, MCP/Skills ve YZ kullanım raporu | Proje Lideri | 6 sa | Yalnızca gerçekten kullanılan araçlar ai-development-log.md kayıtlarına dayanarak listelenmiş. |
| YDA-46 | Demo hazırlığı ve sunum | Proje Lideri | 4 sa | Uçtan uca demo senaryosu (bkz. §12) prova edilmiş. |

**Toplam:** 46 görev, yaklaşık 284 saat geliştirme eforu (toplantı ve öğrenme süresi hariç).

**"Done" tanımı (tüm görevler için):** Kod incelenmiş ve `main`'e birleştirilmiş, ilgili pytest ve Postman testleri geçiyor, lint temiz, kabul kriterleri test sorumlusu tarafından doğrulanmış, gerekiyorsa doküman güncellenmiş.

### 19.1. Sprint Durumu

> Ekip henüz kesinleşmediği için kod incelemesi (pull request) adımı uygulanamamaktadır. Aşağıdaki "Tamamlandı" ifadesi, **testlerin ve kabul kriterlerinin doğrulandığı**, ancak bir ekip üyesi tarafından **kod incelemesinin henüz yapılmadığı** anlamına gelir.

| Görev | Durum | Not |
|---|---|---|
| YDA-1 … YDA-6 (S0) | ✅ Tamamlandı | |
| YDA-7 Jira içe aktarma | ⏳ Ekipte | CSV hazır; Jira'ya yükleme ekip tarafından yapılacak |
| YDA-8 Modeller + migration | ✅ Tamamlandı | 2 migration (upgrade/downgrade test edildi), `alembic check` temiz |
| YDA-9 CSV içe aktarma | ✅ Tamamlandı | Yalnızca API; yönetici arayüzü S4'te (YDA-33) |
| YDA-10 Kayıt + e-posta kodu | ✅ Tamamlandı | Parola doğrulama adımında belirlenir (bkz. §6.3) |
| YDA-11 Giriş, JWT, rol yetkisi | ✅ Tamamlandı | |
| YDA-12 Sahte veri + seed | ✅ Tamamlandı | 20 sahte öğrenci, 1 yönetici, 1 görevli. Yemekhane tablosu S2'de geleceği için seed'de yemekhane **yok** |
| YDA-13 Kayıt/giriş arayüzü | ✅ Tamamlandı | Build ve lint temiz, HTTP düzeyinde test edildi. **Tarayıcıda görsel olarak test edilmedi** (bkz. §23.4) |
| YDA-14 Kimlik testleri | ✅ Tamamlandı | pytest 66/66, Postman 31/31 |
| YDA-15 Yemekhane/ilan/rezervasyon modelleri | ✅ Tamamlandı | Kısmi unique index yerine öğrenci satırı kilidi (bkz. §8.3) |
| YDA-16 İlan oluşturma | ✅ Tamamlandı | Saatler TR saati olarak girilir, UTC saklanır |
| YDA-17 Atomik rezervasyon + limitler | ✅ Tamamlandı | 50 yerine 20 eşzamanlı istekle test edildi (5 porsiyon → tam 5) |
| YDA-18 İptal + 15 dk süre aşımı işi | ✅ Tamamlandı | Gerçek sunucuda da doğrulandı (§23.5) |
| YDA-19 Öğrenci ilan/rezervasyon ekranı | ✅ Tamamlandı | Tarayıcıda görsel olarak test edildi |
| YDA-20 Görevli ilan formu | ✅ Tamamlandı | Porsiyon ekleme ve kapatma da eklendi |
| YDA-21 Eşzamanlılık ve süre aşımı testleri | ✅ Tamamlandı | 10 tekrarda kararlı |
| *(S2'ye eklendi)* Parola sıfırlama | ✅ Tamamlandı | Ekip kararıyla S2 kapsamına alındı |
| *(S2'ye eklendi)* Yemekhane yönetimi + görevli ataması + ayarlar API | ✅ Tamamlandı | Plan S4 idi (YDA-31); görevli ilan girebilsin diye API S2'de yapıldı, **arayüzü S4'te** |
| YDA-22 QR token üretimi | ✅ Tamamlandı | Nonce + HMAC tasarımı (bkz. §8.2) |
| YDA-23 QR doğrulama ve teslimat | ✅ Tamamlandı | Kısa kodla elle giriş ve hatalı deneme sınırı eklendi |
| YDA-24 Öğrenci QR gösterimi | ✅ Tamamlandı | Teslim bildirimi ve süre doldu mesajı dahil |
| YDA-25 Kamera ile okuma + elle giriş | ✅ Tamamlandı | Bilgisayar/sahte kamera ile test edildi; **gerçek telefon testi yapılmadı** (ekip kararı) |
| YDA-26 Günlük teslimat ekranı | ✅ Tamamlandı | Görevli panelinde "QR ile teslimat" sekmesi |
| YDA-27 QR güvenlik ve tekrar kullanım testleri | ✅ Tamamlandı | 29 test; eşzamanlılık testleri 10 tekrarda kararlı |
| YDA-28 Sponsor/bağış/birim/başvuru modelleri | ✅ Tamamlandı | + servis saatleri tablosu, `qr_tokens.claim_id` |
| YDA-29 Başvuru + yönetici onay/ret | ✅ Tamamlandı | Geçerlilik tarihi, otomatik pasifleştirme, gerekçe görüntüleme kaydı |
| YDA-30 Askıda öğün talebi, QR ve teslimat | ✅ Tamamlandı | Mevcut QR altyapısı; servis saati kontrolü |
| YDA-31 Yönetici API'leri | ✅ Tamamlandı | Kullanıcı yönetimi, askıya alma, işlem geçmişi dahil |
| YDA-32 Öğrenci başvuru/takip/talep ekranları | ✅ Tamamlandı | Menü etiketi "Destek" |
| YDA-33 Yönetici paneli | ✅ Tamamlandı | 7 sekme: özet, başvurular, havuz, yemekhaneler (saatler + atama), kullanıcılar, ayarlar (+CSV), işlem geçmişi |
| YDA-34 Askıda Öğün uçtan uca testleri | ✅ Tamamlandı | pytest 44 test + görsel test; Postman'da yönetici/yetki uçları (talep akışı tekrar çalıştırılabilirlik nedeniyle pytest/görsel testte) |
| YDA-35 No-show sayacı ve otomatik kısıtlama | ✅ Tamamlandı | Zamanlayıcı + satır içi; çift sayım yok; Askıda Öğün muaf |
| YDA-36 No-show düzeltme ve kısıtlama kaldırma | ✅ Tamamlandı | API + Kullanıcılar sekmesinde "No-show" paneli |
| YDA-37 Limitlerin yönetici tarafından değiştirilmesi | ✅ Tamamlandı | S2/S4'te yapılmıştı; S5'te saklama süresi ayarı eklendi |
| YDA-38 İstatistik API'leri | ✅ Tamamlandı | Dönem/tesis/gruplama; ölçülmüş/tahmini kg ayrı; CSV |
| YDA-39 İstatistik paneli + işlem geçmişi | ✅ Tamamlandı | Recharts, "Raporlar" sekmesi, yazdır/PDF, şüpheli işlem filtresi |
| YDA-40 Suistimal ve istatistik doğruluk testleri | ✅ Tamamlandı | 31 yeni pytest testi |
| *(S5'e eklendi)* IP hız sınırı, güvenlik başlıkları, KVKK anonimleştirme işi | ✅ Tamamlandı | Plan S6 idi (B2, B21); ekip S5 kapsamına aldı |
| *(S5'e eklendi)* Öğrenci no-show uyarısı | ✅ Tamamlandı | Ana sayfada sürekli görünür |
| YDA-41 Postman/Newman | ✅ Tamamlandı | 96 istek, 174/174 kontrol; tek komutla (README) |
| YDA-42 Güvenlik gözden geçirmesi (OWASP API Top 10) | ✅ Tamamlandı | Yetki matrisi (110 test), 19 güvenlik testi, 6 düzeltme (§10.3) |
| YDA-43 Erişilebilirlik ve mobil uyumluluk | 🟡 Kısmen | Tüm sayfalar mobil/masaüstünde taşmasız (görsel test); ekran okuyucu ve klavye testi **yapılmadı** |
| YDA-44 Hata düzeltme ve regresyon | ✅ Tamamlandı | S2–S6 görsel regresyon 201/201; 10 düzeltme (test-raporu §5) |
| YDA-45 Final doküman, MCP/Skills ve YZ raporu | ✅ Tamamlandı | Rehberler, API/şema (koddan üretilen), test raporu, bilinen sorunlar, sunum özeti |
| YDA-46 Demo hazırlığı ve sunum | 🟡 Hazırlık tamam | Sunum özeti ve demo akışı hazır (`sunum-ozeti.md`); sunumun yapılması ekipte |
| *(S6'ya eklendi)* Performans (indeksler, sayfalama, N+1 testleri) ve temiz ortam kurulum testi | ✅ Tamamlandı | test-raporu §6–7 |

### 19.2. Sprint Sonuçları (özet)

| Sprint | Hedef | Sonuç | Commit | pytest | Postman |
|---|---|---|---|---|---|
| S0 | Analiz, mimari, iskelet | ✅ | `8206646` | sağlık | 5/5 |
| S1 | Öğrenci kayıt ve doğrulama | ✅ | `3936864` | 66 | 31/31 |
| S2 | Dinamik rezervasyon (+ parola sıfırlama) | ✅ | `c1ab3d4` | 145 | 79/79 |
| S3 | QR teslimat + görevli paneli | ✅ | `a1a9ce5` | 174 | 102/102 |
| S4 | Askıda Öğün + yönetici paneli | ✅ | `5cd3e13` | 218 | 128/128 |
| S5 | No-show, raporlama, suistimal, KVKK | ✅ | `90e9fbf` | 249 | 161/161 |
| S6 | Test, güvenlik, performans, final doküman | ✅ (YDA-43 kısmen, YDA-46 ekipte) | S6 commit'i | 384 | 174/174 |

Jira'ya aktarım (YDA-7) ve kod incelemesi ekip kurulduğunda yapılacaktır; görevlerin durumu §19.1'dedir.

---

## 20. Zaman Çizelgesi

> **Gerçekleşen (S6 notu):** Yapay zekâ destekli geliştirme sayesinde S0–S6'nın uygulaması 07–08.12.2026 tarihlerinde tamamlandı. Aşağıdaki takvim **4 kişilik ekip için planlanan** takvimdir ve ekip kurulduğunda (inceleme, pilot, sunum) yeniden düzenlenmelidir.
>
> ⚠️ **VARSAYIM:** Tarihler 07.12.2026 başlangıcı ve 2 haftalık sprint varsayımına dayanır. Toplam süre yaklaşık **13 haftadır**. Gerçek teslim tarihi kesinleştiğinde güncellenecektir.

```mermaid
gantt
    title Geliştirme Zaman Çizelgesi (VARSAYIM)
    dateFormat  YYYY-MM-DD
    axisFormat  %d.%m
    section Hazırlık
    S0 Analiz, mimari, DB tasarımı, iskelet :s0, 2026-12-07, 7d
    section Geliştirme
    S1 Altyapı + öğrenci doğrulama           :s1, after s0, 14d
    S2 Dinamik rezervasyon                    :s2, after s1, 14d
    S3 QR + görevli paneli                    :s3, after s2, 14d
    S4 Askıda Öğün + yönetici paneli          :s4, after s3, 14d
    S5 Suistimal + istatistik                 :s5, after s4, 14d
    section Kapanış
    S6 Test, güvenlik, hata düzeltme, demo    :s6, after s5, 14d
```

| Kilometre taşı | Hedef tarih (varsayım) | Çıktı |
|---|---|---|
| M0 – Altyapı hazır | 13.12.2026 | Doküman v2.0, çalışan iskelet |
| M1 – Doğrulanmış giriş | 27.12.2026 | CSV + e-posta doğrulama |
| M2 – İlk uçtan uca akış | 24.01.2027 | İlan → rezervasyon → QR → teslim |
| M3 – Tüm özellikler | 21.02.2027 | Askıda Öğün, paneller, istatistik |
| M4 – Teslim | 07.03.2027 | Test edilmiş sürüm, doküman, demo |

---

## 21. Tahmini Maliyetler

> ⚠️ **VARSAYIM / TAHMİN:** Aşağıdaki tutarlar yaklaşık değerlerdir. Fiyatlar sağlayıcıya, kura ve tarihe göre değişir. Teslimden önce güncel fiyatlarla **doğrulanmalıdır**. Ekip emeği bir akademik proje kapsamında ücretsiz kabul edilmiştir.

### 21.1. Geliştirme Dönemi

| Kalem | Tahmini maliyet | Not |
|---|---|---|
| Ekip emeği | 0 TL (yaklaşık 284 saat görev eforu, bkz. §19) | Akademik proje. Ücretli olsaydı en büyük kalem bu olurdu |
| Geliştirme araçları (Python, Node, Docker Desktop, PostgreSQL, VS Code) | 0 TL | Açık kaynak veya kişisel/eğitim kullanımında ücretsiz |
| GitHub, Jira (küçük ekip), Postman | 0 TL | Ücretsiz planlar ekip büyüklüğüne yetiyor (planların koşulları doğrulanmalı) |
| Yapay zekâ kodlama asistanı (Claude Code) | Ekip üyesinin mevcut aboneliği | Kullanıldığı ölçüde §25'te belgelenir |
| Test cihazları | 0 TL | Ekip üyelerinin telefonları |

### 21.2. Canlı Kullanım (Yıllık, Pilot Ölçeği)

| Kalem | Tahmini aralık | Not |
|---|---|---|
| Sunucu (VPS, 2 vCPU / 4 GB RAM) | Aylık ~5–20 USD → yıllık ~60–240 USD | Üniversitenin kendi sunucusu kullanılırsa 0 |
| Alan adı | Yıllık ~10–20 USD | Üniversite alt alan adı (ör. `yemek.deu.edu.tr`) kullanılırsa 0 |
| SSL sertifikası | 0 | Let's Encrypt |
| E-posta gönderimi | 0 – düşük | Üniversite SMTP'si veya ücretsiz katmanlı bir e-posta servisi |
| Yedekleme depolaması | Yıllık ~0–50 USD | Günlük veritabanı yedeği |
| Görevli cihazı (tablet/telefon) | Tesis başına tek seferlik ~5.000–10.000 TL | Mevcut cihaz kullanılırsa 0 |
| Bakım (yarı zamanlı) | Kurumla belirlenecek | Bkz. §22 |

**Özet:** Üniversite altyapısı (sunucu, alan adı, SMTP) kullanılırsa yazılımın doğrudan yıllık maliyeti **sıfıra yakındır**. Başlıca maliyetler cihaz ve bakım emeğidir.

---

## 22. Kazanç ve Sürdürülebilirlik Modeli

Platform **kâr amacı gütmez**. "Kazanç" öncelikle sosyal ve ekonomik faydadır.

### 22.1. Paydaş Bazında Kazanç

| Paydaş | Kazanç |
|---|---|
| Öğrenci | %60 indirimli yemek, ihtiyaç sahibine ücretsiz öğün |
| Yemekhane / üniversite | Atılacak yemekten gelir elde edilmesi (tahsilat yöntemi kurumca belirlenir), imha maliyetinin azalması, üretim planlaması için gerçek israf verisi |
| Sponsorlar | Ölçülebilir ve şeffaf sosyal sorumluluk raporu (bağışın kaç öğüne dönüştüğü) |
| Toplum / çevre | Önlenen gıda israfı, SKA 2 ve 12'ye katkı |

### 22.2. Sürdürülebilirlik

| Boyut | Yaklaşım |
|---|---|
| Finansal | Üniversite altyapısında barındırma (SKS veya Bilgi İşlem). Askıda Öğün havuzu kurumsal sponsorlar, mezun dernekleri ve sivil toplum kuruluşlarıyla beslenir. TÜBİTAK 2209 gibi öğrenci proje destekleri ve yerel yönetim sosyal destek programlarına başvurulabilir (uygunluk ekipçe doğrulanmalı) |
| Kurumsal | Yemekhane işletmesinin günlük iş akışına eklenmesi (ilan girişi yaklaşık 1 dakika). Sorumlu birimin (ör. SKS Daire Başkanlığı) belirlenmesi |
| Teknik | Yaygın ve açık kaynak teknolojiler, migration'larla sürümlenen şema, otomatik testler, güncel dokümantasyon. Ekip değişse de proje devredilebilir |
| Sosyal | Damgalamayı önleyen gizlilik tasarımı, adil dağıtım kuralları, şeffaf etki raporları |
| Ölçeklenme | Önce tek kampüs pilotu, ardından diğer DEÜ yerleşkeleri, daha sonra anlaşmalı işletmeler ve diğer üniversiteler (bkz. §26) |

> **Not:** İlk sürümde ödeme alınmadığından indirimli satış gelirinin nasıl tahsil edileceği (ör. mevcut yemekhane kart sistemi) **kurumun kararıdır** ve bu yazılımın kapsamı dışındadır.

---

## 23. Test ve Kalite Güvence Süreci

### 23.1. Test Seviyeleri

| Seviye | Araç | Kapsam | Ne zaman |
|---|---|---|---|
| Statik analiz | ruff (Python), oxlint (JS) | Kod stili, olası hatalar, güvenlik kuralları (ruff `S`) | Her commit öncesi |
| Birim testi | pytest | Servis katmanı: fiyat hesabı, limitler, no-show kuralı, QR doğrulama | Her görevde |
| Entegrasyon testi | pytest + FastAPI TestClient + gerçek PostgreSQL | API + veritabanı, kısıtlar, transaction'lar | Her görevde |
| **Eşzamanlılık testi** | pytest + çoklu thread | Aynı porsiyona aynı anda çok sayıda istek, aynı QR'ın eşzamanlı okutulması | S2, S3 |
| API testi | **Postman** (Newman ile tek komut) | Tüm uç noktalar için başarılı ve başarısız senaryolar | Her sprint sonu |
| Kabul testi | Elle, §12 senaryoları | Uçtan uca kullanıcı akışları | Sprint değerlendirmesi |
| Güvenlik kontrolü | OWASP API Security Top 10 kontrol listesi | Yetki atlatma, kimlik doğrulama, hassas veri | S6 |

### 23.2. Kalite Kuralları

- Kod incelemesi olmadan `main`'e birleştirme yapılmaz.
- Her hata kaydı yeniden üretme adımları, beklenen ve gerçekleşen sonuçla açılır. Düzeltmeyle birlikte bir **regresyon testi** eklenir.
- Testler sahte verilerle çalışır. Gerçek öğrenci verisi test ortamına alınmaz.
- Zaman bağımlı kurallar (15 dk, 30 gün) testlerde sabitlenmiş zamanla sınanır.

### 23.3. S0 Test Sonuçları

| Test | Sonuç |
|---|---|
| PostgreSQL konteyneri | `healthy`, PostgreSQL 16.16, zaman dilimi UTC |
| `alembic current` | Veritabanına bağlandı |
| `pytest` | 2/2 geçti (`/health`, `/health/db`) |
| Postman koleksiyonu (Newman ile) | 2 istek, 5/5 kontrol geçti |
| `ruff check` / `ruff format` | Temiz |
| `npm run lint` (oxlint) / `npm run build` | Temiz / başarılı |
| Uçtan uca | Vite proxy → FastAPI → PostgreSQL zinciri çalışıyor |
| CORS | İzinli adres kabul edildi, izinsiz adrese başlık dönmedi |
| `npm audit` | 0 güvenlik açığı |

S0 sırasında bir sorun tespit edilip düzeltildi: Windows'ta `localhost` önce IPv6 (`::1`) adresine çözümleniyor, Docker ise yalnızca IPv4'te dinliyor. Bu nedenle veritabanı bağlantısı süresiz bekliyordu. Çözüm olarak bağlantı adresi `127.0.0.1` yapıldı ve `connect_timeout` eklendi.

### 23.4. S1 Test Sonuçları ve Bilinen Sorunlar

Testler geliştirme veritabanından **ayrı** bir test veritabanında (`yemek_dayanisma_test`) çalışır. Her test koşusunda bu veritabanı sıfırdan oluşturulur ve migration'lar **upgrade → downgrade → upgrade** sırasıyla çalıştırılır.

| Test | Sonuç |
|---|---|
| pytest | **66/66 geçti** (yaklaşık 12 sn) |
| – Kayıt ve e-posta doğrulama | 18 test: kod gönderimi, numara taramasına karşı aynı yanıt, pasif öğrenci, hız sınırları, yanlış/süresi dolmuş/tekrar kullanılmış kod, 5 deneme sınırı, başka öğrencinin kodu, parola kuralları, eşzamanlı doğrulamada tek hesap |
| – Giriş | 12 test: öğrenci no/e-posta ile giriş, cookie özellikleri, aynı hata mesajı, 5 hatada kilit ve kilidin kalkması, askıya alınmış/pasif hesap, parolanın loglanmaması |
| – Token | 11 test: süresi dolmuş/sahte/`alg=none` token, token'daki role güvenilmemesi, rotation, yeniden kullanımda tüm oturumların kapanması, iki sekme yarışı, çıkış |
| – CSV içe aktarma ve rol yetkisi | 13 test: yalnızca yönetici, oluşturma/güncelleme/değişmeyen, `;` ayırıcı ve BOM, deneme modu, pasifleştirme, e-posta yer değiştirme, ya hep ya hiç, kodlama/boyut/boş dosya |
| – Güvenlik yardımcıları (10) ve sağlık kontrolü (2) | 12 test |
| `alembic check` | Modeller ile migration'lar birebir uyumlu |
| Postman (Newman ile) | 16 istek, **31/31 kontrol geçti** |
| ruff / oxlint / `npm run build` | Temiz / temiz / başarılı |
| Uçtan uca (gerçek sunucu + Vite proxy) | Kayıt → konsoldaki kod → doğrulama → giriş → `/me` → refresh → çıkış zinciri çalışıyor. Refresh cookie `/api/v1/auth` yolunda ve `httpOnly` |
| Sunucu logları | Parolanın loglara düşmediği doğrulandı |

**Bilinen sorunlar ve sınırlamalar (S1 sonu):**

| # | Konu | Etki | Plan |
|---|---|---|---|
| B1 | Frontend sayfaları **tarayıcıda görsel olarak test edilmedi**. Yalnızca derleme, lint ve HTTP düzeyinde (sayfaların ve API'nin proxy üzerinden yanıt vermesi) doğrulandı. Frontend için otomatik test aracı onaylı yığında yok | Görsel/etkileşim hataları gözden kaçmış olabilir | Ekip tarayıcıda elle kabul testi yapmalı (§12 Senaryo 1) |
| B2 | **IP bazlı hız sınırı yok.** Hesap başına kilit ve kod gönderim sınırları var, ancak tek bir IP'den çok sayıda farklı hesaba deneme yapılması engellenmiyor | Dağıtık kaba kuvvet denemeleri | S6 güvenlik gözden geçirmesi; üretimde ters vekil sunucu (ör. Nginx `limit_req`) ile çözülebilir |
| B3 | **Parola sıfırlama yok.** Parolasını unutan öğrenci kendi başına hesabını kurtaramaz | Destek yükü | Altyapı hazır (`VerificationPurpose.PASSWORD_RESET`). S2'ye eklenmesi önerilir, **onay gerekli** |
| B4 | Hesap kilidi, saldırganın bir kullanıcıyı bilerek kilitlemesine (5 yanlış deneme) izin verir | Hedefli hizmet engelleme | Kilit süresi kısa (15 dk); B2 ile birlikte ele alınacak |
| B5 | Yönetici ve görevli hesapları yalnızca seed betiğiyle oluşturulabiliyor | Arayüzden kullanıcı yönetimi yok | S4 (YDA-31, YDA-33) |
| B6 | DEÜ öğrenci e-posta uzantısı `ogr.deu.edu.tr` varsayıldı | Yanlışsa gerçek listeyle içe aktarma reddedilir | Üniversiteyle teyit edilmeli; `.env` ile değiştirilebilir |
| B7 | Starlette'in test istemcisi `httpx` kullanımı için kullanımdan kaldırma uyarısı veriyor | Yalnızca test uyarısı, işlevsel etkisi yok | Kütüphane güncellemesiyle takip edilecek |

> S1'deki B1 (tarayıcıda görsel test yapılmadı) ve B3 (parola sıfırlama yok) S2'de **kapatıldı**.

### 23.5. S2 Test Sonuçları ve Bilinen Sorunlar

| Test | Sonuç |
|---|---|
| pytest | **145/145 geçti** (S1'in 66 testi dahil; yaklaşık 21 sn) |
| – Eşzamanlılık | Son porsiyona 10 öğrenci aynı anda → tam 1 başarılı; 5 porsiyona 20 öğrenci → tam 5; aynı öğrenciden 6 paralel istek → 1 aktif rezervasyon; limit 3 aktif olsa bile paralel isteklerle günlük 2 aşılamıyor; iptal ile zamanlayıcı yarışında porsiyon bir kez iade ediliyor; 6 paralel bakım işi → her rezervasyon bir kez işleniyor. Eşzamanlılık testleri **10 kez** tekrarlandı, hepsi geçti |
| – Zaman ve gün sınırı | Sahte saatle: limit TR 23:59:59'da dolu, TR 00:00:01'de sıfırlanıyor; UTC gece yarısı (TR 03:00) limiti sıfırlamıyor; 15 dk sınırı 14:59'da geçerli, 15:00'te sona eriyor; erken rezervasyonda süre teslim başlangıcından sayılıyor |
| – Değişmez kural | Tüm rezervasyon testlerinde `kalan + aktif + teslim = toplam` doğrulanıyor |
| – Yetki ayrımı | Öğrenci/yönetici görevli uçlarını, görevli/öğrenci yönetici uçlarını kullanamıyor; görevli/yönetici rezervasyon yapamıyor; görevli atanmadığı yemekhanenin ilanını göremiyor (404) |
| – Parola sıfırlama | 11 test: genel yanıt, eski access/refresh token'ların geçersizleşmesi, kilidin kalkması, görevli sıfırlaması, ortak kod kuralları, amaç ayrımı, zayıf parolanın kodu tüketmemesi |
| Migration | upgrade → downgrade → upgrade, `alembic check` temiz. Otomatik üretimin kaçırdığı 2 CHECK kısıtı ve varsayılan ayarlar elle eklendi |
| Postman (Newman) | **45 istek, 79/79 kontrol**; art arda iki kez çalıştırıldı (tekrarlanabilir) |
| **Tarayıcı (görsel) testi** | Microsoft Edge (headless) + Playwright ile 21 adımlık akış: kayıt, doğrulama, giriş, oturumun yenilemede korunması, rol yönlendirmesi, görevli ilan oluşturma, öğrenci rezervasyonu, geri sayım, iptal, parola sıfırlama ve diğer oturumun kapanması. **21/21 geçti.** Tarayıcı saat dilimi kasıtlı olarak New York yapıldı; arayüz yine Türkiye saatini gösterdi. 19 ekran görüntüsü (mobil 390 px ve masaüstü) tek tek incelendi |
| Gerçek zamanlayıcı | Çalışan sunucuda, teslim alınmayan bir rezervasyon süresi dolunca APScheduler tarafından otomatik `EXPIRED` yapıldı ve porsiyon iade edildi |

**Görsel testte bulunup düzeltilen kullanılabilirlik sorunları:**
1. Giriş sayfasında yanlış parola hatası, önceki "hesabınız etkinleştirildi" mesajıyla yan yana görünüyordu.
2. İptal sonrası başarı mesajı, ekran verisi yenilenmeden gösteriliyordu (kısa süre aktif kart ile "iptal edildi" mesajı birlikte görünüyordu).
3. Mobilde geri sayım kutusu hizalaması ve "İptal edildi" etiketinin / "Evet, iptal et" butonunun iki satıra bölünmesi.

**Bilinen sorunlar ve sınırlamalar (S2 sonu):**

| # | Konu | Etki | Plan |
|---|---|---|---|
| B2 | IP bazlı hız sınırı yok (S1'den) | Dağıtık kaba kuvvet | S6 |
| B4 | Hesap kilidinin hedefli kötüye kullanımı (S1'den) | 15 dk hizmet engeli; parola sıfırlama kilidi kaldırır | S6 |
| B5 | Yönetici arayüzü yok; yemekhane, atama ve ayarlar yalnızca API ile | Yönetici Postman/Swagger kullanmalı | S4 |
| B6 | `ogr.deu.edu.tr` uzantısı varsayım (S1'den) | — | Üniversiteyle teyit |
| B8 | No-show kısıtlaması (30 günde 3 → 7 gün) henüz yok; `EXPIRED` kayıtları sayılıyor ama yaptırım uygulanmıyor | Sürekli gelmeyen öğrenci şimdilik engellenmiyor | S5 (YDA-35) |
| B9 | QR teslimat yok; görevli rezervasyonu teslim edildi olarak işaretleyemiyor, bu yüzden tüm rezervasyonlar ya iptal ya süre aşımıyla kapanıyor | S2 tek başına uçtan uca kullanılamaz | S3 |
| B10 | Anlık güncelleme 30 sn'lik yenileme (polling) ile; görevli ilan açtığında öğrenci en geç 30 sn içinde görür | Küçük gecikme | Kabul edilebilir; push bildirim kapsam dışı (§26) |
| B11 | Görsel test otomasyonu (Playwright) projeye eklenmedi; tekrar çalıştırılabilir bir frontend testi depoda yok | Gelecek değişikliklerde görsel regresyon elle kontrol edilmeli | Onaylı yığında frontend test aracı yok; eklenmesi ekip kararı |
| B12 | Seed görevlisinin adı rol adıyla aynı olduğu için üst çubukta "Yemekhane Görevlisi · Yemekhane Görevlisi" yazıyor | Yalnızca örnek veri, kozmetik | Yönetici arayüzüyle (S4) düzenlenebilir |

> S2'deki B9 (QR teslimat yok) S3'te **kapatıldı**.

### 23.6. S3 Test Sonuçları ve Bilinen Sorunlar

| Test | Sonuç |
|---|---|
| pytest | **174/174 geçti** (S1–S2'nin 145 testi dahil; yaklaşık 30 sn) |
| – QR oluşturma | Token `YD1.` + 43 karakter; öğrenci no, e-posta, rezervasyon kimliği içermiyor; veritabanının hiçbir sütununda token veya kısa kod düz metin yok; yenilemede aynı QR, 30 rezervasyonda 30 farklı QR; yalnızca sahibi görebiliyor |
| – Teslimat | Geçerli QR ve kısa kod (küçük harf, tiresiz, boşluklu) ile teslim; durum `PICKED_UP`, `picked_up_by`, `used_at` dolu; porsiyon ve sayılar tutarlı; günlük teslimat geçmişinde öğrenci kimliği yok |
| – Ret senaryoları | Geçersiz (4 biçim), ikinci okutma (QR ve kısa kodla), süresi dolmuş (tam sınırda 15:00 → ret, 14:59 → kabul), zamanlayıcının kapattığı, iptal edilmiş, yanlış yemekhane, atanmamış görevli, öğrenci/yönetici/oturumsuz erişim, hatalı deneme sınırı (429) |
| – Eşzamanlılık | Aynı QR'ı 8 istek (2 görevli) aynı anda → tam 1 teslimat; iptal ↔ teslimat yarışı (5 deneme) → her seferinde yalnızca biri; zamanlayıcı ↔ teslimat yarışı → süresi geçmiş QR asla teslim edilmiyor. **10 tekrarda kararlı** |
| Migration | upgrade → downgrade → upgrade, `alembic check` temiz |
| Postman (Newman) | **57 istek, 102/102 kontrol**; art arda iki kez (tekrarlanabilir) |
| **Görsel test (Edge, headless)** | **19/19.** Görevli kamerası, öğrencinin gerçek QR'ını içeren **sahte kamera videosuyla** beslendi; `html5-qrcode` QR'ı kameradan okudu ve teslimat tamamlandı. Kamera açık kalırken aynı QR ikinci kez teslim edilmedi. Elle giriş (geçerli, tekrar, geçersiz, iptal, süresi dolmuş), öğrencinin "Teslimat tamamlandı" ve "süresi doldu" bildirimleri, **kamera izni reddedildiğinde açıklayıcı mesaj**, mobil (390 px) ve masaüstü. Ekran görüntüleri tek tek incelendi |

**Testlerin bulduğu ve düzeltilen hatalar:**
1. *(Görsel test)* Rezervasyon süresi dolup zamanlayıcı henüz çalışmadığında öğrencinin aktif rezervasyonu ekrandan sessizce kayboluyor, "süre doldu" açıklaması gösterilmiyordu. `/reservations/me` artık öğrencinin süresi geçmiş rezervasyonlarını anında `EXPIRED` yapıyor (regresyon testi eklendi).
2. *(pytest)* Hatalı okutma sınırı, veritabanı saatiyle yazılan kayıt zamanını uygulama saatiyle karşılaştırıyordu; aynı saat kaynağı kullanılacak şekilde düzeltildi. Benzer bir karışıklık ilan oluşturma zamanında da giderildi.
3. *(Build)* QR okuma kütüphanesi ana paketi 500 KB üzerine çıkarıyordu; teslimat paneli ayrı ve yalnızca görevli sekmesi açılınca yüklenecek şekilde bölündü (öğrenci ana paketi ~373 KB).
4. *(Görsel test)* Mobilde görevli teslimat geçmişi satırlarının kırılması düzeltildi.

**Bilinen sorunlar ve sınırlamalar (S3 sonu):**

| # | Konu | Etki | Plan |
|---|---|---|---|
| B13 | **Gerçek telefon kamerasıyla test yapılmadı** (ekip kararı). Telefon kamerası HTTPS gerektirir | Gerçek cihazdaki odaklama/ışık sorunları bilinmiyor | Sonraki aşamada HTTPS ile telefon testi |
| B14 | `html5-qrcode` 2023'ten beri güncellenmiyor | Uzun vadede tarayıcı uyumluluğu riski | İzlenecek; gerekirse bakımı süren bir kütüphaneye geçilir (arayüz tek bileşende soyutlandı) |
| B15 | Öğrenci teslimat bildirimini 5 sn'lik yoklamayla alıyor | En fazla 5 sn gecikme | Kabul edilebilir |
| B16 | QR, SECRET_KEY'e bağlıdır: anahtar değiştirilirse o an aktif QR'lar geçersizleşir | Anahtar değişiminde en fazla 15 dk'lık rezervasyonlar etkilenir | Anahtar değişimi servis saatleri dışında yapılmalı |
| B17 | Geliştirme veritabanında görsel/Postman testlerinden kalan çok sayıda örnek ilan ve sahte öğrenci kaydı var | Yalnızca yerel geliştirme verisi | Gerekirse `docker compose down -v` + migration + seed ile sıfırlanır |

### 23.7. S4 Test Sonuçları ve Bilinen Sorunlar

| Test | Sonuç |
|---|---|
| pytest | **218/218 geçti** (S1–S3'ün 174 testi dahil; yaklaşık 45 sn) |
| – Askıda Öğün (44 test) | Başvuru oluşturma/takip, tek aktif başvuru (eşzamanlı 5 istek → 1), liste/ayrıntı gizliliği ve görüntüleme kaydı, onay (varsayılan dönem sonu, özel tarih, geçmiş tarih reddi, ayardan değişen varsayılan), ret ve yeniden başvuru, otomatik süre dolumu, son gün geçerlilik, havuz boşken dağıtılamama, servis saati (öncesi/arası/bitiş anı/sonrası), süre üst sınırı = aralık bitişi, günlük limit, iptal/süre aşımında havuza iade, tek aktif kod, QR tek kullanım, yanlış yemekhane, **eşzamanlı 10 talep / 3 öğün → tam 3**, aynı öğrenciden paralel talep → 1, aynı QR'a 6 eşzamanlı okutma → 1 teslim, **görevli yanıtının iki türde birebir aynı olması**, yetkilendirme, istatistik ayrımı ve bağış = havuz tutarlılığı, servis saati yönetimi, görevli oluşturma (bilinmeyen parola + sıfırlama), askıya alma/aktifleştirme ve işlem geçmişi, kullanıcı arama, veritabanı CHECK kısıtı |
| – Eşzamanlılık | Tüm eşzamanlılık testleri (S2–S4, 12 test) **10 tekrarda kararlı** |
| Migration | Tüm migration zinciri her test oturumunda upgrade → downgrade → upgrade; S4 migration'ı ayrıca geliştirme veritabanında ileri/geri; `alembic check` temiz. Otomatik üretimin kaçırdığı CHECK değişikliği ve varsayılan ayar elle eklendi |
| Postman (Newman) | **73 istek, 128/128 kontrol**; art arda iki kez |
| **Görsel test (Edge, headless)** | **24/24.** Öğrenci başvuru ve takip (mobil), yönetici paneli tüm sekmeler (masaüstü + mobil), başvuru inceleme/onay, sponsor ve bağış, servis saati düzenleme, görevli oluşturma ve atama, öğrenci askıya alma/geçmiş/aktifleştirme, ayarlar, işlem geçmişi, öğrencinin öğün kodu (nötr başlık; "askıda/ücretsiz" sözcüğü yok), görevlinin askıda ve indirimli teslimatı **aynı** görmesi, teslim bildirimi ve günlük limit. Test, saatin servis saati dışında olduğu bir anda başladı; servis saati yönetim panelinden değiştirilerek test edildi ve sonunda eski haline döndürüldü |

**Testlerin bulduğu ve düzeltilen hatalar:**
1. *(pytest)* Aylık istatistik sorgusu PostgreSQL'de `GroupingError` veriyordu (sabitler parametre olarak gönderildiği için SELECT ve GROUP BY ifadeleri farklı sayılıyordu).
2. *(İnceleme)* Onay/ret yanıtı oluşturulurken gereksiz "gerekçe görüntülendi" kaydı düşülüyordu; yalnızca gerçek görüntülemede kaydedilecek şekilde düzeltildi.
3. *(İnceleme)* Birden fazla ayar aynı anda değiştirilirken geçersiz bir değer, önceki ayarlar yazıldıktan sonra fark ediliyordu; artık önce hepsi doğrulanıyor.
4. *(Görsel test)* Servis saatleri kaydedilince yemekhane düzenleme paneli kapanıyor ve sonuç mesajı kayboluyordu.
5. *(Görsel test)* Postman testlerinin bıraktığı pasif yemekhaneler yönetici özetini ve listeyi kalabalıklaştırıyordu; rapor artık yalnızca aktif veya dağıtım yapmış yemekhaneleri gösteriyor, listede aktifler üstte.
6. *(Build)* Yönetici paneli öğrenci paketini 418 KB'a çıkarıyordu; ayrı pakete bölündü (öğrenci ana paketi ~382 KB, yönetici paneli ~36 KB).

**Bilerek değiştirilen önceki davranış:** S3'te görevli teslimat yanıtı yemek adı ve fiyat içeriyordu; ekip kararıyla (damgalanmayı önleme) kaldırıldı. Bunu doğrulayan S3 testi, yeni sözleşmeyi (alanların **bulunmaması**) kontrol edecek şekilde güncellendi; S2 zamanlayıcı testi yeni sonuç alanlarını içerecek şekilde güncellendi. Başka hiçbir önceki test değiştirilmedi.

**Bilinen sorunlar ve sınırlamalar (S4 sonu):**

| # | Konu | Etki | Plan |
|---|---|---|---|
| B18 | Görevli, indirimli rezervasyonda artık **hangi yemeğin** teslim edileceğini kendi ekranında görmüyor (damgalanmayı önleme kararının sonucu) | Birden fazla ilan aynı anda açıksa görevli öğrencinin telefonundaki yemek adına bakmalı | Kabul edilen ödünleşim; gerekirse ekip yeniden değerlendirir |
| B19 | Görevli, ilan kartındaki "teslim" sayılarının artmamasından askıda öğün teslimatını dolaylı olarak çıkarabilir | Düşük | Kabul edilebilir; S5'te değerlendirilebilir |
| B20 | Servis saatleri her gün aynıdır; hafta sonu/tatil farkı tanımlanamaz | Kapalı günlerde de kod oluşturulabilir (yemekhane pasifleştirilmedikçe) | İhtiyaç olursa gün bazlı aralık eklenebilir |
| B21 | Başvuru gerekçelerinin 1 akademik yıl sonra anonimleştirilmesi (geçici varsayım) **henüz otomatik değil** | KVKK saklama süresi elle takip edilmeli | S5/S6 zamanlayıcı işi |
| B22 | Postman'da askıda öğün talebinin uçtan uca akışı yok (günlük limit ve servis saatine bağlı olduğu için tekrar çalıştırılamaz); pytest ve görsel testte kapsanıyor. Ayrıca Postman öğrencisi günde ~5 koşudan sonra günlük rezervasyon limitine takılır | Postman için her gün/koşu grubu farklı sahte öğrenci kullanılmalı | README'de belirtildi |
| B23 | Postman her koşuda bir test yemekhanesi oluşturup pasifleştirir (yemekhaneler silinmez) | Geliştirme verisi kalabalıklaşır | Arayüzde aktifler üstte ve raporda gizli; gerekirse veritabanı sıfırlanır |
| B2, B4, B6, B8, B13, B14 | Önceki sprintlerden devam (IP hız sınırı, no-show yaptırımı S5, telefon kamerası, html5-qrcode bakımı vb.) | — | — |
| B8, B2, B4, B5, B6 | S2'den devam (no-show yaptırımı S5, IP hız sınırı S6, yönetici arayüzü S4, e-posta uzantısı teyidi) | — | — |

### 23.8. S5 Test Sonuçları ve Bilinen Sorunlar

| Test | Sonuç |
|---|---|
| pytest | **249/249 geçti** (S1–S4'ün 218 testi dahil; ~78 sn) |
| – No-show (15 test) | 30 günde 3 → tam 7 gün kısıtlama ve başlangıç anı; 2 no-show'da kısıtlama yok; pencere dışı kayıtlar sayılmaz; öğrenci/görevli/yönetici/ilan iptalleri sayılmaz; yasak bitince **aynı kayıtlar yeniden yasak doğurmaz**; yeni 3 no-show yeniden kısıtlar; **kısıtlı öğrenci Askıda Öğün alabilir**; süresi dolan askıda öğün kodu no-show değildir; zamanlayıcı olmadan satır içi kısıtlama (403 dönse de kayıt kalıcı); **4 eşzamanlı değerlendirme → tek kısıtlama**; zamanlayıcı tekrarında çift sayım yok; `/reservations/me` alanı; yönetici düzeltme/kaldırma, tekrar düzeltme 409, gerekçe zorunlu, yalnızca EXPIRED düzeltilebilir, yetki |
| – KVKK / güvenlik (10 test) | 365 gün sonrası anonimleştirme (red + süresi dolmuş onay), 300 günlük kayıt / geçerli onay / bekleyen başvuruya dokunulmaz, **istatistikler aynı kalır**, tek ve içeriksiz işlem kaydı; **idempotent** (4 çalıştırma → 1 işlem); saklama süresi ayarı ve alt sınırı; yönetici ekranında `anonymized_at`; IP sınırı (429 + Retry-After + engelleme başına tek kayıt, diğer kovalar etkilenmez, doğru parolayla da engellenir, sahte X-Forwarded-For işe yaramaz, kapatılabilir); güvenlik başlıkları; şüpheli filtre |
| – Rapor (6 test) | **100 × 0,4 kg = 40 kg tahmini** ve 4 × 0,5 kg = 2 kg ölçülmüş **ayrı**; no-show ve askıda öğün kg'ye girmez; toplam porsiyon = indirimli + askıda; öğrenci tasarrufu; **TR günü** (00:30 TR teslimi ertesi güne yazılır); haftalık/aylık; yemekhane filtresi ve karşılaştırması; aralık doğrulamaları; CSV (BOM, `;`, ondalık virgül, formül enjeksiyonu etkisiz, işlem kaydı, yetki) |
| – Eşzamanlılık | Yeni ve mevcut eşzamanlılık testleri **10 tekrarda kararlı** |
| Migration | S5 migration'ı geliştirme veritabanında ileri/geri/ileri; tüm zincir her test oturumunda; `alembic check` temiz. Otomatik üretimin kaçırdığı CHECK kısıtı ve ayar varsayılanı elle eklendi |
| Lint / build | ruff temiz (87 dosya); oxlint temiz; `npm run build` başarılı (Raporlar sekmesi ayrı paket ~449 KB, yönetici paneli ~37 KB, öğrenci ana paketi ~387 KB) |
| Postman (Newman) | **89 istek, 161/161 kontrol**; art arda iki kez (16 yeni S5 isteği). Hız sınırı, giriş kovasını kilitleyeceği için Postman'da değil pytest ve görsel testte sınanır |
| **Görsel test (Edge, headless)** | **30/30.** Öğrenci no-show kutusunun 3 durumu (0/3, 2/3 uyarı, kırmızı kısıtlama + kalan süre) mobil ve masaüstünde; kısıtlı öğrencinin Destek sayfasına erişimi; Raporlar: grafikler, ölçülmüş/tahmini ayrımı ve "gerçek tartım değildir" notu, lejantlar, ipucu, tablo görünümü, gün/hafta/ay, yemekhane filtresi, CSV indirme, yazdırma görünümü ve **PDF üretimi** (3 sayfa, Türkçe metin doğru), mobilde taşma yok; yönetici no-show paneli (mazeretli sayma, kısıtlama kaldırma → öğrencinin kırmızı uyarısı kalkar); şüpheli işlem filtresi; saklama süresi ayarı; giriş ekranında anlaşılır 429 mesajı; konsol hatası yok. Gösterim verisi geliştirme veritabanına "[Görsel test]" etiketiyle **sahte** olarak eklendi; kısıtlama, uygulamanın kendi servis fonksiyonuyla oluşturuldu |

**Testlerin bulduğu ve düzeltilen hatalar:**
1. *(pytest)* `/reservations/me` yanıtına `no_show` alanı eklenmemişti (satır sonu farkı nedeniyle düzenleme uygulanmamıştı); düzeltildi ve testle korunuyor.
2. *(pytest)* Bellekteki hız sınırı sayaçları testler arasında taşınıp 429 üretiyordu; her testten önce sıfırlanıyor (sınır testlerde **açık** kalıyor).
3. *(İnceleme)* Anonimleştirilmiş başvuru yönetici ekranında "Gerekçe yazılmamış" görünecekti; `anonymized_at` eklendi ve açıkça "KVKK gereği silindi" yazıyor.
4. *(Görsel test)* Recharts 3 lejantı alfabetik sıralıyordu (seri sırasıyla uyumsuz); sabit sıra verildi.
5. *(Görsel test)* Rapor filtrelerinde `<label>` içindeki `<select>`'in erişilebilir adı seçili değeri de içeriyordu; açık `id`/`htmlFor` ile düzeltildi.
6. *(Görsel inceleme)* Grafik lejantı kart dolgusunun dışına taşıyordu; yazdırmada dönem satırı iki kez çıkıyordu; düzeltildi.

**Bilerek değiştirilen önceki davranış:** S2 zamanlayıcı testi, bakım işinin yeni `anonymized` sonuç alanını içerecek şekilde güncellendi (asıl kontroller değişmedi). Başka hiçbir önceki test değiştirilmedi.

**Bilinen sorunlar ve sınırlamalar (S5 sonu):**

| # | Konu | Etki | Plan |
|---|---|---|---|
| B2 | ✅ **Çözüldü (S5):** IP bazlı hız sınırı | — | — |
| B8 | ✅ **Çözüldü (S5):** no-show yaptırımı | — | — |
| B21 | ✅ **Çözüldü (S5):** gerekçe anonimleştirme otomatik | — | — |
| B24 | Hız sınırı sayaçları süreç belleğinde | Çok süreçli/çok sunuculu kurulumda sınır süreç başına uygulanır; yeniden başlatmada sıfırlanır | Üretimde ters vekilde de sınır (S6 dağıtım notu) |
| B25 | Aynı ağdan (ör. kampüs NAT) çıkan çok sayıda öğrenci aynı IP'yi paylaşabilir | Yoğun anlarda meşru kullanıcı 429 alabilir | Sınırlar cömert tutuldu; pilotta işlem kayıtlarıyla izlenip ayarlanmalı |
| B26 | PDF tarayıcının yazdırma özelliğiyle üretilir | Görünüm tarayıcıya göre küçük farklılık gösterebilir; sunucu tarafında zamanlanmış PDF yok | Gerekirse ileride sunucu tarafı PDF |
| B27 | Eşik/süre ayarı değişince mevcut sayaç geriye dönük yeniden değerlendirilmez; değerlendirme bir sonraki no-show'da yapılır. Mazeret, mevcut kısıtlamayı kaldırmaz | Tasarım gereği (yönetici kısıtlamayı ayrıca kaldırır) | Belgelendi |
| B28 | Uygulamada koyu tema yok; grafikler yalnızca açık zemin için doğrulandı | — | Koyu tema eklenirse renkler koyu zemine göre yeniden doğrulanmalı |
| B29 | Geliştirme veritabanında askıda öğün teslim verisi yok (S4 migration geri-ileri testinde silindi); görsel testteki grafikte turuncu seri boş | Yalnızca yerel veri; askıda öğünün rapora yansıması pytest'te gerçek QR akışıyla doğrulandı | — |
| B30 | Postman ve görsel test, geliştirme veritabanına "[Görsel test]" ilanları ve sahte kayıtlar ekler | Yalnızca yerel geliştirme verisi | Gerekirse veritabanı sıfırlanıp seed çalıştırılır |
| B4, B6, B13, B14, B19, B20, B22, B23 | Önceki sprintlerden devam (hesap kilidinin kötüye kullanımı, e-posta uzantısı teyidi, telefon kamerası, html5-qrcode bakımı, servis saatleri vb.) | — | — |

### 23.9. S6 (Final) Test Sonuçları

Ayrıntılı rapor: [`test-raporu.md`](test-raporu.md) · Tüm açık sorunlar: [`bilinen-sorunlar.md`](bilinen-sorunlar.md)

| Test | Sonuç |
|---|---|
| pytest | **384/384** (S1–S5'in 249 testi dahil; 135 yeni: yetki matrisi 110, güvenlik 19, performans 5, sağlık 1) |
| Eşzamanlılık | 14 test × 10 tekrar, kararlı |
| Postman (Newman) | **96 istek, 174/174**; art arda iki kez |
| Görsel test (Edge) | **201/201** (S6 tüm rotalar 94, hata durumları 13, S2 21, S3 19, S4 24, S5 30) |
| Migration | 7 migration; S6 migration'ı ileri/geri; `alembic check` temiz |
| Performans | 262.800 rezervasyonluk sahte veriyle 1 yıllık rapor ~255 ms, 15 sorgu; N+1 yok |
| Temiz ortam kurulumu | Boş klasör + boş veritabanından kurulum, seed, 384 test, lint, build, çalışan sunucu: başarılı |
| Gizli bilgi taraması | Tüm Git geçmişinde `.env` veya gizli değer yok |

**Bilerek değiştirilen önceki test:** S0'daki `/health/db` testi, sürüm bilgisinin yalnızca geliştirme modunda döndüğünü (ve üretimde dönmediğini) doğrulayacak şekilde ikiye ayrıldı.

**Teslim edilebilirlik değerlendirmesi:** Proje, **akademik teslim ve demo için teslim edilebilir** durumdadır: tüm planlanan özellikler uygulanmış, testleri geçmekte ve temiz ortamda kurulabilmektedir. **Gerçek kullanıma (pilot) geçiş için hazır değildir**: onaylı KVKK aydınlatma metni (B35), e-posta uzantısının teyidi (B6), üretim kurulumu (B34), telefon kamerası ve yük testi (B13, B38) tamamlanmalıdır.

---

## 24. MCP ve Skills Kullanımı

> Bu bölüm yalnızca **gerçekten kullanılan** araçları listeler. Ortamda bağlı olup kullanılmayan araçlar burada yer almaz. Ayrıntılı ve tarihli kayıt: [`docs/ai-development-log.md`](ai-development-log.md).

### 24.1. Tanımlar

- **MCP (Model Context Protocol) sunucusu:** Yapay zekâ asistanına dış sistemlere (ör. Jira, GitHub, veritabanı) erişim sağlayan bağlantı.
- **Skill:** Yapay zekâ asistanına belirli bir iş türü için (ör. PDF işleme, kod incelemesi) yüklenen hazır talimat paketi.

### 24.2. Kullanım Durumu (proje sonu – S6, 08.12.2026)

| Tür | Kullanılan | Açıklama |
|---|---|---|
| MCP sunucusu | **Kullanılmadı** | S0–S6 boyunca hiçbir MCP sunucusu çağrılmadı. Jira için MCP bağlantısı olmadığından sprint planı CSV olarak hazırlandı |
| Skill | **1 kez çağrıldı, kullanılamadı** | S2'de görsel test için `claude-in-chrome` Skill'i çağrıldı; kullanıcı Chrome eklentisini kurmamayı tercih ettiği için **hiçbir tarayıcı işlemi bu Skill ile yapılmadı**. S0, S1, S3 ve S4'te Skill kullanılmadı. Görsel testler Playwright + Microsoft Edge ile yapıldı (bkz. §25) |
| Skill | **`dataviz` (S5, kullanıldı)** | Grafik kodu yazılmadan önce yüklendi. Ondan alınanlar: grafik türü seçimi (zaman serisi için yığılmış çubuk, karşılaştırma için yatay çubuk, tek sayılar için özet kutusu), tek eksen kuralı, sabit seri renkleri, lejant + tablo görünümü zorunluluğu, işaret ölçüleri. Skill'in **renk doğrulayıcı betiği** (`validate_palette.js`) iki renk çifti için çalıştırıldı (mavi/turuncu ve mavi/su yeşili: renk körlüğü ayrımı ΔE 26,6 ve 22,2, normal görüş 35,2 ve 23,0 → geçti; ikincil rengin beyaz zemindeki kontrastı 3:1'in altında → uyarı, bu yüzden her grafiğe tablo görünümü ve lejant eklendi). Koyu tema uygulamada olmadığı için koyu mod doğrulaması yapılmadı |

**Nihai liste (S6):** Projede gerçekten kullanılan tek Skill **`dataviz`**'dir (S5, grafik tasarımı ve renk doğrulaması). `claude-in-chrome` Skill'i S2'de bir kez çağrılmış ancak kullanıcı eklentiyi kurmadığı için **hiçbir işlem yapılmamıştır**. S6'da Skill veya MCP kullanılmadı. Hiçbir MCP sunucusu kullanılmadı. Kaynak: [`ai-development-log.md`](ai-development-log.md).

---

## 25. Yapay Zekâ Destekli Geliştirme Süreci

### 25.1. Kullanılan Araç

| Araç | Model | Kullanım şekli |
|---|---|---|
| Claude Code (Anthropic) – komut satırı ajanı | Claude Sonnet 5.5 | Gereksinim analizi, mimari önerisi, dokümantasyon, kod iskeleti, test ve hata ayıklama |

Claude Code'un S0'da kullanılan **yerleşik araçları**: dosya okuma/yazma/düzenleme, PowerShell komutları (paket kurulumu, Docker, test çalıştırma) ve kullanıcıya soru sorma aracı. Bunlar MCP sunucusu veya Skill değildir.

### 25.2. Çalışma Modeli: İnsan Karar Verir, YZ Önerir ve Uygular

1. **Analiz:** YZ mevcut dokümanı okur, eksik ve çelişkili noktaları listeler.
2. **Öneri:** YZ seçenekleri gerekçeleriyle sunar.
3. **Karar:** Teknoloji, mimari, iş kuralı ve kapsam kararlarını **ekip verir**. Örneğin backend için FastAPI seçimi, sponsor modeli, askıda öğün başvuru süreci ve suistimal limitleri ekip tarafından onaylanmıştır.
4. **Uygulama:** YZ onaylanan kapsamı uygular. Sprint dışı özellik eklemez.
5. **Doğrulama:** Her adım gerçek komutlarla test edilir (pytest, lint, build, uçtan uca istek). Sonuçlar olduğu gibi raporlanır.
6. **İnceleme:** YZ'nin ürettiği kod, diğer kodlar gibi pull request incelemesinden geçer.

### 25.3. Dürüstlük ve Sınırlar

- YZ çıktısı hatalı olabilir. Bu nedenle her çıktı testle doğrulanır ve ekip tarafından incelenir.
- Dokümanda doğrulanmamış istatistik ve kaynak kullanılmaz. Kaynaklar ekip tarafından doğrulanır (bkz. §2.0).
- Kesinleşmemiş bilgiler (ekip, tarih, maliyet) **VARSAYIM** olarak işaretlenir.
- Kullanılmayan araçlar kullanılmış gibi gösterilmez (bkz. §24).

### 25.4. S0'dan Örnekler

| Durum | YZ'nin katkısı | İnsan kararı |
|---|---|---|
| PDF'in 7.5'te kesik olduğunun tespiti | PDF metni çıkarıldı (`pypdf`), içindekilerle karşılaştırıldı | Eksik bölümlerin yeniden yazılması onaylandı |
| İlk teknoloji önerisi (NestJS/TypeScript) | Seçenekler sunuldu | Ekip FastAPI + React (JS) yığınını belirledi. Öneri buna göre değiştirildi |
| Veritabanı bağlantısının takılması | Yığın dökümüyle psycopg bağlantısında takıldığı bulundu, IPv6/IPv4 farkı tespit edilip düzeltildi | — |
| Durum modelindeki tutarsızlık (`AVAILABLE`, `CONFIRMED`) | Sadeleştirilmiş model önerildi | Onaylandı |

---

## 26. Kapsam Dışı Konular ve Gelecek Sürümler

| Özellik | v1.0 bölümü | Neden ertelendi |
|---|---|---|
| Push bildirim / anlık arz bildirimi | §11 | Ek altyapı (web push, servis çalışanı) gerektirir. İlk sürümde liste görünümü yeterli |
| Harita ile yemek keşfi | §12 | Tek kampüs pilotunda düşük katma değer |
| Sponsor paneli | §5.4 | Ödeme ve hesap yönetimi gerektirir. Veritabanı buna hazır (`sponsors.user_id`) |
| Öğrenci bağışı (askıda öğün oluşturma) | §4.2 | Ödeme altyapısı gerektirir |
| Ödeme entegrasyonu | §7.2 | Kapsam dışı (proje kararı) |
| Kampüs dışı anlaşmalı işletmeler | §1.2, §1.4 | Pilot sonrası ölçeklenme |
| Üniversite SSO/OBS entegrasyonu | §6.3 | Üniversite iş birliği gerektirir |
| Yemek görseli | §7.1 | Dosya depolama ve moderasyon karmaşıklığı |
| Öğrenci geri bildirimi / puanlama | §5.1 | Çekirdek akış önceliklendirildi |
| Native mobil uygulama | — | Mobil uyumlu web arayüzü ilk sürüm için yeterli |
| Yemek fazlası tahmini (makine öğrenmesi) | — | Önce gerçek veri birikmeli (§11 verileri buna temel olur) |

---

## 27. Sonuç

Dinamik Yemek İsrafı ve Askıda Öğün Ağı, gıda israfı ile öğrencilerin yemeğe erişim sorunu gibi birbirine bağlı iki kamusal sorunu tek bir dijital akışta buluşturur. Proje bir stok takip sistemi değildir. Gün sonunda **gerçekten kalan** yemeği, **doğrulanmış** öğrencilere **adil** ve **güvenli** biçimde ulaştıran ve ihtiyaç sahibi öğrencilere **onurlu** bir destek kanalı açan bir sosyal etki platformudur.

İlk sürüm bilinçli olarak dar tutulmuştur: ödeme, bildirim ve harita yoktur. Bu sayede çekirdek akış sağlam kurulabilir: anlık arz, 15 dakikalık rezervasyon, tek kullanımlık QR, Askıda Öğün havuzu ve ölçülebilir etki raporları. Ürettiği veriler hem üniversitenin üretim planlamasına hem de sponsorların şeffaf raporlamasına temel olacaktır.

---

## Ek A: v1.0 → v2.0 Değişiklik Kaydı

| # | Konu | v1.0 (PDF) | v2.0 | Gerekçe |
|---|---|---|---|---|
| A1 | Proje adı | Kampüs ve Şehir İçi Dinamik Yemek İsrafı & Askıda Öğün Ağı | Dinamik Yemek İsrafı ve Askıda Öğün Ağı | Kapsam DEÜ ile sınırlandı |
| A2 | Kapsam | Yemekhaneler + kampüs çevresi anlaşmalı işletmeler | Yalnızca DEÜ yemekhaneleri | Pilot odaklı ilk sürüm |
| A3 | Roller | 4 rol (sponsor dahil, giriş yapan) | 3 giriş yapan rol. Sponsor giriş yapmayan bir kayıt, verisini yönetici girer | Ödeme yok. Mimari ileride sponsor paneline uygun |
| A4 | Askıda öğün kaynağı | Öğrenci, destekçi veya sponsor | Yalnızca sponsor/destekçi (yönetici girer) | Ödeme altyapısı yok |
| A5 | Askıda öğün hak sahipliği | Tanımsız | Başvuru + yönetici onayı + geçerlilik süresi, geçmiş korunur | Proje kararı |
| A6 | Doğrulama | 4 yöntem değerlendirilebilir | CSV öğrenci listesi + üniversite e-postasına kod | Proje kararı |
| A7 | Rezervasyon süresi | Belirtilmemiş | 15 dakika, sonra otomatik iptal | Proje gereksinimi |
| A8 | Rezervasyon durumları | 7 durum (AVAILABLE, CONFIRMED, NO_SHOW dahil) | İlan: ACTIVE/SOLD_OUT/CLOSED. Rezervasyon: RESERVED/PICKED_UP/CANCELLED/EXPIRED + mazeret alanı | Tekrar eden ve yanlış seviyedeki durumlar ayrıştırıldı |
| A9 | Ödeme | İndirimli fiyat (tahsilat tanımsız) | Fiyat gösterilir ve kaydedilir. Ödeme ve kasada tahsilat kapsam dışı | Proje kararı |
| A10 | İndirim oranı | Görevli girer | Sistem ayarı (%60), backend hesaplar | Tutarlılık, suistimal önleme |
| A11 | Bildirim ve harita | Var (§4.1, §11, §12) | Gelecek sürüm | Gereksiz karmaşıklıktan kaçınma |
| A12 | Yemek görseli | Var | Gelecek sürüm | Dosya depolama karmaşıklığı |
| A13 | Suistimal kuralları | Başlık var, içerik yok | 1 aktif, günde 2, 30 günde 3 no-show → 7 gün, günde 1 askıda öğün. Yönetici değiştirebilir | Proje kararı |
| A14 | No-show düzeltme | Yok | Yönetici mazeret kabul edebilir, kayıt silinmez | Proje kararı |
| A15 | Porsiyon ağırlığı | Yok | `portion_weight_kg` (varsayılan 0,4 kg) | "Önlenen israf" ölçümü için gerekli |
| A16 | §7.5 son madde | "Görevli stok miktarını gün…" (kesik) | Porsiyon yalnızca artırılabilir, erken kapatma ve iptal kuralları eklendi | PDF kesik. **Geçici karar** olarak kabul edildi (07.12.2026); kesin gereksinim değildir |
| A17 | §8–§28 | Yalnızca içindekilerde başlık (metin yok) | Yeniden yazıldı (bkz. Ek B) | PDF kesik |
| A18 | Kayıt akışı (v2.0 → v2.1) | Kayıtta numara + parola; hesap `PENDING_VERIFICATION` | Kayıtta yalnızca numara; parola kod doğrulanırken belirlenir; hesap yalnızca doğrulamadan sonra oluşur | Başkasının numarasıyla önceden parola belirlenmesini engellemek (S1) |
| A19 | Durum alanları (v2.0 → v2.1) | PostgreSQL `ENUM` | VARCHAR + CHECK | Migration kolaylığı, aynı bütünlük (S1) |
| A20 | Öğrenci kişisel verisi (v2.0 → v2.1) | `users` tablosunda e-posta ve ad | Yalnızca `student_registry`'de | Kişisel veri tekrarının önlenmesi (KVKK, S1) |
| A21 | 15 dk sürenin başlangıcı (v2.2) | Rezervasyon anından | Teslim başlangıcından (teslim bitişini aşmaz) | Erken rezervasyonun teslim başlamadan dolmaması (S2, **onaya sunuldu**) |
| A22 | Tek aktif rezervasyon (v2.2) | Kısmi unique index | Öğrenci satırı kilidi + ayar | Limit yönetici tarafından değiştirilebilsin (S2) |
| A23 | Parola sıfırlama (v2.2) | Planda yok | S2'de eklendi | Ekip kararı |
| A24 | Yemekhane/atama/ayar API'si (v2.2) | S4 | API S2'de, arayüz S4'te | Görevlinin ilan girebilmesi için gerekli (S3'te ekip onayladı) |
| A25 | QR token üretimi (v2.3) | Rastgele token, yalnızca özet | Rastgele nonce + HMAC(SECRET_KEY) ile türetilen token; özet + nonce saklanır | QR'ın yeniden gösterilebilmesi; DB sızıntısı tek başına yetmez (S3) |
| A26 | Elle kod girişi (v2.3) | Yok | 8 karakterlik kısa kod + hatalı deneme sınırı | Kamera okuyamadığında teslimat (S3 gereksinimi) |
| A27 | Yanlış yemekhane hatası (v2.3) | 403 | 409 `wrong_cafeteria` | Görevlinin yetkisi değil QR'ın yeri hatalı; atanmamış yemekhane için 403 `not_assigned` ayrı |
| A28 | Uç nokta adı (v2.3) | `POST /staff/qr/verify` | `POST /staff/deliveries/verify` + `GET /staff/deliveries` | Teslimat kaynağı etrafında adlandırma (S4'te ekip onayladı) |
| A29 | Görevli teslimat yanıtı (v2.4) | Yemek adı ve fiyat (S3) | Yalnızca "TESLİM EDİN · 1 porsiyon · saat"; mesajlar türden bağımsız | Görevli askıda öğün desteğini ayırt edemesin (ekip kararı) |
| A30 | Askıda öğün zamanı (v2.4) | "Servis saatlerinde" (tanımsız) | Yemekhane servis aralıkları (TR saati); kod süresi aralık bitişini aşamaz | Ekip kararı |
| A31 | Görevli hesabı oluşturma (v2.4) | Seed betiği | Yönetici paneli; parolayı görevli "Parolamı unuttum" ile belirler | Parolanın düz metin dolaşmaması |
| A32 | Askıda öğün hakkı ve havuz (v2.4) | Onay sonrası hak | Onay öğün ayırmaz; öğün talepte ayrılır; iade kuralları §9.5 | Ekip kararı: iade kuralları açıkça tanımlansın |
| A33 | No-show yaptırımının kapsamı (v2.5) | "Rezervasyon yasağı" | Yalnızca **indirimli** rezervasyon; Askıda Öğün etkilenmez | Ekip kararı (S5) |
| A34 | Önlenen israf (v2.5) | Tek "tahmini kg" | Ölçülmüş ve tahmini kg ayrı; yalnızca teslim edilen indirimli porsiyon; askıda öğün hariç | Ekip notu: tartım verisiyle tahmin karıştırılmasın (S5) |
| A35 | PDF rapor (v2.5) | Belirtilmemiş | Tarayıcı yazdırma ile PDF; sunucu PDF kütüphanesi yok | Gereksiz bağımlılıktan kaçınma (S5) |
| A36 | IP hız sınırı ve anonimleştirme işi (v2.5) | S6 / tanımsız | S5'te uygulandı | Ekip S5 kapsamına aldı |
| A37 | `/health/db` yanıtı (v3.0) | Sürüm ve saat dilimi | Yalnızca `DEBUG=true` iken | Bilgi sızıntısı (S6 güvenlik denetimi) |
| A38 | Hata yanıtı biçimi (v3.0) | Yalnızca uygulama hataları | 404/405/500 dahil tümü `{detail, code}` | Tutarlılık, sızıntı önleme (S6) |
| A39 | Yönetici listeleri (v3.0) | Sabit üst sınır (sessiz kesme) | `limit`/`offset` sayfalama + arayüzde sayfa düğmeleri | Veri büyüdükçe kayıp görünmemesi (S6) |
| A40 | Görevli paneli sekmesi (v3.0) | Bellekte | Adreste (`?sekme=`) | Yenilemede korunur; yönetici paneliyle tutarlı (S6) |

## Ek B: v1.0 İçindekiler Eşlemesi

v1.0 içindekilerinde bulunan ancak metni PDF'te yer almayan başlıkların v2.0'daki karşılıkları:

| v1.0 başlığı | v2.0 karşılığı |
|---|---|
| 8. Askıda Öğün Sistemi | §9 |
| 9. QR Kodlu Teslimat Sistemi | §8 |
| 10. Suistimal Önleme ve Adil Kullanım | §10.1–10.2 |
| 11. Anlık Arz ve Bildirim Sistemi | §2.3 (anlık arz), §26 (bildirim) |
| 12. Harita ve Yemek Keşif Sistemi | §26 |
| 13. Yönetim Panelleri | §5.5 |
| 14. Kullanıcı Senaryoları | §12 |
| 15. Sistem Mimarisi | §14 |
| 16. Veritabanı Tasarımı | §15 |
| 17. API Tasarımı | §16 |
| 18. UI/UX Tasarımı | §14.4 |
| 19. Güvenlik ve KVKK | §10.3–10.4 |
| 20. İstatistik ve Veri Analizi | §11 |
| 21. İş Modeli ve Sürdürülebilirlik | §22 |
| 22. Sosyal Etki ve Performans Metrikleri | §11 |
| 23. İş Kuralları | §7, §8.3–8.4, §9, §10.1 |
| 24. Hata Senaryoları | §8.5 |
| 25. Test Stratejisi | §23 |
| 26. Geliştirme Yol Haritası | §19, §20 |
| 27. Gelecekte Eklenebilecek Özellikler | §26 |
| 28. Sonuç | §27 |
