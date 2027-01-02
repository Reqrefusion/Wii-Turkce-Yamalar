# Wario Land: The Shake Dimension Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Wario Land: The Shake Dimension |
| Title ID | `RWLP01` |
| Bölge | PAL |
| WBFS klasörü | `Wario Land - The Shake Dimension [RWLP01]` |
| Durum | Tamamlandı — GFAC/BPE açıldı, İngilizce (EUR) 6 BMG'de 508/577 mesaj çevrildi, Common/Ending/Movie paketlerindeki 4 BRFNT fonta (I8/IA8) Türkçe glifler eklendi; Riivolution yaması hazır. |
<!-- OTOMATİK:SON -->

## Durum

- **Metin:** `files/env/Message/English_EUR/__PACK__.gfa` (GFAC + GFCP/BPE) içindeki 6 BMG:
  - `area` 7, `demo` 126, `error` 57, `game` 117, `stage` 42, `treasure` 228 → toplam 577 kayıt.
  - 520 dolu mesajdan 508'i çevrildi; kalanlar özel ad/yer tutucu (`Wiggly Wilds`, `Wario`, `Merfle`, `<X>`, `EnglishEUR－：◎`).
  - `<...>` ve `[[n]]` yer tutucuları korundu.
- **Font:** 4 BRFNT font:
  - `Common/__PACK__.gfa` → `common.arc` → `GameFont.brfnt` (TGLP fmt 1, I8)
  - `Common/__PACK__.gfa` → `menu_bar.arc` → `GameFont.brfnt` (I8)
  - `Ending/__PACK__.gfa` → `Ending.arc` → `StaffRollFont.brfnt` (TGLP fmt 3, IA8)
  - `Movie/__PACK__.gfa` → `movie.arc` → `movieFont.brfnt` (IA8)
  - Dördüne de `ğ, Ğ, ı, İ, ş, Ş` eklendi (`ç, ö, ü, Ç, Ö, Ü` zaten vardı).
- **Yama:** `yama/riivolution/RWLP01.xml` + 4 paket = **4 dosya, ~0,57 MB**.
- **Doğrulama:**
  - Yamalı mesaj paketi yeniden çözüldü: 577 mesaj, 508 çevrilmiş, yer tutucu uyuşmazlığı 0.
  - 4 fontun CMAP'inde Türkçe harflerin tamamı var; glif hücrelerinde dolu piksel doğrulandı; çevrilen metinlerin tüm karakterleri GameFont'ta mevcut.
  - XML'de 4 dosya var, eksik yok.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Araçlar

- `araclar/bmg_gfac.py` — GFAC (çok girdili) + GFCP/BPE okuyucu/yazıcı, U8 ve BMG (INF1 girişi 8 bayt) okuyucu/yazıcı.
- `araclar/yama_uret.py` — `ceviri/msbt/RWLP01.csv` + kaynak dosyalardan yamayı üretir.
- `ceviri/msbt/RWLP01.csv` — `anahtar,EN,TR` (577 satır).
- `araclar/brfnt_tr.py` — I8 (fmt 1) ve IA8 (fmt 3) doku desteği eklendi.

30.12.2026: 51 anlam ve doğal Türkçe redaksiyon, 577 kaynak kayıt/510 gerçek farklı. Native DAT1/BMG 32 bayt hizası onarıldı; U8 dizinlerini dosya gibi işleyen önceki üretici düzeltildi (18 dizin, 203 üye; 199 font dışı üye birebir). 1.932 özgün glif/metrik/piksel, 24 yeni Türkçe glif. 4 GFAC/913.518 B bağımsız HATA 0; medya değişmedi, cihaz testi bekliyor.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek diskteki 10 GFAC mesaj arşivinin 60 özgün BMG üyesini karşılaştırır: English EUR/USA, French EUR/USA, German EUR, Italiano EUR, Japanese, Korean, Spanish EUR/USA; Hollandaca locale yoktur. Canonical 577 banka/indis, toplam 5.765 özgün fiziksel kayıt (4.699 dolu). BMG'de MID1 bulunmadığı için yalnız kayıt sayısı ve tam native INF1 metadata vektörü birebir aynı olan bankalarda ordinal karşılık verilir (3.899 fiziksel); 1.866 kayıt metadata/sayı farklılığı nedeniyle ayrı source-only corpus'ta korunur, kayıp veya uydurma eşleme yok. USA/Japanese/Korean game bankalarında 116, EUR game bankalarında 117 kayıt vardır. Korece yalnız 7 error metni dolu, diğer 569 özgün kayıt boştur; `active_empty` ile kayıpsız saklanır.

`ceviri/dil_karsilastirma_native.csv` tüm native metinleri ayrı banka+indis, INF1 metadata, offset, UTF-16BE raw hex (NUL dahil), kontrol bloklarının orijinal byte offset/hex değeri ve özgün boş durumla korur. Bağımsız BPE açma doğrulaması ile GFAC üye içeriklerinin kaynak SHA değerleri ve her BMG'nin özgün tamamı tekrar byte-exact oluşturuldu. `ceviri/dil_kaynaklari.json` tüm gerçek kaynak GFAC ve BMG üye hash/isim/ofset bilgilerini belgeler. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız 10 seçmeli kaynak metin arşivini yerel diskten okur; `--check` mevcut kaynaklarla salt okunur doğrulama. Mevcut canonical EN/TR, 4 yama paketi/XML ve fontlar değişmedi; ses/müzik/video işlenmedi.

## Düzenlenebilir native font girdileri

`varliklar/glifler/` I8/IA8 native glif hücrelerinin gerçek çalışma PNG'lerini (L/LA, 8 bit yoğunluk ve ayrı alfa) ve `glif_manifest.json` kaynağını saklar. Dört fiziksel fontta 24 yeni Türkçe glif vardır; common.arc ve menu_bar.arc GameFont kaynak ve hedef SHA256 birebir aynı olduğundan tek çalışma PNG'sine bağlanmıştır. Böylece 18 benzersiz düzenlenebilir hücre, 24 fiziksel hedefe karşılık gelir. Manifest her gerçek FST/GFAC/U8 kimliği, kaynak ve hedef font SHA, özgün CMAP hash, kaynak glyph ID/alias/metrik/native piksel SHA, hedef gid/metric/atlas ROI ve PNG koordinatını saklar.

`yama_uret.py` varsayılan olarak kayıtlı PNG'leri kullanır; kaynak font ve metrik doğrulamasından sonra yalnız izin verilen yeni native glyph hücrelerini değiştirir. PNG'de hücrelerin dışına yazma reddedilir. Native 1.932 eski mapped glif, metrikler, özgün CMAP ve tam belirtilen ROI dışındaki font baytları aynı kalır. `python -B araclar/glif_varliklari.py --check` mevcut üç font GFAC paketini kayıtlı girdilerden byte eşit yeniden üretip doğrular; `--export` orijinal mevcut yamadaki glyph hücrelerini çıkartır, düzenlenmiş mevcut girdilerin üzerine yazmaz. Yalnız font hücreleri saklanır; tam atlas, orijinal arşiv veya medya kopyalanmaz.

01.01.2027: 577/577 canonical kayıt tek tek incelendi; FR/DE/IT/ES gerçek INF1 eşlemeleri, varsa JP/USA diğer kaynakları kontrol edildi. 17 doğal Türkçe düzeltmesi, 17 native EUR mesaj: kaybettin mi, düşman başından sekme, geri püskürtme, Taştan Hokey Maskesi, Altın El İlanı. 5.765 özgün kaynak kaydı, 3.899 güvenli ordinal ve 1.866 source-only aynı; 510 farklı dolu TR, 577 BMG kontrol/meta/alignment, 24 Türkçe glif ve 1.932 özgün glif HATA 0. 4 FST/913.800 B; sadece mesaj GFAC değişti, üç font paketi ve XML aynı. Cihaz testi yok.

## Resim yazıları

`araclar/resim_yazi.py` İngilizce resimleri (201 doku: düğmeler, menü ve bölge adları, bölüm kartları, uyarılar) Türkçe çizip 52 pakete yazar; disk imajından yalnız `env/English_EUR` çıkarılır. Bölüm adları metin çevirisiyle aynıdır. Yazı tipi M PLUS Rounded 1c (OFL, `varliklar/font/`).

```powershell
python -X utf8 araclar\resim_yazi.py --onizle %TEMP%\wl
```

Araç özgün doku baytlarını aradığı için yeniden üretmeden önce `yama/` klasörünü bu adımdan önceki hâline döndürün. Bulutlu veya parıltılı birkaç kartta eski yazının yerinde hafif bulanıklık kalır.
