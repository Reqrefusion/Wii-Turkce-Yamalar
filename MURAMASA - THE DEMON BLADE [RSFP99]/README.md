# Muramasa: The Demon Blade Türkçe yama

- **Metin:** `DATA/files/_US/msgsheet/{scemsg,sysmsg,_itemdata,scename_US}.nms` (FCMP LZSS → NMSB dize tablosu; 2760/2760 dolu dize çevrildi).
  - NMSB: `NMSB`, `u32 boyut`, `u32 başlık=0x20`, `0,0`, `u32 dize sayısı`, `0,0`; ardından `sayı × u32` sıfır yuva ve NUL sonlu CP1252/Latin-1 dizeler.
  - `@#(n)`, `@c(r,g,b)`, `@/c`, `@s(n)`, `@/sN`, `%s`, `%d`, `%2d` gibi kontrol kodları çeviride korundu.
  - Çeviri 7 dil klasörüne de aynı Türkçe NMSB olarak yazıldı: `_UK,_US,_DE,_ES,_FR,_IT,_NL` × 4 dosya = 28 dosya.
- **Fontlar:** `DATA/files/{other,_US/other}/{font,font2a,font2b}.ftx` (FCMP → FTEX → FTX0 → TPL: 1024×1024 CI4, 16 renk RGB5A3 palet, GX 8×8 tile; glif indeksi = bayt − 0x20).
  - Metinlerde kullanılmayan 6 bayt (`0x80, 0x81, 0x82, 0x83, 0x86, 0x87` → hücre satırı 3) `ğ, Ğ, ı, İ, ş, Ş` için ayrıldı; `ç, Ç, ö, Ö, ü, Ü` zaten Latin-1 baytlarında mevcut.
  - Glifler her fontun kendi `g/G/i/I/s/S` hücrelerinden türetildi (breve, nokta/dotless, cedilla); palet indeksi 15 ile çizildi. Modifiye font dosyaları hem `_US/other` hem `other` altına yazıldı (6 dosya).
- **Yama:** `yama/riivolution/RSFP99.xml` + 28 NMS + 6 FTX = **34 dosya**.
- **Test edilmedi** (Dolphin/gerçek cihaz).

30.12.2026: 69 doğal Türkçe redaksiyon (49 diyalog, 20 sistem/menü), 7 dilde 483 fiziksel değer. NMSB özgün FEOC footer ve 16 bayt hizalaması korunacak şekilde üretici onarıldı; 28 NMS yeniden üretildi. Diğer tüm metinler ve 6 font birebir; 2.891 CSV, 2.760 dolu, 2.491 değişen. Bağımsız doğrulayıcı 34 FST15.446.874 B HATA 0; Wii/Dolphin testi bekliyor.

## Özgün mesaj bankası ve dil karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv mevcut _US canonical dört mesaj bankasının 2.891 yerel sıra numarasını _UK/_US/_DE/_ES/_FR/_IT/_NL gerçek kaynaklarıyla bankanın native sıra numarası üzerinden gösterir. NMSB ayrı metin anahtarı taşımadığından anlamsal eşleşme iddia edilmez; özgün boşluk ve script marker farklılıkları ayrıca işaretlenir. EN-US boş ve başka yerel dolu kaynaklar ayrı gösterilir. Özgün Japonca kök msgsheet bankaları (CP932) ve tüm staffroll kayıtları bağımsız fiziksel kaynak olarak tutulur; farklı isim/sayı ve indeksleri zorla Batı yerelleriyle eşlenmez. Staffroll kaynak olarak aynıdır, yamaya eklenmez.

ceviri/dil_karsilastirma_fiziksel.csv gerçek FST envanterindeki 40 kaynak NMS dosyasının bütün NUL-sonlu ham CP1252/CP932 metin byte dizilerini, native banka/indis/ofset, kontrol byte konumu ve hex bilgisiyle saklar. ceviri/dil_kaynaklari.json özgün sıkıştırılmış FCMP SHA ve başlık, açılmış NMSB SHA/başlık/sıfır yuva ve özgün sonlandırma alanını belgeler. Japonca kök _itemdata özgün 0xCD ve dört sıfır byte sonlandırması içerir; standart FEOC biçimiyle değiştirilmez. Saved kayıtlar ve metadata ile 40 açılmış özgün NMSB dosyasının byte-byte eşitliği doğrulanır; FCMP kaynak hash de kontrol edilir, sıkıştırılmış kaynak dosyalar kopyalanmaz.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur. 34 yama, XML ve canonical msgsheet.csv SHA256 birebir. Font, ses, müzik, video ve diğer kaynaklar değişmedi.

## 31.12.2026: Düzenlenebilir native font girdileri

`varliklar/font_native/plan.json` ve üç 192×32 indeksli PNG şerit, mevcut 18 gerçek Türkçe CI4 glif hücresini kayıpsız saklar. Kaynak `_US/other` FCMP/FTEX/TPL SHA-256, gerçek RGB5A3 palet/alpha, 32×32 sabit native metrik, GX 8×8 tile/byte-slot, donor hücre ve ham ROI SHA değerleri korunur. Özgün kök `other` fontları ayrı kaynak SHA'larıyla belirtilir; önceki yama kasıtlı olarak aynı US font sonucunu köke de yansıttığından bu mevcut davranış korunur, kök Japonca atlası üzerinde bağımsız glif çizimi iddia edilmez. Varsayılan `font_uret` kayıtlı PNG/JSON girdisini tüketir; bağımsız doğrulayıcı gerçek native nibble ve tüm kaynak US atlasın 6 hücre dışındaki baytlarını denetler. `python -B araclar/font_work.py --check` önceki sentezin 3/3 fontunu ve 6/6 mevcut mirrored payload'ı byte-exact doğrular. Düzenlemeden sonra normal üretim/doğrulama kullanılır. Oyun grafiklerinin başka bir yaması yoktur; özgün atlas, arka plan veya medya kopyalanmadı. 34 yama/XML, kanonik msgsheet ve kaynak dil arşivi değişmedi; Wii/Dolphin testi yoktur.
