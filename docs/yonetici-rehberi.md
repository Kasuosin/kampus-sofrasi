# Yönetici Rehberi

Yönetim paneli: `/yonetici` (yalnızca **yönetici** rolü). Seçili sekme adreste tutulur (`?sekme=raporlar` gibi); bağlantı paylaşılabilir ve yenilemede korunur. Tüm saatler Türkiye saatidir. Her önemli işlem **işlem geçmişine** (audit log) kim, ne zaman ve hangi IP'den yaptı bilgisiyle yazılır; kayıtlar uygulamadan değiştirilemez.

> Veri yüklenemezse sekmede Türkçe hata mesajı ve **Tekrar dene** düğmesi görünür.

## 1. Özet

Anlık durum: toplam bağış (TL, adet, öğün), havuzdaki kullanılabilir/ayrılmış/dağıtılan öğün, bekleyen başvurular, yemekhane bazlı ve son 6 ayın dağıtımı. **İndirimli yemek ve Askıda Öğün her zaman ayrı sayılır.**

## 2. Raporlar

1. **Dönem** (son 7/30 gün, bu ay, son 90 gün, son 12 ay veya özel aralık), **yemekhane** ve **gruplama** (gün/hafta/ay) seçin. Günlük gruplama en fazla 92 gün, rapor en fazla 366 gün içindir.
2. Özet kutuları: önlenen israf (kg), teslim edilen porsiyon, kurtarma oranı, teslim alınmayan.
3. Grafikler: teslim edilen porsiyon (indirimli + askıda öğün), önlenen israf (ölçülmüş + tahmini kg), yemekhane karşılaştırması. Her grafikte **Tablo** düğmesi verileri tablo olarak gösterir.
4. **CSV indir**: Türkçe Excel uyumlu dosya (kişisel veri içermez; indirme kaydedilir).
5. **Yazdır / PDF**: tarayıcının yazdırma penceresinde hedef olarak **PDF olarak kaydet**'i seçin.

**Önlenen israf nasıl okunmalı?**

- Yalnızca **teslim edilen indirimli** porsiyonlar sayılır. Askıda öğünler ve teslim alınmayan rezervasyonlar **dahil değildir**.
- kg = teslim edilen porsiyon × o ilanın porsiyon ağırlığı.
- **Ölçülmüş kg** görevlinin tarttığı ilanlardan, **tahmini kg** ağırlık girilmemiş ilanlarda varsayılan ağırlıktan (0,4 kg) gelir. Tahmini değer **gerçek tartım değildir** ve raporlarda böyle etiketlenir. Daha doğru rapor için görevlileri tartım girmeye teşvik edin.

## 3. Başvurular (Askıda Öğün)

1. Durum filtresiyle (bekleyen, onaylanan, reddedilen, süresi dolan, tümü) listeleyin. Liste 50'şerli sayfalıdır ve **gerekçe metnini göstermez**.
2. **İncele** ile gerekçeyi açın. **Her görüntüleme kayıt altına alınır**; yalnızca gerektiğinde açın.
3. **Onayla:** geçerlilik bitişi varsayılan olarak **akademik dönem sonudur** (Ayarlar); isterseniz değiştirin (geçmiş tarih girilemez). İsteğe bağlı not öğrenciye gösterilir.
4. **Reddet:** isteğe bağlı not öğrenciye gösterilir. Öğrenci yeniden başvurabilir.

Onay öğün ayırmaz; öğün, öğrenci kod oluşturduğunda havuzdan ayrılır. Geçerlilik bitince onay otomatik olarak "süresi doldu" olur. Reddedilen veya süresi dolan başvuruların gerekçe ve karar notu **saklama süresi** (varsayılan 365 gün) sonunda otomatik silinir; durum ve tarihler istatistik için kalır.

## 4. Askıda Öğün havuzu

- **Bağış ekle:** sponsor (veya anonim), öğün sayısı (1–10.000), isteğe bağlı tutar (TL), not ve tarih. Bağış kaydedildiği anda havuza o kadar öğün eklenir. Bağışlar 50'şerli sayfalanır.
- **Sponsor ekle:** bireysel/kurumsal; "anonim" işaretlenirse adı listelerde gösterilmez. Sponsorlar sisteme giriş yapmaz.
- Havuz kutuları: **kullanılabilir**, **aktif kodda ayrılmış** (süresi dolarsa havuza döner) ve **dağıtılan**.

## 5. Yemekhaneler

- **Ekle / düzenle:** ad benzersizdir. Yemekhaneler **silinmez**, geçmiş kayıtlar korunsun diye **pasifleştirilir**.
- **Servis saatleri:** her gün için aynı aralıklar (en fazla 6, çakışamaz). Askıda öğün kodu yalnızca bu aralıklarda oluşturulabilir.
- **Görevli atama:** görevli yalnızca atandığı yemekhanede ilan açabilir ve teslimat yapabilir.

## 6. Kullanıcılar

**Görevliler**
- **Görevli oluştur:** ad, e-posta ve yemekhaneler. Parola belirlenmez; görevli giriş sayfasındaki **Parolamı unuttum** ile kendi parolasını belirler.
- **Düzenle**, **Geçmiş** (kullanıcının işlem kayıtları), **Askıya al** (gerekçe zorunlu; tüm oturumlar anında kapanır) ve **Aktifleştir**.

**Öğrenciler**
- Numara, ad veya e-posta ile arayın (ilk 100 sonuç; aradığınızı göremiyorsanız aramayı daraltın).
- **No-show** paneli: son 90 günün teslim alınmayan rezervasyonları ve kısıtlama geçmişi.
  - **Mazeretli say:** hatalı bir kaydı gerekçeyle sayaçtan düşürür. Kayıt silinmez; iki kez düzeltilemez.
  - **Kaldır:** aktif kısıtlamayı gerekçeyle kaldırır. Mazeret, mevcut kısıtlamayı **otomatik kaldırmaz**; gerekiyorsa ayrıca kaldırın.
- Öğrenci hesapları kayıtla oluşur; öğrenci listede pasifleşirse erişimi hemen kesilir.

## 7. Ayarlar

Değişiklikler **uygulama yeniden başlatılmadan** hemen geçerlidir. Birden fazla ayar birlikte kaydedilir; biri geçersizse hiçbiri yazılmaz.

| Ayar | Varsayılan | Geçerli aralık |
|---|---|---|
| İndirim oranı (%) | 60 | 0–90 (yalnızca yeni ilanlara uygulanır) |
| Rezervasyon geçerlilik süresi (dk) | 15 | 5–60 |
| Günlük rezervasyon limiti | 2 | 1–10 |
| Aynı anda aktif rezervasyon | 1 | 1–3 |
| Varsayılan porsiyon ağırlığı (kg) | 0,4 | 0,05–2,0 (tahmini kg için) |
| No-show sayım penceresi (gün) | 30 | 7–180 |
| Kısıtlama için no-show sayısı | 3 | 1–10 |
| Kısıtlama süresi (gün) | 7 | 1–60 |
| Günlük askıda öğün limiti | 1 | 1–3 |
| Başvuru gerekçesi saklama süresi (gün) | 365 ⚠️ geçici varsayım | 30–1095 |
| Akademik dönem sonu | 31.01.2027 ⚠️ varsayım | geçmiş tarih olamaz |

**Öğrenci listesi (CSV):** üniversitenin öğrenci listesi buradan yüklenir (sütunlar: `student_no, full_name, email, is_active`).
1. Önce **deneme modu** ile yükleyin: hiçbir şey yazılmaz, eklenecek/güncellenecek satırlar ve hatalar (satır numarasıyla) raporlanır.
2. Rapor temizse deneme modunu kapatıp yükleyin. Hatalı satır varsa **hiçbir satır yazılmaz** (ya hep ya hiç).
3. "Listede olmayanları pasifleştir" seçilirse dosyada bulunmayan öğrenciler pasifleşir ve erişimleri kesilir.

> ⚠️ Gerçek öğrenci listesi yalnızca **üretim** ortamına yüklenmelidir; geliştirme ve test ortamlarında sahte veri kullanılır.

## 8. İşlem geçmişi

Tüm işlemler 50'şerli sayfalanır; işlem türüne göre filtrelenebilir. **Yalnızca şüpheli işlemler** kutusu şunları gösterir:

| Kayıt | Anlamı |
|---|---|
| İstek sınırı aşıldı (IP) | Bir IP adresi giriş, kayıt, rezervasyon vb. sınırını aştı (engelleme dönemi başına bir kayıt) |
| Hesap kilitlendi | Bir hesapta art arda 5 hatalı giriş |
| Şüpheli oturum (token tekrar kullanımı) | İptal edilmiş oturum anahtarı tekrar kullanıldı; kullanıcının tüm oturumları kapatıldı |
| Şüpheli: çok sayıda geçersiz okutma | Bir görevli 5 dakikada 30 hatalı QR okuttu |
| No-show kısıtlaması uygulandı | Bir öğrenci 30 günde 3 rezervasyonu teslim almadı |

## 9. Gizlilik ilkeleri (özet)

- Öğrenci numarası başka öğrencilere ve görevliye gösterilmez. Görevli, askıda öğünü indirimli yemekten ayırt edemez.
- Başvuru gerekçelerini yalnızca gerektiğinde açın; her görüntüleme kaydedilir.
- Raporlar ve CSV kişisel veri içermez.
- Ayrıntı: [PROJECT_DOCUMENTATION.md §10.4](PROJECT_DOCUMENTATION.md).
