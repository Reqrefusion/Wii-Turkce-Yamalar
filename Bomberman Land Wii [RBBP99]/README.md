# Bomberman Land Wii Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Bomberman Land Wii |
| Title ID | `RBBP99` |
| Bölge | PAL |
| WBFS klasörü | `Bomberman Land Wii [RBBP99]` |
| Kaynak imaj | `E:\wbfs\Bomberman Land Wii [RBBP99]\RBBP99.wbfs` (1516 MiB) |
| Veri dosyası sayısı | 32 |
| Durum | Kısmi — ana metin, fontlar, HOME, güvenlik ve 61 yerel UI grafik etiketi; HATA 0. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RBBP99.txt`](../raporlar/dosya-listeleri/RBBP99.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RBBP99.xml` ve `riivolution/RBBP99/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Kısmi yamanın kapsamı

- Açılış dokuları (`A DÜĞMESİNE BAS`, `ATLA`, `YÜKLENİYOR`, `İptal`, `Karakterler`) `araclar/acilis_yazi.py` ile yazılır; metin yaması yeniden üretilirse bu araç ondan sonra çalıştırılır.
- İngilizce dil kümesi `cddata.dig`, `cddata1.dig`, `cddata2.dig` üzerinde çalışıldı. Fransızca, Almanca, İspanyolca ve İtalyanca ayrı arşivleri değiştirilmedi.
- Beş dil kümesinde 15 DIG / 8.985 iç girdi tarandı. Ana mesaj biçimi grup639/girdi0 içindeki dizinli u16 glif kodu havuzu olarak çözüldü. 150 mesaj tablosunda 9.049 çalışma zamanı kaydı saptandı.
- 126 doğrulanmış tablo / **8.662 çalışma zamanı metni**, 2.781 ana + 2.897 ek benzersiz çok dilli CSV kaydı üzerinden tek tek çevrildi; 8.068 çalışma zamanı metni kaynaktan farklı, geri kalanı kontrol dizisi, uygun ad veya zaten korunması gereken içerik. Çevirilerin etiket sırası (`[[8000]]`, `[[8001]]`, `[[8036]]`, diğer kontrol/parametreler) ve kaynak sütunları korundu.
- 92 özel CI4/CI8 TPL fontuna altı eksik Türkçe harf (ğ, Ğ, ı, İ, ş, Ş) eklendi. Gerekli olduğunda son atlas sayfası büyütüldü ya da yeni sayfa eklendi; mevcut glifler, metrikler, kontrol kayıtları ve dokuların eski pikselleri bağımsız doğrulandı.
- Ayrıca HOME/BOM UTF-16BE TSV'nin dört İngilizce metni, iki U8 paketinde 14 bitmap etiket (toplam 28 I4 TPL) ve başlık ekranındaki "PRESS BUTTON" → "TUŞA BAS" RGBA8 etiketi Türkçeleştirildi. HOME fontuna dört eksik glif (ö, ğ, ı, ş) eklendi. Çıkartılmış diğer dil metinleri korunuyor.
- **Kalan kapsam:** 387 kayıt; 383 harf/kelime bulmaca değeri/yanıtı oyun mekaniğini bozmamak için bilinçli korundu, 4 ham alan henüz eşleşmedi. 451 benzersiz farklı raster doku arasında 61 yeni UI etiketi yerelleştirildi; karma görseller ve diğer yazılar kalıyor. Tam oyun çevirisi değildir.
- Fiziksel Wii/Dolphin oyun testi yapılmadı. `metin_dogrula.py`: **HATA 0** (8.662 doğrulanmış mesaj, 8.068 değişen, 92 özel font, 0 atlanan). Kontrol kodları, tüm kaynak metinler, orijinal glifler, diğer DIG girdileri ve yeniden oluşturulan tam üç arşiv SHA-256 doğrulandı.

## Üretim ve doğrulama

1. Yerel WBFS'den DIG çıkarın; kaynak diske yazılmaz:

```powershell
araclar/wit/wit.exe extract "E:\wbfs\Bomberman Land Wii [RBBP99]\RBBP99.wbfs" --files "+/files/cddata*.dig" --dest "$env:LOCALAPPDATA/Temp/opencode/wii/RBBP99/digscan" --overwrite
```

2. Python 3 ve Pillow kullanarak depo kökünden çalıştırın:

```powershell
python -X utf8 "Bomberman Land Wii [RBBP99]/araclar/yama_uret.py"
python -X utf8 "Bomberman Land Wii [RBBP99]/araclar/dogrula.py"
```

Yerel kaynak SHA-256 değerleri, CSV kaynak sütunları, kontrol etiketleri ve çalışma sırasında CSV hash değişikliği denetlenir. `--kismi` yalnız tamamlanmamış CSV üzerinde geçici test için kullanılmalıdır. Standart üretim boş TR kaydını reddeder. HOME grafik oluşturucu Windows'taki Segoe UI ve Arial Bold Italic fontlarını kullanır (font dosyaları dağıtılmaz).

`yama/riivolution/RBBP99/files/` 90 dosya, toplam 213.497.856 bayt sektör/append yamaları içerir. [Riivolution File Patch](https://riivolution.github.io/wiki/Patch_Format/#file-patch) `offset`, `length`, `resize` alanları ile disk dosyasının sadece değiştirilmiş gruplarını ve gerekli sektör tablosunu yamalar. [Dolphin kaynak uygulaması](https://github.com/dolphin-emu/dolphin/blob/master/Source/Core/DiscIO/RiivolutionPatcher.cpp) dosya sonuna eklemeyi de destekler. İlk DIG grup ofseti sektör tablosu boyutu olduğundan değiştirilmez; büyüyen grup sıfırın çakıştığı fiziksel gruplar sona taşınır. Bağımsız doğrulayıcı XML'den orijinal üzerine yamaları sırayla uygulayarak tam disk dosyalarını yeniden kurar.

SD karta `yama/riivolution` içeriğini `SD:/riivolution/` olarak aktarın, oyunun İngilizce dilini seçin ve «Türkçe metin yaması (kısmi)» seçeneğini etkinleştirin. `yama/metin_manifest.json` üretim hash kayıtlarını içerir. `araclar/atlas_incele.py` farklı TPL dokularını araştırma için `calisma/atlas` altında çıkarır; orijinal disk veya yama dosyalarını değiştirmez.

9 Japonca kahve fincanı istemi, aynı palette/geometrideki gerçek native donor atlasından 8 CP932 fontuna toplam 56 mevcut fullwidth Latin glifi eklenerek Türkçe ASCII ile uygulandı. Donor kod noktaları/metrikler, orijinal glyph slotları ve pikseller korundu. Tam Türkçe aksan desteği bu CP932 istemleri için ayrı çalışma olarak kalıyor. 88 Riivolution parçası 209.870.848B, HATA0.

2 yerel Wii güvenlik ekranı: 4 metin alanı/2179 CMPR karosu, dış pikseller ve başlıklar aynen. 88 yama parçası209870848B HATA 0. 383 bulmaca sözlüğü ve yerel EN/FR byte-identical, eşlemesi kanıtlanamayan 4 ham kayıt korundu.

## Yerel arayüz grafikleri

`ceviri/ui_raster.csv` içindeki 41 gerçek İngilizce menü/sonuç/oynanış etiketi; 7 DIG girdisi, 12 özgün RGBA8 TPL dokusu içinde yerelleştirildi. Sıralama/terfi, oyuncu profili, parça ve jeton bilgileri, ödül, evet/hayır, geri/ileri, antrenman ve Wii Remote tutuş istemi gibi sıradan arayüz yazılarıdır. 105.146 görünür/native piksel değişti; kaynak SHA, her etiketin alfa sınırı ve özgün UV boyutu, yerleşim, sayılar, simgeler, diğer doku alanları ve kaynak metin verileri korundu. Yalnız metni ayrılabilen bölgeler seçildi. Tüm üç İngilizce DIG içinde 12 kaynak dokunun SHA-256 kimliği tarandı; başka fiziksel kopyaları yoktur.

`araclar/ui_raster.py` üretir; `araclar/ui_dogrula.py` bağımsız olarak CSV metni, TPL başlıkları, renk/alpha düzlemleri ve yazı alanları dışındaki her baytı denetler. Toplam **89 yama parçası, 211.058.688 bayt, HATA 0**; önceki ana 8.662 runtime metni/8.068 değişiklik, 92 font, 8 CP932 font ve güvenlik/HOME kapsamı aynıdır.

Grup 43'teki 383 harf/kelime bulmaca kaydı tekrar denetlendi: 1–26 gibi doğrudan alfabe değerleri, cevap sözlüğü ve Japonca eşlik eden eşleştirmeler bulunduğundan oyun mekaniğini korumak için byte-byte bırakıldı. `cddata1.dig` grup 0/girdi 25 içindeki diğer dört uzun ham dizinin yakınındaki 22/24/26/28/53 fontları ve üç İngilizce DIG arşivindeki 161+ glifli üç farklı eşleme öneki denendi; hiçbiri anlamlı metin üretmedi. Bağımsız font eşlemesi kurulamadığından değiştirilmedi. Kaynak ve doğrulama araçları bu kayıtları koruyor. Fiziksel konsol testi bekliyor.

### İkinci yerel UI grubu

20 ek özgün etiket, 4 İngilizce DIG girdisinde 6 RGBA8 dokuda işlendi: Hikâye/Savaş Modu, Etkinlikler, Ayarlar, Yeni/Devam, Ses/Titreşim, Müzik/Efektler, Başla ve dans başarı/kaçırma göstergeleri. Her kaynak doku SHA-256 kimliği üç İngilizce DIG içinde tarandı; her biri tek fiziksel kopyadır. 86.275 ek native piksel değişti; metin bölgeleri dışındaki sanat, simgeler ve tüm diğer RGBA pikseller byte-byte doğrulandı. Ana menünün farklı CI8 dokularındaki alternatif görüntüleri bu gruba dahil değildir. Toplam 61 etiket/18 doku/191.421 değişen piksel/10 DIG girdisi; 90 Riivolution parçası/213.497.856 bayt. Mevcut üretici ve bağımsız tam arşiv doğrulayıcısı HATA 0; 8.662 runtime metni ve 92 font öncekiyle aynıdır. 383 bulmaca girdisi ile 4 ham dizi kaynak olarak korundu. Konsol/Dolphin testi bekliyor.

## Bulmaca eşleme denetimi (salt okunur, 30 Aralık)

`araclar/puzzle_denetim.py` üç özgün EN DIG SHA-256 değerini, her 15 hedef tablonun payload hashini, native tipini, satır/GID aralığını ve doğrudan A–Z eşlemelerini denetler. Karşılık gelen Fransızca `cddata4.dig` (SHA-256 `2ed1350038da8f39276cbe5487ca591c05153b012c09f056a3a2e4a651dc3c58`) ile 387 özgün kayıt byte-byte aynı; yalnız DIG entry tipleri `0x1xxx` yerine `0x4xxx`.

- Grup 43, 9–11: 108 kısa yanıt, 1–81 değerli ayrı alfabe; 12–14: 108 karşılık gelen yüksek GID'li soru/ipucu; 15: 81 tek değer (1..81).
- Grup 43, 19–21: 30 kesin A–Z İngilizce yanıt (1=A, 26=Z; `CAT`, `DOOR`, `START` örnekleri); 22–24: 30 yüksek GID'li ipucu; 25: 26 tek harf değeri (1..26). Toplam 383 bağlantılı değer/metin.
- Grup 0/girdi 25: dört uzun kayıt, 176/146/194/175 u16, 151 ayrı GID, en büyük 160. Başka EN DIG'de byte-identical tablo yok.
- Tüm üç EN DIG'in doğrudan byte taraması (377.820 native imza adayı), 107 geçerli glyph-map gövdesi buldu: 0..160 aralığı için yalnız üç farklı prefix (98 Latin; 8 CP932; 1 ayrı CP932). Fransızca orta DIG aynı Latin prefix'li 56 map içeriyor; yeni bir eşleme sağlamıyor. Sarmalayıcı taraması dışında geçerli ek map bulunmadı.
- Grup 43 için `(668,1,1)` CP932 little-endian eşlemesi bazı Japonca ipuçlarını yaklaşık okunabilir yapsa da kaynak İngilizce yanıtıyla çelişiyor (`CAT` karşılığında `方`, `NOTE` karşılığında `ノート`); `(183,2)` başka içerik üretiyor. Ham 4 uzun kayıtta da hiçbir map tam tutarlı değil. Bu nedenle hatalı eşlemeden metin türetilmedi.
- **KAYNAK DENETİMİ HATA 0**, çeviri değil. Doğrulanmış alfabe/yanıt ve çözülemeyen ipucu eşlemesi birlikte oyun mantığına bağlı. Tam semantik eşleme ve challenge testleri çözülene kadar 383 + 4 özgün kayıt korunur. Önceki 90 Riivolution parçası, 61 UI etiketi, fontlar ve medya değiştirilmedi.

### Ayrı yerel CI8 menü katmanı, üçüncü grup (30.12.2026)

- Kaynak yerel doku envanterindeki 51 benzersiz CI8 görsel yeniden incelendi. İngilizce cddata.dig grup685/girdi1, TPL 1152/11–13 içindeki saf menü metinleri, önceki RGBA8 menü kopyalarından ayrıdır. Menü, Etkinlikler, Hikâye Modu, Savaş Modu, Ayarlar, Devam, Yeni, İLERİ, GERİ ve ONAY olmak üzere 10 okunabilir native etiket işlendi. Her doku üç yerel İngilizce DIG taramasında tek fiziksel kopya; birleştirilmiş kontrolcü, nota, düğme ve numara ikonları özgün kaldı. Diğer CI8 karma sonuç/oynanış dokuları bu aşamaya dahil değildir.
- Düzenlenebilir ceviri/ui_ci8.csv, ui_ci8.py ve ui_ci8_dogrula.py ana üretim/doğrulama zincirine bağlıdır. Üç özgün palette hiçbir RGB5A3 kaydı değiştirilmedi; yalnız kanıtlı metin ROI içinde mevcut paletteki renk indisleri kullanıldı. Yeni üç yerelleştirilmiş gerçek decode önizlemesi görsel olarak kontrol edildi. Kaynak TPL başlıkları, doku boyutu, dış alan ve diğer palette/native veriler aynen. Toplam 20.079 native CI8 indisi değişti.
- Mevcut grup685 RGBA8 katmanı bileşik olarak korundu: CI8 bölgeleri geri alındığında önceki 61 RGBA8 etiketin bağımsız doğrulaması birebir geçti. Önceki Git grup parçası ile yalnız 20.079 byte fark; diğer 89 yama parçası, XML, 8.662 kaynak-bağlı mesaj, 8.068 değişiklik, 92 font, HOME ve medya birebir. Toplam 71 saf UI etiketi/21 doku (RGBA8 191.421 piksel + CI8 20.079 indis), aynı 90 parça / 213.497.856 bayt, **HATA 0**.
- Grup43/0-25 bulmaca kaynak denetimi yeniden HATA 0; 383 bağlantılı cevap/ipucu ve 4 ham kaydın tamamı özgün. Main.dol okunabilir kaynak string taramasında ayrı bir bulmaca/cevap eşleme tanımı bulunmadı; önceki üç aday font prefix'i arasında doğrulanmış semantik eşleme yok. Kanıtsız bulmaca verisi oluşturulmadı. Wii/Dolphin testi bekliyor.

### CI8 sonuç ve puan etiketleri, dördüncü grup (30.12.2026)

- cddata1.dig içinde grup52/girdi6, grup54/girdi6, grup78/girdi7 ve grup89/girdi9 kaynak TPL dokularında 11 fiziksel (6 farklı) etiket: Poor/Zayıf, Bad/Kötü, Good/İyi, Great/Harika, Press!!!/Bas!!! ve Results/Sonuçlar. Puan göstergelerinin iki farklı özgün renk düzeni ve Sonuçlar başlığının iki farklı paleti korundu. Üç EN DIG'in tamamında her dört SHA-256 doku kimliği tek fiziksel kopyadır.
- Dört RGBA decode önizlemesi insan gözüyle incelendi; her yeni yazı özgün alfa sınırları içinde kalır. 22.487 ek CI8 renk indisi değişti; dört kaynak palet, boyutlar, TPL başlıkları, padding, diğer texture ve arşiv içeriği değişmedi. Üretici/doğrulayıcı artık EN DIG'in her native girdi anahtarını ayrı denetler ve önceki RGBA bileşimini geri yüklenmiş CI8 bölgeleriyle doğrular.
- Önceki Git yamasıyla karşılaştırmada yalnız cddata1.dig.g52/g54/g78/g89 sırasıyla 4.777/7.423/5.125/5.162 byte değişti; geri kalan 86 parça, XML ve önceki grup685 CI8 menü bitleri birebir. Toplam 82 fiziksel saf arayüz etiketi / 25 doku (61 RGBA8, 21 CI8; 191.421 piksel + 42.566 indis). Aynı 90 Riivolution parçası/213.497.856 bayt, 8.662 runtime kayıt / 8.068 değişen / 92 font; **HATA 0**. 387 çözülememiş bulmaca kaydı ve tüm ses/medya özgün kaldı. Wii/Dolphin testi bekliyor.

### Beşinci CI8 yerel arayüz grubu (30.12.2026)

- İngilizce cddata.dig grup687/girdi1 içindeki iki ayrı CI8 doku: Balance/Denge, Sounds/Sesler, Tracks/Parçalar, ON/AÇIK, OFF/KAPALI, Player/Oyuncu. cddata1.dig grup70/girdi9: READY/HAZIR, GO!/BAŞLA!, MISSED/KAÇTI. Grup63/girdi15: Laps/Tur. Tamamı 10 ayrı kaynak metin kutusu, 4 gerçek doku, herhangi bir müzik parçası veya mekanik değişikliği yok. Üç EN DIG taraması her kaynak doku SHA kimliğini yalnız bir kez bulur.
- Her özgün RGBA alfa sınırı ayrı tespit edildi; komşu stereo/mono etiketleri, Japonca ayrı glyphler, oklar, Y simgesi, rakamlar ve ilgili sanat korunur. Lap Time kaynak yazısı üst dekoratif şerit ile birleştiği için değiştirilmedi. Dört gerçek decode önizlemesi görsel kontrol edildi. Mevcut RGB5A3 palet kayıtları ve tüm kaynak doku başlığı/indeksleri metin sınırı dışında byte-byte aynı.
- Önceki Git yamalarında yalnız cddata.dig.g687 (8.403), cddata1.dig.g63 (652), cddata1.dig.g70 (24.439) toplam 33.494 yerel CI8 indisi değişti. Diğer 87 parça ve XML birebir. Toplam 92 saf UI etiketi/29 doku (61 RGBA8 =191.421 piksel, 31 CI8 =76.060 indis), 90 Riivolution parçası/213.497.856 B. **HATA 0**, 8.662 runtime/8.068 değişen/92 font; 387 çözülememiş bulmaca kaydı, bütün medya ve önceki kaynak katmanları aynen. Wii/Dolphin testi bekliyor.

### Altıncı CI8 puan/süre/sonuç grubu (30.12.2026)

- Önceki kapsam dışında kalan 40 benzersiz CI8 kaynak doku görsel envanteri incelendi. cddata1.dig grup0/girdi5 içindeki 8 okunabilir puan/süre/para metni (SCORE×2, TIME×3, COINS, HIGH SCORE ve BEST TIME); grup52/girdi6 COMBO!, grup76/girdi6 SPEED; grup72/78/89 içindeki TOTAL başlıklarının üç özgün renk varyantı. Toplam 13 yeni fiziksel etiket, 6 yeni doku; BONUS zaten Türkçede aynı olduğundan korunur.
- 6 kaynak SHA kimliği üç EN DIG taramasında tek fiziksel kopyadır. Native palet kayıtları, gerçek alfa sınırları, sayı/harf ikonları, birim işaretleri, yıldız yönlendirme metni ve grafikler korunur. 6 yeni doku görsel önizlemesi kontrol edildi. Aynı arşiv girdilerindeki önceki CI8 etiketleri (grup52,78,89) bit-bit aynı; diğer kaynak verisi ve medya aynen.
- Önceki Git yamaları ile yalnız cddata1.dig.g0/g52/g72/g76/g78/g89 sırasıyla 11.640/1.949/1.112/1.440/1.167/1.165 byte farklı; 18.473 ek native CI8 indisi, diğer 84 parça ve XML birebir. Toplam 105 saf UI etiketi / 35 doku (61 RGBA8 =191.421 piksel; 44 CI8 =94.533 indis), aynı 90 Riivolution parçası / 213.497.856 B. **HATA 0**; 8.662 runtime, 8.068 değişen, 92 font; 387 bulmaca kaydı ve medya özgün. Wii/Dolphin testi bekliyor.

### Yedinci CI8 menü/ayar/sonuç grubu ve kalan kapsam (30.12.2026)

- cddata1.dig grup0/girdi5: Skip/Atla, START/BAŞLA, Rnk/Sıra, NEXT/İLERİ. cddata.dig grup688/girdi3: ON/AÇIK, OFF/KAPALI, Fixed/Sabit, Random/Rastgele, Super/Süper (iki ayrı renkli kopya), Wins/Zafer ve Time/Süre (iki ayrı renkli kopya). cddata1.dig grup64/girdi9 WINDOW/PENCERE, grup103/girdi10 TIME/SÜRE, MISS/KAÇTI; cddata.dig grup678/girdi3 Championship/Şampiyona. 20 ek fiziksel metin bölgesi / 5 özgün CI8 doku, her kaynak SHA kimliği üç EN DIG taramasında tek fiziksel kopya. Beş gerçek decode önizlemesi görsel kontrol edildi.
- Kaynak gerçek alfa sınırı, palet, diğer etiketler, sayı/ikon/çerçeve ve tüm medya aynen. Held Back, kısaltılmış Rev./Pos. ve diğer oyun durumlarının bağlamı kesinleşmediği için korunur; ters çevrilmiş ayrı kaynak yazıları ile birleşik grafik/yarım parçalı GAME START/OVER atlasları, ok veya diğer karma sanat öğeleri de değiştirilmedi. Lap Time komşu şeritle temas ettiği için dışarıda. Bulmaca özel 387 veri kaydına dokunulmadı.
- Önceki Git ile yalnız mevcut cddata1.dig.g0 (3.449), g64 (983), g103 (6.321) native byte değişti. Ek iki tam DIG grup parçası cddata.dig.g678 (2.605.056 B) ve g688 (4.401.152 B), özgün disk grubuna göre sadece 5.630 ve 13.140 native indis farklıdır; diğer bütün byte'lar exact. 29.523 ek native CI8 indisi. Önceki 87 yama parçası birebir, XML iki kaynak grup aralığı ile genişledi.
- Toplam 125 saf UI etiketi / 40 doku (61 RGBA8 =191.421 piksel, 64 CI8 =124.056 indis), 92 Riivolution parçası / 220.504.064 B **HATA 0**. 8.662 runtime/8.068 değişen/92 font, 387 çözülememiş bulmaca kaydı ve bütün medya korunmuştur. Wii/Dolphin testi bekliyor.

### Yerel hikâye ve arayüz redaksiyonu (31.12.2026)

- 71 fiziksel runtime mesajında (70 EN `attraction` ve bir doğrudan Japonca kaynak eşlemesi) tutarsız `atraksiyon` terimi oyunun mevcut Türkçe sözlüğüyle uyumlu `oyun` olarak doğallaştırıldı. Antrenman ve diyalog cümlelerindeki kalıp hataları da giderildi. Beş dil kaynak sütunları ve bütün native kontrol etiketleri aynen kaldı. Yalnız dört CSV: ana_0000 (32), ana_0400 (8), ek_1600 (29), ek_2000 (2).
- Standart `araclar/yama_uret.py` ile yeniden üretildi. Altı `cddata.dig` parçası (g639_append, g642, g643, g659, g663_append, g670_append) değişti; boyutlar, diğer 86 parça, diğer iki DIG ve XML aynen. Bağımsız `araclar/dogrula.py`: **HATA 0** (8.662 kapsanan, 8.068 değişen, 92 font, 125 UI etiketi/40 doku, 92 parça/220.504.064 B). Çözülemeyen 387 bulmaca kaydına ve medyaya dokunulmadı. Wii/Dolphin cihaz testi bekliyor.

## Duzenlenebilir grafik girdileri

varliklar/native_editable/ dizininde 61 RGBA8 UI ROI, 64 CI8 etiket PNG (kaynak paleti ve izinli indeksler manifestte), 27 benzersiz HOME I4 ve 1 baslik RGBA8 PNG bulunur. Varsayilan uretici bu PNG'leri tuketir; RBBP99_RENDER_GENERATED=1 onceki CSV render yolunu acar. Buyuk DIG ve calisma/atlas onizleme caches'i depoya kopyalanmadi; 387 bulmaca eslemesi degismedi. Ayrinti: varliklar/native_editable/README.md.


### Native HOME font ve strap çalışma girdileri

varliklar/sdk_native/ altında iki fiziksel RFNT font kopyasında bulunan sekiz gerçek yeni glif yerleşimi dört benzersiz native I4 PNG olarak saklanır. Kaynak DIG grup 16 ve RFNT SHA256, gerçek glif/donor kimliği, kaynak boş yuva SHA, native metric ve gerçek piksel SHA plana dahildir. Ayrı dört gerçek CMPR strap metin ROI, kaynak karo ve mevcut yama native karo verileriyle birlikte düzenlenebilir RGB PNG olarak saklanır. PNG değişmezse mevcut native CMPR baytları doğrudan kullanılır; değişirse yalnız değişen 8x8 metin karosu yeniden kodlanır. Özgün resim alanları, diğer diller, bulmacalar ve medya aynen.

Normal üretici bu kaydedilmiş RFNT ve strap maskelerini kullanır; varliklar/native_editable/ altındaki önceki 153 grafik girdisine dokunulmadı. python -B araclar/sdk_assets.py bağımsız mevcut kaynak grup16/çıktı hash ve maskelerin native byte eşitliğini denetler. python -B araclar/yama_uret.py --check yazmadan tam mevcut yama üretimini kontrol eder. Cihaz/Dolphin testi yapılmadı.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/ana.csv`: 2781 kayıt (7 eski bölümün eksiksiz birleşimi); `ceviri/ek.csv`: 2897 kayıt (8 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.
