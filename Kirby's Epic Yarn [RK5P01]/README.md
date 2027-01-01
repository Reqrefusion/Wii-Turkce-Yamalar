# Kirby's Epic Yarn Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Kirby's Epic Yarn |
| Title ID | `RK5P01` |
| Bölge | PAL |
| WBFS klasörü | `Kirby's Epic Yarn [RK5P01]` |
| Durum | Tamamlandı — GFMC mesaj biçimi çözüldü, 13 dosyada 1684/1804 metin bloğu çevrildi; GFCP/BPE açılarak GameFont1/GameFont2 RFNT fontlarına Türkçe glifler eklendi; Riivolution yaması hazır. |
<!-- OTOMATİK:SON -->

## Durum

- **Metin:** `files/message/EnglishEU/*.bin` dosyaları `GFMC` konteyneri (2050 kayıt, 1958 metin bloğu).
  - 14 dosyadan 13'ü çevrildi (1884 kayıt, 1804 blok; 1684 blok kaynak metinden farklı, kalanı boş/yer tutucu).
  - `DemoMessage_StaffCredits.bin` kredi listesi olduğundan İngilizce bırakıldı (StaffRoll fontu Türkçe karakter içermiyor).
- **Font:** `files/env/CommonEU/GameFont1.gfa` ve `GameFont2.gfa` (`GFAC` → `GFCP` tür 1 = Nintendo BPE) açıldı.
  - İçlerindeki `GameFont1.brfnt` / `GameFont2.brfnt` (RFNT v0x104, TGLP fmt 0 I4) fontlarına `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi; `ç, ö, ü, Ç, Ö, Ü` zaten vardı.
  - `GameFontResult`, `Mission*`, `StageStart*` fontları TGLP fmt 5 (RGBA8) olduğu için dokunulmadı.
- **Yama:** `yama/riivolution/RK5P01.xml` + 13 mesaj + 2 font = **15 dosya, ~0,26 MB**.
- **Doğrulama:**
  - Yamalı 13 GFMC dosyası yeniden çözüldü; 1804 blok, 1684 kaynak metinden farklı blok.
  - Yamalı metinlerde kullanılan tüm karakterler her iki fontun CMAP tablosunda bulundu (eksik yok).
  - Glif hücrelerinde `ğ, Ğ, ı, İ, ş, Ş` dolu piksel doğrulandı.
  - XML'de 15 dosya mevcut, eksik yok.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Araçlar

- `araclar/gfa_bpe.py` — GFAC/GFCP okuyucu, BPE açıcı/sıkıştırıcı, GFA yeniden paketleyici.
- `araclar/gfmc.py` — GFMC mesaj konteyneri okuyucu/yazıcı.
- `araclar/yama_uret.py` — `ceviri/sozluk.csv` + `ceviri/bloklar.csv` + kaynak dosyalardan yamayı üretir.
- `ceviri/sozluk.csv` — satır bazlı İngilizce→Türkçe sözlük (2725 satır).

## Redaksiyon (30.12.2026)

- 1.804 GFMC metin bloğu kaynakla karşılaştırıldı; Fransızca ve Almanca PAL
  metinlerinden bağlamsal karşılıklar doğrulandı. 141 benzersiz kaynak bloğunda
  149 fiziksel düzeltme uygulandı (10 mesaj dosyası). İki görevdeki sıralı
  yer tutucular düzeltildi; kontrol kodu imzaları ve satır sonu sayıları korundu.
- Örnekler: Streak → Seri; Bow Waddle Dee → Yaylı Waddle Dee; Switch → Şalter;
  bütün fotoğrafları silme sorusu, görev ve eşya açıklamaları bağlama uygun hale getirildi.
- `ceviri/bloklar.csv` tam kaynak bloklarını eşler; ortak satır sözlüğünü
  değiştirmeden bağlama özgü düzeltmeleri yeniden üretir. GFMC yazıcısı UTF-16
  kod birimlerini sayar; üretici yama klasörünü topluca silmez.
- `araclar/dogrula.py` bağımsız GFMC/GFAC/BPE/RFNT/XML ayrıştırması ile
  referans/alias yapısını, metinlerin tamamını, sıralı yer tutucuları, 12/12
  Türkçe glif ve kullanılan tüm yazı karakterlerini, donör dışındaki eski
  glif/metrikleri ve 15 hedefi (261.701 bayt) doğruladı: **HATA 0**.
- Sound ve StaffCredits dosyalarının önceki kapsamı değiştirilmedi; ses,
  müzik, video dosyaları yama hedefi değildir. Dolphin/cihaz testi yapılmadı.

Önceki `ceviri/sozluk.json` kaydı arşiv olarak korunur; üretimin aktif kaynakları iki CSV dosyasıdır.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek diskteki 140 GFMC mesaj dosyasının tamamını (EnglishEU, EnglishUS, FrenchEU, FrenchUS, GermanEU, ItalianEU, Japanese, Korean, SpanishEU, SpanishUS; NL yok) bankanın eşsiz yerel 32 bit sec2 mesaj ID'siyle eşler. Toplam 2.071 farklı banka/ID, 20.515 fiziksel PG ve 18.225 TX bloğu. 14 ortak bankada var olan dil kaynaklarının ID vektörü aynı; Japonca `DemoMessage_EventDemo.bin` ayrıca 21 özgün ID içerir, diğer dillerde eksik banka işaretlenir. Korece `ItemMessage_Room.bin` yoktur; birçok özgün boş PG kaydı açıkça `active_empty_PG` olarak korunur. TX sayısı diller arasında değiştiği için ordinal eşleme uydurulmaz; her PG'nin bütün özgün TX dizisi, native index/ref/flag, mutlak PG/TX offseti, UTF-16BE bayt uzunluğu ve kontrol kodlarının exact byte-offset/hex değeri saklanır. Kaynak metinler tüm GFMC dosyasına bayt bayt geri kurulup doğrulanır. Önceki mevcut TR, canonical'ın ürettiği İngilizce EU yama PG dizisinden aynen alınır; kaynak-only banka ve krediler ayrı durum. Ses ve müzik adları yalnız özgün mesaj metadata kaynağı olarak korunur; hiçbir ses/müzik/video dosyası okunmadı veya değiştirilmedi.

`ceviri/dil_kaynaklari.json` özgün FST SHA-256, boyut, PG/TX ve header tablo bağımsız SHA değerlerini saklar. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız manifestteki metin bankalarını seçmeli okur; `--check` mevcut kaynaktan salt okunur karşılaştırma. Önceki iki canonical CSV, arşiv JSON ve 15 yama dosyası/XML birebir korunmuştur. Cihaz/Dolphin testi ayrıdır.

31.12.2026: varliklar/font/ iki GFAC/GFCP/BPE içindeki 12 gerçek RFNT I4 glifinin düzenlenebilir PGM maskelerini, kaynak SHA/GID/ROI, doğal metrik ve önceki alias/tam genişlik eşleme yuvası planını saklar. Üretici maskeleri varsayılan kullanır; iki GFA byte-exact, sıkı native CMAP/piksel doğrulaması ve tam 15 hedef / 261.701 B HATA 0, DIL HATA 0. Kaynak, yama, çeviri ve medya değişmedi.

## 01.01.2027 ikinci dil redaksiyonu — 1–800 fiziksel metin bloğu

Mevcut Türkçe yamanın gerçek İngilizce EU GFMC kayıtları `dil_karsilastirma.csv` içindeki `TR_state=existing_patch` kayıtlarından banka adına, artan EnglishEU_index ve aynı PG içindeki TX sırasına göre sıralandı; `ItemMessage_Sound.bin` (104 müzik adı) ayrı kapsam olarak çıkarıldı. 1.700 olağan TX bloğunun ilk 800'ü (1 tabanlı, DemoMessage_EnvDemo.bin/0708ad01–ItemMessage_Interior.bin/5ccbe00f) tek tek EN/TR okundu. Karar gerektiren örnekler aynı native PG ID'sinde EN US/FR/DE/IT/ES ve uygun yerlerde JP karşılıklarıyla doğrulandı; farklı dillerin TX bölümlemesi zorlanmadı. Bir sonraki kesintisiz sıra 801.

54 benzersiz kaynak blok / 54 fiziksel TX ve PG kaydı değişti: EnvDemo 15, StoryDemo 15, Game 7, Character 12, Demo 3, Interior 2. Örn. kiralık daire piyasa bağlamı (FR marché, ES mercado inmobiliario), Dom Woole'un hitap üslubu, Fluff'un samimi konuşması, "Buck up" → "Üzülme", pasta dengesi/deprem cümlesi, denizcinin top biçiminde kafası, Sinister Designs → Uğursuz Planlar (FR desseins, ES tejemanejes), mide guruldaması, donatılı kanepe adı. Müzik adları ve personel kredileri değiştirilmedi. Mevcut etkin blok tablosuna 41 bağlam düzeltmesi eklendi, 13 mevcut kayıt güncellendi; 182 benzersiz blok / 190 fiziksel etkin redaksiyon. Satır sözlüğü ve kullanıcı düzenleme araçları değişmedi. Kaynak İngilizce ve diğer tüm diller/ID/offset/metadata birebir; karşılaştırma arşivinde yalnız 54 TR hücresi değişti. Sıralı kontrol kodları ve satır sonu sayıları korundu.

`yama_uret.py`, `dogrula.py`, `dil_karsilastirma.py --export --check`: HATA 0 ve DIL HATA0; 1.884 native kayıt, 1.804 TX, 1.684 EN-farklı, 12/12 Türkçe glif iki GFA; 15 FST / 261.595 B. Altı GFMC çıktı değişti, diğer yedi GFMC, iki GFA/font maskeleri, XML ve dil kaynağı manifesti byte-exact. 140 özgün GFMC bütün-dosya turu byte-exact (10 dil, 2.071 farklı PG ID, 20.515 fiziksel PG, 18.225 TX). Yeni kaynak dosya çıkarılmadı. Cihaz/Dolphin testi yapılmadı.

## 01.01.2027 ikinci dil redaksiyonu — 801–1700 (tamamlandı)

Bir önceki aralıkla aynı sıra (banka adı, artan EnglishEU_index, PG içindeki TX sırası; Sound hariç) ile 801–1700 arasında kalan 900 olağan TX (ItemMessage_Interior.bin/9c75cf0f–ItemMessage_StageName.bin/144fa6f9) EN/TR satır satır okundu. Karar gerektiren örnekler gerçek EN US/FR/DE/IT/ES/JP PG ID'lerinden doğrulandı. 53 yeni benzersiz kaynak düzeltmesi / 54 fiziksel TX ve PG: Interior 22, Operation 8, Pattern 18, StageName 6. İki Roll Up fiziksel hareket etiketi aynı kaynaktan Sar olarak, Boost → Turbo (FR/DE/IT/ES Turbo), Dangler Light → Fener Balığı Lambası (JP アンコウ, FR lotte, IT pesce), Basketball Net → Basketbol Potası, Tube Town → Devre Kasabası (FR branché, DE Stromhausen, IT Scheda madre, JP elektronik dünya), Frosty Wheel → Buzlu Dönme Dolap (ES Noria, FR manège, JP かんらんしゃ), Chain Link → Tel Örgü (DE Maschendraht, FR grillage) ve görev/mobilya açıklamaları düzeltildi. `bloklar.csv` 8 mevcut düzeltme değişti, 45 yeni eklendi; 227 benzersiz etkin redaksiyon / 235 fiziksel blok. Sözlük değişmedi. Bu geçişte 54 TR hücresi dışında dil karşılaştırmasının her kaynak/metaveri hücresi aynen kaldı.

Böylece 1.700/1.700 olağan metin bloğu iki kesintisiz manuel turda incelenmiş; 107 farklı kaynak bloğu / 108 fiziksel TX düzeltilmiştir (54+53 farklı kaynak, 54+54 TX). Ayrı 104 ses/müzik adı ve çevrilmeyen özgün StaffCredits bu incelemenin parçası değildir. Kaynak dili, kontrol kodları, satır sonu sayıları ve diğer diller korunmuştur.

Üretim ve bağımsız doğrulama **HATA 0**, 1.884 kayıt / 1.804 TX / 1.684 EN-farklı, iki GFA'da 12/12 Türkçe glif, 15 FST / 261.713 B. Sadece dört GFMC çıktı değişti; diğer dokuz GFMC, iki GFA/font varlıkları, XML ve dil kaynağı manifesti birebir. DIL HATA0: 140 özgün GFMC dosya byte-exact turu; 10 dil, 2.071 native PG ID, 20.515 fiziksel PG, 18.225 TX. Yeni kaynak çıkarılmadı. Cihaz/Dolphin testi yapılmadı.
