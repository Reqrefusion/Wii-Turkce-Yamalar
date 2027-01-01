# Düzenlenebilir Scaleform GFX / GX CMPR Türkçe glifleri

124 özgün GFX filmindeki 750 gerçek ek Türkçe glifin 8 bit L PNG maskesi. Yalnız Türkçe glifin kendi piksel dikdörtgeni (CMPR kodlama öncesi gerçek üretim girdisi) saklanır. Özgün atlas, GFX veya GCS arşivi ve medya kopyası bulunmaz.

plan.json kaynak BGIB raw ve GFX SHA256, gerçek wrapper ofseti, font kimliği, Unicode/glif indeksi, donor metriklerinden gelen advance ve native RECT bounds, atlas tag/texture SHA, atlas kimliği/ofseti/boyutları, gerçek native ROI, piksel origin ve normalleştirilmiş 6-float RECT byte dizisini saklar. Başlangıç maske SHA değişiklik karşılaştırması içindir, piksel düzenlemesini kilitlemez. PNG L modu, 8-bit değer, aynı boyut ve native origin/slot geometrisi korunmalıdır. Üretici mevcut atlasın yalnız kaynakta boş ve eşlemesiz, 4×4 hizalı hücrelerini kullanır; geri kalan tüm CMPR blokları byte-exact korunur.

Normal GFX üretimi PNG girdilerini varsayılan kullanır. python -B araclar/font_varliklari.py --export önceki kaynak tabanlı render ile birebir karşılaştırıp küçük glif PNG'lerini yeniden çıkarır; elle düzenlenen dosyaları yenilemeden önce koruyun. Metin render yedeği SC2E8P_RENDER_GENERATED=1 yalnız bilinçli kaynak regenerasyonunda kullanılmalıdır.

## Riivolution doğrulaması

Disk revizyonu 0 için 291 arşive 522 parça uygulanır. Toplam 265.951.480 bayt.
Her başlangıç 4 bayta hizalıdır. Gerekli özgün ön baytlar parçaya dahildir.
Üretim sonrası `araclar/dogrula.py` ile arşivleri, `araclar/font_varliklari.py --check` ile fontları ve parçaları doğrulayın.

495 GCS içeren klasörü üretim ve doğrulamada --source ile belirtin. Font kontrolü için SC2E8P_FILES aynı klasörü gösterebilir.

## Önceki sürümün denetim kaydı

python -B araclar/font_varliklari.py --check 58 font içeren özgün GCS önekinin raw/rel SHA ve mevcut seyrek yama öneki SHA'sını doğrular; 124 GFX ve atlas byte-exact üretimi, 750 native glif/advance/RECT/ROI, doğal eski font/atlas eşlemeleri, her yeni CMPR blok kodu ve hedef dışı tüm atlas baytları denetlenir. Ayrıca 291 GCS / 522 seyrek yama parçası / 265.950.416 B ve XML SHA eşleşmesi HATA 0. Kaynakların 50'si mevcut probe/kaynak klasörlerinden, sekizi salt okunur WBFS'den yalnız gerekli geçici dosya olarak çıkarılıp ilgisiz akış kuyrukları kaldırılarak native önek halinde tutuldu. Önceki tam kaynak doğrulaması HATA 0; geçici allgcs arşivi temizlendiği için bu denetim yalnız font önekleri ve tam mevcut seyrek yama bütünlüğüdür, yeni 2,3 GB akış veri rekonstrüksiyonu değildir. ROM/ses/müzik/video ve mevcut yama değişmedi; cihaz testi yapılmadı.
