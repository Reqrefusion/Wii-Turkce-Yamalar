# Düzenlenebilir gerçek native Türkçe font maskeleri

Yedi özgün FNC/BTF çiftine daha önce eklenen 42 Unicode glif (Ğ/ğ/İ/ı/Ş/ş, GID 247-252) gerçek mevcut yama çıktısının native GX piksel değerlerinden ayrı ROI PNG olarak çıkarıldı; özgün atlas sayfaları veya tüm font kopyalanmadı.

- I8: 6 gri seviye L PNG; IA4: 6 LA PNG, intensity/alpha bileşenleri 17'nin katı. RGBA8: 6 RGBA PNG, kaynak A/R/G/B kanalları birebir. P8: 24 indexed P PNG, özgün ek sayfanın native RGB5A3 palette indeksleri ve alpha şeffaflığı birebir. P8'de palette değerleri değiştirilmez; mevcut indekslerle pikseller düzenlenebilir.
- Manifest: kaynak FNC/BTF SHA-256, template native chunk/palet ve sayfa geometrisi, her glifin kaynak base/donor GID/ROI/bitmap SHA/advance, mevcut recipe, hedef native sayfa/ROI/bearing/advance ve baseline native piksel/PNG SHA. Ölçü değiştirmeden crop düzenlenebilir; kaynak font kodları ve metrikler değiştirilmez.
- `araclar/font_additive.py` ve `araclar/font_additive_more.py` varsayılan üretimde bu PNG girdilerini tüketir. `RBWP01_FONT_MODE=generated` eski kaynak/recipe üretim yolunu açıkça seçer. `python -B araclar/native_font_inputs.py` gerçek kaynak base/donor ve native çıktı ROI denetimi; yeniden üretim `python -B araclar/yama_uret.py`, bağımsız tam `python -B araclar/dogrula.py`.
- Değiştirilmemiş baseline maskeler için önceki bağımsız donor şekli ve metrik denetimleri de çalışır; düzenlenen maskeler gerçek native hedef ROI ile birebir olmalıdır. 47 eski atlas chunk, 1.505 eski metrik, 1.792 eski lookup korunur.
- Varsayılan saved-asset tam yeniden üretimde önceki 163 payload + XML (164 dosya) SHA-256 birebir; bağımsız HATA=0. Canonical CSV, kaynak locale arşivi, gerçek yama ve medya değişmedi. Gerçek cihaz testi yapılmadı.
