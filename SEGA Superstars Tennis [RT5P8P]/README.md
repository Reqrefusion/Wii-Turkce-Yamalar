# SEGA Superstars Tennis Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | SEGA Superstars Tennis |
| Title ID | `RT5P8P` |
| Bölge | PAL |
| WBFS klasörü | `SEGA Superstars Tennis [RT5P8P]` |
| Kaynak imaj | `E:\wbfs\SEGA Superstars Tennis [RT5P8P]\RT5P8P.wbfs` (1922 MiB) |
| Veri dosyası sayısı | 17 |
| Durum | Üretildi — 14.284 çalışma zamanı metni, native font / HOME / güvenlik uyarısı ve 101 PAC girdisi; HATA 0. |
| Aday dosyalar | metin (txt/xml/json/ini): 1, PAC/PTH arşivi: 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RT5P8P.txt`](../raporlar/dosya-listeleri/RT5P8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RT5P8P.xml` ve `riivolution/RT5P8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Orijinal 1.943.310.336 baytlık `RESOURCE.PAC` dosyasındaki 4.526
indeks kaydı çözüldü. `TEXT` öbekleri UTF-8, hash kimliği ve 16 bayt
tabanlı işaretçiler içerir; PAL ve ikinci İngilizce varyantlar ile gömülü
ekran metinleri ayrı ayrı ele alınmıştır. Diğer oyun dilleri, oyun mantığı
ve ses/müzik kaynakları değiştirilmez.

## Teknik çeviri ve üretim

- `ceviri/metin.csv`: 1.697 tekil metin, 14.274 çalışma zamanı kaydı.
  10.015 çalışma zamanı metni değiştirildi. Sayı, isim, platform kodları,
  oyun/müzik eseri başlıkları ve gerçek yer tutucular korunur.
- 56 İngilizce metin arşivi ve ana tablodan dinamik olarak getirilen mini
  oyun metinleri için 32 ek İngilizce font şablonu işlenir.
- PTEX iki düzlemli yapıdadır: GX CMPR renk düzlemi ve GX I4 alfa düzlemi.
  Yeni Türkçe glifler için ek atlaslar oluşturulur; FONT işaretçileri, kod
  haritaları ve tüm özgün glif kayıtları tutulur. Sayı/simge ağırlıklı
  fontlar değiştirilmez. Metin fontlarına 5.712 yeni glif kaydı (Türkçe
  karakterler ve kullanılan eksik harfler dahil) eklendi. Kaynakta bulunan
  aynı aile glifleri kopyalanır; mevcut olmayan harfler için eşleşen
  kaynak renk ve metriklere göre gerçek glif üretilir.
- Yama, 72 KiB `RESOURCE.PAC.index` ve arşivin son hizalı bölgesine
  yerleştirilen yaklaşık 23 MB `RESOURCE.PAC.tail` dosyalarından oluşur.
  Eski arşiv içeriğinin tamamı kopyalanmaz. Özgün kaynak SHA-256 ve
  çeviri tablolarının SHA-256 değerleri denetlenir.

Üretim ve bağımsız doğrulama (Windows, Python 3 ve Pillow):

```powershell
python -X utf8 -B ..\araclar\wii_cek.py --id RT5P8P --kural "+/files/RESOURCE.PAC" --yeniden
python -X utf8 -B araclar/yama_uret.py
python -X utf8 -B araclar/dogrula.py
```

`araclar/format.py` gerçek PAC ve TEXT öbeklerini, `font.py` PTEX/FONT
biçimlerini okur ve üretir. CSV dışa aktarma işlemi mevcut çeviriyi ezmez.
Bağımsız doğrulama hem kaynak indeksini hem yeni arşiv konumlarını, hash
ve kontrol kodlarını, aynı kalan glifleri ve yeni atlas verilerini denetler.

Bağımsız doğrulama: 14.274 çalışma zamanı metni, 1.697 tekil kayıt,
10.015 değişen metin, 5.712 yeni glif ve 88 arşiv girdisi: **HATA 0**.
Fiziksel Wii veya Dolphin çalışma zamanı testi yapılmamıştır. Kalan
gömülü oyun raster yazıları ve video bu ana oyun metin yamasının kapsamında değildir. İngilizce dil seçeneğini kullanın.
Disk imajı veya tam oyun dosyası dağıtılmaz.

## Wii HOME menüsü (30.12.2026)

- Orijinal RESOURCE.PAC içinde dört UTF-16BE HOME dil tablosunun yalnızca
  İngilizce sütunları çevrildi: 16 fiziksel uyarı (4 farklı tablo konumu).
- Standart İngilizce HOME U8 (638df10e) ve Kullanım Kılavuzu düğmeli
  İngilizce U8 (7e4b2def) kaynak içerik hashleriyle tanımlandı.
  29 fiziksel I4 yazı dokusu (14 + 15), 8 P1–P4 simgesi aynen
  ve her iki RFNT fontuna 13 yeni glif (toplam 26). Eski 108'er
  glif, konum ve metrikleri; diğer 172 U8 üyesi aynen korundu.
- İngilizce dışındaki tüm dil arşivleri ve ses/müzik/video girdileri
  değiştirilmedi. Önceki 88 yama arşiv girdisi ve 22.073.344 baytlık
  eski kuyruk öneki birebir aynı.
- Düzenlenebilir `ceviri/home.csv` ve `ceviri/home_labels.csv`;
  biçim işlemleri `araclar/home_native.py` ve bağımsız doğrulama
  `araclar/home_native_dogrula.py`. Mevcut ana üretici ve doğrulayıcı
  üzerinden çalışırlar.
- 94 PAC girdisi; 73.728 bayt indeks + 23.101.440 bayt kuyruk
  = 23.175.168 bayt, iki gerçek disk aralığı: **HATA 0**.
  Wii/Dolphin çalışma zamanı testi yapılmadı.

## Native Wii bilek kayışı uyarıları ve geç İngilizce yasal ekran (30.12.2026)

- RESOURCE.PAC'in 14 bağımsız PTEX girdisi içinde 28 yerel güvenlik ekranı doğrulandı. İlk 5 PAL ve sonraki İngilizce US varyantları yerleşim ve görsel içerikle ayırt edildi. İngilizce 6 PAC girdisindeki 12 resim (8 tekil; 640×360 ve 640×480, native GX RGBA8/CMPR) Türkçeleştirildi. 16 tekil/24 fiziksel metin bölgesi, 164.830 fiziksel RGBA8 pikseli ve 14.010 CMPR 4×4 bloğu değişti. Özgün el/kumanda/ok çizimleri, Nintendo işareti, metin alanları dışındaki tüm baytlar ve diğer dil kaynakları birebir. 8 tekil çıktı görsel incelendi.
- Uzak PAC girdisi 0bc4f552'nin TEXT içeriği 7544ca86 İngilizce yasal ekranla byte-exact; önceki çeviri eşleri kendi özgün font atlasında uygulandı. 10 fiziksel kayıt eklendi, 38 yeni glif; kaynak font üyeleri ve medya değişmedi.
- Düzenlenebilir `ceviri/native_warning.csv`, `araclar/native_extra.py` ve `araclar/native_extra_dogrula.py` ana üretici/doğrulayıcıya entegre edildi. Önceki 94 PAC girdisi ve 23.101.440 baytlık eski kuyruk öneki birebir; 7 giriş sona yerleştirildi. Tam kaynak tablosu 1.697 tekil / 14.284 fiziksel çalışma zamanı metni, 10.025 farklı çeviri, 5.750 yeni glif, 101 PAC girdisi. İndeks + kuyruk toplam 32.428.032 bayt, HATA 0. Diğer diller/ses/müzik/video ve kaynak E: diski korunur. Cihaz/Dolphin testi yapılmadı.


## Kaynak karşılaştırmalı redaksiyon (31.12.2026)

- 35 tekil Türkçe metin, 16 ayrı PAC girdisinde 438 fiziksel kayıt. İngilizce kaynak metinler ve aynı konumlu Fransızca/Almanca karşılıklar özgün PAC'ten doğrulandı. Servis karşılama, kort türü, aşırma ve vole, taraf değişimi, puan ve sıralama, halka/mini oyun görevleri, ödül ve kayıt uyarıları doğal ve tutarlı Türkçeye getirildi. Kontrol belirteçleri ve diğer alanlar korundu.
- Mevcut CSV tablosu ve ana üreticiyle tüm 101 PAC girdisi yeniden üretildi. 1.697 tekil / 14.284 fiziksel metin, 10.025 çevrilmiş kayıt, 5.750 yeni glif. Font karakter kümesi ve diğer dil, ses, müzik, video kaynakları değiştirilmedi.
- 73.728 bayt indeks + 32.354.304 bayt kuyruk = 32.428.032 bayt, 2 disk aralığı. Bağımsız `araclar/dogrula.py`: **HATA 0**. Cihaz/Dolphin testi yapılmadı.

## Native ortak sahne etiketleri (31.12.2026)

- PAC 4.526 giriş ve 75 `INFO/PTEX/.../SCNE` zinciri envanterlendi. 887 scene dokusu / 743 kimlik; 130 geniş tekil doku adayından 115 CMPR, CMPR+I4 veya RGBA8 doku çözümlenerek görsel incelendi. Marka/logo, dekoratif paneller ve 14 bağımsız güvenlik ekranı girdisinin İngilizce dışındaki kopyaları değiştirilmedi.
- 3 gerçek sıradan ortak arayüz etiketi: `NICE`→`GÜZEL` (37c4721b/b00ed0c1, 34×9), `LIVE`→`CANLI` (8956964d/a53e701f, 83×27), `REPLAY`→`TEKRAR` (8956964d/64af8c0c, 103×25). Özgün CMPR+I4 alfa, mantıksal ve depolama boyutları, doku kimlikleri, UV ve bütün sahne/animasyon verisi aynen; yalnız üç standalone metin doku payloadı değişti. Gerçek sparse çıktıdan üç etiket görsel karşılaştırıldı.
- Düzenlenebilir `ceviri/scene_ui.csv`, oyun-yerel `araclar/scene_ui.py` ve bağımsız `scene_ui_dogrula.py` normal üretici zincirine bağlı. `--scene-ui-only` sağlam eski kuyruk önekini birebir koruyarak iki PAC girdisi ekler. Tam doğrulama: 103 PAC girdisi, 14.284 fiziksel metin, 10.025 çeviri, 5.750 glif; 73.728 B indeks + 32.518.144 B kuyruk = 32.591.872 B, HATA 0. Diğer kaynak dosyaları, ses/müzik/video ve E: diski değişmedi; Wii/Dolphin testi yapılmadı.

## Native kaynak dil arşivi

varliklar/source_comparison/ 27 tam hash-key tuple grubu, 49.959 hizalanmis fiziksel kaynak satiri ve 336 kaynak-only sablon satiri; 6.535 tekil orijinal metin SHA, birebir native key/ordinal/pointer/belirtec kaniti. EN 14.284; FR/DE/IT/ES her biri 7.137 kaynak-slot satiri; 2.105 reserved placeholder ve 5.022 eslesik ama dil kimligi kanitlanmamis varyant ayri tutuldu. ALT1..4 sabit dil sutunlari degil: 5.001 kaynak eslesmesi, 1.787 bos, 0 uyusmazlik; 80 coklu dil adayi korunur. python araclar/source_comparison.py HATA 0; mevcut dogrula.py 103 PAC girdi ve 14.284 runtime HATA 0. Canonical CSV/yama degismedi.

31.12.2026: varliklar/native/ içinde 5.750 fiziksel PTEX/FONT glif için 2.581 içerik tekil RGBA maske, iki HOME U8 için ortak 13 RFNT PGM (26 fiziksel), 15 HOME I4 etiket maskesi (29 fiziksel), 16 safety CMPR/RGBA8 ROI (24 fiziksel), 3 sahne ROI. Kaynak SHA/native kayıt/ROI/metrik ve 3.595 gerçek donor kaynak kanıtı planlı; önceki gerçek Arial fallback stil referansları ayrı belirtilir. Normal üretici girdileri kullanır. Kaynak arşiv yeniden çıkarılmadı; mevcut yama/çeviri/medya değişmedi.

Varsayılan maske tabanlı tam üretim disk yazmadan doğrulandı: 73.728 B indeks + 32.518.144 B kuyruk, 103 manifest girdisi öncekiyle byte-exact. Kuyruk SHA256 289109eba4b97cab3b2c5e4436354ddac9bd6b8f104169762dcf1ec21316bbac, indeks SHA256 580fa19d47f9d46ecbac4969e8b8bd2955afd9ac2ecdf6fbc4b7decf7411ba56. Bağımsız tam HATA 0 ve 3.595 kaynak donor kanıtı HATA 0.
