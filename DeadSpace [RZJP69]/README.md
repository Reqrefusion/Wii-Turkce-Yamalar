# Dead Space: Extraction Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Dead Space: Extraction |
| Title ID | `RZJP69` |
| Bölge | PAL |
| WBFS klasörü | `DeadSpace [RZJP69]` |
| Kaynak imaj | `E:\wbfs\DeadSpace [RZJP69]\RZJP69.wbfs` (4390 MiB) |
| Veri dosyası sayısı | 93 |
| Durum | Üretildi — Türkçe metin ve font doğrulaması HATA0; cihaz içi test bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 18, CSV tablo: 4, metin (txt/xml/json/ini): 4 |
| Dosya listesi | [`raporlar/dosya-listeleri/RZJP69.txt`](../raporlar/dosya-listeleri/RZJP69.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RZJP69.xml` ve `riivolution/RZJP69/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

## Teknik uygulama

- Kaynak: kullanıcının PAL `RZJP69` disk imajı. WIT'in `FILES` listesi `DATA/files/Filelist.bin` ve `DATA/files/Filelist.000` yollarını doğrular. FST kökü `DATA/files/` önekini içermez; gerçek Riivolution disk yolları `/Filelist.bin` ve `/Filelist.000` olur.
- Girdi konumu: `%LOCALAPPDATA%\Temp\opencode\wii\RZJP69\kaynak\DATA\files`; özgün `Filelist.bin` ve `Filelist.000` dosyalarını WIT ile buraya çıkarın. Disk imajı değişmez.
- `python -B araclar/metin_cikar.py gecici.csv`: 7.196 İngilizce öğeyi özgün GEOM verisinden çıkarır. Mevcut CSV'yi ezmez.
- `ceviri/strings.csv`: bölüm, sıra ve hash bilgileriyle 7.196 öğe. 4.141 farklı İngilizce metnin denetlenmiş karşılıkları aynı ana tabloda; `REVIEW_ID` ve `OLD_TR` tarihsel inceleme bilgilerini korur, yalnız `TR` düzenlenir. Aynı İngilizce kaynak için çelişkili karşılık girilirse üretici uyarır.
- `python -B araclar/yama_uret.py`: iki İngilizce dil tablosunu Türkçeye geçirir, diğer dört dilin veri bloklarını korur. Türkçe 12 karakter için özgün IA8 glif atlası altı yeni glifle genişletilir; 161 mevcut glif değişmez.
- `python -B araclar/dogrula.py`: 43.176 native metin konumunu, kontrol kodlarını, diğer dillerin bloklarını, arşiv indeksini, font kapsamını ve Riivolution XML ofsetlerini bağımsız kontrol eder.
- Kompakt yama: `Filelist.bin` içindeki iki ilgili alan güncellenir; `Filelist.000` içindeki font kendi yerinde değiştirilir, yeni metin son 2.048 baytlık sektörün özgün içeriği korunarak dosyanın sonuna eklenir (`resize=true`). Orijinal büyük arşiv bütünüyle kopyalanmaz.
- Riivolution'da oyun dili İngilizce seçilir. Wii/Dolphin ile sahne içi çalışma testi ayrıca gereklidir; yapısal kontrol cihaz testinin yerine geçmez.

## Özgün GEOM kaynak dilleri (31.12.2026)

- `ceviri/dil_karsilastirma.csv`: 22 native bölümde 7196 fiziksel kayıt, altı özgün dil tablosu (0801 ve 0803 aynı EN, 0805 JP, 080D FR, 080F DE, 0811 IT). Dil kimlikleri gerçek kaynak arayüz etiketleriyle doğrulanmıştır. Dört ek dilde 28.784 özgün değer; iki EN kopyası ayrı sütunlar dahil 43.176 fiziksel kaynak değeri. ES/NL native metin bölümü yoktur.
- Her dilde özgün bölüm, sıra, hash ve tag birebir; 13 tekrar eden hash aynı ordinal kimliğiyle ayrı kalır. Native UTF-16BE dizelerin, relative pointer sınırlarının, kontrol kodlarının ve özgün NUL dolgusunun byte-exact yeniden kodlanması doğrulandı. Tüm dört yabancı dil bloğu mevcut yama GEOM'unda özgün kaynakla byte-exact; iki EN blok mevcut canonical TR ile doğrulandı.
- `python -B araclar/dil_karsilastirma.py --write` yalnız yeni kaynak CSV'sini üretir, parametresiz salt okunur doğrular. Mevcut küçük özgün `edb_full/i_text.edb` ve `i_fonts.edb`, seçili `locale_source/DATA/files/Filelist.bin` ve `sys/fst.bin` kaynakları kullanılır; --source / --index-root eşdeğer girdileri kabul eder. Orijinal Filelist.000 büyük arşivi tekrar çıkarılmadı. Önceki canonical/yama/XML dahil 17 dosya SHA-256 birebir.
- Bu tur özgün GEOM metin kaynakları, mevcut yama GEOM, font glifleri, Filelist indeksi ve XML ofsetleri HATA 0. Önceki tam arşiv doğrulaması zaten HATA0; bu tur 913 MB özgün Filelist.000'ın sondaki 2048 B ve font sektör dış dolgusu yeniden okunmadığından yeni bir tam arşiv denetimi olarak sunulmaz. Medya ve mevcut yama değişmedi.

31.12.2026: Mevcut 6 gerçek Türkçe GEOM glifinin native IA8 alfa kanalı `varliklar/geom_font/` altındaki kayıpsız PNG L girdilerine çıkarıldı. Kaynak GEOM/atlas SHA, 24 B native metric, donor/target ROI ve mevcut yama SHA planı korunur; intensity=128 ve ROI dışı tüm atlas byte’ları birebir. Normal üretici maskeleri kullanır. `geom_font_assets.py` 363.712 B native fontun mevcut yamaya birebir yeniden üretimini, `dogrula.py` font kontrolü gerçek maskeleri bağımsız doğrular. `test_geom_font_assets.py` 3 in-memory test. Küçük gerçek GEOM kaynaklarıyla `dil_karsilastirma.py` HATA 0; büyük Filelist.000 yeniden çıkarılmadı, özgün sector padding ve EOF tail tekrar okunmadı. Mevcut canonical/yama/XML/medya değişmedi, cihaz testi yok.
