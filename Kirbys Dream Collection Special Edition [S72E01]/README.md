# Kirby's Dream Collection: Special Edition Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Kirby's Dream Collection: Special Edition |
| Title ID | `S72E01` |
| Bölge | USA |
| WBFS klasörü | `Kirbys Dream Collection Special Edition [S72E01]` |
| Kaynak imaj | `E:\wbfs\Kirbys Dream Collection Special Edition [S72E01]\S72E01.wbfs` (1820 MiB) |
| Veri dosyası sayısı | 997 |
| Durum | Tamamlandı — çeviri, font desteği ve Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 26, MSBT mesaj dosyası: 18, font (brfnt/bfn): 9, metin (txt/xml/json/ini): 5, CSV tablo: 4 |
| Dosya listesi | [`raporlar/dosya-listeleri/S72E01.txt`](../raporlar/dosya-listeleri/S72E01.txt) |
<!-- OTOMATİK:SON -->

## Durum: KOLEKSİYON ARAYÜZÜ VE YEREL CHALLENGE BÖLÜMLERİ ÇEVRİLDİ

- Mesaj biçimi: **MSBT** (sıkıştırmasız `.msbt`, tek dil `US_English`).
- Metin klasörü: `files/msg/US_English/` — 18 dosya.
- **17/17 dolu yerel MSBT dosyası çevrildi (932 kaynak kayıt, 809 dolu TR, 619 İngilizceden farklı).** 11 kaynak karşılaştırmalı Türkçe düzeltmesi uygulandı (5 MSBT). `Name.msbt` içindeki 9 anahtarın İngilizce
  metni boş olduğu için atlandı.
- **Türkçe karakter desteği:** 8 BRFNT yazı tipine (`Arare`, `CommonEB`, `CommonEBFixed`,
  `CommonEBOL`, `CommonEBOLFixed`, `Skip`, `SkipOutline`, `StaffCredits`) `ğ, Ğ, ı, İ, ş, Ş`
  glifleri eklendi (`araclar/brfnt_tr.py`). Tüm çeviri metinlerinde kullanılan karakterler
  bu 8 fontta eksiksiz kapsanıyor.
  - `ExternalChar.brfnt` özel amaçlı (TGLP fmt 5) olduğu için atlandı; metin çevirilerinde
    kullanılmıyor.
  - Bu fontların CMAP method-2 tablosunda 5–6 kayıt bulunduğu için `brfnt_tr.py` yeterli
    kayıt olmadığında tabloyu yeni sıralı CMAP kayıtlarıyla genişletir.
- `yama/riivolution/` altında **Riivolution yaması**: 17 MSBT + 8 font + 2 VC ST10 hata dosyası + `S72E01.xml`
  (27 FST hedefi, XML hariç 1.893.864 bayt).
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

`yama/riivolution/` klasörünün içeriğini SD kartın köküne kopyalayın:

```
SD:/riivolution/S72E01.xml
SD:/riivolution/S72E01/files/msg/US_English/...
SD:/riivolution/S72E01/files/font/jp/...
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `S72E01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Kirby's Dream Collection Türkçe Yama` → `Türkçe yama: Açık`
  ya da USB Loader GX / WiiFlow Riivolution desteği. Orijinal, değiştirilmemiş WBFS/ISO gerekir.

## Çalışma dosyaları

- Düzenleme kaynağı: `ceviri/msbt/*.csv` (TR sütunu).
- Üretim: `python -X utf8 "araclar/yama_uret.py"` (gereken dosyaları WBFS'den geçici dizine çıkarır,
  paketler, doğrular, fontları yamalar, XML üretir).
- `--yeniden-cikar` geçici kaynağı yeniler; `--ascii-yedek` fontları yamalamadan üretir.
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "Kirbys Dream Collection Special Edition [S72E01]"`

## Sıradaki adımlar

1. Dolphin'de ve gerçek cihazda menü/diyalog/ipucu ekranlarını kontrol et (taşma, glif görünümü).
2. Ekran görüntülerini `raporlar/` altına ekle.

## Font ve üretim regresyonu (2026-12-27)

- Metin fontlarında 12 Türkçe glif, kaynakta var olan kullanılan gliflerin pikselleri ve metrikleri korunarak doğrulandı.
- Üretici önce geçici ağaçta paketleri oluşturur; önceki yamayı topluca silmez. XML en son yayınlanır.
- Bağımsız kaynak, yama, metin, font ve XML denetimi: `python -X utf8 -B araclar/dogrula.py`: HATA 0; 18 kaynak MSBT, 932 kayıt, 1.266 kontrol belirteci, 17 çıktı MSBT LBL1/ATR1/TXT2 yerel metadata, 8 RFNT içinde 48 yeni glif, 2 ST10 dosyası/12 kayıt ve 27 FST hedefi.

## Kapsam denetimi: altı klasik oyun ve emülatör katmanı

- Yerel Wii kapsamı yalnız başlatıcı değildir: `Challenge.msbt` (267 kayıt), `Pause.msbt` (243), `LvMap.msbt` ve `Ship.msbt` yerel Challenge Stage eğitimleri, yetenek listeleri, seviye haritaları ve Magolor diyaloglarını içerir. Diskte `files/map/step/challenge/` altında 45 Step haritası bulunur. Koleksiyon menüsü, tarihçe ve ürün tanıtımı da aynı MSBT katmanındadır.
- Altı klasik oyunun çalışma katmanı ayrıdır: `files/vc/GB_kby1`, `FC_yume`, `GB_kby2`, `SF_sdx`, `SF_kby3` ve `64_k64`. FST'de her biri için ayrı DOL, Game Boy oyun verileri `DMGKYE-0.553` / `DMGAKBE0.A66`, SNES `LZH8*.rom` ve N64 `rom` mevcuttur. Bu oyunların ROM içi metinleri mevcut yamada değildir; emülatör hata katmanındaki iki dosya ayrıca çevrildi. Klasik oyunlar için tam oyun içi Türkçeleştirme iddiası yapılmaz.
- **VC hata metinleri artık çevrildi:** özgün diskten çıkarılan `files/vc/GB_kby1/Errors_WTRL_Err_us_en.bin` (776 B) ve `files/vc/GB_kby2/Errors_WTRL_Err_us_en.bin` (780 B), ST10 UTF-8 altışar hata bildirimi. Yeni `ceviri/vc_errors/st10.csv` tam Türkçe metni ve görüntüleme yedeğini ayrı saklar. `araclar/vc_st10.py` özgün ID, 32 bayt başlık, çift ofset/UTF-8 bayt uzunluğu, NUL ve 4 bayt BB dolguyu koruyarak üretir. Japonca ST10 örnekleri (1004 B) çok baytlı dize uzunluklarının byte cinsinden olduğunu ispatladı. `araclar/vc_st10_dogrula.py`: HATA 0, 12 gerçek Türkçe kayıt, 1.456 B toplam. Eski 25 yerel yama dosyası değişmedi.
- **VC font sınırı:** DVD'deki `WiiNTLG-Regular.ttc` iki font görünümünün ikisinde de ç/Ç, ö/Ö, ü/Ü ve ı var fakat ğ/Ğ, İ, ş/Ş yok. İki GB DOL'da TTC adı ve ST10 dosya adları doğrudan bulunuyor; `layout.arc` içeriği iki BRLYT ve iki TPL'den oluşuyor, ayrı BRFNT bulunmuyor. Hata ekranının gerçek font seçimi cihazda test edilmedi. TTC veya DOL değiştirilmeden yalnız eksik beş harf geçici `g/G/I/s/S` olarak görüntülenir (16 yer); desteklenen diğer Türkçe harfler korunur. Tam VC font desteği iddia edilmez.
- **Manual envanteri:** 64_k64 `html.arc` U8 (15 HTML, 97 üye); FC_yume `emanual.arc` U8 (14 HTML, 74 üye); GB_kby1 `GB_kby1_eManual.arc` U8 (13 HTML, 88 üye); GB_kby2 benzeri (15 HTML, 92 üye); SF_kby3 `LZH8emanual.arc` LZH8→U8 (17 HTML, 96 üye), SF_sdx benzeri (16 HTML, 99 üye). 90 HTML sayfasının örnek başlıkları Shift_JIS ve kaynak metin/görseller Japonca kılavuz şablonuna ait; `.db` üyeleri Thumbs.db önizleme dosyaları. Bu ayrı kılavuzların çevirisi, HTML/şablon ve görüntü denetimi henüz yapılmadı. Ayrı VC HOME katmanı da kaynak envanterinde duruyor.
- ROM, ses, müzik, video veya şarkı sözleri üzerinde hiçbir değişiklik yapılmadı.

30.12.2026: Launcher hbm ve ayrı VC HomeButton3 HOME katmanı Türkçeleştirildi. 4 native UTF16 CSV 16 prompt, 2 U8 29 I4 grafik, 8 RFNT glif, diğer 180 üye kaynak exact. VC native LZ10 little-endian, bağımsız decoder. 6 yeni FST 566.572 B, toplam 33 FST 2.460.436 B HATA0. ROM içeriği ve müzik/medya değiştirilmedi; klasik altı oyun ayrı kapsam.

30.12.2026: Native Main.US_ENG.arc.cmp LZ11/U8 3 CMPR + 1 IA4 dokuda 5 gerçek metin alanı, 6280 CMPR blok/8480 IA4 piksel; diğer 13 U8 üye byte exact, çizimler ve logolar kaynak. Tek ek FST 77.343 B, toplam 34 FST 2.537.779 B HATA0. ROM ve medya değişmedi.

30.12.2026: Üç klasik oyunun (FC_yume, SF_kby3, SF_sdx) özgün emülatör DOL veri bölümünde, 64 baytlık NUL sonlu sabit satırlardan oluşan yerel sistem uyarısı tablosunda ikişer İngilizce Classic Controller/1. oyuncu/Wii Menüsü uyarısı bulundu. Komşu Fransızca, İspanyolca ve Almanca tablolar gerçek Latin-1 baytları içerir. 4 özgün satır / 24 fiziksel kullanım, 6 × 256 B seyrek disk parçası. Türkçe ifade Latin-1 içinde tam Türkçe olarak yazıldı (ç/ö/ü komşu kaynak sistem tablosunda da bulunur); mevcut fonta, DOL komut bölümüne, diğer dil satırlarına, ROM veya müzik/ses/video kaynaklarına dokunulmadı. `ceviri/vc_system.csv`, `araclar/vc_system.py` ve bağımsız `vc_system_dogrula.py` kaynak SHA, gerçek DOL veri bölümü, İngilizce satır dizisi, ofset ve dışındaki tüm baytları doğrular. Kaynak yoksa üretici yalnız ilgili üç DOL'u salt okunur WBFS'den çıkarır. N64 DOL farklı NUL sonlu sistem uyarısı yapısı içerir ve henüz değiştirilmedi; cihazda gerçek font gösterimi ve ROM içi kapsam bekliyor. Toplam 37 farklı FST dosyası / 40 XML disk düğümü, 2.539.315 B. Normal üretim 40 dosya + XML birebir tekrar üretildi; tam HATA 0, cihaz testi yapılmadı.

30.12.2026: N64 emülatörünün farklı yapısı çözüldü. 64_k64.dol içindeki 10 özgün gömülü 35 kayıtlık dil ST10 bankasından iki İngilizce (en, eu) bankada 8 sistem uyarı kimliği / 16 fiziksel kayıt (disk okuma/takma, bellek, pil, Classic Controller ve Wii Menüsü) çevirildi; 54 diğer İngilizce kayıt, sekiz başka dil bankası ve tüm kaynak DOL komut/veri baytları eksiksiz korunur. Başlık gerçek Shift-JIS kodlamasını gösterir, Batı Avrupa kaynak dilleri de bu bankalarda aksanları ASCII olarak yazmaktadır. TTC yazı tipi adı kaynakta bulunmasına rağmen Shift-JIS Türkçe 12 harfi kodlayamaz. `ceviri/vc_errors/n64_st10.csv` tam Türkçe ve görüntüleme karşılığını ayrı tutar; gerekli 56 karakter yalnız görüntüleme katmanında ASCII karşılığına çevrilir. Tam N64 Türkçe font desteği iddia edilmez. `araclar/n64_vc.py` ve bağımsız doğrulayıcı kaynak SHA, 35 ID sırası, orijinal başlık, çift göreli bayt ofseti/uzunluğu, NUL ve BB dolgu, bankanın özgün sınırı, sekiz başka dil ve komut bölgesi dışındaki tüm byte alanlarını doğrular. İki sabit boylu disk aralığı (4.076 + 3.984 = 8.060 B); 38 farklı FST / 42 XML düğümü / 2.547.375 B. Önceki 40 dosya byte-exact; normal üretim 42 dosya + XML birebir tekrar üretildi; tam HATA 0. ROM, müzik/ses/video ve mevcut font dosyaları değişmedi; cihaz testi yapılmadı.

30.12.2026: N64 ST10 ikinci veri tablosu dizisi: 12 ek sistem uyarı kimliği / 24 fiziksel kayıt (WiiConnect24 geçici hizmet, aygıt bağlantısı, kayıt ve bellek hataları), önceki 16 çeviri korunur. Toplam 20 kimlik / 40 fiziksel çeviri, 30 İngilizce kayıt kaynakla aynı, 120 görüntüleme yedek karakteri (Shift-JIS sınırı, tam Türkçe font desteği değil). İki özgün banka boyu toplam 8.060 B, 38 farklı FST / 42 XML / 2.547.375 B değişmez. Diğer dil bankaları, DOL komutları, ROM ve medya byte-exact. Statik bağımsız doğrulama; cihaz testi yapılmadı.

30.12.2026: N64 ST10 son olağan sistem mesajı dizisi: 12 ek kimlik / 24 fiziksel kayıt (internet ayarları, bozuk kayıt, fotoğraf panosu, disk/EJECT, bellek, GameCube kumandası ve onay). Her özgün %ld biçim denetimi birebir korunur (FBB27B1C en sabit 1, eu dinamik %ld). Toplam 32 kimlik / 64 fiziksel çeviri, 6 İngilizce kayıt kaynakla aynı: iki boş/çalışma anı yer tutucusu ve ayrı Super Smash Bros. Brawl deneme sürümü mesajı iki bankada da korunur. 266 görüntüleme yedek karakteri, tam font desteği değil. İki özgün banka 8.060 B; 38 farklı FST / 42 XML / 2.547.375 B, önceki 40 yama dosyası ve diğer DOL/ROM/medya baytları aynı. Cihaz testi yapılmadı.

31.12.2026: GB_kby1 özgün eManual U8 yeniden incelendi: Shift_JIS HTML kabuğu Japonca olsa da görünür içerik İngilizcedir. İçindekiler + 9 sayfada 63 kaynakla eşleşen metin düğümü Türkçeleştirildi; kaynak HTML etiketleri, JS, bağlantılar, tüm resimler ve 78 diğer U8 üye aynen. Türkçe harfler sayfanın mevcut karakter kodlamasını değiştirmeden sayısal HTML karakter referanslarıyla saklanır; cihaz fontu, görsel içindeki metin ve gerçek kılavuz erişimi henüz doğrulanmadı. 1 ek FST, 43 XML düğümü, 39 farklı FST. ROM/ses/müzik/video değişmedi.

31.12.2026: Üç ek klasik oyun kılavuzu özgün diskten doğrulandı. FC_yume 11 HTML / 63 metin düğümü; GB_kby2 12 HTML / 84 düğüm; 64_k64 12 HTML / 79 düğüm. Toplam dört U8 kılavuzda 45 İngilizce HTML sayfasının 289 olağan metin düğümü Türkçeleştirildi. Dosya başlığı, HTML etiketleri, bağlantılar, kod, düğme resimleri, kaynak oyun adları ve diğer 306 arşiv üyesi aynen korundu. Sayısal HTML karakter referanslarının cihazda görünümü henüz test edilmedi; resim içindeki metinler, LZH8 sıkıştırılmış iki SNES kılavuzu ve ROM ayrı kapsamda. Üç ek FST: 372.674 + 876.802 + 1.253.538 B; toplam 42 farklı FST / 46 XML düğümü / 5.948.343 B. Bağımsız HATA 0, cihaz testi yapılmadı; müzik/ses/video/ROM kaynağı değişmedi.

31.12.2026: İki SNES kılavuzu da tamamlandı: SF_kby3 14 HTML / 99 düğüm (750.980 B); SF_sdx 13 HTML / 106 düğüm (941.304 B). LZH8 biçimi hcs'nin kamu malı biçim açıklaması referans alınarak oyun-yerel Python çözücü/üretici ile çözüldü; özgün iki Huffman tablosunu kullanıp yeni arşivi sıkıştırır. Özgün açılmış arşivlerin SHA256'ları sırasıyla 83da8af142ec9dee4d5e5ade39d0557dbf42c89ccf141f1b2cf1bbeb4883ac18 ve 8c41cec3d254abc6224d19ffb0ea4ae87a4d13d80cc5ea7fb4789c7527412dd7, özgün veri encode/decode turu byte-exact. Ayrı ağaç-geçişli doğrulayıcı hem özgün hem yeni LZH8 akışını çözüp U8 meta verisi, tam HTML etiketleri, kaynakla eşleşen çeviriler ve diğer 168 üyeyi doğruladı. Böylece altı klasik kılavuzda toplam 72 İngilizce HTML sayfası ve 494 metin düğümü; 474 diğer arşiv üyesi aynen korunuyor. 44 farklı FST / 48 XML düğümü / 7.640.627 B, statik HATA 0. ROM, ses, müzik, video ve resim içi yazılar değişmedi. Wii/Dolphin'de gerçek erişim, font ve yerleşim testi yapılmadı; bu, altı klasik ROM'un oyun içi çevirisinin tamamlandığı anlamına gelmez.

31.12.2026 VC sistem kaynak karşılaştırması: N64 DOL içinde 10 özgün yerel ST10 dil kimliği (35×10), iki GB emülatöründe US ve JP 6×4; 47 native ID/374 fiziksel kayıt. Ham UTF8/Shift-JIS, çift ofset/uzunluk ve BB sonlandırma kayıpsız. DOL SHA ve özgün banka sınırları, mevcut TR kaynak eşleşmeleri `python -B araclar/vc_dil_karsilastirma.py --check` ile HATA 0. Tam dogrula HATA 0, 48 XML/7.640.627 B. Bu yalnız VC sistem metin kapsamı, klasik ROM oyun içi çevirisi değil; ROM, ses/video değişmedi.

31.12.2026: Düzenlenebilir doğal RFNT glifleri: varliklar/font/ içinde 8 ana font / 48 glif ve aynı HOME fontunun 4 glifi (2 fiziksel kopya), 52 hücre / 82 I4–IA4 PGM düzlemi; kaynak SHA, doğal GID/ROI, metrik ve önceki eşleme yuvaları planlı. Üretici maskeleri kullanır; eski 8 RFNT + 2 HOME arşivi byte-exact, bağımsız yerel CMAP/piksel denetimi ve tam HATA 0. ROM/VC fontları ve medya değiştirilmedi.


31.12.2026: varliklar/bitmap/ altında mevcut HOME grafiklerinin 29 fiziksel I4 etiketi / 15 benzersiz kaynak ve çeviri eşleşmesi ile Main.US_ENG.arc.cmp içindeki üç CMPR ve bir IA4 yerel dokunun beş gerçek metin ROI maskesi saklanmıştır. I4 maskeleri gerçek 0..15 nibble değerlerini ×17; IA4 maskesi gerçek 4-bit intensity/alpha değerlerini; CMPR PNG maskeleri gerçek decoded RGBA piksel ve aynı ROI'nin kabul edilmiş native compressed blokları birlikte korur. Kaynak U8 üye, TPL SHA, native ROI/çıkış hashleri ve fiziksel HOME üye eşleşmeleri plandadır. Değişmemiş CMPR PNG için mevcut bloklar doğrudan kullanılır; düzenlenirse yalnız izin verilen metin ROI blokları kodlanır. Normal üretici PNG/maskeleri okur. Önceki varliklar/font/ içindeki 52 hücre/82 PGM düzlemi, canonical çeviri ve mevcut yama, ROM ve medya korunur. python -B araclar/bitmap_assets.py, python -B araclar/yama_uret.py --check (geçici aşamada byte eşitliği, yayınlamadan) ve python -B araclar/dogrula.py. Cihaz/Dolphin testi yapılmadı.

## 01.01.2027 ana MSBT dil redaksiyonu — tamamlandı

18 kanonik MSBT tablosunun tamamı sırayla EN/TR incelendi: Challenge 267, ChallengeFileSelect 11, ChallengeTitle 1, Common 16, GrandMenu 15, GrandTitle 3, History 27, LvMap 20, Name 9, News 24, Option 11, Pause 243, PlayMovie 21, Product 127, Resident 15, StaffCredit 109, Step 1. Toplam 932 native kayıt (809 dolu EN/TR, 123 özgün boş alan). FST envanteri ve özgün kaynak ağacı, bu ABD diskinin ana MSBT katmanında yalnız US_English dizini ve IUK.msbp şeması olduğunu doğruladı; bu katmanda başka dil bankası yoktur. Ayrı VC sistem dil bankaları, altı kılavuz ve HOME/strap tabloları farklı kapsam olup bu geçişte değiştirilmedi. Özgün ad, telif ve yer tutucular korundu.

44 native kayıt / 44 fiziksel mesaj (Challenge 18, Pause 16, Product 6, GrandMenu/News/PlayMovie/Resident birer) düzeltildi. Örn. kısıtlı süre ve düğme talimatları, kazanılan yetenek madalyası, kılıç ustalığı ve tam puan açıklamaları, on ayrı yön koşulu (sağa bakıyorsa → sağa bakarken), kamçı savurma adları, oyun tanıtımındaki dört kişiye kadar destek ve Kine'in yardımı olmadan su altında içe çekme bağlamı. 1.266 MSBT kontrol kodunun sırası ve mevcut satır bölmelerinin sayısı, tüm kaynak EN/etiket sütunları aynen kaldı. 7 ayrı canonical CSV güncellendi, 7 native MSBT çıktı değişti; 37 diğer FST dosyası, 8 RFNT font, XML, HOME/strap/VC/kılavuz ve varliklar kaynakları HEAD ile birebir. Yeni kaynak çıkarılmadı.

Tam yerel üretim ve bağımsız `dogrula.py`: HATA 0; 18 kaynak MSBT, 932 kayıt, 809 dolu TR, 619 EN-farklı, 1.266 kontrol, 17 MSBT çıktı, 8 RFNT / 48 yeni glif, 48 XML giriş / 44 farklı FST / 7.640.803 B. Ek ST10, HOME, STRAP, VC SYSTEM, N64 VC ve 6 VC MANUAL doğrulamaları HATA 0. Cihaz/Dolphin testi bekliyor; ROM içi çeviri kapsamında değişiklik yoktur.
