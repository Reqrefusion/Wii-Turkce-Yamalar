# Michael Jackson: The Experience - Special Edition Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Michael Jackson: The Experience - Special Edition |
| Title ID | `SMOY41` |
| Bölge | EURO |
| WBFS klasörü | `MICHAEL JACKSON THE EXPERIENCE SPECIAL EDITION [SMOY41]` |
| Kaynak imaj | `E:\wbfs\MICHAEL JACKSON THE EXPERIENCE SPECIAL EDITION [SMOY41]\SMOY41.wbfs` (4012 MiB) |
| Veri dosyası sayısı | 85 |
| Durum | Tamamlandı — `MJ.bf` (ABE BigFile) içindeki 7 İngilizce metin kaydı (`28017c60/65/6a/6f/74/79/7e.bin`: 2660 dize) Türkçe; 3 BRFNT fontuna Türkçe glifler eklendi; 4 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 12, font (brfnt/bfn): 4, metin (txt/xml/json/ini): 3, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SMOY41.txt`](../raporlar/dosya-listeleri/SMOY41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SMOY41.xml` ve `riivolution/SMOY41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Kaynak çıkarma:** `araclar/wit/wit.exe extract "E:\wbfs\MICHAEL JACKSON THE EXPERIENCE SPECIAL EDITION [SMOY41]\SMOY41.wbfs" "%TEMP%\opencode\wii\SMOY41\kaynak" --overwrite -F "+MJ.bf" -F "+*.brfnt" -F "+main.dol"`. Çıkan dosyalar: `DATA/files/MJ.bf`, `DATA/files/*.brfnt` (4 adet), `DATA/sys/main.dol`.
- **Arşiv:** `DATA/files/MJ.bf` (801110436 bayt) bir Ubisoft Magma "ABE" BigFile'dır (`ABE\0`, sürüm 5). Ad tablosu `0x14d8`'dedir; 200 baytlık kayıtlar (+12 ad, +100 disk boyu, +120 ofset, +128 açılmış boy). Kayıt sayısı başlıktan (`0x2c` = 694), veri başlangıcı kök kayıt ofsetinden (`0x20 + 0x70` = `0x2344c`) okunur; kayıtlar dosya sonuna kadar ardışıktır. Kayıt başlığı `0x20` bayt: `sıkıştırılmış boy, açılmış boy, 0, tip`. Tip 4 = LZO1X blokları (1 blok + boyut tablosu), tip 2 = ham, tip 3 = `<$shadow$>` (HD ses/video referansı), tip 0 = boş/dolgu.
- **Metin kaynakları:** 7 İngilizce metin listesi (her biri için FR/EN/DE/IT/ES kopyası vardır; yalnız İngilizce kopyalar değiştirilir):
  - `28017c60.bin` (62 dize): sistem/kayıt mesajları, Wii Bellek hataları.
  - `28017c65.bin` (70 dize): albüm/sanatçı adları, 34 şarkı adı ve oyun/oyuncu/zorluk/mod arayüzü.
  - `28017c6a.bin` (73 dize): ana arayüz, menü, duraklatma, kilit açma mesajları.
  - `28017c6f.bin` (98 dize): 25 antrenman videosu adı + 73 arayüz dizesi.
  - `28017c74.bin` (67 dize): 34 şarkı, 8 albüm, 25 video adı (özel adlar korunur).
  - `28017c79.bin` (1545 dize): 73 arayüz dizesi + 1472 kredi satırı (bir stub nesne).
  - `28017c7e.bin` (745 dize): 25 nesnede dans eğitimi altyazıları (zaman damgalı `[mmss,ss-mmm,ss]` satırlar) + 73 arayüz dizesi + 25 video adı.
  Biçim ABBA `EXP2.bf` ile aynıdır: `DEAFBEEF` (`ef be af de`) + anahtar + boyut-12 + hash + `4` + girdi sayısı; girdiler `(u32 anahtar, u32 UTF-16 kod birimi ofseti, 20 bayt ek)`; ardından `u32 birim sayısı` ve UTF-16LE dizeler. Dize tablosu fiziksel sırada tutulur, ofsetler bu sıraya göre yeniden hesaplanır.
- **Çeviri:** `ceviri/metinler.csv` (`Dosya, Nesne, Sira, Key, EN, TR`) 2660 satır; 1213 dize Türkçe'ye çevrildi. Arayüz, sistem mesajları, menüler, antrenman videoları ve dans eğitimi altyazıları çevrildi; şarkı/albüm/sanatçı adları ve kredi kişi adları korundu. Kredi rol unvanları `ceviri/kredi_sozlugu.py`, eğitim altyazı satırları `ceviri/tutorial_satirlari.tsv` (EN→TR tam satır) tablolarından `araclar/ceviri_uret.py` ile üretildi. `/Sxx/`, `/Cxxxxxx/`, `/Fw.../`, `//l2/`, `//`, `\n`, `[zaman]` damgaları, `√ π ≈` düğme simgeleri ve `%s/%d` biçim belirteçleri korundu. Çevirilerde düz apostrof (`'`) kullanıldı.
- **ABE yaması:** Değişen 7 kayıt `MJ.bf` içinde tip 2 (ham) blok olarak yeniden yazıldı (32 bayt başlık + veri + 64 bayt dolgu); diğer 687 kaydın disk baytları birebir korundu. `MJ.bf` 801110436 → 801110316 bayt. Riivolution tek dosya değiştirebildiği için yama bu arşivin tamamını (`yama/riivolution/SMOY41/files/MJ.bf`, ~764 MiB) içerir.
- **Fontlar:** `ArialUnicodeMS_Latinfilter.brfnt`, `ArialUnicodeMS_JapFilter.brfnt`, `WiiBitmapFontType1.brfnt` (ana DOL'un adıyla çağırdığı BRFNT'ler) `araclar/brfnt_tr.py` ile yamalandı; `ğ Ğ ı İ ş Ş` glifleri eklendi, dosya boyutları değişmedi. Çeviride kullanılan tüm harf/rakam/noktalama üç fontta da kapsanıyor (`√ π ≈` kaynak düğme simgeleridir, font cmap'inde yoktur ve değiştirilmeden korunur). `WiiFontEU.brfnt` DOL tarafından çağrılmadığı için değiştirilmedi.
- **Yama:** `yama/riivolution/SMOY41.xml` + `files/` = 4 dosya, 770,55 MiB. `araclar/yama_uret.py` kaynaktan yeniden üretir.
- **Doğrulama:** `araclar/dogrula.py` — ABE 694 kayıt/7 değişen, değişmeyen 687 kayıt bayt bayt aynı, 7 metin dosyasında 2660 dize CSV EN/TR ile birebir, nesne/girdi anahtarları ve ek alanları korunmuş, token/satır imzaları eşit, 3 fontta TR kapsaması tam, XML 4 dosya; **HATA 0**.
- **Bilinen sınır:** Şarkı içi kayan karaoke sözleri (örn. `fff...bin` LyN nesneleri) bu yamada değiştirilmedi; arayüz, eğitim altyazıları ve "Şarkı Sözleri" ekranı Türkçe'dir. Kredi listesindeki yasal/şarkı künyesi satırlarının bir kısmı İngilizce bırakıldı. Cihaz/Dolphin üzerinde test edilmedi.

## Sıradan arayüz yerel kaynak karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv 382 özgün sıradan UI kaydını altı gerçek menü/sistem nesnesinde native nesne rolü ve benzersiz entry key üzerinden eşler: FR/EN/DE/IT/ES. Kaynak dil kanıtı gerçek Back/Retour/Zurück/Indietro/Atrás UI alanlarıyla belgelenir; native nesne anahtarlarının yerel varyantları ayrı sütundur. Özgün MJ.bf yerel geçici kaynakta bulunmadığından EN yalnız mevcut doğrulanmış canonical metinler.csv EN sütunundan alınmıştır; özgün EN ham byte veya ofset iddia edilmez. Dört diğer yerel dil, önceki bağımsız kaynak denetiminde özgün arşivle byte-byte aynı olduğu kaydedilen 687 değişmeyen BF girdisindeki mevcut yama üyelerinden okunur. Bunların özgün ham byte kanıtı bu aşamada bağımsız olarak tekrar doğrulanmamış, tarihsel kaynak-denetim provenance olarak işaretlenmiştir. Seçilen üyelerin güncel SHA-256 ve native kayıt/ham byte alanı bağımsız doğrulanır.

ceviri/dil_karsilastirma_fiziksel.csv 1.910 seçili sıradan UI kaydını native nesne/entry key/UTF-16LE ham byte ve marker konum/hex bilgisiyle saklar; EN canonical kaynak ve güncel Türkçe yama byte alanları ayrı gösterilir. ceviri/dil_kaynaklari.json gerçek üye adı, güncel TOC/boyut/hash, native nesne yapısı ve provenance kaydıdır. 30 seçili yerel metin üyesi okunur; diğer metin nesneleri yalnız başlık/uzunluk üzerinden atlanır, şarkı/album/klip adları, kredi, eğitim/şarkı altyazıları, söz, müzik/ses/video içeriği dışa aktarılmaz. 28017c74 müzik metadata bankası okunmaz. Büyük MJ.bf arşivi kopyalanmaz veya yeniden çıkarılmaz.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur güncel seçili native UI denetimi. 4 yama, XML ve canonical CSV SHA256 birebir. Tam özgün kaynak ile eski dogrula.py bağımsız tekrar denetimi için MJ.bf kaynak erişimi gerekir.

31.12.2026: üç BRFNT, 18 gerçek native I4 maskesi ve source/donor/metric/ROI, yeniden kullanılan eski CMAP kayıtları `varliklar/font_cells` altında. Varsayılan üretici kaydedilmiş maskeleri kullanır; üç önceki font çıktısı birebir.


### Dolphin 2612 açılış testi

ABE kök nesnesinin iki uzunluk alanı yeni metne göre hesaplanır. Dolphin 2612 Türkçe ayarlar ekranına ulaştı. Tüm bölümler ve gerçek Wii test edilmedi.
