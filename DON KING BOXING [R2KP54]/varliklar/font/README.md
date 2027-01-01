# Düzenlenebilir gerçek RFNT Türkçe/CP1252 glifleri

WiiBitmapFontType1.brfnt içinde önceki yamaya ait altı 30×36 yerel I4 Türkçe maske. Her maske Unicode Türkçe glifi (GID498–503) ve aynı görsel/metriği taşıyan CP1252 çalışma zamanı alias yuvasına (altı fiziksel kopya) uygulanır; toplam 12 gerçek yazılmış hücre. Altı PGM P2 maske 0–15 native piksel örneğidir, özgün atlas veya font kopyası değildir.

Plan özgün/önceki RFNT SHA256, 69 sayfalı gerçek native geometri, gerçek Unicode ve CP1252 byte, GID/ROI, native CWDH metrik, kaynak donor ve mask SHA, önceki kullanılmayan Japonca noktalama alias yuvaları ve kaldırılmış altı CJK scan eşlemesini saklar. Başlangıç maske SHA geçmiş karşılaştırmasıdır; düzenleme kilidi değildir. Boyut ve 0–15 aralığı korunur. Eski eşleme davranışı değiştirilmez, iki fiziksel hücre aynı maskeyi kullanır.

Normal üretim python -B araclar/yama_uret.py maskeleri varsayılan kullanır. python -B araclar/font_varliklari.py açık kaynak render yenilemesidir; önceki tam font ile birebir karşılaştırıp PGM'yi yeniler (elle yapılan düzenlemeleri önceden saklayın). Bağımsız python -B araclar/dogrula.py fiziksel 24 RFNT bloğu, 21 FINF bağlantılı/döngüsüz CMAP ve sıfır terminal, bütün kaynak donor/alias glif metrikleri, hedef dışındaki tüm atlas nibble ve metrikler, mevcut iki XML metni, native kontrol kodları ve FST yollarını denetler.

Önceki 4.571.612 B font SHA256 0d1414eab05deafd69bbf76061a3f2949f14a6ae3fe61b7c2da77195cdf311ed byte-exact. Normal üretimde disk yazmadan üç mevcut payload karşılaştırıldı, üçü de aynı. Tam HATA0 3214 XML kaydı, 3165 TR farkı; DIL HATA0 altı locale/2353 anahtar/14.118 fiziksel locale kaydı ve bağımsız iki XML kaynak. Kaynak, mevcut yama, çeviri, ses/müzik/video değişmedi; cihaz testi yapılmadı.
