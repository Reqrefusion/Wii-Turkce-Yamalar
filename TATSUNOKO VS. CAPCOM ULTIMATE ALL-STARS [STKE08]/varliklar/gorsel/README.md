# Düzenlenebilir sıradan UI grafik girdileri

ui_render_plan.json, 95 mantıksal mevcut çeviri etiketi ve 155 fiziksel hedef için kaynak SHA, TPL/TEX0 native metadata/palette SHA, hedef offset/size, format, canvas, crop ROI ve başlangıç çıktı SHA değerlerini saklar. PNG dosyaları yalnız yeni L (HOME maskeleri) veya RGBA metin crop alanıdır; özgün texture, FPK, oyun resmi veya medya kopyası değildir. Aynı mantıksal etiketin özdeş fiziksel kopyaları paylaşılır. Combat/HUD/waza, sahne/özel ad, BGM/MOVIES ve medya varlıkları bu çalışma girdisi kapsamı dışındadır.

PNG modunu ve crop boyutunu koruyarak düzenleyin. Native palette ve metadata kaynakta olduğu gibi kalır. Normal araç planı tüketir; CSV metin/etiket değiştiğinde plan fail-closed davranır. Varsayılan render girdilerini bilinçli yenilemek için:

    python -X utf8 -B araclar/ui_render_plan.py --export --from-source --overwrite
    python -X utf8 -B araclar/yama_uret.py
    python -X utf8 -B araclar/ui_render_plan.py --check
    python -X utf8 -B araclar/dogrula.py

Başlangıç SHA eşitliği için --check --baseline; --export mevcut native çıktıyla kaynak renderı karşılaştırarak çalışma girdisi oluşturur. --overwrite var olan düzenlemeleri bilinçli olarak sıfırlar. Normal üreticinin türetilmiş translated_contact.png önizlemesi TEMP içinde kalır, burada çoğaltılmaz.
