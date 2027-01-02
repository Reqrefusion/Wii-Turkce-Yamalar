# Mario & Sonic at the Olympic Winter Games Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Mario & Sonic at the Olympic Winter Games |
| Title ID | `ROLP8P` |
| Bölge | PAL |
| WBFS klasörü | `MARIO & SONIC AT THE OLYMPIC WINTER GAMES [ROLP8P]` |
| Kaynak imaj | `E:\wbfs\MARIO & SONIC AT THE OLYMPIC WINTER GAMES [ROLP8P]\ROLP8P.wbfs` (3636 MiB) |
| Veri dosyası sayısı | 10665 |
| Durum | Kısmi — yerel metinler ve Türkçe font; raster/video/jenerik kapsam dışı. |
| Aday dosyalar | BRRES kaynağı: 898, U8 arşivi (.arc): 16, metin (txt/xml/json/ini): 11, CSV tablo: 2, font (brfnt/bfn): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/ROLP8P.txt`](../raporlar/dosya-listeleri/ROLP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/ROLP8P.xml` ve `riivolution/ROLP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

PAL İngilizce seçildiğinde Türkçeleştirilen yerel SEGA ONE/PRS metin ve font yaması. Diskin özgün WBFS dosyasına yazılmaz. Riivolution klasörünü SD kartın köküne kopyalayın ve Türkçe seçeneğini etkinleştirin.

- `message/16_9/` ve `message/4_3/` altındaki 44 İngilizce ONE arşivi ve ilgili INF/BPP font dosyaları incelendi. PRS sıkıştırma, `ref.bin` ve `data.bin` tabloları, mesaj başlıkları ve adresleri çözüldü.
- 3.417 tekil metin, 12.560 çalışma zamanı kaydı. 11.474 çalışma zamanı metni değişti. Özel adlar, fonksiyon yer tutucuları, renk kodları, düğme simgeleri ve satır sonları korundu. Checker glif test dizisi aynen saklandı. GE/FR/IT/SP yerel karşılıkları düzenlenebilir CSV'lerde.
- 44 yerel INF/BPP atlasına toplam 632 glif eklendi. Özgün iki bitlik, LSB-first bitmap yerleşimi korundu; ÇĞİÖŞÜçğıöşü iki ekran oranında doğrulandı. Türkçe karakterler mümkünse kaynaktaki gerçek gliflerden alındı, eksik ĞİŞğış aynı fontun işaretlerinden oluşturuldu.
- `hbm/HomeButton2/` altındaki iki CSV'nin sekiz uyarısı, 14 HOME bitmap etiketi ve RFNT fontundaki dört eksik karakter tamamlandı; diğer diller aynen bırakıldı.
- `ceviri/metin.csv`, `ceviri/home.csv`, `ceviri/home_grafik.csv`: düzenlenebilir çeviriler.
- `araclar/format.py`, `araclar/font.py`, `araclar/home.py`: format, font, sistem kaynaklarının kodları.
- `araclar/yama_uret.py`: yeniden üretim için yerel TEMP kaynakları `%LOCALAPPDATA%/Temp/opencode/wii/ROLP8P/kaynak/DATA/files/message` ve `.../home/DATA/files/hbm/HomeButton2` dizinlerinde olmalı. Mevcut CSV'leri değiştirmez. Önce geçici çalışma dizininde üretir, varsa mevcut yamayı SHA-256 ile kontrol eder.
- `araclar/dogrula.py`: bağımsız PRS çözücü, referans adresleri, metin çevirileri, eski/yeni font hücreleri, HOME kaynakları, çıktı SHA'ları ve gerçek Riivolution disk yollarını doğrular. Son çalıştırma: **HATA 0**.
- `yama/riivolution/ROLP8P.xml` ve `ROLP8P/files/`: 44 metin + 88 font + üç HOME dosyası. `yama/manifest.json`: kaynak ve çıktı SHA-256 değerleri.
- Bilinen yerel İngilizce oyun metinleri tamamlandı. Genel durum **Kısmi**: kredi/Staff Roll ayrı ASCII fontuyla, CPK içindeki görsel yazılar ve video altyazıları ayrıca ele alınmadı. Ses, müzik, diğer dil kaynakları değiştirilmedi. Wii/Dolphin cihaz testi yapılmadı; yapısal doğrulama çalışma zamanı garantisi değildir.

## CSD İngilizce grafik etiketleri (30.12.2026)

- `csd/textures/commonPauseus.tls`: sekiz gerçek İngilizce duraklatma
  yazısı; `commonTimingus.tls`: beş zamanlama bildirimi;
  `nowloadingus.tls`: yükleme bildirimi. Toplam 14 etiket.
- Nintendo TPL'nin GX RGB5A3 ve IA4 yerleşimleri doğrudan kullanıldı.
  Kaynak hücre boyutları, özgün yazı sınırları, beyaz/dış çizgi görünümü,
  atlas başlıkları ve yazı dışındaki tüm native pikseller korundu.
  47.098 yerel piksel değişti. Japonca ve diğer dillerin ayrı TLS
  dosyaları, ortak simgeler ve tüm CPK arşivleri (ses/müzik/video dahil)
  değiştirilmedi. Türkçe etiket önizlemeleri görsel olarak kontrol edildi.
- Düzenleme tablosu `ceviri/tls_ui.csv`; `araclar/tls_ui.py` ve
  `araclar/tls_ui_dogrula.py` ana üretim/doğrulama akışına bağlıdır.
  Yeniden üretim için üç özgün `us.tls` dosyasını
  `%LOCALAPPDATA%/Temp/opencode/wii/ROLP8P/tls_1230/DATA/files/csd/textures/`
  altına kaynak WBFS'den seçici çıkarın (disk imajına yazılmaz).
- Önceki 135 manifest hedefi ve SHA değeri aynen kaldı; 3 yeni disk
  dosyası toplam 355.712 bayt. Güncel toplam 138 dosya, 4.086.874 bayt;
  bağımsız doğrulama **HATA 0**. Wii/Dolphin testi yapılmadı.
  Diğer CSD atlasları, karma renkli grafikler ve jenerik ayrı kapsamda.

Ek CSD puan etiketleri: commonGradeus.tls içinde 5 bağımsız RGB5A3 yazı (İYİ!, GÜZEL!, HARİKA!, MÜKEMMEL!, KAÇTI). Kaynak alfa satır sınırları, renkler ve yerleşim korunarak yeniden çizildi; 16.391 native piksel değişikliği, doku 1'deki rakamlar/yıldız ve diğer tüm baytlar aynı. Toplam 19 TLS etiketi, 63.489 native piksel, 139 disk hedefi ve 4.205.786 bayt. Cihaz testi yapılmadı.

CI8 ödül töreni bildirimi: GradeCeremonyus.tls doku 8'deki tek bağımsız cümle (Bir dahaki sefere altını kazan!). Fransa, Almanya ve İtalya kaynaklarının aynı 542x40 doku boyutunda farklı uzunlukta tek cümle oluşturduğu doğrulandı. 256 renkli RGB5A3 palet, 544 piksellik fiziksel satır dolgusu, kaynak yazı sınırları, diğer dokular ve CPK dosyaları aynı. 10.058 native indis değişikliği; 20 TLS etiketi, 73.547 toplam piksel/indis, 140 disk hedefi, 4.407.930 bayt. Düzenlenebilir ceviri/grade_ci8.csv, araclar/grade_ci8.py ve bağımsız grade_ci8_dogrula.py. Yeniden üretim için GradeCeremonyus.tls mevcut tls_1230/DATA/files/csd/textures altında; GradeCeremonyfr.tls, GradeCeremonyge.tls ve GradeCeremonyit.tls kaynak eşleri grade_locale/DATA/files/csd/textures altında bulunmalı. Animasyonlu harf atlasları ve medya değiştirilmedi. Cihaz testi yapılmadı.

Antrenman sonuç etiketleri (30.12.2026): GradeTeamus.tls doku 8–11, iki bağımsız cümle ve eş IA4 alfa maskeleri (Antrenman tamamlandı! / Antrenman tamamlanmadı). Üç özgün Fransızca, Almanca ve İtalyanca TLS eşinde aynı yerel doku ölçüleri ve farklı bağımsız ifade yerleşimi doğrulandı. RGB5A3/CI8 kaynak renk gradyanı, IA4 beyaz alfa maskesi, orijinal yazı ROI ve indeks/piksel dışındaki bütün native baytlar korundu; 34,716 değişen native piksel/indis. Dört fiziksel katman ile 24 TLS etiketi ve 108,263 toplam piksel/indis. Yeni tek disk hedefi 289.920 B; toplam 141 FST 4.697.850 B. Düzenlenebilir ceviri/grade_team.csv, araclar/grade_team.py ve bağımsız grade_team_dogrula.py; kaynak üç TLS %LOCALAPPDATA%/Temp/opencode/wii/ROLP8P/grade_team_locale/files/csd/textures altında. Diğer animasyonlu harf atlasları, CPK, artwork, müzik/ses/video değiştirilmedi. Statik HATA0; cihaz testi yapılmadı.

Duraklatma, antrenman ve yardım menüleri (30.12.2026): commonPauseGameEndus.tls 8, commonPauseTrainingus.tls 3, CommonPauseHelpus.tls 5, CommonInputHelpus.tls 4 bağımsız yazı hücresi; toplam 20 yeni RGB5A3 etiket. Fransa, Almanya ve İtalya kaynaklarının 12 gerçek karşılığı, aynı doku / satır yuvasında farklı yazı olarak görsel doğrulandı. Kaynak mavi dış çizgi, beyaz yazı, alfa ve özgün ROI dışındaki bütün baytlar korundu. 46,953 yeni native piksel, toplam 44 TLS etiketi / 155,216 piksel. 4 yeni disk hedefi 633,952 B; toplam 145 FST / 5,331,802 B. Düzenlenebilir ceviri/pause_native.csv, araclar/pause_native.py ve bağımsız pause_native_dogrula.py. İngilizce kaynaklar %LOCALAPPDATA%/Temp/opencode/wii/ROLP8P/more_tls/files/csd/textures, diğer diller pause_locale/files/csd/textures. Karma grafikler, ikonlar, sanat varlıkları, ses/müzik/video ve diğer dil dosyaları değişmedi. Statik HATA0; cihaz testi yapılmadı.

Ana menü ve kayıt seçimi (30.12.2026): SelectDataus.tls ve SelectDataWindowus.tls üçer eş yerel metin (Veriyi sil, Mevcut jetonlar, Verilecek jetonlar), TopMenuus.tls dört menü etiketi (Kış Oyunları, Parti Oyunları, Alışveriş, Rekorlar). 10 fiziksel etiket / 7 ifade; dokuz kaynak FR/DE/IT atlasında aynı yuvalar görsel olarak doğrulandı. Beyaz yazı, mavi dış çizgi, özgün RGB5A3 alfa/yerleşim ve ROI dışı bütün native veriler korundu; 27,726 değişen piksel. Toplam 54 TLS etiketi / 182,942 native piksel. Üç yeni disk hedefi 1,040,544 B, toplam 148 FST / 6,372,346 B. Mevcut pause_native CSV ve iki bağımsız araç genişletildi; önceden dört atlas byte-exact. Diğer sanat varlıkları, yerel simgeler, CPK, ses/müzik/video aynı. Statik HATA0, cihaz testi yapılmadı.

Menü başlıkları (30.12.2026): menuTitleHeaderus.tls doku 5 ve 8 içinde 15 yalnızca yazı hücresi (takım, bireysel, 2 kişilik ve 4 oyuncu modu, kurallar, tuşlar, ipuçları, akrobasi, eşyalar, takım/müzik/stil seçimi). Üç özgün FR/DE/IT kaynak eşinde aynı doku ve satırlar görsel olarak doğrulandı. Sarı/turuncu ve beyaz/yeşil yerel RGB5A3 renk gradyanı, özgün mavi dış çizgiler, alfa, yazı ROI dışındaki bütün native baytlar; 20,842 yeni piksel. Toplam 69 TLS etiketi / 203,784 native piksel, 149 FST / 6,615,386 B. Düzenleme ceviri/header_native.csv, yerel header_native.py ve bağımsız header_native_dogrula.py. Özgün menü sanat varlıkları, simgeler, tüm CPK ve ses/müzik/video aynı. Statik HATA0; cihaz testi yapılmadı.

Yarışma, rekor ve sonuç menüleri (31.12.2026): SportsSelectus.tls 4, OlympicMenuRecordus.tls 6, TeamSelectus.tls 2 ve resultNormalus.tls 8 bağımsız İngilizce yazı hücresi. Fransızca, Almanca ve İtalyanca 12 kaynak atlasında aynı doku/satırlar ve yazı geometrisi doğrulandı; Türkçe glifler orijinal renk ve kaynak yerel dillerin yazı sınırlarının birleşiminde çizildi. Tek satırlı yazıların kaynak yüksekliği korundu, iki satırlı Olimpik Etkinlikler düzeni FR/DE kaynağında kanıtlı. Yalnızca 52.678 native RGB5A3 piksel değişikliği; toplam 89 TLS etiketi / 256.462 piksel. Dört yeni disk hedefi 2.889.088 B; toplam 153 FST / 9.504.474 B. Düzeltilebilir tablo ceviri/competition_native.csv, yerel competition_native.py ve bağımsız competition_native_dogrula.py; yama_uret.py/dogrula.py ile bütünleşik. Özgün EN dosyaları %LOCALAPPDATA%/Temp/opencode/wii/ROLP8P/more_tls/files/csd/textures ve FR/DE/IT eşleri pause_locale/files/csd/textures altında. Diğer doku hücreleri, simgeler, grafik sanat varlıkları, CPK ve ses/müzik/video değişmedi. Türkçe grafikler görsel olarak kontrol edildi; statik HATA 0, Wii/Dolphin çalışma testi yapılmadı.

Çevrimiçi sıralama, oyun biçimi ve kişisel rekor menüleri (31.12.2026): WifiMenuRankingus.tls 5, WifiMenuus.tls 3, playSelectus.tls 5 ve BestRecordus.tls 2 bağımsız metin hücresi. Kaynak EN/FR/DE/IT dört atlas çifti (12 ek özgün dil kaynağı) görsel ve yerel RGB5A3 alfa geometrisiyle kanıtlandı; 15 fiziksel etiket, 14 farklı ifade (Arkadaş Listesi iki aynı kaynak doku hücresinde). Çok satırlı yerel düzen, beyaz yazı ve özgün mavi çerçeve, sola/sağa hizalama, ayrıca BestRecord’un çerçevesiz beyaz etiketi korundu; Türkçe kaynak görsel önizlemeleri incelendi. 48.061 yeni piksel; toplam 104 TLS etiketi/304.523 değişen native piksel. Dört yeni FST dosyası 1.502.304 B, önceki 153 FST birebir. Toplam 157 FST/11.006.778 B, tam bağımsız HATA 0; 12.560 metin kaydı/11.474 değişen/3.417 tekil, 632 font glifi. Düzenlenebilir ceviri/competition_native.csv, mevcut competition_native.py ve bağımsız oracle genişletildi. Kaynak EN katalogundaki 20 önceki dokunulmamış çıkarılmış adayın hiçbiri önceden çevrilmiş bir TLS ile bütün arşiv SHA-256 birebir değildi; sanat, sayı/simge, diğer diller, CPK, ses/müzik/video değiştirilmedi. Wii/Dolphin testi yapılmadı.

## Duzenlenebilir TLS grafik girdileri

varliklar/native_editable/ dizininde 104 onayli Turkce TLS ROI RGBA PNG ve kaynak SHA/native format/palet/koordinat manifesti saklanir. Varsayilan uretici bu maskeleri dogrudan kullanir. ROLP8P_MASK_MODE=generated onceki CSV render yolunu acar. Uretici ve dogrulayici --hedef ile ayri staging dizinine yonlendirilebilir. 22 TLS grafik payload kaynaktan byte-exact yeniden uretilmistir. Orijinal atlas/medya kopyalanmadi. Ayrinti: varliklar/native_editable/README.md.

### Düzenlenebilir native INF/BPP ve HOME font girdileri

`varliklar/font_home/`: 44 gerçek INF/BPP atlasında 632 yeni fiziksel glifin 58 farklı native 24×24 I2 maskesi (0–3 örnek; bayt başına 4 piksel, LSB-first), HOME RFNT'nin 4 gerçek I4 glif hücresi ve 14 HOME I4 etiket değişiklik bölgesi (0–15). Plan her fiziksel INF/BPP kaynak SHA, aspect, Unicode/GID, özgün donor kaynağı/metric, hedef hücre/ROI, maske SHA ve tarihsel Arial fallback ayrımını saklar. Orijinal tam font atlası, grafik veya medya kopyalanmaz. Önceki 104 TLS maske girdisi ve canonical metinler aynen.

Varsayılan üreticiler kaydedilmiş girdileri kullanır. `python -B araclar/font_home_work.py --check` bağımsız native I2 bit ayrıştırmasıyla her hedef dışı atlas baytını, source donor/GID/metric ve HOME RFNT'nin fiziksel blok sayısı ve bağlı CMAP zincirini, bütün 157 önceki FST / 11.006.778 B normal üretiminin bayt-bayt aynılığını denetler. `dogrula.py` bağımsız metin/font/HOME/TLS HATA 0. `--export` mevcut yamadan varlıkları tekrar çıkarır ve kullanıcı maskelerini değiştirebileceğinden yalnız açık ihtiyaç halinde kullanılır. Cihaz testi yapılmadı.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/metin.csv` eski 9 numaralı yapay parçanın 3.417 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.

### 31.12.2026 kaynak dillerle oyun/menü redaksiyonu

75 kaynak eşleşmesi İngilizce, Almanca, Fransızca, İtalyanca ve İspanyolca karşılıklarıyla incelendi; 62 Türkçe ifade, 206 fiziksel kayıt güncellendi. Örnek: `Board` (Aufspringen, Monter, Sali, Montar) için `Tahta` yerine `Kızağa bin`; `Boss` (Jefe final) kısa sınıf adı `Son Rakip`; bayrak yarışındaki değişim `Patenci değişimi`. 424 numaralı Checker kaynak glif dizisi (2210 karakter) metadata/test kapsamındadır ve özgün bırakıldı. Dört teknik akrobasi adı değiştirilmeden Fransızca karşılıkta kanıtlanan ° işaretine geçirildi. Tüm kaynak dil sütunları, native kontrol kodları/satır sayıları, font pikselleri, TLS grafikler ve XML birebir. 22 native metin ONE değişti; 157 FST / 11,007,034 B, 11498 fiziksel çeviri değişen, 3.417 tekil, 632 glif; tam bağımsız HATA 0, cihaz testi yok.

## Menü ve talimat resimleri

`araclar/resim_yazi.py` `us.tls` dokularında İngilizce kalan düz menü ve talimat yazılarını (54 doku, 40 dosya) Türkçe çizer. Var olan yamalı dosyayı temel alır; `dogrula.py` bu dokuları kapsamaz, `araclar/riivolution_dogrula.py` kapsar. Ekranda henüz denenmedi.

`araclar/mario_yazi.py` Mario tarzı başlıkları (79 doku: madalyalar, sonuç bildirimleri, Oyun Bitti, devre/tur yazıları) Türkçe çizer. Yazı tipi: `varliklar/font/NewSuperMarioFontU.ttf` (New Super Mario Font U, Michael B., dafont, "100% Free"). `resim_yazi.py` sonrasında çalıştırılır.
