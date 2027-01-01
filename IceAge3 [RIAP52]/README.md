# Ice Age 3: Dawn of the Dinosaurs Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Ice Age 3: Dawn of the Dinosaurs |
| Title ID | `RIAP52` |
| Bölge | PAL |
| WBFS klasörü | `IceAge3 [RIAP52]` |
| Kaynak imaj | `E:\wbfs\IceAge3 [RIAP52]\RIAP52.wbfs` (3752 MiB) |
| Veri dosyası sayısı | 97 |
| Durum | Kısmi — yerel İngilizce metin ve Türkçe glif yaması, HATA 0; İngilizce Wii güvenlik ekranları ve HOME hazır; diğer gömülü görseller/cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 11, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RIAP52.txt`](../raporlar/dosya-listeleri/RIAP52.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RIAP52.xml` ve `riivolution/RIAP52/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- Eurocom GEOM yerel biçimi çözüldü. `Filelist.bin` 356 adet 28 baytlık kayıt ve şifrelenmiş dosya adı tablosu içerir; `Filelist.000` 520.794.112 bayttır. `text.edb` (1.625.536 bayt) US ve UK İngilizce (0x0801 ve 0x0803), toplam 3.354 fiziksel metin ve 1.375 tekil kayıt içerir. Tümü incelendi, 1.299 çevrildi; 76 özel isim, kontrol kodu, telif veya değişmez değer özgün kaldı. 2.712 fiziksel metin değişti.
- Türkçe metinler `ceviri/metin.csv` içinde; UTF-16BE, yer tutucular, özel denetim kodları, gerçek satır sonları ve \n işaretleri korunur. Metinler native bölüm ve pointer dizileriyle yeniden oluşturulur; kesme yapılmaz. Diğer dil bölümlerinin içerik baytları, anahtarlar ve etiketler değişmez.
- İki yazı tipi (512×256 GX IA8) içinde 12 gerçek Türkçe glif (ğĞıİşŞ) eklendi, 12 yerel ÇÖÜçöü glifi doğrulandı. Sayı amaçlı üç font aynen korundu. Özgün glif metrikleri ve yeni glif dikdörtgenleri dışındaki her bayt doğrulandı. Kullanılan tüm görünür çeviri karakterlerinin her iki fontta bulunduğu doğrulanır.
- Riivolution, 520 MB ortak arşivin tamamını kopyalamak yerine `Filelist.bin` içindeki yalnız iki alanı günceller; fontu eski aralığında (856.064 bayt) yamalar ve yeniden oluşturulan metni arşiv sonuna taşır. Eski son sektör aynen korunur. Toplam yama 2.515.584 bayttır. Diğer varlıklar, ses/müzik ve video değişmez.
- Orijinal ses arşivleri tamamen MUSX biçimindedir; bunlar değiştirilmedi. Video içinde gömülü altyazı/görsel yazı bu yamaya dahil değildir.
- Ayrı doğrulayıcı: **HATA 0**. Gerçek Wii/Dolphin oyun çalıştırma testi yapılmadı.

## Yeniden üretme

WIT ile yalnız `Filelist.bin`, `Filelist.000` ve `sys/fst.bin` dosyalarını DATA bölümünden `%LOCALAPPDATA%/Temp/opencode/wii/RIAP52/kaynak` altına çıkarın. Büyük arşiv kalıcı olarak tutulmak zorunda değildir; `kaynak/parts` altındaki beş kesin kaynak aralığı da okunabilir. `araclar/yama_uret.py` SHA-256 ile doğrulanmış kaynakları kabul eder. Özgün WBFS dosyasına hiçbir zaman yazılmaz.

    python -B araclar/yama_uret.py --strict
    python -B araclar/dogrula.py

`araclar/edb_codec.py` native metin ayrıştırıcısını ve CSV dışa aktarımını, `araclar/font_native.py` native yazı tipi dönüşümünü içerir. Mevcut CSV'lerin üzerine yeni dışa aktarım yapılmaz. Son çıktı hash'leri `raporlar/yerel_durum.json` içinde yer alır.

HOME yerel Türkçe: 8 uyarı/14 I4 etiket/4 yeni RFNT glifi; 6 hedef2.955.456B. Bağımsız kaynak ve ana oyun doğrulaması HATA 0; diğer diller/üyeler, önceki oyun yaması korunur. Cihaz testi bekliyor.

## Wii güvenlik ekranları

`wiistrap.edb`, Filelist.000 içindeki 512.247.808 bayttan başlayan 4.212.448 baytlık GEOM nesnesidir. 0x08030002 özgün İngilizce bölümünün dört 512×512 GX CMPR dokusu, iki gerçek Wii güvenlik ekranını (A/B) oluşturur. İki ekranın toplam dört metin alanı yerelleştirildi: oyuncu çevresindeki boş alan/bağlantı kancası ve üç satırlı bilek kayışı/kumanda/kılıf uyarısı. `ceviri/strap.csv` kaynak EN ve düzenlenebilir TR metinlerini içerir; diğer beş dil bölümü korunur.

Metin blokları özgün güvenlik alanlarında, kaynak boş arka plan bloklarından yararlanılarak güncellendi. 512, 256, 128, 64 ve 32 piksel mip seviyelerinde sırasıyla 4.753/2.115/553/113/25 native CMPR bloğu değişti (7.559 blok); 16→1 piksel okunamayan ve resimle karışan mip seviyeleri aynen korundu. El, kumanda, oklar, logo ve metin dışı tüm yerel bloklar, GEOM başlıkları, kaynak dil bölümleri ve sektör dolguları aynıdır. Yeni `Filelist.000.strap` parçası 2 KiB hizalı 704.512 bayt; arşiv boyutu ve Filelist.bin önceki yamayla aynıdır.

`araclar/strap_codec.py` formatı; `strap_native.py` üretimi; `strap_dogrula.py` kaynak, CSV, mip ve her CMPR bloğunun bağımsız doğrulamasını sağlar. Kompakt özgün kaynak dilimi `kaynak/parts/1e884800_004046e0.bin`, SHA-256 `18c0065bdc9b55f394ef9d2841d44517f9526d09bfe5a9163cf13e9aaabf8ba4` (tam Filelist.000 yokken de yeniden üretilebilir). Toplam 7 yama hedefi, 3.659.968 bayt; ana metin 1.375/1.375 incelendi, 2.712 fiziksel değişiklik, 24 glif, HOME 8/14/4, **HATA 0**. Ses/müzik/video değişmez. Cihaz testi bekliyor.

## Ek HUD raster denetimi

Orijinal Filelist.000 arşivinde font dışındaki 14 HUD GEOM nesnesinin bütün bölümleri incelendi: 402 native doku kaydı (330 CMPR, 30 RGBA8, 27 IA8, 15 RGB5A3). 401 okunabilir görsel temas sayfasında kontrol edildi; tek küçük doku 12 piksel altında. HUD menü kaynaklarındaki şirket/oyun logoları, tasarım eskizlerine gömülü anotasyonlar, sayı/simgeler, donanım resimleri, oyun fotoğrafları ve zeminler dışında yeni ayrıştırılabilir İngilizce arayüz metni bulunmadı. Bu nedenle yeni grafik değişikliği yapılmadı. Tüm beş mevcut kompakt kaynak dilimi yeni salt-okunur WBFS çıkarımıyla byte-byte eşleşti. Bağımsız tekrar doğrulama: 7 hedef / 3.659.968 bayt, **HATA 0**.

## 30.12.2026 yerel menü redaksiyonu

- Kaynak EDB içindeki 11 dil bankası (14 bölüm/dil; yalnız US/UK İngilizce hedef, Fransızca/Almanca/Hollandaca karşılıkları) karşılaştırıldı. 18 menü, bölüm adı ve kayıt etiketi düzeltildi; önceki yama ile 43 fiziksel İngilizce değer değişti, kalan 3311 İngilizce kayıt ve diğer diller, kontrol etiketleri, telif/jenerik, ses/müzik/video ve görseller aynen.
- Tam üretim `python -X utf8 -B araclar/yama_uret.py --strict` ve bağımsız `python -X utf8 -B araclar/dogrula.py` HATA 0. Yalnız Filelist.000.text gerçek yama payloadı değişti (1.632.256 B, SHA256 c2b807e80d02406b145e3fbf4ba72db47888429efe327c4d3e0b40a1b8aa2ac3), diğer altı hedef ve XML byte-exact. 1375 benzersiz/3354 fiziksel, 1299 kaynak-farklı tekil/2712 fiziksel; 24 glif; 7 hedef 3.659.968 B. Cihaz testi yapılmadı.


## 31.12.2026 kaynak kontrol kodu ve menü redaksiyonu

- 33 CSV satırında kaynakta tek ters eğik çizgiyle kodlanan satır sonu belirteçleri fazladan ters eğik çizgi içeriyordu. Özgün 60 tekil / 103 fiziksel belirteç, toplam 58 fiziksel mesajda aynen geri yüklendi. Ayrıştırıcı artık tam ters eğik çizgi dizisini kontrol eder; bağımsız doğrulama da yeniden oluşturulan fiziksel mesajlarda kaynakla tam belirteç eşitliğini denetler.
- Kaynak US/UK İngilizce ve aynı anahtarlı Fransızca/Hollandaca ile karşılaştırılan 28 normal menü, bölüm ve görev etiketi (60 fiziksel mesaj) tutarlılaştırıldı. Müzik, ses ve video içeriği değiştirilmedi.
- Tam üretim ve bağımsız doğrulama **HATA 0**. 1375 tekil / 3354 fiziksel; 1300 çevrilen tekil / 2714 fiziksel; 24 glif; 7 hedef / 3,659,968 B. Filelist.000.text 1,632,256 B, SHA-256 f5e1a24d6928708bd09d50f7a728a9eb7922a6b2da3b33f47321dee248aa380d. Cihaz testi yapılmadı.

31.12.2026: native HOME metin ve RFNT glif PNG girdileri, ROM kaynak/target SHA, format, ROI, metrik ve üretim aracı `varliklar/sdk_home` altında kaydedildi. Mevcut HOME çıktıları byte-exact, bağımsız native mask denetimi HATA 0.

31.12.2026: 4 gerçek gray/blue text-only pre-CMPR ROI PNG, kaynak ekran SHA ve native geometri planıyla `varliklar/strap_native` altında; tam önceki strap sparse byte-exact, bağımsız HATA0.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/metin.csv` eski 5 numaralı yapay parçanın 1.375 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.
