# Teenage Mutant Ninja Turtles: Smash-Up Türkçe yama

## Durum
- PAL, Title ID `R2TP41`.
- Kaynak: `E:/wbfs/TMNT - Smash-Up Cowabunga! [R2TP41]/R2TP41.wbfs`, salt okunur.
- `COMMON.PAC` içindeki gerçek `sprinter_text.csv` tablosunda 1.202 kayıt; 1.157 dolu, 45 kaynak boş, 1.012 Türkçe değişiklik. İngilizce PAL (`EU_ENG`) sütunu kullanılır; diğer sekiz dil/sütun ve bütün kimlikler korunur. ON000 kaynakta iki kez geçer, konuma göre korunur.
- Kaynak CSV'deki yanlış çift tırnaklar standart CSV okuyucusuyla 60 sahte kayıt oluşturuyordu. Orijinal satır başlangıçları ve 10 alandan oluşan yerel biçim korunarak düzeltildi. Çeviri çalışma CSV'leri standart UTF-8 BOM CSV'dir.
- Ana menü/diyalog fontu `sprinter_menu_Jkana.brfnt` (`main.dol` içindeki özgün RFNT, IA4) altı yeni Türkçe glif: ğĞıİşŞ. Kaynak dil sütunlarının tamamında kullanılmadığı doğrulanan ¢ £ ¤ ¥ ¦ § tarama kayıtları ve hücreleri yeniden kullanıldı; 186 diğer glifin piksel düzlemi, metrikleri ve kodlaması aynen korunur. DOL boyutu/adresleri ve font dışı tüm baytlar değişmez. On iki Türkçe harfin tamamı desteklenir.
- `COMMON/name.arc/name.brfnt` I8 fontu 192 → 198 özgün/yeni glif, 13 → 14 doku sayfası. Eski 192 glifin piksel ve metrikleri bütünüyle korunur. Numara ve simge fontları olduğu gibi bırakılmıştır.
- Nintendo LZH8 (0x40, iki Huffman kod ağacı) sıkıştırması çözüldü ve aynı özgün kod kitaplarıyla yeniden kodlandı. İç U8 arşivinin diğer 20 üyesi bayt düzeyinde özgün; ses, model, resim, diğer diller değişmez. Biçim referansı: hcs'nin kamu malı [LZH8 açıklaması](https://github.com/hcs64/vgm_ripping/tree/master/decompression/lzh8_cmpdec).
- HOME: kaynakta bayt düzeyinde aynı olan İngilizce menü 0 ve 1 HBM.arc kopyaları doğrulandı. Her kopyada 4 satır × 2 İngilizce sütun (1 ve 8), 14 gerçek I4 grafik etiket, 4 özgün oyuncu simgesi; diğer sekiz dil sütunu aynen korunur. 108 → 121 glif, 14 → 16 doku sayfası; 108 eski glif/metrik aynen, 13 ek glif ve 12/12 Türkçe desteği. Her iki ses üyesi ve diğer ilgisiz arşiv öğeleri bayt düzeyinde özgün.
- Yama dört dosya, toplam 13.855.808 B. `/COMMON.PAC` 4.681.792 B; Riivolution özel `main.dol` hedefi 7.416.640 B; /menu/0/HBM.arc ve /menu/1/HBM.arc her biri 878.688 B.
- Bağımsız `dogrula.py`: HATA 0. Cihaz/Dolphin testi yapılmadı. HOME dışındaki önceden çizilmiş raster etiketler, video ve İngilizce PAL dışı ana metin sütunları kapsam dışıdır; bu yüzden kısmi kapsam.

## Üretim
1. `python araclar/kaynak_cikar.py` ile yalnız gerekli kaynakları geçici dizine çıkar.
2. `ceviri/metin.csv` içindeki yalnız TR alanlarını düzenle. Satır sonları, %d ve kaynak işaretleri korunur.
3. `python araclar/yama_uret.py`
4. `python araclar/dogrula.py`
5. `yama/riivolution/` içeriğini SD kartın `riivolution/` klasörüne kopyala; oyunun dilini İngilizce seç.

### Wii güvenlik ekranları

İngilizce `/menu/0/STRAP.PAC` ve `/menu/1/STRAP.PAC` özgün arşivleri birebir aynı (SHA256 `3d5b8b7af6d06904f5fc6bd411aa7368799baa92014fb2ec5f232c3819ac07b9`). İki iç CMPR 832×456 TPL görselinde gerçek İngilizce yazılar, 4 farklı / 8 fiziksel metin alanı Türkçeleştirildi. 8.801 benzersiz / 17.602 fiziksel native CMPR blok değişti; özgün TPL başlık, tüm hedef dışı piksel blokları, özgün sanat/logolar, U8 dizin yapıları ve diğer 5 animasyon/yerleşim üyesi birebir korundu. Özgün LZH8 Huffman kod kitabı eksik uzunluk/uzaklık simgeleri içerdiğinden yeni yerel kodlayıcı yalnız mevcut simgeleri kullanır, olmayanlarda literal yazmaya döner. Bağımsız LZH8 okuyucusu ve ikinci U8/CMPR denetimi tüm 381.920 açılmış baytı doğruladı. İki çıktı 42.332 B/arşiv ve birebir SHA256 `077083469a031ec943b2f3e3ba1c8703e6a49257fad85b67f962b9d6910617cc`. `ceviri/strap.csv`, `araclar/strap.py`, `strap_dogrula.py` normal üretim ve bağımsız denetime bağlıdır; `kaynak_cikar.py` yalnız iki ek İngilizce dosyayı ayrı geçici alana çıkarır. Önceki 4 hedef ve XML düğümleri birebir; 6 FST hedefi (main.dol özel disk hedefi dahil), 13.940.472 B, tam HATA 0. İki native Türkçe önizleme incelendi; cihaz testi yapılmadı.

### İngilizce metalik menü başlıkları (30.12.2026)

`EXTRA.PAC`, `MAINMENU.PAC`, `MISSION.PAC`, `OPTION.PAC`,
`RESULT_MIS.PAC`, `RULE.PAC` ve `STAGE.PAC` içindeki gerçek
başlık yazıları kaynak görseller üzerinden doğrulandı. MENÜ,
BONUS İÇERİK, GÖREV MODU, SEÇENEKLER, SONUÇ, KURAL AYARLARI
ve ARENA SEÇİMİ: 7 farklı yazı, İngilizce dil başına 9 native
GX RGBA8 TPL dokusu, iki byte-identical İngilizce 0/1 kaynak
kopyasına toplam 18 fiziksel etiket. Asıl metalik renk geçişine
uygun Türkçe font, koyu dış çizgi ve parlak kenar ile özgün
yazı dikdörtgenine sığdırıldı. 41.164 / 82.328 fiziksel native
piksel değişti. Türkçe önizlemeler karşılaştırıldı.

`ceviri/menu_titles.csv`: düzenlenebilir EN/TR ve kaynak
SHA değerleri. `araclar/metal_title.py` özgün RGBA8 çift düzlemini
kullanır; `araclar/metal_title_dogrula.py` bağımsız LZH8 okuyucusu
ile iç/iç içe U8 ve kaynak codebook kontrolü yapar, yalnız
yazı alanlarındaki native piksellerin değiştiğini doğrular.
Piksel dolguları, TPL/U8 başlıkları, animasyon/yerleşim verileri
ve diğer tüm açılmış baytlar aynıdır. Nintendo WFC marka başlığı,
çizimler, diğer dil arşivleri ve ses/müzik/video değişmez.
`kaynak_cikar.py` gereken 14 dosyayı ayrı geçici
`ui_1230/files/menu/0` ve `menu/1` dizinlerine çıkarır.

Önceki altı patch dosyasının SHA değerleri ve XML düğümleri birebir
aynı; 14 ek FST dosyası 6.740.352 B, toplam 20 disk hedefi ve
20.680.824 B. Ana üretim ve bağımsız doğrulama **HATA 0**.
Harflerin ayrı animasyonlandığı GAME OVER/CONTINUE, diğer grafik
menüler ve cihaz/Dolphin testi ayrıca ele alınacaktır.

30.12.2026: 72 EN/FR/DE kaynak karşılaştırmalı UI/dialogue düzeltme; önceki İngilizce 5 kayıt TR. 1017/1202 değişen (45 kaynak boş); yalnız COMMON.PAC 4.681.800 B, 19 diğer hedef exact; 20 FST 20.680.832 B HATA0. Font/DOL HOME/STRAP/title ve medya exact; cihaz testi yok.

### Ek native metalik menü başlıkları (31.12.2026)

- 17 yeni İngilizce menü PAC çiftinde (0/1 asıl kaynaklar birebir), kaynak görsel ve mevcut EU_ENG/TR metin sözlüğü ile doğrulanan 13 tekil başlık / 23 gerçek GX RGBA8 TPL alanı / 46 fiziksel dil kopyası: BONUS OYUNLAR, KOLEKSİYON ODASI, KARAKTER SEÇİMİ, KUPA YAPIMI, KUPA TURNUVASI, KUPA SEÇİMİ, KUPA ODASI, ARKADAŞLARLA DÖVÜŞ, OYUNCU SEÇENEKLERİ, SONUÇ, TURNUVA, KAZANAN KALIR ve SIRAYLA OYNA. Asıl doku metin kutuları, gölge ve metalik görünüm korunarak Türkçe gliflerle yeniden çizildi; her 13 özgün ve gerçek çıktı görseli yan yana incelendi.
- ceviri/menu_titles_ek.csv, parametreli metal_title.py ve bağımsız metal_title_dogrula.py ana üretici ve doğrulayıcıya bağlandı; kaynak_cikar.py yalnız 34 gerekli PAC dosyasını ui_second/files/menu/0 ve menu/1 altına çıkarır. 132.905 native piksel / 265.810 fiziksel değişiklik, TPL başlık/dolgu, iç/iç içe U8 dosya sistemleri, LZH8 özgün kod kitabı, hedef alan dışı ve diğer tüm açılmış baytlar birebir doğrulandı. Eski 20 yamalı payload SHA256 değeri eksiksiz aynı; 34 ek FST 33.070.728 B, toplam 54 gerçek disk hedefi 53.751.560 B. Önceki 18 başlık kopyası dahil toplam 64 fiziksel metalik başlık izi / 348.138 değişen piksel. Ana üretim ve tam bağımsız denetim **HATA 0**.
- Kaynak E: disk, tüm diğer dil varlıkları, animasyon, müzik/ses/video aynen. Ayrı animasyonlu GAME OVER/CONTINUE, kalan grafikler ve cihaz/Dolphin testi kapsamı ayrıdır; oyun kısmi kalır.

### Tekil ek oyuncu seçenekleri başlığı (31.12.2026)

Yedi ek kaynak PAC çifti seçmeli tarandı: LANGUAGE, NEXTSTAGE0, ONLINE, STAGE0, TOURNAMENT2, TROPHYWALL ve WAITROOM. STAGE0 içindeki aynı kaynak TPL SHA-256 ile daha önce LOBBY içinde de doğrulanmış PLAYER OPTIONS başlığı OYUNCU SEÇENEKLERİ olarak yerelleştirildi. İki özdeş İngilizce PAC üzerinde 6222 tekil / 12444 fiziksel değişen piksel; kaynak/shadow ve dış alan, animasyon, diğer tüm içerik, Nintendo WFC markası ve diğer görseller korundu. Native kaynak ve Türkçe çıktı gözle incelendi. Başlık dışındaki STAGE0 içeriği birebir, diğer altı PAC değişmedi. ceviri/menu_titles_uc.csv, mevcut üretici ve bağımsız doğrulayıcı üçüncü kapsamı içerir; kaynak_cikar.py yalnız bu iki gerekli dosyayı çıkarır. 54 önceki payload byte-byte aynı; 56 FST, 57.795.272 B. Cihaz/Dolphin testi yapılmadı.

### Düzenlenebilir native çalışma girdileri (31.12.2026)

- `varliklar/gorsel/title_plan.json` ve 33 kırpılmış RGBA PNG: 66 fiziksel İngilizce menü başlığı. Yalnız Türkçe çizilmiş yazı katmanı saklanır; özgün TPL sanat eseri kopyalanmaz. Kaynak SHA-256, RGBA8 biçimi, başlık bilgisi, ROI ve konumlar kayıtlıdır. Üretici ve bağımsız doğrulayıcı PNG girdilerini kullanır.
- `varliklar/fontlar/glyph_plan.json` ve iki PNG şeridi: 12 yeni Türkçe glif (6 IA4 DOL, 6 I8 ad fontu). Özgün atlas kopyalanmaz; kaynak SHA-256, native hücre konumu, donor metrikleri, biçim ve boyutlar kayıtlıdır. PNG yoğunluk/alfa değerleri 17'nin katları olmalıdır.
- İlgili PNG'ler kendi mevcut boyutları, biçimleri ve native sınırları içinde düzenlenebilir. Yeniden üretim `python araclar/yama_uret.py`, doğrulama `python araclar/dogrula.py`; kaynak tabanlı başlangıç girdilerini dışa aktarma `python araclar/varlik_plan.py` (mevcut PNG'leri yeniler; düzenlemeleri önceden saklayın).
- 56 FST payload ve XML SHA-256 karşılaştırmasında birebir. Diğer özgün glifler, atlas bölümleri, sanat ve medya aynen. Cihaz/Dolphin testi yapılmadı.

### Native kaynak dil karşılaştırması (31.12.2026)

COMMON.PAC içindeki özgün /COMMON/sprinter_text.csv (329.403 B, UTF-8 BOM) 1202 native kayıt ve dokuz gerçek dil sütunu (US_ENG/FRA/SPA; EU_ENG/FRA/ITA/GER/SPA/NED) içerir. 10.818 fiziksel kaynak hücresinin tamamı zaten ceviri/metin.csv içindeki dil sütunlarında eksiksiz saklanır; ayrı metin kopyası üretilmedi. Native ON000 kimliği iki kez kullanılır (349 ve 355 sıra numarası); sıra/kimlik/tekrar numarası ayrıca korunur. Özgün EU_NED yalnız 36 dolu hücre, diğer diller 1154–1157 dolu; boşlar ve diller arası özgün kontrol belirteci farkları aynen işaretlenir, yapay çeviri veya eşleştirme eklenmez.

ceviri/dil_karsilastirma/index.tsv kaynak kayıt sıra, bayt ofseti/uzunluğu, SHA256, özgün boş dil hücreleri ve her dilin gerçek kontrol belirteci dizisini içerir. manifest.json kaynak PAC/CSV SHA, U8 üye envanteri ve dil kapsamını saklar. python -B araclar/dil_karsilastirma.py --check bağımsız LZH8/U8 çözümüyle fiziksel kayıt sınırları, kaynak byte-exact metin, dokuz kanonik dil karşılığı ve mevcut yamada hedef dışı 8 dilin aynen korunmasını denetler. DIL HATA 0. Kaynak metin, TR, grafik ve yama dosyaları değişmedi; diğer görseller, yerleşim ve müzik/ses/video kapsam dışı.

## HOME ve STRAP düzenlenebilir native çalışma girdileri

`varliklar/native_work/plan.json` ve 31 PNG (85.342 bayt): 14 özgün I4 HOME etiketi, 13 RFNT glifi ve 4 kaynak-sınırlı CMPR güvenlik metni alanı; her biri iki gerçek disk kopyasında uygulanır. Gerçek kaynak üye SHA, RFNT GID/metrik/atlas yuvası/ROI, TPL kaynak metin alanı ve kodlama offseti, STRAP kaynak SHA/ROI/stil CSV doğrulaması saklanır. Orijinal arşiv, atlas, ikon ve medya kopyalanmaz. Normal HOME ve STRAP üreticileri kayıtlı PNG/JSON girdilerini kullanır; bağımsız doğrulayıcı native I4/RFNT glif piksel ve metriklerini, CMPR bloklarını ve kaynak dışı tüm baytları denetler. `python -B araclar/native_work.py --check` dört hedefi bellekten yeniden üretir (1.842.040 B, eski çıktıyla byte-exact). Parametresiz komut başlangıç maskelerini tekrar çıkarır; kullanıcı düzenlemelerinin üzerine yazmayın. Önceki 33 metal başlık PNG ve 2 oyun fontu planı, canonical çeviri, yama ve Riivolution XML aynıdır.

Çeviri tabloları: `ceviri/metin.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.
