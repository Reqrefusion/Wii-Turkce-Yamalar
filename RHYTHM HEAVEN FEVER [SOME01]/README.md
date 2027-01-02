# Rhythm Heaven Fever Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Rhythm Heaven Fever |
| Title ID | `SOME01` |
| Bölge | USA |
| WBFS klasörü | `RHYTHM HEAVEN FEVER [SOME01]` |
| Kaynak imaj | `E:\wbfs\RHYTHM HEAVEN FEVER [SOME01]\SOME01.wbfs` (630 MiB) |
| Veri dosyası sayısı | 521 |
| Durum | Tamamlandı — 1756/1756 dolu BMG mesajı çevrildi, 3 BRFNT fonta Türkçe glifler eklendi, Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | CSV: 5, metin: 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/SOME01.txt`](../raporlar/dosya-listeleri/SOME01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Mesaj arşivi: `files/EN/content2/message/riq_E.szs` — Yaz0 + U8; içinde 5 BMG:
  `riq_bonus_E` (292), `riq_cafe_E` (38), `riq_comment_E` (404), `riq_E` (947), `riq_title_E` (136).
- **Çeviri:** 1817 mesajın **1756/1756 dolu olanı** çevrildi (`ceviri/msbt/SOME01.csv`;
  kalan 61 mesaj zaten boş).
  - BMG `0x1A` kaçış dizileri `[[n]]` yer tutucularıyla korundu; içerikleri birebir aynı.
  - Satır sonları cümle çevirisinden sonra aynı satır sayısına dengeli sarıldı; 0 fark.
  - Çeviri makine destekli üretildi; isim/terim gözden geçirmesi önerilir.
- **Fontlar:** 3 ayrı layout arşivindeki BRFNT yazı tiplerine `ğ, Ğ, ı, İ, ş, Ş` eklendi:
  - `layout_common.szs` → `RiqLyrics_IA4_32_SuraProB_WiiBF.brfnt`
  - `layout_grading2P.szs` → `Riq_IA4_32_RodinNTLGUB.brfnt`
  - `layout_receive.szs` → `Riq_ST_I4_45_NewCinemaA.brfnt`
  - Fontlar U8 ağacı bozulmadan arşiv sonuna eklenip düğüm offset/boyutları güncellendi.
- **Riivolution yaması:** `yama/riivolution/SOME01.xml` + 4 Yaz0+SZS arşivi = **5 dosya, ~14,66 MB**.
- **Doğrulama:**
  - 5 BMG'de **1817 mesaj** ve tüm `0x1A` kaçış dizileri kaynakla karşılaştırıldı: **0 hata**.
  - 3 fontta da altı Türkçe glifin varlığı doğrulandı; layout düğüm sayıları korundu
    (45 / 31 / 6).
  - XML'de eksik dosya yok; yollar `/files/...`.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

```
SD:/riivolution/SOME01.xml
SD:/riivolution/SOME01/files/EN/content2/message/riq_E.szs
SD:/riivolution/SOME01/files/EN/content2/layout/layout_common.szs
SD:/riivolution/SOME01/files/EN/content2/layout/layout_grading2P.szs
SD:/riivolution/SOME01/files/EN/content2/layout/layout_receive.szs
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `SOME01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Rhythm Heaven Fever Türkçe Yama` → `Türkçe yama: Açık`.

## Çalışma dosyaları

- Çeviri: `ceviri/msbt/SOME01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "RHYTHM HEAVEN FEVER [SOME01]"`

## Sıradaki adımlar

1. Dolphin/gerçek cihazda menü, kafe, yorum ve oyun içi metinleri kontrol et.
2. Ekran görüntülerini `raporlar/` altına ekle.

## Font regresyonu (2026-12-27)

- Üç metin fontu, bozuk eski CMAP yerine özgün kaynaktan tüm 12 Türkçe glifle yeniden üretildi. Kullanılan özgün glifler, metrikler ve diğer U8 üyeleri korunur.
- `python araclar/yama_uret.py --font-only` yalnızca font arşivlerini üretir; mevcut mesaj yaması silinmez. Bağımsız `python araclar/dogrula.py` denetimi eklendi.

## Sistem menüsü redaksiyonu ve native arşiv onarımı

- `riq_E` içindeki 17 sıradan menü/kayıt/Mii/kumanda bildirimi düzeltildi. Önceki yamanın diğer 1800 mesajının ham UTF-16 ve kaçış dizileri aynen korunur. Bu batch şarkı başlığı, söz, ritim ipucu veya müzik/ses/video verisi düzenlemez; önceki çevirilerin tümü için yeni kaynak eşitliği iddiası yoktur.
- Kaynak beş BMG bölümünde DAT1 ve MID1 32 bayt hizalıdır. Eski çıktıda DAT1 hizası kaybolmuş ve U8 başlık boyutuna kök ofseti de eklenmişti; üretici her iki native hatayı düzeltti. Bağımsız denetim 1817 kayıt, 1676 kaynak-farklı mesaj, 697 kaynak kaçış dizisi, INF1 ofset dışı metadata ve MID1 tam bayt eşitliği doğrular.
- `python -X utf8 -B araclar/yama_uret.py --message-only` yalnız mesaj arşivini üretir; üç mevcut font arşivi olduğu gibi kalır. 4 FST hedefi 15.381.317 bayt, mesaj arşivi 221.128 bayt. `python -X utf8 -B araclar/dogrula.py`: HATA 0, cihaz testi yok.

## Gercek native kaynak dil arsivi

SOME01 USA FST 349 dosya (348 EN + opening.bnr); tek ana oyun mesaj bankasi riq_E.szs, 5 EN BMG ve 1817 MID1/ordinal kaydi, 697 birebir 0x1A kacis. Gercek ikinci ana dil yok. varliklar/source_comparison/ exact UTF16BE kaynak/INF1 metadata/MID1/offset/SHA ve raw marker hex; canonical kaynak EN eslesmesi 1817, ana unaligned 0. HOME Button 2/3 kaynak SDK tablolarinda 167 fiziksel yardimci cok dilli alan ayri source-only, ana oyun karsiligi degil; 8. index EN kopyasi, bolge adi uydurulmadi. python araclar/source_comparison.py ve mevcut dogrula.py HATA 0. Canonical/yama degismedi, orijinal medyalar kopyalanmadi.

31.12.2026: gerçek layout RFNT glifleri `varliklar/layout_fonts` altına native yoğunluk/alfa PNG, kaynak arşiv ve font SHA, donor/metric/ROI planlarıyla kaydedildi. Varsayılan üretim maskeleri işler; 3 font SZS ve tam 4 FST HATA0.

## 01.01.2027 — kaynak dil redaksiyonu (ilk bölüm)

- Canonical CSV sırası 734–1233 (0 tabanlı, riq_E_0–499): 500 ayrı kayıt tek tek incelendi. 17 gömülü Japonca metin dahil gerçek ana kaynak banka kullanıldı; ikinci ana dil bankası mevcut olmadığı için yardımcı HOME dilleriyle yapay eşleşme yapılmadı.
- 40 sıradan oyun diyaloğu/arayüz açıklaması (40 fiziksel BMG kaydı) anlam, doğal Türkçe, anlatım tutarlılığı ve mevcut üç BRFNT yazı tipinin satır genişliği sınırını aşmadan düzeltildi. Kontrol, satır sonu ve kaynak metinleri aynen korundu; şarkı, söz, ritim ipucu veya ses/müzik/video verisi değiştirilmedi.
- 5 BMG üyesinden yalnız riq_E.bmg değişti, 1777 eski mesajın ham UTF-16 baytları aynen kaldı. Mesaj arşivi 221.128 → 220.624 bayt; 3 font arşivi ve XML SHA256 birebir; 4 FST hedefi 15.380.813 bayt.
- `python -B -X utf8 araclar/dogrula.py` ve `python -B -X utf8 araclar/source_comparison.py`: HATA 0 (1817 native kayıt, 697 kaynak kontrol, 3 font × 12 Türkçe glif). Cihaz testi yok. Sıradaki canonical kayıt: 1234 (riq_E_500).

## Resim yazıları

`araclar/resim_yazi.py` yerleşim arşivlerindeki menü, not ekranı ve düz yazılı oyun başlıklarını (34 doku) Türkçe çizip 15 arşive yazar. Yazı tipleri Russo One ve M PLUS 1p (OFL, `varliklar/font/`). El çizimi mini oyun logoları (The Clappy Trio, Love Rap, Samurai Slice vb.) benzer yazı tipi olmadığından İngilizce bırakıldı.

```powershell
python -X utf8 araclar\resim_yazi.py --onizle %TEMP%\rh.png
```

Yeniden üretmeden önce `yama/` klasörünü bu adımdan önceki hâline döndürün.

