# Düzenlenebilir native RFNA glif girdileri

Resident.brfna içindeki daha önce eklenmiş 7 gerçek native glif (ğ/Ğ/ı/İ/ş/Ş ve noktalı i, GID 231-237) son ek Huffman sayfasından birebir native IA4 ROI olarak çıkarılmıştır. 20×22 L PNG maskeleri yalnız 0/255 piksel değerleri kullanır; gerçek IA4 sayfasında 00/FF. Çözünürlük/bit değerleri değiştirilmez. Kaynak atlas/font kopyalanmadı.

Manifestte kaynak RFNA ve 7 özgün compressed page SHA-256, native geometry, her base/donor glyph GID/ROI/CWDH metrikleri ve kaynak pixel/page SHA, hedef page/ROI/CWDH ve baseline native/PNG hash bulunur. Nokta/breve source-derived recipe, cedilla donor kaynakları açıkça kayıtlıdır.

Varsayılan `araclar/yama_uret.py` bu PNG maskelerini doğrudan tüketir; `R7GPAF_FONT_MODE=generated` açıkça eski source-derived render recipe yolunu seçer. `python -B araclar/native_font_inputs.py` native asset doğrulaması; `python -B araclar/dogrula.py` bağımsız Huffman decoder, native map/CWDH ve her hedef ROI'nin saved PNG ile birebir eşitliğini, hedef dışı yeni sayfa piksellerinin sıfır ve önceki 7 kaynak sayfanın compressed-byte birebir olduğunu doğrular.

3 mevcut payload + XML ayrı staging'de SHA-256 birebir oluşturuldu; 7 regresyon testi, tam HATA=0. Canonical çeviriler, source locale corpus, yama/XML ve ses/müzik/video değişmedi. Cihaz testi yapılmadı.
