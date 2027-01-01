# LEGO Star Wars: The Complete Saga Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | LEGO Star Wars: The Complete Saga |
| Title ID | `RLGP64` |
| Bölge | PAL |
| WBFS klasörü | `LEGO Star Wars [RLGP64]` |
| Kaynak imaj | `E:\wbfs\LEGO Star Wars [RLGP64]\RLGP64.wbfs` (3100 MiB) |
| Veri dosyası sayısı | 14218 |
| Durum | Tamamlandı — `Stuff/Text/*.txt` 9 dil dosyasında 1427 anahtar Türkçe; `STARWARS_FONT_NGC.FNT` fontuna 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) eklendi; 10 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | metin (txt/xml/json/ini): 1263, font (brfnt/bfn): 55, U8 arşivi (.arc): 16, CSV tablo: 5 |
| Dosya listesi | [`raporlar/dosya-listeleri/RLGP64.txt`](../raporlar/dosya-listeleri/RLGP64.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RLGP64.xml` ve `riivolution/RLGP64/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/Stuff/Text/{english,french,german,italian,spanish,danish,japanese,Polish,Russian}.txt` (anahtar `"metin"`, UTF-8 BOM, `;` yorumları).
  - `ceviri/metin_tr.csv` ile 1427 İngilizce anahtarın tamamı çevrildi; `%s`, `%i`, `%d`, `%.1f`, `%%` yer tutucuları korundu.
  - 9 dil dosyasındaki geçerli anahtarlar Türkçe metinle değiştirildi; klavye etiketi gibi İngilizce dosyada olmayan 22 ek anahtar ve `*_credits.txt` dosyaları olduğu gibi bırakıldı.
  - `japanese/Polish/Russian` dosyalarında `574` anahtarı `Sith'in İntikamı` olarak güncellendi.
- **Font:** `files/Stuff/Text/STARWARS_FONT_NGC.FNT` (265.760 bayt, 512×512 C8 doku + 256 renk RGB5A3 palet, 177 glif).
  - Gömülü doku `0xbc0`, palet `0x40bc0`, charmap `0x8ac` (179 giriş), glif kayıtları `0x60` (12 bayt: x, y, genişlik; satır yüksekliği 48).
  - Kullanılmayan glif hücreleri (`ß/ÿ`, `Å`, `Í`, `´`, `ø`, `Ø`) `ğ, Ğ, ı, İ, ş, Ş` için yeniden kullanıldı; glifler `g, G, i, I, s, S, ç, Ç` tabanlarından türetildi (breve, nokta/dotless, çengel).
  - Sahte Ermeni charmap girdileri `U+0531..U+0536` → Türkçe kod noktaları `U+011F, U+011E, U+0131, U+0130, U+015F, U+015E` olarak değiştirildi; `ç, ö, ü, Ç, Ö, Ü` fontta zaten vardı.
- **Yama:** `yama/riivolution/RLGP64.xml` + `files/Stuff/Text/` altında 9 `.txt` + 1 `.FNT` = **10 dosya**.
- **Doğrulama:** 9 dil dosyasında anahtar sırası korundu; İngilizce 1427/1427 anahtar çevrildi; font 265.760 bayt kaldı, 6 Türkçe karakter charmap'te ve glif kutuları dolu; XML 10 dosyayı listeliyor. `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Test edilmedi** (Dolphin/gerçek cihaz).

### Kaynak denetimli Türkçe redaksiyon

- 36 İngilizce kaynak anahtarının Türkçe metninde anlam, oyun menüsü dili, kayıt terminolojisi ve yazım düzeltildi; diğer kaynak alanları aynen. Örnekler: yeni süre/puan rekoru, Karbonit içinde dondurulmuş, kara hız aracı tutarlılığı, kayıtlı oyunu sil, Memory Stick'in yeterli alanı, otomatik kaydın numaralı kayıt yuvası. Bu bir redaksiyon grubu; tüm 1.427 anahtar için baştan sona yeni edebî inceleme tamamlandığı iddia edilmez.
- 11 gerçek yerel dil/anahtar varyantı, `ceviri/locale_overrides.csv` üzerinden özgün yer tutucu dizilerine göre düzenlendi. Beş Memory Stick kayıt mesajındaki %i, Danca [%A], Almanca sabit 82 KB ve %s içermeyen uyarı, Lehçe/Rusça sabit oyun adı ve Rusça [X] korunur. EN kaynaktaki bütün % biçim işaretleri, köşeli düğme etiketleri (küçük/büyük harf dahil) ve ~ işaretleri doğrulanır. Yeni üretici strict denetimi giren kaynakla farklı kontrol dizisini reddeder; dört birim testi geçti.
- Üreticiden bağımsız `araclar/dogrula.py` gerçek kaynak TXT bölümlerini UTF-8 BOM, kaynak anahtar sırası, fiziksel satır sonları, yorum/teknik alanlar, çok satırlı ve bozuk tırnak kayıtları ve tüm değiştirilmemiş aralıklarla ayrı ayrı doğrular. 1.427 EN kaynak anahtarından 1.426 dolu, bir boş kaynak aynen. Tüm dillerde 11.100 hedeflenen fiziksel kayıt, 9.734 değiştirilmiş, 238 hedef dışı/boş kayıt birebir. Bir önceki yama ile karşılaştırmada yalnız 306 fiziksel kayıt farklı.
- Font yerel 177 glif/179 charmap girdisi ve 6 yeniden eşleme bağımsız doğrulandı; yalnız bu altı glif hücresi ve eşleme kaydı değişmiş, diğer atlas pikselleri, metrikler, başlık ve palet kaynakla aynı. Önceki yayımlanan FNT tamamen aynı SHA256 `b7e340faca99bb8a17787c325882312a15cf934c4a675edfe1c03155e32d2982`.
- Gerçek FST bağımsız doğrulama için yalnız `fst.bin` dosyasını ayrıca `%LOCALAPPDATA%/Temp/opencode/wii/RLGP64/fst-check/DATA/sys/` altında çıkarın (veya ana kaynak `kaynak/DATA/sys/` içinde tutun). `python -B araclar/yama_uret.py`, `python -B araclar/dogrula.py` HATA 0: 10 FST hedefi 852.594 bayt. 9 metin dosyası güncellendi; önceki font ve tüm hedef yolları korunur. Ses/müzik/video/diğer kaynaklar değiştirilmedi. Wii/Dolphin gerçek test yapılmadı.

### Özgün dil ve fiziksel kayıt arşivi

Dokuz gerçek dilde 1451 sayısal anahtar ve 11338 fiziksel kayıt saklandı. Kayıp, boş ve tekrar eden anahtarlar ayrı durumlarla gösterilir; yinelenen değerler fiziksel tabloda tutulur. Kaynak denetimi, UTF-8 BOM/CRLF, belirteçler, kayıt ham baytları ve 1273 aralık (yorum/boşluk) ile tam dosya SHA karşılaştırması sağlar. `python -B araclar/dil_karsilastirma.py --check` ve `python -B araclar/dogrula.py`: HATA 0. Türkçe CSV, 10 yama hedefi ve XML değişmedi.

### Duzenlenebilir C8 font girdileri

varliklar/native_glyphs/ alti Turkce P-mode indexed PNG glif crop, kaynak/donor SHA, RGB5A3 palet/alpha ve native metrik manifesti. Varsayilan uretici PNG'leri dogrudan tuketir, RLGP64_GLYPH_MODE=generated eski donor render yolu. Bagimsiz native_glyphs.py ve dogrula.py HATA 0; staging FNT onceki b7e340f... SHA ile byte-exact. Canonical CSV, kaynak dil arsivi ve yama dosyalari degismedi.
