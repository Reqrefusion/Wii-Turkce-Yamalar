# Donkey Kong Country Returns Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Donkey Kong Country Returns |
| Title ID | `SF8P01` |
| Bölge | PAL |
| WBFS klasörü | `Donkey Kong Country Returns [SF8P01]` |
| Kaynak imaj | `E:\wbfs\Donkey Kong Country Returns [SF8P01]\SF8P01.wbfs` (3408 MiB) |
| Veri dosyası sayısı | 418 |
| Durum | Ana oyun Türkçe yaması üretildi; bağımsız yapısal doğrulama HATA 0. |
| Aday dosyalar | U8 arşivi (.arc): 11, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SF8P01.txt`](../raporlar/dosya-listeleri/SF8P01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SF8P01.xml` ve `riivolution/SF8P01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- 79 özgün Retro PAK v2 arşivi (72 dünya/bölüm arşivi ve 7 ana veri arşivi) tarandı. STRG v3 yerelleştirme tablolarından 679 eşsiz metin ve 8.543 kullanım kaydı çıkarıldı. Tek yetkili CSV tablosunda 679 kayıt bulunur; kaynakla birebir korunması gereken belirteçler dışındaki görünür metinler Türkçeleştirildi.
- PAL sürümünün ENGL ve UKEN dil yuvaları Türkçeleştirildi. UKEN'in farklı satır sonları ve yerel kontrol kodları korundu; diğer sekiz dil aynen bırakıldı.
- 7 eşsiz FONT v5 kaynağı ve 370 font başvurusu doğrulandı. Altı metin fontuna 42 gerçek Türkçe glif eklendi/eksik glifler tamamlandı. Sayısal font, özgün glifler, renk paletleri ve kerning kayıtları korundu.
- PAK v2 kaynak başlıkları, RSHD kaynak tabloları, CMPD zlib verileri ve MD5 değerleri doğrulandı. Yalnızca değişen kaynaklar yerinde yamalandı veya arşiv sonuna eklendi. Diğer kaynakların özgün byte dizileri aynen korundu.
- 75 PAK arşivindeki 6.370 değiştirilen kaynak için **8.698.820 bayt (8,30 MiB)** Riivolution yaması üretildi; tam arşiv kopyaları veya ses/müzik dosyaları dağıtılmaz.
- Bağımsız doğrulama: 679 anahtar, 8.543 kullanım, 7.441 STRG kaynağı, 370 FONT başvurusu, 42 Türkçe glif, 75 PAK, 6.370 değiştirilmiş kaynak: **HATA 0**.

### Üretim ve doğrulama

```powershell
python araclar/cikar.py   # yeni çeviri tablolarını yalnızca ilk kez çıkarır
python araclar/yama_uret.py
python araclar/dogrula.py
```

Kaynaklar salt okunur WBFS'den WIT ile geçici `opencode/wii/SF8P01/pak` ve `opencode/wii/SF8P01/world` dizinlerine çıkarılır. `ceviri/text.csv` tek yetkili çeviri tablosudur; mevcut çevirileri silmeden yalnızca TR alanı düzenlenir. `ceviri/source_refs.json` kaynak referanslarını, `yama/manifest.json` kaynak/çıktı SHA-256 değerleri ve byte aralıklarını içerir.

Dolphin veya Wii üzerinde oynanış/görsel test yapılmadı. Nintendo sistem HOME menüsü ve önceden kaydedilmiş video/görsellerdeki sabit yazılar ana oyun metin yamasının kapsamı dışındadır.

## Riivolution doğrulaması

Disk revizyonu 0 için 75 arşive 2.552 parça uygulanır. Toplam 8.698.820 bayt.
Her başlangıç 4 bayta hizalıdır. Gerekli özgün ön baytlar parçaya dahildir.
Üretim sonrası `araclar/dogrula.py` ile arşivleri, `araclar/font_varliklari.py --check` ile fontları ve parçaları doğrulayın.

Tek dizinden üretim için SF8P01_FILES değişkenini 79 PAK içeren files klasörüne ayarlayabilirsiniz.
Aşağıdaki seçici çıkarma komutu kaynak WBFS'ye yazmaz, yalnız gerekli PAK dosyalarını geçici klasöre çıkarır (yaklaşık 2,18 GB):

```powershell
$src = 'E:\wbfs\Donkey Kong Country Returns [SF8P01]\SF8P01.wbfs'
$dst = Join-Path $env:LOCALAPPDATA 'Temp\opencode\wii\SF8P01\kaynak'
& '../araclar/wit/wit.exe' extract $src $dst --overwrite --files '+/files/**.pak'
$env:SF8P01_FILES = Join-Path $dst 'files'
python araclar/yama_uret.py
python araclar/dogrula.py
python araclar/font_varliklari.py --check
```


## Önceki sürümün denetim kaydı

31.12.2026: varliklar/font/ içinde 6 yerel FONTv5/TXTR C8 çiftinin 42 düzenlenebilir PGM maskesi; özgün/çıktı SHA, kanal, GID/ROI, metrik ve 738 fiziksel FONT/TXTR manifest referansı planlı. Üretici girdileri doğrudan kullanır; 6 çift önceki native çıktıyla byte-exact. Kapsamlı font/seyrek bütünlük kontrolü HATA 0: 75 PAK, 2.628 parça, 8.761.954 B, bütün SHA/XML eşleşmeleri. Ana PAK 143 seyrek parçası yeniden üretimde birebir. Önceki tam kaynak HATA 0; geçici 72 dünya PAK temizlendiği için bugünkü kontrol yeni tam dünya kaynak rekonstrüksiyonu değildir. Yama, çeviri, kaynak E: ve medya değişmedi.

## 01.01.2027 kaynak dillerle dil redaksiyonu

- Yetkili `ceviri/text.csv` dosyasının 1–679 kayıtları ENGL ve mevcut GERM/FREN/SPAN/ITAL ile karşılaştırıldı; belirsiz anlamlarda UKEN, JAPN, KORE, NAFR ve NASP yerel sürümleri de incelendi. 608–610 jenerik kayıtların 804 satırı karşılaştırıldı; ekip isimleri ve özgün satır yapısı korundu.
- 92 tekil TR kayıt düzeltildi. ENGL/UKEN yuvalarında 542 native kayıt konumunda 1.082 metin hücresi değişti. Örnekler: kalp takviyesi → ek kalp; kayıt silme/kopyalama; iskorbüt mürettebatı → hınzır tayfa; kaygan ezmeceler → kayan eziciler; “kan sudan daha yoğun” → kan bağı güçlüdür; “Diddy'yi sallayabileceğinden fazla” → Diddy'nin bile bitiremeyeceği kadar. Yamadaki özgün yer tutucu `[placeholder nunchuk]` bütün kaynak dillerde aynıdır; bu kayıt yeniden özgün değerine döndürüldü.
- UKEN üretici tablosunda noktalama farkı nedeniyle kalmış kaba “defol” metni kaldırıldı; artık aynı kaynak anlamı için yetkili TR kaydı kullanılır. Önceki manifestte olup yeni manifestte olmayacak parçalar SHA-256 ve oyun sınırları doğrulandıktan sonra güvenle temizlenir; bağımsız doğrulayıcı PAK parça kümesinin eksiksiz ve artıksız olduğunu denetler.
- Yerel WBFS'den sadece gerekli 79 PAK yeniden çıkarılıp tam native yeniden üretim yapıldı. 527 STRG kaynağı değişti, özgün yer tutucunun gereksiz 73 STRG yaması kaldırıldı. FONT/TXTR kaynak ve çıktı hash'leri önceki manifest ile birebir aynı. 73 eski manifest parçası doğrulanarak kaldırıldı, bilinmeyen dosyalara dokunulmadı.
- `araclar/yama_uret.py`: 75 PAK / 6.370 kaynak / 2.552 parça / 8.698.820 B. İki tam üretim manifesti byte düzeyinde aynı (SHA-256 `70691bde5dd49011c1708c2e5eb6b57d0ea8c52b043b49fcfa860dcca7098d07`).
- `araclar/dogrula.py`: **HATA 0**, 679 anahtar, 8.543 fiziksel referans, 7.441 STRG kaynağı, 370 FONT başvurusu, 42 Türkçe glif. `araclar/font_varliklari.py --check`: **HATA 0**, 6 native font/doku çifti, 738 manifest referansı ve tam 2.552 parça. Cihaz/Dolphin testi yapılmadı.


### Dolphin 2612 açılış testi

STRG havuzunda her sıra için tüm diller birlikte yazılır. TXTR başlık, palet ve piksel blokları ayrı tutulur. Dolphin 2612 Türkçe başlık ve oyun içi ses menüsüne ulaştı. Tüm bölümler ve gerçek Wii test edilmedi.
