# Super Smash Bros. Brawl Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Super Smash Bros. Brawl |
| Title ID | `RSBP01` |
| Bölge | PAL |
| WBFS klasörü | `Super Smash Bros. Brawl [RSBP01]` |
| Kaynak imaj | `E:\wbfs\Super Smash Bros. Brawl [RSBP01]\RSBP01.wbfs` (7302 MiB) |
| Veri dosyası sayısı | 5894 |
| Durum | Kısmi - 21 bağımsız EN MSBIN (1002 dize), 22 native ARC kopyası, 30 ek native banka (2026 kayıt, Challenge kısmi), beş RFNT; 67 Riivolution hedefi. |
| Aday dosyalar | PAC/PTH arşivi: 2797, BRRES kaynağı: 1736, U8 arşivi (.arc): 8, font (brfnt/bfn): 2, metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RSBP01.txt`](../raporlar/dosya-listeleri/RSBP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RSBP01.xml` ve `riivolution/RSBP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `DATA/files/menu/msg/*_en.msbin` (21 İngilizce dosya, 1002 dize). Biçim: `(N+1)` adet big-endian `u32` ofset tablosu (ilk değer = tablo boyu = `4*(N+1)`, son değer = dosya boyu) + ofset aralıklarıyla sınırlanan N adet UTF-8 dize (NUL sonlandırıcı yok). `ceviri/mensajes.csv` (Dosya, Sıra, EN, TR) ile çevrildi; ofset tablosu yeniden hesaplandı. `⟦HEX⟧` belirteçleri (renk/kontrol kodları, `0xFF`, `0xC0…`) ve `%s`/`%d` yer tutucuları korundu. `adv_enemy_name_en.msbin` düşman adları özgün bırakıldı (TR=EN olduğu için yamaya girmedi); `item_name_en.msbin` öğe adları çevrildi.
- **Font:** `DATA/files/system/font/font_melee.brfnt` (RFNT; FINF/TGLP/CWDH/CMAP×6; TGLP fmt 0 I4, 20×24 hücre, 35 sayfa × 15 glif = 525 yuva; 514 glif dolu; 145836 bayt). `Ç, ç, Ö, ö, Ü, ü` zaten vardı; eksik `ğ, Ğ, ı, İ, ş, Ş` için boş glif yuvaları 514–519 kullanıldı (`brfnt_tr.turkce_glifler` ile g/G+breve, noktasız i, I+nokta, s/S+çengel). CWDH'ye 6 metrik eklendi (0x618 → 0x628), CMAP zincirinin sonuna method 1 (0x011E–0x015F) bloğu eklendi, FINF CMAP işaretçisi ve CMAP `next` alanları güncellendi; font 146004 bayt. Metinler UTF-8 olduğundan Türkçe harfler doğrudan UTF-8 kodlandı.
- **Yama:** `yama/riivolution/RSBP01.xml` + 20 `files/menu/msg/*_en.msbin` + `files/system/font/font_melee.brfnt` = **21 dosya** (~0,17 MB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — 21 msbin kaynağı/20 yazılan dosya, 1002 dize bayt bayt CSV TR ile aynı, yazılmayan dosyada TR=EN, token imzaları eşit, font 515→521 CMAP kodu, 6 yeni glif dolu ve metrikleri tabanla aynı, eski glifler değişmemiş, CMAP zinciri/FINF işaretçileri doğru, XML 21 dosyayı doğru disc yollarıyla listeliyor; **0 hata**.
- Cihaz/Dolphin üzerinde test edilmedi.


## Türkçe metin denetimi

- 1002 CSV kaydı (995 boş olmayan kayıt) orijinal yerel 21 İngilizce MSBIN dosyasıyla tek tek karşılaştırıldı; 648 Türkçe kayıt düzeltildi. Menü, dövüş, kayıt, film ve parça başlığı terminolojisi tutarlılaştırıldı. Resmî karakter ve oyun adları korundu.
- Her kayıt için sıralı kontrol baytları, yazdırılabilir kontrol parametreleri, satır sonları, yer tutucular ve başlangıç/bitiş sınırları denetlenir. Araç tüm çıktıları yazmadan önce hazırlar; mevcut yama klasörünü topluca silmez.
- `python -B araclar/test_yama_uret.py`: 7 regresyon testi başarılı. `python -B araclar/dogrula.py`: kaynak ve yama 1002 kayıt, font ve XML denetimleri, 0 hata. 20 MSBIN dosyası yeniden üretildi; font ve Riivolution XML baytları değişmedi.

## Native runtime ARC kopyalarının düzeltmesi (30 Aralık)

- Disk FST'de 81 bağımsız MSBIN (21 EN + 60 DE/ES/FR/IT) bulunuyor. Ancak 49 `menu2/*_en.pac`, 12 `info2/*_en.pac`, 1 `adventure_common_en.arc` içinde `LZ10` little-endian + Brawl `ARC` native üye ağacı da vardır. `ceviri/arc_inventory.json` bütün 62 özgün dosyanın SHA-256 ve 136 fiziksel MSBIN adayının üye yolu/hash/satır sayısını kaydeder (24.982 fiziksel satır).
- 42 fiziksel üye, 17 farklı bağımsız EN bankasıyla byte-byte aynı. Bu batch'te mevcut 1002 CSV'nin 22 gerçek kopyası (717 fiziksel metin) 13 ARC içinde yerelleştirildi; diğer 20 kopya yalnız kaynak aynılığı veya müzik metadata koruması gereği değişmedi. Native ARC başlıkları, üye metadata, sıralama, diğer tüm byte içerikleri ve gereken padding bağımsız doğrulandı.
- Önceki yamanın 201 çevrilmiş şarkı başlığı geri alındı. `snd_title_en.msbin` bütün 265 kaynak satırına birebir; 17 ARC içindeki şarkı listesi kopyası da birebir. Gereksiz tek standalone üretilmiş şarkı listesi XML'den kaldırıldı. `sound_en.msbin` içindeki bağımsız `Source: ` arayüz etiketi Türkçe kalır; seri adı metadata satırları aynıdır. Ses, müzik, video, şarkı sözleri ve gerçek medya varlıkları değişmedi.
- İlk 21 bağımsız kaynak / 1002 satır denetimi sürer; artık 19 değişen MSBIN, önceki `font_melee.brfnt` byte-identical (514→520 gerçek CMAP), 13 ARC = 33 gerçek FST hedefi, 10950089 bayt. `python -B araclar/dogrula.py` hem MSBIN/font/XML hem de bağımsız `arc_dogrula.py` native kopya denetimini çalıştırır: **HATA 0**. Wii/Dolphin testi yapılmadı.
- **Kalan gerçek metin kapsamı:** 44 farklı yeni native banka / 94 fiziksel kopya; `sc_tyfiglist_en` içinde 544 kupa açıklaması, 1.088 kupa ad/başlık satırı; 700 sticker adı, 799 ilişkili kayıt; 207 etkinlik metni; 36 adventure harita adı, 92 sistem uyarısı, diğer arayüz tabloları. Krediler/oyun-şarkı metadata ve proper-name alanları ayrı ele alınmalı. Bu batch yalnız byte-identical kopyaları kapsar.
- Kupa `ty_fig_data_*` kaynak DAT'ları beş dilde byte-identical model ID/metadata; sticker DAT farkları 100 bayt stride numeric record alanlarıdır, okunabilir metin göstermez. İkisi değiştirilmedi. Kupa açıklamaları gerçek ARC içi MSBIN'de bulundu.
- **Ek font kapsamı:** 5 gerçek RFNT kaynağı. `font_melee` dışında `font_hira.brfnt` (427/434 cmap/slots), `font_latin1.arc` (LZ10 RFNT 996/1008), `font_latin12.arc` (514/522), `font_watch.arc` (980/987) özgün dosyalarında ĞğİıŞş eksik. İlave dört font bu batch'te değiştirilmedi. Tüm oyun metin/font/görsel kapsamı tamamlanmış değildir.


## Beş native RFNT fontun tamamlanması (30 Aralık)

- FST'deki gerçek beş fontun hepsi, kaynak RFNT yapısı ve kullanılmayan altı boş I4 doku hücresiyle doğrulanmıştır. Mevcut terminal CMAP method-2 tablosuna altı sıralı Unicode kaydı eklenir; eski kayıtlar aynıdır. Yeni çakışan CMAP bloğu eklenmez.
- Önceki melee çıktısı 10 gerçek blok içerirken RFNT başlığında 9 yazılıydı. Yeni üretim özgün 9 bloklu yapıyı korur, 6 yeni kayıt mevcut terminal native CMAP içine yerleşir. Böylece kaynak başlığının blok sayısı ile gerçek blok sayısı da eşleşir.
- CMAP: hira 427→433, latin1 996→1002, latin12 514→520, melee 514→520, watch 980→986. Her fontta ÇçÖöÜüĞğİıŞş mevcut; 3431 eski eşleme, metrikler, tüm eski glif pikselleri, kullanılmayan diğer hücreler ve doku boşlukları aynıdır. Toplam 30 yeni eşleme, 8455 değişen I4 piksel.
- Sıkıştırılmış latin1, latin12 ve watch özgün LZ10 little-endian yapısıyla yeniden oluşturulmuş ve bağımsız çözülmüştür. Disk çıktıları sırasıyla 264436, 283991, 116855, 145876, 277834 bayt. Standalone metinler, runtime arşivleri ve medya aynıdır.
- Önceki font ve hedef sayılarına ilişkin notlar tarihsel kayıtlardır. Güncel 37 hedef, 11893077 bayt. font_dogrula.py bağımsız RFNT başlık, blok sayısı ve işaretçi, tüm CMAP kayıtları, CWDH metrikleri ve hedef dışı her doku nibble'ını doğrular. Tam dogrula.py: FONT HATA 0, HATA 0, ARC HATA 0. Wii/Dolphin testi yapılmadı.

## Native sistem mesajları ve etkinlikler (30 Aralık)

- ceviri/arc_extra.csv, kaynak bankanın SHA-256 değeri ve kayıt sırası üzerinden orijinal metne bağlanır. Nintendo WFC, Wii sistem belleği, SD kart, kayıt ve veri uyarıları bankasında 92 kayıt (88 Türkçe, 4 noktalama/kontrol kaydı kaynak aynısı). Etkinlik bankasında 207 kayıt (162 Türkçe, 45 boş kontrol dizisi aynıdır). Çeviriler özgün kayıtlardaki kontrol parametreleri, özel adlar ve satır sonlarına bağlıdır.
- Sistem bankasının 24 fiziksel kopyası ve etkinlik bankasının tek kaynak kopyası, toplam 25 fiziksel banka, 2415 kayıt ve 2274 değişen fiziksel metin. Eski 22 bağımsız MSBIN kopyası korunur. Native ARC üye başlıkları, hedef dışı üyeler ve padding özgün kaynakla karşılaştırılır. 17 şarkı listesi kopyası birebir kaynak; gerçek müzik/ses/video/şarkı sözleri değiştirilmedi.
- Güncel 30 ARC, 19 bağımsız MSBIN, 5 RFNT = 54 gerçek FST hedefi, 28311740 bayt; ARC toplam 27197062 bayt. 42 yeni benzersiz native banka / 69 fiziksel kopya hâlâ bekliyor. FONT HATA 0, HATA 0, ARC HATA 0; Wii/Dolphin testi yapılmadı.

## Kupa açıklamaları ilk grup (30 Aralık)

- sc_tyfiglist_en.pac native üye [13], gerçek 544 açıklama, SHA-256 5909b46bfc403f6cf9eb7ba1099af9c4d6434d40ab2a5fb79ea8ce2c3b171dff. Bütün kayıtlar ceviri/arc_extra.csv içinde kaynak baytlarına bağlıdır. İlk 80 kayıttan 76 gerçek açıklama çevrildi; 468 açıklama kaynak aynısı (4 silah/teknik içerik korunmuş, 464 henüz çevrilmedi).
- Bütün 76 açıklamada kaynak renk ve bitiş kontrol baytları, kaynak satır sayısı ve satır başına kaynak latin12 native RFNT font advance genişliği üst sınırı korundu. Bağımsız arc_dogrula.py bunu her kayıt için tekrar ölçer. Kupa/oyun adları, diğer üyeler ve medya özgün kalır.
- Yalnız yeni sc_tyfiglist_en.pac (1186147 bayt) ve XML eklendi; önceki 54 payload byte-identical. Güncel 55 FST hedefi 29497887 bayt, 31 ARC toplam 28383209 bayt. Kaynak banka envanteri dışında 41 benzersiz / 68 fiziksel aday, ayrıca bu bankadaki 468 henüz Türkçe olmayan açıklama kaldı. FONT HATA 0, HATA 0, ARC HATA 0; Wii/Dolphin testi yok.

## Kupa açıklamaları ikinci grup (30 Aralık)

- Aynı native banka içinde 80–199 aralığındaki 120 kaynak kayıt tek tek incelendi; 109 yeni Türkçe açıklama, 11 teknik silah/medya bağlantılı kayıt kaynak aynısı. Önceki 76 Türkçe açıklama ve diğer 299 ek banka kaydı değişmedi. Toplam 185/544 kupa açıklaması Türkçe; 359 özgün açıklama sürüyor (15 ayrılmış teknik/medya kaydı ve 344 incelenecek kayıt).
- Her yeni açıklama orijinal kontrol baytları, satır sayısı ve kaynak latin12 RFNT satır advance genişliği üst sınırına bağımsız olarak uyar. Önceki 54 hedef, XML, diğer üyeler ve bütün medya aynı. Yalnız sc_tyfiglist_en.pac değişti (1184419 B). Güncel 55 hedef 29496159 bayt, 31 native ARC 28381481 bayt. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz/Dolphin testi yok.

## Kupa açıklamaları üçüncü grup (30 Aralık)

- Aynı native bankada 200–319 arasındaki 120 kayıt tek tek incelendi: 111 yeni Türkçe açıklama, 9 teknik silah/medya bağlantılı açıklama kaynak aynısı. Önceki 185 Türkçe açıklama ve diğer 299 ek banka kaydı değişmedi. Toplam 296/544 kupa açıklaması Türkçe, 248 kaynak açıklama kaldı (24 ayrılmış ve 224 henüz incelenmemiş).
- Her yeni açıklamada özgün kontrol baytları, satır sayısı ve latin12 RFNT kaynak satır advance genişliği üst sınırı doğrulandı. Önceki 54 hedef, XML, diğer üyeler ve medya aynıdır. Yalnız sc_tyfiglist_en.pac değişti (1182187 B). Güncel 55 hedef 29493927 bayt, 31 ARC 28379249 bayt. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz/Dolphin testi yok.

## Kupa açıklamaları dördüncü grup (30 Aralık)

- Aynı native bankada 320–439 arasındaki 120 kayıt tek tek incelendi: 113 yeni Türkçe açıklama, 7 teknik silah içerikli kayıt özgün. Önceki 296 Türkçe açıklama ve diğer 299 ek banka kaydı aynı. Toplam 409/544 kupa açıklaması Türkçe, 135 kaynak açıklama kaldı (31 ayrılmış, 104 henüz incelenmemiş).
- Her açıklamada özgün kontrol baytları, satır sayısı, latin12 RFNT kaynak satır advance genişliği üst sınırı doğrulandı. Önceki 54 hedef, XML, diğer üyeler ve medya aynı. Yalnız sc_tyfiglist_en.pac değişti (1180792 B). Güncel 55 hedef 29492532 bayt, 31 ARC 28377854 bayt. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz/Dolphin testi yok.

## Kupa açıklamaları beşinci ve son denetim grubu (30 Aralık)

- 440–543 aralığındaki 104 kaynak kayıt tek tek incelendi: 91 yeni Türkçe açıklama, 13 teknik silah içerikli kayıt özgün. Önceki 409 Türkçe açıklama ve diğer 299 ek banka kaydı değişmedi. Böylece 544 açıklamanın tamamı incelenmiş, 500 Türkçeleştirilmiş, 44 teknik silah veya medya bağlantılı açıklama kaynağında bırakılmıştır; bu grupta incelenmemiş kayıt kalmadı.
- Kaynak bırakılan kayıt sıraları: 13, 61, 77, 79, 85, 95, 101, 106, 120, 121, 122, 124, 125, 126, 199, 200, 202, 281, 290, 315, 316, 317, 318, 319, 347, 355, 385, 387, 429, 432, 437, 468, 470, 483, 496, 497, 513, 515, 519, 520, 521, 522, 523, 524. Diğer yeni banka, kupa adları, gerçek şarkı sanatçı/başlık metadata ve bütün ses/müzik/video/şarkı sözleri değiştirilmedi.
- Bütün 500 Türkçe açıklamanın özgün kontrol baytları, satır sayısı ve latin12 RFNT kaynak satır advance genişlik üst sınırı tekrar bağımsız doğrulandı. Yalnız sc_tyfiglist_en.pac değişti (1179723 B). Önceki 54 hedef ve XML aynı. Güncel 55 hedef 29491463 bayt, 31 ARC 28376785 bayt; FONT HATA 0, HATA 0, ARC HATA 0. Cihaz/Dolphin testi yok. Başka 41 native banka/68 kopya hâlâ beklemektedir.

## Native açılma bildirimleri, kumanda aktarımı ve özel maç (30 Aralık)

- 3 ek kaynak banka: 53a17342 (141 açılma/başarı bildirimi, 139 Türkçe ve 2 özgün placeholder); 7034a32b (19 Wii Remote ad/veri aktarımı, 17 Türkçe ve 2 özgün kontrol kaydı); 04775439 (59 özel maç kuralı, 50 Türkçe ve 9 özgün/aynı). 219 yeni CSV kaydı, 206 değişen. Önceki 843 ek banka kaydının tamamı byte-exact. Kaynak SHA-256 ve sıra ile bağlıdır, sahip olunan oyun/karakter/sahne adları korunur.
- 6 fiziksel banka kopyası/520 kayıt/501 değişen metin; Brawl ana menüsü ve diğer 3 ARC'de uygulandı. Müzik parçası kazanımı sayısal arayüz bildirimlerinden ibarettir; gerçek parça adı, sanatçı ve telif metadata bankaları ve ses/müzik/video/şarkı sözleri özgün.
- Güncel 33 ARC, 19 bağımsız MSBIN, 5 font = 57 gerçek FST hedefi, 31262157 bayt. ARC toplam 30147479 B; 6 ek banka 1062 kayıt, 956 değişen benzersiz kayıt, 32 fiziksel kopya/3479 kayıt/3275 değişen. 38 başka native banka/62 kopya bekliyor. FONT HATA 0, HATA 0, ARC HATA 0. Wii/Dolphin testi yok.

## Native macera haritası, maç kuralı ve çıkartma envanteri (30 Aralık)

- 3 kaynak SHA+ordinal banka: c5201f78 (36 macera harita adı ve oyuncu etiketi; 33 Türkçe, 3 özgün özel ad); e8dc74bc (147 maç kuralı ve eşya açıklaması; 133 Türkçe, 14 özel ad/kontrol veya teknik silah açıklaması özgün); b6e8680a (40 çıkartma envanteri arayüzü; 40 Türkçe). Özgün önceki item_name tablosuyla eşleşen eşya adlarında aynı çeviri kullanıldı. 223 yeni CSV kaydı/206 değişen, önceki 1062 kayıt tamamen aynı.
- 6 native fiziksel banka/553 kayıt/505 değişen metin. 6 ilgili ARC hedefinin 5'i mevcut, 1'i yeni sc_selcharacter2_en.pac. Diğer bütün hedefler, hedef dışı native üyeler ve korunan şarkı isimleri/medya özgün.
- Güncel 34 ARC, 19 bağımsız MSBIN, 5 font = 58 FST hedefi, 32034477 bayt; ARC toplam 30919799 bayt. 9 ek banka/1285 satır/1162 değişen benzersiz kayıt, 38 fiziksel kopya/4032 satır/3780 fiziksel değişiklik. 35 başka native banka/56 kopya bekliyor. FONT HATA 0, HATA 0, ARC HATA 0; Wii/Dolphin testi yok.

## Native kumanda, arkadaş listesi, sıralı maç ve turnuva (30 Aralık)

- 4 kaynak SHA+ordinal banka: 44a460c2 kumanda ayarları 34/33 Türkçe; 4d97ed76 arkadaş listesi 38/37; 37490c5a sıralı maç 44/32; e344d38f turnuva 56/41. Toplam 172 yeni kayıt/143 Türkçe, önceki 1285 kayıt tamamen aynı. Sayılar, boş kayıtlar ve CPU gibi sabit etiketler korunur.
- 5 fiziksel banka/216 kayıt/175 değişen metin. Önceki ve yeni tüm kayıtlar için NN/cc dışında KK/MM/EE/44/::/...../ϴ/)333 gibi yazdırılabilir native kontrol parametreleri hem builder hem bağımsız denetimde ayrıca korunur. Diğer ARC üyeleri ve bütün müzik/ses/video/şarkı metadata aynıdır.
- Güncel 36 ARC +19 bağımsız MSBIN +5 font = 60 FST hedefi, 32575223 bayt. ARC toplam 31460545 bayt; 13 ek banka 1457 satır, 1305 değişen benzersiz kayıt, 43 fiziksel kopya/4248 satır/3955 fiziksel değişiklik. 31 başka native banka/51 kopya bekliyor. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz/Dolphin testi yok.

## Native izleyici, paylaşma, karakter seçimi ve sonuç ekranı (30 Aralık)

- 4 kaynak SHA+ordinal banka: 54725cc9 WiiConnect24/izleyici 31/28 Türkçe, ab4c08d6 paylaşma 25/24, b3d4f2f8 karakter seçimi 33/24, 40c20eaf maç sonucu 17/15. 106 yeni kayıt/91 Türkçe; önceki 1457 kayıt tamamen aynı. Dummy, sayı, sabit CPU ve boş/kontrol placeholder kaynakta bırakıldı.
- 7 fiziksel native banka/189 kayıt/163 değişiklik, 7 ARC; yalnız sc_simple_result_en.pac yeni. Z/L/VTO native kontrol parametreleri de artık hem builder hem bağımsız denetimde korunur. Diğer bütün üyeler, ses/müzik/video ve gerçek parça metadata özgün.
- Güncel 37 ARC +19 bağımsız MSBIN +5 font = 61 FST hedefi, 32816116 bayt. ARC toplam 31701438 B; 17 ek banka 1563 kayıt, 1396 değişen benzersiz, 50 fiziksel kopya/4437 kayıt/4118 değişen. 27 başka native banka/44 kopya bekliyor. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz/Dolphin testi yok.

## Native macera ad, zorluk, kayıt ve üye seçimi (30 Aralık)

- 4 kaynak SHA+ordinal banka: 1652df65 ad seçimi 9/5 Türkçe, 057c94d2 zorluk 5/4, 8aa6f6d2 kayıt yükleme 13/10, 53a370b8 üye seçimi 4/2. Toplam 31 yeni kayıt/21 Türkçe; önceki 1563 kayıt tamamen aynı. Boş/placeholder/sabit Normal ve yüzde ibaresi özgün kaldı.
- 4 fiziksel banka, 31 kayıt/21 değişen metin, 3 ARC; yeni sc_adv_name_en.pac ve sc_adv_selchrc_en.pac. GG ve ** görünür native parametreleri de builder ve bağımsız kayıt denetiminde korunur. Tüm önceki hedef dışı üyeler, gerçek parça metadata ve medya aynı.
- Güncel 39 ARC +19 bağımsız MSBIN +5 font = 63 gerçek FST hedefi, 33154541 bayt. ARC toplam 32039863 B; 21 ek banka 1594 kayıt/1417 değişen benzersiz, 54 fiziksel kopya/4468 kayıt/4139 değişen. 23 başka banka/40 kopya bekliyor. FONT HATA 0, HATA 0, ARC HATA 0; cihaz testi yok.

## Native veri silme, sahne kayıt, turnuva ve kupa sergileme (30 Aralık)

- 4 kaynak SHA+ordinal banka: bd4fd189 silme onayı 6/6 Türkçe; c6b55006 sahne kaydetme 6/6; 38c99c60 turnuva girişi 13/11; 161d7915 kupa sergileme 7/7. Toplam 32 yeni kayıt/30 Türkçe ve 2 özgün boş kayıt; önceki 1594 kayıt tamamen aynı.
- 4 fiziksel native banka/32 kayıt/30 değişiklik, 4 ARC. Yeni tek sc_tour_entry_en.pac; diğer üç hedef daha önce mevcuttu. UU ve ]] native parametreleri ayrıca builder ve bağımsız denetime eklendi. Ses/müzik/video/gerçek medya metadata, tüm diğer ARC üyeleri özgün.
- Güncel 40 ARC +19 bağımsız MSBIN +5 font = 64 FST hedefi, 33851269 bayt. ARC 32736591 B; 25 ek banka 1626 kayıt/1447 değişen benzersiz kayıt, 58 fiziksel kopya/4500 kayıt/4169 değişiklik. 19 başka native banka/36 kopya kaldı. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz testi yok.

## Native mini oyun, oyun sonu, sahne yükleme ve bağlantı durumu (30 Aralık)

- 4 kaynak SHA+ordinal banka: 3dfedd99 Coin Shooter 3/3 Türkçe, 5e674644 yenilen etiketi 1/1, d55e5366 sahne yükleme 3/3, 8dc9594b bağlantı durumu 6/6. Toplam 13 yeni kayıt ve tümü Türkçe. Önceki 1626 kayıt tamamen aynı.
- 4 fiziksel banka/13 kayıt/13 değişiklik, 4 ARC. Yeni if_coinshooter_en.pac ve sc_gameover_en.pac; diğer iki hedef mevcuttu. Hedef dışı tüm üyeler, gerçek müzik/ses/video ve parça metadata özgün.
- Güncel 42 ARC +19 bağımsız MSBIN +5 font = 66 FST hedefi, 35064516 bayt. ARC 33949838 B; 29 ek banka 1639 kayıt/1460 değişen benzersiz, 62 fiziksel kopya/4513 kayıt/4182 değişen. 15 başka native banka/32 kopya kaldı. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz testi yok.

## Native Challenge görev açıklamaları ilk grup (30 Aralık)

- sc_clear_getter_en.pac native üye [0,1], SHA-256 bce193612769008915aca80ebb45a65eda06835702cf8a7927598b61f63fffd0. Kaynak yapısı 129 üçlü: ödül adı + iki görev açıklaması varyantı. 387 kayıt kaynakla bağlı, ilk 120 satırdaki 78 sıradan görev açıklaması Türkçe; 40 ödül adı ve iki gizli müzik parçası sayımı özgün, kalan 267 kayıt özgün. Bağımsız denetim tüm 129 ödül adının, müzik bağlantılı kaynak satırlarının ve ???? belirteçlerinin kaynağa birebir uygunluğunu zorunlu tutar.
- Önceki 1639 CSV kaydı, 66 yama payload'u, hedef dışı ARC üyeleri ve gerçek müzik/ses/video/şarkı metadata korunmuştur. Yeni tek sc_clear_getter_en.pac 1905086 B. Güncel 43 ARC +19 bağımsız MSBIN +5 font = 67 FST hedefi, 36969602 bayt. ARC 35854924 B; 30 ek banka 2026 kayıt/1538 değişen benzersiz, 63 fiziksel kopya/4900 kayıt/4260 değişen. 14 başka native banka/31 kopya, ayrıca Challenge görevlerinin kalan 178 açıklaması incelenmemiştir. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz testi yok.

## Native Challenge görev açıklamaları ikinci grup (30 Aralık)

- Aynı native banka 120–239 aralığındaki 120 kaynak kayıttan 80 görev açıklaması Türkçeleştirildi, 40 ödül adı özgün. Önceki 78 Türkçe görev ve diğer 1946 CSV kaydı tamamen aynı. Toplam 158/258 görev açıklaması Türkçe, 2 gizli müzik parçası sayımı özgün, kalan 98 görev henüz incelenmemiştir. 129 ödül adı ve müzik/medya kaynak metni bağımsız doğrulanır; ???? ve satır sayıları korunur.
- Yalnız sc_clear_getter_en.pac değişti (1905300 B), kalan 66 hedef ve XML aynı. Güncel 67 FST hedefi 36969816 bayt, 43 ARC 35855138 bayt; 30 ek banka/2026 kayıt/1618 değişen benzersiz, 63 fiziksel kopya/4900 kayıt/4340 fiziksel değişiklik. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz testi yok.

## Native Challenge görev açıklamaları son grup (30 Aralık)

- 240–386 aralığındaki son 147 kaynak kayıttan 92 normal görev açıklaması ve 3 final iletişim etiketi Türkçeleştirildi; dört müzik toplama görevi ve 48 ödül adı özgün. Önceki 1931 kayıt tamamen aynı. Kaynak yapısı kesinleştirildi: 0–383, 128 üçlü (128 ödül adı ve 256 görev açıklaması); 384–386 üç ayrı iletişim etiketi, ödül adı değildir.
- 387 kaydın tamamı incelendi. 250/256 görev açıklaması Türkçe, 6 müzik toplama görevi (4, 5, 268, 269, 379, 380) özgün ve 128 ödül adı özgün. Son üç etiket Türkçe. Toplam 253/387 Türkçe, incelenmemiş görev kaydı kalmadı. Bağımsız denetim bütün 128 ödül adı, müzik görevleri, ???? kontrol belirteçleri ve satır sayılarını zorunlu korur.
- Yalnız sc_clear_getter_en.pac değişti (1905362 B), önceki diğer 66 hedef ve XML aynı. 67 FST hedefi 36969878 bayt; 43 ARC 35855200 B; 30 ek banka/2026 kayıt/1713 değişen benzersiz, 63 fiziksel kopya/4900 kayıt/4435 fiziksel değişiklik. 14 başka banka/31 kopya bekliyor. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz testi yok.

## Native çıkartma etki alanları (30 Aralık)

- Aynı 799 kayıtlı SHA 5c58d7658c282e02d99683fcea4a979caf144cf910e22e8f38caf2bbcb10f217 bankası sc_adv_seal_en.pac [11] ve sc_seallist_en.pac [3] içinde birebir kaynak kopyasıdır. 700 boş, 30 yalnız kontrol kodlu, 69 görünür satırın tamamı incelendi. 25 sıradan etki/listeleme/taşıma alanı Türkçeleştirildi (50 fiziksel); diğer 44 saldırı/özel eşya/teknik satırı özgün. Korunan 774 kayıt, +/− işaretleri, native kontrol kodları, boş satırlar ve önceki 2026 CSV kaydı birebir doğrulandı. Oyun adları, özel isimler, şarkı/medya ve hedef dışı ARC üyeleri korunmuştur.
- Önceki 67 hedeften yalnız sc_adv_seal_en.pac değişti (1828920 B), yeni sc_seallist_en.pac 215561 B. 68 FST hedefi 37185515 B, 44 ARC 36070837 B. 31 ek banka/2825 kayıt/1738 değişen benzersiz, 65 fiziksel kopya/6498 kayıt/4485 fiziksel değişiklik. 13 başka banka/29 kopya kaldı. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz testi yok.

## Kalan native menü alanları ve metadata envanteri (30 Aralık)

- 5 ayrı bankada 25 sıradan UI kaydı Türkçeleştirildi (38 fiziksel): 0f9c997063 mini oyun açıklamaları 9/16, bb8c26f930 sahne yapıcı genel etiketi 1/42 (6 kopya), 14d781b9de seyirci/oyun içi jeton arayüzü 6/8, 4e60ae352b İngilizce ESRB uyarısı 1/3 (Fransızca/İspanyolca özgün), 9b67f7064a kupa genel kategori adları 8/33 (2 kopya). Diğer 77 kaydın kaynak metni korunur: bütün 41 sahne adı, özel oyun/kategori isimleri, dil varyantları, kontrol/boş alanlar. Önceki 2825 CSV kaydı birebir aynıdır; bağımsız denetim her yeni bankada ordinal bazında kaynak korunmasını zorunlu tutar.
- 69 FST hedefi 37253313 B, 45 ARC 36138635 B; 36 ek banka/2927 kayıt/1763 değişen benzersiz, 76 fiziksel kopya/6843 kayıt/4523 fiziksel değişiklik. FONT HATA 0, HATA 0, ARC HATA 0. Cihaz testi yok.
- Kalan 8 banka/18 fiziksel kopya kaynak başlığı, kişi/karakter adı, müzik/film başlığı veya kredi metadata sınıfına girer, sıradan UI olarak değiştirilmedi. Aşağıda fiziksel kaynak envanteri (SHA başlangıcı, benzersiz kayıt sayısı, fiziksel kopya, sınıf):
  - b10758b1b9: 1088 × 6 — Kupa adı ve oyun kaynak başlıkları; kaynak aynen.
  - 6fb81ef6ba: 700 × 6 — Çıkartma adı ve oyun kaynak başlıkları; kaynak aynen.
  - ce3929023e: 85 × 1 — Müzik telif/beste/düzenleme bilgileri; kaynak aynen.
  - e344dd1e57: 79 × 1 — Müzik düzenleyen/besteci bilgileri; kaynak aynen.
  - eec428a8bf: 101 × 1 — Video/karakter/sahne başlıkları; kaynak aynen.
  - 1efe8dd9c5: 124 × 1 — Oyun serisi/kaynak müzik metadata; kaynak aynen.
  - a3a89e61c5: 773 × 1 — Personel ve katkıcı kredileri; kaynak aynen.
  - 5a23e0a3fa: 820 × 1 — Chronicle yıl/oyun başlıkları; kaynak aynen.

## Native HOME menüsü (31 Aralık)

- Gerçek PAL /system/homebutton/home_eng.pac: ARC 5 üye. İngilizce sütundaki dört uyarı kaynak SHA-256 ile doğrulanıp Türkçeleştirildi. 18 gerçek I4 TPL etiketinden 14 tanesi Türkçeleştirildi, 4 oyuncu simgesi özgün. Kaynak U8 başka oyunda doğrulanmış sürümle bayt bayt aynı; 13 yeni RFNT glifi (14→16 doku sayfası), bütün 108 eski metrik/glif korunur. U8 içinde 86 diğer üye, dış ARC içinde ses/config üyeleri byte-exact, medya değiştirilmedi.
- Yalnız yeni home_eng.pac 919168 B, toplam 70 FST hedefi 38172481 B. home_dogrula.py bağımsız EN sütunu, I4 raster, RFNT eşleme/metrik/piksel ve dış ARC metadata kontrolü: HOME HATA 0. Cihaz/Dolphin testi yok.

## Native bilek kayışı uyarıları ve yükleniyor etiketi (31 Aralık)

- PAL sc_strap_en.pac içindeki gerçek üç English CMPR TEX0 yalnız metin alanı (MenBoot00_En, MenBoot01_En, MenBoot02_En) ve I4 nowloading etiketi Türkçeleştirildi. Dört görüntünün özgün boyutları, TEX0 başlıkları, BRRES üyelerindeki diğer bütün baytlar, kumanda çizimleri, logo, modeller, animasyonlar ve önceki ESRB MSBIN çevirisi korunmuştur. Dört özgün TEX0 SHA-256 değeri ile bağlı CSV, yeniden üretim ve bağımsız piksel/başlık denetimi STRAP HATA 0.
- Yalnız mevcut sc_strap_en.pac değişti (67831→60641 B); 70 FST hedefi, 38165291 B. Cihaz/Dolphin testi yapılmadı.

## Özgün kaynak dil karşılaştırması (31 Aralık)

- `ceviri/dil_karsilastirma.csv`: 8508 fiziksel kaynak satırı (737 bağımsız MSBIN, 6843 ek ARC bankası, 924 native MSBIN runtime kopyası, 4 HOME uyarısı). FR/DE/IT/ES dillerinin her birinde 8454 kaynak değer, NL 70, JP 4; toplam 33890 ek dil değeri. 54 bağımsız EN satırının FST'de karşılık gelen dil dosyası yoktur; PRESENT alanı eksik dili kaynakta mevcut boş satırdan ayırır.
- Native FST dosya yolları, SHA-256, ARC member başlık zinciri ve ordinal, mevcut canonical CSV anahtarları, MSBIN offset tablosu ve ham kontrol baytlarının yeniden kodlanmasıyla ispatlanmıştır. HOME kaynak UTF-16 BE tablosunun 7 özgün sütunu aynı kaynak member'dan alınır. Şarkı başlığı bankası ve tüm medya/metadata yamaları değiştirilmedi.
- `python araclar/dil_karsilastirma.py --write` yalnız yeni karşılaştırma CSV'sini üretir; `python araclar/dil_karsilastirma.py` salt okunur doğrular. Ek kaynaklar RSBP01 locale_source/DATA/files altındaki seçili 183 PAL menü arşividir; --locale-source başka doğrulanmış çıkarım dizini kabul eder. Mevcut 5 canonical CSV ile 70 payload + XML'in 76 dosyası SHA-256 birebir kaldı; FONT/ARC/HOME/STRAP HATA 0. Cihaz/Dolphin testi yok.

## Düzenlenebilir native font girdileri (31 Aralık)

`varliklar/font/` içinde 5 oyun RFNT fontunun 30 yeni Türkçe glifi ve gerçek HOME içindeki 13 yeni RFNT glifi için toplam 43 native I4 P2 PGM maskesi bulunur. Her maske 0..15 gerçek nibble, kaynak fontun native hücre boyutunda; tam atlas/medya kopyalanmadı. `plan.json` orijinal font/container ve ilk yayımlanan yama SHA-256, kaynak/çıktı RFNT blok sayısı, native GID/Unicode, CWDH metrik ve ROI, ilk maskenin hash'ini kaydeder. Tüm orijinal CMAP eşlemeleri korunur, yeni alias yok.

Oyun fontu `font_native.py` ve HOME `home_menu.py` girdileri `font_varliklari.py` üzerinden tüketir. Bağımsız `font_dogrula.py` gerçek RFNT blok sayısı, FINF pointer ve sıfır terminale ulaşan döngüsüz CMAP zinciri; maskeler, metrikler ve target dışı yerel atlas nibble'larını doğrular. HOME fontu aynı strict native denetimden geçer. Beş font dosyası ve `home_eng.pac` yeniden üretiminde byte-exact; mevcut 70 yama hedefi/XML, canonical CSV/dil karşılaştırma ve medya değişmedi. Tam HATA0; cihaz testi bekliyor.


### Düzenlenebilir native HOME/strap bitmap girdileri

varliklar/bitmap/ altında 14 gerçek HOME I4 etiket maskesi ve üç CMPR MenBoot English TEX0 ile bir I4 nowloading etiketinin gerçek native metin maskeleri, toplam 18 PNG bulunur. I4 girişleri gerçek 0..15 nibble değerlerini ×17; CMPR girişleri önceki yamanın gerçek selector değerlerini 0/85/170/255 olarak saklar. TEX0 RGB565 renk uçları, header, native pad piksel, kaynak/çıktı SHA-256, BRRES ARC üye ve ofset kimliği, kaynak/çeviri metni planda doğrulanır. Tam uzak kaynak arşiv veya özgün sanat kopyalanmaz.

Normal üretici home_menu.py ve strap_grafik.py bu maskeleri tüketir. Önceki varliklar/font/ altındaki 43 gerçek kaynak-bağlı I4 glif maskesi aynen kalmıştır. python -B araclar/bitmap_assets.py, python -B araclar/yama_uret.py --check (yazmadan tüm 70 önceki payload/XML byte eşitliği) ve python -B araclar/dogrula.py. Canonical kaynak, mevcut yama, medya değişmedi; cihaz/Dolphin testi yapılmadı.

## Menü görselleri (1 Ocak 2027)

- Menülerde resim olarak duran 377 İngilizce yazı dokusu (başlıklar, sahne adları, kurallar, turnuva, "Nasıl Oynanır") `araclar/menu_gorsel.py` ile Türkçe çizildi. Tablo: `ceviri/menu_gorsel.json` (anahtar: özgün doku SHA-256; `/` satır, `|` ayrı parça, `=` özgün parça, `^` baştaki simgeyi koru).
- Çalıştırma: `python -X utf8 araclar/menu_gorsel.py <çıkarılmış files dizini> [--dogrula] [--onizleme <dizin>]`. `yama_uret.py` de aynı adımı çağırır.
- Doğrulama: değişen 51 arşivde doku veri aralıkları dışında tek bayt farkı yok.
- **Doğrulanmadı:** Dolphin'de açılış ve kayıt sorusu görüldü; otomatik tuş girişi kayıt sorusunu geçemediği için menüler oyun içinde görülmedi (yamasız oyunda da aynı). `dogrula.py`/`yama_uret.py --check` bu değişiklikten sonra çalıştırılmadı.
- Çevrilmeyen: oyun/seri logoları, karakter özel adları, konsol adları; renkli ve kare biçimli dokular henüz taranmadı.
- `menu/` altındaki .brres arşivlerindeki (ana menü başlıkları, sonuç ekranı, kupa denemesi, yeni dövüşçü) yazılar da aynı tabloyla çevrildi (4 arşiv).
