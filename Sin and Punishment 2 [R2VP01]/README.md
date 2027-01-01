# Sin and Punishment: Successor of the Skies Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Sin and Punishment: Successor of the Skies |
| Title ID | `R2VP01` |
| Bölge | PAL |
| WBFS klasörü | `Sin and Punishment 2 [R2VP01]` |
| Kaynak imaj | `E:\wbfs\Sin and Punishment 2 [R2VP01]\R2VP01.wbfs` (1158 MiB) |
| Veri dosyası sayısı | 277 |
| Durum | Tamamlandı — `DATA/sys/main.dol` içindeki İngilizce dize havuzu (231 benzersiz dize) Türkçe; `MsgFont_eu.brfnt` RFNT fontuna 6 Türkçe glif eklendi; 2 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 104, CSV tablo: 2, font (brfnt/bfn): 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/R2VP01.txt`](../raporlar/dosya-listeleri/R2VP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R2VP01.xml` ve `riivolution/R2VP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `DATA/sys/main.dol` içindeki İngilizce dize havuzu (dosya ofseti `0x2e6b08`–`0x2e9bd0`; 234 hizalı işaretçi, 231 benzersiz NUL sonlu dize). `0x2e8f05`–`0x2e8f4c` arasındaki UTF-16BE slogan bloğu dokunulmadan korundu.
  - `ceviri/strings.csv` (ID = eski DOL ofseti, EN, TR): 231 kayıt (223 benzersiz içerik; 160 Türkçe kayıt tek tek gözden geçirilip düzeltildi). `⟦HEX⟧` bayt belirteçleri (renk/buton kontrolleri, 0x01/0x02/0xFE/0xFF dizileri) ve `%s`/`%d` yer tutucuları korundu; satır sonları ve girintiler düzenlendi; Türkçe büyük harf uygulandı.
  - Metin motoru 0x80–0x9F baytlarını iki baytlık kod olarak tüketir. Fontun `CMAP`'inde mevcut aksanlı kodlar kullanıldı: `Ç`=0x8447, `ç`=0x8477, `Ö`=0x8456, `ö`=0x8487, `Ü`=0x845C, `ü`=0x848D. Eksik 6 harf için yeni iki baytlık kodlar: `ğ`=0x8540, `Ğ`=0x8541, `ı`=0x8542, `İ`=0x8543, `ş`=0x8544, `Ş`=0x8545.
  - Çevirinin 223 benzersiz içeriği İngilizce havuzun iki parçasına (`0x2e6b08`–`0x2e8f05` ve `0x2e8f4c`–`0x2e9bd0`; toplam 12417 bayt) yerleştirildi: 11625 bayt kullanılıyor, 792 bayt boş. 234 işaretçi yeni adreslere güncellendi. Önceki sürümün kullandığı Japonca dize havuzu özgün haline döndürüldü. İngilizce havuzları ve güncellenen işaretçiler dışındaki DOL baytları, UTF-16 blok ve tüm diğer diller, özgün kaynakla birebir. Üretici, metin sığmazsa eski yamaya dokunmadan durur.
- **Font:** `DATA/files/MsgFont_eu.brfnt` (RFNT; FINF/TGLP/CWDH/CMAP×3; TGLP fmt 2 IA4, 32×32 hücreli 165 sayfa; 169816 bayt). `Ç, ç, Ö, ö, Ü, ü` 0x84xx kodlarında zaten vardı. Eksik `ğ, Ğ, ı, İ, ş, Ş` için 6 yeni doku sayfası (6×1024 bayt), 6 metrik ve yeni `CMAP` method 1 bloğu (0x8540–0x8545 → glif 165–170) eklendi; TGLP/CWDH boyutları, CMAP zinciri, FINF işaretçileri ve RFNT boyutu güncellendi (176012 bayt). Glifler g/G + breve, noktasız i, I + nokta, s/S + çengel (mevcut ç/Ç gliflerinden) ile türetildi. Fontun ASCII `i` glifi noktasız olduğundan `i`'ye sentetik nokta eklendi; Türkçe `ı` noktasız kopyadır.
- **Yama:** `yama/riivolution/R2VP01.xml` + `sys/main.dol` (3,45 MB) + `files/MsgFont_eu.brfnt` (176 KB) = **2 dosya** (~3,45 MB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — 234 işaretçinin tamamı CSV/TR baytlarıyla birebir, 223 benzersiz içerik kümesi eşit, UTF-16 slogan korunmuş, font 171 sayfa/171 gerçek CMAP kodu, 6 yeni glif dolu, eski glifler (ASCII i hariç) değişmemiş, TR metinlerdeki tüm karakterler fontta kodlu, XML 2 dosyayı listeliyor, **0 hata**. Ayrıca `araclar/test_yama_uret.py` içindeki 4 regresyon testi başarıyla tamamlandı (diğer dil havuzları, belirteç sırası, satır sonları ve taşma). Kaynak konumu gerekirse `R2VP01_SOURCE` ortam değişkeniyle belirlenebilir.
- Cihaz/Dolphin üzerinde test edilmedi.

30.12.2026: 24 menü/sistem redaksiyon, DOL 231 kayıt/234 işaretçi, 11.672/12.417 B havuz; önceki font aynı. Gerçek ana oyun altyazısı 555 üyeli texture_eu.arc (215.877.024 B) içinde 46 İngilizce TX0..TX7 native IA4 atlası, 25 SONG atlası kapsam dışı/korunuyor. Açılış TX0_0_EN 17 SPRX frame/3 native atlas; 16 TR ve 1 özgün kısa özel ad, 176.776 değişen IA4 bayt, 3 doğrulanmış sparse aralık655.360 B, diğer metadata ve üyeler aynı. 5 XML hedef4.277.292 B HATA0, 43 kalan atlas ve cihaz testi bekliyor.

30.12.2026 Bölüm 1–2: 87 SPRX native frame, 84 Türkçe/3 korunan özel ad, 14 yeni IA4 atlas aralığı3.145.728 B, 971.286 değişen native bayt. Önceki açılış ve DOL/font birebir, toplam17/46 EN atlas (100 çevrilmiş/104 frame), 19 XML hedef7.423.020 B bağımsız HATA 0. Diğer 29 atlas bekliyor; SONG/medya korundu.

30.12.2026 Bölüm 3–5: 109 native SPRX frame, 107 TR ve iki özel ad byte-exact. 14 yeni sparse IA4 aralığı, önceki açılış/bölüm 1–2 atlasları byte-exact. Toplam31/46 gerçek EN atlas, 207 çevrilmiş/213 frame, 2.518.717 değişen native IA4 bayt, 33 XML hedef11.519.020 B bağımsız HATA 0. Bölüm6/7 ve cihaz testi bekliyor.

30.12.2026 Bölüm6–7: son 15 EN atlas tamamlandı. Toplam 46/46 gerçek İngilizce hikâye altyazı atlası, 308 fiziksel/303 benzersiz native UV referansı,294 fiziksel/291 benzersiz Türkçe;12 benzersiz özel ad/uygun kaynak aynen. 5 aynı UV kutusu source/EN/TR tamamen eşitse yeniden kullanılıyor, kısmi çakışma yasak. 3.414.056 native değişen IA4 bayt; 46 sparse parça11.010.048 B, DOL ve font ile 48 XML hedef14.631.980 B bağımsız HATA0. Önceki 31 atlas ve 25 SONG kaynak menüleri/media aynen, cihaz testi ve raster UI/strap ayrı kapsam.

30.12.2026 UI/güvenlik: FONT03EEN, FONT06EEN, STRAPAEEN ve STRAPBEEN içinde 11 native metin kutusu (10 farklı metin), 55.407 değişen IA8/RGB565 piksel; 4 sparse aralık 1.146.880 B. Önceki 48 hedef birebir, toplam 52 hedef 15.778.860 B. SPRX UV, diğer pikseller, metadata ve medya korunmuştur; bağımsız HATA0. Karışık sanat/metin M_ICON/MSICON, diğer raster ve cihaz testi bekliyor.

30.12.2026 ek native UI: İngilizce comdat2een.arc içindeki gerçek SPRX UV referanslarından M_FONT02EU (OK→ONAY, CANCEL→İPTAL) ve MENU02EEN (TIME→SÜRE, SCORE→PUAN) metinleri seçildi. 4 benzersiz yerel etiket, 5 gerçek SPRX referansı (TIME çerçeve2/4 aynı UV), 6 native mip/metin bölgesi. İki IA8 mip seviyesinde düğmenin siyah çerçeve pikselleri ve diğer harf/controller grafikleri birebir; RGBA8 skor/süre çerçevelerinin tamamı saf metindir. Gerçek kaynak eşlemesi, UV sınırları, iki doku SHA ve mip geometrisi bağımsız doğrulandı. Kaynak dış tüm byte'lar aynı, 4.413 piksel değişti. Yeni sparse aralıklar 294.912 B, önceki 52 çıktı Git byte-byte aynı. Toplam 54 XML hedefi / 16.073.772 B, **HATA 0**. Ana ve düşük mip önizlemeleri görsel kontrol edildi. M_ICON09EEN texture referansı kaynak SPRX başlığında bulunmasına rağmen hiçbir çerçeve bu atlas indeksini kullanmadığı için kanıtsız yama yapılmadı; karma ikon, arka plan sanatları, SONG ve medya değişmedi. Düzenlenebilir `ceviri/ui_labels.csv` ve bağımsız `araclar/ui_labels_dogrula.py`. Wii/Dolphin testi bekliyor.

31.12.2026 ek HUD metinleri: kaynak MENU02EEN gerçek SPRX frame 1/3 (iki farklı renkli COMMANDER→KOMUTAN), 13 (HURRY UP!→ACELE ET!) ve 14 (LIFE RESTORED!→CAN YENİLENDİ!) saf RGBA8 metin bölgeleri. DE/FR/IT kaynakları aynı işlev/metin türünü doğruluyor. İlk harf renkleri ve alarmın kırmızı/yeşil vurgusu korunarak dört yerel metin çevrildi; 5768 ek değişen piksel; 4.413 önceki değişen piksel ve 53 diğer payload birebir. Önceki 54 XML hedefi / 16.073.772 B değişmedi; 8 fiziksel native UI etiketi/9 gerçek UV referansı, 10 mip/metin bölgesi. Cihaz testi bekliyor.

31.12.2026 sabit menü alfa metinleri: 5 native SPRX UV etiketi OPTIONS, CONTROLLER SETTINGS -, PLAYER 1/2 ve GAME; DE/FR/IT kaynaklarında 15 UV karşılığı ceviri/ui_menu_locale_proofs.csv ile SHA kaynak kanıtlı. MSICON04EEN ve M_ICON03EEN iki yeni RGBA8 sparse aralık; yalnızca kaynak düşük opaklıktaki alfa yazısı değişti, RGB byte’ları, çerçeve, metadata ve diğer pikseller aynı. Oyuncu panelinde kaynak negatif alfa korunmuştur. Beş EN/TR önizleme görsel denetlendi; örtüşen SELECT SAVE FILE / SELECT UV’lerine dokunulmadı. Önceki 54 payload SHA256 birebir; toplam 56 XML hedefi / 17646636 B, bağımsız HATA0. SONG/ses/müzik/video değişmedi; cihaz testi yok.

## Duzenlenebilir grafik ve font girdileri

\`varliklar/native_editable/\` icinde 13 UI etiketi icin 15 native ROI PNG, 6 Turkce glif ve noktali ASCII i icin 7 PNG maskesi ile kaynak SHA/ROI/metrik manifesti saklanir. Uretici varsayilan olarak bunlari kullanir; acik yeniden render icin R2VP01_RENDER_GENERATED=1. 56 yama parcasi ve XML staging yeniden uretiminde byte-exact, bagimsiz HATA 0. Kaynak arsiv/medya kopyalanmadi. Ayrinti: varliklar/native_editable/README.md.

31.12.2026 RFNT yapı onarımı: `MsgFont_eu.brfnt` başlığı 6 blok bildirirken 7 fiziksel blok ve son CMAP kendisine dönen pointer içeriyordu. Üretici başlığı gerçek sayıya günceller (6→7), terminal CMAP next=0 yazar. Yalnızca dört bayt (0x0F, 0x2AF7D, 0x2AF7E, 0x2AF7F) değişti; 176.012 B font, 171 CMAP eşlemesi, metrikler, kaynak non-target byte'lar, 7 editable PNG maske ve tüm diğer yama/XML/CSV aynen. Bağımsız `araclar/font_integrity.py` gerçek RFNT blok sayısı, FINF işaretçileri ve döngüsüz CMAP zincirinin terminal sıfırını ve kaynak doku + yedi maskeden tam native atlası doğrular. Eski SHA `045a90d0f1dc63fe307510eeacc1f0fb2501f6c6d2b2cb1533a4f63ecf326671`, yeni `39e2be5f8aa5948b72317e0995cfb36305ab769c4f58a3102ca1cbd3959ffe68`. HATA 0; cihaz testi bekliyor.

31.12.2026 düzenlenebilir hikâye altyazıları: `varliklar/subtitle_editable/` içinde yalnızca gerçekten çevrilmiş 291 benzersiz native IA4 ROI (16 açılış + 275 bölüm, toplam 294 fiziksel çevrilmiş SPRX frame). 46 atlas / 308 gerçek frame, 5 tam UV tekrarı (3 çevrilmiş, 2 aynen); 12 benzersiz uygun kaynak/özel ad korunur, bu alanlar için yeni maske yok. PNG LA iki native nibble kanalını ayrı tutar (L=low intensity, A=high alpha, 0..15 değerin 17 ile çarpılmış hali). 291 PNG toplam 1.717.938 B, tam atlas veya medya kopyası yok. Manifest gerçek SPRX/native atlas/ROI SHA-256, boyut ve disk sparse offset, EN/TR ve fiziksel frame referansları ile ilk maske hash'lerini kaydeder. Düzenlenmiş PNG varsayılan native üretim girdisidir; `R2VP01_RENDER_GENERATED=1` ile açık yeniden render yapılabilir. Bağımsız `opening_dogrula.py`/`stage_dogrula.py` gerçek native ROI kanalları ve source hash/geometry/offset, dış byte'lar, tam UV tekrarları, değişmeyen ROI'ler ve tam maske kapsamını doğrular. 46 hikâye sparse parçasının bellekte yeniden üretimi mevcut yamayla birebir; 56 mevcut hedef/XML, 7 font/15 UI maskesi, canonical CSV ve SONG/ses/müzik/video değişmedi. Tam HATA0; cihaz testi bekliyor.

31.12.2026 kaynak dil arşivi: gerçek `DATA/sys/main.dol` içinde 0x311318 başlangıçlı, 0x610 byte adımlı 6 eş ordinal banka (JP, EN, FR, ES, IT, DE), her biri 388 fiziksel slot. `ceviri/kaynak_diller/dil_karsilastirma.csv` toplam 2.328 pointer word/target, 2.159 NUL8 gerçek kaynak, 12 UTF-16BE gerçek kaynak ve 157 dosya dışında runtime BSS pointer’ı saklar. Bilinmeyen custom glif kodları/control baytları kaynak lexical belirteç ve exact raw hex ile korunur; uydurulmuş Unicode veya eksik dil yok. `dol_manifest.json` gerçek 6 banka SHA, DOL SHA, BSS/slot metadata ve eski 64 canonical/yama/XML SHA kanıtını saklar. `python araclar/dol_kaynak_diller.py` tüm pointer word dizilerini, raw NUL8/UTF16BE ve mevcut 15 DE/FR/IT grafik SPRX kaynak kanıtını yeniden doğrular; HATA 0. Ayrı bulgu: EN 327/328 slotları, `0x2e8f04`/`0x2e8f20` gerçek UTF-16BE başlık/slogan, eski CSV’de boş tek-bayt olarak kataloglanmış ve mevcut yama iki pointer’ı aynı boş hedefe yönlendiriyor. Bu kaynak arşivleme aşamasında canonical/yama değiştirilmedi; geniş dizgi pointer onarımı ayrı iş.

31.12.2026 UTF-16BE native pointer onarımı (üstteki kaynak arşiv bulgusu çözüldü): EN slot 327/328, `0x2e8f04`/`0x2e8f20` metinleri orijinal title/slogan olarak gerçek UTF-16BE ve NUL16 terminatörleriyle korundu. İki canonical CSV kaydı artık gerçek EN değerini içerir, TR=EN korunmuş olarak tutulur. `0x311e44` ve `0x311e48` işaretçileri özgün `0x802ece04`/`0x802ece20` olarak bırakılır; NUL8 repack bu iki kaydı dışarıda bırakır. İlk yazılabilir havuz sonu `0x2e8f04`, toplam kapasite 12.416 B; 232 NUL8 referansı/222 benzersiz byte içeriği, 11.671 B kullanılır, 745 B boş. Gerçek geniş 2 kaynak pointer ve byte bloğu birebir. Önceki DOL SHA `4bde2a3547cee45df7ff71dd1f238e3df37e039b876226f2100710e08d7f7952`, yeni `7c3d9a48fb290d2e2fb4f5f236b8226995dadf17e8ab3b0be30eb397c0382f76`; 1.494 değişen byte (21 ilk havuz, 1.387 ikinci havuz, 86 pointer byte), bu alanlar dışında sıfır değişiklik. Diğer beş dilin gerçek native bankaları ve kaynak DOL non-target byte’ları birebir, diğer 55 yama payload ve XML SHA değişmedi. Kaynak arşiv CSV SHA aynı, manifest yalnız iki onaylı değişikliğin önceki ve yeni SHA değerlerini ayrı saklar. `dol_kaynak_diller.py --check`, `dogrula.py` HATA 0; 5 DOL regresyon testi başarılı. Cihaz/Dolphin testi yapılmadı.

## Düzenlenebilir native güvenlik ve skor metinleri

`varliklar/safety_work/plan.json` ve 11 PNG (63.177 B): FONT03EEN/FONT06EEN 7 IA8 metin ROI (LA PNG, L=yoğunluk ve A=alfa, gerçek tam 8-bit kanallar), STRAPAEEN/STRAPBEEN 4 RGB565 metin bölgesi (L PNG, CSV kaynak renk bileşimi). Gerçek TEX0/SPRX SHA, yerel format/boyut, frame/UV ROI ve sparse disk offset/length/önceki çıktı SHA planı. Normal `ui_safety.py` kayıtlı maskeleri kullanır; bağımsız `ui_dogrula.py` gerçek native iki baytlık pikselleri maskeden yeniden hesaplar ve tüm diğer alanların kaynak byte eşitliğini korur. `python -B araclar/safety_work.py --check`: 4 mevcut sparse aralık 1.146.880 B byte-exact; 55.407 değişen piksel ve bağımsız UI HATA 0. Parametresiz araç başlangıç maskelerini yeniden çıkarır (kullanıcı düzenlemesinden sonra üzerine yazmayın). Önceki UI/font/altyazı girdileri, canonical CSV, yama/XML korunmuştur; kaynak atlas/medya kopyalanmamıştır.
