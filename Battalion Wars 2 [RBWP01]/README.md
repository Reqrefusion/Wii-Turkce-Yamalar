# Battalion Wars 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Battalion Wars 2 |
| Title ID | `RBWP01` |
| Bölge | PAL |
| WBFS klasörü | `Battalion Wars 2 [RBWP01]` |
| Kaynak imaj | `E:\wbfs\Battalion Wars 2 [RBWP01]\RBWP01.wbfs` (2824 MiB) |
| Veri dosyası sayısı | 7279 |
| Durum | 70 STR dosyasındaki Türkçe metinler hazır (5763 değişen fiziksel kayıt, 3275 benzersiz CSV metni); yedi gerçek FNC fontun tamamında ĞğİıŞş Unicode eşlemesi eklendi. Statik doğrulama HATA 0; Dolphin/cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 54, U8 arşivi (.arc): 16, CSV tablo: 4 |
| Dosya listesi | [`raporlar/dosya-listeleri/RBWP01.txt`](../raporlar/dosya-listeleri/RBWP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RBWP01.xml` ve `riivolution/RBWP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/Data/Strings/*English.str` (71 dosya; 12 caption + 59 subtitle/diğer).
  - Biçim: 16 bayt başlık `{magic=0x0005A177, n, size, 0}`, ardından `n × 56` bayt kayıt (`14 × u32`). Alan 1/2/3 ve 7 dize işaretçileridir; ekran metni alan 7'dedir (alan 1–3 iç geliştirici adları, dokunulmadı). Dize havuzu `0x10 + 56*n`'den itibaren NUL sonlu UTF-16LE.
  - `ceviri/strings.csv`: 3275 benzersiz EN→TR metnin tamamı gözden geçirildi; ilk makine çevirisiyle karşılaştırıldığında 2812 TR kaydı düzeltildi (önceden boş bırakılmış 29 diyalog ve metin dahil). 3184 kayıt kaynak metninden farklı, 91 kayıt olduğu gibi korundu. Renk kodları, değişken yer tutucular ve gerçek/literal `\n` satır sonları kaynakla birebir doğrulandı. cp1252 kontrol kodları (0x82/0x91/0x92/0x93/0x94 vb.) Unicode karşılıklarına çevrildi; TR'de tipografik tırnak/tire/üç nokta ASCII'ye sadeleştirildi. Çok satırlı metinler özgün genişliğe sarıldı; tamamı büyük harfli kaynaklara Türkçe büyük harf uygulandı.
  - `creditsEnglish.str` kredi listesi İngilizce bırakıldı (yamaya eklenmedi). Diğer dillerdeki `.str` dosyalarına dokunulmadı; havuz eski offset sırasına göre yeniden kuruldu, yalnız işaretçi alanları ve dosya boyu güncellendi.
- **Font:** Önceki ham u16 taraması gerçek karakter haritalaması değildi. Beş global ve iki ModelView FNC sürüm 1 dosyasının gerçek son 512 baytlık lookup tablosu 256 girişten oluşuyor. 215 geçerli glyph ID var; ÇçÖöÜü mevcut, ĞğİıŞş mevcut değil. Fontlar değiştirilmedi.
- **Yama:** `yama/riivolution/RBWP01.xml` + 70 `.str` = **70 dosya** (~1,07 MB).
- **Doğrulama:** 70 dosyada 8633 kayıt (5762 değişen) denetlendi: başlık/magic/sayı/boyut tutarlı, alan 1/2/3 ve zamanlama alanları özgünle aynı, tüm alan 7 metinleri CSV ile birebir, token'lar korunmuş; XML 70 dosyayı listeliyor, STR yapısı için 0 hata; font kapsamı eksik (aşağıdaki ayrı native denetim); XML ve fontlar değiştirilmedi. `araclar/yama_uret.py` ile yeniden üretildi ve çıktıların bayt eşitliği doğrulandı. Üretici hatalı/eksik CSV, bozuk STR, ortak metadata/metin işaretçisi, satır sonu ve beklenmedik dosya senaryolarıyla test edildi; geçersiz girdi mevcut yamayı değiştirmiyor.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Native FNC/BTF font denetimi

- FNC v1 lookup: son 512 bayt, 256 little-endian u16; ASCII 32–126 kimlik eşlemeli, geçerli glyph ID 32–246. İndis 255 üzerindeki Türkçe altı karakter için bu native lookup içinde giriş yok. Ham dosyada rastlanan aynı u16 sayıları karakter desteği değildir.
- Metrik kaydı 16 + 8 × (glyphID − 32): advance, layer/kerning sayısı ve atlas kayıt indeksi. Atlas kaydı 24 + 8 × indeks: sayfa, x/y, bearing ve genişlik/yükseklik; özgün BTF sayfa sınırları doğrulandı. 7 fontta ayrı ayrı 9 glifin atlas hücresi GX I8/IA4, P8 veya RGBA8 piksel verisinden okunabildi (63 örnek). ÇçÖöÜü görünür hücreleri mevcut.
- 70 mevcut Türkçe STR dosyasındaki alan 7 metninde lookup dışındaki karakter sayıları: Ğ 369, ğ 882, İ 4560, ı 7018, Ş 2724, ş 2094; toplam 17.647 fiziksel kullanım. Bu yüzden font tamamlandı denemez. Metinlerin native yapı doğrulaması HATA 0, font kapsaması eksik.
- 502 özgün dil STR bankası ve 68.582 kayıt (alan 1/2/3/7) ile mevcut Türkçe CSV/yamada ÐðÞþØø adaylarının hiçbir kullanımına rastlanmadı. Yedi fontta bu donor slotlarının her biri tek atlas kaydı ve kerning içermiyor. Bununla birlikte yalnız bu bulgu güvenli alias yaması için yeterli değil: çok sayıda genişletilmiş glif aynı atlas sayfasında boş dikdörtgene sığmıyor; Chisel_CN_L sayfa 0 çoklu mip içeriyor, P8 paletleri sayfa bazında farklı. Özgün glif/alt mip/palet dışı alanların korunması ve eşlemenin oyun içinde çalışması doğrulanmadan adaylara kodlama yapılmadı.
- Denetim: python -X utf8 -B araclar/font_dogrula.py. Çıktı bilinçli olarak FONT NOT COMPLETE; yeni font yaması üretmez. 70 STR ve Riivolution XML önceki yamayla değişmeden kalmıştır.

30.12.2026: frontend2 EN/FR/DE native 1378 source record, 29 tekil/30 fiziksel menu/system redaksiyon, yalnız frontend2English.str, diğer69 STR exact. 3275 tekil/3185 EN!=TR,8633 fiziksel/5763 changed,70 FST1.125.426 B TEXT HATA0. Native 7 FNC/215 lookup/63 atlas, 502 language bank 68582 record audit, altı TR glif eksik ve 17656 kullanım etkilenir; font oyun içinde tamamlanmış değildir. Kaynak media/gameplay unchanged.

### Gerçek native Unicode FNC çözümü: ilk üç global font (30.12.2026)

- Salt okunur kaynak main.dol (SHA-256 `7cf132b897d50112b07b4c1292c17725d7b08c57c37f0ad26fa83d275a83528c`) PPC FNC loader VA 0x803558D8–0x80355A60 gerçek son glyph metrik kaydından 256-byte selector tablosunu hesaplayıp ek sayfaları sayar. Renderer VA 0x8031C5F8, yüksek Unicode byte için selector[code>>8]−1, sayfa ofseti ×512 ve düşük byte için u16 glyph lookup kullanır. R8JPWR ile aynı genuine additif yerel model. DOL içindeki `data/font` ardından Chisel_CN, Chisel_CN_O, Chisel_CN_L, Techno_HB isimleri bulunur (dosya ofseti 0x482C24, 0x482C30, 0x482C3C, 0x482C48). Kaynak DOL hiçbir şekilde değiştirilmedi; alias/transliterasyon yok.
- Chisel_CN (gerçek I8), Chisel_CN_O (P8 RGB5A3) ve Techno_HB (P8 RGB5A3) global font çiftlerinde özgün 215→221 metrik, U+01xx selector[1]=2, altı özgün Türkçe Unicode kodu ĞğİıŞş → GID247..252. Kaynak Latin-1 sayfası ve 256 eski lookup/215 eski metrik her fontta birebir. Üç ek BTF sayfası, toplam 15 eski native atlas chunk/palet/piksel birebir. Chisel_CN boş satırlarda source i/C accent, diğer iki fontta tamamen yeni ayrı atlas slotu ve özgün base bitmap/advance/bearing, gerçek source cedilla/dot ve breve yerleşimi bağımsız doğrulandı. Chisel_CN_O özgün uppercase tarzında i zaten dotless olduğundan yeni ı bitmap aynı kaynak glif; yeni İ ayrı dot kazanır. Üç native yeni sayfa görsel kontrol edildi.
- **NATIVE FONT HATA 0**: 18 gerçek yeni Unicode glyph, 645 eski metrik, 768 eski lookup, 15 atlas chunk; ek 6 gerçek FST/272.284 B. Önceki 70 STR payload Git byte-byte aynı, toplam 76 FST/1.397.710 B, **METİN HATA 0**. Özgün diğer dört FNC font (Chisel_CN_L, Debugging, ModelView fonta/tcktape) henüz ek sayfa almamıştır; tam kapsam/cihaz testi bekliyor. Ses/medya, DOL ve tüm diğer dosyalar değiştirilmedi.
- `ceviri/native_glifler.csv`, `araclar/font_additive.py` ve bağımsız `araclar/font_additive_dogrula.py` ana üretim/denetim zincirine bağlıdır. DOL ve FST yeniden seçici çıkarma: `wit extract <RBWP01.wbfs> <TEMP>/opencode/wii/RBWP01/native_font_runtime --psel data --pmode none --files "+/sys/main.dol" --files "+/sys/fst.bin"`. Kaynak FNC/BTF önceden çıkarılmış `kaynak` ve `font-audit` dizinlerinde bulunur.

### Native Unicode FNC çözümü: kalan dört font (30.12.2026)
 
- Chisel_CN_L (IA4), Debugging (RGBA8), ModelView/fonta ve ModelView/tcktape (P8 RGB5A3) özgün FNC/BTF çiftlerine ayrı native Unicode selector[1]=2, altı Türkçe glif (GID 247–252) ve yeni atlas sayfası eklendi. ModelView çiftleri R8JPWR disk kaynaklarıyla byte-byte eşleşti. Yeni glifler kaynak fontun ana şekilleri, özgün dot/cedilla rasterları ve biçime özgü breve piksellerinden türetildi. Her yeni atlas bağımsız GX decoder ile tam olarak okundu ve ayrıca görsel olarak kontrol edildi.
- Chisel_CN_L özgün FNC sayfa sayısı 6, BTF'de özgün 7 named texture chunk (0–6) bulunur; mevcut glyph katmanları yalnız 0–5'e başvurur. Native PPC loader VA 0x8031BF68–0x8031C058, FNC +6 sayfa sayısından dinamik pointer tablosu ayırıp her sayfayı numaralı adıyla yükler (source DOL offset 0x317AC0–0x317BBC SHA-256 5805f3548ba1dc460ce936e6e261fe5465c67dc6b14c2323e7638dc6c4dfd6e3). Yeni sayfa 7, FNC sayfa sayısı 8; özgün 0–6 chunk, çoklu mipler ve bütün eski glyph referansları byte-byte değişmeden kaldı. Diğer üç fontta eski sayfa sayısına yalnız bir yeni sayfa eklendi.
- Bu batch için **NATIVE FONT HATA 0**: 24 gerçek yeni Unicode glyph, 860 eski metrik, 1024 eski lookup, 32 eski native atlas chunk; 8 gerçek FST / 588.802 B. Birleşik sonuç **7 native font çifti, 42 yeni Unicode glyph, 1.505 eski metrik, 1.792 eski lookup, 47 eski atlas chunk/palet/piksel**. Önceki 76 payload aynen korunur ve yeni 8 yama hedefi eklenir: **84 gerçek FST / 1.986.512 B, HATA 0**. 70 STR / 8.633 kayıt ve diğer dil/medya/oyun dosyaları, DOL ve FST kaynakları değişmedi. Henüz Dolphin/gerçek cihaz testi yapılmadı.
- `ceviri/native_glifler_more.csv`, `araclar/font_additive_more.py` ve üreticiden bağımsız `araclar/font_additive_more_dogrula.py` ana üretici ve doğrulayıcıya bağlandı. Önceki kaynak denetiminin eksik glif uyarısı yalnız **yamasız özgün** fontları ifade eder; yamalı fontların tümü `python -X utf8 -B araclar/dogrula.py` ile doğrulanır.

### PAL EN HOME ve güvenlik ekranı (30.12.2026)
 
- Kaynak PAL FST'de 71 gerçek `/Data/Strings/*English.str` yolu ve kaynak boyutu doğrulandı: 70 metin bankası yaması, bir kredi bankası değişmeden. DOL kaynak literal `data/strings`, `%s_subtitles_%s.str` (0x47E074), `%s_captions_%s.str` (0x47E088), English (0x4FE050 ve 0x4FF370); ilgili PAL diskte ayrı UKEnglish yolu yok.
- DOL `data/HomeButton2` (0x4963C4), `homeBtn_ENG.arc` (0x4963E8) ve diğer özgün dil arşivleri listelenir. FST'de HomeButton2 ve HomeButton3 gerçek `home.csv`, `home_nosave.csv`, `homeBtn_ENG.arc` hedefleri. Özgün İngilizce iki U8 arşiv R8JPWR source ile byte-byte aynı; CSV'lerde diğer sütunlar farklı olduğundan RBWP01'in kendi UTF-16BE BOM/CRLF kaynaklarından yalnız eşleşen EN sütunu değiştirildi. 16 fiziksel/6 tekil istem, 29 native I4 görsel etiket/15 tekil, iki RFNT fontta 8 yeni glif; 211 U8 üye denetimi, diğer tüm üyeler, ikon/görsel/ses, dil sütunları ve eski font eşlemeleri byte-byte aynı. 6 FST / 888.652 B, HOME HATA 0. Genel `homeBtn.arc` ve diğer locale arşivlerine dokunulmadı.
- Özgün iki `strap*English.btf.gz` dosyası, 608×456 ve 832×456 görüntülerde ikişer native DXTG/CMPR texture; dört görselde 8 izole metin alanı (üç tekil uyarı bloğu). Kontrolcü, el, oklar, logo ve çizimler ile her metin ROI dışındaki tüm sıkıştırılmış bloklar birebir korundu. 9.276 değişen 4×4 DXT bloğu, 2 FST / 74.533 B, STRAP HATA 0. Dört üretilen görüntü ayrıca görsel olarak kontrol edildi.
- Önceki 84 yama payload birebir; 8 yeni FST, 963.185 B; **toplam 92 FST / 2.949.697 B, HATA 0**. Düzenlenebilir `ceviri/home.csv`, `home_grafik.csv`, `home_sources.json`, `strap.csv`; `araclar/home.py`, `home_dogrula.py`, `strap.py`, `strap_dogrula.py` ana üretim zincirinde. Ses, müzik, medya, kaynak DOL değişmedi. Dolphin ve gerçek cihaz testi yapılmadı.

### PAL UK ve global STR kapsam denetimi (30.12.2026)
 
- PAL `Frontend2.xml` kaynak manifesti `<language name="UK" file="Frontend2UK.str"/>` ile ayrı UK dilini açıkça gösterir. FST'de 70 `*UK.str` (69 kredi-dışı ve 1 kredi), ayrı `globeng.str` ve `globuk.str` vardır. DOL kaynak literal 0x48F9B4 `globeng.str`, 0x48F9C0 `globUK.str` (diskte küçük harf); bu iki global banka önceki `*English.str` filtresine dahil değildi. EN-only `2_Prologue_2_subtitles_English.str` bankasının ayrı UK karşılığı yoktur. EN ve UK orijinal kaynak kayıtları dosya adı ve indeks eşlemesinde 340 farklı ekran dizesi bulundu; yalnız tam kaynak metni eşleşen mevcut çeviriler yeniden kullanıldı. 
- `ceviri/locale_ek.csv` (`role=extra`): 84 yeni source-bound sıradan sistem/menü çevirisi (kayıt belleği, Wii bağlantı/hata, duraklatma, yükleme, 50/60 Hz/progressive mod, çevrimiçi bağlantı). `locale_sources.json` 71 yeni gerçek kaynak SHA-256. UK kaynak 69 native banka / 8.582 kayıt / 5.507 değişen; iki global banka / 1.556 kayıt / 255 değişen. Doğrulayıcı 267 UK + 656 global eşleşmeyen fiziksel değer (593 benzersiz kaynak-only değer; özel adlar, kredi, farklı anlamlı metin, oyun mekaniği ve denetlenmeyen metin dahil) aynen kaynak olarak bırakıldığını doğruladı. Bu nedenle **UK/global dil kapsamı henüz kısmi**, kaynak farkları uydurulmadı; kayıt boyutu/zamanlama/metadata ve diğer metin alanları korunmuştur. Kredi bankaları yamalanmadı.
- **UK/GLOBAL HATA 0**, 71 yeni FST / 1.302.370 B; önceki 92 payload aynı, toplam **163 gerçek FST / 4.252.067 B**. `araclar/locale_ek.py`, independent `locale_ek_dogrula.py` ana üretici/denetleyiciye bağlıdır. 
- Ek native grafik denetimi: `Frontend2_Level.res.gz` RXET/FTBG kaynağında 441 DXTG texture, 101 sıradan menu adayının görsel temas sayfaları üretildi; büyük çoğunluğu yazısız düğme/panel/slider, yön/tuş sembolü, oyun logosu veya karma dekor/özel isim. Bu sınırlı taramada yeni izole sıradan İngilizce grafik etiketi bulunmadı. İki FM paneli native decoder ile okunmadı. `Frontend2_Level.xml.gz` 27 cGUIStringString nesnesi içeriyor; Name×2/OFFLINE gerçek cGUITextBoxWidget tarafından 5 kez referanslanıyor ancak varsayılan durumun oyun ekranındaki erişimi ve eski WDF fontlarının runtime rolü ayrıca incelenmeli. `font/frontend2.wdf` 861 byte, `font/frontend2.btf` 8 native atlas; kaynak DOL `%s.wdf` formatına da sahip, gerçek legacy glyph mapping/aktif runtime kanıtı henüz yok. Bu aşamada WDF veya grafikler değiştirilmedi. Ses/müzik/medya, kaynak disk, DOL unchanged. Cihaz testi yapılmadı.


### UK/global kaynak-only ikinci redaksiyon (30.12.2026)

- `ceviri/locale_ek.csv` (`role=ui2`): 55 benzersiz yeni, doğrudan özgün PAL kaynakla eşleşen menü/durum/sonuç etiketleri, seçili dekor isimleri, sefer/yükleme hikâye başlıkları ve 6 kaynak görsel haber altyazısı. Yalnız açıkça izinli EN değerleri; gerçek silah, hedefleme, teknik oyun mekanikleri, kredi ve diğer belirsiz değerler kaynak olarak bırakıldı. Yeni 55 değer önceki 84 ek çeviri ve 3.275 ana kaynak kaydıyla çakışmaz.
- Önceki commit native kayıtlarıyla ayrıca birebir karşılaştırma: 8 dosyada yalnız alan 7'de 96 fiziksel kaynak değer değişimi (UK 8, global 88); bütün diğer kayıt alanları, eski çeviriler ve 155 başka payload byte-byte aynı. UK 5.515 ve global 343 değişen kayıt; 259 UK + 568 global eşleşmeyen fiziksel değer, 538 benzersiz kaynak-only; kapsam hâlen kısmi.
- Toplam 163 FST / 4.251.425 B (önceki 4.252.067 B), **HATA 0**. Ana üretici ve bağımsız validator iki ayrı ek CSV'yi de denetliyor. Kaynak DOL, E:, medya/ses/müzik korunmuştur. Dolphin/cihaz testi yapılmadı.


### UK/global kaynak-only üçüncü redaksiyon (31.12.2026)

- `ceviri/locale_ek.csv` (`role=ui3`): 36 benzersiz doğrulanmış kaynak; İngiliz/ABD yazım farklılıkları, bekleme/alan dışı diyalogları, oyun menüsü ve kamera/hareket etiketleri. 14 UK + 43 global fiziksel kayıt, 14 banka; yalnız alan 7 değişti, önceki çeviriler ve diğer kayıt alanları aynen korundu.
- Toplam 163 FST / 4,251,299 B; kalan 502 benzersiz kaynak-only (teknik içerik, oyun mekaniği ve kredi/developer kayıtları kapsam dışı). Dolphin/cihaz testi yapılmadı.

### Özgün PAL kaynak dilleri karşılaştırması (31.12.2026)

- FST'nin 502 özgün STR dosyası (72 EN banka grubu, global ve kredi kaynakları dahil) mevcut seçili kaynaklardan birebir doğrulandı. 9812 EN fiziksel kayıt; FR/DE/IT/ES her biri 9812, UK/JP her biri 9761 değer; toplam 58.770 ek kaynak değer. 51 kaydın UK ve JP native bankası yoktur.
- `ceviri/dil_karsilastirma.csv`: aynı native banka, fiziksel sıra ve alan 7 dışındaki metin/numerik kimlik alanları birebir olan 58.764 ek dil değeri. Yer tutucular, UTF-16LE kaynak baytlarının roundtrip eşitliği, kaynak ofseti, özgün boş değer ve mevcut olmayan bankanın ayrımı (STATE), kaynak canonical CSV kimliği (eşleşiyorsa) korunur.
- `ceviri/dil_kaynak_corpus.csv`: altı özgün yabancı kayıt bir native kimlik alanında farklı olduğundan yalnız kendi kaynak banka ve indeks bilgisiyle saklanmıştır; tahmini eşleşme yoktur. Bu iki tablo yalnız mevcut kaynakların okunur envanteridir, yeni çeviri veya oyun içeriği değişikliği değildir.
- `python -B araclar/dil_karsilastirma.py --write` iki yeni kaynak CSV'sini üretir, parametresiz salt okunur doğrular; mevcut font-audit-alltext/DATA/files/Data/Strings veya --source ile doğrulanmış eşdeğer kaynak dizini kullanılır. Önceki canonical girdiler ve 163 FST payload + XML dahil 176 dosyanın SHA-256 değeri aynıdır. Kaynak oyun, diğer diller, medya, müzik ve ses değişmedi.

### Düzenlenebilir native font girdileri (31.12.2026)

Yedi FNC/BTF fontunda daha önce eklenmiş 42 Türkçe Unicode glifin yalnız hedef ROI maskeleri `varliklar/native_font_inputs/` altında kaydedildi (6 native I8 L, 6 IA4 LA, 6 RGBA8, 24 P8 indexed PNG). Kaynak base/donor GID/metric/ROI/SHA, native template chunk/palet ve hedef glyph koordinatları manifestte. Varsayılan iki üretici bu maskeleri tüketir; kaynak recipe kurtarma modu RBWP01_FONT_MODE=generated. Bağımsız 42 native crop + önceki 47 atlas chunk/1505 eski metrik/1792 eski lookup doğrulaması ve tam HATA=0; 163 payload + XML staged yeniden üretimi SHA-256 birebir. Canonical, source locale corpus, yama, ses/müzik/medya değiştirilmedi.

### Düzenlenebilir native HOME / kayış girdileri (31.12.2026)

`varliklar/native_system_inputs/` içindeki 27 PNG: 4 benzersiz HOME I4 RFNT glif (8 fiziksel), 15 benzersiz HOME I4 yazı etiketi (29 fiziksel), 8 native CMPR kayış yazı ROI (4 texture / 2 arşiv). RFNT kaynak GID, hedef GID, metrik ve özgün glif maskesi SHA; HOME gerçek U8 üye kaynak/çıktı SHA, kaynak TPL sınırı; kayış kaynak/çıktı texture SHA, native koordinatlar, RGB565 endpoints ve native dört coverage seviyesi manifestte. Görsel olarak beyaz fakat farklı native CMPR kodlaması taşıyan 48 gerçek blok da ayrı kanıtla saklanır. I4 PNG değerleri 17’nin katları; CMPR coverage PNG değerleri 0/85/170/255. Orijinal görsel çizimler veya arşivler alınmadı.

Varsayılan `home.py` ve `strap.py` üreticileri bu düzenlenebilir PNG girdilerini tüketir. `python -B araclar/native_system_inputs.py --check` salt okunur kaynak/çıktı hash, tam HOME arşivleri ve kayış gzip dosyalarını birebir doğrular. Bellek denemesinde iki I4 maskenin tek piksel düzenlemesi birer native baytı, bir kayış maskesinin bir pikseli tek 4×4 CMPR bloğunu değiştirdi; dış alan aynen kaldı. Bağımsız `dogrula.py`: HOME ve STRAP HATA 0, 9.276 değiştirilmiş DXT blok, bütün 163 FST için HATA 0. Önceki 42 oyun font girdisi, çeviri tabloları, yama/XML ve kaynak medya değişmedi. Cihaz testi yapılmadı.
