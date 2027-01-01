# Pikmin 2 (New Play Control!) Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Pikmin 2 |
| Title ID | `R92P01` |
| Bölge | PAL |
| WBFS klasörü | `PIKMIN2 for Wii [R92P01]` |
| Kaynak imaj | `E:\wbfs\PIKMIN2 for Wii [R92P01]\R92P01.wbfs` (2140 MiB) |
| Veri dosyası sayısı | 1228 |
| Durum | Tamamlandı — 1864/1864 hikâye mesajı + 139 ortak kayıt çevrildi; 8-bit hikâye BMG'si CP1252 yedek glifleriyle tam Türkçe; 5 dil için Riivolution yaması hazır. |
| Aday dosyalar | metin: 617, BMG: 6, BRFNT: 5 |
| Dosya listesi | [`raporlar/dosya-listeleri/R92P01.txt`](../raporlar/dosya-listeleri/R92P01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- `files/pikmin2/message/mesRes_engEU.szs` (Yaz0 + RARC) içindeki `message/pikmin2.bmg`
  8-bit CP1252 metin kodlaması kullanır: 2047 mesaj, 1864 dolu, 991 mesajda `0x1A` kaçışı.
- **Çeviri:** 1864/1864 dolu hikâye mesajı + ortak `pik12message.bmg`'de 139/139 kayıt işlendi (127 kaynak metinden farklı)
  (`ceviri/msbt/R92P01.csv`).
- **8-bit BMG Türkçe glif çözümü:** Hikâye BMG'si Unicode kodlayamadığı için CP1252'deki
  kullanılmayan semboller yedek alındı; ortak `pikmin12.brfnt` içindeki glifleri Türkçe
  harflerle değiştirildi:
  `ğ→¦`, `Ğ→¨`, `ı→¡`, `İ→¢`, `ş→£`, `Ş→¥`.
  MSBT/BMG metninde bu harfler yedek karakterlere dönüştürülür; oyunda Türkçe glif olarak görünür.
- **RARC güncellemesi:** Kaynak arşivde son üye olan yeni `pikmin2.bmg` yerinde
  değiştirilir; INF1/DAT1/MID1 ve RARC MRAM/veri boyutu 32 bayt hizalıdır.
  Her dildeki `pikmin2.bmc` değişmeden kalır.
- **Ortak metinler/font:** R92P01 oyununa ait `pik12message.bmg` her PAL dilinde
  139 kayıt içerir. `ceviri/msbt/R92P01_ortak.csv` ile kendi yerel kaynaklarından
  üretilir; önceki R9IP01 kopyalama bağımlılığı kaldırıldı. Font R92P01'in özgün
  RFNT'sinden yeniden üretilir, altı yedek CP1252 glifi Türkçeye eşlenir.
- **Riivolution yaması:** `yama/riivolution/R92P01.xml` + 5 dil × (RARC + ortak BMG + font)
  = **15 dosya, 3.121.280 bayt**.
- **Doğrulama:**
  - 5 dilde RARC açılıp `pikmin2.bmg` ham mesaj baytları beklenenle karşılaştırıldı:
    **10.235 hikâye mesajı + 695 ortak kayıt, 0 hata**.
  - Ortak fontta 12 Türkçe harf ve altı yedek CP1252 kod noktasının gerçek piksel/metrik eşitliği doğrulandı. Önceki üreticinin doku değişikliğini RFNT içine geri yazmama hatası düzeltildi; gerçek CMAP count/code-gid zinciri ve CWDH/TGLP yerleşimi korundu, 575 diğer glif eşleme/metrik/pikseli birebir.
  - XML'de 15 dosya mevcut, eksik yok.
- **Font regresyonu:** `python -B araclar/font_dogrula.py` altı aliasın görüntüsünü ve özgün Türkçe glifle eşitliğini, diğer 575 glifi ve beş dil fontunun eşitliğini bağımsız denetler. `python -B araclar/yama_uret.py --font-only` yalnız fontları üretir; CSV, BMG, RARC ve XML değişmez.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Çalışma dosyaları

- Çeviri: `ceviri/msbt/R92P01.csv` ve `ceviri/msbt/R92P01_ortak.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Bağımsız doğrulama: `python -X utf8 araclar/dogrula.py`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "PIKMIN2 for Wii [R92P01]"`

## Redaksiyon (30.12.2026)

- 2.047 kaynak hikâye kaydı tarandı; 61 metin satırı düzeltildi (305 fiziksel
  dil kopyası). İngilizce metinler, Fransızca/Almanca/İtalyanca/İspanyolca
  PAL karşılıklarıyla karşılaştırıldı. Armored Nut → Zırhlı Fındık;
  Enamel Buster → Diş Minesi Kırıcı; Air Brake → Hava Freni; Figwort →
  Sıraca Otu gibi anlam ve bağlam hataları düzeltildi.
- Üretici artık yer tutucuların sırasını ve CP1252 kodlamasını kayıpsız
  denetler; eski RARC yamasında yeni BMG'nin MRAM boyutu dışına taşması ve
  hizasız DAT1 bölümü giderildi.
- 139 gerçek ortak kayıt (5×139=695) yerel R92P01 kaynağından yeniden
  üretildi; önceki 137 kayıtlı R9IP01 kopyasında eksik/değişmiş olan 7
  kaynak metin karşılaştırılıp işlendi. Tüm MID1 ve kontrol baytları yerel
  kaynakla birebir, 127 ortak kayıt kaynak metninden farklı.
- Beş font dosyasının tamamı önceki sürümle SHA-256 aynı; 569 özgün
  donör dışı glif piksel ve metrikleri kaynakla birebir, 12 Türkçe glif ve
  6 CP1252 alias doğrulandı. Hikâye ve ortak BMG/Font/XML bağımsız denetim:
  15 dosya, 3.121.280 bayt, **HATA 0**. Tam yeniden üretimde bu 15
  dosyanın tamamı bayt düzeyinde eşleşti.
- Ayrı üretim: `--story-only`, `--common-only`, `--font-only`.
  Ses, müzik, video ve diğer medya değiştirilmedi. Dolphin/cihaz testi yapılmadı.

31.12.2026: Özgün dil karşılaştırması `ceviri/dil_karsilastirma.csv`: 2.047 pikmin2 hikâye ve 139 pikmin12 ortak kayıt (2.186), banka ayrımı + gerçek MID1 native ID + canonical EN/TR snapshot ve gerçek FR/DE/IT/ES. Beş özgün PAL locale FST kaynağının her bankta MID1 byte dizisi birebir. Hikâye EN header encoding=3, diğer PAL dilleri=1; tümü gerçek CP1252 kaynak byte roundtrip. Ortak BMG UTF16BE. Her dilde 180 inactive; active-empty EN/FR/DE/IT/ES 3/2/3/5/3. Tam raw control payload hex, kaynak header encoding/codec, DAT offset, INF nitelikleri ve state saklanır; özgün metin+kaçış+sonlandırıcı kayıpsız yeniden kurulur. NL locale yok. Ayrı unlabeled `/pikmin2/message/pik12message.bmg` 1.150 Japonca ağırlıklı gerçek UTF16BE kaynak kayıt içerir; `ceviri/dil_karsilastirma_jp_bagimsiz.csv` ayrı corpus olarak tüm native index/ID/kontrol/offset bilgileriyle saklanır. 34 hikâye ve 20 ortak ID örtüşmesi (53 tekil JP kayıt) farklı bankta olduğundan uydurma eşleme yapılmaz; canonical JP alanı boş, 54 aday `independent_ID_overlap_uncertain`. `ceviri/dil_kaynaklari.json` 11 seçmeli gerçek FST/hash/size/BMG/MID recipe, `python -X utf8 araclar/dil_karsilastirma.py --extract --export --check` iki CSV yeniden üretim + denetim. DIL HATA0, tam HATA0, 15 dosya /3.121.280 B. İki canonical CSV, tüm yama ve XML aggregate SHA aynen; kaynak oyun/medya/E: değiştirilmedi.

### Düzenlenebilir Türkçe font glifleri (31.12.2026)

- `varliklar/font/` altındaki altı `U+XXXX.pgm` P2 maskesi (30×38, gerçek I4 piksel değerleri 0..15) yalnızca yeni Türkçe glifleri barındırır. Orijinal font atlası veya medya kopyalanmadı. Maskeler düzenlenebilir; `plan.json` içinde CWDH metrikleri (sol, genişlik, ilerleme), Unicode GID, CP1252 yedek GID ve atlas ROI bilgileri bulunur. Kaynak ve ilk maske/yama SHA-256 değerleri köken denetimi içindir; kaynak SHA sabitlenir, ilk maske hash'i ise tasarım değişikliğini engellemez.
- `python -X utf8 araclar/yama_uret.py --font-only` maskeleri ve metrikleri tüketir, altı Unicode glif ve altı CP1252 yedeğini aynı piksel/metrikle beş dil fontuna uygular. `araclar/font_dogrula.py` ile tam `araclar/dogrula.py` bağımsız native RFNT okumasında bu maskeleri, kaynak eşlemelerini, 569 donör dışı glifi ve atlasın 12 hedef ROI dışındaki her nibble'ı doğrular.
- Mevcut altı maskenin yeniden üretimi beş mevcut fontla bayt düzeyinde aynı (SHA-256 `aaf365384acdbdb04eed05e997ff42139698562289cc81a1f9b227501e03ebcf`). 15 FST/3.121.280 B ve XML, canonical çeviri ve dil karşılaştırma dosyaları değiştirilmedi; HATA 0.

## Satır satır redaksiyon (01.01.2027)

- Hikâye canonical CSV, bir tabanlı 1–471 (pikmin2_0–pikmin2_470) EN/TR incelendi; düzeltme adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 8 kayıt (40 fiziksel PAL mesajı) düzeltildi; su mayını, çiçek soğanı, geminin nesneye dokunma isteksizliği ve birkaç anlatım hatası giderildi. 567. kayıt çiçek soğanı bağlamı için ayrıca okundu. Kaynak EN, diğer diller, kontrol dizileri ve satır adetleri aynen; ortak CSV, fontlar, JP bağımsız kaynağı ve XML değişmedi.
- Yalnız beş hikâye arşivi yeniden üretildi: 15 hedef / 3.121.460 B; BMC ve native MID/DAT/MRAM hizası aynen. Bağımsız HATA 0 ve DIL HATA 0 (2.186 ID × 5 PAL, 1.150 ayrı JP kaydı); font 12/12 ve altı CP1252 aliası doğrulandı. Cihaz testi yapılmadı. Bir sonraki kapsam 472–2.047 hikâye kayıtları ve 139 ortak kayıt.
