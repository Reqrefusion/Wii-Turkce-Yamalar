# Just Dance 2020 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Just Dance 2020 |
| Title ID | `S2UP41` |
| Bölge | PAL |
| WBFS klasörü | `Just Dance 2020 [S2UP41]` |
| Kaynak imaj | `E:\wbfs\Just Dance 2020 [S2UP41]\S2UP41.wbfs` (4200 MiB) |
| Veri dosyası sayısı | 81 |
| Durum | Tamamlandı — `bundle_wii.ipk` içindeki `localisation.itf_language_english.loc8` (7762 dize) Türkçe; ui_font_regular TFN fontu Türkçe glifleri zaten içeriyor; 1 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 9, metin (txt/xml/json/ini): 4, CSV tablo: 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/S2UP41.txt`](../raporlar/dosya-listeleri/S2UP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/S2UP41.xml` ve `riivolution/S2UP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/bundle_wii.ipk` içindeki `enginedata/localisation/localisation.itf_language_english.loc8` (372646 bayt): başlık `u32 1, u32 0, u32 7762` + 7762 × `(u32 id, u32 uzunluk, UTF-8)` + 104 baytlık kuyruk. `ceviri/localisation.csv` (ID, EN, TR) ile 7762 kaynak kayıt işlendi (7460 kaynak-farklı); belirteç imzası uyuşmayan 22 satır İngilizce bırakıldı, `⁄` → `/` yapıldı. loc8 372646 → 418939 bayt.
- **IPK:** `bundle_wii.ipk` (3601 girdi; bazıları zlib/lzma sıkıştırmalı) yalnızca English loc8 girdisi değiştirilerek yeniden paketlendi; diğer 3600 girdinin ham/sıkıştırılmış baytları aynen korundu. 63658411 → 63704704 bayt.
- **Font:** `ui_font_regular.tfn.ckd` (bundlelogic) 322 glif kaydı içerir ve Türkçe kodları (U+011E/011F, U+0130/0131, U+015E/015F) zaten kapsar; TR metinlerdeki 114 farklı karakterin tamamı mevcut (eksik 0). Font dosyaları değiştirilmedi.
- **Yama:** `yama/riivolution/S2UP41.xml` + `files/bundle_wii.ipk` = **1 dosya** (~60,75 MiB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — IPK 3601 girdi/1 değişen, değişmeyen 3600 girdi bayt bayt aynı, loc8 7762 dize CSV EN/TR ile birebir, kuyruk korunmuş, TFN kapsaması tam, XML 1 dosya; **0 hata**.
- Cihaz/Dolphin üzerinde test edilmedi.

- Redaksiyon: 10 native locale bankasında aynı kalan 38 özel ad/marka (sanatçı adı dahil) özgün İngilizce kaynağa geri alındı; 25 normal UI etiketi/bildirimi düzeltildi. Önceki IPK hedefindeki kalan 7699 loc8 kaydı bayt bayt aynıdır. 3600 diğer IPK girdisi, tüm songdesc/credits aktörleri, müzik/ses/lyrics/video/dans verisi ve diğer locale bankaları kaynak baytlarıyla aynıdır; şarkı sözleri veya koreografi işlenmedi. Kaynaktan gelen BundleLogic TFN regular 322, fat 443 glif; ikisi de 12 Türkçe harfi kapsar. Regular çevirideki tüm 114 karakteri içerir, fat fontta kaynaktan gelen dört özgün simge (•, ‰, √, ≈) eksiktir ve yeni karakter eklenmedi. Statik HATA 0, cihaz testi yok.

### Özgün dil arşivi
11 gerçek isimli dil + bağımsız DEV_REFERENCE yardımcı banka, 7762 native ID / 93144 fiziksel kayıt. Yalnız yerelleştirme üyelerinden özgün UTF-8, native ID/ofset/yer tutucular ve başlık/kuyruk SHA bilgileri alındı; tüm LOC8 baytları yeniden oluşturulur. `python -B araclar/dil_karsilastirma.py --check` ve `python -B araclar/dogrula.py`: HATA 0. Türkçe CSV, mevcut yama, şarkı/ses/video ve diğer üyeler değişmedi.

31.12.2026: doğal Türkçe kapsamalı ve değiştirilmemiş iki native TFN fontun tüm 44 bayt kayıtları, IPK kaynak offset ve SHA, header/tail `varliklar/tfn_source` altında saklandı; tfn_source.py kayıpsız doğrulaması HATA0. Yapay font maskesi üretilmedi.
