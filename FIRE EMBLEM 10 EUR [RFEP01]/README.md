# Fire Emblem: Radiant Dawn Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Fire Emblem: Radiant Dawn |
| Title ID | `RFEP01` |
| Bölge | PAL |
| WBFS klasörü | `FIRE EMBLEM 10 EUR [RFEP01]` |
| Kaynak imaj | `E:\wbfs\FIRE EMBLEM 10 EUR [RFEP01]\RFEP01.wbfs` (3828 MiB) |
| Veri dosyası sayısı | 14873 |
| Durum | Ana oyun metni tamamlandı; font, HOME ve 42 bölüm başlığı doğrulandı, karma grafik/video ve cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 2, U8 arşivi (.arc): 2, CSV tablo: 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RFEP01.txt`](../raporlar/dosya-listeleri/RFEP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RFEP01.xml` ve `riivolution/RFEP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- Yerel WBFS'den WIT ile 472 mesaj dosyası ve 12 font kaynağı incelendi. İngilizce `e_*.m` ana oyun metinleri içinde 73 dosyanın 11.489 kayıtlık yerelleştirme tabloları çıkarıldı; 10.249 metin kaydı ve 1.240 değiştirilmeden korunan geliştirme/boş/Japonca kayıt var. İngilizce dizindeki Japonca alternatif `e_n*.m` tabloları değiştirilmedi.
- Dil tablolarında 21.051 eşsiz çevrilebilir metin parçası ve 23.452 kullanım bulunuyor. `ceviri/metin.csv` dosyasının yalnızca `TR` sütunu düzenlenir; `[[HEX]]` biçimindeki yerel denetim kodlarının ve fiziksel satır sonlarının sırası korunur. Kaynakla karşılaştırma gerektiğinde yerel Fransızca, Almanca, İtalyanca ve İspanyolca karşılıklar mevcuttur.
- Özgün metin `.m` başlıkları, sıralı anahtar tabloları ve kaynak metinler yerel dosyalarla doğrulandı. Değişen metinler mevcut veri alanının sonuna eklenip yalnızca ilgili anahtarın adresi değiştiriliyor. Çevrilmemiş alanlar orijinal baytlarıyla kalır.
- Native LZ10 ve I4 font biçimi çözüldü. Mevcut Türkçe sesli/ünsüz gliflerin gerçek özel karakter kodları kullanılıyor; ğ, Ğ, ı, İ, ş, Ş için hiçbir yerel mesajda kullanılmayan Shift-JIS kodları seçildi ve 10 metin fontuna gerçek glif maskeleri eklendi. Özgün doku sayfaları ve diğer glifler korunur.
- Güncel doğrulanmış **tam ana metin**: 21.051 / 21.051 kayıt incelendi, 19.993 benzersiz değişiklik ve 1.058 sabit ad/teknik kayıt, 23.452 dolu kullanım / 21.750 değişen kullanım / 8.871 native değişen kayıt. 60 mesaj dosyası + 10 font + 2 HOME + 44 grafik = 116 gerçek disk hedefi, 8.152.529 bayt; **HATA 0**. 1.240 nontext ve 1.378 değişmeyen diğer metin kaydı aynen.
- HOME: 4 İngilizce alan, 14 I4 etiket, 13 RFNT yeni glif ve 4 ikon aynen, 86 diğer U8 üyesi/7 locale korunur. 42 İngilizce bölüm başlığı ve normal/geniş dosya menüsünde 4 saf grafik etiket RGB5A3 formatında yerelleştirildi; 38 diğer dosya menüsü dokusu, TPL başlıkları ve hedef dışı native baytlar aynen.

### Üretim

```powershell
python araclar/yama_uret.py --full
python araclar/dogrula.py
```

Mevcut tüm çeviri parçaları bir anlık görüntü olarak `yama/manifest.json` içinde kaydedilir. Tamamlanmamış satırlar özgün metin olarak kalır; yalnızca tüm satırlar tamamlandığında `python araclar/yama_uret.py --full` komutu tam yama üretir. Güncel yamanın kesin kapsamı, SHA-256 değerleri ve boyutu manifestte yer alır.

Kaynak dosyalar geçici `opencode/wii/RFEP01/alltext/DATA/files` altında salt okunur WIT çıkarımıdır. HOME ve grafik üretimi için yalnız `system/HomeButton/home.csv`, `homeBtn_ENG.cms`, `homeBtn.cms`, `window/title/e_ch*.cms` ve `window/filemenu/filemenu_en{,_w}.cms` seçmeli çıkarılır; kaynak `opencode/wii/RFEP01/gfxsource/files` altında. `araclar/cikar.py` ilk çıkarımda kullanılır; mevcut çevirileri korumak için mevcut CSV'lerin üzerine yazmaz.

Dolphin veya fiziksel Wii üzerinde oynanış/görsel test henüz yapılmamıştır. Ana İngilizce metinler, fontlar, HOME ve saf grafik başlıkları tamamlandı; görsele gömülü Dosya Menüsü/Ekstralar/Veri Yok üç etiketi için temiz kaynak zemin doğrulanmadığı için özgün dokular korundu. `e_ch0000.cms` Japonca yer tutucu olarak aynen. Diğer karma grafik/video ve cihaz testi bekliyor.

### Ek İngilizce menü grafikleri (normal ve geniş ekran)

50 yerelleştirilmiş İngilizce menü CMS arşivi seçmeli incelendi; 191 farklı RGB5A3/RGBA8 görsel doku önizlemesinde gerçek saf metin etiketleri ayrıştırıldı. İlk grup: achieve (toplam deneyim), clearrecord (süre/turlar), jyokyo (zafer/yenilgi/komutan), unitranking (1.–5. sıra), xinfo (eşyalar, yetenek, dönüşüm göstergesi, beceriler, destek, bonuslar, kişisel bilgiler, biyoritim, bağlar). 20 benzersiz etiketin normal/geniş ekran 40 fiziksel kopyası, 10 İngilizce CMS. Başlık, TPL kayıtları, diğer tüm yerel dokular ve iki görüntüde de alfa sıfır olan özgün gizli renk baytları bağımsız denetimde birebir. 374.528 bayt yerel doku alanında 195.258 kaynak baytı değişti. Tüm diğer dil dosyaları/karma resimler/medya korunur.

ceviri/menu_extra.csv (`family=extra1` ve `extra3`, ortak kaynak arşivleri) düzenlenebilir EN/TR ve kaynak/doku SHA değerlerini içerir; araclar/menu_extra.py ve menu_extra_dogrula.py standart tam üretim/doğrulamaya bağlıdır. Kaynak için bu beş menünün _en.cms ile _en_w.cms dosyalarını opencode/wii/RFEP01/menugfx/files/window altına gerçek FST yollarıyla seçmeli çıkarın. Önceki 116 XML yönergesi ve her yama dosyası Git HEAD karşılaştırmasında birebir. Yeni 10 hedef / 2.934.220 bayt, toplam 126 gerçek disk hedefi / 11.086.749 bayt, tam bağımsız HATA 0. Karma parşömen, arayüz bezemeleri, silah/stat ayrıntıları ve diğer medya değiştirilmedi. Cihaz testi yapılmadı.

### Ek menü grafikleri, ikinci grup (IA4/IA8/CMPR)

İngilizce kaynaklarda ek 248 benzersiz CMPR/IA4/IA8/I/CI doku görseli tarandı. 16 fiziksel / 9 benzersiz saf etiket: base Üs Menüsü/Den, fukidasi Sv/CP/Den, ranking Turlar/Süre, onbtlwin Hasar yok/Iska. İlk üç menünün normal ve geniş ekran kopyaları hedeflendi; onbtlwin için diskte yalnızca İngilizce tek arşiv mevcuttur. Geniş fukidasi dokularının kaynak hash'leri farklı olduğundan her biri ayrı doğrulandı. 7 gerçek CMS hedefi, 20.416 bayt yerel doku aralığı, 11.889 değişen kaynak baytı. Alfa sıfır kalan IA4/IA8 pikselleri, boş kalan CMPR blokları, tüm yerel başlıklar ve diğer doku/ham arşiv baytları birebir. Karma parşömen/çizim, teknik silah/stat etiketleri ve diğer medya korunur.

ceviri/menu_extra2.csv kaynak SHA, biçim, aralık, EN/TR içerir; araclar/menu_extra2.py ve menu_extra2_dogrula.py ana üretim zincirine bağlıdır. Kaynak: menugfx/files/window içindeki base_en{,_w}.cms, fukidasi/fukidasi_en{,_w}.cms, ranking/ranking_en{,_w}.cms, onbtlwin_en.cms. Önceki 126 XML yönergesi ve her yama dosyası Git HEAD ile birebir. Toplam 133 gerçek disk hedefi / 12.599.321 bayt, tam bağımsız HATA 0. Bu aşamanın ardından aynı jyokyo arşivlerinde kalan dört grup etiketi üçüncü grupta ele alındı. Cihaz testi yapılmadı.

### Ek menü grafikleri, üçüncü grup (CMPR grup etiketleri)

Jyokyo normal ve geniş ekran arşivleri içindeki 7–10 numaralı saf metin dokuları özgün İngilizce görsellerle doğrulandı: Player → Oyuncu, Enemy → Düşman, Other → Diğer, Partner → Müttefik. 4 benzersiz / 8 fiziksel yerel CMPR etiketi, 3.584 bayt doku alanında 1.600 değişen kaynak baytı. Dört özgün grup renk tonu, boş kalan CMPR blokları, tüm diğer arşiv baytları ve birinci grubun eski üçer etiketi korunur. `ceviri/menu_extra.csv` (`family=extra3`) ve `araclar/menu_extra3.py` ile `menu_extra3_dogrula.py` mevcut ilk grup üretimine bileşik olarak bağlanmıştır. Bağımsız üçüncü grup doğrulayıcısı yalnız dört doku aralığını tersine alır ve önceki birinci grup bağımsız doğrulamasına verir; böylece önceki grafikler de aynı çalıştırmada kontrol edilir.

Git HEAD ile karşılaştırmada önceki 133 hedefin 131 dosyası ve XML baytları aynı; iki jyokyo arşivi açılmış biçimde yalnız ilgili dört doku aralığında değişmiştir (800 bayt/arşiv). Normal 383.496 bayt, geniş 390.548 bayt, toplam yama 133 gerçek hedef / 12.599.613 bayt. Tüm üç grup toplam 33 benzersiz / 64 fiziksel ek grafik etiketi; tam üretim ve bağımsız HATA 0. Oyun içi ses, müzik ve diğer medya dosyaları değiştirilmedi. Cihaz/Dolphin testi yapılmadı.

### Türkçe redaksiyon, ilk grup

46 benzersiz TR parçasında kaynak EN/yerel FR-DE-IT-ES karşılaştırmasıyla anlam ve doğallık düzeltildi (47 kullanım, 46 native kayıt, iki mesaj dosyası). Örnekler: Suspend data → Geçici kayıt, Theater → Sinema, Adv → İler., Boss → Lider; ayrıca kayıt ekranı komutları, terim tutarlılığı ve bazı kelimesi kelimesine çevrilmiş diyaloglar. 21.051 parçanın tamamı için yeni bir dil redaksiyonu tamamlandığı iddia edilmez; bu ilk doğrulanmış gruptur. Eski diğer alanlar, yerel kontrol kodu sıraları ve fiziksel satır sonları aynen; kodlanabilirlik ve satır uzunluğu sınırları kontrol edildi.

Doğrulayıcıdaki eksik CSV anlık görüntü kontrolü düzeltildi: güncel CSV SHA256 değerleri ve TR sözlüğü yayımlanan manifestle birebir eşleşmezse artık HATA 0 vermez. Eski yama üzerinde bu olumsuz test başarıyla hatayı yakaladı; ardından `yama_uret.py --full` ve bağımsız `dogrula.py` HATA 0. Yalnız `Mess/e_common.m` (382.959 B, SHA256 `84a010300cc6562dd5cbeb9ec79f20e583b925cdd6e3629a6b5cd974d9e3b037`) ve `Mess/e_tut.m` (205.855 B, SHA256 `dedeffc8a67d59eaf4bca80d01a02c4f1e2ba68a34c82e947ced84586b005570`) önceki yamadan farklı. Diğer 131 hedef ve tüm önceki font/HOME/menü grafik katmanları birebir. 133 FST hedefi, toplam 12.599.569 bayt; 21.051/21.051 dolu parça, 23.452 kullanım, 21.750 değişen kullanım, 8.871 native değişen kayıt. Ses/müzik/video değişmedi; cihaz testi yapılmadı.

### Kaynak çalıştırılabilir dosya dil yolu denetimi (30.12.2026)

- Özgün main.dol SHA256 d42f5e8f2e818ca586a3b2826dfdc17f97b75987c63a6f337c5ab4df676da30a içindeki iki gerçek yerelleştirme pointer tablosu ve çağrı komutları salt okunur incelendi. Dil indeksi 1 ve 6 aynı mess/e_%s.m yolunu, epilogda ikisi aynı Mess/e_epilogue.m yolunu kullanıyor. Genel mess/%s.m ve Mess/epilogue.m indeksi 0'a ait ayrı kaynak yolu; İngilizce başarısızlığına otomatik geri dönüş olduğu kanıtlanmadı. Bu nedenle Japonca unprefixed tabloların üzerine İngilizce şablon kopyalanmadı.
- İngilizce kaynak referans manifesti 63 adet e_ (e_n hariç) bankın tamamını içeriyor. 11.489 kaydın 1.240 dışarıda bırakılmış kaydında art arda iki ASCII harfli metin yok. 43 adet İngilizce dizindeki e_n* alternatiflerinin 1.847 kaydının tamamı Japonca kardeş n* tablolarıyla aynı anahtara, 1.839'u aynı kaynak bayta sahip (37 dosya tümüyle aynı). İngilizce e_c* ile 1.842 ortak anahtarın yalnız 37'si aynı ham kaynak kaydı; anahtar eşleşmesi çevirinin aynı yerel kontrol/anlamı taşıdığına kanıt değildir. Bu alternatiflerin seçildiği çalışma zamanı senaryosu doğrulanmadığından kaynak Japonca içerik ve kontrol kodları değiştirilmedi.
- Salt okunur tekrarlanabilir kaynak denetimi: python -X utf8 -B araclar/runtime_locale_audit.py (main.dol kaynağı opencode/wii/RFEP01/runtime-audit/DATA/sys/main.dol). Yeni yama verisi yok; bütün 133 FST hedefi, çeviri tabloları, fontlar, HOME, grafik, müzik/ses/video ve metadata mevcut haliyle değişmeden kaldı. Tam bağımsız dogrula.py HATA 0; cihaz testi bekliyor.


### Türkçe redaksiyon, ikinci grup (31 Aralık 2026)

Kaynak EN ve mevcut diğer dillerle karşılaştırılarak 38 benzersiz Türkçe parça (42 fiziksel kullanım, 33 yerel kayıt, 15 mesaj dosyası) doğal Türkçe ve anlam doğruluğu açısından düzeltildi. Örneğin alışveriş ve karşılıklı konuşma kalıplarında “Kaç tane istersin?”, “Nasıl yardımcı olabilirim?”, sözlükte Tormod'a babalık etme ilişkisi, hikâye diyaloglarında özür, teşekkür ve selamlaşma ifadeleri iyileştirildi. 12 CSV parçasında yalnız TR alanı değişti; EN, FR, DE, IT, ES, kimlik, dosya ve anahtar alanları, kontrol kodu dizileri ve fiziksel satır sonu sayıları değişmedi.

Mevcut `araclar/yama_uret.py --full` ile tekrar üretildi; bağımsız `araclar/dogrula.py`: HATA 0, 21.051/21.051 dolu parça, 23.452 dolu fiziksel kullanım, 21.750 farklı kullanım, 8.871 yerel değişmiş kayıt, 1.240 değişmemiş metin dışı kayıt, 1.378 diğer metin kaydı birebir, 60 Türkçe font eklemesi. Toplam 133 gerçek disk hedefi / 12.599.361 bayt. Önceki yamayla karşılaştırmada yalnız 15 Mess dosyası ve manifest değişti; diğer 118 hedef, XML, font, HOME ve menü grafikleri birebir. Yerel cihaz/Dolphin testi yapılmadı; tüm 21.051 parçanın dil redaksiyonu tamamlandı iddiası değildir.

### Düzenlenebilir Türkçe font glifleri (31.12.2026)

- `varliklar/font/` içinde 10 native metin fontunun her biri için altı P2 PGM dosyası (toplam 60); gerçek I4 piksel değerleri 0..15, native glif boyutları. Yalnız yeni Ğ, İ, Ş, ğ, ı, ş maskeleri; orijinal atlas/medya yok. `plan.json` kaynak CMS/LZ10 ve ham font SHA-256, ilk yama ve maske SHA-256, source-donor Unicode, native Shift-JIS kodu, hedef ROI (sayfa,x,y,w,h), orijinal hedef kod kaydı (varsa), CWDH benzeri altı native metrik ve doku geometrisi içerir. İlk maske hash değeri köken notu, düzenlemeyi engellemez; kaynak SHA sabittir.
- `araclar/font_varliklari.py` maskeleri ve planı `araclar/font_tr.py` native üretimine bağlar. Tam üretim `python -X utf8 araclar/yama_uret.py --full`. Bağımsız `araclar/dogrula.py`, tüm eski atlasın ham baytlarını ve hedef dışı tüm native glif kayıtlarını korur, yeni sayfanın tamamını 6 maskeden bağımsız yeniden kurar (ROI dışı sıfır), her metrik/kod ile kaynağı kontrol eder. 10/10 native font yeniden üretimi mevcut LZ10 açılmış verisiyle birebir; mevcut sıkıştırılmış CMS, manifest, XML ve 133 FST/12.599.361 B yama değiştirilmedi; tam HATA 0.

### Düzenlenebilir native menü ve HOME grafik girdileri (31.12.2026)

varliklar/native_graphics_inputs/: 110 fiziksel saf metin TPL/73 benzersiz RGBA PNG (70 RGB5A3,16 RGBA8,14 CMPR,8 IA4,2 IA8), 14 HOME I4 label ve 13 RFNT glyph, kaynak SHA/geometry/metric/ROI, bağımsız native çıktı SHA. Mevcut 60 ana metin fontu PGM ayrı ve aynen. Varsayılan grafik/HOME üreticileri kayıtlı varlıkları kullanır; RFEP01_ASSET_MODE=generated eski render yolunu seçer. Tam ayrı 135 dosya (133 FST + XML + manifest) SHA birebir; HATA 0, 21.051/21.051 segment ve 12.599.361 B payload değişmedi. Karma kaynak grafikler, ses/müzik/video, diğer diller aynen. Cihaz testi yok.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/metin.csv` eski 53 numaralı yapay parçanın 21.051 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.

### Türkçe anlam ve doğallık denetimi (31.12.2026)

`ceviri/metin.csv` içinde İngilizce, Fransızca, Almanca, İtalyanca ve İspanyolca gerçek kaynaklarla karşılaştırılan sıradan menü/sistem ifadelerinden 12, karakter sonsözlerinden 34 benzersiz Türkçe kayıt düzeltildi. Kaynak alanları, satır sonları, yerel denetim kodları ve tüm diğer metinler korundu. Yalnız `Mess/e_common.m` ve `Mess/e_epilogue.m` içindeki 46 fiziksel kullanımı etkileyen değişiklikler yayınlandı. Geçici tam üretim ve yayın sonrası bağımsız denetim HATA 0; 132 diğer yama dosyası/XML bayt düzeyinde aynı, 133 FST / 12.599.253 B. Cihaz/Dolphin testi yapılmadı.


### Kullanıcı çeviri düzenlemelerinin güncellenmesi (01.01.2027)

Beş kullanıcı CSV dosyasının içerik ve SHA-256 değerleri aynen korundu. 433 ana metin, 3 bölüm/dosya menüsü grafiği, 1 HOME, 4 ek menü ve 4 ikinci ek menü TR alanı (445 toplam) yeniden üretildi. İki exact kullanıcı satır kırılımı istisnası özgün 0x0A satır sonuna özgüdür; gerçek hex kontrol sırası korunur, diğer kayıtların LF şartı değişmedi. `2b01dd3e8ecad3b44f2d98c9` için yalnız native çıktıda “için” sonraki satıra kaydırıldı; CSV metni, kelime ve kontrol sırası değişmedi. Native talk/talk_w/system/system_w maksimum yeni genişlikler 387/302/375/292, aynı bölüm özgün sınırları 422/339/458/356. Öbür LF istisnası 318/247/319/251 ve sınırlar 421/333/452/351. İstisnalar iki exact TR SHA ve EN kimliği ile sınırlandı; pozitif ve negatif regresyon kontrolü geçti. Grafik doğrulayıcı kaynak Time/Clear kimliği, native TPL/ROI ve gerçek TR glif görünümünü doğrular; sabit eski Türkçe metin listesi kaldırıldı. Güncel çıktı: 21.051/21.051 dolu segment, 23.452 kullanım, 21.791 farklı kullanım, 8.908 değişmiş native kayıt, 1.240 özgün metin dışı ve 1.341 diğer metin kaydı birebir, 60 Türkçe font eklemesi, 133 FST / 12.597.185 bayt, bağımsız HATA 0. Cihaz testi yok. E: özgün disk kullanılmadı.

## Ara video altyazıları (1 Ocak 2027)

- `Movie/Caption/e_s*.cms` içindeki 121 İngilizce altyazı resmi Türkçe çizildi (`ceviri/altyazi.csv`, `araclar/altyazi.py`). Videoların kendisi değişmedi.
- Çalıştırma: `python -X utf8 araclar/altyazi.py <çıkarılmış files dizini> [--onizleme dosya.png]`; `yama_uret.py` de aynı adımı çağırır.
- Doku genişlikleri yazıya göre değişir (en çok 608 piksel). Oyun içinde henüz görülmedi; `dogrula.py` bu yedi dosyayı denetlemez.

## Sınıf tanıtım ekranı (1 Ocak 2027)

- `intro/*.cms` içindeki 66 sınıf adı ve "Weapon" etiketi resimleri Türkçe çizildi (`ceviri/sinif_adlari.csv`, `araclar/sinif_adlari.py`; adlar oyun metnindeki karşılıklarla aynı).
- Çalıştırma: `python -X utf8 araclar/sinif_adlari.py <çıkarılmış files dizini> [--onizleme dosya.png]`.
- Dolphin 2612'de açılış demosunda sınıf adları Türkçe görüldü. `dogrula.py` bu dosyaları denetlemez.
- Bu ekranda hâlâ İngilizce: "Skill/Def/Res" (metin tablosunda çevrilmemiş).
