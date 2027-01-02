# Medal of Honor: Heroes 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Medal of Honor: Heroes 2 |
| Title ID | `RM2E69` |
| Bölge | USA |
| WBFS klasörü | `Medal of Honor Heroes 2 [RM2E69]` |
| Kaynak imaj | `E:\wbfs\Medal of Honor Heroes 2 [RM2E69]\RM2E69.wbfs` (1652 MiB) |
| Durum | Tamamlandı — 3 `eng_us.loc` (LOCL) dosyasında 3091/3207 dize çevrildi; 44 GFN fonta 6 Türkçe glif eklendi; 47 dosyalık Riivolution yaması hazır. |
<!-- OTOMATİK:SON -->

- **Metin:** `files/locale/eng_us.loc`, `files/locale/trc/eng_us.loc`, `files/netcore/locale/eng_us.loc` (LOCL, UTF-16LE). 3207 kayıt; 39 sayı/sembol kaydı kaynakla aynı.
- **Font:** 44 ayrı `FntG` dosyası ve arşivlere (`level_a.str`, `realfont.viv`, `netcore*boot.viv`) gömülü kopyalar. Oyun gömülü kopyaları kullanır.
  - Atlas büyütülmez. Türkçede geçmeyen `Ñ ñ Ì ì Ò ò` yuvaları `Ğ ğ İ ı Ş ş` yapılır (`araclar/gfn_yerinde.py`, yuva eşlemesi `araclar/gfn_native.py` → `ESLEME`). Bazı küçük fontlarda `Ã ã` olmadığı için `Ñ ñ` seçildi; jenerikteki "Bergantiños" bu yüzden `n` ile yazılır.
  - Glif kaydı bazı fontlarda 12, bazılarında 16 bayttır.
- **Yama:** `yama/riivolution/RM2E69.xml`: tam dosyalar + gömülü fontlar için 4 bayta hizalı parça yamaları.
- **Üretim / denetim:** `python -B araclar/yama_uret.py`, `python -B araclar/dogrula.py` (HATA 0).
- **Dolphin (02.01.2027):** açılış telif ekranı ve kayıt sorusu Türkçe harflerle doğru. Bölüm içi yazılar oynanarak denenmedi.
- **Kayış ve Wii Zapper ekranları:** Türkçe (`araclar/kayis_ciz.py --id RM2E69`, `trc_strap_s/w.viv` içindeki RefPack'li görseller, yerinde parça yaması). Dolphin'de görüldü.
