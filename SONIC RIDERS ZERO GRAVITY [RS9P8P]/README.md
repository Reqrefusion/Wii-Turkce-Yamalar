# Sonic Riders: Zero Gravity Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Sonic Riders: Zero Gravity |
| Title ID | `RS9P8P` |
| Bölge | PAL |
| WBFS klasörü | `SONIC RIDERS ZERO GRAVITY [RS9P8P]` |
| Kaynak imaj | `E:\wbfs\SONIC RIDERS ZERO GRAVITY [RS9P8P]\RS9P8P.wbfs` (3648 MiB) |
| Veri dosyası sayısı | 18 |
| Durum | Kısmi — 20 yerel metin ve font paketi; grafik/video kapsam dışı. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RS9P8P.txt`](../raporlar/dosya-listeleri/RS9P8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RS9P8P.xml` ve `riivolution/RS9P8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Henüz özel bir inceleme notu yok. İlk adım: dosya listesinden çeviri adayı
dosyaları seç, `wit extract` ile çıkar, biçimi çöz ve `belgeler/` altına not al.

## Türkçe yama - yerel üretim

14 İngilizce hikâye arşivi ile FNTE0, FNTE2, FNTE3, FNTE4, FNTEMN ve FNTEUK2 içindeki menü, araç açıklaması, prolog, görev, ağ ve sistem uyarıları çevrilmiştir. 879 farklı dolu kaynak metin, 1 gerçek boş kaynak ve tekrarlı kayıtlar dahil 1.101 fiziksel metin kaydı denetlendi; 982 kayıt gerçekten değişti. Çeviri tabloları ceviri/metin.csv ve ceviri/ek.csv dosyalarındadır.

CVMH/ROFS ISO9660, OOCH yerel sıkıştırma, FONTDATF Unicode glif tablosu, FONTSTLB kontrol kodlu metin ve C4 paletli GVR atlası yerel kaynaktan çözülmüştür. 20 hedef pakette Türkçe 12 glif bulunması doğrulanır. Orijinal gliflerin kimlik, metrik, C4 piksel ve palet verileri korunur; boş hücrelere ek glif çizilir veya aynı boyutlu orijinal hücrelerden alınır. Küçük FNTE0 atlası gerektiği kadar büyütülür. Türkçe glifler görsel olarak da incelenmiştir.

Üretim: araclar/yama_uret.py (WIT ile TEMP'e çıkarılmış yerel Image1.cvm kaynak verisini kullanır). Bağımsız kaynak karşılaştırması: araclar/dogrula.py. HATA 0: 1.629 ISO dizin girdisi, diğer arşiv üyelerinin değişmediği, 20 fontun kaynak kimlikleri/metrikleri/pikselleri, tüm metin değerleri, satır sonu ve yer tutucu kontrol kodları doğrulandı. 3 paket kendi sektörlerinde, 17 paket ek sektörde; gerçek disk hedefi /Image1.cvm ve 5 kompakt parça toplam 376.273 bayt (XML hariç). Image2.cvm ve Image3.cvm değiştirilmez; ses, müzik ve video dosyalarına dokunulmaz.

FGB/GVR içine gömülü görsel menü yazıları, isim girişi alfabe tablosu ve video içi görsel yazılar bu kapsamda değildir. Cihaz/Dolphin yürütme ve görsel yerleşim testi yapılmadı.

- Yama: yama/riivolution/RS9P8P.xml ve RS9P8P/files.

## 29.12.2026 – Sonic Simülatörü, kayıt uyarıları ve isim girişi

Yerel Image1.cvm içindeki daha önce kapsam dışı dört font/metin paketi eklendi: FNT_ME (954 görev, eğitim ve Eggman yorumu), FNTPECE ve FNTPECEUK (78’er kayıt/yükleme uyarısı) ve FNTENM (isim girişi alfabesi). 825 ek benzersiz metin, toplam 1.704 dolu benzersiz kaynak, 2.212 fiziksel kayıt ve 1.926 değişen kayıt. Görev hedefleri, değerlendirme yorumları, eğitim varyantları ve kayıt uyarıları Türkçe; sayısal sabitler ve marka adları aynen. İsim girişinde altı tekrar hücresi ĞğİıŞş harfleriyle değiştirildi; 100/100/9 karakter sayıları ve özgün farklı karakterlerin tamamı korundu.

FONTDATF/FONTSTLB ve GVR C4 üreticisi İngilizce UK paketinin daha uzun yerel GVR ad alanını da tanır. Dört yeni fontta 12 Türkçe karakter desteklenir; özgün glif kimlikleri, metrikleri, piksel verileri ve palet korunur. Önceki 20 paketin açılmış içerikleri SHA256 ile birebir doğrulanır. Görev/kayıt alanlarında statik metin azami genişliği özgün kaynağı aşmaz; fiziksel yerleşim testi yapılmadı. Diğer 1.605 ISO üyeleri ve ses, müzik, video kaynakları aynen. 7 yerinde, 17 ek sektöre taşınan paket; 9 kompakt yama parçası 498.570 bayt. HATA 0.

Kaynak (sadece Image1.cvm) ve yeniden üretim:
```powershell
$repo = (Resolve-Path ..).Path
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\SONIC RIDERS ZERO GRAVITY [RS9P8P]\RS9P8P.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\RS9P8P\source" --overwrite --psel DATA --files '+*Image1.cvm'
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```


### Native Wii güvenlik ekranları (30.12.2026)

STRAP_E.GVRS iki özgün CMPR ekranında 4 fiziksel metin alanı (2 benzersiz uyarı), 3.150 değişen 4x4 blok /19.324 kaynak baytı. Kumanda, el, logo ve çizimler korunur. Düzenlenebilir ceviri/strap.csv ve bağımsız doğrulayıcı ana zincire bağlı; önceki 9 parça birebir, 7 yeni aralık 100.352 B. Toplam 16 aralık 598.922 B, 1.629 ISO girdisi HATA 0. Diğer dil, resim ve tüm ses/müzik/video korunur; cihaz testi bekliyor.

## HOME menüsü: 30.12.2026

Image1.cvm içindeki HBMD.P;1 kaynak paketinin 160..2720 arasındaki 7 dilli UTF-16BE tablosunda 4 İngilizce bildirim Türkçeleştirildi. Yeni 2.720 baytlık home_messages.bin aralığı özgün ses U8 paketinden hemen önce biter; ses/müzik/MIDI ve diğer dil sütunlarının baytları aynen. HBMME.P;1 içindeki 105 üyeli U8 arşivinde 14 I4 metin etiketi ve 13 Türkçe RFNT glifi eklendi; 108 eski glif/metrik, 4 oyuncu simgesi, diğer 86 üye ve kaynak grafik başlıkları aynen. Yeni 112.593 bayt OOCH paketi eski 217.088 baytlık ek alanın sonuna yerleştirildi; eski ek alanın tüm baytları ve önceki 14 diğer yama parçası aynen. Düzenlenebilir ceviri/home.csv ve ceviri/home_labels.csv; araclar/home_native.py, home_dogrula.py ana zincire bağlı. 17 aralık, 714.282 bayt, HATA 0. Tüm 17 parça ve XML yeniden üretimde SHA-256 birebir; cihaz testi yapılmadı.

## Native GVR kayıt ve mağaza etiketleri: 30.12.2026

SAVE2DE.P;1 ve SHOPE.P;1 içindeki iki CI8/RGB5A3 atlasta 10 yalıtılmış kullanıcı arayüzü etiketi (6 kayıt, 4 mağaza) Türkçeleştirildi. Her metin kendi kaynak alfa sınırlarında kaldı; palet, boyut, UV, sayılar, ikonlar, sahne adları ve diğer grafikler aynen. 11.756 değişen indeks. Düzenlenebilir ceviri/ui_labels.csv; araclar/ui_native.py ve ui_dogrula.py ana zincire bağlı. Eski 329.728 baytlık ek alan ve diğer 15 parça birebir; yeni OOCH paketleri 143.935 ve 36.317 bayt. 17 aralık toplam 896.554 B, HATA 0. Müzik, ses, video aynen; fiziksel cihaz/Dolphin testi yapılmadı.

## Sonic Simülatörü durum grafikleri: 30.12.2026

MISSION_E.P;1 / Mission_02_E yerel CI8 atlasında 9 yalıtılmış metin etiketi (tamamlandı, başarısız, süre doldu, haydi, kaçtı, harika, uzman, süper, alıştırma modu) Türkçeleştirildi. Kendi kaynak sprite paleti, alfa sınırı, atlas geometrisi ve renkli/italik düzeyi korunarak 34.549 indeks değişti; Normal etiketi, kalan üç doku, FGB/UV ve diğer içerikler aynen. Toplam 19 grafik etiket / 46.305 indeks. Eski 512.000 B ek alan ve diğer 15 parça birebir; yeni OOCH 128.535 B. 17 yama aralığı 1.025.578 B, HATA 0. Ses/müzik/video değişmedi, cihaz/Dolphin testi yapılmadı.

## Dünya sıralaması ve hayalet yarışı grafikleri: 30.12.2026

NRNK_E.P;1 içindeki 14 yerel RGBA8 menü etiketi (25.189 piksel), 6 CI8 hayalet karşılaştırma etiketi (20.762 indeks) Türkçeleştirildi. Her metin kendi kaynak alfa sınırında; bitişik satırlarda kaynak alfa bileşenlerinin dikiş boyunca temas etmediği ayrıca doğrulanır. Dört diğer doku, araç isimleri, ikonlar, oklar, sayılar, palet, UV ve grafik başlıkları aynen. Toplam 39 etiket / 92.256 piksel veya indeks. Eski 641.024 B ek alan ve diğer 15 parça birebir; yeni OOCH 226.214 B. 17 aralık 1.252.906 B, yerel bağımsız HATA 0. Ses/müzik/video değişmedi, cihaz/Dolphin testi yapılmadı.

## Yarış sonuçları grafikleri: 30.12.2026

WINLOSE_E.P;1 / SurvivalBowl_E içindeki 6 RGB5A3 metin etiketi (Zafer, Yenilgi, Tekrar?, Evet, Hayır, Toplam) Türkçeleştirildi. 9.810 piksel değişti; yeni renk değerleri yalnızca ilgili kaynak spriteın 16 bit renk kümelerinden, alfa sınırı ve geometri aynen. GOAL ayrı doku harf animasyonu/UV kanıtı olmadığından dokunulmadı; karakter portreleri, simgeler, sayaçlar ve diğer grafikler aynen. Toplam 45 etiket / 102.066 piksel veya indeks. Eski 868.352 B ek alan ve diğer 15 parça birebir; yeni OOCH 40.539 B. 17 aralık 1.293.866 B, yerel HATA 0. Ses/müzik/video değişmedi, cihaz/Dolphin testi yapılmadı.

## Görev yükleme ve zaman yarışı grafik etiketleri: 30.12.2026

SURVIVALMESSAGE_E ve TATKT_E içindeki 6 yalıtılmış durum etiketi (HAZIR, DEVRET!, KAÇTI, BAŞLA!, Yeni Rekor!, Olmadı!) ve MST01E..MST16E görev yükleme atlaslarındaki 16 fiziksel Mission etiketi (Görev) Türkçeleştirildi. 18 kaynak paketin CI8 paleti, kaynak etiket alfa sınırları ve kaynak sprite indeks kümeleri doğrulandı. 93.585 yeni indeks; karakter resimleri, konuşma balonları, sayılar, parkur adları, diğer grafik ve UV verileri aynen. Toplam 67 fiziksel grafik etiket, 195.651 piksel/indeks. Eski 909.312 B ek alan ve diğer 15 parça birebir; yeni 18 paket hizalı 499.712 B. 17 yama aralığı toplam 1.793.578 B, HATA 0. Ses/müzik/video değişmedi, cihaz/Dolphin testi yapılmadı.

## Klavye işlev etiketleri: 30.12.2026

KBD_E.P;1 içindeki iki CI8 atlasında Cancel, Symbol, Space işlevleri İptal, Simge, Boşluk olarak Türkçeleştirildi; tuş karakterleri ve eşlemesi, diğer işlevler, palet ve UV aynen. 4.022 yeni indeks; toplam 70 fiziksel grafik etiket /199.673 piksel veya indeks. Eski 1.409.024 B ek alan ve diğer 15 parça birebir; 55.657 B OOCH paket. 17 yama aralığı 1.850.922 B, HATA 0. Ses/müzik/video değişmedi, cihaz/Dolphin testi yapılmadı.

## Ana mod ve seçenek menüleri (MMSEA): 30.12.2026

5.775.104 B MMSEA.P;1 yerel pack yapısında 10 grup, 29 bölüm, 7 GVR üye tablosu / 50 doku ve 22 NGIF model/animasyon bölümü eksiksiz ayrıştırılır; kaynak arşivde ses/müzik/video bölümü yoktur. Doku 27 (grup/bölüm 3, üye 9, filename_153, 0x441a90..0x481ca0) içindeki iki sütun mod, yarış, menü ve eğitim etiketlerinin 31’i Türkçeleştirildi; Drift terimi, kaynak alfa sınırları ve sprite palet indeksleri, 49 diğer doku, modeller/animasyonlar, başlıklar, UV ve diğer tüm kaynak baytlar aynen. 101.991 yeni CI8 indeks, toplam 101 fiziksel grafik etiket / 301.664 piksel veya indeks. Eski 1.466.368 B ek alan ve diğer 15 parça birebir; yeni grafik OOCH 2.201.305 B. 17 aralık toplam 4.052.522 B, bağımsız HATA 0. Cihaz/Dolphin testi yapılmadı.

## Kural, skor ve derece grafik etiketleri (MMSEA): 30.12.2026

MMSEA doku 5/6/7 içindeki 22 yalıtılmış kural, zaman, puan, skor ve derece etiketi Türkçeleştirildi. Normal etiketleri ve yerel sayılar korundu; 26.213 yeni CI8 indeks, kaynak etiket alfa sınırları ve kendi palet indeksleri aynen. Eski MMSEA açılmış arşivine karşı bağımsız fark denetimi yalnızca bu 22 alanın değiştiğini (önceki 31 ana menü etiketi birebir) doğruladı. Toplam 123 grafik etiket / 327.877 piksel veya indeks. Eski 1.466.368 B MMSEA öncesi ek alan ve diğer 15 parça birebir; yeni grafik OOCH 2.192.600 B. 17 yama aralığı 4.044.330 B, HATA 0. Cihaz/Dolphin testi yapılmadı.

## Parkur/eğitim ve kural menüleri (MMSEA): 30.12.2026

MMSEA doku 25/26 içindeki 20 yalıtılmış kural menüsü, eğitim ve parkur türü etiketi Türkçeleştirildi. 47.721 yeni CI8 indeks; her kaynak alfa sınırı ve kendi palet indeksleri, parkur özel adları, GP, kumanda simgeleri ve panel grafikleri aynen. Önceki açılmış MMSEA’ya karşı bağımsız fark denetimi yalnızca yeni 20 alanın değiştiğini doğruladı. Toplam 143 fiziksel grafik etiket / 375.598 piksel veya indeks. Eski 1.466.368 B MMSEA öncesi ek alan ve diğer 15 parça birebir; yeni grafik OOCH 2.182.858 B. 17 yama aralığı 4.034.090 B, HATA 0. Cihaz/Dolphin testi yapılmadı.

## Oyuncu girişi ve etap/görev etiketleri (MMSEA): 30.12.2026

MMSEA doku 12/18 içindeki 24 yalıtılmış metin alanı (6 oyuncu girişi/kumanda bildirimi, 8 Etap, 7 Görev, 3 hikâye/skor etiketi) Türkçeleştirildi. Etap ve görev numaralarının fiziksel orijinal piksel ve yerleşim verisi korunarak yalnızca alfa ile ayrılmış metin öneki değiştirildi. Kumanda START/+ /START-PAUSE adları, simgeler, parkur resimleri, NEW rozeti, palet, UV ve modeller/animasyonlar aynen. 39.809 yeni CI8 indeks. Önceki açılmış MMSEA ile bağımsız fark denetimi yalnızca 24 yeni alanın değiştiğini doğruladı. Toplam 167 fiziksel grafik etiket, 415.407 piksel veya indeks. Eski 1.466.368 B MMSEA öncesi ek alan ve diğer 15 parça birebir; yeni OOCH 2.174.097 B. 17 yama aralığı 4.025.898 B, HATA 0. Cihaz/Dolphin testi yapılmadı.

## Araç türü, durum ve oyuncu menüsü etiketleri (MMSEA): 30.12.2026

MMSEA doku 1/11 içindeki 24 yalıtılmış kullanıcı arayüzü etiketi (14 araç türü/durum, 10 oyuncu menüsü/istatistik) Türkçeleştirildi; 29.322 yeni CI8 indeks. Akrobasi Derecesi metninde +1 kaynak sayısının piksel/yerleşim verisi aynen, karakter isimleri ve portreleri, animasyonlu START COUNT DOWN ve beyaz alfa maskeli Are You Ready?, simgeler, UV ve diğer tüm veriler korunur. Önceki MMSEA’ya karşı bağımsız fark denetimi yalnızca 24 yeni kaynak alfa alanının değiştiğini doğruladı. Toplam 191 fiziksel grafik etiket / 444.729 piksel veya indeks. Eski 1.466.368 B MMSEA öncesi ek alan ve diğer 15 parça birebir; yeni OOCH 2.163.731 B. 17 yama aralığı 4.015.658 B, HATA 0. Cihaz/Dolphin testi yapılmadı.

## Yarış istatistikleri ve kupa seçimi (MMSEA): 31.12.2026

MMSEA doku 2/4/28/29 içindeki 11 kaynakla doğrulanmış, alfa ile yalıtılmış yarış istatistiği, onay, oyuncu ve kupa seçimi grafik etiketi Türkçeleştirildi. 17,343 yeni CI8 indeks; her kaynak etiketin sınırı, kendi paleti, kumanda simgeleri, yarışçı resimleri ve atlas meta verileri aynen. Önceki MMSEA sürümüne karşı bağımsız fark denetimi yalnızca yeni 11 alanı doğruladı. Toplam 202 fiziksel grafik etiketi / 462,072 piksel veya indeks. Eski 1.466.368 B ek alan ön eki ve diğer 15 parça birebir; yeni OOCH 2,159,118 B. 17 yama aralığı 4,011,562 B. Cihaz/Dolphin testi yapılmadı.

## MMSEA_GS menü varyantı: 31.12.2026

Özgün MMSEA_GS.P;1 7 grup, 23 bölüm, 5 GVR tablosu (36 doku) ve 18 NGIF bölümünden oluşur. İngilizce MMSEA ile 12 kaynak doku birebir eşleşti; bunlardan daha önce çevrilmiş 1/2/4/5/6/7 numaralı altı dokuya ait 43 fiziksel metin etiketi aynı kaynak SHA-256, alfa sınırı ve palet indeksleriyle bu varyanta da uygulandı. Yeni çevirili altı doku ana varyant ile byte-exact, 30 diğer doku, tüm modeller/animasyonlar, arşiv başlıkları ve grafik dışı varlıklar aynen. 56.812 yeni indeks; toplam 245 grafik etiketi / 518.884 piksel veya indeks. Önceki 3.627.008 B ek alan aynen, yalnız yeni 1.845.248 B hizalı OOCH ek alanı ve gerekli CVM dizin bilgisi değişti; diğer 15 yama aralığı birebir. Toplam 17 aralık / 5.856.810 B. Bağımsız HATA 0: 1.704 tekil/2.212 fiziksel metin, 1.926 değişen, 24 font; FNTE1 kaynakta üç boş satır olduğundan korunur. Ses, müzik, video değişmedi. Wii/Dolphin testi yapılmadı.

## Özgün CVM kaynak dilleri (31.12.2026)

- `ceviri/kaynak_diller/dil_karsilastirma.csv`: CVM içindeki 135 gerçek native FONTSTLB banka, 2069 EN satır indeksine bağlı. FR/DE/IT/JP/ES her biri 2068 fiziksel kaynak kayıt, iki UK varyantında 146 ek EN-UK değer; toplam 10.486 ek kaynak dil kaydı. 10.457 kaynak değer aynı banka/ordinal ve satır sonundan bağımsız native kontrol zinciriyle eşleşir; 29 farklı kontrol zinciri `dil_kaynak_corpus.csv` içinde yalnız kendi kaynağıyla saklanır. Tahmini eşleme yok. 1705 canonical kimlik (1704 dolu ve 1 boş) eksiksiz bağlıdır.
- Native Unicode glif tablosuyla kaynak 32-bit kelime dizisi, kontrol/satır sonu, sonlandırıcı ve gerçek kaynak pointer ofseti ayrı korunur; ham kelime dizileri kaynağa birebir encode edilir. Banka SHA-256'ları, fiziksel satır indeksleri, dil ve var olmayan banka/özgün boş kayıt ayrımı korunmuştur. FNTE1 tüm dillerde 3 özgün boş kayıt. FNTENM yalnız EN. NL story bankası yok.
- `ceviri/kaynak_diller/dil_home.csv`: özgün HOME kaynağında 4 fiziksel kayıt ve 7 gerçek dil sütunu (JP/EN/DE/FR/ES/IT/NL), 24 ek değer. UTF-16BE kaynak byte dizisi doğrulanır; ses alanı okunmaz.
- `python -B araclar/dil_karsilastirma.py --write` yalnız bu üç kaynak CSV'sini üretir; parametresiz salt okunur doğrular. Dosyalar mevcut EN/TR CSV girişlerinden ayrı alt dizinde tutulur. Önceki canonical tablolar, 17 native CVM yama aralığı/XML dahil 32 dosyanın SHA-256 değeri aynıdır. Mevcut yama, kaynak ses/müzik/video ve medya değişmedi.

## 31.12.2026: Kalıcı düzenlenebilir native çalışma girdileri

`varliklar/native_work/plan.json` ve 288 küçük PNG yalnız mevcut Türkçe glif/etiket alanlarını saklar: 24 gerçek FONTDATF/C4 bankasının 395 yeni glif hücresi (Unicode/GID/üç native metrik, font sayfa geometrisi, özgün kaynak glyph/palette/atlas SHA ve gerçek donor kaydı); 4 native STRAP CMPR metin maskesi; 14 HOME I4 kırpılmış etiket ve 13 RFNT ek glif (bir strip); 245 gerçek CI8/RGBA8/RGB5A3 grafik metin ROI'si. CI8 PNG gerçek indeks ve özgün paleti, RGB5A3 PNG 16-bit ham native word değerlerini, RGBA8 PNG tüm dört native kanalı kayıpsız taşır. Her ROI gerçek kaynak SHA/offset/ölçü/palet ve kaynak/önceki hedef raw SHA ile bağlıdır; model, animasyon, sayı, kaynak fontun eski hücreleri, diğer grafik ve medya kopyalanmaz. Varsayılan font/strap/HOME/UI üreticileri bu girdileri tüketir. Tüm 52 native değiştirilmiş paket, mevcut CVM overlay'den çıkarılan native çıktı ile bellek içinde birebir üretildi; önceki kanonik, kaynak dil dosyaları, 17 yama aralığı ve XML aynen kaldı. `python -B araclar/native_work.py --check` source-proof sabit baseline doğrulaması; düzenleme sonrası standart üretim/doğrulama. Cihaz/Dolphin testi yoktur.

Full compressed CVM payloads (17/17) were reproduced byte-for-byte in memory. XML serialization preserves the existing checkout CRLF line endings, so the existing XML remains byte-identical.

Çeviri tabloları: `ceviri/ek.csv`, `ceviri/metin.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.
