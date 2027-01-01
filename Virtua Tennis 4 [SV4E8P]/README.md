# Virtua Tennis 4 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Virtua Tennis 4 |
| Title ID | `SV4E8P` |
| Bölge | USA |
| WBFS klasörü | `Virtua Tennis 4 [SV4E8P]` |
| Kaynak imaj | `E:\wbfs\Virtua Tennis 4 [SV4E8P]\SV4E8P.wbfs` (1502 MiB) |
| Veri dosyası sayısı | 89 |
| Durum | Planlandı — dosya taraması yapıldı, ayrıntılı inceleme bekliyor. |
| Aday dosyalar | font (brfnt/bfn): 20, U8 arşivi (.arc): 3, metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/SV4E8P.txt`](../raporlar/dosya-listeleri/SV4E8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SV4E8P.xml` ve `riivolution/SV4E8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Özgün 1.047.074.681 baytlık `resource.bin` arşivindeki 14.246 indeks
kaydı çözüldü. Sondaki sıkıştırılmış indeks, dosya konumları, sıkıştırma
bayrağı ve boyutları doğrulanmıştır. XML2/STO ağacında etiketler, öznitelikler,
sözlük başvuruları, değişken uzunluklu sayılar ve metinler ayrı ayrı okunur.
Yama yalnız İngilizce seçiliyken Türkçe metinleri gösterir; diğer diller,
ses/müzik ve oyun mantığı değiştirilmez.

## Teknik çeviri ve üretim

- `ceviri/metin.csv`: 6.236 tekil, 14.171 çalışma zamanı metin kaydı
  (oyuncu adları, sayılar, kodlar ve ölçüler dahil); EN ve mevcut diğer diller,
  kaynak bağlamı ve TR sütunu.
- `ceviri/home.csv`: HOME ve kayıtsız HOME ekranlarındaki 8 İngilizce istem.
  Kaynak tablodaki diğer 9 dil sütunu ve satır sonları korunur.
- `ceviri/home_grafik.csv`: 14 HOME düğme/başlık görseli.
- Beş aktif SFO yazı tipi: 6 eksik Türkçe glif (ĞİŞğış) orijinal glif
  biçimlerine uygun yeni GX I4 sayfaya eklendi. Önceden bulunan altı Türkçe
  glif ve diğer tüm karakterler/atlas sayfaları korunur. HOME RFNT fontunda
  gerekli dört ek glif üretilir; tüm glifler görsel olarak incelendi.
- 23 oyun stili etiketi ile Kondisyon raster etiketi, orijinal Türkçeleştirilmiş
  SFO fontundan gerçek RGB5A3 TPL biçiminde üretilir.
- Orijinal arşivin 32 KiB hizalı son bölümüne eklenen kompakt yama, değiştirilmiş
  girdileri ve yeni indeksi içerir. Arşivin diğer 1 GB'lık kısmı kopyalanmaz.
  Çalışma kaynağı için SHA-256 kontrolü; çeviri tabloları, önceki çıktı ve
  kaynak sürümü denetimi uygulanır.

Üretim ve bağımsız doğrulama için (Windows, Python 3 ve Pillow):

```powershell
python -X utf8 -B ..raclar\wii_cek.py --id SV4E8P --kural "+/files/resource.bin" --yeniden
python -X utf8 -B araclar/yama_uret.py
python -X utf8 -B araclar/dogrula.py
```

`araclar/format.py` sıkıştırma ve ağaç ayrıştırıcısı, `font.py` ve
`grafik.py` yazı tipleri/raster etiketleri, `home.py` HOME kaynakları için
kullanılır. Tekil çeviri tablolarını dışa aktarma işlevi var olan CSV'leri
ezmez. CSV'deki eski `baglam` değeri COMMON tablasında kaynak satır indeksidir;
üretimde oyuncu grupları doğrudan doğrulanmış ağaca göre ele alınır.

Bağımsız doğrulama: 14.171 çalışma zamanı metni, 6.236 tekil kayıt,
7.384 değişen metin, 59 arşiv girdisi, **HATA 0**. `resource.bin.tail`
3.830.400 bayttır. Fiziksel Wii / Dolphin çalışma zamanı testi yapılmamıştır. Wii MotionPlus eğitim videolarının kendileri ve başka gömülü raster yazılar bu metin yamasının dışında bırakılmıştır. MotionPlus menüleri ve WiiStrap güvenlik görselleri aşağıdaki aşamalarda çevrilmiştir. USA sürümünün İngilizce seçeneği
hedeflenir; disk imajı veya oyun kaynağı dağıtılmaz.

## Wii MotionPlus eğitim arayüzü (29.12.2026)

- Orijinal `/sys/mpls_movie/player.dol` içindeki üç BMG kaydı (FR, ES, EN) bağımsız ayrıştırıldı. İngilizce BMG 0x167460 konumunda, 5984 bayt, 153 fiziksel kayıt / 36 dolu metin (33 Türkçe, 2 tarih ve 1 marka aynen). Disk uyarıları, kumanda bağlantısı ve kalibrasyon videoları menüsü, kullanım kılavuzu, onay/iptal düğmeleri çevrildi. BMG INF1 kayıt sırası, 8 bayt öznitelik, MID1, 0x1A renk kontrol kodları, A düğmesi U+E042 ve satır sonları korundu. DAT1 havuzu aynı sabit bölgeye yeniden paketlenir; DOL boyutu sabit, EN BMG dışında tüm baytlar aynen, FR/ES BMG değişmez.
- Gerçek per-language BRFNT alt kümeleri (en/us iki yüz) 12 Türkçe harfin hiçbirini içermiyordu. Aynı oyundaki 20 küçük orijinal yerel fonttan gerekli temel karakterler alınarak toplam 96 yeni eşleme eklendi (48 Türkçe glif, 48 gerekli temel/UI harfi), dört yüzün tümü 12/12 Türkçe. Eski 193 eşleme kimliği, piksel, ilerleme ve metrik birebir. EN/US font kaynakları 51→73, 46→73, 51→72, 45→71. Arayüz metni dışındaki videolar, sesler, grafikler ve diğer diller değiştirilmedi.
- `ceviri/motionplus.csv` düzenlenebilir EN/FR/ES/TR kaynak tablosu. `araclar/motionplus_baseline.json` DOL ve 20 özgün fontun SHA256 değerleri, önceki `resource.bin.tail` ve manifest hash'i. `python -X utf8 -B araclar/yama_uret.py --motionplus-only` yalnız beş FST hedefini üretir; mevcut 3.830.400 baytlık resource.bin kuyruğu ve manifest aynen. `python -X utf8 -B araclar/dogrula.py --motionplus-only` / `python -X utf8 -B araclar/motionplus_dogrula.py` bağımsız denetim HATA 0. 5 yeni hedef 1.847.288 bayt; tüm 6 hedef 5.677.688 bayt. Cihaz/Dolphin testi henüz yapılmadı.
- Kaynak dosyalar için yalnız küçük gerekli dosyaları çıkarın (resource.bin gerekmez):

```powershell
wit extract "E:\wbfs\Virtua Tennis 4 [SV4E8P]\SV4E8P.wbfs" --DEST "$env:LOCALAPPDATA\Temp\opencode\wii\SV4E8P\mpls-source" --files "+*sys/mpls_movie/player.dol" --files "+*sys/mpls_movie/font/*/wbf*.brfnt"
python -X utf8 -B araclar/yama_uret.py --motionplus-only
python -X utf8 -B araclar/dogrula.py --motionplus-only
```


## WiiStrap güvenlik ekranları (30.12.2026)

- Resource.bin arşivindeki kaynak İngilizce iki 512×512 GX CMPR güvenlik dokusu, varsayılan İngilizce yedek ve açık ENG I_ADV_WiiStrap_MI{,__ENG}.{afp,afr} girdilerinde doku SHA256 değerleriyle birebir eşleşti. İki farklı sağ gövde metni ve ortak üç satırlı mavi güvenlik metni yerel görsellerden doğrulanıp Türkçeleştirildi. 3 benzersiz / 4 fiziksel yazı bölgesi (2 özgün doku), 4 arşiv girdisi / 8 fiziksel doku. 3.893 benzersiz / 15.572 fiziksel 4×4 CMPR alt bloğu değişti, diğer bloklar, TPL ve AFP/AFR başlık/tabloları, Nintendo logosu, kumanda/el çizimleri ve diyagramlar birebir korundu. Açık FRA/GER/ITA/JPN/SPA/NLD kaynakları, videolar, ses ve müzik değiştirilmedi.
- ceviri/strap.csv düzenlenebilir EN/TR ve bölge/biçim ölçüleri, araclar/strap_native.py ve araclar/strap_dogrula.py ana üretim/doğrulamaya bağlı. Tam arşivin kaynak SHA256 kontrolü sonrası yalnız dört yeni kaynak girdisi önceki 59 arşiv yama girdisinin sonuna eklenir; Git HEAD bağımsız denetiminde önceki 59 girdinin manifest kayıtları ve 3.047.946 bayt önceki paketli veri ön eki aynı. Beş MotionPlus hedefi ve XML'de resource.bin uzunluğu dışındaki tüm öznitelikler birebir.
- Tam python -X utf8 -B araclar/yama_uret.py ve python -X utf8 -B araclar/dogrula.py HATA 0: 14.246 indeks girdisinden 63 yama girdisi, önceki 14.171 çalışma zamanı metni / 6.236 tekil / 7.384 değişiklik korunur. Kaynak arşiv kuyruğu 4.897.728 bayt; SHA256 1ca703877ad9bd2d1a6807a6b9b850acbd9f5fa7a665a5fb85d7ab6c8f353b79. Tüm 6 disk hedefi toplam 6.745.016 bayt. MotionPlus tek başına üretim/doğrulama yeni arşiv kuyruğu manifestini değiştirmeden kullanılabilir. Cihaz/Dolphin testi yapılmadı.

## 30.12.2026 tenis terimleri ve sistem menüsü redaksiyonu

- Kaynak Fransızca/Almanca karşılıklarıyla 44 İngilizce çalışma zamanı dizesi iyileştirildi: gösteri maçı, servis karşılama/servis kırma istatistikleri ve kayıt/menü onay soruları. Önceki yamada 7 STO ve 6 XML olmak üzere 13 yerel üye; 81 STO + 80 XML fiziksel değer değişti. Diğer 50 yamalı arşiv üyesinin çalışma zamanı ve sıkıştırılmış verisi aynı, kaynak diğer 14.183 indeks kaydı dokunulmadan kaldı. XML öznitelik yapısı ve STO etiket/sözlük/yer tutucuları korundu. 5 MotionPlus hedefi, fontlar, grafikleri, güvenlik ekranları ve ses/müzik/video kaynakları değişmedi.
- Geçici dizinde tam üretim/bağımsız HATA 0 sonrası yalnız üç dosya (manifest, arşiv kuyruğu, XML) güncellendi. 14.171 çalışma zamanı metni /6.236 benzersiz /7.384 kaynak-farklı /63 arşiv girdisi. Kuyruk 4.899.072 B, toplam 6 FST 6.746.360 B; SHA256 ee02cc6f7387ccbff2f22c6d6b70b18904130b30021d35b5617c89ac2f8936bf. Cihaz testi yapılmadı.

## 31.12.2026 Dünya Turu ve çevrim içi menü redaksiyonu

- 45 tekil Türkçe dize EN kaynak düğümleri ve aynı yoldaki FRA/GER karşılıklarıyla doğrulanıp doğallaştırıldı (Dünya Turu, onay/iptal, oyuncu ve kulüp binası, yardım etkinliği, maç/başarı unvanları). 68 STO + 62 XML fiziksel kullanım, 7 arşiv üyesi; kontrol belirteçleri, diğer 56 üyenin sıkıştırılmış içeriği, tüm font/ grafik/ MotionPlus verisi değişmedi.
- Tam geçici üretim ve bağımsız doğrulama HATA 0; 63 arşiv girdisi, kuyruk 4899744 B, SHA256 b053bf9837d8c71a6010b5ca1c55cb06756ec7f0b066a819320974aacb0613af, toplam 6 FST hedefi 6747032 B. Fiziksel Wii/Dolphin testi yapılmadı.

31.12.2026: varliklar/native/ içinde 5 SFO fontu/30 I4 glif PGM, HOME+4 MotionPlus RFNT/100 glif PGM, 24 RGB5A3 yazı alfa ROI, 14 HOME I4 etiket ROI ve 4 korunan art blokları delikli CMPR STRAP ROI PNG, toplam 172 gerçek düzenlenebilir girdi. Kaynak SHA/native metric/slot/ROI/palet planlı; normal üretici girdileri kullanır, eski 6 FST / 6.747.032 B içerik korunur, tam HATA 0. Büyük özgün arşiv yeniden çıkarılmadı; yama/çeviri/medya değişmedi.

Çeviri tabloları: `ceviri/metin.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.
