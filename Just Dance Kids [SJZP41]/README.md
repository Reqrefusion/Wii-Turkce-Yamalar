# Just Dance Kids Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Just Dance Kids |
| Title ID | `SJZP41` |
| Bölge | PAL |
| WBFS klasörü | `Just Dance Kids [SJZP41]` |
| Kaynak imaj | `E:\wbfs\Just Dance Kids [SJZP41]\SJZP41.wbfs` (3222 MiB) |
| Veri dosyası sayısı | 381 |
| Durum | Tamamlandı — `files/message/*.bin` DBLE dosyaları (758 benzersiz metin) Türkçe; `system/SwfFont.arc` içindeki `SWFFont.swf` DefineFont3 fontuna 5 Türkçe glif (ğ, Ğ, İ, ş, Ş) eklendi (`ı` zaten vardı); 9 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 91, BRRES kaynağı: 4, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SJZP41.txt`](../raporlar/dosya-listeleri/SJZP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SJZP41.xml` ve `riivolution/SJZP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/message/*.bin` (DBLE biçimi).
  - Tek dilli dosyalar (version 2: `message_eu_{eng,dut,fre,ger,ita,spa}.bin`, 380'er dize): 0x10 başlık + 1 bayt marker + 3 bayt dolgu; 0x14'ten `count` adet 4 baytlık kimlik dizisi; ardından `count` adet ofset (sonuncusu 2 bayt, diğerleri u16 BE + 2 bayt dolgu) ve NUL sonlu UTF-16BE havuzu. `message_key.bin` ASCII anahtar listesi (380).
  - Çok dilli dosyalar (version = dil sayısı + 1): `message_eu_wii.bin` 5 dil (1053 anahtar × 5 = 5265 dize), `message_us_wii.bin` 3 dil (1053 × 3 = 3159); 0x10'dan sonra dil sayısı kadar 0x53 baytı + dolgu, `total` adet 4 baytlık kimlik dizisi, `total` adet u32 BE ofset ve anahtar sırasına göre ardışık UTF-16BE havuzu.
  - `ceviri/strings.csv`: 758 benzersiz İngilizce metin (satır satır 771 çeviri birimi) Türkçeye çevrildi. Sekiz yerelleştirme dosyasının tamamı (`eng,dut,fre,ger,ita,spa` + `eu_wii` + `us_wii`) Türkçe olarak yazıldı; yalnız olağan yerelleştirme metinleri Türkçe. İngilizce ve diğer özgün dillerle karşılaştırılarak 11 normal UI satırı düzeltildi (102 fiziksel kayıt). 3.088 şarkı/sanatçı metadata kaydı özgün dil/konumda aynen korunur; daha önce İngilizce sütunla değiştirilmiş 42 kayıt kaynak metinleriyle geri kazanıldı. Kalan 7.514 ilgili olmayan kayıt önceki yama ile hash düzeyinde birebir doğrulandı. Anahtar dosyaları değiştirilmedi.
- **Font:** `files/system/SwfFont.arc` (U8) → `SWFFont.swf` (CWS/zlib) içinde DefineFont3 (tag 75), "Rockwell Std ExtraBold", 229 glif. `Ç, ç, Ö, ö, Ü, ü, ı` zaten vardı; eksik `ğ, Ğ, İ, ş, Ş` için kullanılmayan `0x110, 0x141, 0x142, 0x152, 0x153` kodları bu harflere çevrildi. Glifler taban gliflerden türetildi: ğ = g + breve (kuadratik eğri konturu), Ğ = G + breve, İ = I + `i`'nin nokta konturu, ş/Ş = s/S + `Ç`'nin taban altı çengelinin kırpılıp ölçeklenmiş konturu. İlerleme genişlikleri taban harflerden kopyalandı; diğer 224 glif artık özgün ham SHAPE baytlarıyla kopyalanır (yeniden çizilmez), kerning (1418 kayıt), ilerleme genişlikleri ve layout başlığı korunur. SWF yeniden sıkıştırıldı; SWFFont.swf 28239 → 30364 bayt, SwfFont.arc 28335 → 30460 bayt.
- **Yama:** `yama/riivolution/SJZP41.xml` + 8 ileti `.bin` + `system/SwfFont.arc` = **9 dosya** (XML hariç 508.110 bayt). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** 8 DBLE dosyası bağımsız ayrıştırıldı; 10.704 fiziksel kayıt, 5.991 kaynak metinden farklı, 3.088 özgün şarkı adı/sanatçı metadata kaydı aynen, önek/kimlik/ofset/NUL yapısı ve CSV eşleşmeleri doğrulandı. Fontta 229 glif, 5 kod değişimi, TR glifleri ve ilerleme genişlikleri yerinde; diğer 224 glifin konturları ve kerning değişmemiş; örnek "Türkçe: ğĞıİşŞ ÇçÖöÜü" ve "SÖZLEŞME ĞİŞ" görsel olarak kontrol edildi. XML 9 FST hedefini listeliyor. `python -X utf8 -B araclar/dogrula.py`: HATA 0; `python -X utf8 -B araclar/test_dble.py`: 2 test OK. Ses, müzik, video, koreografi ve şarkı sözlerine dokunulmadı.
- Cihaz/Dolphin üzerinde test edilmedi.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` iki farklı gerçek DBLE anahtar bankasını birbirine karıştırmadan korur: 380 özgün legacy anahtarı EN/NL/FR/DE/IT/ES altı ayrı native dosyada; 1.053 Wii anahtarı EU EN/ES/FR/DE/IT ve US EN/ES/FR interleaved dil sırasıyla. 1.433 native banka/anahtar satırı, 10.704 gerçek fiziksel dil kaydı, 14 bölgesel/sistem dil pozisyonu. Tek dilli native ID 16 bit key-index+zero, çok dilli native ID fiziksel 32 bit sıralı indeks; özgün ASCII key bankaları ve normal arayüz mesajlarıyla gerçek dil sırası doğrulanır. Eksik dil, kaynak bankaya göre `missing_in_key_bank` olarak görünür. JP kaynak bankası yoktur. Wii/legacy bankalarında aynı yazılı anahtar olsa bile yapay eşleme yapılmaz; 758 mevcut canonical EN/TR ilişkisinin tamamı özgün İngilizce ile denetlenir.

`ceviri/dil_karsilastirma_fiziksel.csv` özgün dosya/banka/anahtar, native ID'nin raw hex'i, byte offseti, NUL dahil byte uzunluğu, UTF-16BE metin ve kontrol etiketlerinin özgün byte konumu/hex değeriyle tüm fiziksel kayıtları korur. İki ASCII key dosyası ve sekiz UTF-16BE DBLE dosyası, header/marker/ID alanı (u16 veya u32 offset biçimi) ve kaynak NUL sonları dahil tamamen byte-exact yeniden kurulmuştur. Özgün key listelerinde LYRIC/KARAOKE/CHOREO anahtarı yoktur; şarkı adları ve sanatçı isimleri sadece kaynak metadata olarak tutulur; hiçbir ses, müzik, şarkı sözü veya video varlığı okunmadı ya da kopyalanmadı.

`ceviri/dil_kaynaklari.json` 10 gerçek FST kaynak dosyasının SHA-256 ve metadata değerlerini saklar. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız bu 10 native metin dosyasını seçmeli okuyup doğrular; `--check` mevcut kaynaktan salt okunur denetim. Mevcut canonical, 9 yama dosyası/XML ve font değişmedi.

31.12.2026: 5 gerçek DefineFont3 vektör glif, düzenlenebilir M/L/Q JSON, SVG kontur referansı, kaynak taban/slot ve metrik kanıtı `varliklar/font_vectors` altında. Önceki SwfFont.arc birebir, tam bağımsız HATA0.

01.01.2027: 758/758 canonical EN/TR kayıt sırasıyla incelendi; 113 salt şarkı/sanatçı metadata anahtarı korunarak, normal arayüz adaylarında EN/NL/FR/DE/IT/ES kaynakları karşılaştırıldı. 15 TR satırı/126 gerçek yerel kullanım (Mükemmel ve Herkes Mükemmel tutarlılığı, jenerik, bilek kayışının yönlendirmesi, çalma listesi) redakte edildi. Kaynak karşılaştırma CSV üreticisi iki EN başlığı ve Wii bankasında sahte EN hücresi oluşturuyordu. Ayrı canonical_EN başlığı, benzersiz kolon ve native EN/EU_EN eşleşme/eksik EN denetimi eklendi; 1.053 Wii satırında legacy EN boş. 1.433 gerçek banka/anahtar, 10.704 fiziksel kaynak, 10 DBLE byte-exact. Native HATA0 758/10.704/5.991 özgünden farklı/3.088 kaynak metadata, 224 eski+5 yeni glif ve 1.418 kerning; 2/2 DBLE test, 9 FST 507.518 B. Sekiz metin BIN dışında font/XML ve fiziksel kaynak arşivi aynen. Cihaz testi yok.
