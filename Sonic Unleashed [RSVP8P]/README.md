# Sonic Unleashed Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Sonic Unleashed |
| Title ID | `RSVP8P` |
| Bölge | PAL |
| WBFS klasörü | `Sonic Unleashed [RSVP8P]` |
| Kaynak imaj | `E:\wbfs\Sonic Unleashed [RSVP8P]\RSVP8P.wbfs` (3900 MiB) |
| Veri dosyası sayısı | 5198 |
| Durum | Kısmi — 23.781 fiziksel metin kaydı, 12.867 değişik; 402 metin ONZ, 5 grafik ONZ ve HOME doğrulandı. |
| Aday dosyalar | U8 arşivi (.arc): 12, CSV tablo: 2, metin (txt/xml/json/ini): 2, font (brfnt/bfn): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RSVP8P.txt`](../raporlar/dosya-listeleri/RSVP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RSVP8P.xml` ve `riivolution/RSVP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).



## Kapsam ve doğrulama

İngilizce Wii kaynaklarının yerel FCO/FTE/GVR metin ve yazı karakteri
tablolarından üretilmiş genişletilmiş Türkçe yama. Tekil kaynak ifadeler
çeviri tablolarında düzenlenebilir; aynı ifadeler farklı oyun durumlarında
ve arşivlerde tekrar kullanılır.

| Kapsam | Fiziksel kayıt | Türkçe değişiklik | ONZ |
|---|---:|---:|---:|
| Temel arayüz ve görevler | 1.006 | 684 | 8 |
| NPC, Chip ve görev içi diyaloglar | 21.675 | 11.349 | 347 |
| Wii uyarıları, duraklatma, galeri belgeleri ve ekranları | 1.100 | 834 | 47 |
| Toplam | 23.781 | 12.867 | 402 |

- 402 ONZ ve 1 Riivolution XML dosyası, ONZ toplamı 46.463.143 bayt.
- `ceviri/core.csv`: elle çözülmüş temel metin; `ceviri/story.csv`:
  1.534 tekil hikâye ifadesi; `ceviri/extra.csv`: 616 tekil ek ifade.
- Metin kaynakları diskte harf kodları değil glif kimlikleri ve dokulardır.
  Hikâye/ek tablolarındaki `EN_OCR` alanı elle etiketlenmiş glif
  örneklerine dayanan görsel okuma olduğundan kimi I/l ve noktalama
  farklılıkları içerebilir. Özgün glif kimlikleri paketleme sırasında
  birebir doğrulanır. Değişmeyen özel adlar ve teknik yer tutucular korunur.
- ONZ: LZ11; ONE: iç dosya arşivi. FCO: metin glif kimlikleri ve ana/ek
  biçem, ruby tabloları. FTE: atlas dikdörtgenleri. GVR: doğal Wii IA4 doku.
  Yeni Türkçe atlaslar özgün atlaslara eklenir; ilgisiz dosya girdileri,
  sıraları ve aynı adlı özgün yinelenen girdiler korunur.
- Her değiştirilmiş metin tablosunda ÇĞİÖŞÜçğıöşü glifleri görünür.
  Duraklatma uyarılarında başlık ve uyarı metninin ayrı biçemleri korunur.
- `araclar/dogrula.py`, `araclar/story_dogrula.py` ve
  `araclar/extra_dogrula.py` bağımsız ikili okuyucularla **HATA 0**
  sonucunu verdi. 402 XML disk yolu özgün WIT dosya listesinde doğrulandı.
- Gerçek Wii/Dolphin görsel ve oyun içi test henüz yapılmadı; ekrana
  sığma ve oynanış uyumluluğu cihazda ayrıca sınanmalıdır.
- PS2'ye özgü içerikler, bazı özel formatlı metinler ve görsele gömülü
  yazılar bu kapsamın dışındadır. Tüm oyun metinlerinin çevrildiği iddia
  edilmez. Ses ve müzik dosyaları değiştirilmedi; parça başlıkları korunur.

## Yeniden üretim

Python 3, Pillow ve NumPy gerekir. Windows Arial TTF fontu kullanılır.
Kullanıcıdaki RSVP8P WBFS kaynak imajı WIT ile salt okunur olarak yalnız
`/one_wii_lUS/` dizini seçilip geçici konuma çıkarılır; kaynak disk
değişmez. Betiklerin varsayılan kaynağı bu yerel çıkarma dizinidir.
`story_ocr.py` ve `extra_ocr.py` kaynak glif dizilerini geçici `sample`
dizininde oluşturur. Çeviri CSV'lerini yeniden oluşturan yardımcılar
mevcut CSV'nin üzerine yazmaz; normal üretimde çalıştırılmaları gerekmez.

```powershell
python -B araclar/story_ocr.py
python -B araclar/extra_ocr.py
python -B araclar/yama_uret.py
python -B araclar/story_uret.py
python -B araclar/extra_uret.py
python -B araclar/dogrula.py
python -B araclar/story_dogrula.py
python -B araclar/extra_dogrula.py
```

Önce temel, ardından hikâye ve ek yama üretilir. Riivolution'da İngilizce
metin yoluyla oyun çalıştırılır.

HOME yerel Türkçe: 8 uyarı/14 I4 etiket/4 yeni RFNT glifi; 405 hedef46.903.015B; 402 ONZ aynı. Bağımsız kaynak ve ana oyun doğrulaması HATA 0; diğer diller/üyeler, önceki oyun yaması korunur. Cihaz testi bekliyor.


## Native Wii GVR grafik etiketleri (30.12.2026)

- İngilizce yerel ONE arşivlerinden 57 benzersiz kaynak bölgesi, 60 fiziksel metin etiketi çevrildi. Dosya seçme/kaydetme, Wii hata ve uyarı ekranları, galeri kontrol açıklamaları ve her iki başlık menüsü sürümü kapsanır.
- ceviri/gvr_grafik.csv dosyada kaynak SHA-256, arşiv ve üye adı, native piksel dikdörtgeni, EN/TR, stil ve hizalama saklanır. araclar/gvr_grafik.py yalnız orijinal CI4/CI8 RGB5A3 paletlerini kullanır. Üye boyutu, ONE iç dizini ve tüm diğer baytlar korunur. Düğme simgeleri, rakamlar, karakter resimleri, logolar, film/ses/müzik kaynakları değiştirilmez.
- GVR HATA 0: 85.538 native indeks, 5 yeni ONZ, toplam 1.920.712 bayt. Bağımsız araclar/gvr_dogrula.py kaynak dil etiketlerinin native dikdörtgen dışında her indeksi (aynı baytı paylaşan CI4 yarım baytları dahil) ve diğer üyeleri doğrular.
- Önceki 405 XML hedefi ve yama dosyası değişmedi; toplam 410 hedef / 48.823.727 bayt. Önceki temel, hikâye, ek ve HOME doğrulamaları yeniden HATA 0 verdi. Grafikler extra_uret.py ile tekrar üretilir, extra_dogrula.py ile kontrol edilir; yalnız grafikler için gvr_grafik.py ve gvr_dogrula.py ayrı çalıştırılabilir.
- Görsel önizleme incelendi. Dar OK etiketi, özgün karmaşık dekoratif atlaslar, diğer grafikler ve cihaz testi sonraki kapsama kalır.

30.12.2026: Kaynak İngilizce FCO glif kimlikleriyle doğrulanmış 18 kayıt ve kumanda uyarısı redakte edildi (31 fiziksel kullanım, yalnız startup_save.onz). 1–6 kayıt yuvası uyarıları ve Wii kumandası adlandırması tutarlı; orijinal dosya glifleri, diğer tüm metinler, görsel, ses/müzik/video ve parça bilgileri korundu. 410 disk hedefi 48,823,916 B, bağımsız HATA 0. Cihaz testi yapılmadı.

31.12.2026: Kaynak FCO glif kimlikleriyle doğrulanan 8 galeri ipucu redakte edildi (8 fiziksel kullanım, 7 Gallery_doc ONZ). Sağ/sol yumruk, saldırı düzeni, hızlı sıçrama, hedef süresi ve keşif ifadeleri düzeltildi. Önceki yama kaynaktan birebir yeniden üretildi; bağımsız native doğrulama HATA 0. Toplam 410 hedef / 48,823,653 bayt. Cihaz testi yapılmadı.

31.12.2026 galeri/menü native GVR tamamlayıcı kapsam: gallery/ui_mv_common ve ui_media_viewer kaynak SHA ile birebir olan 8’er kontrol etiketini kullandı (16 fiziksel). Bunlara ek 18 kaynak görsel metin ROI: galeri 4 kategori/4 gezinme başlığı, work/ui_extra_top iki normal/odak atlasında 8 başlık ve work/ui_medal_list iki gezinme etiketi. Toplam 34 yeni fiziksel etiket; CI4/CI8 kaynak RGB5A3 palet, orijinal sıra/offset, ikonlar, rakamlar ve ROI dışı indeksler birebir. Düzenlenebilir ceviri/gvr_grafik.csv, araclar/gvr_grafik.py; bağımsız GVR ve extra HATA0. Kaynak FST doğrulandı, PS2 kaynak kopyası ve ses/müzik/video varlıkları değişmedi. Önceki 410 payload SHA256 birebir; 4 yeni ONZ ile toplam 414 hedef / 50604069 B. Görsel önizlemeler kontrol edildi; cihaz testi yok.

31.12.2026: araclar/dogrula.py CLI now validates core, story, extra, HOME and GVR, including exact FST/XML/all-payload union. Optional --core-only preserves standalone core validation. Production remains core -> story -> extra, where extra_uret.py invokes GVR automatically; the standalone GVR producer remains reproducible.

31.12.2026 kalıcı native OCR girdileri: varliklar/native_index/story_ocr.csv (21.675), extras_ocr.csv (1.100) mevcut yerel indeksler SHA256 birebir saklandı. Üretim, doğrulama ve tablo dışa aktarma betikleri repo-local indeksleri kullanır; RSVP8P_INDEX_DIR alternatif dizindir. OCR araçları yeni taslağı temp’e yazar; onaylanmış girdileri otomatik ezmez. 414 payload ve XML SHA256 aynı; tam HATA0.

31.12.2026: native HOME metin ve RFNT glif PNG girdileri, ROM kaynak/target SHA, format, ROI, metrik ve üretim aracı `varliklar/sdk_home` altında kaydedildi. Mevcut HOME çıktıları byte-exact, bağımsız native mask denetimi HATA 0.

### Native düzenlenebilir GVR ve FCO font girdileri

varliklar/native_visual_inputs/: 94 CI4/CI8 native metin ROI/75 benzersiz P PNG; 419 story/extra FCO sayfasında 19.151 actual nonblank glyph placement, 409 boşluk, 402 benzersiz native IA4 alpha PNG; 8 core yalnız yeni üretilmiş IA4 sayfa/152 appended glyph kayıtları, native kaynak SHA/FTE 20-byte UV/metric/ROI. Core önceki 6 sayfada 65 ROI dışı alfa pikseli olduğu kaydedildi ve aynen korundu; bu arşiv görsel onarım değildir. Varsayılan producer saved PNG; açık RSVP8P_ASSET_MODE=generated eski render yolu. 414 FST + XML ve üç glyph map raporu ayrı tam rebuild SHA birebir, önceki OCR/HOME girdileri ve tüm canonical/yama aynı. Cihaz testi yok.

### Core native glif kırpılma onarımı

Ayrı varliklar/core_glyph_repair/ altında aynı özgün core Arial raster üretiminin güvenli sınırla birebir source proof'u; 21 tam glif ve 21 repaired ROI PNG, native GID/UV/metric ve kaynak/target hash. 65 UV dışı +59 fiziksel üst-page kırpılmış pikseli tamamlandı: Ğ/İ/Ö/Ü glifleri mevcut UV içinde +1/+2 px y yerleşimi, diğer tüm glifler ve FTE/FCO birebir. Yalnız 6 core ONZ içindeki tr_atlas_000.gvr değişti, 1.872 alfa pikseli; kalan 408 FST + XML ve önceki legacy assetler aynen. Aynı normal producer yeniden üretir; cihaz testi yok.

Çeviri tabloları: `ceviri/extra.csv`, `ceviri/story.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.
