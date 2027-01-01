# Avatar: The Legend of Aang - Into the Inferno Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Avatar: The Legend of Aang - Into the Inferno |
| Title ID | `RV9P78` |
| Bölge | PAL |
| WBFS klasörü | `Avatar 09 [RV9P78]` |
| Kaynak imaj | `E:\wbfs\Avatar 09 [RV9P78]\RV9P78.wbfs` (1824 MiB) |
| Veri dosyası sayısı | 533 |
| Durum | Kısmi - tüm yerel İngilizce STR/SUB ve HOME metinleri, Türkçe glifler; HATA 0. Görsel/video kapsamı ve cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 11, metin (txt/xml/json/ini): 4, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RV9P78.txt`](../raporlar/dosya-listeleri/RV9P78.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RV9P78.xml` ve `riivolution/RV9P78/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Türkçe yama kapsamı

- Normal ve geniş ekran için 30 İngilizce `Data/*_en_*.pak` arşivindeki 348 STR üyesi işlenir: 28 ayrı kaynak dosya adı, 920 tekil metin, 14.358 fiziksel kayıt, 13.774 değişen kayıt. Almanca ve Hollandaca karşılıklar çeviri tablolarında tutulur. Doğrudan yazı gerektirmeyen denetim/sayı kayıtları korunur.
- `boot_en_normal.pak` ve `boot_en_wide.pak` içindeki 20 SUB dosyasının 79 satırı (iki ekran modu nedeniyle 158 fiziksel satır) işlenir. Zaman ve süre alanları, CRLF, sayısal eğitim referansları ve ses bağlantı bilgileri korunur; ses/müzik/video yeniden kodlanmaz veya değiştirilmez.
- `formal`, `formal_big` ve `polo` g4rc yazı tiplerinin normal/geniş ekran çeşitleri toplam 90 kopyada 12 Türkçe özel harfi kapsar. Mevcut altı harf ve kaynak glifler korunur; eksik ĞğİıŞş, orijinal RGB5A3 atlasının ikinci sayfası genişletilerek hazırlanır. Orijinal atlas pikselleri, koordinatlar, sayfa bayrakları, metrikler, diğer doku kaynakları ve ses bağlantıları korunur.
- HOME menüsünde `home.csv` / `home_nosave.csv` toplam sekiz uyarı satırı, 14 İngilizce bitmap etiket ve bunlara gereken font glifleri çevrilir. Diğer diller, yazı olarak erişilemeyen görseller, açılış logosu ve video içerikleri değişmeden kalır.
- Yerel PAK v2 kayıtları big-endian, STR tabloları little-endian ve UTF-8'dir. Riivolution sonucu yalnızca indeks bölgesi, sona eklenen değiştirilmiş zlib/ham üyeler ve gerekli HOME kaynaklarından oluşur. Orijinal arşivdeki diğer veriler kopyalanmaz/değiştirilmez.

## Yerel üretim ve doğrulama

WIT ile sadece gerekli kaynaklar geçici klasöre çıkarılır; WBFS'ye yazılmaz:

```powershell
$iso = "E:\wbfs\Avatar 09 [RV9P78]\RV9P78.wbfs"
$dest = "$env:LOCALAPPDATA\Temp\opencode\wii\RV9P78\source"
wit extract $iso --dest $dest --files "+*_en_*.pak" --overwrite
wit extract $iso --dest $dest --files "+*/Data/boot.pak" --overwrite
wit extract $iso --dest $dest --files "+*_de_normal.pak" --overwrite
wit extract $iso --dest $dest --files "+*_nl_normal.pak" --overwrite
wit extract $iso --dest $dest --files "+*Homebutton2/home*.csv" --overwrite
wit extract $iso --dest $dest --files "+*Homebutton2/homeBtn_ENG.arc" --overwrite
python -X utf8 -B araclar/yama_uret.py
python -X utf8 -B araclar/dogrula.py
```

Üretim için Python, NumPy ve Pillow kullanılır. `metin_parcala.py` yerel metinleri çıkarır, mevcut çeviri tablolarını ezmez. `dogrula.py` 30 PAK'ın bağımsız seyrek görünümünü kurar, 544 üyenin indekslerini ve bütün kaynak dizelerini, kontrol simgelerini, altyazı zamanlarını, eski/yeni atlas gliflerini ve HOME verilerini karşılaştırır. Son doğrulama: **HATA 0**, 474 taşınan PAK üyesi, 63 parça / 5.576.256 bayt (XML hariç). Wii/Dolphin çalışma testi henüz yapılmadı.

### Wii güvenlik ekranları (RCB/CMPR)

Önceki STR/SUB, font ve HOME yamalarına ek olarak oyun içi açılışta kullanılan dört özgün İngilizce bilek kayışı uyarısı (A/B, normal/geniş ekran) Türkçeleştirildi. Ortak boot.pak ve iki İngilizce boot PAK içindeki 12 fiziksel RCB kopyası, 8 özgün metin bölgesi. Yerel 1024×512 CMPR türü ve 80 baytlık başlık aynen korunur. Resimler, oklar, Nintendo logosu ve bölge dışındaki bütün sıkıştırılmış piksel blokları, PAK metaverileri, diğer dil kayıtları ve medya baytları değişmemiştir. Önceki 63 yama parçası bağımsız olarak geri kurulup SHA-256 ile doğrulanır; iki İngilizce boot PAK'ın mevcut ek verileri aynen korunur.

`ceviri/strap.csv` düzenlenebilir. Üç kaynak boot PAK mevcutken:

```powershell
python -X utf8 -B araclar/yama_uret.py --strap-only
python -X utf8 -B araclar/dogrula.py --strap-only
```

Tam üretim ve doğrulama yolları da güvenlik ekini kapsar. Önceki STR/SUB/HOME yama tabanı değişirse `araclar/strap_baseline.json` yeni doğrulanmış tabana göre yenilenmelidir; SHA-256 uyuşmazlığı güvenlik üretimini durdurur. Güvenlik eki doğrulaması: **HATA 0**, 13.059 değişen CMPR makroblok (12 fiziksel kopyada); toplam **65 parça / 5.940.800 bayt** (XML hariç). Dört görsel önizleme kontrol edildi. Tam eski kaynak seti yeniden çıkarılmadı; önceki 63 parça birebir doğrulandı. Wii/Dolphin çalışma testi yapılmadı.


### Uçuş HUD büyük yazı tipi (30.12.2026)

- 20_flying_en_normal.pak ve 20_flying_en_wide.pak kaynaklarında daha önceki üç yazı tipinden ayrı olan formal_big_large.rcb saptandı. Bu yazı tipi Uçuş Okulu'nun büyük ekran metinlerinde kullanılan çok sayfalı atlası içerir. Türkçe BAŞLA!, BİTİŞ! gibi metinler için gerekli ĞğİıŞş her iki kopyada eksikti.
- Normal ekranın dört, geniş ekranın üç kaynak RGB5A3 glif sayfası artık kaynak kimlikleriyle çözümlenir. İkinci atlas 256×128'den 256×256'ya genişletildi; 203 eski glif kaydının tamamı aynı, iki font da 209 glife ulaştı (12 Türkçe özel harfin tamamı). Önceki kaynak pikselleri, diğer glif sayfaları, düğme simgeleri, paletler ve metrikleri korunur.
- ceviri/flying_font.csv kaynak ve önceki yama SHA-256 değerlerini, glif hedeflerini içerir. Tam üretim yolu iki fontu da kapsar. Yalnız iki uçuş PAK kaynağı hazırken yama_uret.py --flying-font-only yeniden üretir; dogrula.py --flying-font-only bağımsız kontrol eder. Üç boot PAK da hazırken dogrula.py --strap-only iki katmanı birlikte doğrular. Güvenlik tabanı yalnız dört yeni uçuş indeks/ek özetiyle ve iki XML uzunluğuyla güncellendi; önceki dört uçuş yama parçası bayt düzeyinde geri kurulup ayrıca doğrulanır.
- FLYING FONT HATA 0: iki kaynak font, 12 yeni glif kaydı; 184.320 bayt ek veri. Her iki PAK'ın tam üretimi yeni parçalarla birebir aynı. Önceki 90 font kopyasına ek olarak toplam 92 kopyada Türkçe 12 özel harf bulunur. Diğer 61 parça aynı; güvenlik doğrulaması HATA 0, 65 parça / 6.125.120 bayt. Gliflerin normal ve geniş ekran görsel önizlemesi incelendi.
- Ana menü, boot ve uçuş/dünya haritası kaynakları ayrıca görsel metin açısından incelendi; orijinal logo ve sanat varlıkları değiştirilmedi. Ses, müzik ve video aynı kaldı. Cihaz testi bekliyor.

## 30.12.2026 kaynak dillerine dayalı metin redaksiyonu

- Almanca/Hollandaca yerel karşılıklarıyla 19 normal arayüz ve sıradan diyalog metni iyileştirildi. Önceki yamaya göre 30 İngilizce PAK içindeki 92 STR üyesinde 488 fiziksel değer değişti; diğer 13.870 fiziksel değer, bütün SUB dosyaları, font/grafik üyeleri, HOME ve güvenlik görselleri bayt düzeyinde aynı. Ses/müzik/video ve diğer diller değiştirilmedi.
- Tam üretici eski güvenlik ve uçuş fontu katmanlarını önce bağımsız doğrular, yeni kaynak metni üretildikten sonra 63 temel parça hashlerini ve uçuş fontu ön ekini kaynak üzerinden tekrar hesaplar. Böylece düzenlenmiş CSV ile yeniden üretim eski sabit hash engeline takılmaz; kaynak uyarı/glif hashleri ve bağımsız doğrulama korunur.
- Tam HATA 0: 920 tekil /14358 fiziksel /13774 kaynak-farklı STR, 158 SUB /140 kaynak-farklı, 92 font/12 Türkçe harf, 544 PAK üyesi/476 taşınan. 65 parça 6.125.120 B. 62 küçük PAK kaynağı (23.285.760 B) yeniden çıkarıldı; disk imajına yazılmadı. Cihaz testi yapılmadı.

## 31.12.2026 kaynak dilli metin redaksiyonu

- Yerel İngilizce STR anahtarları ile Almanca ve Hollandaca karşılıklar yeniden karşılaştırıldı: 920 tekil kayıt, 14.358 fiziksel değer. 76 tekil arayüz ve diyalog çevirisi (700 fiziksel değer) doğal Türkçe, karakter hitapları, mekân ve yükseltme terimleri, ekran uyarıları ve cümle akışı bakımından düzeltildi. Beş İngilizce kaynak altyazı metni (10 fiziksel kayıt) ayrıca redakte edildi; zaman kodları sabit.
- Önceki yamanın gerçek PAK üyeleri byte düzeyinde çözümlenip yeni yamayla karşılaştırıldı: 30 İngilizce PAK'ta 210 STR ve 10 SUB üyesi değişti; 324 diğer üye bütünüyle aynı. Fontlar, grafikler, kontrol kodları, ses/müzik/video ve tüm diğer dil kaynakları korundu. E: diskine yazılmadı.
- Düzenlenebilir kaynaklar: ceviri/metin.csv ve ceviri/altyazi.csv. Mevcut tam üretici güvenlik ve uçuş fontu taban özetlerini otomatik güncelliyor.
- Tam bağımsız doğrulama: HATA 0; 920 tekil/14.358 fiziksel/13.774 kaynak-farklı STR; 158 altyazı/140 kaynak-farklı; 92 font kopyası × 12 Türkçe glif; 544 PAK üyesi/476 taşınan; 8 HOME uyarısı + 14 görsel etiket; 65 parça, 6.125.120 bayt. Wii/Dolphin cihaz testi yapılmadı.

## Düzenlenebilir RGB5A3 native glif girdileri

`varliklar/glifler/` gerçek g4rc fontlarının 8 benzersiz kaynak/target SHA grubu için 8 RGBA çalışma PNG'si ve `glif_manifest.json` içerir. Normal/geniş ekran formal, formal_big, polo üyeleri 6 grupta 15'er fiziksel kopya; uçuş HUD formal_big_large normal/geniş 2 ayrı kaynak grubudur. 48 benzersiz düzenlenebilir yeni glif, 92 fiziksel fontta 552 yeni glif hücresine karşılık gelir; mevcut 6 Türkçe harf dahil toplam 1.104 kapsama kaydı korunur. Manifest her gerçek PAK/member kimliği ve kaynak SHA, kaynak font/atlas/glyph-table hash, temel ve işaret kaynak gliflerinin native metrik/piksel SHA, hedef native glyph kaydı, atlas ve PNG hücre koordinatları ile native RGB5A3 maskesinin SHA'sını tutar.

`font_native.font_patch` artık normal ve uçuş font üretiminde kaydedilmiş RGBA maskelerini varsayılan olarak kullanır. RGB5A3'ten decode edilen değişmemiş çalışma pikselleri özgün native 16 bit kelimeyi birebir korur; düzenlenmiş hücre içi pikseller mevcut 5-bit RGB veya 3-bit alfa/4-bit RGB moduna uygun kuantize edilir. Her özgün glif/atlas sayfası, metrik, ek atlas dışındaki tüm pikseller ve diğer PAK/texture üyeleri aynen. Hücre dışı düzenlemeler reddedilir. `python -B araclar/glif_varliklari.py --check` bütün 92 fiziksel font üyesini ve mevcut sıkıştırılmış PAK üyelerinin gerçek byte eşitliğini doğrular. `--export` mevcut yamadan referans maskeleri çıkarır, düzenlenmiş girdilerin üzerine yazmaz. Bellek içi tek piksel düzenleme denemesi yalnız ilgili native atlas kelimesini değiştirdi; 15 gerçek kaynak SHA eş kopyaya aynı maske uygulanır. Tam orijinal atlaslar, PAK/medya kaynakları depoya kopyalanmaz.

## Düzenlenebilir native HOME / kayış girdileri (31.12.2026)

`varliklar/native_system/` altında 26 PNG ve kaynak manifesti (241.477 B): 4 HOME RFNT I4 glif hücresi, 14 native I4 yazı etiketi ve dört gerçek RCB CMPR güvenlik dokusundaki 8 metin ROI. Üç özgün boot PAK içindeki 12 fiziksel RCB kaydı source PAK/member SHA, orijinal index/offset, native sıkıştırılmış kaynak/çıktı SHA ve hedef ofset ile doğrulanır. HOME native kaynak/çıktı font SHA, base GID, yeni GID, metrik ve base piksel SHA; I4 TPL özgün sınırı ve native hedef SHA kaydedilir. Yalnız metin/glyph maskeleri tutulur; kaynak resimler, logolar, kumanda çizimleri, tam PAK veya medya kopyalanmadı.

Varsayılan `home.py` ve `strap_native.py` doğrudan bu maskeleri kullanır; I4 değerleri 17’nin katı, CMPR RGB PNG önceki DXT1 native kodlayıcısına gider. `python -B araclar/native_system.py --check` mevcut üç HOME dosyasını ve üç boot PAK’ın altı seyrek parçasını bellekte byte-byte yeniden üretir. Diğer 56 parça ve XML bağımsız önceki katman denetiminden geçer; tam `dogrula.py` HATA 0: 13.059 değişen CMPR makroblok, 65 parça / 6.125.120 B. Bellekte iki I4 tipinde tek piksel birer native bayt, bir kayış pikseli yalnız bir 8×8 CMPR makroblok değiştirdi. Önceki 92 oyun font kopyası için mevcut glif maskeleri, çeviri tabloları, yama/XML, kaynak ve medya aynen. Cihaz testi yapılmadı.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/metin.csv`: 920 kayıt (5 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.
