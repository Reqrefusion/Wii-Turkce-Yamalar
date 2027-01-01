# Need for Speed: ProStreet Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Need for Speed: ProStreet |
| Title ID | `RNPE69` |
| Bölge | USA |
| WBFS klasörü | `Need for Speed(TM) ProStreet [RNPE69]` |
| Kaynak imaj | `E:\wbfs\Need for Speed(TM) ProStreet [RNPE69]\RNPE69.wbfs` (2854 MiB) |
| Veri dosyası sayısı | 23 |
| Durum | Türkçe metin ve arayüz font yaması üretildi; statik doğrulama HATA 0, cihaz testi yapılmadı. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RNPE69.txt`](../raporlar/dosya-listeleri/RNPE69.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RNPE69.xml` ve `riivolution/RNPE69/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- USA İngilizce oyun kaynakları incelendi: Global, Frontend, InGame ve Demo tablolarında toplam 6.863 kayıt. 4.934 kayıt Türkçe kapsamında; 4.743 metin değiştirildi ve 2.120 kayıt (boşlar dahil) özgün içerikte kaldı. Kaynak EN/FR/DE/ES/IT sütunları oyun içindeki gerçek dil histogramlarıyla yeniden çözümlendi, ham bayt dizileri ve anahtar sırası aynen korundu. Önceki CP1252 gösteriminden hatalı okunan 66 İngilizce kayıt düzeltildi; bunlardan kullanıcıya yönelik 41 ek metin Türkçeleştirildi.
- Metin arşivleri NFS/ZDIR.BIN indeksindeki 2.048 bayt sektör adresleriyle bulunur. Oyun içi 0x39000 metin yığınları, yer tutucular, kontrol kodları ve Unicode histogramı 0x39001 doğrulanarak yeniden oluşturulur. Altı eksik Türkçe harf için histogram eşlemeleri eklendi.
- Yerel FNTG / I4 font atlaslarını kullanan MENU, FX, TITLE ve BODY arayüz fontlarına toplam 21 yeni bitmap glif eklendi. Dört fontun her birinde 12 Türkçe harf doğrulandı, eski glif kayıtları ve eski gliflerin bütün pikselleri aynen korundu. Kullanım kapsamı oyun arayüzüdür; geliştirici debug/Arial fontları değiştirilmedi.
- GLOBALB.BUN ve GLOBALB.LZC aynı yeni içeriğe sahiptir. JDLZ özgün oyun dosyasında ve üretilen biçimde bağımsız açma ile doğrulandı. Önbellekteki İngilizce Global kaynak aynı dosya uzunluğunda yenilendi. Orijinal büyük konteynerlerin tümü kopyalanmaz; Riivolution ile gerçek disk yollarında yalnız ZDIR.BIN, 00MOVIES.BIN içinde İngilizce metin önbelleği ve iki sektör hizalı ek veri bloğu eşlenir. Orijinal oyun imajı, ses, müzik, nota ve film verileri değiştirilmez.
- Çeviri kaynağı: kendi RNPE69 WBFS imajınızdan WIT ile DATA/files/NFS içindeki ZDIR.BIN, 00MOVIES.BIN ve 01CARS.BIN dosyalarını geçici dizine çıkarın. Orijinal arşivlerin SHA256 değeri ve boyutları üretici ve bağımsız doğrulayıcı tarafından kontrol edilir.
- Üretim: python -B araclar/yama_uret.py --source <NFS kaynak dizini>. Mevcut farklı üretilmiş dosyaları değiştirmek için açıkça --overwrite ekleyin.
- Doğrulama: python -B araclar/dogrula.py --source <NFS kaynak dizini>. 6.863 kayıt, 4.743 değişiklik, 21 glif, dört kompakt dosya yaması HATA 0 ile doğrulandı; XML dahil toplam 3.615.892 bayt.
- Cihaz/emülatör testi yapılmadı. Oyun içi görünüm, metin sığması ve oynanış doğrulaması henüz bekliyor.

## 31.12.2026: Düzenlenebilir native font çalışma girdileri

`varliklar/font_native/plan.json` ve dört küçük I4 gri PNG strip yalnız MENU/FX/TITLE/BODY fontlarına eklenen 21 Türkçe glif bölgesini saklar (5+5+5+6). Kaynak bundle/FNTG/atlas/kerning/footer/ROI SHA-256, gerçek donor kayıtları, geometrik ölçek ve native metrikler korunur. PNG değerleri 0–15 native I4 değerlerine birebir karşılık gelir; bütün eski glifler ve atlasın diğer pikselleri korunur. Varsayılan `font_uret.py` üreticisi bu PNG/JSON girdilerini tüketir. `python -B araclar/font_work.py --check` önceki orijinal sentezi ve dört native atlası birebir doğrular; düzenlemeden sonra standart `yama_uret.py` ve `dogrula.py` kullanılır. ZDIR ve gereken 00MOVIES/01CARS kaynak konteynerleri sadece yerel geçici dizinden okundu; hiçbir orijinal atlas, arşiv veya medya repo'ya kopyalanmadı. Mevcut dört sparse çıktı ve XML, kanonik çeviri dosyaları bayt eşit. Fiziksel Wii/Dolphin testi yapılmadı.
