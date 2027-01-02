# Cars Race-O-Rama Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Cars Race-O-Rama |
| Title ID | `R6OP78` |
| Bölge | PAL |
| WBFS klasörü | `Cars - Race-O-Rama [R6OP78]` |
| Kaynak imaj | `E:\wbfs\Cars - Race-O-Rama [R6OP78]\R6OP78.wbfs` (3300 MiB) |
| Veri dosyası sayısı | 454 |
| Durum | Tamamlandı — `E.arc` içindeki 15 `Loc/E_L_*.bin` dosyasında 2591 kaynak giriş işlendi (1913 ana metin + 74 dinamik şablon çevirisi); BodegaSans/GarageGothic fontlarının 2 GCT atlası ve 6 CEL kopyasına 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) eklendi; Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 5, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/R6OP78.txt`](../raporlar/dosya-listeleri/R6OP78.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R6OP78.xml` ve `riivolution/R6OP78/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Kaynak ve kapsam:** Metinler, fontlar ve diğer ortak varlıklar `DATA/files/E.arc` (319 MB, U8 arşivi) içinde. `C.arc` yalnızca anahtar tabloları (`.loc`) ve kullanılmayan sabit UI font dokularını taşıyor; yama için yalnızca `E.arc` değiştirildi.
- **Metin:** `Loc/E_L_*.bin` (15 dosya: Achievements, CarsFrontEndUI, CommonUI, CutScene_1, EventInfo, InGameUI, LoadingTips, MiniGames, RelayRaceUI, RustbucketUI, TRC_PS2/PS3/WII/WII_EU/X360).
  - Biçim: `u32 boyut` + UTF-16LE BOM + NUL sonlu dizeler (yalnızca `X` olan yer tutucular UTF-8) + `.loc` sırasıyla giriş kayıtları (`IsDynamic`, eklenen dizeler, konumlar, bağlı girişler). `CopiedToEnd` dinamik kopyaları da çevrildi.
  - `ceviri/metinler.csv`: 2591 giriş (Dosya, Sıra, Anahtar, EN, EkEN, TR, EkTR). `{{...}}` ve `%s/%d` token'ları, satır sonları ve baştaki/sondaki boşluklar korundu; fontta olmayan tipografik işaretler ASCII karşılıklarına çevrildi.
  - Özel adlar ve marka terimleri (Lightning McQueen, Mater, Radiator Springs vb.) yerelleştirilmiş biçimleriyle bırakıldı; düğme komutları (KABUL ET, GERİ, ONAYLA, SEÇ...) tek tek düzeltildi.
- **Font:** `Font/18_BodegaSans-Medium.gct` (CI8, 256×256, 256 renk paleti) + `.cel` (171 hücre) ve aynı içerikli `FE_GarageGothicBlack` / `_3D` / `_popup` / `_trc` kopyaları.
  - ç, ö, ü, Ç, Ö, Ü ve â/î/û fontta zaten vardı. Eksik ğ, Ğ, ı, İ, ş, Ş için metinlerde kullanılmayan 6 aksanlı Latin hücresi (191, 193, 204, 161, 223, 245) yeniden kullanıldı; glifler g, G, i, I, s, S tabanlarından türetildi (breve, nokta ve çengel çizildi), CEL kayıtlarının kod noktaları Türkçe kodlarla değiştirildi. Dosya boyutları ve atlas ölçüsü değişmedi.
  - `XX_SpeedometerFont` (CMPR, yalnızca rakam/simge) ve `FE_ProfileFont` (ASCII büyük harf/rakam girişi) kapsam dışı bırakıldı.
  - `NeutraDisplayTitling26` fontunun metrik tablosu `main.dol` içine gömülü olduğundan ve yalnızca birkaç sonuç ekranı başlığında kullanıldığından değiştirilmedi; bu ekranlarda kullanılan metinler desteklenen karakterlerle sınırlı tutuldu.
- **Yama:** `yama/riivolution/R6OP78/files/E.arc` (319.547.488 bayt) + `yama/riivolution/R6OP78.xml` (`disc="/E.arc"`, `external="R6OP78/files/E.arc"`). `araclar/yama_uret.py` ile yeniden üretilir.
- **Doğrulama:** `araclar/dogrula.py` — U8 düğüm yapısı, değişmeyen dosyaların bayt eşitliği, 15 BIN dosyasında CSV ile birebir değerler, token/satır sonu/karakter kümesi, font CEL/GCT yapısı (6 yeni kod, boş olmayan glifler, eski gliflerin korunması) ve XML kontrolü; **HATA 0**.

## Kaynak karşılaştırmalı redaksiyon

- İngilizce ve Fransızca özgün yerelleştirme arşivlerinde 15 × 2591 aynı sıralı kayıt denetlendi. F.arc yalnız kaynak karşılaştırması için kullanıldı, değiştirilmedi. 444 CSV satırı değişti; 1913 normal ana metin ve 74 dinamik şablon İngilizceden farklı. Karakter/şehir adları ve 11 hareket tanımlayıcısı özgün EN/FR eşitliğine göre korundu; PS2'ye özel 37 dinamik şablon orijinaline döndürüldü.
- 420 X tampon kaydı denetlendi. Önceki 227 bozuk tamponun ASCII X bayt gösterimi onarıldı. EN'deki 121 ve FR'deki 116 dinamik şablonun tamamı için tampon boyutu = UTF-16LE şablon boyutu + bağlı tamponların bayt toplamı. TR'de aynı formül uygulanır; 70 dinamik tamponun boyutu özgün EN'den farklı, diğer sabit tamponlar kaynağa birebir eşit. EkTRKonum sütunu UTF-16 kod birimi cinsinden ekleme konumlarını taşır; 71 konum değiştirildi.
- U8 nispi başlık uzunluğu, klasör ağacı ve isim tablosu korunur. Bağımsız doğrulayıcı üretici modülünü kullanmadan arşiv, BIN ve fontları ayrıştırır; 4374 düğümün metin/font dışındaki bütün veri içerikleri birebir kaynaktır. 2 GCT + 6 CEL aynı özgün font kopyası, mevcut 12 Türkçe harf desteği ve bağış hücreleri dışında piksel/metrik eşitliği doğrulandı. Profil, hız göstergesi fontu ve diğer dosyalar değiştirilmedi.
- HATA 0 (statik doğrulama); Wii/Dolphin çalışma testi yapılmadı.

## Native kaynak dil arsivi

varliklar/source_comparison/ gercek C.arc 15 LOC anahtar tablosu ve E/F/I/S 60 kucuk BIN uyeleri (EN/FR/IT/ES). 2591 x 4 = 10364 kaynak kayit native tablo+ordinal+anahtar ile hizalandi; eslesmeyen 0, acik bos 17. Exact UTF16LE / ASCII X tampon raw SHA, eklenen dinamik sablonlar, link/konum/geri referanslar ve kontrol belirtecleri korunur. Kaynak U8 uyeleri ve arkiv SHA manifestte; butun buyuk F/I/S gecici kopyalari kaldirildi. python araclar/source_comparison.py ve mevcut dogrula.py HATA 0. Canonical CSV/yama/XML degismedi.

31.12.2026: GCT/CEL fontları için gerçek native CI8 indeks maskeleri, kaynak palette/UV ve metrikler `varliklar/font_cells` altında. 2 GCT ve 6 CEL birebir, bağımsız HATA0; büyük E.arc kaynak kopyası tutulmadı.

## Açılıştaki yasal metin

`araclar/yasal_resim.py` `Res/Data/E/UI/Tex/load_legal.gcn.res` ve `load_legal_w.gcn.res` içindeki telif metnini Türkçe çizer (yazı tipi: Windows Franklin Gothic Demi Cond). Dolphin'de görüldü. Yükleme simgesinin yanındaki küçük "LOADING" hâlâ İngilizce.
