# Dragon Ball: Revenge of King Piccolo Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Dragon Ball: Revenge of King Piccolo |
| Title ID | `R7GPAF` |
| Bölge | PAL |
| WBFS klasörü | `DragonBall [R7GPAF]` |
| Kaynak imaj | `E:\wbfs\DragonBall [R7GPAF]\R7GPAF.wbfs` (2572 MiB) |
| Veri dosyası sayısı | 2520 |
| Durum | Tamamlandı — `B_ENG/EVNT/Resident.bin` + `SubResident.bin` (1708 dize) Türkçe; `B_ENG/Font/Resident.brfna` RFNA fontuna 7 glif (6 Türkçe + noktalı i) eklendi; 3 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 690, font (brfnt/bfn): 160, BRRES kaynağı: 146, metin (txt/xml/json/ini): 2, CSV tablo: 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/R7GPAF.txt`](../raporlar/dosya-listeleri/R7GPAF.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R7GPAF.xml` ve `riivolution/R7GPAF/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `DATA/files/B_ENG/EVNT/Resident.bin` (1149 dize) ve `SubResident.bin` (559 dize). Biçim: `u32 LE string_table_offset (hdr)`, `u32 0`, `(hdr-8)/4` adet `u32 LE` dize ofseti (hdr'e göre bayt); `hdr`'den itibaren 2 bayt sıfır önek ve NUL (UTF-16BE `0000`) sonlu UTF-16BE dizeler. `ceviri/strings.csv` (Dosya, Sıra, EN, TR) ile 1708 kayıt tek tek kontrol edildi (938 dolu metin, 770 boş kayıt); 799 Türkçe alan düzeltildi, üç boş çeviri tamamlandı, 220 kayıttaki hatalı/eksik buton ve biçim kodları onarıldı. Kaynaktaki 273 adet `U+000E/U+0010 + iki rakam` kontrol dizisi aynen korundu. Tablo ve havuz yeniden kuruldu (Resident.bin 33648 → 34694, SubResident.bin 9918 → 9332 bayt).
- **Font:** `DATA/files/B_ENG/Font/Resident.brfna` (RFNA; GLGR/FINF/TGLP/CWDH/CMAP×3; TGLP RFNA varyantı: 0x24+ başlık, sheetCount u16 +0x10, format u8 +0x13 = 2 IA4, hücre 20×22, 64×256 doku, 7 sayfa × 33 yuva, sayfalar Wii Huffman sıkıştırmalı). Eksik `ğ, Ğ, ı, İ, ş, Ş` için taban gliflerden türetilen 6 glif + noktalı `i` tek yeni sayfaya (8. sayfa) yazıldı; sayfa 2 sembollü (0x00/0xFF) basit ağaçla sıkıştırıldı. Kaynak üç CMAP bloğu korunur: ASCII doğrudan eşlemesi 1. yöntem tablosuna çevrilip yalnız `0x0069 → gid 237` değiştirilir; ikinci bloktaki altı boş (0xFFFF) hücreye `0x011E/0x011F/0x0130/0x0131/0x015E/0x015F → gid 232/231/234/233/236/235` yazılır. Son özgün tarama bloğu bayt bayt aynı kalır. Önceki başa eklenen 2. yöntem bloğunda aralık/sayaç eksikti ve ASCII ile çakışıyordu; bu native eşleme hatası giderildi. Fontun temel i glifi noktasız olduğundan noktalı i yeni glife, ı noktasız kopyaya eşlenir. CWDH metrikleri 237 glife uzatıldı (0x2b8 → 0x2dc), TGLP/CWDH/CMAP işaretçileri ve zincir güncellendi; font 37236 → 39516 bayt.
- **Kapsam:** Bu yamada B_ENG/EVNT Resident/SubResident sistem mesajları ve Resident.brfna işlendi; diğer B_ENG fontları (M00–M09, N00–N09, J00–J09, Debug) ve diğer dil klasörleri değiştirilmedi.
- **Yama:** `yama/riivolution/R7GPAF.xml` + `files/B_ENG/EVNT/Resident.bin` + `SubResident.bin` + `files/B_ENG/Font/Resident.brfna` = **3 dosya** (~0,08 MiB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — iki mesaj dosyasında 1708 dize kaynakla/CSV ile birebir, font 8 sayfa/223 CMAP kodu, gerçek CMAP eşleme zinciri ve noktalı i glifi, eski 7 sayfa bayt bayt korunmuş, TR karakterleri fontta kodlu, XML 3 dosya; **0 hata**. Ayrıca `araclar/test_yama_uret.py` içindeki 7 regresyon testi başarıyla çalıştırıldı: doğru yeniden paketleme, kontrol kodunun kaybı ve sırası, boş çeviri, yinelenen kayıt, eksik sonlandırıcı ve gömülü NUL. Üretici doğrulama öncesi eski yamayı silmez; kaynak yolu gerekirse `R7GPAF_SOURCE` ile verilebilir.
- Cihaz/Dolphin üzerinde test edilmedi.

- Kaynak dil karşılaştırması: İngilizce, Fransızca, Almanca, İtalyanca ve İspanyolca bankaların her birinde 1149 + 559 kayıt doğrulandı. 19 UI/eşya açıklaması doğal Türkçe düzeltildi; 854 kaynak-farklı, 938 dolu/770 boş kayıt. Ses, müzik, şarkı başlıkları ve video değişmedi. Özgün 7 sıkıştırılmış sayfa, 226 eski CWDH metrik üçlüsü ve son tarama CMAP aynen korunur; 7 yeni glif metrikleri kaynak tabanla eşleşir. 7 regresyon testi, bağımsız HATA 0; cihaz testi yapılmadı.

30.12.2026: 30 normal UI/kayıt/kumanda redaksiyonu ve 37 eski çevrilmiş müzik galeri başlığı özgün EN source byte exact (Resident339–375). 5 language 1149+559 source native bank; 67 CSV row,817 EN!=TR/938 filled/770 empty, only Resident/SubResident changed,39.516 B RFNA exact.3 FST83.432 B HATA0, actual music/audio/video/gameplay/credit names unchanged.

31.12.2026: `ceviri/dil_karsilastirma.csv` özgün dil corpus: gerçek R7GPAF FST yalnız B_ENG/FRE/GER/ITA/SPA altında Resident.bin ve SubResident.bin, 10 küçük native dosya taze seçmeli çıkarıldı. 1149+559=1708 kayıt/5 dil aynı gerçek file/index; canonical EN/TR snapshot, FR/DE/IT/ES özgün, NL/JP missing_locale. EN/FR/DE/IT/ES boş kayıt 770/737/724/718/743; her dilde Resident 273 native kontrol, SubResident yok. Native relatif/mutlak offset, NUL dahil byte boyu, UTF16BE ham kontrol byte konum/hex JSON ve aktif/boş durumu tabloya kaydedildi; kaynak 10 dosya header/ofset/pool/NUL ile byte-exact yeniden kurulur. Resident339–375 özgün müzik galeri başlıkları source-only scope ve EN=TR exact; kaynak metadata ve ses/müzik/video değişmedi. `ceviri/dil_kaynaklari.json` kendi gerçek disk/FST/boyut/SHA, `python -X utf8 araclar/dil_karsilastirma.py --extract --export --check` yalnız 10 native kaynak dosyasını hazırlar ve karşılaştırmayı tekrar üretip doğrular. DIL HATA 0 + tam HATA 0, canonical CSV/3 patch/XML aggregate SHA aynen, cihaz testi yapılmadı.

31.12.2026: Düzenlenebilir RFNA font girdileri: 7 mevcut Türkçe/native noktalı i glifinin 20x22 binary IA4 ROI PNG'si, source base/donor CWDH/ROI/metric/hash ve hedef page/ROI manifesti `varliklar/native_font_inputs/` altında. Normal üretici saved maskeleri doğrudan kullanır; R7GPAF_FONT_MODE=generated eski source recipe. Bağımsız Huffman/CMAP/CWDH ve hedef-dışı piksel denetimi HATA=0, 7 eski compressed sayfa aynı; 3 yama payload + XML staged SHA-birebir, 7 regresyon testi geçti. Canonical ve kaynak dil corpus/yama/XML değişmedi.

01.01.2027: 1708/1708 canonical Resident/SubResident kaydı sırayla incelendi (938 dolu, 770 kaynak-boş; 37 özgün galeri müzik başlığı korundu). FR/DE/IT/ES native kaynakla 12 TR satırı/12 fiziksel Resident kaydı düzeltildi: hedefi yakalama, robot ezme, son iki saldırı, haydut ayı, kulakları örten şapka, antrenman kaplumbağa kabuğu, hava kombosu ve kumanda hareketleri. 273 kontrol dizisi aynen, 10 kaynak BIN byte-exact DIL HATA 0; 7/7 regresyon, native RFNA 7 glif/maskeleri ve 3 FST 83.434 B HATA 0. Sadece Resident.bin değişti; SubResident, font, XML, müzik ve medya aynen. Cihaz testi yok.

### Eklenen glif biçimi (02.01.2027)

IA4 sayfada alfa dış hattı, yoğunluk beyaz dolguyu taşır. Önceki üretici iki kanalı da dolu yazdığı için `ı İ ş` beyaz blok çıkıyordu. Artık harf dolgu kanalından kurulur, dış hat 3x3 genişletmeyle üretilir (`ia4_hucre`), sayfa 16 simgeli Huffman ile sıkıştırılır. `varliklar/native_font_inputs` PNG'leri 4 düzeyli dolgu maskesidir. Dolphin'de açılış kayıt sorusu doğru görüldü.

## Resim yazıları

Menü, bölüm adı ve dövüş yazıları resim olarak saklanır; 69 doku Türkçe çizildi (21 arşiv).
Yeniden üretmek için: `python -X utf8 araclar/resim_yazi.py`, ardından depo kökünde
`python -X utf8 araclar/gorsel_metin.py --tara --id R7GPAF`. Dövüş yazıları için Luckiest Guy
(Apache 2.0, `varliklar/font/`) kullanıldı. Oyun açılışı Dolphin ile denendi; menüler görülmedi.
