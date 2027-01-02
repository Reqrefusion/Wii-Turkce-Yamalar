# Resident Evil 4: Wii Edition Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Resident Evil 4: Wii Edition |
| Title ID | `RB4P08` |
| Bölge | PAL |
| WBFS klasörü | `resident evil 4 Wii edition (P) [RB4P08]` |
| Kaynak imaj | `E:\wbfs\resident evil 4 Wii edition (P) [RB4P08]\RB4P08.wbfs` (4064 MiB) |
| Veri dosyası sayısı | 2259 |
| Durum | Kısmi. Telsiz, belge, kılavuz, eşya açıklamaları, sistem iletileri, ara sahne satırları, HOME ve başlıca menü/bölüm görselleri Türkçe; bazı mağaza ve sonuç etiketleri ile karışık görseller İngilizce. Ayrıntı aşağıdaki bölümlerde. |
| Aday dosyalar | font (brfnt/bfn): 33, U8 arşivi (.arc): 8, metin (txt/xml/json/ini): 3, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RB4P08.txt`](../raporlar/dosya-listeleri/RB4P08.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RB4P08.xml` ve `riivolution/RB4P08/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Kapsam:** Bu ilk aşamada `DATA/files/SS/eng/ss_cmmn.dat` (1 MDT, 67 dize: mağaza/ortak arayüz) ve `DATA/files/SS/eng/ss_file.dat` içindeki R6–R29 MDT kaynakları (131 telsiz mesajı; toplam 198 dize) çevrildi. `ceviri/strings.csv` (Dosya, Kaynak, Sıra, EN, TR) — düzenleme kodları (`{03}`, `{04}`, `{07}`, `{08}`, `{09:ffff}`, `{12:0x}`, `{06:0x}`, `{10}`, `{11:xx}`) korundu; satır sonu `{03}` sayıları Türkçe cümle yapısına göre değişebilir, diğer belirteçlerin sırası kaynakla aynıdır.
- **Biçim — SS .dat:** BE `u32` kaynak sayısı, 12 sıfır bayt, `adet×u32` ofset (arşiv başına göre), `adet×4` fourcc (`FNT\0`, `MDT\0`, `EFF\0`, `UWF\0`, `TPL\0`), 0x20 hizalanmış gövdeler. Yalnız iki .dat yeniden paketlendi; seçili olmayan kaynaklar bayt bayt korundu.
- **Biçim — MDT:** tek dilli kaynak: `u32 sihir, u32 adet, u32 ofset[adet]` + `u16 BE` dizeler (`0000` baş, `0001` son). Kodlar: boşluk `0x80`, `0-9` `0x83–0x8C`, noktalama `0x8D–0x9F`, `A-Z` `0xA7–0xC0`, `a-z` `0xC1–0xDA`, `’` `0x0123`; ç/Ç `0x10F/0x110`, ö/Ö `0xFE/0x104`, ü/Ü `0xFF/0x105`. Yeni kodlar: ğ `0x113`, Ğ `0x114`, ı `0x115`, İ `0x116`, ş `0x117`, Ş `0x118`. Başlıktaki sihir korunur, dize ofsetleri yeniden hesaplanır.
- **Biçim — FNT:** sekiz BE `u32` başlık (`0x20`, aralık tablosu ofseti, ...); `0x20`'de TPL (sihir `0x0020AF30`, CI4 `1024×H`, palet 16 renk, pikseller `TPL+0x60`, 8×8 GX döşemeleri satır-major), dosya sonunda kod `0x80`'den itibaren 2 baytlık (sol boşluk, sağ sınır) aralık tablosu. `_p` fontları 1024 genişlikte, 32×32 hücreli (224 veya 256 glif). 12 `_p` fontta (`common_p, event1_p, event2_p, event3_p, event4_p, event6_p, sscrn_p, stage1_p..stage5_p`) nadir kullanılan þ/Þ/š/Š/ß/ð hücreleri (`0x113–0x118`) üzerine sırasıyla ğ/Ğ/ı/İ/ş/Ş çizildi: ğ=g+breve, Ğ=G+breve, ı=noktasız i, İ=I+nokta, ş=s+çengel (ç'den), Ş=S+çengel (Ç'den); aralık değerleri temel harften kopyalandı. Dosya boyutları ve TPL başlık/paletleri değişmedi.
- **Font içi gömülü kopyalar:** `ss_file.dat`, `ss_cmmn.dat`, `ss_term.dat`, `ada_rep.dat` içindeki FNT kaynakları diske `Font/ss_file_j`, `sscrn_j`, `ss_term_j`, `report_j` ile aynı (Japon) fontlardır; İngilizce metinlerde kullanılmadığından dokunulmadı.
- **Yama:** `yama/riivolution/RB4P08.xml` + `files/DATA/files/SS/eng/ss_cmmn.dat` + `ss_file.dat` + `files/DATA/files/Font/*_p.fnt` = **14 dosya** (~2,4 MB). `araclar/yama_uret.py` ile yeniden üretilir.
- **Doğrulama:** `araclar/dogrula.py` — CSV 198 satır, belirteç sırası, kodlama; iki .dat arşiv yapısı, TR dizelerin CSV ile birebir okunması, seçili olmayan kaynakların bayt bayt korunması; 12 fontta yalnız `0x113–0x118` hücreleri ve aralık kayıtlarının değişmesi, yeni gliflerin mürekkebi, TPL başlık/paletinin korunması; XML 14 dosya; **HATA 0**.
- **Henüz çevrilmeyenler:** `ss_file.dat[1]` (164 dize: oyun içi belgeler + oynanış kılavuzu), `ss_item/ss_cap/ss_pzzl/omk_pzzl` (272 dize item/düşman açıklamaları), `ss_file.dat`'teki diğer küçük MDT'ler, `ss_term.dat`/`ada_rep.dat`, `EVD/*.evd` ara sahne/tüccar MDT'leri (İngilizce yuvaları kısmen dolu), `Etc/core.das` ve `memcard.das`. Bu dosyalar yamada yok, oyunda özgün hâlleriyle kalır.
- **Bilinen sınırlama:** Bu yama İngilizce (PAL `eng`) metinlerini hedefler; `_j` fontlarına ve diğer dil klasörlerine dokunulmadı. Dolphin/gerçek cihazda test edilmedi; `stage*_p`/`event*_p` fontlarındaki yeni glifler ilgili ekranlarda görsel doğrulama bekler.

## Wii bilek kayışı güvenlik ekranı

Gerçek disk yolu `/Wii/strap_eng.tpl`: 512×336 RGB565, iki metin dikdörtgeni (hatırlatma ve bağlantı kancası açıklaması). Güvenlik kırmızı vurgusu ve özgün çizim korunur; 10.946 değişen piksel dışında tüm kaynak baytları birebir. Native çıktı görsel olarak incelendi. `ceviri/strap.csv`, `araclar/strap.py`, `araclar/strap_dogrula.py` yeniden üretilebilir. Önceki 14 dosya SHA256 aynı. 2.864.082 bayt, 15 gerçek FST hedefinin tamamı (198 dize/12 font/güvenlik ekranı) bağımsız HATA 0. Cihaz testi yapılmadı.

## Ek belgeler, eşya kataloğu ve Ada raporları

461 benzersiz kayıt incelendi: 164 belge (154 değişiklik), 272 eşya (139 değişiklik), 25 Ada raporu (25 değişiklik). Dört özdeş eşya kaynağı nedeniyle toplam 1.277 fiziksel kayıt; 735 değişen, 542 özgün baytları korunan. CSV metadata, yerel belirteçler, diğer dil/üyeler ve 14 eski yama dosyası birebir. 20 gerçek FST hedefi, 6.979.826 bayt, tam bağımsız HATA 0. EVD ara sahne metinleri aşağıdaki ayrı aşamada çözüldü; cihaz testi yapılmadı.


## EVD ara sahneleri: sabit boyutlu İngilizce yuvalar

304 özgün EVD betiği, 257 MDT kaynağı, 55 boş İngilizce dil yuvası; 367 İngilizce yuva kaydında 78 boş, 254 ses/olay işaretçisi ve teknik kimlik, 35 okunabilir satır (19 benzersiz) bulundu. Okunabilir metinler beş EVD dosyasındadır: a228s02.evd, r204s00.evd, r228s02.evd, r40es00.evd, s204s00.evd. 35 fiziksel satır incelendi, 33 değiştirildi (18 benzersiz), 2 aynı özel ad satırı korundu. Diğer EVD dosyaları için yama üretilmez.

Altı dil yuvalı MDT içindeki İngilizce yuva yalnızca kendi kapasitesi içinde (1184/576/1184/608/576 bayt) yeniden paketlenir; 0000 başı, 0001 metin sonu, sonrasındaki özgün 0008 0001 yerel kayıt sonluğu ve yerel kontrol kodları korunur. Riivolution offset, length, resize=false nitelikleriyle beş küçük örtüşme dosyası, toplam 4.128 bayt. Özgün EVD başlığı, diğer dil ve üye verileri, tüm ses/görüntü verisi, EVD'nin yuva dışındaki tüm baytları değişmez. Önceki 20 FST dosyası birebir; toplam 25 FST hedefi / 6.983.954 bayt.

Yeniden üretim: önceki kaynak dizininin yanında evd/DATA/files/Evd/ içine yukarıdaki beş kaynak dosyayı diskinizden WIT ile seçerek çıkartın; alternatif olarak RB4P08_EVD_SOURCE ortam değişkenini kaynak EVD dizinine ayarlayın. ceviri/evd_dialog.csv yalnızca düzenlenebilir gerçek metinlerdir; dosya/yuva/satır SHA256 korumaları vardır. python araclar/yama_uret.py, ardından python araclar/dogrula.py: bağımsız EVD yuva sınırı, içerik, özgün diğer diller, yerel kayıt sonluğu ve gerçek FST yol denetimi. Cihaz/Dolphin testi yapılmadı.


## DAS arayüzü: ortak mesajlar, envanter adları ve Wii kayıt ekranları

Tüm SS/eng MDT'lerinin yeniden denetiminde yamanın dışında kalan tek ss_term.dat[3] İngilizce dil yuvası boş çıktı. Etc/core.das ve memcard.das özgün kaynaklarında DAS kapsayıcısı (0x400'de boyutu başlıkta belirtilen DAT arşivi) ve altı dilli MDT'ler doğrulandı. Etc/movie.das tek MDT İngilizce yuvası boş olduğundan aynen bırakıldı.

core.das MDT 6 (186 ortak arayüz/eylem kaydı), 17 (272 envanter adı), 23 (10 disk/sistem uyarısı), 24 (14 görüntü modu), memcard.das MDT 1 (61 Wii kayıt ve sistem iletisi): toplam 543 fiziksel / 463 benzersiz kaynak kayıt incelendi; 450 fiziksel / 426 benzersiz Türkçe değişiklik, 93 fiziksel kaynak kayıt (boş/dummy/özgün özel adlar veya teknik işaretçiler) birebir korunur. 5 sabit boyutlu İngilizce yuva sırasıyla 8.832 / 11.936 / 1.824 / 3.424 / 15.200 bayt, toplam 41.216 bayt. Aynı core.das dosyasında dört ayrık, memcard.das içinde bir resize=false Riivolution ofset yaması. Tam DAS dosyaları dağıtılmaz; özgün beş diğer dil, tüm diğer üye ve başlıklar, yuva dışındaki tüm baytlar bağımsız doğrulama ile korunur. Önceki 25 FST hedefi birebir; 30 XML dosya düğümü, 7.025.170 bayt çıktı (27 ayrı disk dosyası, core.das içinde dört ayrık aralık). Cihaz/Dolphin testi yapılmadı.

Yeniden üretim için RB4P08 özgün core.das ve memcard.das dosyalarını etc_sample/files/Etc/ dizinine seçerek çıkartın veya RB4P08_DAS_SOURCE değişkenini bu iki dosyayı içeren kaynak dizinine ayarlayın. ceviri/das_ui.csv kaynak dosya/yuva/satır SHA256 korumaları ile gerçek metin girdilerini içerir. araclar/das_native.py ve araclar/das_dogrula.py doğrudan yerel üretim ve bağımsız doğrulamayı sağlar. Standart yama_uret.py/dogrula.py komutları tüm katmanları birlikte işler.

## HOME menüsü ve Nunchuk bağlantı uyarısı

Wii/HomeButton2/home.csv ve home_nosave.csv: sekiz gerçek İngilizce alan Türkçe, öteki altı dil alanı birebir. homeBtn_ENG.arc içinde 18 doğrulanmış yerel I4 etiket (14 Türkçe, P1–P4 aynen), RFNT yazı tipinin 108 özgün glif ve aralık kaydı aynen; 11 Türkçe ve iki eksik Latin büyük harf K/Y olmak üzere 13 yerel glif eklenip iki ilave sayfa oluşturuldu. Diğer U8 üyeleri ve yerel başlıklar aynen korunur. Wii/wpad_eng.tpl (512×336 CMPR): Nunchuk bağlantı uyarısında yalnızca y=284–307 metin alanı, 606 dört piksel kare alt blok değişti. Kumanda çizimi, kırmızı vurgu ve diğer bütün baytlar aynen. Özgün ve Türkçe sonuç görsel olarak incelendi.

Kaynak: diskinizden yalnızca Wii/HomeButton2/home.csv, home_nosave.csv, homeBtn_ENG.arc ve Wii/wpad_eng.tpl dosyalarını home_sample/files/Wii dizinine çıkarın (RB4P08_HOME_SOURCE değişkeni alternatif kaynak dizini). ceviri/home.csv, home_labels.csv, wpad.csv, araclar/home_menu.py, home_dogrula.py, wpad.py, wpad_dogrula.py standart üretim/doğrulamaya bağlıdır. Önceki 30 XML hedefi ve dosyaları birebir; toplam 34 XML dosya düğümü / 31 ayrı disk yolu / 7.616.212 bayt çıktı, tam bağımsız HATA 0. Dolphin/cihaz testi yapılmadı.

## SS/eng yerel grafik menü etiketleri (ilk grup)

Kaynak TPL görüntüleri doğrudan incelenerek title.dat (14), ada_ttl.dat (5) ve option.dat (21) içindeki 40 gerçek İngilizce başlık, seçim ve ayar etiketi Türkçeleştirildi. Başlık ve ayar menülerinde hem normal hem vurgulu karşılıklar bulunur. EN/TR, kaynak SHA256, yerel üye ve TPL ofseti, boyut, biçim, piksel aralığı ve başlık/palet SHA değerleri ceviri/ss_ui.csv tablosundadır. CI4 ve IA4 yerel piksel verileri aynı kapasitede yeniden üretildi, görsel karşılaştırma ile 40 etiket kontrol edildi. 120.832 bayt 40 ayrı sabit boyutlu resize=false Riivolution örtüşmesi, 91.020 kaynak baytı değişti. TPL başlığı, özgün palet, dolgu pikselleri, tüm öteki arşiv üyeleri, illüstrasyonlar ve medya baytları birebir; üç tam arşiv dağıtılmaz. Önceki 34 XML düğümü ve tüm dosyaları Git kaynak karşılaştırmasında birebir. Toplam 74 XML düğümü / 34 ayrı disk yolu / 7.737.044 bayt, tam bağımsız HATA 0. Üretim/doğrulama: araclar/ss_raster.py ve ss_raster_dogrula.py, standart betiklere bağlı. Kaynak: mevcut kaynak dizinindeki SS/eng/title.dat, ada_ttl.dat, option.dat.

Kalan görsel kapsam: diğer menü, harita, dükkân, bölüm ve sonuç etiketleri ile görsel içinde ayrılması zor metinler ayrıca incelenmelidir. 304 benzersiz örnek doku görsel olarak taranmıştır; orijinal oyunun tüm raster içeriğinin Türkçe olduğu iddia edilmez. Dolphin/cihaz testi yapılmadı.

## SS/eng yerel grafik menü etiketleri (ikinci grup)

32 bölüm ekranı kopyası: END OF CHAPTER (12), TOTAL (12), NEXT CHAPTER (8); aynı yerel TPL başlık/palet ve piksel SHA değerleriyle tüm doğrulanmış kopyalar (chapter.dat, chap01–07.dat, ada_c01–04.dat). ss_map.dat sekiz ayrı harita etiketi (Hedef, Tüccar, Yan görev, Hazine, Daktilo, Kale, Ada, Köy). 11 benzersiz metnin 40 fiziksel örneği, 87.200 bayt sabit boyutlu yeni örtüşme (73.143 kaynak baytı değişti), tüm kaynak başlıkları, palet, dolgu ve diğer görüntüler birebir. İlk 40 çeviri kaydı ve önceki 74 XML düğümü ile her yama dosyası Git HEAD karşılaştırmasıyla birebir; toplam 80 SS grafik etiketi / 208.032 bayt örtüşme, toplam 114 XML düğümü / 47 ayrı disk yolu / 7.824.244 bayt, bağımsız HATA 0. Cihaz testi yapılmadı.

Envanter arayüzünün ss_cmmn.dat dosyası önceki metin çevirisi sebebiyle yeniden boyutlanmıştır (EFF kaynağı 640 bayt kaymış). Aynı dosyaya özgün ofsetli ikinci bir XML yönergesi eklenmedi; görsel eklemeler ileride mevcut tam dosya üreticisine entegre edilecektir. Diğer sonuç/mağaza etiketleri ve karışık görseller henüz kapsam dışı.

## SS/eng yerel grafik menü etiketleri (üçüncü grup)

40 bölüm/sonuç istatistiği (13 isabet oranı, 13 ölüm sayısı, 12 öldürülen düşman, 1 ayrı yazım hatalı kaynak kopyası, 1 tamamlama süresi), altı mağaza etiketi, iki Mercenaries arşivinde toplam altı menü/rekor etiketi ve bir görev sonu etiketi: 53 fiziksel kopya, 15 farklı kaynak görseli. Kaynak TPL başlık/palet ve piksel hash'leri ile kopyalar doğrulandı; görsel karşılaştırma tamamlandı. 98.656 bayt yeni sabit ofset, 77.479 değişen kaynak baytı. Önceki 80 CSV çeviri kaydı ve 114 XML yönergesi / yama dosyasının tamamı Git HEAD ile birebir. Şimdi 133 SS yerel grafik etiketi, 306.688 bayt örtüşme; toplam 167 XML düğümü / 52 ayrı disk yolu / 7.922.900 bayt, tam HATA 0. Karma görsel, simge, kumanda ve teknik silah ayrıntıları özgün bırakılır. Cihaz testi yapılmadı.

## SS/eng envanter grafikleri: mevcut tam DAT yamalarına entegrasyon

ss_cmmn.dat üye2'de 12 olağan arayüz etiketi, ss_item.dat üye1'de iki etiket (Hazine, Anahtar eşya) olmak üzere 14 gerçek metin görseli daha çevrildi. Kaynak/çeviri ve özgün TPL başlık, palet, piksel SHA değerleri ceviri/ss_inventory.csv içindedir. Önceki metin çevirileri nedeniyle EFF üyelerinin kaymış ofsetleri (640 ve 2.080 bayt), her yeniden üretimde üye tablosundan hesaplanır. Yeni ayrı Riivolution yönergesi yok: mevcut iki tam DAT üzerinde yalnızca 14 CI4 piksel aralığı (8.192 bayt kapsam, 5.527 değişen bayt) değiştirilir, diğer tüm üyeler ve özgün alanlar korunur. Tam dosya boyutları 483.104 ve 598.816 bayt aynen. Önceki Git HEAD ile aralık dışındaki tüm baytlar ve öteki 165 dosya birebir; XML değişmedi. araclar/ss_inventory.py ve ss_inventory_dogrula.py kaynak ve çıktı kapsamını doğrular; önceki MDT denetimleri aynen çalışır. Toplam 147 SS grafik etiketi, 167 XML düğümü / 52 ayrı disk yolu / 7.922.900 bayt, tam HATA 0. Cihaz testi yapılmadı.


### Ek harita, başlık ve ses ayarı etiketleri (30.12.2026)

Üç yeni native TPL doku, on metin etiketi (harita açıklaması, EKSTRA, MONO). 13.952 bayt sabit aralık, 6.915 değişen kaynak baytı; paletler/başlıklar/dış pikseller ve önceki 167 yama hedefi aynı. Toplam 150 grafik dokusu, 170 XML hedefi /52 disk yolu /7.936.852 bayt, tam HATA 0. Düzenlenebilir ceviri/ss_ui.csv; cihaz testi bekliyor.

30.12.2026: 27 SS normal envanter/selam/diyalog ve 17 Wii memcard uyarısı, 44 kaynak karşılaştırmalı fiziksel düzeltme. EN MDT / EN-FR-DE DAS source slots, memcard 12480/15200 B. 3 patch değişti,167 prior byte-exact;170 XML node,52 disc path,7.936.844 B HATA0. 198 SS,461 extra/1277 physical,35 EVD,543 DAS,12 font ve native grafik/HOME/wpad/strap doğrulandı. Kaynak teknik silah/oyun mekanikleri, ses/müzik/video/metadata değiştirilmedi; cihaz testi yok.

31.12.2026: 9 DAS kaynak karşılaştırmalı arayüz düzeltmesi: kontrol noktasından/kayıtlı oyundan yeniden başlama, sıfırlama/çıkış onayı, oyun diski numaralı yer tutucu uyarıları ve Wii sistem belleği uyarısında eksik varsayılan ayarlar cümlesinin geri kazanılması. EN kaynak/slot/ham kayıt SHA ve kontrol işaretleri doğrulandı. core.das m6 (8.832 B), m23 (1.824 B) ve memcard.das m1 (15.200 B) sabit boyutlu aralıkları değişti; diğer 167 hedef, XML ve fontlar değişmedi. 170 XML hedefi/52 disk yolu/7.936.844 B, tam bağımsız dogrula.py HATA 0. Cihaz testi yapılmadı.

## Özgün kaynak dilleri: seçili olağan arayüz

`ceviri/dil_karsilastirma.csv` özgün core.das ve memcard.das içindeki aynı native MDT üye/satır konumunda 101 doğrulanmış olağan kayıt, cihaz, ayar, ekran, disk ve kayıt belleği mesajını karşılaştırır. Altı native dil yuvası vardır: 1 EN, 2 FR, 3 DE, 4 IT, 5 ES (özgün belleğe kayıt hatası metniyle doğrulandı); 0 numaralı yerel glyph haritası çözümlenmemiştir, uydurma Japonca metin yerine tam raw native kod dizisi saklanır. Diğer dil yuvalarına ait 601 fiziksel özgün kayıt, 65 sayı uyumsuzluğu nedeniyle ayrı eşlenmemiş görüntü ayarı satırı dahil. Core m24 EN 14, diğerleri 13 doğal kayıt içerdiğinden zorla ordinal eşleme yapılmadı. Hollanda locale yoktur.

`ceviri/dil_karsilastirma_fiziksel.csv` seçili özgün raw MDT u16BE kod dizisini, NUL başlangıç/bitiş işaretleri, kontrol kelimelerinin byte konumu/hex değeri, byte uzunluğu, özgün offset ve padding ile kayıpsız saklar. Slot0 bilinmeyen glif kodları yorumlanmaz. `ceviri/dil_kaynaklari.json` kaynak core/memcard DAS ve ada_rep.dat native üye1'in altı özgün slotunun boyut/SHA-256 ve kayıt sayılarını içerir. Ada raporunun 25 İngilizce kaynak kayıt SHA'sı önceki canonical metadata ile doğrulandı; rapor içeriği, core m17 ve diğer teknik/oyun metinleri sadece yapısal hash/sayı kanıtı olarak kaldı, çözümlenmedi veya kopyalanmadı.

`python -X utf8 -B araclar/dil_karsilastirma.py --export --check` mevcut seçmeli özgün kaynaklarla arayüz karşılaştırmasını üretip denetler; `--check` salt okunur doğrulamadır. Önceki canonical, 170 XML hedefi, yama dosyaları, fontlar ve medya byte-byte aynen. Bu yeni denetim yalnız kaynak ordinary UI kapsamındadır.


### Düzenlenebilir native font ve görsel varlıklar (31 Aralık)

varliklar/native_ci/ altında 12 fiziksel oyun fontu (5 benzersiz kaynak font, 30 benzersiz / 72 fiziksel yeni Türkçe CI4 glif), her glifin gerçek native palet indeksi, 32x32 kaynak ve hedef yuva kimliği, donor glif/iki bayt metric ve SHA doğrulamalarıyla saklanır. Ayrıca 136 sabit aralık ve 14 mevcut tam DAT içine entegre grafik etiketi (150 fiziksel / 80 benzersiz kaynak/çeviri eşleşmesi) gerçek CI4/IA4 logical doku alanlarının native indeksleriyle saklanır. Kaynak TPL başlığı/palet, kaynak payload SHA ve padding pikselleri korunur. Aynı kaynak font veya grafik maskeleri dedup edilir; tam kaynak arşiv veya özgün sanat kopyalanmaz.

varliklar/sdk_native/ içinde 14 HOME I4 etiket ve 13 yeni RFNT glif maskesi, iki RGB565 strap metin bölgesi 16-bit native kelime PNG ve bir CMPR Nunchuk uyarısı 512x24 metin bölgesi gerçek RGB PNG ile birebir önceki native bloklar saklanır. Değişmemiş CMPR PNG'de eski yama blokları okunur, düzenlenirse yalnız değişen 4x4 metin blokları yeniden kodlanır. Diğer resimler/ikonlar ve ses, müzik, video aynen.

Normal üreticiler düzenlenebilir maskeleri tüketir. python -B araclar/native_assets.py, python -B araclar/sdk_assets.py, python -B araclar/yama_uret.py --check (yazmadan üretim, 170 payload ve XML byte-birebir) ve python -B araclar/dogrula.py tam HATA 0. Canonical çeviri tabloları, mevcut yama, kaynak disk değişmedi; cihaz testi yapılmadı.

## Oyun kılavuzu ve bölüm kartları

`araclar/resim_el.py` kılavuz sayfalarını (`SS/eng/f0*.tpl`) ve beş bölüm kartını (`f5*.tpl`) Türkçe çizer. Fotoğrafların içindeki küçük oyun arayüzü yazıları özgün kaldı. Oyun içinde henüz görülmedi.

`araclar/etiket_el.py` sonuç ekranı, sonraki bölüm şeridi, görev başlangıcı, kamera ipuçları ve dükkân düğmelerini Türkçe çizer. STEREO ve Dolby Pro Logic II adları özgün bırakıldı. Oyun içinde henüz görülmedi.

`yama_uret.py` XML'i baştan yazar; çalıştırdıktan sonra `resim_el.py` ve `etiket_el.py` de yeniden çalıştırılmalıdır (bu iki adımdan sonra `yama_uret.py --check` birebir eşleşmez).
