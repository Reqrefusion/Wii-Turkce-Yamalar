# Pandora's Tower Türkçe yama

## Dolphin kontrolü ve ek kaynaklar

Oyunun kullandığı ikinci ALFT fontu ve İngilizce menü kaynakları \`pac_base.aar\` ile \`pac_base_lang.aar\` içindedir. İngilizce altyazı seçin. \`ceviri/msbt/PAC.csv\` içindeki 31 mesaj dosyasında 2.065 kayıt vardır. TR alanı boşsa kaynak korunur. İlk sürümde 261 kayıt çevrildi. Eğitim, eşya ve arşiv metinlerinin bir bölümü hâlâ İngilizcedir. Doğrulayıcı iki arşivi de açıp değişmeyen alt dosyaları ve yeniden oluşturulan mesajları karşılaştırır.

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Pandora's Tower |
| Title ID | `SX3P01` |
| Bölge | PAL |
| WBFS klasörü | `Pandora s Tower [SX3P01]` |
| Kaynak imaj | `E:\wbfs\Pandora s Tower [SX3P01]\SX3P01.wbfs` (2962 MiB) |
| Veri dosyası sayısı | 6254 |
| Durum | Tamamlandı — 4845/4845 mesaj çevrildi, ALFT/ALIG fontuna Türkçe glifler eklendi, 6 dil için Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | MSBT:10334, metin:3, CSV:2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SX3P01.txt`](../raporlar/dosya-listeleri/SX3P01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- 10.334 MSBT dosyası 6 dil klasöründeki kopyalardır; benzersiz İngilizce dosya sayısı
  1.719 `event/message/ENG` + 3 `window/ENG/msg_data` = 1.722'dir.
- **Çeviri:** 1626 dosyada 5255 etiket; **4845/4845 dolu mesaj çevrildi**
  (`ceviri/msbt/SX3P01.csv`, sütunlar: `dosya,anahtar,EN,TR`).
  - Cümleler satır sonları kaldırılarak bütün çevrildi, sonra aynı sayıda satıra dengeli sarıldı.
  - `\n`, `[0]`, `[1]`, `[2]`, `%l[1]`, `%l[0]`, `%ls` kontrol kodlarının sayıları kaynakla aynı (0 fark).
  - Çeviri makine destekli üretildi; isim/terim gözden geçirmesi önerilir.
- **Font çözümü (`main/font.aft`, ALFT + gömülü ALIG):**
  - Font atlası 256x18213, 4-bit alfa; glifler 8 sütun × 39 px satır, hücre adımı 30 px.
  - ALFT tablosu Shift-JIS eşlemesi kullanır. Nadir kullanılan 6 sembolün glif yuvaları Türkçe
    harflerle değiştirildi ve genişlik tablosu güncellendi:

    | Türkçe | Yedek karakter (Shift-JIS) | Glif indeksi |
    |---|---|---|
    | `ğ` | `〆` | 181 |
    | `Ğ` | `〇` | 182 |
    | `ı` | `々` | 180 |
    | `İ` | `〒` | 258 |
    | `ş` | `→` | 259 |
    | `Ş` | `←` | 260 |

  - Glifler Georgia (34 px, baseline 31) ile üretilip ALIG atlasına 4-bit alfa olarak çizildi.
  - MSBT yazılırken Türkçe harfler bu yedek karakterlere dönüştürülür; oyunun UTF-8 → Shift-JIS
    dönüşümü üzerinden doğru glife ulaşması hedeflenir.
- **Riivolution yaması:** `yama/riivolution/SX3P01.xml` + 6 dilde 9.744 MSBT + `main/font.aft`
  = **9.745 dosya, ~20,9 MB**.
- **Doğrulama:** 9.744 MSBT dosyası yeniden okunup yedek karakterler geri çevrilerek CSV ile
  karşılaştırıldı: **29.070 mesaj kontrolü, 0 hata**; XML'de eksik dosya yok.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

`yama/riivolution/` klasörünün içeriğini SD kartın köküne kopyalayın:

```
SD:/riivolution/SX3P01.xml
SD:/riivolution/SX3P01/files/main/font.aft
SD:/riivolution/SX3P01/files/event/message/{ENG,FRE,GER,ITA,JPN,SPA}/...
SD:/riivolution/SX3P01/files/window/{ENG,FRE,GER,ITA,JPN,SPA}/msg_data/...
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `SX3P01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Pandora's Tower Türkçe Yama` → `Türkçe yama: Açık`.
  Orijinal, değiştirilmemiş WBFS/ISO gerekir.

## Çalışma dosyaları

- Düzenleme kaynağı: `ceviri/msbt/SX3P01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"` (gerekirse WBFS'den ENG mesajları ve
  `main/font.aft` dosyasını çıkarır, fontu yamalar, 6 dile MSBT yazar, XML üretir).
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "Pandora s Tower [SX3P01]"`

## Sıradaki adımlar

1. Dolphin/gerçek cihazda menü, diyalog ve isim ekranlarını kontrol et; yedek karakterli
   gliflerin (〆, 〇, 々, 〒, →, ←) doğru Türkçe harflere dönüştüğünü doğrula.
2. Ekran görüntülerini `raporlar/` altına ekle.


### 28.12.2026 — yerel kullanıcı düzenlemeleri

46 Türkçe satır düzenlemesi kaynak sütunları değiştirilmeden işlendi. Üretici artık mevcut yama klasörünü topluca silmez; 1.626 özgün MSBT dosyasının fiziksel anahtar, kaynak metin ve sıra eşleşmesini önceden denetler. `python -B araclar/dogrula.py` bağımsız olarak 1.624 yamalanan MSBT, 5.253 yerel mesaj (4.008 değişen), 6 dilde 9.745 FST hedefi, ALFT/ALIG 6 yeni glif ve kontrol/linebreak eşleşmesini doğrular. HATA 0; cihaz testi yapılmadı.

### 30.12.2026 – doğal Türkçe redaksiyonu

Önceki kapsamlı redaksiyondan sonra kaynak İngilizce ile karşılaştırılan 31 ek bağlamsal ifade ve dilbilgisi sorunu düzeltildi. Örneğin karşılıklı dayanışma, telafi etme, mekân betimlemesi, Elena’nın konuşma dili ve yinelenen sözcükler daha doğal ve kaynak anlamına uygun hale getirildi. 31 ayrı ENG MSBT, altı dil kopyasında 186 fiziksel dosya değişti. CSV’de yalnızca 31 TR alanı değişti; dosya adları, anahtarlar, EN kaynak değerleri, kontrol kodlarının sırası ve satır sayıları aynen. Yeni satırlar en fazla 36 karakter; diğer 9.559 yama dosyası (font dahil) byte-byte aynı. Mevcut üretici ve bağımsız doğrulayıcı HATA 0: 1.624 kaynak MSBT, 5.253 mesaj, 4.008 değişik mesaj, 6 font glifi, 9.745 FST hedefi / 21.723.024 bayt. Bu ek redaksiyon sınırlı bir iyileştirmedir, tüm oyunun yeniden dil incelemesi veya cihaz testi değildir.

## Kaynak dil karşılaştırması (31.12.2026)

Gerçek PAL FST’de ENG/FRE/GER/ITA/SPA dillerinde 1.722 MSBT, JPN dilinde 1.724 MSBT bulunur. `ceviri/dil_karsilastirma.csv` 5.255 ana EN kaydının tamamını gerçek dosya yolu, native label/indeks ile beş diğer dilde eşleştirir. Japonca ayrıca loading_title_message (8) ve tutorial/chn_pullcore2_2 (2) kaynak kayıtlarını içerir: bu 10 satır sadece JP olarak işaretli, mevcut olmayan diğer dil değerleri boş (PRESENT sütunu gerçek boş kaynak ile eksik kaydı ayırır). Toplam 5.265 fiziksel satır, 26.285 ek kaynak dil değeri. Kaynak özgün UTF-16BE metin/kontrol baytları kayıpsız yeniden kodlanır; 6 Japonca CRLF satır sonu `\r\n` olarak ayrıca korunur. Yerel WIT ile yalnız FRE/GER/ITA/SPA/JPN event/message ve window/msg_data MSBT dosyaları `%LOCALAPPDATA%/Temp/opencode/wii/SX3P01/locale_source/files` altına çıkartılır; JPN tutorial alt dizini dahil. `python -B araclar/dil_karsilastirma.py --write` yeniden üretir; parametresiz aynı komut kaynak eşleşmelerini denetler. Ana SX3P01.csv ve mevcut 9.745 FST + XML SHA-256 birebir, tam bağımsız HATA 0. Diğer kaynak diller, yama çıktıları ve cihaz testi durumu aynen.

## Düzenlenebilir ALFT/ALIG font girdileri

`varliklar/glifler/glifler_calisma.png` mevcut altı değiştirilmiş Türkçe glifin gerçek native 30×39 piksel ALIG alfa maskesini, 4 bit 0–15 değerini kayıpsız 8 bit ×17 olarak saklar. `glif_manifest.json` özgün `main/font.aft` SHA256, gerçek ALFT 56 Shift-JIS aralığı ve 365 genişlik kaydı, her sembolün aralık/tekil gid ispatı, özgün ve hedef genişlik baytı, native atlas ROI, çalışma koordinatı ve kaynak/çalışma maskesi SHA değerlerini içerir. Altı yuva mevcut özgün yedek sembol eşlemeleridir; yeni native Unicode iddiası yoktur. Doğrudan kaynak ALFT tablosu, Shift-JIS sembol → gid ilişkisini kanıtlar.

`yama_uret.py` artık fontu varsayılan olarak bu çalışma PNG'sinden üretir; sistemde Georgia TTF rasterizer'ına bağlı değildir. Yalnız altı 30×39 ROI içinde native 4-bit alpha ve altı genişlik baytı yazılır; komşu nibble dahil her diğer font baytı korunur. PNG dış hücreleri değiştirilmemelidir. `python -B araclar/glif_varliklari.py --check` mevcut kaynak ve çalışma PNG ile font yamasını byte eşit üretir, tüm ROI dışı bitleri ve kaynak Shift-JIS/metric eşlemesini doğrular. `--export` özgün mevcut yamadan çalışma maskesini çıkarır, düzenlenmiş girdileri silmez/üzerine yazmaz. Cihaz/Dolphin görsel testi bekliyor.


### 01.01.2027 — tek tek dil redaksiyonu (ilk 740 kayıt)

Ana `ceviri/msbt/SX3P01.csv` tablosundaki sıfır tabanlı 0–739 kayıt, EN/TR olarak tek tek okundu; değiştirilen 27 kayıt gerçek FR/DE/IT/ES/JP kaynaklarıyla aynı native dosya/etiket üzerinden karşılaştırıldı. Açılıştaki lanet, anlatıcı altyazılarının cümle bütünlüğü, Mavda’nın konuşma dili ve eşya/çevre açıklamalarındaki anlam ve dilbilgisi hataları düzeltildi. Örneğin “insanlıktan çıkacak” ifadesi doğrudan fiziksel dönüşümü anlatan “yakında artık insan olmayacak” biçimine getirildi; ışık/karanlığın artıp azalması doğru aktarıldı. Yalnız 27 TR alanı (21 ENG MSBT, altı dilde 126 fiziksel dosya) değişti; diğer 9.619 yama dosyası ve XML birebir. Yeni görünür satır uzunlukları en çok 36 karakter, kontrol kodlarının sırası ve satır sayısı özgün EN ile aynı. Üretici ve bağımsız doğrulayıcı: 1.624 kaynak MSBT, 5.253 native mesaj, 9.745 FST hedefi/21.722.544 bayt, 6 Türkçe glif, HATA 0. Bir sonraki dil redaksiyonu 740. kayıttan başlayabilir; tüm oyun dil bakımından bitmiş sayılmaz. Cihaz/Dolphin testi yapılmadı.


### 01.01.2027 — tek tek dil redaksiyonu (ikinci 740 kayıt)

Ana çeviri tablosunun sıfır tabanlı 740–1479 kayıtları EN/TR olarak tek tek okundu ve değiştirilen 45 kayıt (37 benzersiz EN–TR ifade çifti), native dosya/etiket ile hizalanmış gerçek FR/DE/IT/ES/JP metinleriyle karşılaştırıldı. Mavda ve Elena’nın soru-cevapları, ticaret, ordunun arayışı, geçmişe ait sahnelerin altyazı akışı, lanetin etkisi ve dönüşüm kipleri düzeltildi. Örneğin “Neyi duydun?” → “Neyi?”, “Burayı arayacaklarını sanmam” → “Sizi burada arayacaklarını sanmam” ve “lanet dört bir yana yayıldı” → “lanet dört bir yana yayılıyor.” Kontrol kodu sırası ve satır sayısı kaynakla aynı, yeni satırlar görünür en çok 36 karakter. Yalnız 45 TR alanı ve 30 native MSBT’nin 180 dil kopyası değişti (270 düzeltme kullanımı); diğer 9.565 yama dosyası ve XML byte eşit. Üretici ve bağımsız yama doğrulaması HATA 0: 1.624 kaynak MSBT, 5.253 mesaj, 9.745 FST hedefi/21.721.008 bayt ve 6 Türkçe glif. Kaynak dil karşılaştırması bağımsız HATA 0: 5.265 kayıt, 26.285 ek yerel değer, 10 JP-only ve özgün UTF16/kontrol değerleri birebir. Toplam ilk 1.480 kayıt incelendi; sıradaki redaksiyon sıfır tabanlı 1480. kayıttan başlayabilir. Cihaz/Dolphin testi yapılmadı.


### 01.01.2027 — tek tek dil redaksiyonu (1480–2239)

Ana çeviri tablosundaki sıfır tabanlı 1480–2239 aralığındaki 760 kayıt EN/TR olarak tek tek incelendi; değiştirilen 54 kayıt (52 benzersiz EN–TR ifade çifti) gerçek FR/DE/IT/ES/JP metinleriyle native dosya/etiket üzerinden karşılaştırıldı. Son sahnelerdeki anlatım kipleri, birbirini takip eden altyazıların söz dizimi, Zeron ve Elena’nın dönüşüm hakkındaki konuşmaları ile gündelik dikiş/çeviri/ev işleri diyalogları düzeltildi. Örneğin “bir yaratığa benziyorsam” gerçek dönüşüm anlamındaki “bir yaratık oluyorsam”, “annem ne yapıyor” sağlık/durum merakını karşılayan “annem nasıl” biçimine getirildi. Yeni görünür satırlar en çok 36 karakter; kontrol kodu sırası ve satır sayısı özgün EN ile aynı. Yalnız 54 TR alanı, 26 ENG MSBT ve 156 fiziksel dil kopyası (324 düzeltme kullanımı) değişti; diğer 9.589 yama dosyası ve XML byte eşit. Native üretici ve bağımsız doğrulayıcı HATA 0: 1.624 kaynak MSBT, 5.253 mesaj, 9.745 FST hedefi/21.717.264 bayt ve 6 Türkçe glif. Kaynak dil doğrulaması HATA 0: 5.265 kayıt, 26.285 ek yerel değer, 10 JP-only; özgün UTF16/kontrol değerleri birebir. İlk 2.240 kayıt tek tek incelendi; sıradaki çalışma sıfır tabanlı 2240. kayıttan başlayabilir. Cihaz/Dolphin testi yapılmadı.


### 01.01.2027 — tek tek dil redaksiyonu (2240–3039)

Ana çeviri tablosunun sıfır tabanlı 2240–3039 aralığındaki 800 kayıt EN/TR olarak tek tek okundu; değiştirilen 42 benzersiz kayıt aynı native dosya/etiketteki gerçek FR/DE/IT/ES/JP metinleriyle karşılaştırıldı. Elena'nın ev işi/hediye/arkadaşlık konuşmalarında doğal Türkçe, seçim menülerinde anlam, dinî anlatıda On İki Yasa teriminin tutarlılığı ve lanetin etkileri düzeltildi. Örnekler: “Arkanı topla” → “Eşyalarını topla”, “köyümüzün suyunu kaynatmayınca berbat olurdu” → “köyümüzün suyu kaynatılmayınca berbat olurdu”; çiçeklerle ilgili sorunun anlamı ve “kıymetini bilmek” deyimi kaynakla uyumlu hâle getirildi. Yeni görünür satır uzunlukları en çok 36 karakter; kontrol kodu sırası ve satır sayısı özgün EN ile aynı. Yalnız 42 TR alanı, 38 ENG MSBT ve 228 fiziksel dil kopyası (252 düzeltme kullanımı) değişti; diğer 9.517 yama dosyası ve XML byte eşit. Native üretici ve bağımsız doğrulayıcı HATA 0: 1.624 kaynak MSBT, 5.253 mesaj, 9.745 FST hedefi/21.716.688 bayt ve 6 Türkçe glif. Kaynak dil doğrulaması HATA 0: 5.265 kayıt, 26.285 ek yerel değer, 10 JP-only; özgün UTF16/kontrol değerleri birebir. İlk 3.040 kayıt tek tek incelendi; sıradaki çalışma sıfır tabanlı 3040. kayıttan başlayabilir. Cihaz/Dolphin testi yapılmadı.


### 01.01.2027 — tek tek dil redaksiyonu (3040–3839)

Ana çeviri tablosunun sıfır tabanlı 3040–3839 aralığındaki 800 kayıt EN/TR olarak tek tek okundu; değiştirilen 42 kayıt (41 benzersiz EN–TR ifade çifti) aynı native dosya/etiketteki gerçek FR/DE/IT/ES/JP metinleriyle karşılaştırıldı. Elena’nın rüyalarındaki aile ve çocukla ilgili anlatımı, korku ve endişe diyalogları, ev işlerine ilişkin konuşmalar ve hediyeler düzeltilirken kaynak anlamı ve doğal Türkçe gözetildi. Örneğin çocuğun yüzünün gülmesini sağlamaya çalışan anne babanın anlatımında tersine dönen anlam düzeltildi; yemek karşılığındaki “Ona göre” ifadesi “Senin yaptığına göre” oldu; kardeşlerinin çocukken zayıf/mızmız olması “pek akıllı sayılmazlardı” biçiminde yorumlanmıyor. Yeni görünür satırlar en çok 36 karakter; kontrol kodu sırası ve satır sayısı özgün EN ile aynı. Yalnız 42 TR alanı, 41 ENG MSBT ve 246 fiziksel dil kopyası (252 düzeltme kullanımı) değişti; diğer 9.499 yama dosyası ve XML byte eşit. Native üretici ve bağımsız doğrulayıcı HATA 0: 1.624 kaynak MSBT, 5.253 mesaj, 9.745 FST hedefi/21.716.016 bayt ve 6 Türkçe glif. Kaynak dil doğrulaması HATA 0: 5.265 kayıt, 26.285 ek yerel değer, 10 JP-only; özgün UTF16/kontrol değerleri birebir. İlk 3.840 kayıt tek tek incelendi; sıradaki çalışma sıfır tabanlı 3840. kayıttan başlayabilir. Cihaz/Dolphin testi yapılmadı.


### 01.01.2027 — tek tek dil redaksiyonu (3840–4639)

Ana çeviri tablosunun sıfır tabanlı 3840–4639 aralığındaki 800 kayıt EN/TR olarak tek tek okundu; değiştirilen 47 kayıt (44 benzersiz EN–TR ifade çifti) aynı native dosya/etiketteki gerçek FR/DE/IT/ES/JP metinleriyle karşılaştırıldı. Elena’nın hediye, ev işi, yemek ve lanetin dönüşüm etkileri üzerine diyalogları ile sahne altyazıları düzeltildi; özgün boş, ünlem ve nefes/ses kayıtları korunmuştur. Örneğin “temiz tabak” → “tabağın bomboş” (yemeğin bitirilmiş olması), “sağ salim dönebildin” → “sağ dönmeyi başardın” (yaralı dönüş), “parmağını benimkine geçir” → “parmağını benimkinin yanına koy”; çiçeğin kitap arasında kurutulması ve eski bedene dönme anlamı kaynakla uyumlu hâle getirildi. Yeni görünür satırlar en çok 36 karakter; kontrol kodu sırası ve satır sayısı özgün EN ile aynı. Yalnız 47 TR alanı, 46 ENG MSBT ve 276 fiziksel dil kopyası (282 düzeltme kullanımı) değişti; diğer 9.469 yama dosyası ve XML byte eşit. Native üretici ve bağımsız doğrulayıcı HATA 0: 1.624 kaynak MSBT, 5.253 mesaj, 9.745 FST hedefi/21.715.824 bayt ve 6 Türkçe glif. Kaynak dil doğrulaması HATA 0: 5.265 kayıt, 26.285 ek yerel değer, 10 JP-only; özgün UTF16/kontrol değerleri birebir. İlk 4.640 kayıt tek tek incelendi; sıradaki çalışma sıfır tabanlı 4640. kayıttan başlayabilir. Cihaz/Dolphin testi yapılmadı.


### 01.01.2027 — tek tek dil redaksiyonu (4640–5254, tamamlandı)

Ana çeviri tablosunun sıfır tabanlı 4640–5254 aralığındaki son 615 kayıt EN/TR olarak tek tek okundu; değiştirilen 28 kayıt (19 benzersiz EN–TR ifade çifti) aynı native dosya/etiketteki gerçek FR/DE/IT/ES/JP metinleriyle karşılaştırıldı. Parçalı altyazılarda kitap arama ve Aeron’a yararlı bilgilerin yer aldığı cümlelerin söz dizimi, kitap adı ve son jenerikte görev adları düzeltildi. Örneğin “Bu kitapta... olmalı... Aeron’un aradığı şey...” → “Bu kitapta... Aeron’un ihtiyacı olan... bilgiler olmalı.”, ortak yönetmenler ve koro yönetiminin adları kaynak role uygun hâle getirildi. Özgün boş/ses kayıtları, kişi/şirket adları, müzik eserinin adları ve telif bildirimi korundu. Yeni görünür satırlar en çok 36 karakter; kontrol kodu sırası ve satır sayısı özgün EN ile aynı. Yalnız 28 TR alanı, 8 ENG MSBT ve 48 fiziksel dil kopyası (168 düzeltme kullanımı) değişti; diğer 9.697 yama dosyası ve XML byte eşit. Native üretici ve bağımsız doğrulayıcı HATA 0: 1.624 kaynak MSBT, 5.253 mesaj, 9.745 FST hedefi/21.716.784 bayt ve 6 Türkçe glif. Kaynak dil doğrulaması HATA 0: 5.265 kayıt, 26.285 ek yerel değer, 10 JP-only; özgün UTF16/kontrol değerleri birebir.

Yedi ardışık redaksiyon turu ile ana tablodaki 5.255 kaydın tamamı (0–5254) tek tek EN/TR olarak gözden geçirildi; toplam 285 TR kaydı düzeltildi (altı dil kopyasında toplam 1.710 düzeltme kullanımı). Düzeltmelerin her biri gerçek diğer beş dildeki hizalanmış kaynaklarla karşılaştırıldı. Bu kapsam tek tek metin redaksiyonunu tamamlar; cihaz/Dolphin görsel ve oynanış testi yapılmadı.
