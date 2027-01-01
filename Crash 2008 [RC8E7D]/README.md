# Crash: Mind Over Mutant Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Crash: Mind Over Mutant |
| Title ID | `RC8E7D` |
| Bölge | USA |
| WBFS klasörü | `Crash 2008 [RC8E7D]` |
| Kaynak imaj | `E:\wbfs\Crash 2008 [RC8E7D]\RC8E7D.wbfs` (2842 MiB) |
| Veri dosyası sayısı | 35 |
| Durum | Kısmi - yerel İngilizce metinler ve Türkçe font, HATA 0; HOME ve İngilizce Wii güvenlik ekranları hazır; diğer görseller/cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 9, metin (txt/xml/json/ini): 3, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RC8E7D.txt`](../raporlar/dosya-listeleri/RC8E7D.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RC8E7D.xml` ve `riivolution/RC8E7D/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çeviri ve yerel üretim

- İngilizce metinlerde **1.183/1.183 benzersiz kayıt**, 22 Pure3D dil bölümünde 3.163 fiziksel kayıt; 1.069 benzersiz satır Türkçeleştirildi ve 2.648 fiziksel metin değişti. Özel adlar, teknik kodlar ve dil adları özgün bırakılmıştır. Almanca/Fransızca/İspanyolca/İtalyanca karşılaştırma sütunları korunur.
- `default.rcf` içindeki İngilizce `0x1800e` kaynakları yeniden paketlenir; diğer diller ve hedef olmayan tüm kaynak üyeleri değiştirilmez. Yalnız İngilizce dili seçildiğinde Türkçedir. Ayrı İngilizce/Fransızca ses arşivleri, film, ses ve müzik değişmez. Görsellere gömülü yazılar, harici `homebutton` sistem ekranı ve metin içermeyen karar ağaçları çevrilen ana metin kapsamına dahil değildir.
- Türkçe 12 harf, tek mevcut Titans_Large bitmap fontunda doğrulanmıştır. Altı yeni Türkçe glif, TGA atlasının boş genişletilmiş alanına eklenmiştir; orijinal gliflerin RGBA pikselleri ve ölçüleri aynıdır. Tüm Türkçe metindeki karakterler fontta mevcut.
- Yama 22 yeni Pure3D arşiv üyesini 2 KiB hizalı ek bölgeye yerleştirir. 32.768 bayt RCF dizin bloğu ve 34.859.008 bayt ek veriden oluşur (toplam 34.891.776 bayt; XML hariç). Tam 1 GB arşivi paylaşmaya gerek yoktur. Riivolution XML diskteki gerçek `/default.rcf` yolunu hedefler.

### Yeniden üretme ve doğrulama

Kaynak imajına dokunulmaz. WIT ile `DATA/files/default.rcf` ve `DATA/sys/fst.bin` seçilerek `%LOCALAPPDATA%/Temp/opencode/wii/RC8E7D/kaynak` klasörüne çıkarılır (`--psel DATA`, `-F +/files/default.rcf`, `-F +/sys/fst.bin`). Kod `kaynak/files/default.rcf` ve `kaynak/sys/fst.bin` bekler.

`python -B araclar/rcf_codec.py` boş çeviri tablolarını yalnız yeni bir klasörde ilk çıkarma için üretir; mevcut CSV'nin üzerine yazmaz. Doldurulmuş `ceviri/metin.csv` ile:

```text
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

Bağımsız yapısal ve kaynak karşılaştırması: **HATA 0**, 2.556 arşiv üyesi, 3.163 İngilizce fiziksel kayıt, 2.648 değişen, 12 glif, 22 yeniden konumlandırılan üye; diğer dillerin ve tüm hedef dışı içeriklerin baytları aynıdır. Gerçek konsol üzerinde uygulama, yükleme ve ekran yerleşimi henüz test edilmemiştir.

HOME: 10 dil sütunu, 8 EN uyarı,14 I4 etiket ve 4 yeni RFNT glifi. Yerel 3 dosya; diğer dil alanları ve U8 üyeleri korunur. 2 RCF + 3 HOME = 5 gerçek patch parçası, 35331648B, HATA 0. Cihaz testi bekliyor.

## Wii güvenlik ekranları (İngilizce US/UK)

`ceviri/strap.csv` özgün kaynak SHA-256, İngilizce metinler ve düzenlenebilir Türkçe karşılıkları içerir. Sekiz benzersiz Pure3D 0x19005 görüntü (US/UK × 4:3/16:9 × A/B), `package/7efdcd91.p3d` ve dört ilgili başlangıç P3D üyesindeki 16 fiziksel kopyaya uygulanır. İki yazı alanı her ekranda yerelleştirildi: gri oyun alanı/bağlantı kancası uyarısı ve mavi bilek kayışı/kumanda/kılıf uyarısı. Toplam 194.337 benzersiz, 388.674 fiziksel native piksel/indis değişti. DXT1 üst parça ile 32 piksel ara dolgulu paletli TGA alt parça arasındaki metin doğru hizalandı. Kumanda, el, güvenlik çizimleri, logo ve diğer dillerin bütün baytları metin alanları dışında aynıdır. Özgün DDS/TGA başlıkları ve TGA paletleri birebir; TGA indisleri ve DXT1 blokları yalnız yazı alanlarında değişti. Ses, müzik ve video değiştirilmedi.

`araclar/strap_native.py` üretir; `araclar/strap_dogrula.py`, kaynağı/CSV'yi ayrıca okuyup bütün native blokları ve indisleri bağımsız karşılaştırır. **HATA 0**: 2.556 RCF üyesi, 1.183 benzersiz/3.163 fiziksel metin, 2.648 fiziksel değişiklik, 12 glif, 22 P3D yeniden yerleştirme; 16 fiziksel güvenlik ekranı. Yama boyutu aynı: 2 RCF + 3 HOME = 5 parça, 35.331.648 bayt. Cihaz testi bekliyor.

## İngilizce yasal bilgilendirme ekranı (30.12.2026)

Kaynağın `LEGAL_screen_English.tga` adlı Pure3D 0x19005 görselinin
16 birebir fiziksel kopyasında iki yasal bildirim Türkçeleştirildi
(32 fiziksel metin bölgesi). Özgün © 2007 Sierra Entertainment, Inc.
satırı, şirket adları, tarih, diğer diller, dört paletli dolgu
parçası, DDS/TGA başlıkları ve hedef dışındaki baytlar aynıdır.
İki DXT1 parçasında yalnız yazı alanlarında 766 benzersiz / 12.256
fiziksel blok değiştirildi, görsel önizleme okundu.

Düzenlenebilir `ceviri/legal.csv`, yerel `araclar/legal_native.py`
ve bağımsız `araclar/legal_dogrula.py` ana üretici/doğrulayıcıya
entegredir. Tüm 16 kopya önceki 22 yeniden yerleştirilen P3D
üyelerinde bulunduğundan RCF indeks, XML, HOME dosyaları ve önceki
ek verinin legal dışındaki tüm baytları birebir aynı kaldı.
**HATA 0**: 2.556 RCF üyesi; 35.331.648 bayt, 5 disk parçası.
Ses/müzik/video/diğer dil kaynakları değişmez.

İncelenen NameEntry ok/onay simgeleri metin içermediği için; özgün
oyun başlığı ve karma sanat eserleri ise görsel kimliği korumak
için aynen bırakıldı. Cihaz/Dolphin testi bekliyor.


### 31 Aralık 2026 — Türkçe redaksiyon

- İngilizce kaynak ve Fransızca karşılıklar üzerinden 57 benzersiz metin (116 fiziksel İngilizce kayıt) düzeltildi: pil/kumanda, kayıt/yükleme, görev ve iki kişilik bulmaca metinleri; yer adları ve Türkçe ekler.
- CSV kaynak sütunları ve kontrol dizileri doğrulandı. Özgün Pure3D/RCF dosyasındaki kaynak dil alanları üzerinden yeniden üretim yapıldı. Bağımsız doğrulama HATA 0; 5 yama parçası, 35,331,648 bayt. Font ve diğer dil içeriği doğal yapısında korundu. Wii/Dolphin testi yapılmadı.


### Düzenlenebilir native varlıklar (31 Aralık 2026)

Gerçek mevcut yama verisindeki altı yeni Titans_Large TGA glifi, sekiz strap ve bir İngilizce yasal bildirim dokusunun 60 fiziksel karo metin ROI'si varliklar/native_p3d/ altında saklanır. Native palet indeksli TGA maskeleri PNG P formatında, DXT1 bloklarının gerçek çözülen RGBA metin bölgeleri ve aynı bölgelerin birebir native blok baytları birlikte korunur. PNG değişmediyse özgün yama DXT1 blokları doğrudan kullanılır; düzenlenirse yalnız izin verilen metin bölgesi tekrar kodlanır. Kaynak chunk/atlas/palet/donor ve metrik kayıtları, URI yerine gerçek RCF/Pure3D üye ve ofset kimlikleri, source/target ROI SHA değerleri ve 33 fiziksel chunk eşlemesi planda yer alır. Kaynak TGA paleti ve atlasın tüm eski glifleri aynıdır; diğer doku alanları ve özgün medya kopyalanmaz.

varliklar/home_native/ altında 14 HOME I4 etiket PNG'si ve dört RFNT gerçek glif maskesi, kaynak donor/boş yuva/metric ve özgün native indeks SHA kayıtları ile saklanmıştır. Normal üreticiler düzenlenebilir maskeleri okur. Kaynak ve mevcut çeviri tabloları, beş yama parçası ve XML değiştirilmedi.

Kontrol: python -B araclar/native_assets.py; python -B araclar/home_assets.py; python -B araclar/yama_uret.py --check (çıktıya yazmadan byte-birebir denetim); python -B araclar/dogrula.py. Cihaz testi yapılmadı.

## Açılış ekranındaki gömülü font (02.01.2027)

Açılış ekranları `default.rcf` içindeki fontu değil, `main.dol` içine gömülü ikinci ve daha küçük font kopyasını kullanır; bu yüzden "ı" gibi harfler boş çıkıyordu. `araclar/dol_font.py` çeviri tablolarında geçmeyen altı harf yuvasına Ğ ğ İ ı Ş ş yazar ve yalnız değişen baytları Riivolution `<memory>` yaması (`files/dolfont_*.bin`) olarak üretir; `main.dol` dağıtılmaz. `yama_uret.py` için `kaynak/sys/main.dol` de gerekir. Dolphin'de doğrulandı.
