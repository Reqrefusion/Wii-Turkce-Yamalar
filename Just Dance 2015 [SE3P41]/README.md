# Just Dance 2015 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Just Dance 2015 |
| Title ID | `SE3P41` |
| Bölge | PAL |
| WBFS klasörü | `Just Dance 2015 [SE3P41]` |
| Kaynak imaj | `E:\wbfs\Just Dance 2015 [SE3P41]\SE3P41.wbfs` (3466 MiB) |
| Veri dosyası sayısı | 78 |
| Durum | Tamamlandı — `Bundle_WII.ipk` içindeki `localisation.itf_language_english.loc8` (5493 dize) Türkçe; `ui_font_regular.tfn.ckd` / `ui_font_fat.tfn.ckd` fontları Türkçe glifleri zaten içeriyor; 1 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 9, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SE3P41.txt`](../raporlar/dosya-listeleri/SE3P41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SE3P41.xml` ve `riivolution/SE3P41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/Bundle_WII.ipk` içindeki `enginedata/localisation/localisation.itf_language_english.loc8` (238533 bayt): başlık `u32 1, u32 0, u32 5493` + 5493 × `(u32 id, u32 uzunluk, UTF-8)` + 84 baytlık kuyruk. `ceviri/localisation.csv` (ID, EN, TR) ile 5493 kaynak kayıt, 4541 İngilizceden farklı kayıt; `[var:...]`, `[C:...]`, `[c:...]`, `[icon:...]`, `{...}`, `%s/%d` belirteçleri korundu; belirteç imzası uyuşmayan 7 satır İngilizce bırakıldı; `⁄` → `/`. loc8 238533 → 262485 bayt. İngilizce/Almanca/İtalyanca/İspanyolca karşılaştırmalı 17 olağan menü ve sistem metni düzeltildi. Önceki yamanın diğer 5476 yerelleştirme kaydı tek tek hash karşılaştırmasıyla aynen korundu; yalnız bu 17 UI kimliği değişti.
- **IPK:** `Bundle_WII.ipk` (3398 girdi; 213'ü sıkıştırılmış) yalnızca English loc8 girdisi değiştirilerek yeniden paketlendi; diğer 3397 girdinin ham/sıkıştırılmış baytları aynen korundu. 50655566 → 50679518 bayt. Diğer 3397 girdi (şarkı/sanatçı metadata, ses, müzik, video ve koreografi dahil bütün diğer IPK üyeleri) özgün ham verileriyle aynı.
- **Font:** `BundleLogic_WII.ipk` içindeki `ui_font_regular.tfn.ckd` (322 glif kaydı) ve `ui_font_fat.tfn.ckd` (378 kayıt) Türkçe kodlarını (`U+011E/011F, U+0130/0131, U+015E/015F`) zaten içerir; TR metinlerdeki 111 farklı karakterin tamamı iki fontta da mevcut (eksik 0). Font dosyaları değiştirilmedi.
- **Yama:** `yama/riivolution/SE3P41.xml` + `files/Bundle_WII.ipk` = **1 dosya** (~48,33 MiB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — IPK 3398 girdi/1 değişen, değişmeyen 3397 girdi bayt bayt aynı, loc8 5493 dize CSV EN/TR ile birebir, kuyruk korunmuş, iki TFN kapsaması doğrudan özgün BundleLogic_WII.ipk içindeki native font üyelerinden kontrol edildi; IPK başlık ve diğer girdi metadata alanları aynı; XML 1 dosya; **0 hata**.
- Cihaz/Dolphin üzerinde test edilmedi.

### Özgün dil arşivi
11 gerçek isimli dil + bağımsız DEV_REFERENCE yardımcı banka, 5493 native ID / 65916 fiziksel kayıt. Yalnız yerelleştirme üyelerinden özgün UTF-8, native ID/ofset/yer tutucular ve başlık/kuyruk SHA bilgileri alındı; tüm LOC8 baytları yeniden oluşturulur. `python -B araclar/dil_karsilastirma.py --check` ve `python -B araclar/dogrula.py`: HATA 0. Türkçe CSV, mevcut yama, şarkı/ses/video ve diğer üyeler değişmedi.

31.12.2026: doğal Türkçe kapsamalı ve değiştirilmemiş iki native TFN fontun tüm 44 bayt kayıtları, IPK kaynak offset ve SHA, header/tail `varliklar/tfn_source` altında saklandı; tfn_source.py kayıpsız doğrulaması HATA0. Yapay font maskesi üretilmedi.
