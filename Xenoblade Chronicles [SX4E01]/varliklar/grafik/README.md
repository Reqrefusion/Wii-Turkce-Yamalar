# Düzenlenebilir native menü ve eğitim yazıları

Yalnız özgün TPL ile önceki Türkçe çıktıda değiştirilen yazı bölgeleri saklanır. Tam orijinal doku/ekran görüntüsü, çizimler, kontrol ikonları veya arşiv kopyaları yoktur.

tutorial/: 247 eşsiz native CMPR TPL, 369 fiziksel kaynak kopyası, 1.040 ayrı RGBA PNG (1.526 fiziksel yazı bölgesi). Her PNG, özgün bölgeye sığdırılmış, opak Türkçe yazılı yerel renk düzenleme girdisidir; CMPR 4×4 bloklarının önceki çıktısını birebir üretir. Boyut, opak alfa ve native ROI sınırı korunmalıdır. Düz diyalog arka planının değişmeyen bloklarına kaynak kodu dokunmaz.

menu/: 95 eşsiz/141 fiziksel native I4, IA4, IA8 ve CI8 yazı bölgesi. PNG L (I4 için 0–15 yoğunluk; CI8 için 0–255 özgün palet indeksi) veya LA (IA4 için 0–15 yoğunluk/alfa, IA8 için 0–255) olarak saklanır. Önceki yerel piksel/nibble değerleri kayıpsızdır; CI8 için yeni indeksler özgün TPL paletinin geçerli aralığında olmalıdır. Kaynak palet ve başlık baytları değişmez.

İki plan.json kaynak arşivi/TPL SHA256, gerçek format/boyut, native ROI, fiziksel arşiv ofsetleri, kaynak piksel özeti, başlangıç maske özeti ve ilgili CSV kaynak/çeviri satırı imzasını içerir. Başlangıç maske özeti geçmiş karşılaştırma için saklanır, maske üzerinde düzenleme yapılmasını engellemez. CSV çeviri satırı veya geometri değişirse yeniden render ve kaynak planını açıkça güncellemek gerekir.

Normal üretim PNG girdilerini kullanır: python -B araclar/yama_uret.py. Bağımsız python -B araclar/dogrula.py tüm başlık/palet ve hedef dışı baytları, native piksel/nibble içeriği, CMPR blok kodlaması ve fiziksel kaynak kopyalarını denetler. Eski metin tabanlı çizim (yalnız bilinçli yenileme) SX4E01_RENDER_GENERATED=1 ortam değişkeniyle seçilebilir. İlk varlık çıkarma komutları araclar/grafik_varliklari.py tutorial ve menu; bunlar yalnız mevcut önceki çıktıyla kaynak render byte-exact eşleştikten sonra PNG'leri yeniler; elle düzenlenmiş PNG'leri korumak için çalıştırmadan önce yedekleyin.

Kaynak ROM/oyun arşivleri, diğer yerelleştirme, müzik/ses/video değiştirilmedi. Cihaz testi yapılmadı.
