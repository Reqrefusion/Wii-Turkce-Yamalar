# Metroid Prime: Trilogy Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Metroid Prime: Trilogy |
| Title ID | `R3MP01` |
| Bölge | PAL |
| WBFS klasörü | `Metroid Prime Trilogy [R3MP01]` |
| Kaynak imaj | `E:\wbfs\Metroid Prime Trilogy [R3MP01]\R3MP01.wbfs` (7732 MiB) |
| Veri dosyası sayısı | 755 |
| Durum | Yerel PAK metin kapsamı tamamlandı: 9.230 benzersiz kayıt incelendi, 46 PAK hedefi HATA 0. Büyük dünya yamaları yerel kaynakla yeniden üretilir; cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 36, metin (txt/xml/json/ini): 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/R3MP01.txt`](../raporlar/dosya-listeleri/R3MP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R3MP01.xml` ve `riivolution/R3MP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- MP1/MP2 PAK (0x00030005) ve MP3/ön menü PAK (v2), STRG v0/v1/v3 yerel biçimleri çözülmüştür. İngilizce yerel dil şeridi Türkçeyle değiştirilir; diğer diller, kontrol imzaları, ses ve çevrilmeyen kaynak üyeleri değiştirilmez.
- 25 küçük/orta PAK seçilerek diskten yalnız gerekli kaynaklar çıkarılmıştır. Toplam 2.216 STRG bankasında 11.958 İngilizce kullanımı, 5.121 benzersiz kayıt (üç boş satır dahil) tespit edilmiştir. MP1, MP2, MP3 ve ön menüye ait bu kapsama büyük dünya PAK dosyaları dahil değildir.
- Büyük dünya dosyaları ikinci aşamada ayrı envanter ve yerel üretimle tamamlanmıştır (aşağıdaki bölüm). Donanım/Dolphin testi yapılmadı; PAK dışındaki grafik/video üzerindeki yazılar bu doğrulamanın kapsamı değildir.
- Kaynaklar E: diskine yazılmadan, araclar/wit/wit.exe extract ile %TEMP%/opencode/wii/R3MP01/kaynak altına çıkarılmıştır.
- python -B araclar/yama_uret.py CSV kayıtlarından native Riivolution dosyalarını oluşturur. python -B araclar/dogrula.py diskin gerçek FST yollarına göre her değişen PAK'ı, STRG içeriklerini, diğer dil kaynaklarını ve değişmeyen üyeleri bağımsız doğrular.


## Doğrulanan küçük PAK Türkçe yaması

- 5.121 benzersiz kayıt (üç boş dahil) incelendi; kaynak metinden farklı 4.089 Türkçe kayıt, 8.334 yerel kullanım. Seçili kaynaklarda bekleyen dolu kayıt yoktur; büyük dünya PAK dosyaları kapsama dahil değildir.
- 20 gerçek FST PAK hedefi, 2.284 değişen yerel üye (2.136 STRG ve 148 FONT/TXTR). 74 font çiftinde 624 Türkçe bitmap glifi eklendi veya boş hedef glif yerine çizildi; Türkçe 12 harf ile â, Â, î. Orijinal doku baytları, gerçek özgün gliflerin pikselleri ve metrikleri, kerning ve paletler aynen korunur; yeni şerit için UV değerleri aynı piksel sınırlarına uyarlanır. Dört yerel font biçiminde görsel örnekler incelendi.
- Yama XML dahil 21 dosya ve 77,046,076 bayt (73.48 MiB). Bağımsız doğrulama: HATA 0. Cihaz/Dolphin testi yapılmadı.

## Büyük dünya PAK arşivleri — yerel birleşik yama

- Kalan 46 PAK arşivi birer birer diskten okunarak bütün PAK envanteri 71'e tamamlandı. Dünya envanterinde 8.504 STRG bankasında 19.922 İngilizce kullanım, 6.153 benzersiz metin bulunur. Önceki küçük katalogla birebir eşleşen 2.044 kayıt yeniden kullanılır; 4.109 yeni kayıt elle incelendi, 4.048'i değiştirildi. Dünya kullanımlarından 13.682'si Türkçeye çevrildi; bekleyen dolu metin yok.
- 26 dünya PAK hedefinde 8.728 değişen üye (8.282 STRG, 223 FONT, 223 TXTR), 223 özgün font örneğinde 2.031 yeni/onarılmış Türkçe bitmap glifi. Kaynak İngilizce kontrol kodları, diğer dil metinleri, özgün glif metrikleri ve piksel verileri, çevrilmeyen diğer kaynaklar korunmuştur.
- Aynı-yuva modu 6.780 üye ve 10.982 Türkçeleştirilen kullanım için 15.827.840 bayt küçük ofset yaması üretir; 1.948 sığmayan üye raporlanır. Bu aşama tek başına tüm dünya yamalarını veya fontları içermez.
- Güvenli birleşik yöntem bağımsız doğrulama ile 25 sığmayan PAK'ı kullanıcının kendi diskinden tam, kesintisiz yerel PAK olarak yeniden oluşturur; MP2/SlideShow.PAK için 9.184 bayt ofset yaması kullanır. WORLD HATA 0 ve COMBINED HATA 0. 4.482.357.312 baytlık tam PAK'lar doğrulama sırasında birer birer üretilip silinmiştir, depoya veya dağıtıma eklenmez.
- Toplam (küçük + dünya): 71 PAK incelendi, 10.720 STRG bankası, 31.880 fiziksel İngilizce kullanım, 22.016 değişen kullanım; 9.230 benzersiz kayıt (3 boş dahil) incelendi, 8.137 kaynak metin Türkçeleştirildi. 46 gerçek PAK hedefinde 11.012 değişen üye, 297 özgün font örneğinde toplam 2.655 Türkçe bitmap glifi. STRG kataloglarında bekleyen dolu kayıt yok.
- Kurulabilir büyük dünya yaması, yerel sahip olunan diskten aşağıdaki komutlarla ayrı oluşturulur. Küçük PAK yaması mevcut yama/riivolution altında kalır. Tam dünya PAK'ları özgün oyun içeriği taşıdığından depoya eklenmez.

    python -B araclar/world_overlay.py --mode inplace
    python -B araclar/world_dogrula.py --mode inplace
    python -B araclar/world_localfull.py --from-inplace

Son komut yerine --from-inplace --verify-only kullanmak disk alanı tüketmeden doğrulama yapar ve üretilen tam PAK'ları siler. Deneysel append modu ayrı tutulmuştur; Wii/Dolphin çalışma testi yapılmadığından varsayılan yöntem değildir. Kurulum ayrıntıları: belgeler/world_overlay.md.


HOME: fe, MP1, MP2, MP3 yerel U8 arşivleri aynı SHA kaynağa sahip. 56 I4 menü etiketi,40 bitmap ileti satırı; 16 oyuncu ikonu,8 fiziksel tuş ikonu,156 diğer üye aynen. Native RFNT ve dış CSV yok. 20 eski PAK +4 HOME =24 depodaki disk hedefi78.429.792B; ayrı 26 yerel dünya hedefi değişmedi. Kompakt PAK ve HOME bağımsız HATA 0, cihaz testi bekliyor.

## Yerel başlık grafiği

Kompakt ön menü/GUI PAK dosyalarında 290 eşsiz CMPR doku görsel olarak denetlendi. Logolar, ikonlar, dekoratif veri görselleri, Japonca sağlık uyarısı ve oyun tarafından kullanılmadığını belirten geliştirme amaçlı örnek yazı değiştirilmedi. `TXTR_PressStart` varlığı MP1/NoARAM.pak ve MP2/NoARAM.pak içinde aynı SHA-256 ile iki fiziksel kopyadır; 25 kompakt PAK içindeki taramada başka kopya bulunmadı. `ceviri/title_native.csv` içindeki özgün PRESS START yazısı START'A BAS olarak iki kopyada yerelleştirildi. Native CMPR 256×32, 342 değişen 4×4 blok/2.164 dolu piksel; köşeli parantezler, doku başlığı ve metin alanı dışındaki bütün bloklar aynen korundu. `title_native.py` mevcut küçük PAK üreticisine, `title_dogrula.py` bağımsız arşiv doğrulayıcısına entegredir. 24 disk hedefi/78.429.792 bayt, 2.286 küçük PAK üyesi. Mevcut STRG, font/HOME ve iki yeni görsel kopya HATA 0; büyük dünya dosyaları bu aşamada değiştirilmedi. Wii/Dolphin testi bekliyor.

30.12.2026: 48 kaynak karşılaştırmalı menü/sistem redaksiyonu, 73 fiziksel kullanım. Yalnız üç kompakt PAK değişti, diğer 21 hedef ve font/grafik birebir. 24 hedef78.429.920 B tam HATA 0. Dünya snapshot artık yalnız gerçek 6.153 girdi satırı ve kaynak özetlerine bağlı; mevcut yerel 6.228 segmentin manifest SHA/ofset/boyut/XML denetimi HATA 0, dünya payloadları değişmedi. Cihaz testi bekliyor.

30.12.2026: 32 EN/FR/DE karşılaştırmalı menü/bağlantı/kayıt/galeri ve harita metni redaksiyonu, 44 fiziksel kullanım. 2044 dünya kaydı ve katalog SHA birebir, 6 kompakt PAK değişti, diğer 18 hedef birebir. 24 hedef 78.429.888 B, 20 PAK/2216 STRG/11958 kullanım/8334 değişen/624 native glif, HOME 4 ve title 2 HATA0. Müzik/galeri metadata, ses/video, oyun mekaniği değiştirilmedi; cihaz testi yok.

31.12.2026: 25 EN/FR/DE kaynak karşılaştırmalı kayıt, tarama, harita, menü ve bağlantı redaksiyonu, 69 fiziksel kullanım. 11 kompakt PAK değişti, diğer disk hedefleri ve XML SHA-256 birebir; 24 disk hedefi/78,429,984 B. Dünya katalog SHA-256 değişmedi. Kompakt native HATA 0, cihaz/Dolphin testi yapılmadı.

### Düzenlenebilir native Türkçe font glifleri (31.12.2026)

- Mevcut depodaki kompakt PAK yamasının 74 fiziksel FONT/TXTR çifti kaynak ve gerçek yama üyeleriyle birebir doğrulandı: 34 benzersiz kaynak FONT+TXTR SHA-256 çifti, 312 farklı eklenmiş/değiştirilmiş native bitmap maskesi (624 fiziksel Türkçe glif). `varliklar/font/` altında yalnızca değişen gliflerin P2 PGM maskeleri, native C4 plane değerleri (biçime göre 0..1, 0..3 veya 0..15) ve `plan.json` içinde kaynak/font/texture SHA-256, gerçek yayımlanan PAK üye hash'leri, kaynak üyenin ID/ofset indeksi, doku/sayfa boyutu, ROI, native katman/metrikler, boş eski hedef kaydı (varsa) ve ilk maske SHA-256 bulunur. Aynı kaynak çifti kopyaları maskeleri paylaşır; kaynak atlas veya medya kopyalanmadı.
- `araclar/font_native.py` artık maskeleri ve metrikleri `araclar/font_varliklari.py` üzerinden tüketir. Bağımsız doğrulayıcı native FONT kayıtları, kerning, eski C4 atlasının tüm byte'ları ve hedef dışı metrik/ROI'leri denetler; yeni doku şeridini maskelerden yeniden kurar, ROI dışı sıfır. 34/34 FONT/TXTR ham yeniden üretimi eski kaynak-temelli native çıktıyla ve gerçek yayımlanan PAK üyeleriyle byte-exact, taşınan padding aynen. Tam kompakt HATA 0; canonical CSV, 24 yama hedefi/XML değiştirilmedi.
- Yerel büyük dünya PAK yamalarının eski fiziksel çıktıları depoda/geçicide mevcut değil. Aynı kaynak FONT+TXTR SHA çiftini kullanan dünya fontları varlıkları aynen tüketir ve doğrular; plan kapsamı dışındaki dünya fontları eski kaynak-temelli native yöntemi kullanmaya devam eder. Bu aşamada büyük dünya maskelerinin tümü çıkarılmış sayılmaz, yeniden PAK üretimi yapılmadı; cihaz testi bekliyor.

31.12.2026: 23 tekil native HOME metin maskesi (24 fiziksel üye × 4 arşiv) ve bir CMPR başlık ROI maskesi, source/ROI/düğme simgesi kanıtıyla `varliklar/graphics_native` altında. Eski dört HOME arşivi ve iki TXTR başlık native üyeleri birebir; var olan font arşivi korunmuştur.

31.12.2026: 45 kompakt kaydın EN/FR/DE gerçek kaynak karşılaştırmalı Türkçe dil redaksiyonu, 115 fiziksel kullanım (51 eşsiz dil varyantı), 65 STRG üyesi ve 12 PAK. Menüler, kayıt ve WiiConnect24 uyarıları, harita/keşif ve Endocoon kayıt açıklaması; kaynak sütunları ve kontrol dizileri aynen. Yalnızca doğrulanan PAK'lar değiştirildi, diğer 13 çıktı (XML dahil), FONT/TXTR ve diğer dil üyeleri byte-eşit. Dünya katalog SHA-256 değişmedi (b3eccca393fd82a35f194a8627abf84f4cbc9d5305aceea8d7aae0e4b19bdce4). Tam bağımsız HATA 0; toplam 24 disk hedefi / 78,431,902 B; cihaz testi yapılmadı.
