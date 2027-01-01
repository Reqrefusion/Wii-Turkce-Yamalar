# Just Dance 2019 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Just Dance 2019 |
| Title ID | `S5EP41` |
| Bölge | PAL |
| WBFS klasörü | `Just Dance 2019 [S5EP41]` |
| Kaynak imaj | `E:\wbfs\Just Dance 2019 [S5EP41]\S5EP41.wbfs` (4246 MiB) |
| Veri dosyası sayısı | 80 |
| Durum | Tamamlandı — `bundlelogic_wii.ipk` içindeki `localisation.itf_language_english.loc8` (6766 dize) Türkçe; TFN fontları Türkçe glifleri zaten içeriyor; 1 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 9, metin (txt/xml/json/ini): 3, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/S5EP41.txt`](../raporlar/dosya-listeleri/S5EP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/S5EP41.xml` ve `riivolution/S5EP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/bundlelogic_wii.ipk` içindeki `enginedata/localisation/localisation.itf_language_english.loc8` (321409 bayt): başlık `u32 1, u32 0, u32 6766` + 6766 × `(u32 id, u32 uzunluk, UTF-8 dize)` + 104 baytlık kuyruk. `ceviri/localisation.csv` (ID, EN, TR) ile 6766 dize Türkçe'ye çevrildi; `[C:...]`, `[var:...]`, `[icon:...]`, `[S:...]`, `{...}`, `%s/%d` belirteçleri `qxzNzxq` yer tutucularıyla korundu, belirteç imzası uyuşmayan 22 satır İngilizce bırakıldı. `½` çevirilerindeki `⁄` → `/`; Çince iki sistem metni Türkçe karşılıklarıyla değiştirildi. loc8 321409 → 358846 bayt.
- **IPK:** `bundlelogic_wii.ipk` (2695 girdi, tümü ham) yalnızca loc8 girdisi değiştirilerek yeniden paketlendi; 6823044 → 6860481 bayt; diğer 2694 girdi bayt bayt aynı.
- **Font:** `ui_font_regular.tfn.ckd` / `fat.tfn.ckd` (bundlelogic) ve `ui_font_regular_0.tga.ckd` / `fat_0/1.tga.ckd` (bundle_wii) değiştirilmedi. TFN glif tablosu 322 kayıt içerir ve Türkçe kodları (U+011E/011F, U+0130/0131, U+015E/015F) ile Latin-1/genişletilmiş glifleri zaten kapsar; TR metinlerdeki tüm karakterlerin TFN'de karşılığı olduğu doğrulandı (boşluk hariç 114 farklı karakter, eksik 0). TFN kayıt biçimi: 0xEC'den 44 baytlık kayıtlar, [2] Unicode kod, [3..6] x/y/w/h (20.12 sabit); atlas `APMC` = Wii TPL CMPR 0x0E, 512×128 renk + 512×128 alfa düzlemi.
- **Yama:** `yama/riivolution/S5EP41.xml` + `files/bundlelogic_wii.ipk` = **1 dosya** (~6,54 MiB). `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Doğrulama:** `araclar/dogrula.py` — IPK 2695 girdi/1 değişen, değişmeyen 2694 girdi bayt bayt aynı, loc8 6766 dize CSV EN/TR ile birebir, kuyruk korunmuş, token imzaları eşit, TFN kapsaması tam, XML 1 dosya; **0 hata**.
- Cihaz/Dolphin üzerinde test edilmedi.

- 27.12.2026 redaksiyon: 6766/6766 kayıt tek tek, 3088 çeviri-düzeltme işlemi (öncelikli eksik ve kontrol kodlu kayıtlar dahil). 2694/2695 IPK girdi aynı, 116 TFN karakteri kapsanıyor. Üretici ve bağımsız doğrulayıcı 3 regresyon testi, HATA 0. Gerçek disc /bundlelogic_wii.ipk, external değişmedi; cihaz testi yapılmadı.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek yerel LOC8 ID'lerini 11 özgün dil bankasında (EN, FR, DE, IT, ES, NL, DA, NO, SV, FI, PTBR) eşler. EN kaynak bundlelogic_wii.ipk içinde; diğer 10 dil ve ayrı DEV_REFERENCE kaynak bankası bundle_wii.ipk içindedir. DEV_REFERENCE dil değildir, yardımcı referans olarak ayrı açık sütun/kayıt türünde tutulur. 6.766 native ID, 74.426 gerçek dil kaydı ve 6.766 yardımcı referans kaydı, toplam 81.192 fiziksel kaynak; 12 LOC8 üyesinin her biri aynı native ID'lerle ve 104 byte özgün kuyruğuyla saklanır. Diğer diller (ör. JP, KO, RU, PT ayrı Avrupa bankası) gerçek kaynak dizininde yoktur.

`ceviri/dil_karsilastirma_fiziksel.csv` özgün ID/UTF-8 metin, kayıt/metin offseti, byte uzunluğu, kaynak kontrol etiketlerinin byte konumu ve SHA-256 değerini, `ceviri/dil_kaynaklari.json` özgün IPK yolu, üye mutlak offseti, LOC8 başlık/kuyruk hex'i ve bütün üye SHA-256 değerlerini saklar. Yalnız isimli LOC8 üyeleri okunur, her bankanın tüm baytları geri kurulup doğrulanır. Şarkı/ad/sanatçı/jenerik metni ve eski canonical EN/TR/patch/XML değiştirilmedi; ses/müzik/video dosyaları işlenmedi.

Yeniden kaynak alımı için oyun-yerel betiğin --extract seçeneği yalnız bundlelogic_wii.ipk ve bundle_wii.ipk dosyalarını seçmeli WIT ile geçici dizine çıkarır. `python -X utf8 -B araclar/dil_karsilastirma.py` tabloları üretir, `--check` mevcut kaynakla salt okunur doğrulama yapar.

31.12.2026: doğal Türkçe kapsamalı ve değiştirilmemiş iki native TFN fontun tüm 44 bayt kayıtları, IPK kaynak offset ve SHA, header/tail `varliklar/tfn_source` altında saklandı; tfn_source.py kayıpsız doğrulaması HATA0. Yapay font maskesi üretilmedi.
