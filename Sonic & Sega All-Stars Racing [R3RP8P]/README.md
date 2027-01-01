# Sonic & SEGA All-Stars Racing Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Sonic & SEGA All-Stars Racing |
| Title ID | `R3RP8P` |
| Bölge | PAL |
| WBFS klasörü | `Sonic & Sega All-Stars Racing [R3RP8P]` |
| Kaynak imaj | `E:\wbfs\Sonic & Sega All-Stars Racing [R3RP8P]\R3RP8P.wbfs` (2788 MiB) |
| Veri dosyası sayısı | 18468 |
| Durum | Planlandı — dosya taraması yapıldı, ayrıntılı inceleme bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 197, U8 arşivi (.arc): 12, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/R3RP8P.txt`](../raporlar/dosya-listeleri/R3RP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R3RP8P.xml` ve `riivolution/R3RP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

PAL İngilizce seçildiğinde Türkçeleştirilen yerel Sumo STZ metin ve font yaması. Diskin orijinal WBFS dosyasına yazılmaz. Riivolution dosyalarını SD kartın `riivolution/` klasörüne kopyalayın ve Türkçe seçeneğini etkinleştirin.

- `Resource/SumoToolResources/` altındaki 1.442 STZ arşivi incelendi. Altı zlib bloğunun yerleşimi ve RELO içindeki yer değiştirme kayıtları çözüldü. İngilizce (EN/US) 412 kaynak arşivindeki TEXT kayıtlarından 2.759 tekil satır (12.820 çalışma zamanı kaydı) çıkarıldı; 9.895 çalışma zamanı metni değişti. Özel adlar, kredi isimleri, kaynak boşlukları ve kontrol kodları gerektiğinde aynen bırakıldı. Yereldeki FR/GE/IT/SP karşılıkları CSV'de saklanıyor.
- Native PTEX/FONT tablolarına 23.670 glif kaydı eklendi; metin fontlarında ÇĞİÖŞÜçğıöşü ve yeni metinlerin gerekli Latin karakterleri kapsanır. Özgün glifler, doku sayfaları, animasyonlar ve diğer bloklar korundu. PTEX'in yeni adresli kayıtları için RELO tablosu güncellendi.
- HOME menüsünün iki CSV dosyasındaki sekiz İngilizce sistem uyarısı, 14 bitmap etiketi ve RFNT fontundaki dört eksik Türkçe karakter tamamlandı. Diğer dil sütunları değiştirilmedi.
- `ceviri/metin.csv`, `ceviri/home.csv`, `ceviri/home_grafik.csv`: düzenlenebilir kaynak/çeviri tablosu.
- `araclar/format.py`, `araclar/font.py`, `araclar/home.py`: ayrıştırıcı, üretici font ve sistem işlemi.
- `araclar/yama_uret.py`: yeniden üretim, kaynak dosyaların çıkarıldığı `%LOCALAPPDATA%/Temp/opencode/wii/R3RP8P/kaynak/DATA/files/Resource/SumoToolResources` ve `.../system/DATA/files/Resource/System/HomeButton2` dizinleri gerekir. Çeviri CSV'lerini yeniden yazmaz. Önce geçici çalışma dizininde üretir, önceki yama varsa SHA-256 değerlerini kontrol eder.
- `araclar/dogrula.py`: bağımsız doğrulayıcı; kaynak ve çıktı metinleri, font/glif/doku kayıtları, RELO, diğer bloklar, çıktı SHA'ları ve gerçek Riivolution yollarını inceler. Son çalıştırma: **HATA 0**.
- `yama/riivolution/R3RP8P.xml` ve `R3RP8P/files/`: 359 STZ + üç HOME dosyası +1 WristStrap TPL. `yama/manifest.json`: her dosyanın SHA-256 değerleri ve kapsam.
- Oyunun yerel metinleri tamamlandı. Genel durum **Kısmi**: diğer doku tabanlı yazılar/video altyazıları ayrıca incelenmedi. Ses, müzik ve diğer dil kaynakları değiştirilmedi. Wii/Dolphin cihaz testi yapılmadı; yapısal doğrulama çalışma zamanı garantisi değildir.

2 yerel CI8 640x480 kumanda güvenlik ekranı,4 metin bölgesi ve138.328 değişen indeks. RGB565 paletleri, görsel sanat, ham başlıklar ve bölge dışı indeksler byte-exact. 363 disk hedefi39.461.056B, tüm ana STZ/HOME ve bağımsız HATA 0.


### Native HUD metni (30.12.2026)

4 İngilizce normal/4:3 CommonHud STZ içinde 2 benzersiz kaynak doku, 8 fiziksel HOLD! etiketi BASILI TUT! olarak çevrildi. 544 CMPR blok/5.704 alfa pikseli değişti; kumanda ve ok çizimleri, diğer metin/varlıklar korundu. `ceviri/ui_hold.csv` düzenlenebilir, `araclar/ui_hold.py` ve `ui_hold_dogrula.py` ana zincire bağlı; dört dosya orijinal kaynaktan yeniden üretimde birebir, diğer 359 hedef ve XML aynı. 363 FST/39.461.248 bayt, HATA 0. Karma grafik/cihaz testi bekliyor.

### Doğal Türkçe redaksiyon (31.12.2026)

İngilizce ve mevcut Fransızca kaynak karşılıkları üzerinden yarış, görev, öğretici, rekor ve arayüz metinlerindeki 61 tekil ifade (102 fiziksel kayıt) düzeltildi. Örneğin `RACE YOUR BETS` → `BAHİSLER KAPANDI!`, `TIME TRIAL` → `ZAMANA KARŞI`, `LICENSE` → `EHLİYET`, turbo ve drift talimatları doğal Türkçeyle yeniden yazıldı. Satır sonları, {L} ve diğer yer tutucular korunmuştur. Beş `ceviri/metin.csv` dosyası değişti; mevcut `araclar/yama_uret.py` ile kaynak STZ'lerden yeniden üretildi. 15 STZ'nin içeriği değişti; 359 STZ, 3 HOME ve 1 WristStrap olmak üzere 363 hedef / 39.461.312 bayt. 12.820 çalışma zamanı kaydından 9.899'u çevrilmiş, 23.670 font glifi korunmaktadır. Bağımsız `araclar/dogrula.py`: **HATA 0** (STZ, native font/RELO, HUD ve sistem dahil). Ses/müzik/video ve metin dışı varlıklar değiştirilmedi. Wii/Dolphin testi yapılmadı.

### Kaynakta kalan etiket denetimi (31.12.2026)

890 benzersiz / 2.921 fiziksel kaynak-korunan metin incelendi; 158 benzersiz metnin FR/GE/IT/SP karşılığında farklı yerelleştirme bulundu. Bunlardan açıkça kullanıcı arayüzü olan 7 ifade (19 fiziksel TEXT kaydı) eklendi: Wii kumandası, pist süreleri, dört karakter çifti bağlacı ve ChuChu pilotları. Karakter adları birebir, oyun/müzik eser adları, jenerik, kontrol ve sayısal yer tutucular korunmuştur. 4 CSV tablosu güncellendi; 8 STZ içeriği değişti (iki TrackIntro müzik gösterimi STZ'sindeki yalnız aynı karakter adı etiketleri, ses veya müzik verisi değil). 2.759 benzersiz / 12.820 fiziksel kayıt, 9.918 Türkçeleştirilen, 23.670 glif; 359 STZ, 3 HOME ve 1 WristStrap toplam 363 hedef / 39.461.376 bayt. Bağımsız dogrula.py HATA 0, HOME, HUD ve strap yerel kaynak denetimleri başarılı. Wii/Dolphin çalışma zamanı testi yapılmadı.

## Düzenlenebilir native font ve sistem yazı girdileri

- `varliklar/glifler/`: 222 kaynak STZ içindeki 844 yeni native PTEX font sayfası / 23.670 gerçek ek glif kaydı. Native CMPR/I4 byte dizisi ve **tüm** codepoint/ROI/metrik kayıtları tamamen aynı olan sayfalar ortak çalışma girdisine bağlandı: 562 benzersiz RGBA PNG. Yalnız daha önce üretmiş olduğumuz yeni glif sayfaları saklanır, özgün atlaslar/sanat/oyun arşivleri değil. `native_pages.zlib` yeni sayfaların sıkıştırılmış native CMPR+I4 referans baytlarını içerir; `glif_manifest.json` gerçek STZ yolu/blok/font kimliği, kaynak PTEX/FONT SHA256, özgün font kayıt SHA, eklenen texture hash, native ölçüler, glif koordinat/metrikler ve çalışma/native SHA değerlerini taşır.
- Normal `font.patch` artık mevcut Türkçe glif kapsamı için kayıtlı çalışma PNG'lerini kullanır. Değişmeyen pikseller exact native referans baytlarından gelir; alfa düzenlemesi yalnız ilgili I4 nibble'ını değiştirir. Renk düzenlemesinde yalnız gerekli CMPR bloklar kodlanır; diğer glif veya dış alanı etkileyen native renk değişikliği reddedilir. PNG'deki dış hücreler değişmez. Yeni karakter kapsamı eklenirse mevcut manifestteki native glif düzeniyle uyuşmazlık açık hata verir; yeni kapsam için yeni kaynak doğrulamalı maskeler hazırlanmalıdır.
- `varliklar/sistem/`: 4 HOME RFNT glifinin gerçek I4 hücreleri, 14 HOME yazı-only TPL maskesi ve 2 özgün strap CI8 dokusunun yalnız 4 yazı bölgesi (4 paletli ROI PNG). HOME kaynak/target RFNT SHA, temel/native hedef glif ID/metrik, I4 atlas ROI; TPL header, bbox, source/target SHA; strap source palette RGB565 SHA ve native indeks/ROI ofset kanıtı tutulur. Normal HOME ve strap üretimi PNG girdilerini okur; özgün paletler, ikonlar, sanat ve dış indeksler aynen kalır.
- `python -B araclar/glif_varliklari.py --check` fontlu 222 STZ'nin tamamını mevcut yamaya byte eşit yeniden üretir; `python -B araclar/grafik_varliklari.py --check` tüm HOME arşivi ve strap TPL'yi byte eşit üretir. `--export` kaynak/önceki yama kanıtlarıyla mevcut çalışma varlıklarını oluşturur, düzenlenmiş girdilerin üzerine yazmaz. Bellek içi düzenlemede STZ glif ve HOME etikette birer I4 nibble, strapta yalnız bir CI8 kaynak-proven indeks değişti. Bağımsız tam denetim: 12.820 runtime / 9.918 değişen, 23.670 glif, 359 STZ/363 FST, HATA 0. Cihaz testi bekliyor.

### Düzenlenebilir native HUD HOLD yazı girdisi

`varliklar/ui_hold/`: gerçek önceki 68×19 RGBA ön-CMPR/I4 BASILI TUT! maskesi. Aynı hedef maske iki gerçek PTEX doku hashinde, dört normal/4:3 EN/US STZ'de toplam 8 fiziksel kullanım. Plan kaynak STZ, CMPR renk ve I4 alfa SHA-256, FR/IT kaynak görsel kanıtı, her fiziksel native PTEX başlığı/geometrisi, renk ROI (16,64–84,80), alfa ROI (16,61–84,80), çıktı SHA ve piksel/blok farklarını korur. Eski yazının üst üç alfa satırı temizlenir; kumanda sanatı ve diğer native bloklar aynen. Tam orijinal atlas/medya kopyalanmaz.

Varsayılan üretici maskeyi okur. `python -B araclar/ui_hold_work.py --check` dört önceki normal STZ üretimini bayt-bayt, 8 fiziksel doku alanının bağımsız 544 CMPR blok/5.704 alfa farkını ve bütün mevcut 363 FST / 39.461.376 B manifest SHA'larını doğrular. Önceki glifler/sistem çalışma girdileri, canonical CSV, XML ve yama aynen. `--export` tarihsel başlangıç maskesini yeniden çıkarır (kullanıcı maskesini değiştirebileceğinden açık ihtiyaç halinde kullanılır). Cihaz testi yapılmadı.
