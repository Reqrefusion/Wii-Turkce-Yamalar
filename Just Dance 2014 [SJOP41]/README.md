# Just Dance 2014 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Just Dance 2014 |
| Title ID | `SJOP41` |
| Bölge | PAL |
| WBFS klasörü | `Just Dance 2014 [SJOP41]` |
| Kaynak imaj | `E:\wbfs\Just Dance 2014 [SJOP41]\SJOP41.wbfs` (4324 MiB) |
| Veri dosyası sayısı | 111 |
| Durum | Tamamlandı — `BundleLogic_WII.ipk` içindeki `localisation.loc8` (11 dil × 3795 dize) Türkçe; `WiiFontEU.brfnt` RFNT fontuna 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) eklendi; 2 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 12, metin (txt/xml/json/ini): 3, CSV tablo: 2, font (brfnt/bfn): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SJOP41.txt`](../raporlar/dosya-listeleri/SJOP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SJOP41.xml` ve `riivolution/SJOP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/BundleLogic_WII.ipk` (UbiArt IPK v5) içindeki `enginedata/localisation/localisation.loc8`.
  - `localisation.loc8`: `u32 dil sayısı (11)`, `u32 0`, `u32 dize sayısı (3795)`; ilk dil bölümü hemen `u32 id + u32 uzunluk + UTF-8 dize` kayıtlarıyla başlar; izleyen her dil bölümü `u32 dil kimliği + u32 kayıt sayısı + kayıtlar` yapısındadır. Dil kimlikleri: 0, 1, 3, 4, 5, 8, 12, 13, 14, 15, 16 (11 dil). Dosya sonunda 80 baytlık bir kuyruk vardır.
  - `ceviri/localisation.csv` (ID, EN, TR): 3795 kayıt (3429 benzersiz İngilizce metin; satır satır 3521 çeviri birimi) Google Translate ile çevrildi; `[C:...]`, `[var:...]`, `[icon:...]`, `#NOA#NED#` gibi biçimlendirme belirteçleri ve satır başına `bB`/`aA`/`kC` önekleri korundu. 11 dil bölümünün tamamı aynı Türkçe metinle dolduruldu. 27.12.2026: 3795 kayıt tek tek redakte edildi, 1396 satır düzeltildi; 4 eksik metin tamamlandı, 12 bozuk veya eksik kontrol dizisi onarıldı; özgün EN, kimlikler ve satır sonları korundu.
  - IPK: 1609 girdinin tamamı ham (sıkıştırmasız) saklanıyordu; yalnızca `localisation.loc8` yeniden yazıldı (1638795 → 1670621 bayt), diğer 1608 dosyanın baytları değiştirilmedi, tablo ofsetleri/boyutları yeniden hesaplandı; IPK 5787761 → 5819587 bayt.
- **Font:** `files/WiiFontEU.brfnt` (RFNT; FINF/TGLP/CWDH/CMAP; 115604 bayt; 189 kod: ASCII + Latin-1). `Ç, ç, Ö, ö, Ü, ü` vardı; `ğ, Ğ, ı, İ, ş, Ş` yoktu. Kullanılmayan 6 Latin-1 glifi (0xA1–0xA6) donor seçildi; glif bitkileri `brfnt_tr.turkce_glifler` ile taban harflerden türetildi (g/G + breve, i noktası, I + nokta, s/S + Ç çengeli), metrikler taban harflerden kopyalandı. RFNT sonuna yeni bir `CMAP` (method 1, 0x011E–0x015F) bloğu eklenip 6 Türkçe kod noktası gliflere bağlandı; RFNT boyutu 115604 → 115756 bayt.
- **Yama:** `yama/riivolution/SJOP41.xml` + `files/BundleLogic_WII.ipk` + `files/WiiFontEU.brfnt` = **2 dosya** (~5,71 MB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** IPK 1609 girdi ve tablo yapısı korunarak yeniden ayrıştırıldı; 1608 dosya bayt bayt aynı, `localisation.loc8`'in 11 dil bölümündeki 3795×11 dize CSV ile birebir, kuyruk korunmuş. Fontta 195 kod (189 + 6), TR kodları ve türetilmiş glifler/metrikler doğru, diğer glifler değişmemiş; örnek görsel kontrol `sjop_font_sample.png`. XML 2 dosyayı listeliyor, 0 hata.
- Cihaz/Dolphin üzerinde test edilmedi.
- **Araç onarımı:** Yama dizinini önceden silme kaldırıldı; hatalı/boş çeviri, yinelenen ID, değişmiş EN, kontrol dizileri, LOC8 sınırları ve IPK hedef/metadata doğrulanmadan çıktı yazılmaz. 4 regresyon testi ve bağımsız `araclar/dogrula.py` HATA 0. Font ve XML değiştirilmedi.

### Özgün LOC8 dil arşivi
11 gerçek native dil bölümü, 3795 sayısal kimlik ve 41745 fiziksel kayıt; EN kanonik eşleşmesi doğrulandı, diğer diller özgün sayısal bölüm kimliği ile saklandı. Yer tutucu bayt ofsetleri, UTF8 kayıtları ve bölüm/kuyruk bilgileriyle bütün LOC8 birebir yeniden oluşturulur. `python -B araclar/dil_karsilastirma.py --check`: DIL HATA 0. Türkçe tablo ve yama değişmedi.

Altı yeni Türkçe I4 glif 26×36 PGM maskeleri ve kaynak SHA/GID/ROI/metrik planına ayrıldı; üretici bunları tüketir. Hedef dışı atlas/metrikler birebir; HATA 0. Eski RFNT başlığındaki blok sayısı hatası 31.12.2026 tarihinde ayrı onarıldı: `WiiFontEU.brfnt` yalnızca 0x0F ofsetindeki tek bayt 05→06, 6 fiziksel/bağlı blok; font boyutu 115.756 B ve diğer tüm baytlar aynı. Eski SHA-256 `0d1a3d6363f492f4847d0d5adb6f55cedcf84e449f10f106f9af39e9015bac8a`, yeni `91adf4371cc6e859b9f39a7691758c003a94be3db1618c261278649b9735d663`. IPK/XML/CSV/dil karşılaştırma ve kaynak disk değişmedi. Cihaz testi bekliyor.
