# Red Steel 2 Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Red Steel 2 |
| Title ID | `RD2X41` |
| Bölge | EURO |
| WBFS klasörü | `Red Steel 2 [RD2X41]` |
| Kaynak imaj | `E:\wbfs\Red Steel 2 [RD2X41]\RD2X41.wbfs` (3234 MiB) |
| Veri dosyası sayısı | 291 |
| Durum | Kısmi — İngilizce ana metin/UI/MotionPlus ve Türkçe font; raster/video kapsam dışı. |
| Aday dosyalar | U8 arşivi (.arc): 13, font (brfnt/bfn): 12, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RD2X41.txt`](../raporlar/dosya-listeleri/RD2X41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RD2X41.xml` ve `riivolution/RD2X41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

### Türkçe yama kapsamı (İngilizce etkin dil)

Wii konsol dilini **English** yapın; Riivolution menüsünde Türkçe metin
seçeneğini açın. Menü, oyun içi görevler, eğitimler ve diyalog/altyazılar
orijinal İngilizce dil paketindeki zamanlama ve düğme işaretleri korunarak
Türkçeleştirilmiştir.

- `ceviri/metin.csv`: 1.491 benzersiz anahtar, 18 ABE üyesinde 1.995
  kaynak metin kaydı. Yerel FR/DE/IT/ES/NL karşılıkları mevcut olduğu
  ölçüde tabloda yer alır.
- `ceviri/ui.csv`: 332 benzersiz MAGMA arayüz metni (606 kullanım).
- `ceviri/motionplus.csv`: MotionPlus oynatıcı içinde gömülü İngilizce
  BMG'nin 153 kaydı, 24 dolu metin. INF1 ofsetleri ve DAT1 metni yeniden
  oluşturulur, özgün BMG boyutu ve MID1 korunur.
- 7 MAGMA yazı tipi tablosunda 12 Türkçe glif; 5 atlas veri ve 5 atlas
  meta kaynağı yeniden üretilir. Gerçek iki İngilizce MotionPlus BRFNT
  yazı tipinde özgün glifler korunur, eksik harfler aynı oyunun yerel
  font ailesinden alınır ve 12 Türkçe glif eklenir.

Özgün `RS2.bbf` ABE v4 arşivinde 9.197 üye vardır. LZO1X blokları
262.140 bayt boyutunda açılır; depolama boyutu özgün
`max(164, açılmış_boyut + 64)` kuralını korur. Yalnız 42 üye güncellenir:
dizin ofset/boyut alanları değiştirilir, yeniden sıkıştırılmış üyeler
dosya sonuna eklenir. Özgün dosya ve değişmeyen 9.155 üye korunur.
Fiziksel arşivin tamamı dağıtılmaz; Riivolution dizin/son-ek parçaları
yaklaşık 23 MB'tır.

Bu metin yaması, önceden çizilmiş TPL ekran görsellerini, BIK/MOC5
video görüntülerini, seslendirmeleri ve jenerik isimlerini/rollerini
yeniden işlemez. Özgün İngilizce video ve ses dosyaları korunur.
Statik native doğrulama yapılmıştır; fiziksel Wii/Dolphin oyun içi
çalıştırma henüz doğrulanmamıştır.

### Yeniden üretim

Yerel WBFS imajı salt okunur girdidir. Özgün kaynakları paylaşmayın.
Depo kökünden, Python ve yerel WIT ile yalnız gerekli dosyaları çıkarın.
Aşağıda PowerShell için geçici hedefler gösterilmiştir:

```powershell
$rd = Join-Path $env:LOCALAPPDATA 'Temp\opencode\wii\RD2X41'
python araclar/wii_cek.py --id RD2X41 --hedef "$rd/kaynak" --kural "+/files/RS2.bbf" --kural "+/files/sys/mpls_movie/font/*"
python araclar/wii_cek.py --id RD2X41 --hedef "$rd/motionplus" --kural "+/files/sys/mpls_movie/font/en/*" --kural "+/sys/fst.bin"
python araclar/wii_cek.py --id RD2X41 --hedef "$rd/motionplus_ui" --kural "+/files/sys/mpls_movie/player.dol"
```

Python modülleri: `lzo` (python-lzo) ve `Pillow`, ayrıca deponun ortak
BRFNT üreticisi. Oyunun klasöründe çalıştırın:

```powershell
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

Doğrulayıcı gerçek WIT FST kayıtlarından disc yollarını ve dosya
boyutlarını okur. WIT'in `DATA/files` dizini çıkarım köküdür; Riivolution
disk yolları bu öneki içermez:
`/RS2.bbf`, `/sys/mpls_movie/player.dol`,
`/sys/mpls_movie/font/en/wbf1_mp.brfnt`,
`/sys/mpls_movie/font/en/wbf2_mp.brfnt`.
Dizin, son-ek, UTF-16 kayıtları, anahtarlar, kontrol işaretleri ve
kaynak font glifleri bağımsız olarak test edilir. Doğrulama sonucu
`HATA 0` olmalıdır.


HOME yerel Türkçe: 8 uyarı/14 I4 etiket/4 yeni RFNT glifi; 8 disk hedefi23.648.009B. --home-only HATA 0, 5 eski dosya ve XML aralıkları SHA256 birebir; büyük özgün ABE yeniden çıkarılmadı, eski ana yama doğrulaması korunur. Cihaz testi bekliyor.

## Wii güvenlik ekranları: standart ve MotionPlus

`logos/strap/noa/strap_en_*.tpl` ve `logos/strap/noe/strap_en_*.tpl` içindeki 16 gerçek İngilizce FST hedefi (sekiz tekil RGB5A3 görüntü, sekiz SHA256 birebir bölgesel kopya). 4:3/16:9, MotionPlus etkin/etkin değil ve iki ekran. 16 tekil/32 fiziksel metin bölgesinde 185.850 tekil/371.700 fiziksel piksel değişti. Bilek kayışı, oyun alanı, kılıf, bağlantı kancası ve MotionPlus bağlantı kapağı uyarıları Türkçeleşti. 708 tekil sıcak tonlu özgün kenar pikseli dahil dış çizimler, Nintendo simgesi ve tüm hedef dışı native baytlar korundu. Sekiz native önizleme incelendi. `python araclar/yama_uret.py --system-only` ve `python araclar/dogrula.py --system-only` önceki ABE/MP/HOME sekiz dosyayı ve XML düğümlerini tam hash ile korur; yeni ABE doğrulaması için büyük kaynak yeniden çıkarılmadı. Sistem bağımsız HATA 0, cihaz testi yapılmadı.

## Kayıt ve donanım gereksinimi görsel denetimi

- `logos/save/noa|noe/save_en_MP_0.tpl` ve `logos/required/noa|noe/required_en_MP_0.tpl`: iki tekil, dört fiziksel 854×480 CMPR ekran, NOA/NOE eşleri SHA256 birebir. Gerçek kayıt ve donanım uyarısı yazıları alttaki geniş soluk özgün oyun logosuyla örtüşmektedir. 16 yerel kaynak varyantıyla yapılan 4×4 native blok karşılaştırmasında antialias metin altında tüm logo alanının birebir geri kazanıldığı doğrulanamadı (180 yoğunluk eşiğinde 1.163/609 aday blok içinde 37 blokta iki eş temiz verici yok; 190 eşiğinde 131 blokta hiç uygun temiz verici yok). Logo/artwork hasarını önlemek üzere ekranlar değiştirilmedi.
- Dört NAND TPL (BatteryCritical, BatteryLow, nand, save) yalnız pil/kayıt simgesi, marka ve karakter artwork içerir; çevrilecek düz metin yok. Önceki 7 MAGMA ve 2 MotionPlus fontunun kapsamı değişmedi. Oynanış kontrolleri, dövüş önerileri, diğer diller, müzik/ses/video değiştirilmedi. `dogrula.py --system-only` HATA 0: önceki 24 FST düğümü/çıktısı ve HOME/STRAP doğrulamaları korunur, büyük ABE tekrar çıkarılmadı.

## Menü ve kayıt metni redaksiyonu (31 Aralık)

Gerçek yerel ABE kaynak kayıtları ile karşılaştırılan 13 sıradan menü, kayıt ve altyazı tercihi ifadesi (15 fiziksel MAGMA kullanımı) doğal Türkçe açısından düzeltildi. Kontrol belirteçleri, diğer metinler, font parçaları, MotionPlus ve HOME/STRAP çıktıları birebir korundu. 24 fiziksel Riivolution parçası, toplam 35,138,407 bayt; tam bağımsız native doğrulama ve --system-only HATA 0. Fiziksel Wii/Dolphin testi yapılmadı.


### Native font/görsel düzenlenebilir varlıklar (31 Aralık)

varliklar/magma_font/ içinde REG/HD iki özgün atlasın altı ayrı yeni glifi (12 gerçek RGB PNG), kaynak MAGMA font kayıtlarının 30 bayt metric/donor alanları ve native CMPR mip bloklarının yalnız oluşturulan alt atlas alanındaki farkları saklanır. Aynı görüntülerde boş arka plan native olarak yeniden üretilir; değiştirilmemiş glifler için orijinal yamanın gerçek CMPR blokları okunur. PNG değiştirilirse yalnız ek atlas alanı ve zorunlu küçük mip bloğu yeniden kodlanır. Eski kaynak atlas/diğer kaynak öğeleri korunur, orijinal ABE ve medya depoya kopyalanmaz.

varliklar/sdk_native/ içinde MotionPlus iki RFNT'nin 51 gerçek yeni glifi (27/24), 27 gerçek yerel dil/komşu font donor kaydının kaynak SHA ve glif/ölçü kanıtı, dört HOME RFNT glifi, 14 HOME I4 etiketi ve 16 RGB5A3 native kelime metin ROI (32 fiziksel) saklanır. MotionPlus hedef RFNT metadata iskeleti mevcut byte değerlerinden çıkarılmıştır; tüm eski atlas kaynak dosyadan okunur ve yalnız ek glif pikselleri yazılır. 708 özgün sıcak tonlu strap kenar pikseli korunur.

Normal üreticiler düzenlenebilir maskeleri okur. python -B araclar/magma_assets.py, python -B araclar/sdk_assets.py, python -B araclar/yama_uret.py --check yazmadan gerçek 24 payload/XML byte-birebir ve tam python -B araclar/dogrula.py HATA 0; ABE 42/9197 öğe, 17 font kaynağı, MotionPlus iki RFNT 12/12 Türkçe, 16 strap fiziksel hedef. Canonical çeviri, mevcut yama, kaynak disk ve medya değişmedi. Cihaz testi yapılmadı.

## Yükleme ipuçları (02.01.2027)

`logos/Splash/Tips_en_0…12.tpl` resimlerindeki İngilizce ipuçları `araclar/ipucu_ekranlari.py` ile
Türkçeleştirilir (yazı tipi Consolas, özgündeki gibi eş aralıklı küçük büyük harf). `yama_uret.py`
bunları yamaya kendisi ekler; yalnız önizleme için `--onizleme <klasör>` kullanılır.
`Tips_en_13` (“THE END” el yazısı çizimi) olduğu gibi bırakıldı: benzer bir yazı tipi yok.
Oyunda henüz görülmedi (ipuçları bölüm yüklenirken çıkar).
