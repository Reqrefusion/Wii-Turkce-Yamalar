# Mystery Case Files: The Malgrave Incident Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Mystery Case Files: The Malgrave Incident |
| Title ID | `SFIP01` |
| Bölge | PAL |
| WBFS klasörü | `Mystery Case Files - The Malgrave Incident [SFIP01]` |
| Kaynak imaj | `E:\wbfs\Mystery Case Files - The Malgrave Incident [SFIP01]\SFIP01.wbfs` (1844 MiB) |
| Veri dosyası sayısı | 2198 |
| Durum | Tamamlandı — 2424/2424 mesaj çevrildi, bitmap fontlara Türkçe glifler eklendi, Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 407, U8 arşivi (.arc): 11, MSBT mesaj dosyası: 10, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SFIP01.txt`](../raporlar/dosya-listeleri/SFIP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Mesaj biçimi: **MSBT** (sıkıştırmasız `.msbt`, tek mesaj dosyası 2425 etiket).
- Kaynak dosya: `DATA/files/Scripts/common/UI/Strings_US_English.msbt` (2424 dolu mesaj; 1 etiket boş).
- **2424/2424 dolu mesaj çevrildi** (`ceviri/msbt/Strings.csv`). Çeviri, cümle/parça bazlı makine çevirisi
  ve temel terim düzeltmeleriyle üretildi; isteğe bağlı olarak gözden geçirilebilir.
  - Satır içi `\n` sayıları, `@`/`~`/`*` kontrol simgeleri İngilizce kaynakla birebir korunur.
  - `dogrula_csv.py`: 2424/2424 satır, 0 hata.
- **Bitmap font çözümü:** Oyun BRFNT kullanmıyor; yazı tipleri TGA atlas + BMP harita tabanlı.
  - `FontDefault` → `BeachBold_EU_01.tga` / `BeachBold_EU_01.bmp`
  - `CaseFilesFont` → `ValleyBOLD_EU_01.tga` / `Valley_EU_01.bmp`
  - Her iki fontun EU sayfasındaki nadir kullanılan sembol yuvaları Türkçe gliflerle değiştirildi:

    | Türkçe | Yedek kod noktası | Karakter |
    |---|---|---|
    | `ğ` | U+00AB | `«` |
    | `Ğ` | U+2122 | `™` |
    | `ı` | U+00A9 | `©` |
    | `İ` | U+00AE | `®` |
    | `ş` | U+00AA | `ª` |
    | `Ş` | U+00BB | `»` |

  - Glifler Georgia Bold (BeachBold) ve Arial Black (ValleyBOLD) ile üretilip atlaslara çizildi;
    harita BMP kutuları yeni glif genişliğine göre güncellendi.
  - MSBT yazılırken Türkçe harfler bu yedek kod noktalarına dönüştürülür; oyun içinde
    `ğ, Ğ, ı, İ, ş, Ş` olarak görünmeleri hedeflenir. `ç, ö, ü, Ç, Ö, Ü, â` zaten fontlarda vardır.
- 10 dil MSBT dosyasının tamamı (`Strings_*.msbt`) aynı Türkçe metinle yeniden yazıldı.
- `yama/riivolution/` altında **Riivolution yaması**: 10 MSBT + 4 font dosyası + `SFIP01.xml`
  (14 dosya, ~3,56 MB).
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor; özellikle yedek kod noktalı
  gliflerin oyunda doğru çizildiği doğrulanmalı).

## Kurulum

`yama/riivolution/` klasörünün içeriğini SD kartın köküne kopyalayın:

```
SD:/riivolution/SFIP01.xml
SD:/riivolution/SFIP01/files/Scripts/common/UI/Strings_*.msbt
SD:/riivolution/SFIP01/files/GUI/Fonts/BeachBold_EU_01.tga
SD:/riivolution/SFIP01/files/GUI/Fonts/BeachBold_EU_01.bmp
SD:/riivolution/SFIP01/files/GUI/Fonts/ValleyBOLD_EU_01.tga
SD:/riivolution/SFIP01/files/GUI/Fonts/Valley_EU_01.bmp
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `SFIP01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Mystery Case Files: The Malgrave Incident Türkçe Yama` →
  `Türkçe yama: Açık`. Orijinal, değiştirilmemiş WBFS/ISO gerekir.

## Çalışma dosyaları

- Düzenleme kaynağı: `ceviri/msbt/Strings.csv` (TR sütunu).
- Üretim: `python -X utf8 "araclar/yama_uret.py"` (gerekirse WBFS'den mesaj + font dosyalarını çıkarır,
  MSBT'leri yazar, fontları yamalar, XML üretir). Font glif üretimi için Windows'ta Georgia Bold ve
  Arial Black yazı tipleri kullanılır.
- `--yeniden-cikar` geçici kaynağı yeniler.
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "Mystery Case Files - The Malgrave Incident [SFIP01]"`

## Sıradaki adımlar

1. Dolphin'de ve gerçek cihazda menü/diyalog/envanter ekranlarını kontrol et.
2. Yedek kod noktalı Türkçe gliflerin (ğ, Ğ, ı, İ, ş, Ş) doğru kutulara denk geldiğini doğrula;
   gerekirse font kutu koordinatlarını veya terim çevirilerini düzelt.
3. Ekran görüntülerini `raporlar/` altına ekle.

## Redaksiyon ve bağımsız doğrulama

2424 dolu İngilizce mesaj yeniden incelendi; 209 ayrı kaynak anahtarının (188 benzersiz İngilizce dizgi) Türkçesi düzeltildi. Gizli nesne bulma etiketlerinin anlamı özellikle PAL İngilizce, Fransızca, Almanca, İspanyolca ve İtalyanca yerel MSBT kopyalarıyla karşılaştırıldı: dört “Bat” aslında beyzbol sopası, iki “Fan” vantilatör, “Birdie” badminton topu, “Straw” içecek pipeti, “Paddles” masa tenisi raketleri; “Pipe” anahtarına göre pipo veya boru. Aynı İngilizce dizgilerin farklı nesne anlamları anahtar bazında ayrıldı. Doğal Türkçe, numaralı liste isimleri ve anlatım iyileştirildi; kodlar, kaynak EN ve anahtar sütunları değişmedi. Başka diller arasındaki açıkça çelişkili renk ve sayı tariflerinde özgün İngilizce korunmuştur.

Bağımsız `python -X utf8 -B araclar/dogrula.py`: 2.425 etiket, 24.250 fiziksel kayıt (24.240 dolu), UTF-8 sonlandırıcıları/ofsetleri, sıralı kontroller, tüm TXT2 dışı bölümler, 12 alias glif kutusu ve kutu dışı font pikselleri, XML hedefleri doğrulandı. 14 dosya 3.716.036 bayt; 10 MSBT güncellendi, 4 önceki font dosyası SHA256 birebir. Üretici kaynak asıllarını ve eksiksiz dil girdilerini doğrular; yama klasörünü artık topluca silmez. Bu biçimde sabit yuva sınırı yoktur; TXT2 ofsetleri ve uzunluklar yeniden hesaplanır. HATA 0, cihaz/Dolphin testi yok. Ses/müzik/video değiştirilmedi.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek diskteki 10 ana MSBT bankasının aynı 2.425 benzersiz ASCII LBL1 etiketi ve TXT2 indeks vektörüyle 24.250 fiziksel kaydı (16.964 dolu) karşılaştırır. EU İngilizce/Fransızca/Almanca/İtalyanca/İspanyolca, Hollandaca, US İngilizce/Fransızca/İspanyolca ve JP Japonca özgün kaynak dosyaları korunmuştur. JP Japonca, US Fransızca ve US İspanyolca bankaların tüm kayıtları özgünden boştur; uydurma çeviri eklenmez ve `active_empty` açıkça görünür. Diğer dillerdeki özgün boş kayıtlar da aynen korunur. UTF-8/NUL metin uzunluğu ve mutlak offset, kontrol belirteçlerinin byte konumu/hex değeri, native LBL1/ATR1/TXT2 bölüm SHA değerleri belgelenir; tüm kaynak MSBT dosyaları byte-exact geri kurulup denetlenir.

`ceviri/dil_karsilastirma_legacy.csv` ayrıca 5 küçük özgün STR dosyasının sayısal hash ID'lerini, UTF-8 raw metin ve NUL'u, 3 XML test anahtarının İngilizce/Japonca/Çince özgün alanlarını (toplam 18 kaynak satırı) ayrı saklar. Fransızca/Almanca/İspanyolca STR bankaları özgünden boş; `Strings.xmb` sadece örnek şema isimleri içerir. Bunlar gerçek oyun MSBT etiketleriyle birleştirilmez; 7 örnek kaynak dosyanın tamamı küçük manifestte raw hex + SHA ile byte-exact korunur. Ana Çince/Korece/Portekizce locale yoktur; XML'deki örnek Çince metin gerçek oyun bankası değildir.

`ceviri/dil_kaynaklari.json` 17 gerçek FST özgün kaynak dosyasının SHA-256 değerlerini saklar. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız manifestteki kaynak dosyaları diskten seçmeli okuyup doğrular; `--check` mevcut kaynakla salt okunur denetim. Canonical EN/TR, 14 yama dosyası/XML, fontlar ve medya birebir değiştirilmemiştir.

31.12.2026: 12 gerçek native TGA alfa glif maskesi ve BMP metrik kutuları `varliklar/bitmap_font` altında saklandı. Varsayılan üretim saklanan alfa ve metrikleri işler; dört mevcut font dosyası byte-exact, bağımsız HATA0.

## 01.01.2027 ikinci dil redaksiyonu — 1–800

Kanonik `Strings.csv` dosyasının ilk 800 native kaydı (1 tabanlı, `Belt_1f892b`–`Bread_Loaf_b5078750`) EN/TR olarak satır satır incelendi. Altı dolu karşılaştırma sütunundaki gerçek PAL EN/FR/DE/IT/ES/NL karşılıklarıyla bağlamı doğrulanan 42 kayıt düzeltildi. Ayrıca aynı nesne kimliği ve yerel kaynaklarıyla doğrulanan 863 (`Bird_House_f1fbbcf9`) ile 1311 (`YardStick_260f8956`) bağlı terimleri uyumlu hale getirildi; toplam 44 tekil native anahtar / 440 fiziksel kayıt. Örnek: Bookworm → Solucan (PAL Worm, FR Ver, DE Wurm), Birdhouse → Kuş Evi (Nesting Box, Nichoir, Vogelhaus; gerçek Bird Nest ayrı Kuş Yuvası), Stringed Toy → Yo-yo (IT/ES/NL doğrulaması), mekanik parça olan Belt → Kayış korunmuş (907 ve 1854 bağlamı). Renk/sayı çelişkisi bulunan kartlar ve yerel dillerde farklı nesne anlamı verilen yer tutucular spekülatif biçimde değiştirilmedi. Bir sonraki kesintisiz manuel aralık 801. kayıttan başlar.

Kanonik TR düzenleme kaynağı tek dosya olarak kaldı; üretilmiş `dil_karsilastirma.csv` içindeki TR görünümü aynı 44 değişiklikle `--export --check` tarafından yenilendi. Özgün EN ve diğer dil/offset/metadata sütunları, legacy arşiv ve 17 kaynak manifesti, dört font çıktısı ve XML değişmedi. Yeni kaynak çıkarılmadı; mevcut kaynak ve locale audit dizinleri 62 dosya/17.015.795 B ve 18 dosya/1.259.845 B olarak aynen korundu. Bağımsız HATA 0: 2.425 etiket, 24.250 fiziksel MSBT kaydı, 12 glif kutusu, 14 FST / 3.716.516 B; dil arşivi DIL HATA0 (10 MSBT ve 7 legacy özgün dosya). Cihaz/Dolphin testi bekliyor.

## 01.01.2027 ikinci dil redaksiyonu — 801–1600

Kanonik `Strings.csv` kayıtları 801–1600 (1 tabanlı, `Broccoli_199fa72d`–`Lizard_2_5f031148`) satır satır EN/TR okundu. İlgili PAL İngilizce/Fransızca/Almanca/İtalyanca/İspanyolca/Hollandaca bağlam sütunlarıyla doğrulanan 35 native kayıt / 350 fiziksel kayıt düzeltildi. Önceki geçişte düzeltilmiş 863 ve 1311 tekrar sayılmadı. Örnek: Carving Knife → Et Kesme Bıçağı (IT Coltello da cucina, ES Cuchillo de trinchar, NL Vleesmes); Baton → Orkestra Şefinin Çubuğu (DE Taktstock, IT Bacchetta, NL Dirigeerstokje); güneş saati için gölge çubuğu (FR gnomon, DE Zeiger, IT ago); son mekanizma satırındaki yemek deyimi düzeltildi (FR fourche, ES horca; önceki 960 pitchfork/dirgen). Kaynak dillerin ayrıldığı nesneler Sage/Biberiye, Dogwood Leaf/Fındık Yaprağı ve özgün farklı Calipers bağlamları spekülatif değiştirilmedi. Bir sonraki kesintisiz manuel aralık 1601. kayıttan başlar.

Kanonik EN/anahtar ve üretilen dil karşılaştırmasının TR dışındaki tüm alanları HEAD ile birebir; 35 TR değişikliği iki dosyada da aynı. `--export --check`: DIL HATA0, 10 özgün MSBT ve 7 legacy örneği byte-exact. Yama üretimi ve bağımsız `dogrula.py`: HATA 0, 2.425 etiket, 24.250 fiziksel kayıt, 12 glif kutusu, 14 FST / 3.717.796 B; sadece 10 MSBT çıktı değişti, dört font ve XML byte-exact. Yeni disk kaynağı çıkarılmadı, E: değişmedi; cihaz/Dolphin testi yapılmadı.

## 01.01.2027 ikinci dil redaksiyonu — 1601–2425 (tamamlandı)

Kanonik `Strings.csv` kayıtları 1601–2425 (1 tabanlı, `Lizard_3_5f031149`–`Option_Cancel`) EN/TR olarak satır satır okundu. Altı gerçek karşılaştırma dili (PAL EN/FR/DE/IT/ES/NL) doğrulamalı 58 yeni native kayıt / 580 fiziksel kullanım düzeltildi. Örnek: Podium → Kürsü (PAL Lectern, FR lutrin, DE Pult), yataklı bölme → basınç odası (PAL hyperbaric chamber, FR caisson à oxygène, DE Druckkammer), dolusavak kapağı için kaldıraç (FR levier, IT leva), piyano içindeki nesnenin ipucu, at gibi tekme atılması gereken kapının ipucu (DE treten wie ein Pferd, ES a coces), konuşma üslubu ve tekrar eden diyaloglar uyumlu hale getirildi. RLRLRRR kombinasyonu, Well/Safely/Encased, yön tarifleri, SARA adı ve özgün kontrol dizileri korundu; Ground Zero/Pastrami gibi ülkeler arası tartışmalı nesne veya yer tarifleri spekülatif değiştirilmedi. İkinci turdaki üç kesintisiz aralıkla 2.425/2.425 native kayıt taranmış ve birbirinden farklı toplam 137 anahtar / 1.370 fiziksel kullanım düzeltilmiştir (44+35+58). Önceki 863/1311 bağlantılı kayıtları tekrar sayılmadı.

Kanonik EN/anahtar, üretilmiş çok dilli arşivdeki TR dışındaki tüm alanlar HEAD ile birebir; iki CSV'nin 58 TR farkı aynı. Dil arşivi DIL HATA0: 10 özgün MSBT + 7 legacy örneği byte-exact. Yama üretimi ve bağımsız doğrulama HATA 0: 2.425 etiket, 24.250 fiziksel kayıt, 12 glif kutusu, 14 FST / 3.718.436 B; sadece 10 MSBT çıktı değişti, dört font ve XML birebir. Yeni disk kaynağı çıkarılmadı. Cihaz/Dolphin testi yapılmadı.
