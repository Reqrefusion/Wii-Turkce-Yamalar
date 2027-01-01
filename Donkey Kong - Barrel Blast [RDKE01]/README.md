# Donkey Kong: Barrel Blast Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Donkey Kong: Barrel Blast |
| Title ID | `RDKE01` |
| Bölge | USA |
| WBFS klasörü | `Donkey Kong - Barrel Blast [RDKE01]` |
| Kaynak imaj | `E:\wbfs\Donkey Kong - Barrel Blast [RDKE01]\RDKE01.wbfs` (424 MiB) |
| Veri dosyası sayısı | 987 |
| Durum | Tamamlandı — `files/data/text/*.bin` 70 dosyada 453 dize / 338 benzersiz metin (402 fiziksel değişim) Türkçe; `defaultfont.fnt` fontuna 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) eklendi; 71 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 210, metin (txt/xml/json/ini): 30, CSV tablo: 2, font (brfnt/bfn): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RDKE01.txt`](../raporlar/dosya-listeleri/RDKE01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RDKE01.xml` ve `riivolution/RDKE01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/data/text/*.bin` (70 metin dosyası; 453 dize / 338 benzersiz metin).
  - Biçim: `u32 count` + `count × u32` ofset dizisi (değer **UTF-16 kod birimi** cinsinden; gerçek konum = `(4+4*count) + 2*offset`) + NUL sonlu UTF-16BE havuzu. İlk ofset sıfır değilse baştaki kod birimleri önek olarak korunur.
  - Dizelerde `FFFF` + komut dizileri bulunur (`FFFF 000D` satır sonu, `000C`, `0004`, `0011`, parametreli `0006`, `0007`, `0009`, `001E`); bunlar `⟦HEX⟧` token'ı olarak korunup çeviriden sonra geri yazıldı.
  - Kaynak karşılaştırmalı redaksiyon: 13 mevcut çeviri satırının anlamı veya doğal Türkçesi düzeltildi (8 fiziksel BIN).
  - `ceviri/strings.csv`: 338 kaynak anahtarı doğrulandı. 440 oynanış kaydının 402'si çevrildi/değişti; 13 geliştirici test kaydı bayt düzeyinde korundu. Tümü büyük harfli dizelere Türkçe büyük harf uygulandı; uzun tek satırlı metinler özgün genişliğe sarıldı.
- **Font:** `files/data/text/defaultfont.fnt` (110752 bayt).
  - 0x40 başlık (`u16 455`), 0x40..0x3CE 455 `u16` kod tablosu, 0x3CE..0x75E **456** × 2 bayt metrik (`(a, c)`: sol boşluk, bitmap genişliği px; `kod[k]` → `metrik[k+1]`), 0x75E'de 2 bayt dolgu, 0x760'tan bitmap akışı.
  - Bitmap: her kod için sırayla `tw = ceil(c/8)` adet 96 baytlık blok (3 adet 8×8 GX I4 tile, satır-major, yüksek nibble soldaki piksel); ekran yönüyle aynı (çevirme yok). Toplam 1134 blok, dosya tam 0x760 + 1134×96 = 110752 baytta biter.
  - Ç, ç, Ö, ö, Ü, ü kodları ve glifleri zaten mevcuttu. Eksik `ğ, Ğ, ı, İ, ş, Ş` için uzun karakter testi dışında metinlerde kullanılmayan 6 kod noktası (0x391..0x396 Yunan harfleri) bu harflere çevrildi; metrikleri taban harften (`g, G, i, I, s, S`) kopyalandı; glifler taban gliflerden türetildi (ı: nokta kaldırılıp gövde uzatıldı; İ: I + nokta; ğ/Ğ: g/G + breve; ş/Ş: s/S + çengel). Yeni font 110560 bayt.
- **Yama:** `yama/riivolution/RDKE01.xml` + 70 `.bin` + `defaultfont.fnt` = **71 dosya** (~0,16 MB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** 70 `.bin` dosyasının tamamı UTF-16BE havuz/offset yapısıyla yeniden ayrıştırıldı; tüm dizeler CSV ile birebir, `FFFF` kontrol token'ları korunmuş, ofsetler artan. Font başlığı/dolgusu/metrik tablosu yapısal olarak doğrulandı, ASCII glifleri değişmemiş, 6 Türkçe glif ve metrikleri yerinde; örnek "Türkçe: ğĞıİşŞ ÇçÖöÜü" görsel olarak kontrol edildi. XML 71 FST hedefini listeliyor (170.588 bayt). `python -X utf8 -B araclar/dogrula.py`: HATA 0; bağımsız UTF-16BE ofset, önek, kuyruk, 1.366 kontrol komutu, 449 özgün ham glif/metrik ve 6 yeni Türkçe glif doğrulandı. `python -X utf8 -B araclar/test_yama_uret.py`: 2 test OK.
- Kalan performans testi: cihaz/Dolphin üzerinde görüntü kontrolü.

### Özgün fiziksel metin arşivi
70 gerçek FST text BIN, 453 fiziksel kayıt ve 338 benzersiz EN kaynak değeri. Yerel ofset/UTF16BE birimleri, komutlar ve NUL/kuyruk, özgün dosyaları bayt düzeyinde yeniden kurar. Bu ABD diskinde doğrulanmış ikinci dil bankası yok; 13 geliştirici test kaydı ayrı işaretli. `python -B araclar/dil_karsilastirma.py --check` ve `python -B araclar/dogrula.py`: HATA 0 (71 FST). CSV/yama/XML değişmedi.

6 Türkçe glif gerçek 24 satırlı GX I4 PGM ve varliklar/font/plan.json kaynak SHA, fiziksel slot/offset/metrik planına ayrıldı; üretici maskeleri tüketir, 449 diğer özgün glif ve metrikleri kayıpsız korunur. Tam defaultfont.fnt eski yama ile byte-exact, 71 FST/170.588 B HATA 0; kaynak atlas/medya yok.

01.01.2027: 338/338 canonical metin satırı EN/TR olarak sırayla incelendi; yerel Japonca UTF-16BE gömülü kaynak da çözülerek doğrudan karşılaştırıldı (ikinci dil bankası yok). 10 gerçek TR düzeltmesi, 12 fiziksel kullanım (8 BIN); örneğin 10 ayrı rakip yerine Japonca kaynakta belirtilen 10 kez devirme, Tiny/Diddy hedefleri ve süre rekoru. Geliştirici/font test kayıtları, token dizileri, kaynak alanları, 6 glif, diğer 63 payload ve XML aynen. DIL HATA0 70 kaynak BIN/453 kayıt, native HATA0 338 anahtar/440 oynanış/13 debug/1366 kontrol/449 özgün +6 yeni glif/71 FST 170.640 B; 2/2 regresyon testi. Cihaz testi yok.
