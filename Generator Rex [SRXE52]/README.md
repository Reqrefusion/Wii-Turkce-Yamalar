# Generator Rex: Agent of Providence Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Generator Rex: Agent of Providence |
| Title ID | `SRXE52` |
| Bölge | USA |
| WBFS klasörü | `Generator Rex [SRXE52]` |
| Kaynak imaj | `E:\wbfs\Generator Rex [SRXE52]\SRXE52.wbfs` (2388 MiB) |
| Veri dosyası sayısı | 206 |
| Durum | Kısmi — ResourceLoc metni, GFX fontları ve HOME; raster/video kapsam dışı. |
| Aday dosyalar | metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SRXE52.txt`](../raporlar/dosya-listeleri/SRXE52.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SRXE52.xml` ve `riivolution/SRXE52/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

USA İngilizce seçildiğinde Türkçeleştirilen yerel ResourceLoc metin ve GFX font yaması. Diskteki özgün WBFS değiştirilmez. Riivolution dosyalarını SD kartın `riivolution/` klasörüne kopyalayın ve Türkçe seçeneğini etkinleştirin.

- `Data.pak` (44.666 kaynak kaydı) ve `Data.dat` karışık ham/zlib 4096 baytlık parça tabloları çözüldü. İki İngilizce ResourceLoc kaynağı 2.396'şar hash/offset girişinden oluşuyor. 1.672 tekil metin, 4.792 çalışma zamanı satırı; 3.284 çalışma zamanı metni değişti. EN/US ve EN/EU farklılıkları, FR/DE/IT/ES yerel karşılıkları ve özgün kontrol etiketleri CSV'de.
- Menü, eşya/upgrade, açıklamalar, görevler ve diyalog altyazılarının bilinen ResourceLoc metinleri yerelleştirildi. Orijinal font test dizileri, marka/karakter adları, teknik işaretler ve gerektiğinde kaynak satırlar korunur.
- 51 yerel GFX kaynağı ve 52 DefineFont3 fontu incelendi. 41 metin fontuna 410 gerekli glif eklendi. ÇĞİÖŞÜçğıöşü her metin fontunda bulunur; kaynak glif dizini, şekil, metrik, kerning ve diğer GFX etiketleri korundu. Eksik karakterler yerel kaynak font vektörlerinden türetildi.
- `hbm/message` içindeki dört İngilizce uyarı, `hbm/layout/ENG` içindeki 14 görsel etiket ve RFNT fontundaki dört eksik karakter tamamlandı. Diğer dil sütunları/varlıkları değiştirilmedi.
- `ceviri/metin.csv`, `ceviri/home.csv` ve `ceviri/home_grafik.csv` düzenlenebilir.
- `araclar/format.py`, `araclar/gfxfont.py`, `araclar/home.py`: kaynak ayrıştırıcı, font ve HOME araçları.
- `araclar/yama_uret.py`: kaynak dosyalar `%LOCALAPPDATA%/Temp/opencode/wii/SRXE52/kaynak/DATA/files` dizininde bulunmalı. Orijinal SHA-256 değerleri kontrol edilir; çıktı önce çalışma klasöründe hazırlanır; çeviri CSV'leri yeniden yazılmaz.
- `araclar/dogrula.py`: bağımsız karma blok çözücü, hash/offset metin tablosu, kaynak/yeni GFX fontları ve sabit glif indisleri, HOME kayıtları, indeks değişiklikleri, arşiv aralıkları, çıktı SHA ve Riivolution yolları doğrulanır. Son test: **HATA 0**.
- `yama/riivolution/SRXE52.xml` ve `SRXE52/files/`: 28 değiştirilmiş arşiv kaynağı ve ayrı StrapReminder için beş yama dosyası. Data.dat sonuna yer değiştiren bloklar eklenir, Data.pak içinde yalnız hedef kaynak ofsetleri değiştirilir. `yama/manifest.json`: bütün kaynak/çıktı hashleri.
- Genel durum **Kısmi**: ResourceLoc metinleri tamamlandı; GFX içindeki sabit/görsel yazılar, diğer dokular ve videolar ayrıca incelenmedi. Ses/müzik ve diğer dil kaynakları değiştirilmedi. Wii/Dolphin gerçek cihaz testi yapılmadı; yapısal doğrulama çalışma zamanı garantisi değildir.

## Bilek kayışı güvenlik ekranı

Gerçek disk yolu: `/StrapReminder/en.tpl`. Yalnız İngilizce TPL seçilerek çıkarıldı. İki RGBA8 (640×480) güvenlik ekranının dört metin dikdörtgeni, `ceviri/strap.csv` ve `araclar/strap.py` ile Türkçeleştirildi. Wii Remote, bilek kayışı, koruyucu kılıf ve bağlantı kancası uyarıları korundu. 55.163 değişen piksel, tüm dış piksel/başlık baytları byte-exact; iki gerçek native önizleme incelendi. 2.457.728 bayt (kaynakla aynı boyut). Data.dat/PAK ve HOME çıktı hashleri değişmedi. Tam bağımsız doğrulama HATA 0 (5 dosya, 9.159.434 bayt). Cihaz testi yapılmadı.

## Native GFX arayüz varsayılan metinleri (29.12.2026)

- 51 Flash_Resource kaynağındaki toplam 228 gerçek DefineEditText kaydı (223 dolu) incelendi. Önceki ResourceLoc ve DefineFont3 yamasının kapsamadığı 111 gerçek sıradan arayüz yazısı 17 GFX içinde Türkçeleştirildi: menüler, ayarlar, düğmeler, duraklatma, kayıt/onarım uyarıları, ilerleme ve eğitim arayüzü. Yerel font kimliği, mevcut Türkçe glif kapsamı, metin uzunluğu sınırları ve sarmalanmayan satırların gerçek font ilerleme/metin alanı genişliği doğrulandı. Kayıtların bir kısmı çalışma anında ResourceLoc ile değiştirilebilir; kaynakta bulunan varsayılan metinler de artık Türkçedir. Dil seçimi anahtarları, kaynak yer tutucular, lisans/telif metni, diğer içerik/medya kapsam dışında bırakıldı.
- `ceviri/gfx_ui.csv` GFX kaynak adı, karakter/font kimliği, düzenlenebilir EN/TR ve özgün DefineEditText alan önekinin SHA256 korumasını içerir. Kontrol belirteçleri, CR/LF, kimlikler, fontlar, alan özellikleri, scriptler, grafik/ses/medya ve seçilmeyen tüm GFX etiketleri birebir.
- `araclar/gfx_ui.py` önceki doğrulanmış `Data.dat.tail` (1.901.400 bayt) dosyasını hiç değiştirmeden, sona yalnız 17 GFX kaydının güncellenen binary akışını ekler. Önceki 28 kayıttan 17'si aynı kaynakların yeni sürümüne yönlendirilir; 44.666 indeksin diğer tüm kayıtları aynen. Önceki indeks ve kuyruk hash ile eksiksiz geri kazanılır. Yeni kuyruk 3.335.729 bayt (+1.434.329); 5 FST hedefi, 10.593.763 bayt.
- Önceki Data.pak SHA256 `1bdbb75302c27a3afaf62310aa163b29e349c65f224d8d9b7fae8519b3b5e805`; önceki kuyruk `97fa3abb935288e5e94e9ffa12acfcc9c73b6a59955590aae9aefca23c0b7a02`. Yeni Data.pak `c3917392be9fdf8bcd42159a539c2dabe4fee10a3593b27d905aa227de7f20c5`; yeni kuyruk `da2a1082ed8504ba6d2ac11f62cb2373285c1dfaecdc30245a555ee807095c7a`. Eski `yama/manifest.json` aynen korunur; yeni `yama/gfx_ui_manifest.json` ekleme/geri kazanım metadata'sı.
- `python -X utf8 -B araclar/yama_uret.py --gfx-ui-only` yalnız GFX katmanını yeniden üretir; `python -X utf8 -B araclar/dogrula.py --gfx-ui-only` ve `python -X utf8 -B araclar/gfx_ui_dogrula.py` bağımsız yeni katman denetimleri. Tam `python -X utf8 -B araclar/dogrula.py` önceki ResourceLoc 4.792 satır, 3.284 değişiklik, 410 glif/41 font, HOME ve iki güvenlik ekranını da doğrular. HATA 0. Cihaz/Dolphin testi yapılmadı.

## Statik GFX etiket denetimi

- 51 Flash_Resource içindeki 25 native DefineText kaydı yeniden çözüldü: 12 geliştirici menüsü, 4 lisans/telif satırı, 8 düğme/sembol ve 1 sıradan yükseltme etiketi. Yalnız `upgrademenu~upgrade_menu_wii_flash` #51 `NANITES:` → `NANİT:` çevrildi; miktar etiketi Türkçede tekil, mevcut ResourceLoc'taki Nanit terimiyle uyumlu. Native font #11'in mevcut İ glifi kullanılır; 7-bit glif indeksi, 10-bit özgün ilerleme değerleri, RECT/MATRIX, renk, konum, boyut ve bütün diğer etiketler aynen kalır.
- `ceviri/gfx_static.csv`, `araclar/gfx_static.py`, bağımsız `araclar/gfx_static_dogrula.py`; eski GFX veri kuyruğunun 3.335.729 baytı byte-exact, yalnız sonuna 65.314 bayt eklenir; 44.666 indeks kaydından sadece bu kaynağın ofseti değişir. Önceki 111 metin ve 410 glif, HOME ve güvenlik ekranları korunur. Yeni Data.pak SHA256 `58427210198c50dcc9cde2f6e363fdc930d182fadeb91f55ed2760e0447280ff`; yeni kuyruk 3.401.043 bayt, SHA256 `26f50e7db62aef395af44cc3f6795482de8136e516f87af84bcd9aaa617120fe`; toplam 5 FST, 10.659.077 bayt.
- `word`, autosave, gösterge adları taşıyan 24 eşsiz CMPR doku görsel olarak incelendi; sözcük benzeri çizgi efektleri, simgeler ve dişliler gerçek okunabilir etiket değildir. Oyun resmi ve tüm ses/video/müzik kaynakları değişmedi. Tam üretim ve bağımsız doğrulama HATA 0. Wii/Dolphin testi yapılmadı.

## 30.12.2026 ResourceLoc menü/diyalog redaksiyonu

- FR/DE yerel karşılıklarıyla 19 metin (tuş düzeni, mücadele terminolojisi, kayıt/profil bildirimleri ve sıradan diyaloglar) düzeltildi. Önceki yama ile karşılaştırmada yalnız iki İngilizce ResourceLoc üyede, her birinde 20 olmak üzere 40 fiziksel metin değeri değişti; diğer 4752 değer aynı. 26 temel font/GFX üyesinin çalışma zamanı hashleri, 17 ek GFX etiket üyesi ve son statik GFX etiketi kaynak ve önceki yama ile aynıdır. Başka diller, müzik/ses/video ve jenerik alanları değiştirilmedi.
- Tam üretim ve bağımsız doğrulama HATA 0: 1672 tekil, 4792 fiziksel, 3284 kaynak-farklı kullanım; 410 glif/41 font; 111 dinamik +1 statik etiket; 5 FST 10.659.159 B. Önceki HOME ve StrapReminder hedefleri aynen. Data.dat.tail 3.401.125 B SHA256 bbe56249d46ed388d49d8209d49bfdf14e73fe94619089f78dd212a0db5cd5e9; Data.pak SHA256 5f983812c3932ab57c02f973fcb06707d162efbb17b694bbaf234472112c1e7a. Cihaz testi yapılmadı.

## 31.12.2026 ResourceLoc dil redaksiyonu

- Native EN ResourceLoc kayıtları ve FR/DE karşılıklarıyla 12 sıradan arayüz/hikâye ifadesi, toplam 30 fiziksel metin değeri düzeltildi. Süreli mücadele terminolojisi tutarlılaştırıldı; bozuk kayıt ekranında üzerine yazma seçeneğinin anlamı ve Bobo'nun ters anlamlı repliği düzeltildi. `ceviri/metin.csv` içindeki diğer satırlar, etkilenmeyen alanlar, belirteçler, medya ve diğer diller değişmedi.
- Orijinal Data.pak/Data.dat SHA256 ve iki yerel EN tablosundaki 4.792 girdi kontrol edildi. Tam `python -X utf8 -B araclar/yama_uret.py` ve bağımsız `python -X utf8 -B araclar/dogrula.py` **HATA 0**. 1.672 tekil, 3.284 kaynak-farklı fiziksel metin, 410 glif/41 font, 111 dinamik + 1 statik GFX etiketi, HOME 4 uyarı +14 etiket, StrapReminder 4 metin alanı; 5 FST, 10.659.396 B. Yeni Data.pak SHA256 `80543374270be001bfd42427aa60d2210339da2deb677ceb05bfbe8331672d9d`; Data.dat.tail 3.401.362 B SHA256 `0b450ee63a350894f782926501b8253417389939139fe8a319395931048b3f88`.
- Wii/Dolphin cihaz testi yapılmadı; raster ve video kapsamı kısmı olarak kalır.

### Düzenlenebilir native GFX ve grafik girdileri (31.12.2026)

41 DefineFont3 fontunda 410 mevcut eklenti glif yerleşimi / 159 benzersiz düzenlenebilir line/quadratic native outline, 4 HOME RFNT I4 glyph maskesi, 14 HOME I4 label PNG, 4 StrapReminder RGBA8 ROI PNG ve 111 dynamic/1 static native metin layout/source proof `varliklar/native_inputs/` içinde. Kaynak tag/font/bitmap/metric/donor/SHA kanıtları ve sadece gerçek hedef ROI'ler kaydedildi. Normal producer saved vector/PNG girdilerini kullanır; SRXE52_ASSET_MODE=generated eski render. 5 payload + XML + 2 manifest tam staged SHA-birebir; bağımsız HATA=0, 44.666 indeks ve tüm ilgisiz kaynaklar korunur. Canonical CSV ve gerçek yama unchanged; cihaz testi yapılmadı.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/metin.csv` eski 5 numaralı yapay parçanın 1.672 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.
