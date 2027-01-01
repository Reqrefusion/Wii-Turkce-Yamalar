# Ben 10: Omniverse Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Ben 10: Omniverse |
| Title ID | `S5TPAF` |
| Bölge | PAL |
| WBFS klasörü | `Ben 10 Omniverse [S5TPAF]` |
| Kaynak imaj | `E:\wbfs\Ben 10 Omniverse [S5TPAF]\S5TPAF.wbfs` (4174 MiB) |
| Veri dosyası sayısı | 6576 |
| Durum | Üretildi — 1.390 benzersiz / 2.673 fiziksel çeviri, 12 Türkçe glif ve 76 gerçek FST hedefi; HATA 0. |
| Aday dosyalar | U8 arşivi (.arc): 11, metin (txt/xml/json/ini): 2, CSV tablo: 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/S5TPAF.txt`](../raporlar/dosya-listeleri/S5TPAF.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/S5TPAF.xml` ve `riivolution/S5TPAF/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- İngilizce 195 LOC dosyasında 4.726 metin yuvası, 2.296 benzersiz boş olmayan kayıt; 6 CSV diliminde tamamı incelendi. 1.375 benzersiz metin Türkçeleştirildi (2.652 fiziksel yuva); 921 kayıt kaynak olarak kaldı (ürün/uzaylı/kişi adları, geliştirici tanımları, jenerik/lisans, bazı yuva sınırına sığmayan etiketler).
- Vicious Cycle kapsayıcı sihri `2fa9c056cd332e57`: 32 KiB bağımsız LZF bölümleri ve yüksek bitli ham bölümler; `loc_codec.py` hepsini doğrulayarak açar, değişmeyen sıkıştırılmış blokları birebir korur. İç veri `FAAFFAAF` yapısında `00000087 BBBBBBBB` işaretli UTF-16BE uzunluklu metin kayıtlarıdır. Mutlak işaretçi/metadata ve kontrol kodları korunur; çeviriler mevcut UTF-16 yuvasına sığdırılır, kalan metin alanı boşlukla doldurulur. Kesme yapılmaz; kısa etikette uygun karşılık sığmazsa İngilizce kalır. Bu yöntem görsel metin hizalaması için Dolphin/cihaz testi gerektirir.
- Oyun fontu Games/0000000100000001.gam içindeki native `eFont`: ELF simgeleriyle 13 baytlık 196 kod noktası kaydı ve çift 512x512 CMPR doku (renk + yeşil kanallı alfa) çözüldü. Tüm 975 dil LOC dosyasında 23.630 boş olmayan metinde C1 kod noktası bulunmadı. Hiç kullanılmayan altı eski CP1252 takma kod noktası (0080,0085,008A,008C,008E,0099) özgün Unicode eşleriyle aynı metrik/dokuya sahipti; asıl Unicode kodları koruyarak Türkçe ĞğİıŞş eşlemelerine ayrıldı. Ğ/ğ, İ, Ş/ş yeni boş alfa atlas bölgelerinde native G, I, S ve Å/Ï/Ç aksanlarından oluşturuldu; ı mevcut noktasız I glifini kullanır. Font stilinin özgün küçük harfleri de büyük şekillidir. Diğer bütün kod noktaları, metrikler ve özgün glif pikselleri birebir doğrulandı; çÇöÖüÜ zaten mevcut. Böylece tüm 12 Türkçe harf için native oyun fontu desteği vardır, transliterasyon yoktur. RenderConfig debug fontu değişmedi.
- Riivolution çıktısı 68 İngilizce LOC + 1 GAM font dosyası, toplam 8.557.783 bayt (yaklaşık 8,16 MiB). Diğer dillerin LOC dosyaları, oyun ses/müzik/video dosyaları ve kaynak E: diski değiştirilmedi.
- `python -X utf8 -B araclar/yama_uret.py` üretir; `python -X utf8 -B araclar/dogrula.py` bağımsız kaynak kolonları, token sırası, metin yuvaları, değişmeyen baytlar, font glifleri/pikselleri ve XML FST hedeflerini denetler (HATA 0). Fiziksel Wii/Dolphin testi yapılmadı.

### Yeniden üretim kaynakları

Depo kökünden WIT ile gerekli dosyaları yerel geçici dizine çıkarın (kaynak E: salt okunur):

```powershell
$dst = Join-Path $env:LOCALAPPDATA 'Temp\opencode\wii\S5TPAF\kaynak'
.\araclar\wit\wit.exe extract 'E:\wbfs\Ben 10 Omniverse [S5TPAF]\S5TPAF.wbfs' --DEST $dst --overwrite --files '+/files/**/*.loc' --files '+/files/Games/*.gam'
```

Yalnız metin ve gerekli font kapsayıcısı çıkarılır. `ceviri/metin.csv` dosyası üretimin düzenlenebilir girdileridir.

HOME yerel Türkçe: 4 uyarı/14 I4 etiket/4 yeni RFNT glifi; 71 hedef8.994.487B; 69 eski dosya aynı. Bağımsız kaynak ve ana oyun doğrulaması HATA 0; diğer diller/üyeler, önceki oyun yaması korunur. Cihaz testi bekliyor.

## Wii bilek kayışı uyarıları

`/Warning/warning_eng.tpl`, `warning_engEU.tpl`, `warningExt_eng.tpl`, `warningExt_engEU.tpl`: dört gerçek İngilizce FST yolu. İki tekil 640×480 RGB5A3 görüntü, EU karşılıkları kaynak SHA256 birebir; RD2X41 özgün ekranlarının birebir aynısı. Dört tekil/sekiz fiziksel metin bölgesi, 48.859 tekil/97.718 fiziksel değişen piksel. Dört sıcak tonlu kaynak kenar pikseli, çizimler, Nintendo işareti, tüm dış baytlar ve diğer dil dosyaları birebir. İki tekil native çıktı görsel incelendi. `ceviri/warning.csv`, `araclar/warning.py`, `araclar/warning_dogrula.py` ile yeniden üretilebilir. Önceki 71 yama dosyasının SHA256 değerleri değişmedi; tam bağımsız doğrulama HATA 0 (75 gerçek FST, 11.452.343 bayt, 2.296 metin/2.652 fiziksel çeviri). Cihaz testi yapılmadı.


### Başlangıç yükleme fontu (30.12.2026)

İlk yasal/yükleme ekranının `LoadingScreens/0000000100000001.ls` özgün BadaBoom font kopyası GAM fontuyla eşleşti. 196 eşleme doğrulandı, 12 Türkçe karakter desteği, 1.015 değişen yerel bayt/2 LZF parçası; diğer tüm baytlar ve önceki 75 çıktı birebir. Bu dosyayı seçmeli kaynak çıkarımına `--files '+/files/LoadingScreens/0000000100000001.ls'` ile ekleyin. İncelenen 197 GAM doku kaydı ve 26 LS paketinde yeni ayrışabilir İngilizce raster etiketi bulunmadı. Toplam 76 FST/11.555.805 bayt, HATA 0; cihaz testi bekliyor.

### Kaynak karşılaştırmalı redaksiyon

- 195 İngilizce LOC ve dört özgün PAL çeviri kopyasının 195'er dosyası karşılaştırıldı. Dil dosyalarında kayıt sıraları değiştiği için metin sırası değil, native kayıt kimliğinin ilk dört baytı (hash/ordinal) karşılaştırıldı: 4.467/4.726 fiziksel kayıt tekil eşleşti, 259 belirsiz satır eşleşme kanıtı olarak kullanılmadı. 37 benzersiz/51 fiziksel kayıt redakte edildi; 15 yeni çeviriyle 1.390 benzersiz/2.673 fiziksel kaynak metni farklı.
- İleri, Tekme, Pençe, Tükür, Sapla, Kolay, Yiğit, Sakla, Kilitli, Yeni Oyun gibi gerçek UI terimleri için önceki sabit 4/6/8 karakter sınırı yetersizdi. Normal 24 bayt native kayıt metadata'sını izleyen 2 bayt sıfır hizalama dolgusu, PAL eşleşen native metadata ve daha uzun özgün metin örneği varsa yalnız bir UTF-16 kod birimi için kullanılabilir. 20 fiziksel kayıt güvenli biçimde uzatıldı; sayım alanı düzeltildi, metin sonu NUL, metadata ve mutlak kayıt bitiş ofseti birebir korunur. Diğer tüm kayıt dışı veriler ve sıkıştırılmış bloklar değişmez. Kayıtların dışına veri eklenmedi.
- Yeni bağımsız denetim her uzatmanın 24 bayt metadata eşitliğini, gerçek PAL örneğini, NUL sonlandırmayı ve mutlak bitiş ofsetini doğruluyor. Kaynak UI'da doğal Türkçe karşılığına güvenli yuva bulunamayan Yes/No gibi etiketler ve geliştirici anahtarları olduğu gibi bırakıldı.
- Yalnız Games/eng/0000000100000001.loc değişti. Önceki diğer 75 FST dosyası ve XML SHA-256 birebir. Native GAM ve yükleme ekranı 196 glif kayıtlı fontun 12 Türkçe karakter desteği, HOME ve dört Warning TPL denetimleri tekrar HATA 0. Toplam 76 gerçek FST hedefi, 11.555.794 bayt. Müzik/ses/video ve diğer diller değiştirilmedi. Cihaz/Dolphin testi yapılmadı.


### İkinci kaynak karşılaştırmalı redaksiyon (31.12.2026)

- Özgün İngilizce LOC kayıtları ile 32 benzersiz/45 fiziksel UI ve öykü metni karşılaştırılıp doğal Türkçeye düzeltildi; 22 fiziksel kaydın özgün Fransızca dil dosyasında aynı benzersiz kayıt kimliği de doğrulandı. Kaydı silme, oturum sahibi, başlık ekranı, hava atağı ve zaman çizgisi ifadeleri iyileştirildi. Tüm yeni metinler özgün UTF-16 yuvasına sığar; kontrol belirteçleri, glif desteği ve kaynak kolonları korundu.
- Yalnız 22 LOC hedefi değişti, diğer 54 FST dosyası SHA-256 birebir. Toplam 76 FST/11,555,816 bayt. Bağımsız doğrulama HATA 0; diğer diller, ses/müzik/video ve kaynak E: diski değişmedi. Cihaz/Dolphin testi yapılmadı.

## 31.12.2026: Kalıcı düzenlenebilir native font ve grafik girdileri

`varliklar/native_work/plan.json` ve 25 küçük PNG yalnız mevcut Türkçe glif/etiket bölgelerini saklar: BadaBoom GAM fontunda 3 yeni CMPR alpha maskesi + 6 Unicode eşlemesi (noktasız ı mevcut I alias), aynı kaynak fontun LoadingScreens LS kopyası; 4 gerçek Warning RGB5A3 metin alanının yalnız değişen piksel maskesi (EU eşleri kaynak SHA ile birebir); 14 HOME I4 metin etiketi kırpılmış hedef PNG; 4 HOME RFNT yeni glif hücresi. Native source SHA, alpha/color plane, donor metrik/ROI, gerçek kod noktaları, kaynak alias alanları, CMPR active block sınırları (görünen sıfır alfa olsa bile önceki native başlık baytları korunur), TPL başlık/ölçü/ROI metadata korunur. Normal `font_tr.plan`, `warning.patch`, `home.graphics` ve `home.font_patch` PNG/JSON çalışma girdilerini tüketir; loading kopyası aynı native GAM çıktısını kullanır. `python -B araclar/native_work.py --check` GAM/LS, dört Warning ve HOME archive çıktısını önceki gerçek yamayla birebir doğrular. Bağımsız doğrulayıcı eski glifleri, Unicode eşlemelerini, kaynak dışı tüm pikselleri ve mevcut 76 FST hedefini kontrol eder. Orijinal atlas, orta/büyük sanat veya medya kopyalanmadı. Kanonik CSV ve mevcut yama/XML değişmedi; fiziksel Wii/Dolphin testi yoktur.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/metin.csv`: 2296 kayıt (6 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.
