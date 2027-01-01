# New Super Mario Bros. Wii Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | New Super Mario Bros. Wii |
| Title ID | `SMNP01` |
| Bölge | PAL |
| WBFS klasörü | `New SUPER MARIO BROS. Wii [SMNP01]` |
| Kaynak imaj | `E:\wbfs\New SUPER MARIO BROS. Wii [SMNP01]\SMNP01.wbfs` (358 MiB) |
| Veri dosyası sayısı | 1092 |
| Durum | 495 BMG kaydının 492 dolu kaydı, beş gerçek yerel dil fontu, EN HOME istem/bitmap/font ve EN WiiStrap güvenlik metinleri hazır; 19 hedef. Diğer yerel sistem görselleri özgün. |
| Aday dosyalar | ARC: 832, BRFNT: 20, CSV: 2, metin: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SMNP01.txt`](../raporlar/dosya-listeleri/SMNP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: BMG, ANA FONT, İNGİLİZCE HOME VE WIISTRAP HAZIR

- Mesaj arşivi: `files/EU/EngEU/Message/Message.arc` (U8) içinde `wii_mj2d.bmg`
  (495 mesaj, 492 dolu, UTF-16BE, 8 baytlık girişler).
- **Çeviri:** 492 dolu mesaj kapsamında 204 EN metni farklı Türkçe içerik, 288 özgün sembol/sayı/kontrol veya değişmeyen metin (`ceviri/msbt/SMNP01.csv`).
  - `0x1A` kaçış dizileri `[[n]]` yer tutucularıyla korundu; token ve satır sonu farkı 0.
  - Çeviri makine destekli üretildi.
- **Fontlar:** `mj2d00_MessageFont_32_I4.brfnt` ve `mj2d01_marioFont_64_IA4.brfnt`
  içine `ç, Ç, ğ, Ğ, ı, İ, ö, Ö, ş, Ş, ü, Ü` glifleri eklendi. `numberFont` (i glifi yok) ve `PictureFont`
  (RGBA8) atlandı.
- **Riivolution yaması:** `yama/riivolution/SMNP01.xml` + 5 dil × (`Message.arc` + 2 font)
  = **15 ana dosya**. Diller: EngEU, FraEU, GerEU, ItaEU, SpaEU.
- **Doğrulama:** CSV'de 492/492 satır, token/satır sonu farkı 0; XML'de 15 dosya mevcut, eksik yok.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Çalışma dosyaları

- Çeviri: `ceviri/msbt/SMNP01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "New SUPER MARIO BROS. Wii [SMNP01]"`

## Font ve üretim regresyonu (2026-12-27)

- Metin fontlarında 12 Türkçe glif, kaynakta var olan kullanılan gliflerin pikselleri ve metrikleri korunarak doğrulandı.
- Üretici önce geçici ağaçta paketleri oluşturur; önceki yamayı topluca silmez. XML en son yayınlanır.
- Bağımsız kaynak, yama, metin, font ve XML denetimi: `python araclar/dogrula.py`.

## Yerel kaynak ve redaksiyon denetimi

- Beş özgün Message.arc dosyasının her biri yalnızca tek wii_mj2d.bmg üyesine sahiptir. Ortak U8 üstverisi, INF1 kayıt üstverisi ve 2.016 bayt MID1 kuyruğu aynı; önceki üretici U8 başlık boyunu yanlış mutlak ofset, DAT1 hizalaması ve sıfır ofsetler eksik yazıyordu. Bunlar özgün biçime göre düzeltildi.
- 19 CSV Türkçe metni düzeltildi (95 fiziksel BMG kaydı). FraEU, GerEU ve SpaEU kaynak mj2d_259 satırında İngilizce/İtalyanca metindeki bir ek kontrol yoktur; üç özel kaynak kontrolü `ceviri/msbt/locale_overrides.csv` aracılığıyla aynen korundu. Önceki yamanın başka BMG mesaj baytları aynı.
- On özgün yerel BRFNT birbirinden farklıdır; önceki üretici EN fontunu diğer dillere kopyalamaktaydı. Her birini kendi gerçek kaynağından yeniden üreterek tüm 2.809 özgün karakter haritalaması, metrik ve glif piksellerini koruyup 114 eksik Türkçe glif ekledik. Bağımsız RFNT çözümleyici tüm özgün atlas dışı değişiklikleri de denetler. Ana mesaj fontlarında kullanılan tüm Türkçe karakterler mevcut.
- Bağımsız araç `araclar/dogrula.py` 2.475 BMG mesajını, 3 yerel override kontrolünü, on fontun 2.809 özgün glif ve 114 yeni glifini, disk FST'sindeki 15 hedefi doğrular: HATA 0. Wii/Dolphin test edilmedi.

## Native arayüz kapsamı incelemesi (önceki 15 hedef)

- Özgün EU/HomeButton2/homeBtn_ENG.arc içindeki 18 I4 metin görseli doğrudan açılıp görüldü: 14 normal İngilizce menü etiketi (Kapat, Wii Menüsü, Sıfırla vb.) ve 4 P1–P4 invariant etiketi; toplam 18 TPL, dört invariant dışında 14 çevrilebilir görsel. HOME menü fontu da ayrı arşiv üyesi.
- Özgün HomeButton2/home.csv ve home_nosave.csv dosyalarının her biri 4 İngilizce istem (8 fiziksel kayıt) içerir, mevcut 15 hedefe dahil değil.
- Özgün beş yerel WiiStrap arşivi ve ayrıca NedEU güvenlik arşivi vardır. İngilizce örnekte 7 native TPL, güvenlik metni ve illüstrasyon adayları bulundu; okunur alanlar ayrı grafik ve yerel format kontrolü gerektirir. Diğer yerel güvenlik ve HOME görselleri bu aşamada değiştirilmedi. Aşağıdaki ikinci batch İngilizce sistem dilindeki eksik metin ve görselleri tamamlar; diğer yerel güvenlik ve HOME kaynaklarına dokunulmadı.

## HOME ve WiiStrap ikinci batch

- Kaynak EN HOME arşivi 18 I4 metin görselinden 14 Türkçe etiket, 4 özgün P1–P4 etiketi; iki UTF-16BE/TAB HOME CSV dosyasında 8 EN istem çevrildi. Diğer dokuz sütun, circled ①② kontrol karakterleri, satır sonları ve diğer baytlar aynen korundu.
- HOME RFNT: özgün 108 haritalama, metrik ve gerçek piksel korunarak 11 eksik Türkçe ve istemlerde kullanılan 2 Latin glif (K/O) eklendi, 14→16 atlas sayfası. Fontun yeni native kopyası U8 sonuna eklendi; eski font verisi ve hedef TPL/offset dışındaki arşiv baytları birebir aynı.
- İngilizce WiiStrap arşivinde yalnız üç kaynak güvenlik metni çevrildi (ht_example_00_E/01_E/02_E). İlk renkli RGB5A3 etikette 15.355 gerçek piksel, iki CMPR etikette 1.679 adet 4×4 blok değişti. Bütün dış alanlar, TPL başlıkları, dört dokunulmayan logo/illüstrasyon ve diğer U8 üyeleri özgün baytlarıyla aynı.
- Yeni CSV: home_labels.csv, home_prompts.csv, strap.csv; yerel üretici ui_native.py ve bağımsız ui_dogrula.py. Önceki 15 yama dosyası bayt bayt aynı kaldı, dört yeni hedefle toplam **19 FST, 8.761.576 bayt**; tam bağımsız HATA 0. İngilizce sistem dilinin HOME/strap kaynakları çevrilmiştir; diğer yerel dilin sistem görsel ve CSV sütunları özgün olarak bırakıldı.
- Kalan ortak Layout/TheEnd ve Layout/timeUp BRLYT içinde BMG'de de bulunan İngilizce başlık/deneme sürümü varsayılan dizeleri görülmüştür. Bunların oyun sırasında BMG tarafından değiştirildiği veya sabit göründüğü cihaz testi yapılmadan kesinleştirilemez; kanıtsız değişiklik yapılmadı. Dolphin/gerçek Wii testi bekleniyor.


## Ortak BRLYT varsayılan metinleri üçüncü batch

- Kaynak FST'deki 63 ortak ve 3 İngilizce Layout ARC: 72 BRLYT, 492 native txt1 pano ve 517 TPL üyesi tarandı. Japonca/Fransızca/Almanca gibi örnek tasarım metinleri ve bozuk örnek glif dizileri gerçek oyun metni olarak varsayılmadı. İngilizce corseClear/gameOver ayrı tek harfli, animasyona bağlı panolardır; Türkçe harf sayısı farklı olduğu için animasyon yerleşimi değiştirilmedi. CLEAR!, NEW!! ve ENEMIES gibi bazı varsayılanlar aynı metin kapasitesi/genişlik sınırı içinde doğrulanamadığından kaynakta kaldı; bunların normal BMG karşılıkları Türkçedir. TPL üye sayısı bir görsel OCR kapsamı iddiası değildir.
- 11 özgün ortak ARC içinde 19 kaynak kanıtlı native varsayılan pano değiştirildi: THE END, TIME'S UP!, iki demo açıklama, teşekkür, sekiz World/Dünya biçimi, iki Your turn! ve dört COIN. BMG'deki anlam korunuyor; teşekkür metninde kaynak pano bütçesi için kısa eşdeğer kullanıldı. Tüm beş Türkçeleştirilmiş yerel RFNT'nin gerçek CWDH ilerleme metrikleri, FINF nominal genişliği ve kaynak pano aralığı toplam yatay sığmayı doğruladı.
- Düzenlenebilir ceviri/layout_defaults.csv; layout_native.py kaynak SHA, pane adı ve UTF-16BE uzunluk/kapasiteyi doğrular. Section/U8 boyutu, offset, animasyon, font seçimi, renkler, konum, satır sayısı, TPL ve hedef dışındaki tüm baytlar özgün. Değiştirilen textStrBytes, gerekli yerlerde textBufBytes (mevcut section sıfır padding içinde) ve gerçek dizeler dışında byte-exact bağımsız denetim layout_dogrula.py ile HATA 0.
- Önceki 19 yama FST dosyası aynen korundu; toplam **30 FST, 10.624.256 bayt**, tüm yama üreticisi ve bağımsız doğrulaması HATA 0. BRLYT varsayılanlarının BMG tarafından oyun sırasında değiştirilmesi veya gerçek Wii/Dolphin görünümü cihaz testi yapılmadan kesinleşmez.

## Beş kaynak dil ile eşlenmiş ortak BRLYT varsayılanları

- 18 ayrı native metin panosu, 9 gerçek kaynak etiketi: Oyuncu Ekle/Çıkar, Başlık Ekranı, YENİ!, HERKES/OYUNU/KAYBETTİ!, Para Avı, Süper Rehber, Kazandın!, BİTTİ!, DÜŞMAN. Fransızca/İtalyanca/İspanyolca bazı varsayılan metinlerin gerçek BMG karşılıkları özgün beş dil kaynağından doğrulandı; ceviri/layout_locale_proofs.csv kaynak dil, indeks ve her dilin tam metnini tutar. Yalnızca boşluk veya kaynak Mode öneki farkı belgelenmiştir. Türkçe metin sığma için kısa anlam eşdeğeri kullanıldı.
- 66 ilgili BRLAN animasyon girdisi native pane adı/tag ofsetlerinden denetlendi: sadece RLVC (vertex renk), RLMC (malzeme renk), RLPA (pano dönüşüm) türleri; tek harfli animasyonlara dokunulmadı. Panoların satır sayısı, UTF-16BE section kapasitesi, beş yerel font CWDH ilerlemesi, konum, animasyon, görsel ve diğer byte’lar kaynakta aynen.
- Önceki 30 hedeften 27’si birebir aynı; 3 mevcut hedefte sadece yeni panoların 8+16+32 gerçek baytı farklı. 5 yeni FST ile toplam 35 FST / 11.045.092 B, 37 ortak native BRLYT pano. Tam bağımsız HATA 0. Ses/müzik/video ve oyun ROM’u aynen; cihaz/Dolphin testi yapılmadı.

## Sıra numarası son ekleri

- pointResultDateFile_29.brlyt içindeki dört kaynak nd panosu, BMG mj2d_282 beş yerel karşılığı doğrulanarak Türkçe sıra noktasına (.) dönüştürüldü. Orijinal sıra sayıları/panoları, font, diğer tüm kaynak baytlar aynen; beş fontta 11,4 piksel ilerleme < 60 piksel pano genişliği. Doğrudan animasyon hedefi bulunmadı. 35 önceki hedef birebir; toplam 36 FST / 11.274.244 B, 41 BRLYT varsayılan pano ve 22 kaynak-dil BMG kanıtı. HATA 0.
- Kalan varsayılanlarda dinamik (tag) belirteçli Fransızca bellek/nesne uyarıları, bozuk örnek glif dizileri, sayılı ve standart kısaltmalı panolar, dil BMG metniyle birebir eşleşmeyen tasarım metinleri ve ayrı karakter animasyonları bulunur. Bu aşamada kanıtsız yeniden yazılmadı. Kumanda hareketiyle nişan alan mini oyun varsayılanı da bu sınırlı ortak menü kapsamının dışında kaldı. TPL/medya ve ROM aynen; cihaz testi bekleniyor.

## Beş özgün dil ile BMG redaksiyonu (2026-12-31)

- 18 BMG CSV kaydı (17 Türkçe redaksiyon + 1 özgün telif satırı restorasyonu), beş dilin gerçek Message.arc üyelerinde kontrol edildi. Özellikle mj2d_77 ve mj2d_78 İngilizcede aynı metni kullanmasına rağmen Almanca kaynakları sırasıyla 1-Ups ve Items ödüllerini belirtiyor; Türkçede ekstra can ve eşya ayrımı geri getirildi. mj2d_60/62'de Fransızca, Almanca, İtalyanca ve İspanyolca kaynaklar Toad'ların bloklara hapsedildiğini doğruluyor. İpucu videoları, harita, kontrol düzeneği, top/nişan ve panel istemleri doğal Türkçe olarak kısaltıldı veya düzeltildi. mj2d_479 telif metni özgün İngilizce boşluğuyla birebir korundu.
- 17 Türkçe kayıt: mj2d_54/60/62/70/73/77/78/82/83/195/383/386/427/428/434/435/439. Sonuç beş yerel dilde 85 metin redaksiyonu, 5 copyright restorasyonu; 495 girişin kaynak anahtarları, satır sayıları, kontrol işaretleri, özgün BMG üstverileri korundu. Aynı oyun-yerel yama_uret.py, mevcut CSV'den çevrimdışı yeniden üretiyor.
- Tam bağımsız dogrula.py: **HATA 0**, 2.475 BMG, 3 locale override, 2.809 özgün font eşleme/ölçü/piksel, 114 ek glif, HOME/strap ve 41 BRLYT panosu; 36 FST hedefi / 11.273.604 B. Ses, müzik, video, oyun ROM'u değiştirilmedi. Wii/Dolphin testi yapılmadı.

## 31.12.2026: animasyonlu EN etiketleri ve raster envanteri

- 517 kaynak TPL (283 SHA256 benzersiz resim) native GX formatlarında açılıp görsel denetlendi; mevcut üç İngilizce WiiStrap metninden başka çevrilebilir raster sözcük bulunmadı. İkonlar, logolar, arka planlar, bölüm resimleri aynı.
- EN corseClear ve gameOver: beş özgün BMG karşılığı, 21 harf konumu, GAME OVER gölge kopyaları dahil 30 pano (27 değişik) ve 126 BRLAN animasyon hedefi denetlendi. PARKUR BİTTİ! / OYUN SONU! kaynak kelime uzunluğu ve boşluklarını, konumları, renkleri, fontları, alt üyeleri ve animasyon baytlarını aynen korur. Beş yerel fontta en büyük ilerleme 50,4 < 55 piksel. Yeni kaynak kanıtı ceviri/layout_animated_proofs.csv; layout_defaults.csv üzerinden yeniden üretilir, layout_dogrula.py bağımsız doğrular.
- 2 yeni EN FST, toplam 38 FST / 11315100 B. HATA 0; ses/müzik/video ve ROM aynı, Wii/Dolphin testi yok.

## Kalıcı font çalışma girdileri (31.12.2026)

Beş yerel dilin iki ana BRFNT kaynağındaki 114 yeni Türkçe glif yerleşiminin yalnız eklenen hücreleri `varliklar/fonts/<yerel>/<font>/Uxxxx.png` altında düzenlenebilir LA (luminance/alpha) PNG olarak saklanır. Native biçim on fontta da IA4=2; hücreler 28×30/31 ve 60×63 pikseldir. Özgün font atlasları kopyalanmadı. 114 PNG ve `glyph_plan.json`, toplam 115 dosya / 153.916 bayt. JSON özgün ve başlangıç üretilmiş font SHA-256, gerçek CMAP değişiklikleri, metrikler, kaynak glif kimliği/metrik/piksel SHA, atlas geometrisi ve glif hücre konumu, düzenlenmeyen tüm native font baytları için maskeli SHA-256 kanıtını içerir.

`araclar/font_assets.py` özgün font ve ortak `brfnt_tr.font_isle` çıktısının sabit yapısını denetler, oyun-yerel PNG maskelerini gerçek native IA4 hücrelerine uygular. Kullanıcı PNG düzenlemesinde LA modunu ve hücre ölçülerini korumalıdır; üst native nibble alfa, alt nibble parlaklık olarak 8-bit düzeyler en yakın 4-bit değere kuantize edilir. Metin/font üretiminde ortak CMAP ve metrik yapısı korunur; `araclar/font_assets_dogrula.py` bağımsız native glif adreslerinden PNG/piksel karşılığını, kaynak donor ve metrik/CMAP bilgisini, düzenlenmeyen tüm font baytlarının hashini denetler. `font_assets.py --bootstrap` sadece ilk, önceki native fontla byte-exact kanıtlı çıkarım içindir, mevcut maskeleri üzerine yazmaz. Normal `yama_uret.py` artık bu kalıcı maskeleri tüketir.

Tam yeniden üretim: 38 FST / 11.315.100 bayt ve XML, önceki Git HEAD ile birebir; tüm kaynak CSV dosyaları da birebir. Bağımsız HATA 0: 2.475 BMG, 3 locale override, 2.809 özgün glif eşleme/metrik/piksel, 114 editable yeni IA4 glif, HOME/strap ve 71 BRLYT panosu. HOME yazı tipi kendi önceki yerel üretim zinciriyle aynen korunmuştur. Wii/Dolphin çalışma zamanı testi yok.

## Kalıcı HOME / kayış grafik girdileri (31.12.2026)

`varliklar/native_system/` altında 30 PNG ve kaynak ispatı manifesti (57.484 B): HOME RFNT 13 yeni I4 hücre ve native GID/metrik/sheet/ROI; 14 gerçek I4 yazı etiketi; üç güvenlik RGB5A3/CMPR metin ROI. Font özgün atlas SHA ve geometrisi, HOME kaynak/çıktı üye SHA, TPL kaynak sınırı, güvenlik kaynak/çıktı TPL SHA/format/ölçü/koordinat/renk biçimi korunur. Yalnız düzenlenmiş metin/glyph alanları saklanır, özgün atlas/çizim/logo/medya kopyalanmaz.

Normal `ui_native.py` üretimi maskeleri tüketir; I4 değerleri 17’nin katı, RGB kayış PNG önceki native kodlayıcıya gider. `python -B araclar/native_system.py --check` dört önceki FST’yi bellekte birebir doğrular. Tam `_uret` geçici dizinde çalıştırıldı: 38 FST + XML, 39 dosya/11.320.177 B byte-byte aynı. Bağımsız `dogrula.py` HATA 0: 2.475 BMG, 114 önceden kaydedilmiş oyun glifi, 108 eski+13 yeni HOME glifi, 15.355 RGB5A3 piksel, 1.679 CMPR 4×4 blok, 71 BRLYT panosu; tüm hedef dışı baytlar aynen. Tek piksel bellek denemesinde HOME iki tipte birer I4 bayt, kayışta bir native RGB5A3 piksel veya bir CMPR bloku değişti. Önceki 114 oyun maskesi, çeviri/yama/XML ve medya değişmedi; cihaz testi yapılmadı.

01.01.2027: Ana BMG tablosundaki 495/495 kayıt EN/TR satır satır incelendi; dört gerçek yerel BMG kaynağındaki 1.980 FR/DE/IT/ES hücresi aynı canonical SMNP01.csv içine alındı. Üretici ve bağımsız `dogrula.py` her yerel hücrenin native metnini birebir kontrol ediyor. Diğer dillerle doğrulanan 9 Türkçe düzeltme (45 fiziksel BMG); hızlı kayıt, kumanda isimleri, topa atlama ve panel yönergesi. Tüm kontrol ve satır sayıları aynen, üç locale override ve fontlar korunuyor. 2.475 native BMG, 114 düzenlenebilir glif, 38 FST/11.315.260 B; bağımsız HATA 0. Diğer grafik/UI tablolarında bu tur kapsam genişletilmedi; cihaz testi bekliyor.
