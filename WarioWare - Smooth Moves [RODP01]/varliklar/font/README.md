# Düzenlenebilir LZSS/TPL I4 Türkçe glifleri

Font.tplp içindeki sekiz I4 görüntüden yalnız 7 numaralı görüntüde (1024×320) mevcut Türkçe yama tarafından değiştirilmiş dokuz 32×32 glif hücresi. Her PGM P2 maske 0–15 yerel örnek değerlerini saklar ve önceki üreticinin kullandığı düşük/yüksek nibble sırasını birebir korur. Özgün atlas, sıkıştırılmış kaynak veya medya kopyası yok.

Plan kaynak paket/açık TPL SHA256, önceki çıktı hash, sekiz gerçek TPL görüntü başlığı/format/ofseti, kod/hücre ve ROI, sabit 32×32 glif ölçüsü, donor kaynak hücre ve piksel SHA/ink bbox, başlangıç Türkçe maske SHA bilgilerini içerir. Ayrı bir CWDH metrik tablosu olmadığından metrik olarak gerçek sabit hücre boyutu ve özgün donor ink bbox saklanır. Var olan Ç/Ö/Ü donor kopyaları ve diğer aksan düzenlemeleri korunur. Başlangıç özetleri düzenlemenin önünde bir kilit değildir; PGM boyutu ve 0–15 örnek aralığı korunmalıdır.

Normal üretici PNG/PGM girdileri olarak bu maskeleri varsayılan kullanır: python -B araclar/yama_uret.py. Kaynak tabanlı eski render'ı bilinçli yeniden almak için python -B araclar/font_varliklari.py mevcut önceki paketle byte-exact karşılaştırır ve maskeleri yeniler (elle yapılan düzenlemeleri önceden saklayın). Bağımsız python -B araclar/dogrula.py gerçek LZSS/TPL ve tüm hedef dışı font baytları, dokuz glif maskesi, donor kaynakları, mesaj CRLF ve FST/XML yollarını denetler.

Önceki paket birebir SHA256 ed3585a3e88369b5eb0609d9900b89e732b8eb890dd35f5e1334fbd9305444b3, 1.621.156 B. Tam 151 FST HATA 0; DIL HATA0 26 konu/150 kaynak mesaj/7.627 native etiket. Kaynak, yama, çeviri ve medya değişmedi. Cihaz testi yapılmadı.
