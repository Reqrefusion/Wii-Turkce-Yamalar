# GFN Türkçe font çalışma girdileri

- gfn_plan.json: kaynak SHA-256 grubu, alias FST yolları, donor/target glif native kayıtları ve ROI, özgün atlas/palette SHA ve başlangıç çıktı SHA-256.
- *_strip.png: yalnız yeni Türkçe gliflerin eklendiği native tile şeridi. 4 bit indexed PNG, indeks 0 boş; 0–15 değerleri native piksel indeksidir. PNG gri paleti yalnız düzenleme/görüntüleme içindir, oyunun özgün paleti aynen kullanılır. PNG görüntüsünü indexed/palette modunda, aynı piksel boyutunda tutun; ROI dışını sıfır bırakın.
- Kaynak GFN ve özgün atlas burada kopyalanmaz; normal kaynak çıkarma işi veya mevcut kaynak klasörü kullanılır. Kaynak SHA uyuşmazsa üretici durur.
- Düzenlenen ek glif şeridi ve native ROI planı normal yama üretiminde doğrudan kullanılır. Eski source glyph kayıtları, donor gövdesi, metrikler, kerning, atlas, palette ve tail bağımsız doğrulanır. Bu nedenle düzenleme yeni accent alanları ve metadata kurallarıyla sınırlıdır.

Oyun klasöründen:

    python -X utf8 -B araclar/gfn_plan.py --check --baseline
    python -X utf8 -B araclar/gfn_plan.py --preview
    python -X utf8 -B araclar/gfn_plan.py --rebuild-fonts
    python -X utf8 -B araclar/dogrula.py

--baseline yalnız başlangıç SHA değerlerini denetler; bilinçli glif düzenlemesinden sonra --check yeterlidir. --preview geçici calisma/gfn_preview.png üretir. --rebuild-fonts yalnız GFN yama dosyalarını yeniler. --export mevcut doğrulanmış yamadan çalışma girdilerini çıkarır, --from-source ile varsayılan kaynak üretim algoritması kullanılır. Var olan çalışma girdileri ancak açıkça --overwrite seçilirse üzerine yazılır.
