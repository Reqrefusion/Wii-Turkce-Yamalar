# Düzenlenebilir Türkçe font çalışma girdileri

glyph_plan.json: kaynak RFNT/DOL/guard SHA, 13 HOME RFNT glif codepoint/GID/metric ve hücre ROI, 3 SEQ IA4 glif donor UV/target ROI, başlangıç output SHA. home_rfnt_glyphs.png: yalnız ek glifler, native I4 indeksleri 0,17,...,255 olarak L PNG. seq_ia4_glyphs.png: yalnız üç yeni 14×14 IA4 byte hücresi; L PNG byte değeri native IA4 (yüksek nibble alpha, düşük nibble 15). Kaynak font/DOL/atlas burada kopyalanmaz. PNG modu/boyutunu ve native indeks kurallarını koruyun.

Normal üretici bu girdileri kullanır; özgün 108 RFNT glifi ve eski 96 SEQ UV/filter halo, DOL kodu ve 114 RAM aralığı bağımsız doğrulanır. 

    python -X utf8 -B araclar/font_work_inputs.py --check --baseline
    python -X utf8 -B araclar/yama_uret.py
    python -X utf8 -B araclar/dogrula.py

--export mevcut doğrulanmış yama içinden gerçek native ek glifleri çıkarır; mevcut editable girdileri bilinçli değiştirmek için --overwrite gerekir. HOME/SEQ varsayılan kaynak üretim algoritmaları araçlarda plan=False ile korunmuştur.
