# Just Dance: Best Of Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Just Dance: Best Of |
| Title ID | `SJTP41` |
| Bölge | PAL |
| WBFS klasörü | `Just Dance Best Of [SJTP41]` |
| Kaynak imaj | `E:\wbfs\Just Dance Best Of [SJTP41]\SJTP41.wbfs` (2710 MiB) |
| Veri dosyası sayısı | 92 |
| Durum | Tamamlandı — `JD3BESTOF.bf` (ABE BigFile) içindeki 3 İngilizce metin kaydı (`1730021a.bin`, `1730021b.bin`, `1730021f.bin`; 3227 + 37 ek satır) Türkçe; `WiiBitmapFontType1.brfnt` fontuna Türkçe glifler eklendi; 6 FST hedefli Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 12, CSV tablo: 2, font (brfnt/bfn): 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SJTP41.txt`](../raporlar/dosya-listeleri/SJTP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SJTP41.xml` ve `riivolution/SJTP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Arşiv:** `DATA/files/JD3BESTOF.bf` (69853688 bayt) bir Ubisoft Magma "ABE" BigFile'dır (`ABE\0`, sürüm 5). 0x14d8'deki ad tablosu 1299 geçerli kayıttır (200 baytlık kayıt: +12 ad, +100 blok boyu, +120 ofset, +124 hizalama, +128 açılmış boy); veri blokları 32 bayt başlıklıdır: `(sıkıştırılmış boy, açılmış boy, 0, tip)`. Tip 4 = LZO1X blokları, tip 2 = ham. Archive içindeki metin kayıtları 17300219 (FR), 1730021a/1b/1f (İngilizce varyantlar), 1730021c (DE), 1730021d (IT), 1730021e (ES); 17300220/221 küçük debug tablolarıdır.
- **Metin biçimi:** LyN "Localisation" nesnesi; art arda 9 bölüm. Her bölüm: başlık (20/24/28 bayt), N × 28 baytlık `(u32 tag, u32 ofset)` kaydı, u32 birim sayısı ve NUL sonlandırılmış UTF-16LE dize havuzu. Ofsetler havuz başından kod birimi cinsindendir. Başlıkta `X = bölüm boyu - (başlık boyu - 12)`, `Y = X + 8*N - 4`; kök bölümün ilk alanı dosya boyu - 4'tür. Dizeler çevrilince havuz, bölüm boyu, ofsetler ve X/Y yeniden hesaplanır.
- **Çeviri:** `ceviri/localisation.csv` (`ID,BOLUM,EN,TR`, 3227 satır) 1730021a içindir; 1730021b/1f için `ceviri/ek_dosyalar.csv` (`Dosya,BOLUM,ID,EN,TR`, 37 satır) farklı dizeleri taşır. 1730021a'da 1021, 1730021b'de 1020, 1730021f'te 1035 dize değiştirildi. Menü/yardım/başarımlar için Just Dance 3 SE çeviri önbelleği ve elle düzeltmeler kullanıldı; şarkı adları/sanatçı adları (bölüm 1/2), harf/yıldız jokerleri, `*Medal_Description_*` yer tutucuları ve marka adları bilinçli olarak değiştirilmedi. Kredi listesindeki `aA/bB` rol satırları çevrildi.
- **ABE yaması:** Değişen 3 kayıt (`1730021a.bin`, `1730021b.bin`, `1730021f.bin`) `JD3BESTOF.bf` içinde tip 2 (ham, 32 bayt başlık + veri + 64 bayt dolgu) olarak sona/yerlerine yazıldı; diğer 1296 kayıt ve dosya baytları birebir korundu. `JD3BESTOF.bf` 69853688 → 70277834 bayt. Riivolution tek dosya değiştirebildiği için yama bu arşivin tamamını (`yama/riivolution/SJTP41/files/JD3BESTOF.bf`, ~67 MiB) içerir.
- **Font:** `WiiBitmapFontType1.brfnt` (7362 eşleme, I4) `araclar/brfnt_tr.py` ile yamalandı; `ğĞıİşŞ` glifleri eklendi, dosya boyutu 4571612 bayt değişmedi. `WiiFontEU.brfnt` (189 eşleme, yalnız doğrudan tablolar, CMAP method 2 yok) değiştirilmedi. Çeviride kullanılan 108 farklı karakterin tamamı (eksik: kaynak fontta da bulunmayan `≈`, `◊`) yamalı fontta kapsanıyor.
- **Yama:** `yama/riivolution/SJTP41.xml` + `files/JD3BESTOF.bf` + `files/WiiBitmapFontType1.brfnt` = **2 dosya**, 71,38 MiB. `araclar/yama_uret.py` kaynaktan yeniden üretir.
- **Doğrulama:** `araclar/dogrula.py` — ABE 1299 kayıt/3 değişen, değişmeyen 1296 kayıt bayt bayt aynı, 3 metin dosyasında 9 bölümün tag/ek alanları ve başlık X/Y bağıntıları korunmuş, 3076 dize CSV EN/TR ile birebir, TR glifleri eklendi, XML 2 dosya; **HATA 0**.
- **Bilinen sınır:** 17300219/1c/1d/1e (FR/DE/IT/ES) dosyaları çevrilmedi; İngilizce oyun dilinde 1730021a/1b/1f varyantlarından hangisi kullanılırsa kullanılsın Türkçe metin gelir. Cihaz/Dolphin üzerinde test edilmedi.

## Native LyN font (29.12.2026)

- Gerçek C0DE v4 menü fontları `c5803f05` ve `c5803f15` (`fff19953.bin` kaynak ofsetleri 0xda462 ve 0xdc58e, her biri 200 glif) Türkçe 6 ek harfin tamamından yoksundu. Eski bağımsız BRFNT'nin yanında iki gerçek native haritaya 12 yeni Türkçe eşleme / 18 katman glifi eklendi. Her biri 206 glif ve tüm 12 Türkçe karakter kapsanır. `≈◊√‰‡` özel arayüz simgeleri, 22 karakterli sayısal font, 400 önceki eşleme/metrik ve 3 atlasın özgün CMPR verisi birebir. 3 malzeme kaydı ve doku bağlantıları JD3 eş örnekleriyle byte-birebir doğrulandı. Diğer 531 native kaynak ve 8 doku tamamen aynı.
- Kaynak DOL SHA256 `6b37ede5502c78e5f61affd0488067c5c5779fbc2e45b26d7b23a6ed29687259`; C0DE yükleyici VA 0x802994e4-0x802999a8, malzeme boyut aktarımı 0x802a181c-0x802a1834, yatay çizim ürünleri 0x802a3400-0x802a3478, 0x802a3668-0x802a36dc ve 0x802a418c-0x802a4200. Geometrik işlem önceki JD3 ile aynıdır; atlas yatayda iki katına çıktığında X koordinatları ve yan ofsetleri yarıya, font genişlik çarpanı iki katına çıkarılır; Y değişmez. DOL'a yazılmaz.
- Yalnız iki font kaynağı BF sonuna eklenir, önceki 70.277.834 baytlık BF SHA256 `0825ee737b6c59bba0146235216b372524bfc4b7dd03adfdf33190356615e44f` birebir geri kazanılır. 1297 diğer BF kaydı ve önceki WiiBitmapFont yaması aynen korunur. Tüm ses/müzik/medya ve metin kayıtları değiştirilmemiştir. Yeni BF 71.622.210 bayt SHA256 `6d24bc6b4b444ef504a2322cb38abfa7b99d589aba089f7656efde2d7b7debec`; 2 FST hedefi 76.193.822 bayt.
- `python araclar/yama_uret.py --font-only` önceki doğrulanmış arşivden yalnız native fontu üretir, mevcut çıktıda deterministik yeniden üretim hashini karşılaştırır. `python araclar/font_dogrula.py` bağımsız native font/önceki BF/medya hash denetimi; `python araclar/dogrula.py` bu denetime ek olarak önceki 3 metin tablosu, BRFNT ve XML kapsamı. HATA 0; gerçek cihaz/Dolphin çalıştırma testi yapılmamıştır.

## HOME ve ikinci Wii fontu

İngilizce `HomeButton2/homeBtn_ENG.arc` kaynak SHA-256 değeri doğrulanmış Nintendo HOME menüsüyle aynıdır. 14 ayrı I4 bitmap yazı (kapat, sıfırla, ayarlar, evet/hayır, titreşim vb.) ve `home.csv` ile `home_nosave.csv` içindeki toplam 8 fiziksel istem güncellendi. İki CSV özgün UTF-16BE/UTF-16LE BOM ve satır sonlarını, ①/② düğme belirteçlerini ve İngilizce dışındaki tüm alanları korur. HOME yerel RFNT fontuna 4 ihtiyaç duyulan Türkçe glif eklendi; 108 eski eşleme/metrik ve glif görüntüsü ile 4 oyuncu simgesi ve diğer tüm U8 üyeleri aynen korundu. İngilizce dışındaki ayrı HOME arşivleri ve ses arşivleri değişmedi.

Önceden doğrudan CMAP yapısı nedeniyle bırakılan `WiiFontEU.brfnt` için artık bir atlas sayfası ve 6 eksik Türkçe harf (ğĞıİşŞ) eklendi. 189 → 195 eşleme; eski 189 glif, metrik ve özgün 7 sayfa bayt-byte aynıdır. İki font/menü görsel çıktısı incelendi. `ceviri/home.csv` ve `ceviri/home_grafik.csv` düzenlenebilir; `araclar/home_extra.py` normal yama üreticisine, `home_extra_dogrula.py` bağımsız `dogrula.py` betiğine dahildir. 4 yeni disk hedefi; toplam **6 FST hedefi / 76.765.750 bayt HATA 0**. Önceki BF ve WiiBitmapFontType1 çıktıları byte-byte aynı, şarkılar, müzik/ses/video, koreografi ve mevcut metinler değiştirilmedi. Fiziksel konsol/Dolphin testi bekliyor.

30.12.2026: Gerçek özgün BF içindeki üç İngilizce tablo, eş anahtarlı Fransızca/Almanca karşılıklar ve eski yama kaynaklarıyla denetlendi. 13 profil/kayıt/kumanda/bağlantı metni redakte edildi (39 fiziksel kullanım). Önceki ilk çeviride çevrilmiş 251 kredi kaydı gerçek özgün değerlere birebir geri döndürüldü (753 fiziksel kaynak restorasyonu). 1/2/7/8 bölümlerindeki 2.334 korunan kayıt ×3 tablo kaynağa birebir; diğer dört dil, şarkılar, sözler, sanatçılar, koreografi, medya ve ses/müzik tümü korunmuştur. `ceviri/ui_redaksiyon.csv` düzenlenebilir; kaynak ve önceki fontlu BF SHA ve native tablo metadata denetimi `araclar/ui_baseline.json` içinde. `python -X utf8 -B araclar/yama_uret.py --ui-only` üretim; `dogrula.py` bağımsız doğrulama. 1296 diğer BF kaydı, önceki font ve HOME çıktıları byte-exact. BF 72,242,910 B SHA256 `3bf6d30dd9b0e4f6bec695c4e65ea8783c5579ebe59cf024f8e147b8e70f10a2`; 6 FST 77,386,450 B. Cihaz testi yapılmadı.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek özgün JD3BESTOF.bf içindeki yedi native LyN dil tablosunu (17300219 FR, 1730021a EN, 1730021b/1f ayrı İngilizce varyantları, 1730021c DE, 1730021d IT, 1730021e ES) bölüm ve benzersiz 32 bit tag ile eşler. 3.227 anahtar, 22.589 fiziksel kaynak kayıt. 37 mevcut canonical İngilizce varyant override TR ayrı sütunlarda aynen saklanır. NL/JP kaynak tablosu yoktur. İki küçük özgün 17300220/221 native yardımcı/debug tablosu (276 fiziksel kayıt) ana dil bankalarına uydurulmadan ayrı `ceviri/dil_karsilastirma_yardimci.csv` dosyasında saklanır.

`ceviri/dil_karsilastirma_fiziksel.csv` bütün yedi kaynağın native bölüm/tag, ordinal, kayıt/pool/mutlak byte offseti, NUL dahil UTF-16LE byte uzunluğu, 20 byte metadata ve kontrol etiketlerinin özgün byte konumu/hex değerini korur. FFFFFFFF pasif metin işaretçisi açıkça ayrı durumdur. Dokuz native tablo, başlık + özgün kayıt dizisi + tam UTF-16LE havuzu ile byte-exact yeniden kurulur. `ceviri/dil_kaynaklari.json` mevcut özgün BF ve seçmeli dokuz üyenin SHA-256, offset, boyut ve bölüm başlıklarını içerir. Yalnız bu metin üyeleri açılır; özgün büyük BF repo içine kopyalanmaz, şarkı adı/sanatçı/lyric/credits metni, ses/müzik/video ve koreografi değiştirilmez.

`python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız gerçek JD3BESTOF.bf kaynak arşivini seçmeli diskten okur ve dokuz tabloyu doğrular; `--check` mevcut yerel kaynağa salt okunur denetimdir. Mevcut canonical/override çeviri tabloları, 6 yama dosyası/XML ve fontlar değişmedi.

## 31.12.2026 Native glif ve yazı düzenleme varlıkları

`varliklar/native/` yalnız önceki gerçek hedef değişikliklerini içerir: iki LyN C0DE v4 fontunun 3 CMPR katmanından 18 üretim öncesi RGB glif maskesi; iki standalone Wii ve HOME RFNT toplam 16 I4 glif hücresi; 14 HOME I4 grafik etiket ROI. Kaynak font/atlas SHA-256, donor GID/UV/native metrik, hedef hücre/ROI, maske SHA ve eski native eşleme metadata korunur. I4 PNG örnekleri native 0–15; orijinal tam atlas/medya kopyalanmaz. Bu sürümün mevcut XML'sinde ayrı strap grafik hedefi yoktur.

Tarihsel Type1 font uyumluluğu: önceki 6 yeni Türkçe karakter GID 498–503'e eşlenir; bu hücrelerin eski Japonca noktalama eşlemeleri de aynı hücreye işaret eder. Önceki kullanılmayan altı CJK scan kaydı kaldırılmıştır (plan eski kodları/gid'leri açıkça belirtir); bu durum yeni işte değiştirilmedi. Hedef altı hücre dışındaki tüm yerel I4 nibble ve metrikler kaynakla aynen. Diğer iki RFNT eski eşlemeleri aynen korur.

`python -B araclar/native_varliklar.py --check` gerçek maskeli yeniden üretimle bütün 6 önceki FST / 77.386.450 baytı, üç fiziksel RFNT blok sayısı ve FINF-CMAP zincirini doğrular. `python -B araclar/dogrula.py` HATA 0. `--export` açıkça önceki native girdileri yeniden çıkarır ve kullanıcı düzenlemelerinin üzerine yazabileceğinden yalnız gerektiğinde çalıştırılır. Metin, şarkı adı/sanatçı/söz, ses/müzik/video ve koreografi değişmedi. Cihaz testi yapılmadı.
