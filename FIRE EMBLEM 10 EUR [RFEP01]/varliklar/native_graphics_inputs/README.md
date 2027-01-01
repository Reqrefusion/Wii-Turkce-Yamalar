# RFEP01 native görsel çalışma girdileri

110 gerçek çevrilmiş saf metin TPL dokusu (42 bölüm, 4 dosya menüsü, 40 ilk ek menü, 16 ikinci ek, 8 Jyokyo). 73 benzersiz düzenlenebilir prequant RGBA PNG, native kaynak renk/alpha, kaynak ve hedef SHA-256, CMS/TPL yol/index, format, offset, uzunluk ve boyut, EN/TR metni manifestte. Kaydetmeden önce eski render bu girdilerden gerçek native RGB5A3/RGBA8/IA4/IA8/CMPR formatında yeniden kodlanarak yayımlanmış yama dokusuyla birebir karşılaştırıldı. Sadece metin için kullanılan şeffaf doku alanları; karma özgün atlas, orijinal CMS, ses/müzik/video kopyası yok.

14 HOME gerçek I4 etiket ve 13 gerçek ek RFNT glif (L PNG, 0..15*17 native değerleri), kaynak U8 üye/geometri/SHA, codepoint/GID/metric/ROI bilgisi. 4 ikon ve 86 diğer üye aynen. Mevcut 60 ana metin fontu PGM girdileri ayrı ve değiştirilmedi.

Normal üreticiler kayıtlı PNG'leri okur; RFEP01_ASSET_MODE=generated eski font-render yolunu açıkça seçer. CSV TR değişirse ilgili label dinamik olarak tekrar render edilir. Bağımsız dogrula.py orijinal ve hedef native yapıyı, hash ve maske kodlamasını kontrol eder. Tam bağımsız ayrı 135 dosya (133 payload + XML + manifest) SHA birebir, 12.599.361 B payload ve HATA 0; cihaz testi yok.
