# Ghost Squad Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Ghost Squad |
| Title ID | `RGSP8P` |
| Bölge | PAL |
| WBFS klasörü | `GHOST SQUAD [RGSP8P]` |
| Kaynak imaj | `E:\wbfs\GHOST SQUAD [RGSP8P]\RGSP8P.wbfs` (1044 MiB) |
| Veri dosyası sayısı | 9232 |
| Durum | Kısmi — 499 altyazı, 949 gerçek grafik etiketi, 26 RFNT glifi; HATA 0. |
| Aday dosyalar | U8 arşivi (.arc): 16, CSV tablo: 4, metin (txt/xml/json/ini): 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/RGSP8P.txt`](../raporlar/dosya-listeleri/RGSP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RGSP8P.xml` ve `riivolution/RGSP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- İngilizce dil bankasındaki 499 yerel GVR IA4 altyazısı (492 benzersiz kayıt) görsellerle karşılaştırılarak Türkçeye çevrildi. Özgün kayıt başlıkları, indeks, yerleşim, satır sayısı, oklar ve doku boyutları korundu.
- HOME Button 2/3: iki İngilizce CSV tablosunda 16 fiziksel metin alanı, 29 I4 TPL etiket ve iki RFNT fontunda 13'er yeni glif. Sekiz oyuncu simgesi ve diğer dil alanları değiştirilmedi.
- Kaynağa yazmadan sadece gerçek FST yollarında 27 dosya değiştirilir; yama verisi toplam 71.599.216 bayttır. İngilizce oyun dili seçilir.
- `ceviri/` altındaki `caption.csv`, `home*.csv` ve `mode_labels.csv`, `gvx_labels.csv` dosyaları düzenlenebilir. `araclar/yama_uret.py` kaynak dosyaları ve kurulu Arial/Impact/Times New Roman fontlarıyla yama üretir; `araclar/dogrula.py` ayrı çözümleme ile her kaydı, font gliflerini, dosya yollarını ve diğer dillere dokunulmadığını doğrular.
- İngilizce `spr/MODE.gvx` atlasında 60 ayrı RGB5A3 etiketi yerel 4x4 doku bloklarına yeniden işlenmiştir. Kaynak sprite indeksleri, UV koordinatları, boyutlar ve hedeflenen dikdörtgenlerin dışındaki tüm baytlar aynıdır. Diğer dildeki MODE atlasları dokunulmadan bırakılmıştır. 
- İngilizce `spr/GAME_EN.gvx` (121 HUD etiketi) ve `spr/TRAINING_MODE.gvx` (11 eğitim menüsü etiketi) aynı native RGB5A3 biçiminde işlenmiştir. Sarı/gri/mavi durum varyantları, özgün satır sayıları ve grafik konumları korunmuştur. 18 GVX atlasta toplam 855 yerel RGB5A3 grafik etiketi işlenmiştir (ADVERTISE 8, CALIBRATION 10, GAME_EN 121, GAME_EN_ADV 72, MODERANK 71, PARTY 12, RANKING 34, RESULT 59, SELECT 14, TRAINING 36, TRAINING_MODE 11, TUTORIAL 16; CARD 90, ANIME_GAME 137, ENDING 75, GAME_MISSION1–3 15). ENDING rol başlıklarının yanında özgün kişi/karakter adları byte-exact, gerçek DOL referanslarında bulunmayan CARD2/ANIME_GAME___/GAME_ENNNN alternatif atlasları değişmedi. Rütbe rozetleri, sekme alt çizgileri ve hedef alan dışındaki baytlar korunur. 33 döndürülmüş saf yazı etiketi özgün geometrisine döndürüldü; COMMON atlasında 5 gerçek CMPR metni yalnız 820 hedef 4x4 blokta değişti, hedef dışı blok/piksel ve artı simgesi aynen. Karma fotoğraf arka planı, dinamik sayı boşlukları ve kanıtlanmamış ASCII klavye eşlemesi özgün bırakıldı.
- Doğrulama: `HATA 0` (499 altyazı, 29 HOME grafik etiketi, 60 MODE + 855 GVX + 5 CMPR ve 29 HOME grafik etiketi (toplam 949), 26 yeni RFNT glifi, 27 FST hedefi). Dolphin/fiziksel Wii testi henüz yapılmadı.

28.12.2026: 33 karma RGB5A3 sprite etiketi, 855 GVX +60 MODE+5 CMPR+29 HOME =941 etiket. Dinamik sayı alanları/ikonlar/rütbe/çerçeve ve kaynak arka planları bağımsız olarak korundu. 499 altyazı (492 tekil), 26 RFNT glifi, 27 FST HATA0. Fotoğrafla bütünleşik 6 SELECT ve TRAINING görseli ile cihaz testi bekliyor. CSV checkout byte-exact.

8 son izole etiket (6 saat AM/PM,1 rol başlığı,1 sıra): özgün saat sayıları, iki nokta ve Polygon Magic adı piksel birebir, 855 GVX+60 MODE+5 CMPR+29 HOME=949 etiket. Yedi fotoğrafla bütünleşik metin ve iki karma TRAINING çerçevesi temiz donor/backing yokluğunda korunmuş, 27 FST HATA0.


### Standart Wii güvenlik ekranları (30.12.2026)

İki 640x480 ekranı oluşturan 4 native CMPR GVR doku, 3 benzersiz uyarı/4 fiziksel metin alanı. 4.640 değişen 4x4 blok; özgün kumanda/el/ok ve dış baytlar birebir. ceviri/strap.csv düzenlenebilir, araclar/strap.py ve strap_dogrula.py ana zincire bağlı. 27 önceki dosya aynı; 31 FST/71.927.024 B, HATA 0. Diğer donanım ekranları ve medya değişmedi. Cihaz testi bekliyor.

### Duzenlenebilir GVR altyazi girdileri

varliklar/native_captions/ 499 mevcut altyazi icin 745 native IA4 satir ROI L PNG, kaynak SHA/offset/tag/box ve render metrik manifesti. Varsayilan uretici bu maskeleri tuketir, RGSP8P_CAPTION_MODE=generated eski render yolu. Iki korunmus sag simge bolgesi kaynaktan aynen kalir. Kayitli PNG ile tam 10.657.216 B capdat_e.bin byte-exact, native_captions.py HATA 0. Canonical CSV ve yama degismedi; orijinal atlas/medya kopyalanmadi.


### Düzenlenebilir diğer native grafik ve font girdileri

varliklar/rgb_native/ mevcut 60 MODE + 855 GVX RGB5A3 etiketin gerçek native 16-bit kelimelerini 933 metin ROI / 830 benzersiz PNG ile saklar. Kaynak atlas ve hedef SHA, sprite/texture ID, yerel kutu, alt ROI, kaynak ve çıktı piksel SHA kayıtlıdır. Karma etiketlerde yalnız kaynak metin için tanımlanan kutular saklanır; rütbe/sekme/kişi adı/dinamik sayı ve diğer çizim alanları korunur.

varliklar/cmpr_native/ gerçek COMMON CMPR beş etiketi ve dört strap GVR parçasındaki metin kutuları için 12 benzersiz RGBA PNG ve beş native blok dosyası içerir. 9.109 hedef 4x4 bloğun konumu, kaynak/çıktı SHA ve piksel ROI planı mevcuttur. PNG değişmezse gerçek önceki CMPR baytları yeniden kullanılır; düzenlenirse yalnız gerekli bloğun metin alanı native olarak kodlanır, hedef dışı pikseller ve artı simgesi korunur. Orijinal artwork, medya ve tam atlaslar kopyalanmaz.

varliklar/home_native/ 29 fiziksel HOME I4 etiket (15 benzersiz kaynak/çeviri) ve iki RFNT fontun 26 yeni glifini kaynak/target metadata ve native metrik/glyph ID ile 28 benzersiz PNG altında dedup eder. Normal üretici mevcut kayıtlı altyazı maskelerinin yanı sıra bu saved bitmap ve CMPR girdilerini okur; canonical CSV veya eski altyazı varlıklarına dokunulmadı.

python -B araclar/rgb_assets.py, python -B araclar/cmpr_assets.py, python -B araclar/home_assets.py, python -B araclar/yama_uret.py --check (yazmadan tüm 31 payload, manifest ve XML birebir) ve python -B araclar/dogrula.py. Eski yama ve kaynak disk byte-birebir; konsol testi yapılmadı.


### Özgün dil altyazı maskeleri

`varliklar/caption_source_locales/` altı gerçek kaynak dil bankasını (EN/DE/ES/FR/IT/JP), 3.012 fiziksel GVR IA4 kaydını native tag, fiziksel sıra, offset, boyut, kaynak SHA ve header ile saklar. DE/ES/FR/IT bankaları EN ile 499/499 aynı tag sırasındadır; JP 517 kayıt, 499 aynı tag ve 18 özgün JP kayıt. Yalnız kaynakta doğrulanmış saf beyaz altyazı alfa kutuları 2.474 fiziksel kayıt/2.448 benzersiz PNG olarak saklanmıştır. 10 karma simge, 11 beyaz olmayan native kayıt ve 18 yalnız JP kaydı kaynak metadata ile sınırlıdır; hiçbir bilinmeyen görüntü alanı veya tam atlas kopyalanmamıştır. Kaynak PNG’leri özgün diğer dil metinlerinin görüntüleridir, OCR ya da uydurulmuş metin çevirisi değildir. `python -B araclar/caption_sources.py --export` salt kaynak bankalarından üretir, `python -B araclar/caption_sources.py` yeniden hesaplar ve native IA4 baytları ile PNG değerlerini doğrular (HATA 0). Canonical EN/TR CSV ve mevcut yama aynen kalmıştır.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/caption.csv` eski 4 numaralı yapay parçanın 499 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.
