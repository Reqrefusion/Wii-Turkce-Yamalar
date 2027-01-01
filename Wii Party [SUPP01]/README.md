# Wii Party Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Wii Party |
| Title ID | `SUPP01` |
| Bölge | PAL |
| WBFS klasörü | `Wii Party [SUPP01]` |
| Kaynak imaj | `E:\wbfs\Wii Party [SUPP01]\SUPP01.wbfs` (1224 MiB) |
| Veri dosyası sayısı | 7056 |
| Durum | Tamamlandı — `locale/en_EU/mess.bin` (4390 kayıt / 3449 benzersiz metin) Türkçe; `system/window/text_box.arc.lz` içindeki `wbf1.brfnt` fontuna 6 Türkçe glif eklendi; 2 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | Yaz0 arşivi (.szs/.lz): 6132, U8 arşivi (.arc): 11, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SUPP01.txt`](../raporlar/dosya-listeleri/SUPP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SUPP01.xml` ve `riivolution/SUPP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/locale/en_EU/mess.bin` (361632 bayt): `XMSG` + u32 sürüm + u32 4390 kayıt; her kayıt 16 bayt: (ASCII ad ptr, UTF-16BE metin ptr, ASCII anahtar ptr, blob ptr). ASCII havuzu 0x1126c–0x1c430, UTF-16BE metin havuzu 0x1c430–0x58050, blob havuzu 0x58050–son. 4390 kayıt 3449 benzersiz metne işaret eder. `ceviri/mess.csv` (ID, EN, TR): 3449 özgün kaynak metin işaretçisi, 3185 İngilizceden farklı metin ve 3897 fiziksel kayıt farkı; İngilizce metinlerde belirteç imzası uyuşmayan 8 satır İngilizce bırakıldı; `[r:...]`/`[/r]` ruby işaretli 266 Japonca metin ruby temizlenip Japonca'dan çevrildi. Yalnız metin havuzu (244768 → 245878 bayt) ve metin işaretçileri yenilendi; ASCII havuzu, blob havuzu ve kayıt adları değişmedi; mess.bin 361632 → 362742 bayt. 13 olağan UI metni, İngilizce ve kaynak Fransızca/Almanca/İtalyanca bağlamı karşılaştırılarak düzeltildi. Diskteki beş diğer dil dosyasının (du/fr/ge/it/sp_EU) tamamında 4390 kayıt adı-anahtar çifti aynı; bunlar karşılaştırma için kullanıldı, yama yalnızca İngilizce `en_EU` dosyasını değiştirir.
- **Font:** `files/system/window/text_box.arc.lz` (LZ11; açılmış U8 arşivi 1388536 bayt, dosyalar `text_box.brlyt` + `wbf1.brfnt`). `wbf1.brfnt` RFNT: TGLP I4 (fmt 0), 32×39 hücre, sayfa başına 3×31=93 hücre, 21 sayfa, doku 0x60'tan 0x150060'a; `brfnt_tr.font_isle` ile kullanılmayan 6 glif yuvasına (gid 286–291) `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi, CWDH metrikleri ve CMAP method2 tarama kayıtları (U+011E/011F, U+0130/0131, U+015E/015F) güncellendi. Font boyutu 1387960 bayt (aynı); TR metinlerdeki 101 farklı karakterin tamamı font kapsamında (eksik 0). Arşiv LZ11 ile yeniden sıkıştırıldı: 401563 → 437073 bayt; önceki yama font paketi bayt düzeyinde aynı.
- **Yama:** `yama/riivolution/SUPP01.xml` + `files/locale/en_EU/mess.bin` + `files/system/window/text_box.arc.lz` = **2 dosya** (2 FST hedefi, XML hariç 799.815 bayt). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — mess.bin 4390 kayıt/3449 metin CSV EN/TR ile birebir, ASCII ve blob havuzları bayt bayt aynı, metin havuzu kesintisiz, ASCII/name-key ve metin alias eşlemeleri korunmuş, 2266 ruby dışı kontrol belirteci fiziksel kayıt bazında doğrulandı; font 6 Türkçe glif + tüm TR karakterleri kapsıyor, 110 özgün korunan glifin metrik ve ham piksel eşitliği denetlendi, arc başlığı/brlyt aynı, LZ11 açılıyor; XML 2 dosya — **0 hata**. `python -X utf8 -B araclar/dogrula.py` ve `python -X utf8 -B -m unittest discover -s araclar -p test_yama_uret.py` (1 test OK).
- Cihaz/Dolphin üzerinde test edilmedi.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` 4390 fiziksel XMSG kaydını, benzersiz ASCII ad/anahtar çifti ve aynı fiziksel indis ile altı PAL dilinde (EN, FR, DE=ge_EU, IT, ES=sp_EU, NL=du_EU) eşler. Japonca bağımsız locale yoktur; EN içindeki özgün Japonca/ruby metinler aynen kalır. EN'nin 3449 metin işaretçisinin alias kümeleri diğer dillerde farklıdır (FR 3443, DE 3472, IT 3519, ES 3601, NL 3515); bu yüzden her dilin kendi mutlak işaretçisi ve alias indisi korunur. UTF-16BE kaynak metin, sonlandırıcı dahil bayt uzunluğu, kontrol/ruby baytları ve konumları, blob ofsetleri belgelenir. Almanca/İspanyolca havuz sonundaki özgün 2424 baytları da kaynak manifestinde korunur. 26.340 fiziksel özgün kayıt, kayıpsız yerel karşılaştırma; mevcut `mess.csv` ve iki yama dosyası/XML değiştirilmemiştir.

`python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız seçmeli 6 özgün mess.bin dosyasını diskten okur; çalışma tablosu ve SHA-256 kaynak manifestini üretir/doğrular. `--check` aynı yerel kaynakla salt okunur denetim yapar.

31.12.2026: varliklar/font/ mevcut 6 native RFNT I4 glifinin 32×39 düzenlenebilir PGM maskelerini, kaynak LZ11/U8/RFNT SHA, GID/ROI/CWDH, donor ve önceki alias/scan eşleme planını saklar. Üretici maskeleri varsayılan kullanır; 437.073 B sıkıştırılmış U8 eski byte-exact. Native 11 blok/8 CMAP döngüsüz sıfır son, hedef dışı tüm nibble ve metrik denetimi, 2 FST HATA 0, DIL HATA0 ve test OK. Kaynak/yama/çeviri/medya değişmedi.

31.12.2026: EN/FR/DE/IT/ES/NL gerçek XMSG kaynakları ile 54 özgün mini oyun, kontrol ve menü metni manuel düzeltildi (58 fiziksel kayıt). Örneğin robot parçaları aynı renk, uçan meyve yalnız belirtilen tür, bahçe yönergelerinde Key=Açıklamalar/ok ve portal açıklamaları, Roll=Zar At, doğru yanıtın puanı her tur bir artar. Önceki satır sonu sayıları, kontrol kodu sıraları, kaynak alanları ve alias indeksleri korunmuştur. Karşılaştırma tablosunda yalnız ilgili TR alanları değişti; tüm özgün altı kaynak SHA ve 4390 kayıt yeniden kontrol edildi. Yalnız mess.bin değişti; RFNT arşivi ve XML birebir. Tam bağımsız HATA 0, DIL HATA0; 800,210 B (XML dahil). Cihaz testi yapılmadı.
