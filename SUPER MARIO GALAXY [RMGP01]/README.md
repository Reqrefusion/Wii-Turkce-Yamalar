# Super Mario Galaxy Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Super Mario Galaxy |
| Title ID | `RMGP01` |
| Bölge | PAL |
| WBFS klasörü | `SUPER MARIO GALAXY [RMGP01]` |
| Kaynak imaj | `E:\wbfs\SUPER MARIO GALAXY [RMGP01]\RMGP01.wbfs` (3510 MiB) |
| Veri dosyası sayısı | 2394 |
| Durum | Tamamlandı — `Eu*/MessageData/Message.arc` 6 dil arşivinde `message.bmg` 1745 dolu mesaj Türkçe; `LayoutData/Font.arc` içindeki 3 fonta Türkçe glifler eklendi; 7 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 2241, metin (txt/xml/json/ini): 2, CSV tablo: 1, Yaz0 arşivi (.szs/.lz): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RMGP01.txt`](../raporlar/dosya-listeleri/RMGP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RMGP01.xml` ve `riivolution/RMGP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/Eu{English,French,German,Italian,Spanish,Dutch}/MessageData/Message.arc` (Yaz0 + RARC).
  - İçindeki `message.bmg` SMG BMG biçimi: `MESGbmg1`, 2464 `INF1` kaydı (12 bayt; metin ofseti girişin +8 baytında), `DAT1` UTF-16BE dizeler, `0x001A` kaçışları; `FLW1/FLI1` ve `messageid.tbl`/`struct.tbl` korundu.
  - `ceviri/message_tr.csv`: 2464 satır (1745 dolu mesaj); 1634 tekil paragraf çevrildi. `[[n]]` kaçış yer tutucuları korundu; kaçış kodu düşen birkaç mesaj İngilizce bırakıldı/düzenlendi. Metin 149 karakterde 38 sütuna sarıldı.
  - Aynı Türkçe `message.bmg` 6 dil arşivinin tamamına yazıldı; RARC dosya verileri 0x20 hizalı yeniden paketlendi, Yaz0 literal bloklarla üretildi.
- **Font:** `files/LayoutData/Font.arc` (Yaz0 + RARC, 5 BRFNT).
  - `messagefont26.brfnt` (I4): `brfnt_tr` ile `ğ, Ğ, ı, İ, ş, Ş` eklendi; `ç, Ç, ö, Ö, ü, Ü` zaten vardı.
  - `cinemafont26.brfnt` (I4): 6 harf + eksik `Ö` (O + çift nokta) eklendi.
  - `menufont64.brfnt` (IA4): 12 Türkçe harf, kaynak gliflerin iki nibble kanalı ayrı korunarak eklendi. Sinema ve menü fontlarının birleşik i noktası/gövdesi doğru bölündü. CMAP method-2 gerçek u16 kayıt sayısı ve sıralı code/gid çiftleriyle yazılır; menü fontuna 72 baytlık bağlı CMAP bloğu eklendi.
  - `numberfont.brfnt` ve `picturefont.brfnt` (fmt 5, sayı/simge) değiştirilmedi.
- **Yama:** `yama/riivolution/RMGP01.xml` + 6 `Message.arc` + 1 `Font.arc` = **7 dosya** (~4,56 MB).
- **Doğrulama:** 6 arşivde de 2464 kayıt / 1745 dolu mesaj; `messageid.tbl` ve `struct.tbl` bayt bayt aynı; `FLW1/FLI1` kuyruğu korunmuş; 3 fontta 12 Türkçe harfin tamamı CMAP'te; `messagefont26` çeviride geçen tüm karakterleri kapsıyor; XML 7 dosyayı listeliyor. `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Font regresyonu:** `python -B araclar/font_dogrula.py` bağımsız RFNT/CMAP zincirini, 25 yeni glifin metrik ve gerçek piksel verisini, mevcut kullanılan karakterlerin haritalama/metrik/piksel eşitliğini ve diğer RARC girdilerini doğrular. `python -B araclar/yama_uret.py --font-only` sadece Font.arc üretir; metin CSV, 6 dil yaması ve XML değişmez.
- **Test edilmedi** (Dolphin/gerçek cihaz).


### Redaksiyon

- İngilizce ve Fransızca, Almanca, İtalyanca, İspanyolca yerel kaynaklarla karşılaştırılan 22 mesaj/görev adı düzeltildi (132 fiziksel kayıt). Özellikle birlikte gelen grubun tekil çevrilmesi, doğal sözcük dizimi, bağlama uymayan görev başlıkları ve Dino Pirana adı düzeltildi. Kontrol belirteçleri sırası ve ham baytları değişmedi.
- Bağımsız `araclar/dogrula.py` 6 dilde 2464 kaydı, INF1 metaverisini, DAT1 yerleşimi ve FLW1/FLI1 kuyruğunu, diğer RARC üyelerini, XML ve 25 yeni font glifini doğrular. Önceki yamada düzeltme dışındaki 2442 mesajın her dilde baytları aynı; Font.arc değişmedi. 7 hedef, HATA 0. Oyun içi test yapılmadı.

31.12.2026: Özgün dil karşılaştırma tablosu `ceviri/dil_karsilastirma.csv`. Gerçek PAL FST yalnız 6 EuEnglish/French/German/Italian/Spanish/Dutch `MessageData/Message.arc`; hepsi kendi RMGP01 diskinden seçmeli çıkarıldı, JP `missing_locale`. `messageid.tbl` BCSV tablosunda 2464 sıralı benzersiz index ve native key (0 boş), kaynak key string offseti ve yapısı tüm dillerde birebir; `struct.tbl`, INF1 normalleştirilmiş metadata ve FLW1/FLI1 kuyruğu da birebir. Canonical EN/TR snapshot ve diğer 5 özgün dil; 503 inactive + 216 active-empty her dil, native kontrol EN/FR/DE/IT/ES/NL sırasıyla 3451/3532/3618/3523/3477/3451. Dilde gerçek DAT offset, INF1 8-byte nitelik ve tam escape payload hex JSON kaydedilir, UTF16BE metin + escape ile native kaynak kayıt ve sonlandırıcısı birebir yeniden kurulur. `ceviri/dil_kaynaklari.json` kaynak disk/FST/SHA/boyut, BMG/messageid/struct/flow hash; `python -X utf8 araclar/dil_karsilastirma.py --extract --export --check` altı kaynak mesaj arşivini geçici klasöre seçmeli hazırlar ve CSV karşılaştırmasını tekrar üretir; `--check` source/metadata/controls/canonical EN/TR doğrular. Canonical CSV, 7 patch ve XML aggregate SHA birebir; tam HATA0, 4.639.828 B. Medya/E: kaynağı değişmedi; Wii/Dolphin testi yapılmadı.

### Düzenlenebilir Türkçe font glifleri (31.12.2026)

- `varliklar/font/` altında mevcut 25 yeni glif (37 native P2 PGM kanalı): `messagefont26` 6 I4 (26×32), `cinemafont26` 7 I4 (27×33), `menufont64` 12 glif × iki IA4 nibble kanalı (59×63). Piksel değerleri her kanalda 0..15; IA4 iki kanal ayrı ve kayıpsız düzenlenebilir. Yalnızca eklenen glifler, kaynak atlası veya medya kopyalanmadı. `plan.json` kaynak RARC/RFNT SHA-256, ilk yama/maske SHA-256, GID/Unicode, hedef ROI, CWDH metrikleri ve mevcut CMAP alias planı (cinema 7, message 6, menu 12 mevcut kullanılmayan kaynak alias; cinema/message 7/6 kaldırılmış CMAP eşlemesi) içerir. Bunlar canonical TR'de kullanılmaz; yeni alias eklenmedi. İlk maske hash'i tarihsel köken bilgisidir.
- `araclar/font_varliklari.py` maskeleri `yama_uret.py --font-only` ve tam üretim zincirinde tüketir. Bağımsız `font_dogrula.py` maskenin gerçek native piksel/kanal ve metrik değerlerini, tüm hedef dışı atlas nibble'ları ve metrikleri, CMAP/alias eşlemelerini, RFNT bağlı bloklarını ve diğer RARC üyelerini denetler. Bellekte tam Font.arc yeniden üretimi mevcut sıkıştırılmış arşivle byte-exact: SHA-256 `9fbaf75b2df055b96fe7d7e6e342f614108f6247ea9f8cb3b2bd8206d2801c19`. 7 disk hedefi/4.639.828 B, XML, canonical ve dil karşılaştırma tabloları değişmedi; tam HATA 0. Cihaz testi bekliyor.
