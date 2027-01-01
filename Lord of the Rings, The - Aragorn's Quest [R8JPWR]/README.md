# The Lord of the Rings: Aragorn's Quest Türkçe yama

- **Metin:** `files/Data/StringsNTSC/*.str` (32 dosya). Biçim: 16 bayt başlık (`0x0005A177`, `n`, dosya boyu, 0) + `n × 60` bayt kayıt + UTF-16LE NUL sonlu dize havuzu.
  - Her kayıtta 4 dize işaretçisi vardır (alan 1, 2, 3 ve 7); metin alan 7'dedir, alan 1–3 boştur.
  - 17195 kayıttan 7227 dolu dize (5153 tekil) çıkarıldı; 5105 tekil dize çevrildi. `<<< ...` geliştirici notu olan 308 dize çevrilmedi.
  - `\cXXX` renk kodları, `#T/#C/#S/#N/#P/#W` etiketleri, `<A>`, `<B>`, `<+>`, `<Z>` gibi düğme simgeleri ve `%s/%d` yer tutucuları çeviride korundu.
  - Dize havuzu yeniden kuruldu, tüm işaretçiler ve dosya boyu güncellendi.
- **Fontlar (açık eksik):** `Data/font/*.btf` ve `*.fnc` değiştirilmedi. 24 sürüm-1 metin FNC dosyasının son 512 baytı ortak 256×u16 glif lookup tablosudur: Latin-1 `ÇçÖöÜü` haritaları mevcut, `ĞğİıŞş` U+0100 üstünde ve bu tabloda yok. Sürüm-2 HUD dosyası ayrı biçimde. Tam Türkçe glif desteği henüz doğrulanmadı; metin doğrulaması font başarısı değildir.
- **Yama:** `yama/riivolution/R8JPWR.xml` + 32 `.str` = **32 dosya**.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Kaynak karşılaştırmalı redaksiyon ve native doğrulama

- 128 özgün STR dosyası (32 EN + 96 FR/PT/ES) kaynak denetiminde kullanıldı. Önceki kapsam gibi yalnız 32 `*_English.str` yamanır; diğer diller ve medya değişmez.
- 68 CSV satırı düzeltildi; Kolcu/İrfan terimleri tutarlı hale getirildi. 5.153 tam kaynak anahtarı, 4.846 kaynak-farklı TR, 308 özgün geliştirici notu korunuyor. Oyuncu numarası `O1/O2` görünür yerelleştirmedir (İspanyolca kaynak `J1/J2`); `#T` biçim kodu korunuyor.
- Üretici artık `strip()` ile 3 çakışan kaynak anahtarını birleştirmez, klasörü silmez, yalnız İngilizce 32 hedefi kullanır. Kaynak dizeler arasındaki 130.292 NUL baytı ve sonlandırıcılar, 51.585 boş metadata işaretçisi ve tüm sayısal/zamanlama alanları aynen korundu.
- Bağımsız `python -B araclar/dogrula.py`: **METİN HATA 0**, 17.195 kayıt, 7.227 dolu, 6.522 değişmiş fiziksel, 32 gerçek FST hedefi, 2.084.652 bayt. 5.753 fiziksel mesaj eksik altı Türkçe glif gerektiriyor; bu açık font engeli bağımsız doğrulamada ayrıca yazdırılıyor.
- Altı potansiyel Latin-1 alias `ÐðÞþØø` 128 kaynak tablosunda ve Türkçe CSV'de hiç kullanılmıyor; fakat canlı metin parser'ı ve tüm atlas glif yerleşimleri doğrulanmadan alias kullanılmadı. Yazı tipleri, ses/müzik/video ve diğer özgün varlıklar değiştirilmedi. Cihaz/Dolphin testi yapılmadı.

### Font engelinin teknik çözüm yolu (henüz uygulanmadı)

- Üst dizindeki 24 metin FNC sürüm-1 formatında `fnc0`, `u16 version/pages`, 246 üst glif indeksi ve ortak 512 baytlık terminal lookup içerir. ASCII `0x20..0x7E` özdeş indeksli, `0x00FF→246`; ör. `Ç→190`, `ç→222`, `Ö→205`, `ö→237`, `Ü→211`, `ü→243`. `ĞğİıŞş` indeks aralığının dışında. Ham byte araması tek başına karakter haritalaması değildir.
- Gerçek glif metriği `16+8*(gid-32)` konumunda `<IBBH>` (advance/256, katman sayısı, kerning sayısı, kayıt ofseti). Katman tanımlayıcısı `24+8*offset` konumunda `<H6B>` (sayfa, x, y, x/y bearing, genişlik/yükseklik). G/g/I/i/S/s ve aday Ð/ð/Þ/þ/Ø/ø her metin fontunda tek katman.
- 24 metin FNC'den 23'ü isimle BTF atlasına bağlanır; `legal0.fnc` için `legal.btf` yoktur. `Debugging` 7 sayfa bilgisi ile 6 ana+6 alfa BTF parçaları ayrıca araştırılmalıdır. Disk FST ayrıca `Data/font/ModelView` altında iki FNC/BTF çiftini gösterir; bu ayrı viewer kaynakları mevcut üst-dizin denetiminde yoktur.
- BTF dosyaları `FTBX/TXET` ve `FTBG/DXTG`, P8 palet, I8, ARGB8, CMPR ve ayrı I4 alfa dokularına sahiptir. Güvenli alias çözümü için gerçek atlas sayfa/koordinat düzeni ve boş makrobloklar kanıtlanmalı; kullanılmayan altı donor dışında eski metrik, palet, piksel ve kontrol verileri korunmalı; daha sonra tüm ilgili metin fontlarında atlas/alias eşlemesi ve UTF-16LE karakterlerin cihaz parser davranışı doğrulanmalıdır.

### Native atlas geometrisi ve donor güvenliği (30.12.2026)

- `python -B araclar/font_geometri_denetim.py` kaynak FST hash ve 53 özgün font dosyasının gerçek yolları/boyutları, 27 FNC (26 metin, 1 HUD) ve 26 BTF'yi bağımsız doğrular. ModelView içindeki iki çift üst dizindekilerle byte-byte aynı. Metin atlaslarının 25'i eşleşir; `legal0.fnc` için diskin FST'sinde de ayrı `legal.btf` yok.
- FTBX/TXET ve FTBG/DXTG chunk uzunlukları ve atlas isimleri (nottke20 için prefix `nottke2`, sayfa 0) kaynak başlıklarından çözülür. 169 ana + 43 alfa sayfanın 5.326 yerel FNC katman koordinatı gerçek sayfa sınırları içinde; eşli alfa boyutları birebir. Debugging'in 7 sayfa başlığına karşın 215 katmanın tamamı mevcut 6 ana/6 alfa sayfaya bağlanır. 150 donor dikdörtgeni diğer gliflerle ve birbirleriyle piksel düzeyinde kesişmez.
- Ancak DXT1/CMPR 48 donor glifinden 44'ü korunması gereken başka glifle aynı 4×4 sıkıştırma endpoint bloğunu kullanır. Basit yeniden çizim/blok kodlama eski glifleri değiştirebilir. Boş bloklara taşıma, palette/alpha kodlama ve canlı Unicode/alias davranışı doğrulanmadan bu yaklaşım uygulanmadı. 128 NTSC kaynağı ve 5.153 Türkçe CSV kaydında altı aday donor kullanılmadığı tekrar doğrulandı.
- FST ayrıca 224 StringsPAL (.str, 32×7 dil; EN ve UKEnglish dahil) ve iki HOME uygulaması (HomeButton2/3) gösterir. Bu aşamada PAL yükleme rotası doğrulanmadı; PAL kaynakları ve HOME varlıkları değiştirilmedi. 
- **KAYNAK GEOMETRİSİ HATA 0** tam font desteği değildir; önceki 32 STR hedefi ve tüm font/medya dosyaları birebir korunmuştur. Türkçe altı glif için açık engel devam eder; cihaz testi bekliyor.

### Gerçek PAL dil kapsamı düzeltmesi (30.12.2026)

- R8JPWR kaynak main.dol (5.739.968 bayt; SHA-256 `02afc045f267273cbbe06ce76409f351d6403af0d555c5147ab5f70acede305b`), 5.193.012 ve 5.197.814 konumlarında `data/StringsPAL` açık yolunu içeriyor (ikincisi başında / ile); `StringsNTSC` literal yolu yok. PAL bankaları önceden hiç yamalanmamıştı. Çalışma zamanı literal kanıtı bu nedenle gerçek PAL hedeflerinin eklenmesini gerektiriyor; konsol testi henüz yapılmadı.
- Yerel kaynak diskten yalnız seçilen 64 PAL İngilizce banka, FST ve main.dol çıkarıldı. Örnek yeniden çıkarma: `wit extract <R8JPWR.wbfs> <TEMP>/opencode/wii/R8JPWR/pal_audit --psel data --pmode none --overwrite --files "+/files/Data/StringsPAL/*_English.str" --files "+/files/Data/StringsPAL/*_UKEnglish.str" --files "+/sys/main.dol" --files "+/sys/fst.bin"`. Oyun diskine yazılmaz.
- 32 English ve 32 UKEnglish bankanın karşılık gelen özgün dosyaları birebir aynı, her biri 17.195 kayıt / 7.227 dolu. NTSC eşleri ile 17.195 kayıt yerinde tüm sayısal, zamanlama ve kontrol metadata alanları aynı; 16 banka tamamen aynı kaynak, 16 banka sözcük/biçim farkı içeriyor. 6.661 fiziksel dize mevcut çeviriye birebir kaynak eşleşiyor. 102 ayrı PAL İngilizce farkı `ceviri/strings_pal.csv` içinde PAL ve NTSC özgün dizesiyle birlikte ayrı ayrı denetlendi (İngiliz İngilizcesi imla, aynı anlamlı brand/torch, Wii sistem belleği terimleri vb.). Bir satırda ek renk belirteci özgün PAL kontrol dizisine uyumlu konumda eklendi; kalan 101 kaynak farkı aynı kontrol imzasıyla eşdeğer. 307 ayrı PAL geliştirici notu korunur.
- **METİN HATA 0**: önceki 32 NTSC hedefi byte-byte aynı; ek 64 gerçek PAL FST hedefi bağımsız ayrıştırıcı ile doğrulandı. PAL English ve UKEnglish her biri 6.524 fiziksel değişen dize, 2.084.614 B. Toplam 96 FST, 6.253.880 B, 51.585 kayıt, 21.681 dolu, 19.570 değişen, 5.255 kesin CSV anahtarı, 390.844 özgün havuz boşluk baytı, 154.755 boş metadata pointerı. Diğer 160 PAL dil bankası, fontlar, ses ve medya değiştirilmedi. 17.263 fiziksel mesaj altı eksik Türkçe glifi gerektiriyor (font engeli sürüyor). Wii/Dolphin testi bekliyor.

### HOME Button2/3 yerel dil kapsamı (30.12.2026)

- Diskteki `Data/HomeButtonMenu` iki özgün HOME uygulamasını içerir. Beş CSV + üç İngilizce U8 arşivi hedeflendi. MotoGP RQ8E08'de önceden doğrulanmış SDK kaynaklarının yedisi burada SHA-256 birebir aynıdır; araçlar bu oyuna kopyalanıp yerel kaynak hashleri ve gerçek FST yollarına bağlandı. `network.csv` aynı İngilizce uyarıyı içerir fakat R8JPWR özgün UTF-16LE BOM, 7 alanlı ilk satır ve üç düzensiz dummy/Korece devam satırı barındırır. Yalnız ilk satır İngilizce alanı değiştirilir; BOM, diğer dil alanları, tüm satır sonları/biçim ve üç ek satır byte-byte korunur.
- İki `homeBtn_ENG.arc` içinde 29 I4 metin etiketine ek olarak `homeBtn_nwm_eng.arc` içinde üç I8 metin etiketi; toplam 32 fiziksel bitmap etiket ve 17 İngilizce prompt çevrildi. İki kaynak RFNT'de dört gerekli Türkçe glif (öğış), 8 fiziksel yeni font eşlemesi; eski 108 glifin mevcut haritası, piksel ve metrikleri aynı. 222 U8 üye bağımsız kontrol edildi; sadece belirtilen dokular, iki RFNT ve bunun zorunlu büyüme offsetleri değişti. Geri yükleme denetimi özgün arşiv başlıklarını, paddingi, diğer tüm native üye ve aralıkları birebir karşılaştırır.
- Genel `homeBtn.arc` varsayılan kopyaları kaynak İngilizce arşivlerinden farklı; gerçek yerel dokular görsel olarak Japonca (Wii メニューへ, リセット), kaynak olarak bırakıldı. Diğer diller, ses arşivleri, medya ve önceki 96 STR payload Git karşılaştırmasıyla tamamen korunur. Oyun içi FNC'deki altı Türkçe glif engeli HOME RFNT'den ayrıdır ve devam eder.
- **HOME HATA 0**, ek 8 gerçek FST / 950.488 B. Önceki 96 STR ile toplam 104 FST / 7.204.368 B; **METİN HATA 0**. Düzenlenebilir `ceviri/home.csv`, `ceviri/home_grafik.csv`, kaynak hash `ceviri/home_sources.json`. Wii/Dolphin testi bekliyor.
- Yeniden üretim için kaynak dosyaları seçici çıkar: `wit extract <R8JPWR.wbfs> <TEMP>/opencode/wii/R8JPWR/home --psel data --pmode none --overwrite --files "+*/HomeButton2/home.csv" --files "+*/HomeButton2/home_nosave.csv" --files "+*/HomeButton2/homeBtn_ENG.arc" --files "+*/HomeButton3/home.csv" --files "+*/HomeButton3/home_nosave.csv" --files "+*/HomeButton3/network.csv" --files "+*/HomeButton3/homeBtn_ENG.arc" --files "+*/HomeButton3/homeBtn_nwm_eng.arc"`.

30.12.2026: İlk gerçek native FNC Unicode çözümü: csans0.fnc 215→221 metric; U+01xx page selector[1]=2 and 512-byte second table (base page count stays1, runtime adds selector). ĞğİıŞş native GID247–252. DOL source loader/renderer proof 0x80459798/0x8045B424 read-only; all 256 old lookups/215 source metric bytes/5 native atlas chunks exact, new 6th RGBA8 tiled BTF page. 2 FST205120B, total106 FST7409488B TEXT/HOME/CSANS FONT HATA0. Other 25 text fonts incl legal unresolved; no device test, source DOL untouched.

30.12.2026: Carla_Thin, Leo, vsmall ve valhallas da gerçek U+01xx sayfası ile 24 yeni Türkçe glif kazandı. 860 eski metrik, 27 eski RGBA8 atlas sayfası, csans ve diğer önceki hedefler birebir korundu. 8 ek FST 757.420 B; beş doğrulanmış font, 30 glif, 10 FST 962.540 B; toplam 114 FST 8.166.908 B HATA0. 21 diğer metin fontu henüz doğrulanmadı. Cihaz testi bekliyor.

30.12.2026: fonta, tcktape, Nottke ve iki ModelView kopyasinda gercek P8 native Unicode sayfasi; 30 fiziksel/18 tekil glif, 1075 eski metrik ve 41 eski atlas sayfasi exact. 10 ek FST 328.944 B; toplam 10 fiziksel font cifti/60 glif, 124 FST 8.495.852 B HATA0. 16 diger metin fontu bekliyor.

30.12.2026: fontb, NottkeL, NottkeO, KomikaDT: 24 gercek Unicode glif, 860 eski metrik/28 eski atlas sayfasi exact. 8 ek FST 439.240 B; 14 fiziksel font/84 glif, 132 FST 8.935.092 B HATA0, kalan 12 fiziksel text font.

30.12.2026: BSTWARS P8, valhallabig RGBA8, Chisel_CN I8 additive 18 glif, 645 eski metrik/19 sayfa exact. 6 FST1.346.880 B;17 fiziksel font/102 glif,138 FST10.281.972 B HATA0,9 font bekliyor.

30.12.2026: subtitles/Techno_HB native CMPR+I4, 12 gercek Unicode glif, 283 source CMPR blok ve 2912 alfa pikseli exact aktarim; 430 eski metrik ve24 atlas sayfasi exact. 4 ek FST158000B,19 fiziksel font/114 glif,142 FST10.439.972 B HATA0; 7 font bekliyor.

30.12.2026: Chisel_CN_L/O ve valhallabold 18 ek CMPR+I4 gercek glif,645 eski metrik/40 atlas sayfasi exact. 6 yeni FST445168B,22 fiziksel font/132 glif,148 FST10.885.140 B HATA0. Debugging, valhalla, nottke2, legal kaliyor.

30.12.2026: Debugging (7 declared/6 source, unreferenced page6 filled), valhalla CMPR+I8, nottke2 CMPR: 24 additional true Unicode glifs and six Latin1 box placeholders repaired, only those six mapping entries changed, all metrics/old atlas chunks exact. 6 new FST207028 B, 25 paired native fonts/156 physical glifs,154 FST11.092.168 B HATA0; legal0.fnc has no verified paired atlas. Device test separate.

30.12.2026: legal0.fnc only FST legal path, no matching atlas/standalone DOL literal; kept source. Native English normal/wide startup strap A/B, 3 unique regions/8 copies 8967 CMPR blocks. 2 FST75567B;156 total11.167.735 B HATA0. Warning.btf, WarningUk.btf, ESRBWarning.btf.gz separately inventoried.

31.12.2026: Native English US/UK health-and-safety and ESRB warning graphics: 7 unique source text regions, 9 physical copies, 9,885 changed CMPR blocks. All original warning icons, web addresses, nontext blocks and native container headers are byte-exact. Reproducible `ceviri/startup_warning.csv` + `araclar/startup_warning.py`; independent `araclar/startup_warning_dogrula.py`, included in `araclar/dogrula.py`. 3 new FST / 304,523 B; total 159 FST / 11,472,258 B HATA 0. Source `startup_audit` extraction contains the exact three original BTF files. `legal0.fnc` unpaired, left original; device/Dolphin test pending.

## Özgün dil karşılaştırması

`ceviri/dil_karsilastirma.csv` 32 bankanın 17.195 fiziksel kaydını banka/indis ve 11 değişmeyen native u32 alanının birebir eşitliğiyle, NTSC (EN/FR/PT/ES) ve PAL (EN/UK/FR/DE/IT/ES/NL) kaynaklarının tamamında eşler. 352 özgün STR dosyası, 189.145 fiziksel kaynak kaydı; yok olan bölgesel diller açıkça `missing_locale` olarak işaretlenir. Her dize özgün UTF-16LE, dört ayrı işaretçisi, uzunluğu (NUL dahil), özgün padding ve kontrol belirteçlerinin bayt konumu/hex değeriyle kayıpsız korunur. Dört işaretçinin tüm kaynak havuzu özgün dosyaya bayt bayt geri kurulup doğrulanır; TR_NTSC ve TR_PAL mevcut iki canonical CSV'den aynen alınır. `ceviri/dil_kaynaklari.json` her özgün FST dosyasının SHA-256 özeti ve boyutunu belgeler. Hiçbir mevcut metin/font/görsel yama veya XML değişmedi.

`python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` seçmeli STR kaynaklarını özgün yerel diskten okur ve karşılaştırma tablosunu yeniden üretip doğrular; `--check` çıkarılmış kaynaklarla salt okunur denetimdir. Cihaz/Dolphin testi ayrı kapsamdır.

## Düzenlenebilir native font çalışma girdileri (31.12.2026)

varliklar/fontlar/glyph_plan.json ve kırpılmış PNG şeritleri 25 fiziksel FNC/BTF çiftinin 156 ek Türkçe native glifini içerir. Orijinal atlas/medya kopyalanmaz. Kaynak FNC/BTF SHA-256, eski/yeni Unicode lookup SHA, hedef native GID, katman/ROI, advance/bearing, kaynak başlık ve palet kayıtlıdır. RGBA8 PNG gerçek RGBA; P8 PNG gri değerleri yerel palet indeksleri (palet JSON içinde), I8 doğrudan yoğunluk; CMPR+I4/I8 yalnız yeni alfa maskeleri (I4 17 katları), CMPR-only yalnız 2 bit seçiciler (0/85/170/255, blok uç renkleri değişmez). Üreticiler bu girdileri yalnız eklenen native katmanlara uygular. Bağımsız dogrula.py özgün atlas, metrik, eşleme, kaynak donor/piksel koşullarını ve PNG-native eşleşmesini denetler; düzenlemeler bu koşulları korumalıdır. python araclar/font_work.py mevcut doğrulanmış payloadlardan başlangıç girdilerini dışa aktarır (PNG düzenlemelerini önce saklayın). legal0.fnc eşleşmemiş olarak orijinal kalır. 159 payload, XML ve canonical/kaynak CSV dosyaları SHA256 birebir. Cihaz/Dolphin testi yapılmadı.

### Düzenlenebilir HOME ve başlangıç grafiği girdileri

`varliklar/home_startup/` 35 tekil PNG maske ve fiziksel kaynak planı: 4 HOME RFNT I4 glifi (8 fiziksel), 18 farklı I4/I8 HOME etiket değişiklik alanı (32 fiziksel), 5 strap A/B CMPR sıkıştırma öncesi maske (8 fiziksel) ve 8 sağlık/ESRB CMPR sıkıştırma öncesi maske (9 fiziksel). HOME I4 değerleri 0–15 native nibble, I8 doğrudan yoğunluk, başlangıç maskeleri 0–255 gerçek alfa. Plan native GID/donor/metric/ROI, kaynak arşiv ve chunk SHA256, korunan istisna blokları, fiziksel referanslar ve gerçek maske hash'lerini içerir. Tam orijinal font atlası veya görsel saklanmaz. İki RFNT FINF bağlantılı CMAP zinciri ve fiziksel blok sayısı bağımsız doğrulanır.

Varsayılan üreticiler kayıtlı girdileri okur; `python -B araclar/home_raster_work.py --check` normal üretimi salt okunur yakalayarak önceki tüm 159 FST / 11.472.258 baytın birebir çıktığını denetler. Önceki `varliklar/fontlar` çalışma girdileri, canonical metinler ve medya aynen. `--export` açıkça önceki yama maskelerini yeniden çıkarır (kullanıcı düzenlemelerini üzerine yazabileceğinden yalnız gerektiğinde). Cihaz testi yapılmadı.
