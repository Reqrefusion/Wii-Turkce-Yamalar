# Düzenlenebilir Retro FONTv5 / TXTR C8 Türkçe glifleri

Altı metin fontundaki gerçek 42 Türkçe glif maskesi (5×6 ve 1×12). Sayısal fontun tek fiziksel referansı değişmedi. 369 değiştirilmiş FONT ve 369 TXTR fiziksel referansı mevcut yama manifestiyle ilişkilendirilmiştir.

PGM P2 maske düzlemleri doğal 1/2/4-bit kanal örneklerini sırasıyla 0–1 / 0–3 / 0–15 aralığında saklar. Yalnız yeni metin gliflerinin kendi hücreleri vardır; özgün atlas, PAK veya medya kopyası yoktur. Plan özgün ve önceki çıktı FONT/TXTR SHA256, native GID (Unicode), gerçek texel ROI, kaynak donor glif kaydı/maskesi özeti, hedef metrikleri, kerning ve fiziksel PAK referans eşleşmesini içerir. Başlangıç maske özeti geçmiş karşılaştırma içindir. Düzenlerken PGM boyutu ve native kanal aralığı korunmalıdır. Mevcut fonun eski atlası, renk paleti, değişmeyen glif metrikleri ve texel konumu aynı kalır; ek atlas şeridinde yalnız yeni maskeler ve sıfır dolgular vardır.

Normal font üretimi bu maskeleri varsayılan kullanır. Açık kaynak yenileme komutu python -B araclar/font_varliklari.py --export mevcut yama gliflerini tekrar çıkarır; elle düzenlenmiş PNG/PGM girdilerini korumak için önce yedekleyin. Normal oyun üretimi için önce mevcut README'deki salt okunur kaynak çıkarma akışı gerekir.

## Riivolution doğrulaması

Disk revizyonu 0 için 75 arşive 2.625 parça uygulanır. Toplam 8.769.655 bayt.
Her başlangıç 4 bayta hizalıdır. Gerekli özgün ön baytlar parçaya dahildir.
Üretim sonrası `araclar/dogrula.py` ile arşivleri, `araclar/font_varliklari.py --check` ile fontları ve parçaları doğrulayın.

Tek dizinden üretim için SF8P01_FILES değişkenini 79 PAK içeren files klasörüne ayarlayabilirsiniz.

## Önceki sürümün denetim kaydı

python -B araclar/font_varliklari.py --check: mevcut ana PAK'lardan gerçek altı FONT/TXTR kaynağını ve yayımlanmış seyrek aralıklardan sonuç kaynaklarını yeniden okur, 42 maskeyi yerel üretimde byte-exact doğrular, 738 fiziksel FONT/TXTR manifest referansı ile 75 PAK / 2.628 seyrek parça / 8.761.954 B'nin SHA ve XML eşleşmelerini doğrular. HATA 0. Ana PAK'lardaki yeniden üretim de önceki 143 seyrek payload ile birebir. Önceki tam kaynak doğrulaması HATA 0; geçici 72 dünya PAK'ı temizlendiğinden bugün o tam kaynak testi yeniden çalıştırılmadı. Bu kontrol mevcut tam seyrek yama bütünlüğünü ve kaynak-proven font üretimini doğrular, yeni dünya kaynak rekonstrüksiyonu değildir. Cihaz testi yapılmadı.
