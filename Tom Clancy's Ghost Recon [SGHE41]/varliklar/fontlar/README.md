# SGHE41 native font çalışma girdileri

font_plan.json: özgün kaynak SHA, native resource table, glyph donor/declaration ve source/target ROI, çıktı SHA. Üç *_strip.png, yalnız yeni gliflerin yatay çalışma şerididir. PNG LA (8-bit native intensity + alpha), aynı piksel boyutunda ve LA modunda saklanmalıdır; özgün atlas/oyun dosyaları burada çoğaltılmaz. Düzenlenmiş strip doğrudan native üreticiye girer, özgün font hücrelerine veya diğer kaynak piksellere yazılamaz.

Komutlar (oyun klasöründen):
    python -X utf8 -B araclar/font_uret.py --check --baseline
    python -X utf8 -B araclar/font_uret.py --preview
    python -X utf8 -B araclar/font_uret.py --rebuild-fonts
    python -X utf8 -B araclar/yama_uret.py
    python -X utf8 -B araclar/dogrula.py

--baseline sadece başlangıç SHA değerleri içindir. Düzenlemeden sonra --check kullanın. --export kaynak algoritmasından yeni plan üretir; mevcut girdileri üzerine yazmak için açıkça --overwrite gerekir. --preview türetilmiş calisma/font_preview.png oluşturur. Font-only üretim yalnız üç .res dosyasını yeniler; normal üretici NLOC ve fontları birlikte üretir.

Kapsam: Impact18 10/12 (öÖ eksik), TANGO_CHARLIE_REG20 6/12 (çÇöÖüÜ eksik), waukegan20 12/12. İki diğer özgün kaynak font zaten 12/12 ve yamalanmaz.
