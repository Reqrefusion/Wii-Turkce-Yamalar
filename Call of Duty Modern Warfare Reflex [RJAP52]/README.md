# Call of Duty: Modern Warfare - Reflex Edition Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Call of Duty: Modern Warfare - Reflex Edition |
| Title ID | `RJAP52` |
| Bölge | PAL |
| WBFS klasörü | `Call of Duty Modern Warfare Reflex [RJAP52]` |
| Kaynak imaj | `E:\wbfs\Call of Duty Modern Warfare Reflex [RJAP52]\RJAP52.wbfs` (4034 MiB) |
| Veri dosyası sayısı | 413 |
| Durum | Kısmi — 3.600 özgün metin incelendi ve 3.151 çevrildi; gerçek İngilizce arşivler ve fontlar doğrulandı. |
| Aday dosyalar | U8 arşivi (.arc): 29, CSV tablo: 5, metin (txt/xml/json/ini): 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/RJAP52.txt`](../raporlar/dosya-listeleri/RJAP52.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RJAP52.xml` ve `riivolution/RJAP52/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

**Kısmi Türkçe yama.** İngilizce oyun dili için ilk 3.600 tekil satır incelendi;
3.151 satır çevrildi, 449 satır (özel isim/teknik değer veya sığmayan kısa ifadeler)
özgün kaldı. Diğer satırlar henüz tamamlanmadı. 2 ek otomatik değişmez kayıt dahil,
8.161 tekil metnin 3.602'si doldurulmuş, 4.559'u bekliyor. 13.153 fiziksel satır içi
değerden 5.424'ü değiştirilerek gerçek yama üretildi. HOME, video üzerindeki gömülü
yazılar, ses/müzik ve diğer dil dosyaları bu sürüme dahil değildir.

- WIT'in özgün İngilizce dizininden çıkarılan 51 FF dosyasının her biri native
  `IWffu100` sürüm `0x1A2`, tek zlib akışı ve 32 bayt sınırındaki sıfır dolgusu
  açısından kontrol edildi. 26 arşivde 13.752 tür-23 `localize` varlığı bulundu:
  13.153 satır içi değer + 599 paylaşılan değer işaretçisi. Asset tablosundaki
  koşuların uzunluğu kesin olarak korunur. İki sınırdaki önceki boş stringtable
  ve sonraki binary yapının sahte kayıt görünümü ayrı doğrulandı; 25 metinsiz FF
  yalnızca SHA-256/asset sayısı ile envantere alınarak geçici kopyaları silindi.
- `ceviri/metin.csv` dil kayıtlarını içerir (`key,EN,max_bytes,occ,file,TR`).
  Aynı kaynak dize tekilleştirildi; özgün değer bayt konumları ve işaretçileri
  değişmemesi için Türkçe dize kaynak bayt bütçesini geçemez. Kısa çevirinin sonu
  boşlukla tamamlanır; yer tutucular, renk/düğme denetim kodları ve yeni satırlar
  aynen korunur. Bütçeyi aşan, kontrol kodu uyuşmayan veya çevrilmemiş dize özgün
  kalır; hiçbir dize kesilmez. `--strict` tüm satırlar hazır olduğunda doğrular.
- SP ve MP `code_post_gfx*.ff` içinde gerçek altışar font tablosu ve 512×256
  I4 alfa + CMPR renk atlası vardır. Oyun düğme simgesiyle çakışan native C1
  karakterleri korunarak, yalnızca İngilizce kaynakların hiçbirinde kullanılmayan
  altı Latin-1 kodu ËÕÌÍàÃ sırasıyla ğĞıİşŞ için ayrıldı. Özgün ÇÖÜçöü
  glifleri zaten mevcuttur. Her fontta 6 yeni, 6 hazır Türkçe glif doğrulandı:
  iki mod × 6 font × 12 = 144 doğrulanan tablo girdisi. Tüm diğer glif pikselleri,
  ölçüleri, ikonlar, CMPR renk verisi ve diğer baytlar birebir korunur. Gerçek
  alfanın nativetile çözümünden oluşturulan Türkçe önizleme görüntüsü incelendi.
- Yalnız değişen gerçek FST dosyaları (`/english/*.ff`) XML'de bulunmaktadır;
  sıkıştırma akışı nedeniyle on bir FF tam yeniden sıkıştırıldı (128.395.904 bayt).
  Yalnız metin baytları, belirtilen altı font yuvası ve gerekli alfa pikselleri
  değişmiştir; diğer arşiv varlıkları ve ses verileri aynen kalır.

## Yeniden üretme ve doğrulama

Özgün WBFS dosyasına yazmayın. WIT ile DATA bölümü `files/english/*.ff` dosyalarını
`%LOCALAPPDATA%/Temp/opencode/wii/RJAP52/kaynak/files/english/` altına çıkarın.
`raporlar/source_inventory.json` 51 kaynak dosyanın gerçek SHA-256/asset sayısı,
`ceviri/manifest.json` gerekli 26 dosyanın kesin konum/koşu bilgilerini taşır.
`araclar/ff_codec.py` yeniden envanter çıkarmada mevcut CSV'lerin üzerine yazmaz.
Python ve Pillow gereklidir. Mevcut çeviri tablolarını kullanarak:

```powershell
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

Üretim tüm CSV SHA-256 değerlerini başta alır, geçici dizinde sonuç hazırlar,
CSV değerleri değişmediyse çıktıyı yayımlar. Ayrı doğrulayıcı kaynak ve hedef
FastFile, gerçek FST yolları, CSV snapshot, değişmeyen tüm native baytlar,
çevrilmiş alanların bütçeleri, fontların metrik ve alfa pikselleri ile XML
kapsamını karşılaştırır. Son snapshot **HATA 0**. Wii/Dolphin çalışma zamanı testi
yapılmadı.

28.12.2026: 4.602/8.161 incelendi; 4.074 değişen, 528 korunan, 3.559 bekleyen; 6.351 fiziksel alan, 144 glif, 11 FF128.395.968B, HATA 0. CSV byte-exact checkout.

28.12.2026: 5.602/8.161 incelendi; 4.613 değişen,989 korunan,2.559 bekleyen;7.231/13.153 fiziksel alan,144 glif,12 FF145.274.624B HATA 0.

28.12.2026: 6.602/8.161 incelendi; 5.052 değişen,1.550 korunan,1.559 bekleyen;8.100/13.153 fiziksel alan,144 glif,24 FF343.660.704B HATA 0.

28.12.2026: 8.161/8.161 incelendi; 5.964 değişen,2.197 korunan,0 bekleyen;9.071/13.153 fiziksel alan,144 glif,25 FF359.934.432B. Strict üretim ve bağımsız HATA 0. Ana yerel metin tamam, grafik/cihaz testi bekliyor.

28.12.2026: 4 İngilizce Wii güvenlik görüntüsü (normal ve EU için iki birebir çift), IWI10 CMPR 640×480. 4.358 değişen fiziksel doku bloğu; özgün çizimler, başlık ve dış bölgeler birebir. Önceki 25 FF aynı; 29 FST360.548.944B, tam bağımsız HATA 0. Cihaz testi bekliyor.

30.12.2026: HOME SDK 17 metin alanı, 32 fiziksel I4/I8 etiket, 8 RFNT glifi; önceki 29 yama dosyası birebir. 8 yeni gerçek FST, toplam 37 FST361.499.242 B. Tam bağımsız HATA 0. Wii/Dolphin testi bekliyor.

31.12.2026: Sıradan kayıt, profil, ses kalitesi ve ayar menüsünde 13 tekil Türkçe ifade düzeltildi (26 fiziksel alan; 5 CSV). Kaydet/Yükle, Elle Kayıtlar, Kayıt Yeri ve Konuşma Sesi gibi ifadeler kaynak alanı ve bayt bütçesiyle doğrulandı. Yalnız `/english/code_post_gfx.ff` ve `/english/code_post_gfx_mp.ff` değişti; diğer 35 FST dosyası birebir korundu. Mevcut araç ile strict üretim ve bağımsız doğrulama HATA 0: 26 kaynak FF, 8.161 tekil/13.153 fiziksel alan, 9.071 çevrilmiş alan, 144 FF glifi, toplam 37 FST/361.499.178 B. Wii/Dolphin testi bekliyor.

## Özgün sıradan arayüz kaynak dilleri

- Native FST'de 51 İngilizce ve 51 Fransızca FastFile bulunur. Yalnızca `code_post_gfx.ff`, `code_post_gfx_mp.ff`, `ui.ff`, `ui_mp.ff` kaynaklarında açık sıradan ayar, kayıt, dil, ses seviyesi, profil ve bağlantı anahtarlarının EN/FR değerleri denetlendi. UI/UI_MP dosyalarında yerelleştirme varlığı yoktur; native type-23 koşu sayısı ve kaynak SHA256 ayrı tutuldu.
- `ceviri/dil_karsilastirma.csv`: 214 native dosya/anahtar kimliği, 423 fiziksel özgün EN/FR kayıt, 5 eksik locale anahtarı. `dil_karsilastirma_fiziksel.csv` native asset indeksi, kayıt ve değer ofsetleri, 8 bayt FF belirteci, özgün değer baytları ve kontrol kodu ofsetlerini korur. Oynanış, silah, savaş/taktik metinleri ve ses/müzik/video dışarıda.
- Ayrı HOME SDK `dil_home_sdk.csv`: 17 fiziksel satır, 167 dil hücresi; kaynak UTF-16BE tablo kolonları (JP/EN/DE/FR/ES/IT/NL/ZH/EN yardımcı/KO; network tablosunda ilk 7). `dil_home_sdk_satirlari.csv` beş özgün SDK CSV'sinin tüm raw native satırlarını yeniden oluşturur. HOME2/HOME3 normal ve nosave kaynaklarının SHA'ları çiftler halinde birebir eşittir. Yardımcı İngilizce slotun bölge adı varsayılmadı. SDK dilleri, oyun FastFile dilleriyle karıştırılmadı.
- `ceviri/dil_kaynaklari.json` FST, source SHA, native kayıt ve eksik dil kanıtını içerir. `python -B araclar/dil_karsilastirma.py --extract --export` sadece gerekli İngilizce/Fransızca UI FastFile kaynaklarını çıkarır ve tabloları üretir; `--check` seçilmiş kaynak değerlerini, kontrol baytlarını ve HOME kaynak satırı byte eşitliğini doğrular: DIL HATA 0. Tam oynanış doğrulayıcısı bu salt kaynak denetiminde çalıştırılmadı. Mevcut EN/TR ve yama değiştirilmedi.

31.12.2026: 32 gerçek native I4/I8 HOME metin maskesi ve 4 tekil RFNT glifi (8 fiziksel) `varliklar/sdk_home` altında düzenlenebilir PNG ve kaynak/ROI/metric/format/sha kanıtıyla saklandı. `home_work.py` girdileri doğrudan kullanır; bağımsız HOME denetimi maskeleri native çıktıdan doğrular. Sekiz mevcut HOME dosyası birebir; cihaz testi ayrı.

### Düzenlenebilir sıradan font ve Wii güvenlik grafiği girdileri

`varliklar/font_strap/` 22 tekil gerçek maske: iki font taşıyan native arşivde 72 fiziksel Türkçe glif kaydı için 18 benzersiz I4 alfa maskesi (0–15 native nibble), dört İngilizce Wii güvenlik IWI dokusunda 8 fiziksel yazı bölgesi için 4 tekil ön-CMPR RGB maske. Plan kaynak font alfa/renk atlas SHA-256, özgün Latin donor glif piksel/metric/ROI, yeni native satır, IWI kaynak SHA/başlık/ROI, renk endpoint ve fiziksel kopyaları korur. Orijinal tam atlas/grafik medya kopyalanmaz. Önceki `varliklar/sdk_home/` aynen.

Varsayılan sıradan font ve güvenlik yazısı üreticileri maskeleri kullanır. `python -B araclar/font_strap_work.py --check` iki önceki font taşıyan arşivin 274.464 ve 359.680 baytını, dört 153.628 bayt IWI'nin tamamını byte-exact doğrular. Arşivlerde font dışı byte'lar mevcut yamadan aynen taşınır; font dışında veri yorumlanmaz. Native dış pikseller/metric ve CMPR dış bloklar, 4.358 değiştirilmiş güvenlik karo kapsamı HATA 0. Bu iş yalnız font/güvenlik kapsamının denetimidir; diğer yama içerikleri değişmedi. `--export` başlangıç maskelerini tekrar çıkarır (kullanıcı düzenlemelerini üzerine yazabileceğinden açık gerektiğinde kullanılır). Cihaz testi yapılmadı.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/metin.csv`: 8161 kayıt (28 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.
