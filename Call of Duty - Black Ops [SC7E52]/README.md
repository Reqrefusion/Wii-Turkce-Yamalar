# Call of Duty: Black Ops Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Call of Duty: Black Ops |
| Title ID | `SC7E52` |
| Bölge | USA |
| WBFS klasörü | `Call of Duty - Black Ops [SC7E52]` |
| Kaynak imaj | `E:\wbfs\Call of Duty - Black Ops [SC7E52]\SC7E52.wbfs` (4358 MiB) |
| Veri dosyası sayısı | 397 |
| Durum | Planlandı — dosya taraması yapıldı, ayrıntılı inceleme bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 29, CSV tablo: 5, metin (txt/xml/json/ini): 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/SC7E52.txt`](../raporlar/dosya-listeleri/SC7E52.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SC7E52.xml` ve `riivolution/SC7E52/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

**Kısmi Türkçe yama.** Özgün İngilizce metinlerin tamamı çıkarıldı; çeviri incelemesi devam ediyor. `raporlar/yerel_durum.json` üretim anındaki kesin inceleme ve fiziksel yama sayılarını, çevrilmeyen veya kapasite/simge kontrolünden geçmeyen kayıtların kaynakta kaldığını gösterir.

- Native v0x1DD `IWffu100` FastFile: tek zlib akışı ve 32 bayt son dolgu; zone başlığı, script string havuzu ve asset tablosu (type 23 localize) ayrıştırıldı. 33 metin içeren FF, 31.646 localize varlığı; 29.035 satır içi dize, 2.611 paylaşılmış değer işaretçisi, 13.598 tekil özgün dize.
- `ceviri/metin.csv`: `key,EN,max_bytes,occ,file,TR`. Türkçe tek baytlı kodlama; `ğ/Ğ/ı/İ/ş/Ş` 0x81/0x8D/0x8F/0x90/0x9D/0x9E, `ç/Ç/ö/Ö/ü/Ü` Latin-1. Native düğme ve diğer kontrol baytları `⟦XX⟧` olarak kaydedilir; gerçek satır sonları, `&&n`, `^n`, printf ve `[{...}]` yer tutucuları birebir korunur.
- Farklı uzunlukta dize, arşivin paylaşılan işaretçi ofsetlerini değiştirmemek için kaynak bayt bütçesini aşamaz. Kısa çeviri kaynak alanına boşlukla tamamlanır ve özgün sonlandırıcı korunur; hazır olmayan veya bütçeyi aşan çeviri kesilmez, kaynak halinde kalır. Üretici bunları denetim raporunda sayar. `--strict` tüm metinlerin hazır olmasını ve sıfır fallback gerektirir.
- SP, MP ve Zombie `code_post_gfx*.ff` içindeki altışar özgün Wii font tablosunda 12 Türkçe karakter bulunduğu doğrulandı. Piksel kaynağı gerçek I8 512×128 `~gamefonts_wii-a` (8×4 tile); altı kullanılmayan Latin-1 glif yuvası Türkçe harflerle yeniden eşlenir. Özgün Türkçe ÇÖÜçöü, diğer gliflerin pikselleri ve ölçüleri korunur. 3 mod × 6 font × 12 Türkçe glif = 216 doğrulanmış tablo girdisi; 108 eksik glif eşlemesi. Render önizlemesi incelendi.
- XML yalnız değişen gerçek FST yollarını (`/dosya.ff`) gösterir. FF sıkıştırma akışı nedeniyle bütün değişen FF dosyası yeniden üretilir; değişmeyen FF dışarıda bırakılır. Orijinal tüm yerelleştirme işaretçileri, zone boyutları, diğer asset verileri, .pak ses/müzik, video ve diğer kaynaklar değiştirilmemiştir. Bu yama DOL/REL program kodunu değiştirmez.

## Yeniden üretme ve doğrulama

Orijinal WBFS'den WIT ile seçmeli `--files '+*.ff'` kullanarak `%LOCALAPPDATA%/Temp/opencode/wii/SC7E52/kaynak/DATA/files/` yoluna çıkartın. `ceviri/manifest.json` yalnız metin içeren gerekli 33 FF'yi ve özgün SHA-256 değerlerini listeler. `araclar/ff_codec.py` yeniden çıkarma aracı mevcut CSV'leri üzerine yazmaz. Mevcut çeviri tabloları kullanılarak:

```powershell
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

Üretim önce tüm CSV SHA-256 değerlerini alır, geçici dizinde çıktı oluşturur ve değerler değişmediyse yayımlar. Bağımsız doğrulayıcı aynı CSV snapshot hash'lerini, gerçek XML yollarını, orijinal FF SHA-256 değerlerini, kaynak ve yeni zone sınırlarını, her değişmeyen baytı, her yerelleştirme alanının kapasitesini ve font tabloları/piksellerini kontrol eder. Çalışma zamanı testi henüz yapılmadı; Wii/Dolphin'de oynanış ve arayüz yerleşimi doğrulanmalıdır.

### 28.12.2026

4.080 / 13.598 metin incelendi ve dolduruldu (3.774 değişen, 306 korunan, 9.518 bekleyen); 11.246 / 29.035 fiziksel metin alanı değişti. 216 glif, 30 FastFile (372.585.760 bayt), bağımsız HATA 0. Cihaz testi bekliyor.

5.080 / 13.598 metin incelendi (4.725 değişen, 355 korunan, 8.518 bekleyen), 14.100/29.035 fiziksel alan değişti; 216 glif, 30 FF 372.583.328 bayt, HATA 0. Git checkout eski yerel çeviri CSV parçalarının özgün LF alanlarını artık birebir koruyor.

6.080/13.598 incelendi (5.559 değişen, 521 korunan, 7.518 bekleyen), 16.430/29.035 fiziksel metin, 216 glif, 31 FF391.556.064B HATA0. O tarihteki CSV checkout birebir.

7.080/13.598 incelendi (6.472 değişen, 608 korunan, 6.518 bekleyen), 18.361/29.035 fiziksel metin,216 glif,31 FF391.556.032B HATA0.

8.080/13.598 incelendi (7.432 değişen,648 korunan,5.518 bekleyen),19.752/29.035 fiziksel metin,216 glif,32 FF411.923.072B HATA0.

9.080/13.598 incelendi (8.415 değişen,665 korunan,4.518 bekleyen),21.383/29.035 fiziksel metin,216 glif,32 FF411.921.184B HATA0.

10.080/13.598 incelendi (9.398 değişen,682 korunan,3.518 bekleyen),22.837/29.035 fiziksel metin,216 glif,32 FF411.920.544B HATA0.

11.080/13.598 incelendi (10.379 değişen,701 korunan,2.518 bekleyen),24.469/29.035 fiziksel metin,216 glif,32 FF411.921.184B HATA0.

13.598/13.598 incelendi (12.706 değişen,892 korunan,0 bekleyen),26.991/29.035 fiziksel metin,216 glif,33 FF422.322.272B. Strict üretim ve bağımsız HATA0. Ana native metin tamamlandı; grafik ve cihaz testi bekliyor.

28.12.2026: 4 İngilizce Wii güvenlik görseli (2 tekil, normal ve EU kopyaları), IWI v11 CMPR 640×480. 4.358 değişen fiziksel doku bloğu; özgün çizimler ve başlık birebir, önceki 33 FF aynen. 37 FST422.936.800B, tam bağımsız HATA 0. Cihaz testi bekliyor.

## Wii HOME menüsü

Yalnız İngilizce standart HomeButton2, HomeButton3 ve ağ bağlantısı HOME arayüzlerine ait 8 özgün FST dosyası işlendi: 17 fiziksel istem, 32 fiziksel (18 benzersiz) I4/I8 grafik etiket, iki RFNT fontunda dörder Türkçe glif. Üç İngilizce arşivin kaynak SHA değerleri önceki doğrulanmış Nintendo SDK kaynaklarıyla eşleşir; yerelleştirilmiş üç arşiv de byte-byte önceki doğrulanmış çıktı ile aynıdır. Diğer tüm U8 üyeleri, özgün font glif/ölçüleri, fiziksel düğme ve oyuncu simgeleri korunmuştur.

Bu diskin HOME CSV biçimi UTF-16BE üzerinde ham `0A` baytlarını `0D0A` olarak genişletir; kaynak tersine dönüşüm ve yeniden genişletme ile byte-byte doğrulandı. Yalnız İngilizce sütunların alanları değiştirildi, diğer bütün ham baytlar ve ①/② belirteçleri aynen korundu. `ceviri/home.csv` ve `home_grafik.csv` düzenlenebilir; `yama_uret.py --home-only` bağımsız üretir, `home_dogrula.py` ve tam `dogrula.py` HATA 0.

Toplam **45 FST hedefi / 423.887.305 bayt** (+950.505 bayt); önceki 33 FF ve 4 güvenlik grafiği byte-byte aynen. Ses, müzik, video, oyun kodu ve oynanış verileri değiştirilmedi. Konsol/Dolphin testi bekliyor.

### 31.12.2026 — Sistem metni redaksiyonu

Özgün İngilizce FastFile kayıtları ve birebir SHA-256 kaynaklarıyla karşılaştırılarak profil oluşturma/adlandırma, kayıt işlemleri, ses ayarı ve bağlantı bildirimlerinde 15 benzersiz Türkçe ifade düzeltildi (8 CSV, 45 fiziksel alan). Yer tutucular ve özgün bayt bütçeleri korundu. Yalnız üç code_post_gfx FastFile çıktısı değişti; diğer FastFile, Wii HOME, güvenlik grafikleri, XML, özgün font pikselleri ve oyun verileri önceki yamayla birebir aynı. Strict üretim, bağımsız doğrulama HATA 0: 13.598 benzersiz metin, 12.706 çevrilen, 892 kaynak korunan, 26.991/29.035 fiziksel alan, 216 Türkçe glif, 33 FF (422.322.272 bayt); toplam 45 FST hedefi / 423.887.305 bayt. Wii/Dolphin testi bekliyor.

## 31.12.2026: Kaynak dil ve sıradan arayüz arşivi

`araclar/dil_karsilastirma.py --export / --check` yalnız 8 yerel özgün UI/ortak FastFile içindeki önceden incelenmiş 164 profil, kayıt, ekran, ses ayarı, bağlantı, hata ve genel menü anahtarını arşivler; görev/silah/oynanış/medya metinleri kapsam dışıdır. Gerçek kaynak SHA, native zone offset, localize kayıt ordinali/anahtarı, pointer sınıfı, sonlandırıcılı ham metin ve kontrol baytları korunur. 492 fiziksel kayıt: 457 inline EN kaydı kanonik CSV ile birebir, 35 native paylaşımlı value pointer metin tahmini yapılmadan ayrı kayıt; 0 kanonik dışı inline. Bu USA diskte denetlenen oyun kaynak dili EN'tir; FST İngilizce kökünü gösterir, HOME/güvenlik görsellerindeki diğer dil adları yeni oyun metin dili kabul edilmez. 5 gerçek HOME CSV/167 alan ayrı SDK tablosunda (10 sütun, network 7) ham UTF16BE 0A→0D0A dönüşümü ve özgün ofsetlerle korunur. `ceviri/dil_kaynak_ui.csv`, `dil_home_fiziksel.csv`, `dil_kaynak.json`: toplam 629 kontrol/işaret konumu. Kaynak zone ve HOME ham alanlarının bayt-eşitliği yeniden doğrulandı; DIL HATA 0. Yeni oyun/medya arşivi çıkarılmadı, mevcut kanonik CSV ve yama değişmedi.

31.12.2026: 32 gerçek native I4/I8 HOME metin maskesi ve 4 tekil RFNT glifi (8 fiziksel) `varliklar/sdk_home` altında düzenlenebilir PNG ve kaynak/ROI/metric/format/sha kanıtıyla saklandı. `home_work.py` girdileri doğrudan kullanır; bağımsız HOME denetimi maskeleri native çıktıdan doğrular. Sekiz mevcut HOME dosyası birebir; cihaz testi ayrı.

## 31.12.2026: Düzenlenebilir oyun fontu ve güvenlik metni girdileri

`varliklar/native_work/plan.json` ve 10 küçük PNG (50.175 B): tek kaynak-identik I8 atlas grubu için 6 ek Türkçe glif (3 gerçek FastFile × 6 font × 6 yeni native eşleme = 108 fiziksel kayıt; mevcut 6 Türkçe glif ayrıca korunur) ve 2 kaynak-identik güvenlik gorseli grubunun 4 CMPR metin ROI maskesi (8 fiziksel). Kaynak FF/IWI SHA, atlas SHA, tüm 6 font tablosu hash ve ofsetleri, eski ve yeni codepoint/metrik/ROI ve donor piksel hash saklanır. Normal `font_native.py` ve `strap.py` gerçek kayıtlı maskeleri tüketir; native font doğrulayıcı 108 fiziksel yeni kaydın tam metriğini ve gerçek I8 glif piksellerini, bağımsız güvenlik doğrulayıcı 4.358 değişen native karo ve tüm dış baytları kontrol eder. `python -B araclar/native_work.py --check` yalnız üç font içeren FF ve dört IWI çıktısını bellekten yeniden üretir, 7 dosya/5.236.864 B önceki sıkıştırılmış payloadlarla byte-exact HATA 0. Diğer FF metinleri/oynanış/medya yorumlanmadı, HOME sdk_home çalışma girdileri, canonical/yama/XML aynen. Orijinal atlas/görsel/medya kopyalanmadı.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/metin.csv`: 13598 kayıt (46 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.
