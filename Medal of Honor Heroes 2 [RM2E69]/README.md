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

- **Metin:** `files/locale/eng_us.loc`, `files/locale/trc/eng_us.loc`, `files/netcore/locale/eng_us.loc`
  - LOCL (UTF-16LE): `0x14`’te `LOCL`, `+0x04` boyut, `+0x0c` dize sayısı, `+0x10`’dan ofset tablosu, 4 bayta hizalanmış NUL sonlu dize havuzu.
  - Toplam 3207 dize; 3091’i çevrildi (çeviri tablosu: `ceviri/loc.csv`).
- **Font:** `files/fonts/**/*.gfn` ve `files/netcore/fonts/*.gfn` (44 GFN):
  - `FntG`; 12 baytlık glif kayıtları (`char,w,h,x,y,xoff,yoff,advance`), GX I4 atlas.
  - Atlas 32 px büyütülüp kaynak gliflerden `ğ, Ğ, ı, İ, ş, Ş` türetildi; kayıtlar eklendi, görüntü header/atlası taşındı.
- **Yama:** `yama/riivolution/RM2E69.xml` + 3 LOCL + 44 GFN = **47 dosya**.
- **Test edilmedi** (Dolphin/gerçek cihaz).

31.12.2026 LOCL native kaynak denetimi: 2692 benzersiz / 3207 fiziksel kayıt, 2790 kaynak değerden farklı çıktı. Boş TR içeren 39 dolu kaynak (31 sayı, 5 sembol/boşluk, 3 geniş karakter repertuarı) kaynakla birebir; yeni çeviri yapılmadı. Özgün üç dosyanın 0x18 LOCL boyut alanı tüm chunk uzunluğuna eşit (dosya boyu - 0x14). Önceki üreticide 8 bayt eksik hesaplanan bu alan üç çıktıda düzeltildi; diğer tüm byte, UTF-16LE metinler, ofsetler ve diğer 44 font payloadı birebir. Bağımsız LOCL/XML doğrulayıcı eklendi. Font alanı ayrı inceleme; cihaz testi yok.

31.12.2026 native GFN format düzeltmesi: Eski ortak 12 bayt üreticisi bu oyunun 42 gerçek metin fontunu yanlış ayrıştırdığı için özgün 16 bayt glif tablosu/kerning bölgesi kaybolmuş ve eklenen glifler declared sayıya alınmamıştı. Özgün 44 GFN kaynakta 2 auxgraph ikon fontu 12 bayt (A-O) ve 42 metin fontu 16 bayt; 0x18 gerçek kerning işaretçisi, 0x1c/0x30 görüntü işaretçileri ile 0x0a declared glif sayısı doğrulandı. 1143 kaynak kerning owner alanının count/index eşitliği kanıtlandı. Oyun-yerel gfn_native.py (NumPy) 221 gerçek bitmap Türkçe glifi native tablonun içine ekler, 31 özgün Türkçe glif korunur. 42/42 metin fontu 6/6 declared hedef; 2 ikon fontu ve 5 zaten tam Türkçe glifli metin fontu kaynakla birebir. 8415 özgün glif kaydı, metrics, kerning tablosu, özgün atlasın tüm baytları, palette ve diğer tail baytları birebir. Yalnız gerekli fontlarda alt native tile şeridi (yeni glifler) ve kaynakla kanıtlanan count/size/pointer/UV alanları eklenir. Beş örnek yeni glif seti görsel incelendi. Bağımsız gfn_dogrula.py eski pikselleri, declared tabloyu, kaynak alanları ve yeni glyph alanlarını doğrudan doğrular. LOCL ve XML font düzeltmesinde değişmedi. 47 FST / 1.330.424 bayt, cihaz/Dolphin testi yapılmadı.

## Düzenlenebilir GFN çalışma girdileri

25 kaynak SHA grubu için gfn_plan.json ve yalnız 19 benzersiz ek glif şeridi (4-bit indexed PNG) varliklar/fontlar/ altında saklanır. Toplam 113 eşsiz / 221 fiziksel yeni raster, JSON 49.373 B + PNG 9.387 B (58.760 B), özgün font/atlas arşivleri çoğaltılmaz. Normal üretici doğrudan bu düzenlenebilir plan ve indeks rasterını tüketir; kaynak SHA, native kayıt/ROI ve bütün özgün atlas/kerning/palette byte korunumunu bağımsız doğrular. Başlangıç planı 44 mevcut GFN payloadını SHA-256 byte-identical yeniden üretir. İçe/dışa aktarma, font-only yeniden üretim ve türetilmiş önizleme komutları araclar/gfn_plan.py ve varliklar/fontlar/README.md içindedir.

Özgün fiziksel LOCL arşivi: FST’deki gerçek üç eng_us banka, 3207 fiziksel ve 2692 benzersiz kaynak değer; özgün pointer alias ve byte boşlukları, UTF16LE alanları, kontrol belirteçleri ve native başlık saklanır. Kaynak dosyalar birebir yeniden oluşturulur, ikinci gerçek dil bankası yok. `python -B araclar/dil_karsilastirma.py --check` ve `python -B araclar/dogrula.py` HATA 0; 47 FST, metin/atlas/yama aynı.
