# Tatsunoko vs. Capcom: Ultimate All-Stars Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Tatsunoko vs. Capcom: Ultimate All-Stars |
| Title ID | `STKE08` |
| Bölge | USA |
| WBFS klasörü | `TATSUNOKO VS. CAPCOM ULTIMATE ALL-STARS [STKE08]` |
| Kaynak imaj | `E:\wbfs\TATSUNOKO VS. CAPCOM ULTIMATE ALL-STARS [STKE08]\STKE08.wbfs` (1436 MiB) |
| Veri dosyası sayısı | 840 |
| Durum | Kısmi Türkçe yama üretildi — 148 görsel kayıt, 278 yerleşik doku kopyası, 8 HOME metni, 157 SEQ metni; HATA=0. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/STKE08.txt`](../raporlar/dosya-listeleri/STKE08.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/STKE08.xml` ve `riivolution/STKE08/`).
- `calisma/`: Geçici çıktılar (git'e girmez).


## Kapsam ve üretim

- 148 görsel yerelleştirme kaydı: 138 değişen mantıksal kayıt, 10 korunmuş özel ad/terim; 278 fiziksel TPL/TEX0 kopyası, 9 FPK. Dövüş bildirileri, ana menü seçenekleri, karakter/sahne seçimi, sahne adları, galeri, oyun verileri ve sıralama işaretleri.
- 7.048.112 bayt Riivolution parça verisi; yalnız değişen PRS üyeleri ve FPK indeksi, gerektiğinde ek alan. WIT çıkarımındaki `files/` sarmalayıcısı disk yoluna dahil edilmez.
- Gerçek kaynak: yerel TEMP WIT çıkarımı; kaynak WBFS salt okunur. `ceviri/gorseller.csv` kaynak görsel başına SHA-256 içerir. Türkçe harfler raster metinlerde 12 karakterlik kapsam doğrulamasıyla üretilmiştir.
- `python araclar/yama_uret.py` ve `python araclar/dogrula.py`. Pillow ve fontTools, Windows Arial/Georgia fontları gerekir. Üretici yalnız bu oyun klasörüne ve yerel TEMP önizlemeye yazar.
- Bağımsız doğrulama: FST disk yolları, FPK kayıtları ve PRS bit akışı, U8 ve BRRES/TEX0 doku boyutu/palet/mipmap, yalnız hedeflenen pikseller ve tüm diğer üyelerin birebir korunması: **HATA=0**. HOME BRFNT eski 108 glifi ve metriklerini korur, 13 yeni glif ekler (121 toplam; 14→16 sayfa); 12 Türkçe harfin kapsamı doğrulandı. 8 HOME İngilizce alanı ve 157 SEQ sabit yuvası, diğer bytecode/diller değişmeden doğrulandı. Doku önizlemeleri görüntü olarak incelendi; gerçek cihaz/emülatör oyuniçi test henüz yapılmadı.


## Ayrı metin alanları

- `ceviri/home.csv`: 8 HOME sistem menüsü İngilizce alanı, BOM ve CRLF biçimi/①② aynen. Diğer dil sütunları, Japonca BRLYT yer tutucuları ve kontrol tuşu çizimleri korunmuştur. İngilizce HOME arşivine ek yer ayrılarak 13 yeni RFNT glifi eklenir; bütün 108 eski glif, eşlemeler ve metrikler birebir muhafaza edilmiştir.
- `ceviri/seq_inceleme.csv`: 4 gerçek SEQ üyesindeki 371 `2CBE0000` yazı komutu incelendi. 209 kontrol/değer, 162 kullanıcı arayüzü metni; 157 Türkçe çeviri. Bunların doğru Türkçe ASCII karakterlerden oluşan ve özgün 4-bayt hizalı sığaya uyan 137 tanesi yamaya işlendi. 20 çevrilmiş ancak henüz uygulanmamış kayıt, glif eşleme veya daha uzun yuva çözümü gerektirir. 5 aynı metin de korunur. SEQ kaynak SHA, kesin adres, sığa, komut ve diğer bytecode doğrulanır.

## Açık kalan kapsam

Bu bir tam oyun çevirisi değildir. Özel İngilizce font atlasının karakter kod eşleme biçimi henüz kanıtlanmadı; boş Japonca glif hücreleri ve diğer semboller doğrulanmadan değiştirilmez. 20 çevrilmiş SEQ metni glif/yerleşim çözümünü bekler. Karakter komut atlaslarında resmi hareket adları (Hadoken, Shoryuken, Power Bomb vb.) korunur; diğer görsel içerik ve oynanışa özel alanlar henüz bütünüyle yerelleştirilmemiştir. Müzik, ses, film ve diğer çevrilmeyen kaynaklar değiştirilmedi. Gerçek cihaz/emülatör oyuniçi test henüz yapılmadı.

58 ek metin orijinal SEQ byte sığasına doğrudan uyan gerçek Türkçe terimlerle (MOLA, KOMUTLAR, TEKRAR, DEVREDE, VAR/YOK, KAPAT) uygulandı. 137/157 metin, 148 grafik/278 doku, 9 FPK 7.048.096B, 8 HOME/13 yeni RFNT glif, bağımsız HATA0. Kalan 20 metin native CFont eşleme veya slot gerektiriyor; DOL 0x378c30 atlas geometrisi, 0x378c60 metrik tablosu saptandı ancak eşleme kanıtlanmadı; DOL değişmedi.

18 ek SEQ kaydı anlamı koruyan Türkçe terimlerle 155/157 oldu (2 kalan: CROUCH, LOAD; eksik CFont glif eşlemesi gerekiyor). 9 FPK/18 parça 7.048.064B,148 grafik/278 doku,8 HOME/13 glif. HATA 0; DOL, diğer dil ve opcode kaynakları korunmuştur.

Son 2 SEQ kaydı Özel yerel 2CBE yazı çizici: 0x20-0x7F 96 varolan UV dikdörtgeni ve lineer komşu pikselleri yeniden yerleştirme ile birebir korundu. Ç/Ö/Ü 0x80/81/82,3 yeni glif; IA4 256x80 kaynak aynı boyut, DOL kodu/section değişmedi. 114 ayrı adres/orijinal bayt korumalı RAM veri yaması, 6027 değişen bayt. 157/157 SEQ,148 görsel/278 doku,9 FPK/18 parça7.048.080B, 8 HOME/13 RFNT glif. Bağımsız HATA 0; Riivolution gerçek cihaz RAM yükleme zamanlaması henüz test edilmedi.

Dövüş HUD ek kapsamı: 21 özgün İngilizce TPL bildirisi (destek hazır, vuruş, hasar, milyar, kombo övgüleri, tehlike, bölüm ve kahraman) normal/geniş ekran gauge U8 üyelerinde kaynak SHA ile doğrulandı; 42 fiziksel CI8 doku, 279.296 indeks baytının 241.702 tanesi değişti. Özgün palet, doku üstbilgisi, sayılar, çizimler ve özel hareket/marka adları korunmuştur. Toplam 169 mantıksal görsel kayıt (159 değişen, 10 korunan), 320 fiziksel doku, 9 FPK/18 Riivolution parçası 7.622.576 B; önceki FPK üyeleri, 16 diğer parça, 114 RAM yaması, SEQ ve HOME aynıdır. Bağımsız HATA=0; gerçek cihaz/Dolphin testi yapılmadı.

30.12.2026: 21 sıradan menü etiketi (3 SEQ üyesinde) kaynak İngilizce sabit yuvaları ve 4 bayt komut hizasıyla karşılaştırılarak düzeltildi. Daha önce doğrulanmış Ç/Ö/Ü native kodları genel düzenleyicide kullanılabilir; yeni font, opcode veya RAM müdahalesi yok. Karakter seçme/ana menü/varsayılan ayarlar gibi metinler doğal Türkçe, tüm grafik ve kaynak medya baytları korunur. 18 disk aralığı 7,622,560 B; 157/157 SEQ, 114 RAM kaydı, HATA 0. Cihaz testi yapılmadı.

31.12.2026: Üç özgün SEQ üyesindeki 8 menü alanı (7 ayrı ifade) yeniden redakte edildi: maç sonu menüsü, gösterge doldurma, süper zıplama, girdi takibi, karakter seçimine dönme, çıkış sorusu ve süre. Mevcut Ç/Ö/Ü kodları ve sabit yuva hizası korundu; yalnız game/0000.fpk ve menu/021/0000.fpk için dört Riivolution parçası değişti, toplam 18 parça ve 7.622.560 B aynı kaldı. 157 SEQ, 169 görsel kayıt/320 doku, 8 HOME metni, 114 korumalı RAM aralığı ve bağımsız HATA=0. DOL kodu, diğer grafikler ve medya kaynakları değişmedi. Cihaz/Dolphin testi yapılmadı.

## Düzenlenebilir grafik ve font çalışma girdileri

95 sıradan arayüz etiketi / 155 fiziksel hedef için 97 yeni render crop PNG (857.620 B) ve kaynak-hash/native format/palette/metadata/ROI planı JSON (189.171 B) varliklar/gorsel/ altında. HOME 13 RFNT ve SEQ 3 IA4 ek glyph hücresi (iki küçük PNG ve JSON, toplam 8.847 B) varliklar/fontlar/ altında. Yalnız düzenlenecek yeni yazı/glyph crop alanları tutulur; özgün atlas/FPK/DOL, medya ve combat/waza artwork çoğaltılmaz. Üretici bu düzenlenebilir girdileri doğrudan tüketir, kaynak/çıktı ve metadata bağımsız doğrulanır. Başlangıç render planı 155 fiziksel texture byte-identical; font planı 114 RAM XML aralığı ve HOME RFNT byte-identical. Mevcut 18 patch parçası/7.622.560 B ve XML değiştirilmemiştir. Komutlar iki varliklar/README.md dosyasında; gerçek cihaz testi yapılmadı.

## Native kaynak dil karşılaştırması

31.12.2026: Gerçek 826 FST dosyası/654 FPK; 614 SEQ üyesinde 425 doğrulanmış 2CBE0000 yuvası. Canonical 371 satır kaynakla birebir; 45 ek sıradan İngilizce kaynak etiketi ve 9 yalnız kimlik/hash oyun mantığı kaydı, HOME SDK 68 multilingual alan ayrı. 169 mevcut raster etiketi/340 kaynak hedefi ve 24 jp adlandırılmış grafik kaynak kimliği saklandı. Başka hizalanmış oyun metin dili kanıtlanmadı. `varliklar/source_comparison/`, `araclar/source_comparison.py`: kaynak SHA, kayıt kimliği, byte yuvası ve HATA=0 karşılaştırma. Canonical/yama/XML, medya ve diğer çalışma varlıkları değişmedi.

31.12.2026: Kaynak denetiminde bulunan 45 ek sıradan SEQ arayüz yuvası (mağaza, Wi-Fi, iki minigame ve sonuç ekranı) canonical CSV'ye bağlandı. 41 kaynak-proven çeviri, 3 sayfalama göstergesi aynen, OCEANIA 7 bayt sabit yuvaya doğal 9 karakterli Okyanusya sığmadığından kaynakta kaldı. 3 baytlık onay seçenekleri EVT/HYR kısaltıldı; native Ç/Ö/Ü eklenti kodları mevcut. 4 yeni FPK/8 disk parçası 93.088 B, toplam 13 FPK/26 disk aralığı 7.715.648 B, 198 SEQ çeviri. Önceki 18 parça ve 114 RAM kaydı birebir. SEQ-only FPK doğrulayıcı kapsamı düzeltildi, bağımsız HATA=0. Cihaz testi yapılmadı.


01.01.2027: Canonical `seq_inceleme.csv` 1–416 (204 metin, 212 kontrol), `home.csv` 1–8 ve `gorseller.csv` 1–169 kayıtları baştan sona kaynak İngilizceyle karşılaştırıldı. HOME 68 özgün çok dilli alan (JA/DE/FR/ES/IT/NL ve mevcut ZH/KO dahil) ile yeniden denetlendi. 5 farklı ifade / 8 fiziksel metin düzeltildi: Atak verisi, Galibiyet, Yenilgi, Devam, Yazılım yeniden başlasın mı? 198 SEQ, 8 HOME, 169 grafik/320 fiziksel doku, 13 FPK/26 disk parçası 7.715.648 B. Yedi disk parçası değişti; diğer 19 parça, XML, 13 HOME RFNT ve 3 SEQ IA4 glifi ile 114 RAM aralığı aynı kaldı. `font_work_inputs.py` artık mevcut kaynak glifleri kullanan metin değişikliklerinde gereksiz üretim engeli oluşturmaz; source SHA, eksik glif listesi, native glif yerleşimi ve metrik denetimi aynen zorunludur. Bağımsız HATA=0, editable font baseline ve kaynak arşivi HATA=0. Yeni kaynak çıkarımı yapılmadı; gerçek Wii/Dolphin testi yapılmadı.
