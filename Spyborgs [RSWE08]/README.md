# Spyborgs Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Spyborgs |
| Title ID | `RSWE08` |
| Bölge | USA |
| WBFS klasörü | `Spyborgs [RSWE08]` |
| Kaynak imaj | `E:\wbfs\Spyborgs [RSWE08]\RSWE08.wbfs` (3216 MiB) |
| Veri dosyası sayısı | 692 |
| Durum | Tamamlandı — yerel İngilizce metin, oyun fontları ve HOME menüleri; HATA 0. Cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RSWE08.txt`](../raporlar/dosya-listeleri/RSWE08.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RSWE08.xml` ve `riivolution/RSWE08/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- `american.lcl` ve `english.lcl` bankalarındaki 1.429 benzersiz metin (3.012 boş olmayan fiziksel kayıt) tek tek incelendi; 1.225 benzersiz metin ve 2.600 fiziksel kayıt değiştirildi. Geri kalan özel adlar, sabitler, marka ve kodlar kaynak biçiminde tutuldu.
- LCL 1.696 anahtar kaydı olan big-endian tablo ve NUL sonlandırmalı UTF-8 metin bankasıdır. Özel ikili düğme ve biçimlendirme kodları CSV'de `{#...}` biçiminde kaçışlı tutulur. Metin ve ikincil ses dosyası işaretçileri yeniden yerleştirilir; ses kimlikleri, süreler, ses dosyası adları ve tüm ikili ek veriler orijinal kalır.
- İki İngilizce Global WAD arşivinin gömülü LCL kopyası da aynı içerikle güncellenmiştir. WAD üyesi uzunlukları, 32 bayt hizaları, mutlak ad işaretçileri ve indeksleri yeniden kurulur. Diğer arşiv üyeleri bayt bayt aynıdır.
- `Global/Globals.mem1` ve `Global/Globals.mem2` dosyalarındaki üç WMT/CTX oyun fontuna 26 gerçek Türkçe glif eklendi (Latin 7, Latin Small 7, Combo 12). Yerel I8 ve RGBA8 doku düzenleri korunur; geçerli özgün gliflerin tüm ölçüleri ve pikselleri aynıdır. Sayısal XP fontları değiştirilmemiştir.
- İki gömülü HOME menüsünde 8 İngilizce metin alanı, 28 I4 grafik etiketi ve 26 RFNT font glifi Türkçeleştirildi. 8 oyuncu simgesi, diğer dil sütunları ve ses arşivleri değişmedi.
- İngilizce dilini seçin. `ceviri/metin.csv`, `home.csv` ve `home_labels.csv` üzerinden düzenleme yapılabilir. Kaynak WBFS'ye hiçbir şekilde yazılmaz. Gerekli dosyalar `%LOCALAPPDATA%/Temp/opencode/wii/RSWE08/kaynak` altına seçici WIT çıkarımıyla yerleştirilir.
- `araclar/yama_uret.py` altı gerçek Riivolution hedefini yeniden üretir. Toplam yama verisi 23.410.264 bayttır (~22,33 MiB). `araclar/dogrula.py` bağımsız çözümleme ile HATA 0: 1.429 benzersiz metin, 3.012 fiziksel kayıt, 2.600 değişen fiziksel kayıt, 26 oyun glifi, 26 HOME glifi, 28 HOME etiketi, 6 FST hedefi.
- Dolphin ve fiziksel Wii testi yapılmadı.

## Native kaynak dil arsivi

varliklar/source_comparison/ 8 gercek FST LCL, her bankada 1696 native hash kimligi ve ayni sira. American/English/FR/DE/IT/ES gercek metin; french_eu ve spanish_eu tamamen bos placeholder (3392 kayit), sahte dil metni yok. 9036 eslesik (84 bos locale degeri), 4532 source-only (1136 bos, 4 gercek ek deger, 3392 placeholder). Exact UTF8/raw SHA/control byte ve escape, native offset/ikincil metadata; alias anahtar listeleri tek tabloda. 2 English WAD LCL kopyasi birebir; 80 HOME SDK cok dilli auxiliary alan ayri. python araclar/source_comparison.py ve mevcut dogrula.py HATA 0. Canonical/yama/XML degismedi, orijinal archive/medya kopyalanmadi.

## Düzenlenebilir yerel font ve HOME maskeleri

`varliklar/native_work/plan.json` ve 53 küçük PNG: üç gerçek WMT/CTX oyun fontundaki 26 glif (I8/RGBA8), her iki HOME kopyasında ortak 13 RFNT glifi ve 14 I4 çevrilmiş etiket. Kaynak WMT/CTX SHA, Unicode eşlemesi/GID/metrik, donor piksel SHA, ROI ve yerel biçim; HOME kaynak üye SHA, RFNT metrik/atlas yuvası ve TPL boyut/offset/ROI planı korunur. Yalnız yeni glif ve çevrilmiş etiket kırpımları saklanır; orijinal atlas/arka planlar/medya kopyalanmaz. `python araclar/native_work.py` mevcut doğrulanmış çıktıdan başlangıç çalışma maskelerini tekrar çıkarır (düzenleme sonrası üzerine yazmayın). Normal üreticiler bu PNG/JSON girdilerini okur; bağımsız doğrulayıcı native piksel, metrik, kaynak kontrolü ve korunan tüm alanları denetler. Bellekte yeniden üretimde altı eski çıktı birebir aynı (23.409.997 bayt); `dogrula.py` ve `source_comparison.py` HATA 0. Canonical CSV, yama ve XML değişmedi.

Çeviri tabloları: `ceviri/metin.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.

## 1 Ocak 2027 — kaynak karşılaştırmalı redaksiyon

`ceviri/metin.csv` ID 0–749 (750/1.429 satır) tek tek okundu; anlamı tartışmalı satırlarda American/English ile Fransızca, Almanca, İtalyanca ve İspanyolca eşleşmiş yerel kayıtlar karşılaştırıldı. Boş `french_eu`/`spanish_eu` bankaları kaynak olarak kullanılmadı. 43 Türkçe satır düzeltildi; iki LCL bankasında 87 fiziksel kayıt ve bunların iki gömülü WAD kopyasındaki 87 karşılığı güncellendi. Örnekler: `post-mortem` → deneyin sonuç değerlendirmesi, `splinter group` → ayrılıkçı grup, `Escort Mode/Mission` → Koruma Modu/Görevi, `Bloopers` → Çekim Hataları, süre rekoru ve kontrol talimatları. Kaynak anahtarları, İngilizce metinleri, düğme belirteçleri, ikincil ses işaretçileri ve alias düzeni değişmedi. İki WAD arşivinin önceki yamaya göre yalnız LCL üyesi (0) değişti; HOME, Global font dosyaları, maskeler ve XML birebir aynı. `yama_uret.py` 6 hedef/23.410.148 bayt üretti; `dogrula.py` HATA 0 (1.429 benzersiz, 3.012 fiziksel, 2.600 kaynakla farklı kayıt, 26+26 glif, 28 HOME etiketi), `source_comparison.py` HATA 0 (9.036 eşleşmiş, 4.532 kaynak-only kayıt). Cihaz/Dolphin testi yapılmadı. ID 750–1428 bu redaksiyon turunda incelenmedi.

### Redaksiyonun tamamlanması — ID 750–1428

Kalan 679 satırın tamamı okundu; tartışmalı anlamlar 4 mevcut ek kaynak diliyle karşılaştırıldı. 79 Türkçe satır / 156 fiziksel LCL kaydı ve gömülü WAD karşılıkları düzeltildi. Örnekler: iki satıra bölünmüş Kinetic repliğinde kayıp `hell to pay` tehdidi geri kazandırıldı ve sonraki satırda kişi/zaman anlamı bağlandı; `Boss Rush` için önceki Boss Maratonu adlandırması korundu; tarihler, ses düzeyi, kasa, istatistik etiketleri, resmî hitaplar, `Thicker than Water` deyimi ve kaynak anlamı düzeltildi. Bölgesel kaynaklar arasındaki farklı kontrol/hedef açıklamaları İngilizce kaynaklarına göre korundu. Önceki turla birlikte 1.429/1.429 benzersiz satır okundu, toplam 122 Türkçe satır / 243 fiziksel LCL kaydı ve gömülü kopyaları yeniden düzenlendi. Sadece iki LCL ve iki WAD değişti; önceki WAD'lara karşı yalnız üye 0 farklıdır. Yeni 6 FST hedefi toplamı 23.410.264 bayt; bağımsız `dogrula.py` ve `source_comparison.py` HATA 0 (önceki yerel kapsam ve glif/etiket sayıları aynı). Cihaz/Dolphin testi yapılmadı.
