# Colin McRae: DiRT 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Colin McRae: DiRT 2 |
| Title ID | `R69P36` |
| Bölge | PAL |
| WBFS klasörü | `Dirt 2 [R69P36]` |
| Kaynak imaj | `E:\wbfs\Dirt 2 [R69P36]\R69P36.wbfs` (1510 MiB) |
| Veri dosyası sayısı | 1481 |
| Durum | Kısmi — tüm native UI TEXT ve 6 Türkçe font, grafik yazılar kapsam dışı. |
| Aday dosyalar | metin (txt/xml/json/ini): 354, CSV tablo: 215, U8 arşivi (.arc): 11 |
| Dosya listesi | [`raporlar/dosya-listeleri/R69P36.txt`](../raporlar/dosya-listeleri/R69P36.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R69P36.xml` ve `riivolution/R69P36/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Henüz özel bir inceleme notu yok. İlk adım: dosya listesinden çeviri adayı
dosyaları seç, `wit extract` ile çıkar, biçimi çöz ve `belgeler/` altına not al.

## Türkçe metin yaması - yerel üretim

İngilizce front, global, mcmsgs, race ve wiifront UI DAT dosyalarındaki 446 farklı metin Türkçeye çevrildi. Fransızca, Almanca, İtalyanca, İspanyolca ve ABD İngilizcesi karşılıkları mümkün olduğunda özgün hash+tekrar sırasıyla CSV'ye dahil edildi. 609 fiziksel TEXT kaydı denetlendi, 534 kayıt gerçekten değişti. Ana menü, yarış/etkinlik açıklamaları, ağ ve kayıt uyarıları, seçenekler ve yarış ekranı metinleri kapsamda. Anahtar hash'leri, sırası, biçim yer tutucuları ve satır sonları korunmuştur. Boş veya değişmeyen kayıtlar aynıdır.

Özgün PTEX çift düzlemli CMPR renk + I4 alfa dokusu ve FONT tablosu çözülerek altı fontun her birindeki mevcut 6 Türkçe harf korunmuş ve eksik Ğ/ğ, İ/ı, Ş/ş gerçek glifleri eklenmiştir. Yeni glifler özgün harf ve işaretlerden türetilmiş, renk ve alfa düzlemleri korunmuş, görsel olarak incelenmiştir. Orijinal glif kayıtları, kerning tablosu ve orijinal doku pikselleri aynıdır. Diğer PTEX dokuları aynıdır. Orijinal RELO pointer slotları değişmediğinden REL dosyaları diskte bırakılmıştır; yeni pointer değerlerinin her biri denetlenmiştir.

- ceviri/metin.csv: 446 kaynak metin ve Türkçe karşılık.
- araclar/yama_uret.py: yerel WIT ile geçici dizine çıkarılmış UI kaynaklarından native DAT üretir.
- araclar/dogrula.py: kaynak DAT/REL ile bağımsız karşılaştırma, 609 TEXT, 6 font, 5 dosya, özgün texture/pointer/kerning denetimi; sonuç HATA 0.
- yama/riivolution/R69P36.xml ve R69P36/files/UI: 5 native DAT dosyası 1.867.968 bayt (XML hariç). Gerçek disk hedefleri /UI/....dat.

Görsellere gömülü lisans, kumanda uyarısı ve diğer grafik yazılar bu kapsamda değildir; yarış fiziği/AI CSV ve ses/müzik verisine dokunulmamıştır. Gerçek Wii/Dolphin oynanış ve yerleşim testi yapılmadı.

HOME: WiiResources/hbm/HomeButton2 kaynaklarından 8 EN uyarı,14 I4 raster ve 4 RFNT glifi. Üç kaynak ROLP8P ile SHA256 birebir; yerel CSV ve kodla yeniden üretildi, diğer diller/üyeler korundu, üç çıktı aynı SHA değerinde. Gerçek 8 FST 2.307.840B, HATA 0, cihaz testi bekliyor.

2 EN kumanda güvenlik ekranı; 4 metin alanı, 1.186 CMPR blok. Orijinal logo/kumanda/kişi/şekiller ve diğer tüm baytlar aynen; iki native görsel kontrol edildi. 9 gerçek FST 2.538.368B HATA 0.

## Yerel raster menü başlıkları

İngilizce `front_EN.dat` (21), `race_EN.dat` (16) ve `wiifront_EN.dat` (3) içerisindeki toplam 40 özgün metin-only PTEX etiketi tespit edilip Türkçeleştirildi. Profil, araç/gövde seçimi, dünya turu, pist ve ülke başlıkları, yarış puanları, kayma/sıçrama bildirileri, sonuçlar, lider tablosu, duraklatma ve çok oyunculu menüler. Rockwell Extra Bold gövdesi, eksik noktalı İ/Ş/Ğ için aynı yazı tipinden türetilen gerçek işaretler, özgün gölge/renk biçimine uygun CMPR renk + I4 alfa. 13.263 native 8×8 çift düzlem döşemesi değişti. Tüm 40 gerçek native önizleme incelendi; diğer texture, font, TEXT, RELO/başlık, boş döşeme ve önceki diğer 6 dosya birebir. Üç DAT aynı bayt boyunda. Logo, lisans bildirimleri, araç/parkur yükleme fotoğrafları ve fizik/AI/ses/müzik korunur. `ceviri/raster.csv`, `araclar/raster.py`, `araclar/raster_dogrula.py` yerel üretime dahil. Toplam 9 FST hedefi, 2.538.368 bayt; bağımsız HATA 0. Cihaz testi yapılmadı.

## Ortak arayüz ve lisans ekranları

`front.dat`, `global.dat`, `race.dat`, `wiifront.dat` içindeki 271 ortak PTEX doku kaydı (79/33/127/32) yerel biçimde incelendi. İki ayrı yarış etiketi POS → SIRA ve GO → BAŞLA, orijinal `race.dat` dosyasındaki CMPR renk + I4 alfa çift düzleminde 1.038 döşeme değiştirilerek çevrildi. Diğer tüm ortak arşiv baytları, başlıklar, kumanda simgeleri, araç/yer adları, kart ve yükleme resimleri aynen korundu. `ceviri/raster.csv` artık 42 etiket içeriyor (14.301 değişen native çift düzlem döşemesi).

`licence_EN.dat` içindeki iki özgün İngilizce telif/lisans metni `ceviri/licence.csv` üzerinden Türkçeleştirildi. Marka, şirket ve ürün adları, web adresi, tarihler, tescil ve lisans koşulları muhafaza edildi. Birinci/ikinci ekranın 2.603/1.933 native CMPR bloğu değişti; özgün Sumo Digital ve Bink Video logoları ve metin alanları dışındaki tüm arşiv baytları birebir aynıdır. Dört yeni native görsel kontrol edildi. Önceki dokuz yama hedefi aynen üretildi; toplam 11 hedef, 3.874.944 bayt. Tam bağımsız **HATA 0**. Ses, müzik, video ve cihaz testi kapsamı değişmedi.

## 30.12.2026 metin redaksiyonu

- Kaynak FR/DE karşılıkları ve yerel araç/pist adlarıyla 22 UI metni düzeltildi: 26 fiziksel TEXT değişimi, UK pist adları ve araç adı Nemesis kaynakla tutarlı; oyuncu kısaltmaları, hız kapısı ve bağlantı bildirimleri iyileştirildi. 446 benzersiz /609 fiziksel metin, kaynak-farklı 522 kayıt.
- Geçici alanda tam üretim ve bağımsız doğrulama yapıldı. Yalnız front_EN, mcmsgs_EN, race_EN ve wiifront_EN DAT dosyalarının TEXT bölümleri değişti; diğer tüm bölüm ve hizalama baytları, XML ve kalan 7 hedef önceki yamayla birebir. 6 font, 42 raster etiket, HOME ve lisans/kumanda güvenliği korundu. 11 FST 3.874.816 bayt. HATA 0. Fiziksel cihaz testi yok.
- Üretici ve doğrulayıcı `--output <dizin>` kabul eder; font taşımayan DAT dosyalarında da tüm TEXT dışı bölümlerin özgün kaynağa eşitliği zorunludur.

## 31.12.2026 ek metin redaksiyonu

- 26 ayrı İngilizce UI metni, PAL kaynak hash'i ve mevcut FR/DE karşılıklarıyla incelendi; 28 fiziksel TEXT kaydında doğal Türkçe, tutarlı rota/oyuncu terminolojisi ve kayıt/bağlantı uyarıları düzenlendi.
- Beş EN DAT dosyasının yalnız TEXT bölümü yeniden üretildi. Kaynak hash sırası, yer tutucu ve satır sonu imzası, orijinal havuz, FONT/PTEX/RELO dahil diğer tüm bölümlerin verileri ve hizalama baytları korunmuştur. Önceki raster, HOME, lisans ve güvenlik ekranları değişmedi. 11 FST, 3874880 bayt. Cihaz testi yapılmadı.

## ABD İngilizcesi raster kopyaları (31.12.2026)

PAL imajındaki ayrı `front_US.dat`, `race_US.dat` ve `wiifront_US.dat` kaynak bankalarında 21+16+3=40 gerçek metin etiketinin native hash, boyut ve CMPR+I4 payload SHA-256 değerleri İngilizce EN kaynaklarıyla birebir eşleşti. Kanada bankası Fransızca, diğer yereller kendi dillerindedir ve değiştirilmedi. Üç US bankasının yalnız eşleşen raster etiketleri Türkçeleştirildi; TEXT, FONT, diğer PTEX grafik/simge/logo alanları, REL, tüm öteki native baytlar ve medya korunur. US metin bankası bu raster kapsamı dışındadır; PAL EN ana çeviri seçeneği aynen devam eder. Önceki 11 hedef byte-byte aynı. Ek 3 FST hedefi/1.673.984 bayt, toplam **14 FST/5.548.864 bayt, 82 raster etiket ve 27.564 değişen çift düzlem döşemesi, HATA 0**. Diğer EN PTEX (9 kaynak) ve 7 loading simgesi görsel olarak incelendi; logo/font/kilometre-mil simgeleri ve karma çizimler korunur. Wii/Dolphin çalışma zamanı testi yapılmadı.

## ABD İngilizcesi TEXT bankaları ve fontları (31.12.2026)

Gerçek FST’deki yedi US DAT/REL çiftinden yalnız front/global/mcmsgs/race/wiifront TEXT içerir; licence_US ve wiistrap_US grafik kaynakları değişmedi. Beş EN bankasıyla 609 fiziksel US kaydın hash/tekrar sırası ve tüm REL kaynakları birebir eşleşti; 605 metin birebir, 4 front_US kaydı özgün varyant olarak ceviri/us_variants.csv ile kaydedildi. Üç yazım/boşluk farkında canonical Türkçe karşılık, süreli etkinlikte özgün US Bronz 3:10 (EN 3:00 değil) korundu. 522 fiziksel US metin değişti. ABD bankalarının altı fontunda eksik ĞğİıŞş için toplam 36 yeni native glif; tüm özgün glif/metrik/kerning/piksel, REL pointer slotları, metin havuzu ve yeni UTF-8 pointer hedefleri bağımsız doğrulandı. Önceki 40 US raster payloadı (CMPR+I4) byte-exact, önceki diğer 11 FST birebir. Global_US.dat ve mcmsgs_US.dat yeni hedef, diğer üç US hedefi genişletildi. Toplam 10 TEXT DAT / 3.735.808 B; EN 609 fiziksel/522 değişen + US 609 fiziksel/522 değişen, 446 canonical ifade, 12 native font; 82 raster etiket/27.564 değişen çift düzlem blok. Toplam 16 FST / 5.742.784 B, tam bağımsız HATA 0. Üretim ve doğrulayıcı yerel US kaynak eşleşmesini kapsar; diğer diller, logo, medya/müzik/ses/video aynı. Wii/Dolphin testi yapılmadı.

31.12.2026 HOME kaynak ayırımı: R69P36 WBFS FST’den home.csv, home_nosave.csv ve homeBtn_ENG.arc bizzat seçmeli çıkarıldı; eski ROLP8P SDK ve kendi eski kaynak kopyalarıyla 439.856 B SHA256/bayt birebir. varliklar/home_source_manifest.json kaynak yol, boyut ve SHA kanıtı; orijinal kaynak dosyaları repoda tutulmaz. araclar/home_source.py --extract kendi WBFS’den yalnız 3 dosyayı temp’e alır; --source veya yama_uret.py/dogrula.py --home-source alternatif yerel dizin (R69P36_HOME_SOURCE da desteklenir). Varsayılan artık R69P36/home-source; ROLP8P’ye bağımlılık yok. Geçici tam yeniden üretim ve bağımsız dogrula.py HATA0, mevcut 16 payload ve XML SHA256 birebir.

## Düzenlenebilir Türkçe font girdileri (31.12.2026)

varliklar/fontlar/glyph_plan.json ve LA PNG şeritleri 12 EN/US native FONT kaydına ait 72 yeni Türkçe glifin yalnız renk/parlaklık ve I4 alfa çizimlerini saklar. Özgün PTEX atlasları kopyalanmaz. Kaynak descriptor, glif/kerning tablo SHA-256, atlas düzlemleri SHA-256, donor kayıt/piksel SHA-256 ve hedef glif konumu/metrikleri doğrulanır. Normal font_native.py üretimi PNG girdilerini okur; dogrula.py özgün pikseller/kerning/diğer texture korunumuna ek olarak yeni native düzlemleri ve glif kayıtlarını tam karşılaştırır. PNG boyutlarını ve kayıt alanlarını koruyarak düzenleyin. Kaynak tabanlı başlangıç girdilerini dışa aktarmak için python araclar/font_work.py (düzenlenen PNG dosyalarını önce saklayın). Önceki 16 FST, XML, CSV ve 82 raster etiket birebir; cihaz/Dolphin testi yapılmadı.

## Düzenlenebilir native yazı grafikleri ve HOME (31.12.2026)

`varliklar/native_system/` altında 65 PNG ve manifest: 82 gerçek PTEX etiketi için 41 benzersiz çift düzlem LA çizim girdisi (aynı kaynak, descriptor, TR, hedef native SHA ve çizim birebir kanıtlanınca EN/US kopyaları birlikte); iki lisans ve dört güvenlik CMPR metin ROI; 4 HOME RFNT native I4 glif ve 14 HOME I4 yazı etiketi. LA PNG parlaklık/alpha düzlemlerini önceki yerel kodlayıcıya verir; CMPR ROI yalnız metin bölgeleridir; HOME L PNG değerleri 17’nin katıdır. Kaynak/çıktı PTEX SHA, fiziksel descriptor/ofset/ölçü, RGB565 endpoint, metin ROI ve HOME gerçek kaynak glif/metrik/üye SHA tutulmuştur. Mevcut marka, logo ve diğer özgün sanat/medya depoya kopyalanmadı.

Varsayılan `raster.py`, `licence.py`, `strap.py` ve `home.py` kaydedilmiş editable maskeleri kullanır. `python -B araclar/native_system.py --check` 82 native PTEX hedefi, iki lisans ve dört kayış ROI, tam HOME U8 arşivi ve source hash değerlerini mevcut çıktılarla birebir karşılaştırır. Tam ayrı geçici `yama_uret.py --output` ve bağımsız `dogrula.py --output` çalıştırıldı; mevcut 16 FST ve XML dahil 17 dosya / 5.744.610 B byte-byte aynı. 27.564 PTEX tile, lisans 2.603+1.933 ve kayış 1.186 native blok denetimi HATA 0. Tek piksel bellek düzenlemesi PTEX alfa ve iki HOME I4 türünde birer native baytı değiştirdi; diğer tüm yerel baytlar aynı. Önceki 72 oyun font glifi girdisi, canonical CSV/yama/XML ve ses/müzik/video değişmedi. Cihaz testi yapılmadı.


## 01.01.2027 satır satır redaksiyon ve kaynak dilleri

446 canonical TEXT (ID 0–445), 4 US varyant, 8 HOME metni, 14 HOME grafik, 2 lisans, 4 kumanda güvenliği ve 82 raster kaydı incelendi. Tüm FR/DE/IT/ES/US kaynak hücreleri gerçek yerel DAT TEXT hash ve fiziksel sıra ile eşleştirildi. Aynı canonical `metin.csv` dosyasına ayrıca mevcut CA (Kanada Fransızcası), HI (Latin Amerika İspanyolcası) ve JP (Japonca) bankalarının 1.338 özgün kaynak hücresi eklendi; toplam 3.568 yardımcı dil alanı. Doğrulayıcı bu sekiz yardımcı kaynak sütununu her çalıştırmada gerçek DAT hash ve sırayla karşılaştırır.

15 ayrı Türkçe ifade (30 fiziksel EN/US kayıt) iyileştirildi: dört çeker etkinlik adları, Trophy Truck yarışı, yarış puanı/efekt sesi, bağlantı, Veri Yönetimi ekranı, yeniden başlatma ve diğer doğal anlatımlar. Sadece 8 EN/US DAT TEXT bölümü değişti, raster ve font düzlemleri, lisans, HOME, kumanda güvenliği, diğer 8 FST ve XML aynı. Toplam 16 FST / 5.742.912 bayt, 1.218 fiziksel TEXT/1.044 çevrilmiş, 12 font/72 glif, 82 raster/27.564 blok, bağımsız HATA 0. Yeni kaynak çıkarımı yok; Wii/Dolphin testi yapılmadı.
