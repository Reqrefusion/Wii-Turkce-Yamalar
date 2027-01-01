# Super Mario Galaxy 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Super Mario Galaxy 2 |
| Title ID | `SB4P01` |
| Bölge | PAL |
| WBFS klasörü | `SUPER MARIO GALAXY MORE [SB4P01]` |
| Kaynak imaj | `E:\wbfs\SUPER MARIO GALAXY MORE [SB4P01]\SB4P01.wbfs` (1328 MiB) |
| Veri dosyası sayısı | 4662 |
| Durum | Tamamlandı — `LocalizeData/Eu*/MessageData/*.arc` içindeki 303 MSBT (2128 kayıt / 2118 dolu mesaj) Türkçe; `Eu*/LayoutData/Font.arc` içindeki `MessageFont26.brfnt` fontuna 6 Türkçe glif eklendi; 1289 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 3939, metin (txt/xml/json/ini): 2, CSV tablo: 1, Yaz0 arşivi (.szs/.lz): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/SB4P01.txt`](../raporlar/dosya-listeleri/SB4P01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SB4P01.xml` ve `riivolution/SB4P01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/LocalizeData/Eu{English,French,German,Italian,Spanish,Dutch}/MessageData/*.arc` (RARC; `MsgCheckReplace.arc` ve `MsgCheckStyle.arc` hariç).
  - İçindeki `.msbt` dosyaları (`MsgStdBn`, çoğunlukla UTF-16BE) `msbt_arac` ile açıldı; yalnız `TXT2` bölümü yeniden yazıldı, `LBL1`/`ATR1`/`TSY1` bayt bayt korundu. `Layout_GameOver.msbt` mesajsız olduğu için değiştirilmedi.
  - `ceviri/msbt_tr.csv`: 2128 satır (303 MSBT, 2118 dolu mesaj); Bütün 2128 kayıt özgün yerel metinle tek tek karşılaştırılıp incelendi; 1529 kayıtta Türkçe düzeltme yapıldı. `⟦MSBT:0E...⟧` kontrol etiketleri (konuşmacı adı, ses, renk vb.) yer tutucularla korundu; 54 marker uyuşmazlığı parça parça çevrilerek, 2 satır (Japonca kalanlar) ve 4 satırdaki `U+200B` elle düzeltildi. Çok satırlı metinler özgün satır genişliğine göre `\n` ile sarıldı.
  - Aynı Türkçe MSBT'ler 233 arşiv × 5 dil + Felemenkçe 118 arşiv = 1283 arşive yazıldı; RARC dosya verileri 0x20 hizalı yeniden paketlendi, Yaz0'lı olanlar Yaz0 literal bloklarla üretildi.
- **Font:** `files/LocalizeData/Eu*/LayoutData/Font.arc` (Yaz0 + RARC, 6 RFNT).
  - `MessageFont26.brfnt` (I4, cmap 807): `brfnt_tr` ile eksik 6 harf (`ğ, Ğ, ı, İ, ş, Ş`) eklendi; `ç, Ç, ö, Ö, ü, Ü` zaten vardı.
  - `MenuFont64`, `MenuFont96`, `StaffFont18` (başlık/kredi için özel alt kümeler) ve `NumberFont`/`PictureFont` (fmt 5, sayı/simge) değiştirilmedi.
- **Yama:** `yama/riivolution/SB4P01.xml` + 1283 `Message.arc`/bölge arşivi + 6 `Font.arc` = **1289 dosya** (~11,77 MB).
- **Doğrulama:** 6 dilde 1707 MSBT (6 boş MSBT korunarak) / 12132 mesajın tamamı bağımsız ikili denetimde CSV ile birebir; `TXT2` dışı bölümler ve RARC giriş tabloları özgünle aynı; 30641 kontrol etiketi sırası ve ham baytları korunmuş; `MessageFont26` çeviride geçen 109 karakterin tamamını kapsıyor, 12 Türkçe harf CMAP'te; XML 1289 dosyayı listeliyor. `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Son doğrulama

- Güncel üretici, kaynak ve Türkçe MSBT sıralı kontrol etiketlerini, eksik/yinelenen anahtarları ve TXT2 dışındaki alanları doğrular; mevcut yama dizinini silmez.
- Bağımsız denetim: 1283 metin arşivi, 6 font arşivi, 1707 MSBT, 12132 mesaj ve 30641 kontrol etiketi; 6 fontun CMAP method 2 tablosu 388 kaydı ve tüm Türkçe, kullanılan ve özel kullanım glifleriyle doğrulandı. Orijinal dosya boyutu korundu.
- Riivolution disk yolu FST kökü /LocalizeData/... ile başlar. WIT, çıkarılan dosya sistemini ./files/LocalizeData/... olarak listeler; files gerçek FST dizini değildir. Harici SD yama yolu SB4P01/files/... olarak korunur. 1289 disk hedefinin tamamı yerel WBFS imajından WIT FILES ile doğrulandı.
- Denetim: python araclar/dogrula_yama.py; üretici testi: python araclar/test_metin.py. Dolphin veya gerçek cihazda çalıştırma denenmedi.

## Kaynak dil sütunları (31.12.2026)

`ceviri/msbt_tr.csv` mevcut ARC/MSBT/IDX/EN/TR alanları ve 2.128 satır aynı sırada korunarak FR/DE/IT/ES/NL sütunları eklendi. Dört dilde 2.128 kayıt, NL’de gerçek kaynak FST’de mevcut 1.492 kayıt aynı arşiv/üye/etiket ve yerel indeksle eşleşti. NL kaynakları İngilizceyle birebirdir; diskte olmayan 636 NL alanı boş, hiçbir metin uydurulmadı. Tüm yerel kaynak metinleri kendi ham MSBT kontrol baytlarıyla kayıpsız dönüşümden geçti. Üretici EN/TR eşlemesi aynı, bağımsız HATA 0 ve önceki 1.289 FST hedefi + XML SHA-256 birebir. Diğer yerel kaynaklar ve yama dosyaları değişmedi; cihaz testi bekliyor.

## Düzenlenebilir native MessageFont26 girdileri

`varliklar/glifler/MessageFont26_calisma.png` altı Türkçe I4 native glifin gerçek 26×32 piksel çalışma maskesini kayıpsız saklar (4 bit alfa ×17). Altı Eu* kaynak ve yamalı MessageFont26.brfnt üyesi SHA256 olarak birebir aynıdır; EuEnglish ve EuDutch Font.arc da tam kaynak/hedef arşiv olarak eşittir. Altı fiziksel font ×6 = 36 glif, tek ortak 6 hücreli düzenlenebilir PNG'ye bağlanmıştır. Her gerçek Font.arc ve üye SHA/kimliği, kaynak temel glif ve donor glyph ID/alias, metrik, çalışma ve native ROI `glif_manifest.json` içinde korunur.

Mevcut yama daha önce donor gid 281–286'yı yeniden kullanır: özgün U+3001/U+3002/U+300C/U+300D/U+3012/U+3041 alias'ları aynı gid'de durur, Türkçe yeni eşlemeler aynı gid'leri paylaşır. Mevcut yamanın CMAP'inden kaldırılmış altı kaynak kod noktası (U+9EC4/U+FF01/U+FF08/U+FF09/U+FF1F/U+FF5E) vardı; bu eski davranış byte eşit üretim için değiştirilmedi, manifestte açıkça tutulur. Donorlar dışındaki 801 özgün gid'in native piksel/metrikleri her fontta birebir; kullanılan/özel kullanım eşlemeleri bağımsız denetimden geçer.

`yama_uret.py` normal üretimde kaydedilmiş PNG maskelerini okur; özgün font/archive SHA, hedef CMAP/metrik, native nibble ve hücre dışı değişmezliği doğrulanır. `python -B araclar/glif_varliklari.py --check` altı Font.arc paketini mevcut yamaya byte eşit yeniden üretir; `--export` mevcut yamadan referans glifleri çıkarır, düzenlenmiş girdilerin üzerine yazmaz. Kaynak/target tam font arşivleri ve orijinal atlas depoya eklenmez; cihaz testi bekliyor.


### 31.12.2026 dilsel redaksiyon

Menü, galaksi ve görev adları, eğitim ve sıradan diyaloglardan 800 üzeri kayıt gözden geçirildi. 51 kanonik kayıt / 306 fiziksel yerel mesaj değişti. FR/DE/IT/ES kaynak sütunları ve sıralı native MSBT kontrolleri korundu. Zaman yarışları, Boss Blitz adı ve menü talimatları gerçek çok dilli anlamlarına göre iyileştirildi; satır sayısı ve native font advance genişliği önceki TR/kaynak sınırlarına göre kontrol edildi. Yalnız 78 MSBT arşivi yeniden üretildi; diğer 1211 çıktı ve XML birebir. Tam bağımsız HATA 0; cihaz testi yapılmadı.
