# Sonic Colours Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Sonic Colours |
| Title ID | `SNCP8P` |
| Bölge | PAL |
| WBFS klasörü | `Sonic2010 [SNCP8P]` |
| Kaynak imaj | `E:\wbfs\Sonic2010 [SNCP8P]\SNCP8P.wbfs` (3958 MiB) |
| Veri dosyası sayısı | 55 |
| Durum | Kısmi — hikâye ve ipuçları, Türkçe font; raster/video kapsam dışı. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/SNCP8P.txt`](../raporlar/dosya-listeleri/SNCP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SNCP8P.xml` ve `riivolution/SNCP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Henüz özel bir inceleme notu yok. İlk adım: dosya listesinden çeviri adayı
dosyaları seç, `wit extract` ile çıkar, biçimi çöz ve `belgeler/` altına not al.

## Yerel Türkçe metin yaması

Hikâye sahnelerindeki İngilizce altyazılar, oynanış ipuçları ve sistem uyarıları için kısmi Türkçe metin yaması hazırdır. 651 farklı dolu metin tek tek çevrildi. Kaynaktaki 30 hikâye XTB, uyarı ve ipucu tablolarının disk üzerindeki tekrarlı kopyaları da dahil edilerek 8.292 fiziksel kayıt doğrulandı, 5.332 kayıt değişti. 59 U8 arşiv örneği ve bir RFNT font, gerçek CPK içindeki kaynaklar üzerinden işlenir. Boş alanlar, stil tablosu, metin anahtarları, satır sonları ve renk kontrol kodları korunur. Diğer diller ve değiştirilmemiş U8 üyeleri kaynak baytlarıyla aynıdır.

Fontun 3.837 orijinal karakter eşlemesi korunur; mevcut altı boş hücreye Ğ/ğ, İ/ı, Ş/ş eklenir, Ç/ç, Ö/ö, Ü/ü orijinalden kullanılır. Toplam 12 Türkçe glif doğrulandı. CPK gruplarının bağlantı tabloları değiştirilmez; yalnız hedef TOC alanları güncellenerek 7 içerik yerinde, 53 içerik ek alanda saklanır. 9 kompakt yama dosyası 1.099.144 bayttır (XML hariç). Diskteki gerçek hedef yol /sonic2010/sonic2010_0.cpk. Orijinal ses/müzik dosyalarına dokunulmaz.

- Çeviri: ceviri/metin.csv, kaynak ve Türkçe sütunları.
- Üretici: araclar/yama_uret.py; yerel WIT kaynağından geçici CPK dosyasını kullanır.
- Doğrulama: araclar/dogrula.py; kaynak CPK üzerinde sanal Riivolution birleştirmesi, XTB kayıtları, tüm 3.180 TOC girdisi, değiştirilmemiş arşiv üyeleri ve glifleri kontrol eder. Sonuç HATA 0.
- Oyun yaması: yama/riivolution/SNCP8P.xml ve SNCP8P/files.

GNCP/TLS içine resim olarak gömülen İngilizce menü grafikleri, Home menü tabloları ve video görüntüsüne gömülü yazılar bu kapsamda değildir. CPK gruplarındaki ek alana taşınan hedeflerin gerçek Wii/Dolphin yükleme davranışı henüz cihazda denenmemiştir. Kurulumun ve görsel yerleşimin cihaz testi beklenmektedir.

### Yerel arayüz grafikleri (29.12.2026)

203 gerçek İngilizce TPL/TLS doku incelendi. 218 düzenlenebilir özgün IA4 etiket/608 fiziksel kullanım, 14 arayüz arşivi adında 69 fiziksel U8 kopya. Kaynak etiket sınırları dışındaki tüm pikseller, arşiv üyeleri, sanat, simgeler, sayılar ve diğer diller aynı. Önceki 651 benzersiz/8.292 fiziksel metin, 5.332 değişiklik, 59 U8 ve font eşlemeleri korundu. Tüm 3.180 CPK girdisi bağımsız doğrulandı; 9 disk aralığı 14.548.360 bayt, HATA 0. Karma RGB5A3/CMPR grafikler, oyun logoları, resimler ve cihaz testi bekliyor.


### Ek RGB5A3 arayüz grafikleri (30.12.2026)

15 benzersiz etiket / 335 fiziksel kullanım; ui_gameplay ve ui_result içindeki 3 özgün RGB5A3 doku, 49 arşiv kopyası. 573.445 değişen kaynak doku baytı; HUD okları ve metin dışındaki alanlar birebir korunmuştur. Önceki 3.030 değişmeyen CPK girdisi, 101 yamanmış arşiv ve 7 bağımsız dosya birebir. `ceviri/ui_labels.csv` düzenlenebilir, `araclar/sonic_rgb.py` üretim zincirine bağlı. Toplam 233 etiket/943 fiziksel kullanım, 91 U8, 9 disk aralığı 18.701.704 B. Tam HATA 0; cihaz testi bekliyor. Karma sanat/logolar/medya korunmuştur.

30.12.2026 gerçek WIT FST denetimi: CPK dosyası `/sonic2010_0.cpk` olarak disk kökünde. Önceki dokuz Riivolution disk yolu hatalı bir ara dizin içeriyordu; XML, üretici ve doğrulayıcı düzeltildi, tüm 9 ikili aralık birebir korundu. Tam CPK HATA 0.

30.12.2026: İngilizce ve eş anahtarlı Fransızca/Almanca kaynak karşılaştırmasıyla 15 normal diyalog ve sistem uyarısı düzeltildi (18 fiziksel karşılık, 3 CPK üyesi). Satır sonları, kontrol işaretleri, diğer diller, grafik/font ve tüm ses/müzik/video kaynakları korundu. 8 disk aralığı 18,700,760 B; tam HATA 0, cihaz testi bekliyor.

31.12.2026: ALL CLEAR (HEPSİ TAMAM) etiketi kaynak RGB5A3 ui_challenge dokusunda eklendi. 127x19 piksellik sınır içinde orijinal 6/7 alfa, kırmızı zemin ve beyaz yazı korundu; alan dışındaki pikseller, arşiv metadatası ve diğer kaynaklar birebir. Toplam 234 benzersiz/944 fiziksel arayüz etiketi, 91 U8, 651 benzersiz/8.292 fiziksel metin (5.332 değişiklik), 59 metin U8, 1 font; 8 disk aralığı 18.700.760 B. Bağımsız HATA 0; cihaz testi bekliyor.

### Ek dil seçimi ve renkli geri bildirim etiketleri (31.12.2026)

21 İngilizce/ortak UI U8 arşiv adının kaynak SHA ve yerel TPL doku envanteri yeniden denetlendi; mevcut 234 etiketin diğer İngilizce arşivlerde eş payload kopyası yoktur. `ui_option_e.arc` dil seçimi atlasındaki Japanese ve English etiketleri, aynı iki IA4 kaynak dikdörtgeninde Japonca ve İngilizce olarak yerelleştirildi. `ui_game_e.arc` içindeki RGB5A3 atlasında altı normal renkli geri bildirim etiketi 29 birebir kaynak U8 kopyasında Türkçeleştirildi (174 fiziksel): MÜTHİŞ!, OLAĞANÜSTÜ!, HARİKA!, SÜPER!, İYİ!, GÜM! Kaynak renk aileleri, gradient, koyu kontur, etiket sınırları ve tüm dış piksel baytları korunur. Özgün simgeler, düğme çizimleri, telif ve rating bilgisi, özel adlar, logolar, diğer yereller, ses/müzik/video ve diğer CPK üyeleri korunmuştur. Grafik önizlemeleri incelendi.

8 yeni benzersiz / 176 fiziksel etiket; toplam 242 benzersiz / 1.120 fiziksel etiket ve 120 grafik U8. İki CSV, yerel IA4/RGB5A3 üretici ve bağımsız renk/doku sınırı denetimi güncellendi. Özgün CPK üzerinde tüm 3.180 kayıt, 651 benzersiz/8.292 fiziksel metin (5.332 değişim), 59 metin U8, 1 font, 120 grafik U8 ve 8 disk aralığı / 26.350.040 bayt doğrulandı. Önceki 6 yerinde ikili parça birebir; yalnız CPK indeks/ek parça ve XML değişti. **HATA 0**, Wii/Dolphin çalışma zamanı testi yapılmadı.

## Duzenlenebilir UI grafik girdileri

varliklar/native_editable/ dizininde 242 TR etiket maskesi (6 RGB5A3 gradient dahil), kaynak SHA/ROI/format manifesti ve duzenleme talimatlari bulunur. 120 CPK arsivi / 1120 fiziksel etiket kopyasi kaynak-render uzerinden mevcut overlay ile byte-exact dogrulandi. Varsayilan uretici PNG girdilerini kullanir; SNCP8P_MASK_MODE=generated eski render yontemi. --hedef ile ayri staging desteklenir. Buyuk kaynak CPK/U8/medya kopyalanmadi.

## Native kaynak dil karşılaştırması

31.12.2026: 32 gerçek XTB grubu, altı doğrulanmış kaynak dilde 22.212 mantıksal kayıt, 0 hizasız native anahtar. 193 mantıksal/382 fiziksel bank ve 54.512 fiziksel kaynak kayıt. 651 canonical EN/8.292 fiziksel EN birebir. Ek İngilizce _x varyantı 170 alan/4.760 fiziksel, iki Color/Colour farkı; mevcut yama dışında kaynak kanıtı. HOME SDK 80 ayrı alan/14 fiziksel CSV, config/profanity ayrı kimlik/SHA. `varliklar/source_comparison/` native kayıt, stil, kaynak SHA, UTF-16 ve kontrol kanıtları; `araclar/source_comparison.py` bağımsız HATA=0. Canonical/yama/XML ve medya değişmedi.

31.12.2026: Gerçek İngilizce _x hint bankası 170 native anahtarının tamamı, 164 mevcut benzersiz canonical Türkçe kimliğine bağlandı (168 özgün EN birebir, iki Color/Colour varyantı kaynakta aynen). E/X style, native key/offset/SHA, kontrol dizileri ve boş alan doğrulandı; 28 fiziksel bank / 4.760 ek Türkçe kayıt. Toplam 651 benzersiz canonical, 13.052 fiziksel, 10.092 değişim, 87 metin U8, 1 font, 120 grafik U8/1.120 etiket. Önceki altı yerinde ikili dosya ve önceki 26.136.576 B append öneki birebir; yalnız x için 28 CPK TOC girdisi ve gerekli üç header boyutu, 223.232 B ek append ve XML değişti. 8 parça/26.573.272 B. `ceviri/hint_stg_x.csv` ve `araclar/hint_variant.py` üretime bağlı. Tam HATA=0; cihaz testi yapılmadı.

Çeviri tabloları: `ceviri/metin.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.

IA4 ve RGB5A3 grafik metni çevirileri, aynı TLS üyelerinin farklı native doku indekslerini ve özgün `source_sha` değerlerini koruyarak `ceviri/ui_labels.csv` içinde birleştirildi (242 kayıt); biçim `style` ve native doku formatına göre denetlenir.


## 01.01.2027 satır satır redaksiyon (ilk 800 kayıt)

`metin.csv` ID 0–650 (651 canonical satır) ve `ui_labels.csv` 1–149 kayıtları sırayla incelendi. Native EN kaynak ve DE/FR/ES/IT/JA eş anahtarları, _x varyantı ve 170 alias kimliği doğrulandı. HOME SDK kaynak-only 80 benzersiz alan/560 fiziksel alan arşiv denetiminde korunur; ayrı Türkçe HOME canonical tablosu bulunmuyor. 43 Türkçe ifade / 588 EN + 560 _x = 1.148 fiziksel karşılık 17 özgün mantıksal bankada düzeltildi. Örnekler: çekim ışını, çeviri aleti, korsan deyimi, ray üzerinde yön değiştirerek ray değiştirme, tuşlara basma, akrobatik sıçrayışlar, hava kabarcığından nefes alma, kumanda bağlantı kesilmesi ve doğal diyalog. Satır sonları, kontrol işaretleri, kaynak anahtarları, font, mevcut 242 grafik etiketi/1.120 kopya ve öteki diller aynen.

Kısalan hint metinleri 56 fiziksel EN/_x bankasının mevcut CPK slotlarına sığmasını sağladı; toplam 64 Riivolution aralığı (62 yerinde, header/index ve ek alan) / 26.571.396 B. Önceki 8 aralık/26.573.272 B ile kıyaslandığında 1.876 B azalma, 1.148 metin düzeltmesi; 3.180 CPK kaydı, 13.052 metin/10.092 çevrilmiş, 87 metin U8, 1 font, 120 grafik U8, 1.120 etiket, bağımsız HATA 0. Önceki XML’in doğrulanmış cpk_0121.bin dosyası artık referans alınmadığından, önceki tam SHA-256 (8b18be4982c201f67fca5143bb7345b93e5fa51f723c580b89b29a9a1c68bd67) ve fiziksel yol doğrulanarak yalnız bu 4.512 B türetilebilir artık dosya kaldırıldı.

`araclar/generated_parts.py` ve `yama/riivolution/SNCP8P/generated_manifest.json` önceki XML’e bağlı kaynak üretim parça listesini/byte boyutlarını/SHA değerlerini tutar. Başarılı yeni XML yazımından sonra yalnız önceki manifest/önceki XML ile tanınan, yeni XML’de olmayan ve değişmemiş parça silinir. Kullanıcının düzenlediği dosya korunur ve hata olarak bildirilir. Sentetik testte hem yetkili eski parça temizliği hem kullanıcı düzenlemesinin korunması doğrulandı. Doğrulayıcı gerçek disk referanslı 64 parça ile fiziksel üretim dosyalarının eşleşmesini denetler. Native kaynak arşivi HATA=0, gerçek Wii/Dolphin testi yapılmadı; yeni kaynak çıkarımı yok. UI satır 150–242 bir sonraki inceleme diliminde.


## 01.01.2027 son 93 grafik satırının yerel denetimi

`ui_labels.csv` 150–242 satırları gerçek native EN TPL/TLS kaynak piksel kırpımı, kaynak SHA, doku ölçüsü, ROI, biçim ve kayıtlı editable maske SHA ile tek tek görsel olarak denetlendi. Önceki 149 satırla ortak terimlerin tüm eşleri de karşılaştırıldı. BOSS etiketini FR/DE/IT/JP kaynakları İngilizce biçimiyle korurken ES kaynağı JEFE kullanır; Türkçe oyun diyalogları Boss terimini kullanır. Bu nedenle ŞEF yerine özgün BOSS native IA4 pikselleri beş canonical satırda (141,148,168,193,218; 7 fiziksel) birebir geri getirildi; yeniden çizilmedi. FR/DE/IT/ES gerçek kaynaklarında akrobatik sıçrayış bonusu olan TRICK BONUS → AKROBASİ BONUSU, oyun içi hareket adıyla uyumlu DRIFT BONUS → DRİFT BONUSU (ikişer canonical, 58 fiziksel), kaynak AMAZING!! yazısındaki iki ünlem → MÜTHİŞ!! (bir canonical, 29 fiziksel). Toplam 4 ifade / 10 canonical maske / 94 fiziksel metin. Bütün değiştirilen maskeler görsel olarak denetlendi. `varliklar/native_editable/locale_witnesses.csv` altı gerçek yerel kaynaktan 55 grafik kanıtının hash/ölçü/biçim/indeks/okunan etiketini saklar; diğer dil doku koordinatlarının eşit olduğu varsayılmaz. Geçici 13 önizleme silindi; özgün doku kopyası tutulmaz.

`sonic_ui.py` eş EN/TR IA4 kaynak etiketinde gerçek native LA maskesini zorunlu kılar, `sonic_ui_verify.py` bu ROI’de sıfır değişen native bayt ister. 242 dil etiketi/1.120 fiziksel kapsamın 237/1.113'ü çevrilmiş, 5/7'si özgün kaynakta bırakılmıştır. Toplam 3.180 CPK kayıt, 651 canonical/13.052 fiziksel metin (10.092 çevrilmiş), 87 metin U8, 1 font, 120 grafik U8 aynen. 22 cockpit kaydı özgün slotuna sığdı; 86 XML disk aralığı (84 yerinde, header/index ve ek alan), 26.572.524 B. Önceki güvenli CPK manifest/pruning kuralıyla 86 gerçek dosya HATA 0, bu üretimde artık dosya kalmadı. Bağımsız native HATA 0; diğer diller, arşiv metadata/başlıkları ve ROI dışındaki sanat/medya korunur. Yeni kaynak çıkarımı veya Wii/Dolphin testi yapılmadı.
