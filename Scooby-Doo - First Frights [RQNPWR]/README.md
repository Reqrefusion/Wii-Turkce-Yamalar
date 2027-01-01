# Scooby-Doo! First Frights Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Scooby-Doo! First Frights |
| Title ID | `RQNPWR` |
| Bölge | PAL |
| WBFS klasörü | `Scooby-Doo - First Frights [RQNPWR]` |
| Kaynak imaj | `E:\wbfs\Scooby-Doo - First Frights [RQNPWR]\RQNPWR.wbfs` (3730 MiB) |
| Veri dosyası sayısı | 12418 |
| Durum | Kısmi — 1.860 İngilizce metin ve 56 font kopyası Türkçeleştirildi, yerel biçim doğrulaması başarılı; diğer görsel/video/Home kapsamı bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RQNPWR.txt`](../raporlar/dosya-listeleri/RQNPWR.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RQNPWR.xml` ve `riivolution/RQNPWR/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- PAL (RQNPWR) sürümünün özgün `/packfile/packfile.dat` arşivindeki İngilizce (en_GB) dizeler kullanıldı.
- `ceviri/metin.csv`: 1.860 benzersiz İngilizce metnin Türkçe karşılığı; FR/DE/ES/IT sütunları yerel karşılaştırma içindir. 4.642 tablo/anahtar çifti, 78 İngilizce tablo ve 10.940 kaynak metin kullanımı doğrulandı.
- `araclar/yama_uret.py`: PAK dizini, !ZLS/zlib sıkıştırması, UTF-16BE StringTable işaretçileri, anahtar ve havuz yerleşimini yeniden üretir. Paylaşılan sonek dizeler de eksiksiz ayrılır; kontrol işaretleri ve düğme kodları aynen korunur.
- `yama/riivolution/RQNPWR.xml`: Yalnız değişen 106 sıkıştırılmış blok, güncel dizin ve 13.814.114 bayt uzatma. Toplam 155.839.350 baytlık yama, özgün 657.711.200 baytlık arşivin tamamını kopyalamaz.
- 32 UI ve 24 altyazı fontunun CI8 atlasına Ğ/ğ/İ/ı/Ş/ş glifleri işlendi; altı Latin-1 karakter (Ç/ç/Ö/ö/Ü/ü) zaten vardı. Yeni harflerin atlas görüntüsü ve kod noktası ayrı ayrı doğrulandı. Yerel metinlerde kullanılmayan Latin-1 glif alanları kullanıldı; diğer dillerin mevcut metinleri ve kullanılan glifleri korunur. Sayısal HUD fontuna dokunulmadı.

## Kullanım

`yama/riivolution` içeriğini SD karta `riivolution` klasörüne kopyalayın; PAL oyunu Riivolution ile başlatın ve Türkçe seçeneğini etkinleştirin.

## Üretim ve doğrulama

Özgün oyundan yalnız `/packfile/packfile.dat` dosyasını WIT ile çıkarın. Kaynağın SHA-256 değeri:
`0c9f6ca2a8cd69e2d348868be6beb3f86300b0c1d4a4983841355f9baf7431c9`.

```powershell
python araclar/yama_uret.py build --source "<ozgun-packfile.dat>"
python araclar/dogrula.py --source "<ozgun-packfile.dat>"
```

Doğrulama sonucu: HATA 0; 1.384 PAK kaydı, 106 değişen blok,
78 İngilizce tablo, 10.940 kullanım, 1.860 benzersiz metin,
56 font kopyası ve 69 Riivolution dosya aralığı.
Bağımsız kaynak kaydı, tüm diğer yerel kaynak varlıklarını ve yalnız hedef atlas
piksellerinin değiştiğini doğrular. Fiziksel Wii cihaz testi yapılmadı.

## Kalan kapsam

İngilizce StringTable metinleri ve bunları görüntüleyen fontlar tamamlandı. Görsellere gömülü yazılar, video altyazıları ve HomeButton3 öğeleri ayrıca ayrıntılı inceleme beklemektedir. Bu varlıklarda ve ses/müzik dosyalarında değişiklik yapılmadı. Fiziksel Wii testi yapılmadı.

28.12.2026: PAK 502 içinde native English HOME bulundu; 8 EN alan,14 I4 etiket,13 yeni RFNT glif,4 ikon ve diğer 8 dil/üye/ses aynen korundu. 20 kaynak kesin CMPR metin bölgesi: 16 karakter etiketi (4 birebir atlas) +4 Wii güvenlik metni; 21.582 değişen CMPR blok, diğer pikseller ve 3 küçük mip kaynak. 1.384 PAK,112 değişen,78 EN tablo,10.940 EN kullanım/1.860 tekil,56 font+HOME RFNT;74 XML aralığı 156.374.885B HATA0. Paylaşılan oyun dünyası/BIK/ses ve orijinal logo değişmedi.


## Kulüp menüsü native grafik etiketleri (30.12.2026)

- Kaynak PAK 21 clubhouse içindeki tek İngilizce CH_SoundOptionLabels_d ve CH_CostumeBookPageSOLD dokuları çevrildi: Müzik, Konuşma, Efektler, Kahkaha, Altyazılar, Titreşim ve SATILDI. Toplam yedi yerel grafik etiketidir.
- ceviri/clubhouse_graphics.csv dosyasında özgün doku SHA-256 değerleri, yerel piksel koordinatları ve EN/TR metni yer alır. CMPR siyah-beyaz ses ayarı dokusunun beş mip düzeyinde 1.085 blok; CI4 kırmızı damganın dört mip düzeyinde 2.978 indeks değiştirilmiştir. Özgün palet, damganın çevre çizgileri, dış piksel alanları ve başka dokular korunmuştur. Ses/müzik/video kaynakları değiştirilmedi.
- araclar/clubhouse_graphics.py tam yama üretimine entegredir; tek başına çalıştırıldığında yalnız PAK 21, dizin ve XML uzunluk bilgisi mevcut yamada yeniden oluşturulur. araclar/clubhouse_dogrula.py native piksel alanlarını bağımsız okur, yalnız iki doku geri alınmış bellek görünümüyle önceki font/metin doğrulamasını da çalıştırır.
- Tam HATA 0: 1.384 PAK, 112 değişen blok, 78 İngilizce StringTable, 10.940 kullanım / 1.860 benzersiz metin, 56 font ve HOME. 74 XML aralığı, 156.372.922 bayt. Önceki yamalı PAK 21 içinde iki hedef doku dışında tüm baytlar birebir korunmuştur; diğer yama dosyaları değişmedi.
- Türkçe görsel önizleme kontrol edildi. Karmaşık resimli yükleme ekranları, model olarak çizilen menü yazıları ve diğer dekoratif dünya dokuları değiştirilmedi. Wii/Dolphin çalışma testi bekliyor.

## 30.12.2026 kaynak dillerine dayalı metin redaksiyonu

- Fransızca/Almanca kaynakta telsiz görüşmesini bitiren 21 dize düzeltildi ("tamam" yerine "bitti"); 6 normal profil/kayıt/menü metni iyileştirildi. 27 benzersiz metin 157 fiziksel StringTable kaydında değişti; önceki yama ile 28 native PAK blokta yalnız bu İngilizce metinler değişti. Öteki diller, fontlar, HOME, grafik, ses/müzik/video kaynakları korundu.
- Tam üretim ayrı geçici klasörde yapıldı ve doğrulandı; yalnız değişen 11 blok dosyası, dizin, kuyruk ve XML güncellendi. 74 Riivolution aralığı 156.372.955 B; 1384 PAK /112 yamalanan blok, 78 EN tablo, 10.940 kullanım, 1860 benzersiz metin, 56 font + HOME. HATA 0, fiziksel cihaz testi yapılmadı.

## 31.12.2026 kaynak dillerine dayalı diyalog redaksiyonu

- Özgün EN/FR/DE tablo ve anahtar eşleşmesiyle 58 benzersiz sıradan diyalog/menü satırı iyileştirildi; yapay dolgu sözcükleri, hitap, doğal Türkçe, tiyatro terimleri ve telsiz bitişleri düzeltildi. 303 fiziksel StringTable kaydı ve 23 native PAK parçası değişti. Önceki yamaya kıyasla diğer diller, diğer İngilizce kayıtlar, fontlar, HOME, grafikler ve tüm diğer varlıklar birebir korundu.
- Normal üreticiyle ayrı klasörde yeniden üretim, bağımsız denetim ve önceki yamanın kaynak kayıt karşılaştırması başarılı: HATA 0, 74 XML aralığı / 156373197 B. Cihaz testi yapılmadı.

## Düzenlenebilir CI8 ve HOME RFNT glif girdileri

`varliklar/glifler/` iki gerçek TSEFontDescriptor/RenderSprite/CI8 atlas+RGB5A3 palet kaynak-hedef hash grubu (32 UI, 24 altyazı fiziksel font) için iki paletli PNG; ayrıca bir HOME RFNT I4 PNG içerir. 12 benzersiz CI8 hücre 56 fontta 336 fiziksel yeni glif oluşturur; 13 ek HOME glif hücresiyle toplam 25 benzersiz düzenlenebilir hücre. Manifest özgün packfile SHA256, gerçek PAK chunk/key/ofset/boyut, descriptor/sprite/atlas/palet SHA, özgün temel/donor karakter, native slot/frame/koordinat/metric ve descriptor/mapping/frame raw kayıtları, hedef native metrik ve çalışma ROI değerlerini saklar. CI8 PNG'si gerçek palet ile native indeksleri kayıpsız içerir, palet değişmez. HOME maskesi 4-bit alfa ×17 L PNG'dir.

`yama_uret.py` normal üretimde kaydedilmiş CI8 PNG indekslerini kullanır; yalnız önceki altı donor ROI'nin native indeksleri yazılır, mevcut donor-frame alias davranışı korunur. `home_menu.expand_font` artık HOME PNG'deki glifleri/manifestteki gerçek hedef native metrikleri kullanır; sistem Arial rasterizer'ına bağlı glif üretimi gerekmez. Özgün 108 HOME glif, CMAP, bitmap ve metrikleri korunur. Her iki biçim için hücre dışı PNG değişiklikleri reddedilir; native palet, atlas/piksel dışı alan ve diğer font kaynağı baytları korunur.

`python -B araclar/glif_varliklari.py --check` gerçek 56 native font içeren PAK bloklarını ve HOME PAK 502'yi mevcut yamaya kaynak/PNG üzerinden tamamıyla sıkıştırılmış byte eşit yeniden üretir; bağımsız HOME ve ana kaynak doğrulayıcıları da çalıştırılabilir. `--export` mevcut font yamalarından referans çalışma hücrelerini çıkarır, düzenlenmiş girdilerin üzerine yazmaz. Bellek içi düzenleme denemeleri UI, altyazı ve HOME'da yalnız ilgili bir CI8 indeks veya I4 nibble'ı değiştirdi. Tam orijinal arşivler/atlaslar/medya depoya eklenmez; cihaz testi bekliyor.

## Düzenlenebilir HOME ve kulüp menüsü yazı maskeleri

`varliklar/grafikler/` 14 gerçek HOME text-only TPL I4 alfa maskesi, altı CH_SoundOptionLabels_d CMPR yazı bölgesinin sıkıştırma öncesi gri maskesi ve CH_CostumeBookPageSOLD CI4 damga yazısının yalnız ink ROI alfa maskesini içerir: 21 düzenlenebilir PNG. HOME dört özgün ikon ve diğer görsel üyeler aynen korunur. Kulüp damgasının kaynak kırmızı çerçevesi, desen/grunge pikselleri ve paleti PNG'lere kopyalanmaz. `grafik_manifest.json` gerçek kaynak texture/TPL SHA, kaynak ROI ve ink bbox, native header/boyut/format, hedef ve çalışma maskesi hashleri, mevcut beş CMPR ve dört CI4 mip düzeyinin kaynak/hedef SHA ve değişen native blok/indeks kanıtını tutar.

`home_menu.render_label`, `clubhouse_graphics.sound_patch`, `sold_patch` varsayılan üretimde kaydedilmiş PNG girdilerini kullanır. HOME için 4-bit alfa değerleri, CMPR için kaynak-proven dikdörtgenler ve mip yeniden üretimi, CI4 için özgün palet/ink alanları korunur. Sistemdeki TTF ile yeniden rasterleştirme, sadece ilk referans arşivini üretmek için `--export` yolunda kullanılır. `python -B araclar/grafik_varliklari.py --check` PAK 21 ve 502'nin tüm sıkıştırılmış byte'larını mevcut yamaya eşit üretir; bağımsız HOME ve kulüp pixel/exterior doğrulaması HATA 0. `--export` mevcut düzenlenmiş PNG'lerin üzerine yazmaz.

Bellek içi denemede HOME tek I4 nibble; kulüp ses etiketi dokuz CMPR blok (sadece mipteki ilgili ölçekli ROI ile kesişen); SOLD ink düzenlemesi 81 CI4 indeks (sadece dört native ROI sınırı içinde) değiştirdi. Hiçbir yama/kanonik metin/görsel kaynak dosyası değiştirilmedi; cihaz testi bekliyor.

### Düzenlenebilir painted CMPR metin bölgeleri (31.12.2026)

`varliklar/painted_regions/` içinde 8 benzersiz RGBA PNG ve native manifest (90.403 B): dört eş karakter atlasında 16 fiziksel isim etiketi ve gerçek kayış ekranlarında 4 metin ROI, toplam 20 fiziksel bölge. Aynı kaynak ROI, aynı TR, aynı native hedef ROI ve aynı pre-CMPR maskesi birebir olan isim kopyaları ortak PNG kullanır. Her fiziksel PAK 215/331/625/1095/1332 native ve sıkıştırılmış kaynak/çıktı SHA, gerçek chunk key/ofs/size, texture format/offset/ölçü ve native mip kaynak/çıktı SHA, koordinatlar, değiştirilmemiş küçük mip SHA ve ROI hashleri saklanır. Yalnız önceki Türkçe yazı maskeleri alınır; özgün çizim/atlas/medya ve tam kaynak arşiv kopyalanmaz.

Normal `painted_menu.apply_graphics` kaydedilmiş PNG’leri kullanır; `python -B araclar/painted_assets.py --check` beş native chunk ve tam sıkıştırılmış byte dizilerini mevcut yamaya eşit yeniden üretir. Bağımsız `painted_dogrula` 21.582 değişen CMPR 4×4 blok, dış pikseller, texture metadata ve küçük mip byte korunumunu doğrular. Bellekte kayış maskesindeki bir piksel yalnız bir 8-bayt CMPR blok değiştirdi. Tam `dogrula.py` HATA 0: 1.384 PAK,112 değişen,78 İngilizce tablo,10.940 kullanım,1.860 tekil,56 oyun fontu ve 74 XML aralığı. Önceki game/HOME font ve kulüp grafik maskeleri, çeviri/yama/XML ve medya aynen. Cihaz testi yapılmadı.
