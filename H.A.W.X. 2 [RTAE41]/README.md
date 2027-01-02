# Tom Clancy's H.A.W.X. 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Tom Clancy's H.A.W.X. 2 |
| Title ID | `RTAE41` |
| Bölge | USA |
| WBFS klasörü | `H.A.W.X. 2 [RTAE41]` |
| Kaynak imaj | `E:\wbfs\H.A.W.X. 2 [RTAE41]\RTAE41.wbfs` (4366 MiB) |
| Veri dosyası sayısı | 7420 |
| Durum | Tamamlandı — `DATA/files/data/ini/english.ccd` (1375 kayıt) Türkçe; Tango_Charlie_360 ve Tango_Charlie_Menu48px TPL/OFF fontlarına 6 Türkçe glif eklendi; 5 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | metin (txt/xml/json/ini): 74, U8 arşivi (.arc): 9, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RTAE41.txt`](../raporlar/dosya-listeleri/RTAE41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RTAE41.xml` ve `riivolution/RTAE41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `DATA/files/data/ini/english.ccd` (derlenmiş dize veritabanı; 1375 kayıt). Biçim: 0x1C bayt başlık (root adı `strings` işaretçisi, kayıt sayısı 1375, tablo ofseti 0x1C), 0x1C'den başlayan 1375 u32 kayıt işaretçisi, 0x1598'den başlayan 1375×44 baytlık kayıtlar (her kayıtta `string`/`id`/`value` dize işaretçileri) ve 0x101ec'den başlayan NUL sonlu cp1252 dize havuzu. `ceviri/strings.csv` (Sira, ID, EN, TR) ile `value` dizeleri çevrildi; havuz yeniden kuruldu ve tüm dize işaretçileri güncellendi (112036 → 113325 bayt). `english.ini` kaynak dosyası yamaya eklenmedi; oyunun kullandığı derlenmiş `.ccd` yamalandı.
- **Kodlama:** Metinler cp1252 tek baytlık; cp1252'de tanımsız altı bayt Türkçe harflere atandı: `ğ`=0x81, `Ğ`=0x8D, `ı`=0x8F, `İ`=0x90, `ş`=0x9D, `Ş`=0x9E. `Ç, ç, Ö, ö, Ü, ü, â, î, û` cp1252/Latin-1 kodlarıyla zaten fontlarda var. TR metinlerde fontlarda bulunmayan `< > [ ] |` karakterleri parantez/eğik çizgiyle değiştirildi.
- **Fontlar:** `DATA/files/data/textures/fonts/` altında 4 font var: `Digital_Hawx_18_italic_bold`, `Digital_Hawx_50_Bold` (yalnız rakam/° içerir, dokunulmadı) ve `Tango_Charlie_360` (TPL 512×188, RGB5A3, fmt 5), `Tango_Charlie_Menu48px` (TPL 1024×588, IA4, fmt 2). `.off` biçimi: 12 bayt başlık + glif başına 17 bayt (`u8` karakter kodu, `u32` x,y,w,h). Her iki Tango fontuna 6 yeni glif (0x81,0x8D,0x8F,0x90,0x9D,0x9E) eklendi: ğ/Ğ = g/G + sentetik breve, ı = fontun noktasız i'si, İ = I + nokta, ş/Ş = s/S + mevcut ç/Ç çengeli. Fontun temel `i` glifi noktasızdı; `i` (0x69) noktalı hale getirildi (böylece ı ile ayrışır). Atlasın altına yeni döşeme satırı eklendi (Tango_360 188→216, TPL 192576→221248 bayt; Tango_Menu48 588→652, TPL 602176→667712 bayt), `.off` kayıtları eklendi.
- **Yama:** `yama/riivolution/RTAE41.xml` + `files/data/ini/english.ccd` + iki Tango `.tpl` + iki `.off` = **5 dosya** (~0,96 MiB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — ccd 1375 kayıt/2572 dize başı, tüm `value` baytları CSV TR ile aynı, tüm işaretçiler geçerli dize başına; iki Tango fontunda 6 yeni kod/glif dolu, eski glifler (bilinçli noktalanan `i` hariç) değişmemiş, TR metinlerdeki tüm baytlar fontta kodlu, XML 5 dosyayı doğru disc yollarıyla listeliyor; **0 hata**.
- Cihaz/Dolphin üzerinde test edilmedi.

## Özgün CCD / INI kaynak dilleri (31.12.2026)

- `ceviri/dil_karsilastirma.csv`: 5 gerçek FST CCD bankasının EN/FR/DE/IT/ES her birinde 1375 eşsiz native metin kimliği, 5500 ek dil değeri. ID, fiziksel sıra, pointer dışı kayıt metadata birebir. Kaynak cp1252 ham metinlerin yeniden kodlanması, pointer ve NUL dize sonları, gerçek boş kayıt (her dilde bir) ve kaynak kontrol/işaret karakterleri korunur. FST'de ayrı JP/NL CCD metin bankası yok.
- `ceviri/dil_ini_korpus.csv`: 5 özgün INI kaynak dosyası farklı kimlik uzayı içerdiğinden CCD'de eşleşme uydurulmadı. 11.631 fiziksel satır, 10.420 atama (EN 1110, FR 2330, DE 2324, IT 2328, ES 2328), tekrar eden anahtarlar özgün konumuyla ayrı. Kaynak bölüm, key/value alanı, yorumlar, boş satırlar, satır sonu ve özgün cp1252 byte dizisinin kayıpsız roundtrip doğrulaması yapılır. Bunlar yalnız kaynak metin envanteridir; yeni çeviri veya oyun içeriği değişikliği değildir.
- `python -B araclar/dil_karsilastirma.py --write` yalnız iki kaynak CSV'sini üretir; parametresiz salt okunur doğrular. Özgün source data/ini ve seçili locale_source/files/data/ini/Italian.ccd, sys/fst.bin kullanılır (--source / --locale-source). Önceki canonical girdiler ve beş payload + XML dahil 8 dosyanın SHA-256 değeri aynıdır; mevcut yama ve ses/müzik/medya değişmedi.

Bu tur kaynak dil denetimi HATA 0; mevcut ve SHA-birebir korunan eski yama için yeniden çalıştırılan tam dogrula.py iki mevcut font kapsamı hatası bildirdi: her iki Tango fontunda 0x3C, 0x3E, 0x5B, 0x5D, 0x7C karakter baytları eksik. Önceki canonical/yama dosyaları değişmemiştir; bu kaynak envanteri turunda font veya çeviri değiştirilmedi.

### Kaynak marker / font bağımsız denetim düzeltmesi

Önceki HATA 2 raporu, mevcut ve değişmeyen özgün kaynak marker'larının tamamını görünür atlas glifi varsayan denetleyiciden kaynaklanıyordu. Native `menumanagers.cpp` değer yükleyicisinde (özgün main.dol SHA-256 d2e874b4e6e7481b1b1871bb95694845d7cd3cb4ea7b44027fd16e67b90cd386) 0x800D233C komutu r22=0x0A ayarlar, 0x800D23AC..0x800D23C8 döngüsü 0x7C (`|`) baytını LF ile değiştirir; 0x800D23D8 işlenmiş değeri kaydeder. Dolayısıyla 20 kaynak pipe bir atlas glifi değildir. DOL adresleri, ham minimal komut baytları ve kaynak dosya/id/value literal'leri `araclar/font_marker_evidence.json` içinde saklanır; tam DOL repo'ya kopyalanmaz.

Diğer dört bayt 0x3C, 0x3E, 0x5B, 0x5D için görünürlük/renderer yorumu kanıtlanmadı. Bunlar özgün dört font OFF haritasında da yoktur; tüm dil kaynaklarında üç tam köşeli-parantez kaydı ve bir tam açılı-parantez kaydı mevcuttur. TR'de bu dört kayıt birebir özgün kaldı. Bunlar açıkça "özgün görüntüleme doğrulanmadı" olarak raporlanır, glif desteği var sayılmaz.

`araclar/font_marker_check.py` yalnız 14 kaynak marker'lı kaydın gerçek EN/TR karakter sırası ve fiziksel konumu birebirken kaynak muafiyetini uygular; yeni, silinen, taşınan marker veya tam özgün literal değişimi hata verir. Diğer yeni eksik görsel glifler hata vermeye devam eder. Native eski OFF kayıtları (her Tango'daki iki özgün '-'/'#' çift kaydı dahil), sıra/metrics/alias, eklenen altı özgün üretim hücresi, bilinçli noktalanan i hücresinin ham byte SHA ve tüm eski atlasın i dışı byte dizisi ayrıca doğrulanır. `python -B araclar/test_font_marker_check.py`: 9 olumlu/olumsuz regresyon testi. Güncel `dogrula.py` yapısal HATA 0 ve dört özgün marker için ayrı görünürlük uyarısı; gerçek cihaz testi değildir. Canonical tablolar, kaynak dil CSV'leri ve beş yama payload + XML dahil 10 dosya SHA-256 birebir.

## Kalıcı native Tango font glif girdileri

`varliklar/tango_glyphs/` altında iki Tango fontunun altışar mevcut Türkçe native kodu (81/8D/8F/90/9D/9E) ve daha önce bilinçli noktalanan i (69) için 14 düzenlenebilir indexed PNG hücresi, bir font_plan.json (15 dosya, 33.272 B) saklanır. Özgün atlas veya medya kopyalanmadı. Özgün prosedürel üretici önce mevcut iki OFF/TPL çıktısıyla byte-birebir doğrulandı, sonra gerçek editlenmiş hücreler çıkarıldı.

Tango_Charlie_360 RGB5A3 için 63 gerçek 16-bit renk/alfa kelimesi, Tango_Charlie_Menu48px IA4 için 53 gerçek byte; PNG palette index → native kelime haritası kayıpsızdır. PNG'ler P (indexed) modunda, özgün palette/alpha tablosu ve hücre ölçüleri aynı kalacak şekilde düzenlenebilir; yeni palette girişi veya geometri tahmin edilmez. Plan gerçek source OFF/TPL SHA-256, eski ordered OFF kayıt SHA'sı ve özgün '-'/'#' çift slotları, donor glif rect/native byte SHA, yedi hücre rect/metrics, baseline edit hücresi SHA ve düzenlenmeyen tüm TPL byte SHA'yı saklar.

Normal `araclar/yama_uret.py` üreticisi artık `font_assets.py` içindeki PNG-native palette girdilerini tüketir; eski prosedürel glif üretimi yalnız ilk bootstrap için ayrıdır. `python -B araclar/font_assets.py` mevcut kaynak ve maskelerden her iki fontu bellekte üretip mevcut OFF/TPL ile karşılaştırır. `python -B araclar/test_font_assets.py` üç test: değişmeyen maskelerde byte-birebir, bellekte tek piksel düzenlemesi yalnız doğal hücre byte'larını değiştirir ve bağımsız checker beklenmeyen maskesiz değişikliği reddeder, palette değişikliği reddedilir. Önceki dokuz marker/native alias regresyon testi de geçer. `dogrula.py` doğrudan native tile adreslerinde düzenlenebilir maskeye uyan byte'ları, özgün ordered alias/metrics ve hücre dışındaki tüm byte'ları ayrı kontrol eder; kaynak marker görünürlüğü uyarısı korunur.

Mevcut iki OFF/TPL, kaynak dil tabloları, canonical CSV ve bütün yama/XML dahil 10 dosya SHA-256 birebir; HATA 0. Yeni punctuation glifi eklenmedi, mevcut yama diskine yazılmadı. Cihaz testi yapılmadı.

## Yükleme ekranı resimleri (02.01.2027)

`data/textures/loading_screens` altındaki 76 İngilizce resim (kumanda şemaları `c_`, `cm_`, `cp_`,
`controller_topmode_e` ve Nunchuk uyarısı `info_e`, geniş ekran eşleriyle) Türkçeleştirildi.

```powershell
python -X utf8 -B araclar/yukleme_ekranlari.py --onizleme <klasör>
```

Etiketler kırpıntı kimliğiyle tanınır; tanınmayan yeni bir etiket için `--etiketler sayfa.png` ile
kutular listelenip `KIMLIK` tablosuna eklenir. Yazı tipi Windows'taki Bahnschrift'tir (yalnız resme çizilir).
Dolphin'de Nunchuk uyarısı Türkçe görüldü; görev içi kumanda şemaları oyunda henüz görülmedi.
