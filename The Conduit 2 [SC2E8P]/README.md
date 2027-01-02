# Conduit 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Conduit 2 |
| Title ID | `SC2E8P` |
| Bölge | USA |
| WBFS klasörü | `The Conduit 2 [SC2E8P]` |
| Kaynak imaj | `E:\wbfs\The Conduit 2 [SC2E8P]\SC2E8P.wbfs` (4120 MiB) |
| Veri dosyası sayısı | 835 |
| Durum | Ana oyun yerelleştirmesi ve Riivolution yaması üretildi; bağımsız yapısal doğrulama HATA 0. |
| Aday dosyalar | U8 arşivi (.arc): 14, font (brfnt/bfn): 6, metin (txt/xml/json/ini): 5, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SC2E8P.txt`](../raporlar/dosya-listeleri/SC2E8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SC2E8P.xml` ve `riivolution/SC2E8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- 495 özgün BGIB GCS arşivi tarandı; 293 arşivde 17.883 yerelleştirme başvurusu ve 3.432 eşsiz anahtar bulundu. 3.416 dolu İngilizce kayıt Türkçeleştirildi; 16 boş kaynak kaydı korundu.
- İngilizce, Fransızca, Almanca, İspanyolca ve İtalyanca metinler yerel orijinal arşivlerden doğrulandı. Yalnız İngilizce oynanış dilindeki metinler Türkçe ile değiştirildi.
- 291 arşivde 16.361 yerel metin başvurusu ve 124 özgün GFX filmi güncellendi. Gömülü GFX fontlarına 750 Türkçe glif eklendi; özgün glif ve Atlas bölgeleri korundu.
- Riivolution sanal disk yolları gerçek FST kök dizinine göre belirtildi. Değişen BGIB öneklerinin byte aralıkları yamalanır; akış verisi, özgün sesler ve diğer dillerin metinleri değiştirilmez.
- Türkçe yama boyutu: 265.951.480 bayt (yaklaşık 254 MiB), tam sıkıştırılmış öneklerin 485.550.080 baytlık sürümünden %45 daha küçük.
- Kaynakların SHA-256 değerleri ve kayıt sayıları `ceviri/source_refs.json`, yama parçalarının değerleri `yama/manifest.json` içinde bulunur. Yetkili çeviri girdileri `ceviri/parcalar/ana.csv` ve `ceviri/parcalar/ek.csv` dosyalarıdır.
- Bağımsız doğrulama: 3.432 anahtar, 17.883 yerel başvuru, 16.361 değişen başvuru, 124 GFX, 750 ek glif ve 2.319.291.904 bayt değişmeden kalan akış verisi: **HATA 0**.

### Üretim ve doğrulama

```powershell
python araclar/yama_uret.py
python araclar/dogrula.py
```

Özgün `.gcs` dosyaları varsayılan olarak yerel geçici WIT çıkarım klasöründen okunur. Başka bir kaynak klasörü için her iki komutta `--source` parametresi kullanılır. Yama üretimi C++ BGIB sıkıştırıcı için mevcut g++ derleyicisini kullanır; ROM kaynağı salt okunurdur.

Dolphin veya gerçek Wii üzerinde görsel/oynanış testi yapılmadı. Nintendo sisteminin HOME arayüzü bu ana oyun yerelleştirmesinin kapsamı dışındadır.


Çeviri tabloları: `ceviri/parcalar/ana.csv`, `ceviri/parcalar/ek.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.

## Riivolution doğrulaması

Disk revizyonu 0 için 291 arşive 522 parça uygulanır. Toplam 265.951.480 bayt.
Her başlangıç 4 bayta hizalıdır. Gerekli özgün ön baytlar parçaya dahildir.
Üretim sonrası `araclar/dogrula.py` ile arşivleri, `araclar/font_varliklari.py --check` ile fontları ve parçaları doğrulayın.

495 GCS içeren klasörü üretim ve doğrulamada --source ile belirtin. Font kontrolü için SC2E8P_FILES aynı klasörü gösterebilir.

## Önceki sürümün denetim kaydı

31.12.2026: varliklar/font/ içinde 124 GFX / 750 düzenlenebilir yerel L PNG glif maskesi, kaynak raw/GFX/atlas SHA, native font kimliği, advance/bounds, ROI ve origin planı. Üretici maskeleri kullanır; 58 özgün font BGIB öneki, 124 GFX ve atlas çıktısı byte-exact. Font ve tüm mevcut seyrek bütünlük denetimi HATA 0: 291 GCS / 522 parça / 265.950.416 B, tüm SHA/XML eşleşmesi. Önceki tam kaynak HATA 0; bugünkü denetim yeni 2,3 GB akış verisi rekonstrüksiyonu değildir. Yama, çeviri ve medya değişmedi.

## Bilek kayışı ekranları

Dört İngilizce kayış ekranı 99_90.gcs içindeki altışar parçalı CMPR dokulardadır. araclar/kayis.py bunları yama_uret üzerinden çizer; yalnız bu arşivi yenilemek için: python -X utf8 araclar/kayis.py --kaynak <99_90.gcs>
