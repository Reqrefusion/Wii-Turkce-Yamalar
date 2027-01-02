# Medal of Honor Heroes 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Medal of Honor Heroes 2 |
| Title ID | `RMVE69` |
| Bölge | USA |
| WBFS klasörü | `MOH5 [RMVE69]` |
| Durum | Tamamlandı — 19 `strings.viv` XML metninde 1487/1499 dize çevrildi; Türkçe harfler fontlara yerinde çizildi; açılış ekranı Dolphin'de doğrulandı. |
<!-- OTOMATİK:SON -->

- **Metin:** `DATA/files/data/*/*/strings.viv` (19 dosya) → `Lpstringtable.xml` (UTF-16LE, XML `0x1c` offsetinde):
  - Toplam 1499 `<english value="...">` kaydı; 1487'si çevrildi.
  - VIV başlığının ilk `0x1c` baytı korunarak XML yeniden yazıldı.
- **Font:** EA `FntG` fontları; 8 ayrı `.gfn` dosyası ile `level_a.str`, `realfont.viv`, `realftFE.viv` içine gömülü kopyalar.
  - Oyun 255'e kadar olan harfleri kayıt sırasından bulur; büyütülmüş atlasa eklenen glifler ekranda boş çıkar. Bu yüzden harfler kullanılmayan aksanlı yuvalara çizilir (`Ğ ğ İ ı Ş ş` → `Ã ã Ì ì Ò ò`) ve metinler üretim sırasında bu yuvalara çevrilir (`araclar/gfn_yerinde.py`).
  - Dosya boyları değişmez; gömülü fontlar 4 bayta hizalı Riivolution parça yamalarıyla değiştirilir (`yama/riivolution/RMVE69/font/`).
  - `comicFnt` yuvaları içermediği için Türkçe harf göstermez.
- **Yama:** `yama/riivolution/RMVE69.xml`: 34 tam dosya (8 font, 19 `strings.viv`, 7 LOCL) ve gömülü font parçaları.
- **Üretim:** `python -X utf8 araclar/yama_uret.py`, ardından `python -X utf8 araclar/dogrula.py`.
- **Test (02.01.2027, Dolphin):** açılış ekranında Türkçe harfler doğru görünüyor. Bölüm içi yazılar henüz oynanarak denenmedi. Bileklik kayışı ve Nunchuk ekranları da Türkçe (`araclar/kayis_ciz.py`). Yükleme ekranındaki resim `araclar/yukleme_resmi.py` ile "YÜKLENİYOR" yapıldı (yazı tipi Jost, OFL); ekranda henüz denenmedi. `yama_uret.py` XML satırlarını yeniden yazarsa bu araç tekrar çalıştırılmalı.

31.12.2026: Yapısal kaynak onarımı. RMVE69 gerçek `E:/wbfs/MOH5 [RMVE69]/RMVE69.wbfs` FST üzerinden 27 hedef seçmeli çıkarıldı; 8 GFN ve 19 VIV, önceki yanlış kodlanmış RM2E69 kaynak eşleriyle birebir olsa da üretici artık doğru RMVE69 kullanır ve recursive silme yoktur. Sekiz özgün GFN 12 bayt kayıt; eski yama başlık kayıt sayısını güncellememiş, ek glifler beyan edilen tablonun dışında kalmış, 5 kerning bölümünü, ikili atlas geometri/boyut/UV alanlarını ve 192 B palet/kuyruğu bozmuştu. Yeni yerel `gfn_native.py` özgün sıralı kayıtların tümünü, 364 sequential kerning çifti ve 192 B atlas kuyruğunu aynen korur; 7 fonta 6 glif, ASCII comicFnt fontuna eksik 12 Türkçe glif (54 toplam) ekler. Bütün 8 fontta 12/12 gerçek beyan edilen, dolu Türkçe glif. `varliklar/gfn/<font>/strip.png` düzenlenebilir indeksli I4 0..15 çalışma şeridi, `plan.json` glif koordinatları, ölçüler, advance/bearing ve kaynak SHA kanıtını taşır; üretici mevcut girdileri ezmez. 8 font native çıktı 96 Türkçe glif görsel incelendi. `ceviri/viv_guard.json` 27 kaynak SHA, 19 eski Türkçe payload SHA ve boyutu saklar; mevcut `strings.csv` metinleri değiştirilmedi, 19 yeniden üretilen payload birebir, yalnız 13 eski 24-bit VIV boyut alanı düzeltildi. Bağımsız `dogrula.py` özgün font byte, kayıt/kerning/palet, editable strip, yerel 12B metadata, VIV kaynak boyut ve XML yapısı, payload SHA ve gerçek FST yollarını doğrular. E: kaynağı, oyun metni ve medya değiştirilmedi; cihaz/Dolphin testi yapılmadı.

31.12.2026: Ek native LOC çevirisi. Gerçek RMVE69 FST içindeki `data/SaveGame/{SaveGame,sg_misc}.loc` ve `data/Shared/Movies/LOC/{husIntro,mgIntro,nepIntro,varIntro,varOutro}.loc` olmak üzere yedi küçük kaynak seçmeli çıkarıldı. `ceviri/loc_tr.csv` 229 fiziksel yerel kayıt: 48 kayıt/menü bildirimi, 2 profil/veri etiketi ve 72 konuşma/anlatı satırı Türkçeleştirildi; 90 boş altyazı zamanlama kaydı ile 17 özgün teknik/başlık/credit veya kapsam dışı satır aynen korundu. RMVE69 diskinin içinde bulunan Vanguard oyun adı değiştirilmedi. `loc_native.py` LOCH+LOCI metadata/ID dizisini, LOCL UTF-16LE gerçek offset/NUL/çift NUL/padding biçimini ve %n, gerçek satır sonu, literal \n sırasını korur; tüm özgün kaynaklar byte-exact roundtrip ile doğrulanır. `loc_guard.json` yedi kaynak ve önceki 27 yama SHA-256 değerini saklar. `yama_uret.py` 34 FST hedefini yeniden üretir; bağımsız `dogrula.py` farklı native ayrıştırıcıyla kaynak/CSV/yama eşitliğini, sekiz GFN fontun ortak glif desteğini, gerçek FST/XML eşlemesini ve eski 27 payload hashini denetler. Sonuç HATA 0, 508.402 B, 34 FST. Ses/müzik/video verisi değişmedi; cihaz/Dolphin testi yapılmadı.

31.12.2026: Kaynak VIV XML arşivi: `ceviri/kaynak_diller/viv_english.csv` 19 gerçek FST bankasındaki 1.499 fiziksel İngilizce kaydın banka+ordinal+localstring kimliğini, ayrıştırılmış EN değerini ve orijinal XML ad/değer lexical biçimini saklar; altı banka özgün olarak boştur. Bu 19 kaynak yalnız `english` düğümleri içerir, başka dil uydurulmadı. `viv_manifest.json` orijinal 28 B VIV metadata, BOM/XML prefix/suffix ve kaynak SHA-256 değerleriyle 19 kaynak dosyanın byte-exact yeniden kurulmasını sağlar. `python araclar/viv_kaynak.py` kaynak/CSV/XML yerel kimliklerini ve 39 mevcut canonical/yama/XML SHA değerini doğrular (HATA 0); `--export` yalnız kaynak arşivini yeniden üretir. Yeni LOC CSV ve mevcut 34 yama hedefi değişmedi; `dogrula.py` ayrıca HATA 0.
