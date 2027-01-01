# Düzenlenebilir native FNTG/TPK Türkçe glifleri

Önceden yamanmış üç font (_NFSBOLD, _NFSCONDENSED, _NFSMEDIUM) içindeki 18 gerçek Türkçe glif (her fontta altı, native 0x87–0x8C) yalnız hedef ROI olarak kaydedildi. PNG L piksel değerleri gerçek GX I4 nibble değerinin 17 katıdır; RGBA renk tahmini değildir. Mevcut native nibble/palet değeri korunarak piksel değiştirilebilir; canvas boyutu ve hedef FNTG metrikleri değiştirilmez.

Manifest, gerçek kaynak BUN, TPK metadata/atlas offset ve FNTG kaynak kimliği, kaynak atlas ve FNTG SHA-256, özgün base/cedilla donor kayıtlarının tam 16 bayt FNTG metrikleri/ROI/piksel SHA, yeni hedef FNTG kayıt/ROI ve baseline PNG/native piksel SHA değerini saklar. Bold arkaplan nibble 15; condensed/medium 8. Kaynak atlas/BUN veya medya kopyalanmadı.

Normal `araclar/yama_uret.py` bu 18 PNG girdisini doğrudan tüketir; `R7XE69_FONT_MODE=generated` ile eski source-derived render recipe açıkça seçilebilir. `python -B araclar/native_font_inputs.py` bağımsız native I4 kaynak/çıktı ROI doğrulaması; `python -B araclar/dogrula.py` tam BUN/FNTG, kaynak atlas, pixeller ve JDLZ doğrulaması. 594 eski glif kaydı ve tüm hedef dışı atlas pikselleri birebir korunur.

3 mevcut payload + XML ayrı staging üzerinde SHA-256 birebir yeniden üretildi; yerel üreticide XML'in mevcut CRLF satır biçimi de korundu. HATA=0. Canonical, kaynak dil karşılaştırması, gerçek yama ve medya değişmedi; cihaz testi yapılmadı.
