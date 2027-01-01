# Disney Epic Mickey 2: The Power of 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Disney Epic Mickey 2: The Power of 2 |
| Title ID | `SERP4Q` |
| Bölge | PAL |
| WBFS klasörü | `Disney Epic Mickey 2 - The Power of 2 [SERP4Q]` |
| Kaynak imaj | `E:\wbfs\Disney Epic Mickey 2 - The Power of 2 [SERP4Q]\SERP4Q.wbfs` (4330 MiB) |
| Veri dosyası sayısı | 2465 |
| Durum | Tamamlandı — oyunun kendi resmi TURKISH_RVL.dct sözlüğü ve UIfont_tu.pak fontu İngilizce yerine atandı; Riivolution yaması hazır. |
| Aday dosyalar | metin: 9, INI: 1, XML: 3, CSV: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SERP4Q.txt`](../raporlar/dosya-listeleri/SERP4Q.txt) |
<!-- OTOMATİK:SON -->

## Durum: RESMİ TÜRKÇE YERELLEŞTİRME ETKİNLEŞTİRİLDİ

- Oyun diskinde **resmi Türkçe** dosyalar mevcut:
  - `files/Localize/TURKISH_RVL.dct` (561.115 bayt)
  - `files/packfiles/UIfont_tu.pak` (57.728 bayt)
- Yamada İngilizce dosyalar bu resmi Türkçe dosyalarla değiştirildi:
  - `Localize/ENGLISH_PAL_RVL.dct` ← `TURKISH_RVL.dct`
  - `Localize/ENGLISH_NTSC_RVL.dct` ← `TURKISH_RVL.dct`
  - `packfiles/UIfont_en.pak` ← `UIfont_tu.pak`
  - `packfiles/UIfont_tu.pak` ← `UIfont_tu.pak`
- Makine çevirisi kullanılmadı; resmi Türkçe metin ve font etkinleştirildi.
- **Riivolution yaması:** `yama/riivolution/SERP4Q.xml` + **4 dosya, ~1,18 MB**.
- **Doğrulama:** XML'de 4 dosya mevcut, eksik yok; dosya boyutları kaynak resmi Türkçe dosyalarla birebir aynı.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Çalışma dosyaları

- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "Disney Epic Mickey 2 - The Power of 2 [SERP4Q]"`

30.12.2026: Resmî Türkçe dosyaların SHA-256 manifesti, silme yapmayan çevrimdışı üretici ve bağımsız `araclar/dogrula.py` eklendi. 4 gerçek FST hedefi 1.237.686 B özgün resmî Türkçe kaynakla birebir HATA 0. Yama dosyaları aynen korundu.

### Özgün resmi dil arşivi
22 gerçek kaynak dil/dil varyantı (resmi TR dahil),7700 ortak native DICT anahtarı/169400 fiziksel dil hücresi. Korece özgün banka tamamen boş; Arapça ve diğer eksik değerler özgün haliyle tutuldu. READONLYRIGHTS ve StringIDs 14950 yardımcı kayıt ayrı, dil değil. 24 native DICT dosyasının başlık/offset/UTF8 NUL/kaynak byte aralıkları eksiksiz doğrulanır. `python -B araclar/dil_karsilastirma.py --check` ve `python -B araclar/dogrula.py`: HATA 0, 4 resmi Türkçe FST1237686 B byte-exact.

31.12.2026: resmi Türkçe Nazhdak fontunun 189 native metrik/glyph kayıt özeti, 12 gerçek Türkçe DefineFont3 şekli, kaynak PAK/tag SHA ve doğrulama aracı `varliklar/official_font` altında. İki resmi font yama kopyası birebir; yeni raster/çizim üretilmedi.
