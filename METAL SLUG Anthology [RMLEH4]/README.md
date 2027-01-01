# Metal Slug Anthology Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Metal Slug Anthology |
| Title ID | `RMLEH4` |
| Bölge | USA |
| WBFS klasörü | `METAL SLUG Anthology [RMLEH4]` |
| Kaynak imaj | `E:\wbfs\METAL SLUG Anthology [RMLEH4]\RMLEH4.wbfs` (1570 MiB) |
| Veri dosyası sayısı | 89 |
| Durum | Kısmi - DOL menü ve galeri/röportaj, 5 yerel font, HATA 0; arcade görsel ve RAM cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 16, metin (txt/xml/json/ini): 9, CSV tablo: 4 |
| Dosya listesi | [`raporlar/dosya-listeleri/RMLEH4.txt`](../raporlar/dosya-listeleri/RMLEH4.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RMLEH4.xml` ve `riivolution/RMLEH4/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Türkçe yamanın kapsamı

- Derleme ana menüsü ve Metal Slug 6 arayüzü: 133 farklı özgün İngilizce dize, 258 fiziksel sabit uzunluklu metin; ana menü, ayarlar, kumanda seçimi, kayıt ve Wii disk/bellek uyarıları. Satır sonları, `%s`/`%d` format kontrolleri ve `WII:` öneki korunur. Sabit uzunluk kısıtı nedeniyle birkaç dar düğme etiketi kısaltılmıştır.
- `interview_EN.txt` içindeki 89 İngilizce röportaj paragrafı ve `unlockable.tbl` içindeki 31 galeri etiketi Türkçeleştirildi. Metin yapısı, kaynak sütunları ve galerinin teknik alanları aynen korunur. Orijinal `music*.txt`, müzik/ses dosyaları ve arcade ROM oyunlarının özgün piksel metinleri değiştirilmedi.
- Native Terminal Reality FPSFONT beş C8 atlası ve eşleşen FNT tabloları: toplam 60 Türkçe harf doğrulandı. 42 eksik ya da Latin-5 biçiminde yeniden eşlenen glif, özgün harf gövdeleriyle oluşturuldu. GCBART.POD ve GCBARTB.POD yazı tipi tablolarındaki aynı değişiklikler tutarlıdır. Dize ve font eşleşmesi tek baytlı CP1254 (Latin-5) üzerinden yapılır; özgün Fransızca, Almanca, İspanyolca ve İtalyanca alfa glifleri korunur. Kullanılmayan Latin-1 ÐÝÞðýþ yuvaları Türkçe ĞİŞğış olarak yeniden eşlenmiştir.
- FST yolları: `/emu.dol`, `/ms6.dol`, `/interview_EN.txt`, `/unlockable.tbl`, `/GCBART.POD`, `/GCBARTB.POD`. Sistem ana DOL dosyası FST üyesi olmadığından gerçek DOL bölüm adresleriyle, özgün bayt guard'lı 153 Riivolution RAM metin yaması kullanılır. `/emu.dol` ve `/ms6.dol` için aynı OFS doğrulanmış seyrek dosya parçaları uygulanır.
- 25 dosya parçası toplam 1.010.333 bayt + XML. POD3 arşiv girdi, başlık, dizin ve audit CRC-MPEG2 değerleri yeniden hesaplanır; yalnız 15 yazı tipi tablosu/atlası yeni konumlarına alınır, diğer kaynakların tüm baytları korunur.

## Yeniden üretme ve doğrulama

Orijinal WBFS'den WIT ile seçmeli olarak `GCBART.POD`, `GCBARTB.POD`, `emu.dol` dosyalarını `%LOCALAPPDATA%/Temp/opencode/wii/RMLEH4/kaynak/DATA/files/`; `ms6.dol`, `interview_EN.txt`, `unlockable.tbl` dosyalarını `%LOCALAPPDATA%/Temp/opencode/wii/RMLEH4/select/DATA/files/`; veri bölümündeki sistem `main.dol` dosyasını `%LOCALAPPDATA%/Temp/opencode/wii/RMLEH4/select/DATA/sys/` yoluna çıkartın. Düzenlenen çeviri CSV'leri `ceviri/` altındadır:

```powershell
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

Bağımsız doğrulama HATA 0: 258 DOL dizesi, 153 RAM adresi/orijinal guard, 89 röportaj kaydı, 31 galeri kaydı, 737 POD girdi, 15 değişen girdi, 60 Türkçe glif. Eski atlas baytları korunmuş ve Türkçe glifler görsel olarak denetlenmiştir. Gerçek Wii/Dolphin çalışma zamanı testi yapılmadığından RAM yamasının yükleme zamanlaması ve oyunun tek baytlı font kod sayfası ile çalışması test edilmelidir. Özgün arcade ROM grafikleri, yalnız görsel uyarılar bu kapsam dışında kalır.

HomeButton2 ve HomeButton3: 16 EN uyarı,29 I4 etiket (HOME3 Kullanım Kılavuzu dahil),8 RFNT glifi. Orijinal yedi dil verisi ve kaynak dokuları korundu, 6 ek disk dosyası ile tüm 31 disk ve153 RAM hedefi 1.898.905B HATA 0.

## Native Wii bilek kayışı ekranı

- GCBART.POD içindeki `ART\WII_STRAP.TEX`, `ART\WII_STRAP_EN.TEX`, `ART\WII_STRAP_OLD.TEX` üç native C8 kaynağın iki ayrı metin alanı Türkçeleştirildi (altı fiziksel bölge, iki tekil uyarı, 57.185 değişen indeks). Özgün cyan/gray/red renk paleti, kontrolcü, el, kayış, bağlantı ve ok çizimleri, saydam dış alan, tüm başlık/palet baytları ve seçili dikdörtgenlerin dışındaki bütün native indeksler byte-exact. Üç son native önizleme görsel olarak incelendi.
- Düzenlenebilir `ceviri/strap.csv`, kaynak SHA256/ölçüler ve tam bölge koordinatları; `araclar/strap_native.py` üreticisi ve bağımsız `dogrula.py` kaynak/CRC/ROI doğrulaması. Önceki 15 font girdisi, tüm 153 özgün guard'lı RAM düğümü, DOL parçaları, röportaj/galeri ve HOME verisi değiştirilmedi. 18/737 POD girdisi değiştirilmiş; önceki yamaya göre yalnız üç TEX içeriği değişti. Yeni GCBART.POD_part01.bin 2.297.874 B (SHA256 `530f147a2585bc76fb7cb631a63bed041dbaa279e532bd804382ad692dbd8e9d`); 31 disk parçası 3.473.401 B. Tam `yama_uret.py` ve `dogrula.py` HATA 0, Wii/Dolphin testi yapılmadı.
- Yükleme ana grafiklerinin metni özgün kompozisyonla örtüşüyor; demo uyarısı geliştirme kalıntısı. Bu görseller, arcade oyun grafikleri, logo/marka, müzik/ses/video ve oynanış kontrolleri aynen korunur.

30.12.2026: Özgün İngilizce kaynak byte dizileri ve CP1254 sabit yuvalarıyla karşılaştırılarak 17 sıradan derleme/sistem menü metni redakte edildi (38 fiziksel kayıt, 12 mevcut disk parçası ve 20 RAM değer alanı güncellendi). Kontrol işaretleri, adresler, özgün RAM guard baytları, komutlar, diğer DOL baytları, arcade ROM/oyun içeriği, müzik/ses/video ve diğer yama parçaları birebir korunmuştur. Dosya kapsamı ve boyutu aynı; 31 disk parçası / 153 RAM hedefi / 3.473.401 B, HATA 0. Cihaz testi yapılmadı.

31.12.2026: İngilizce özgün DOL yuvalarıyla doğrulanan 12 genel menü ifadesi (22 fiziksel kayıt) redakte edildi. Oyuncu tuşları, kumanda seçenekleri, lobi, çizim arşivi ve dosya silme etiketleri düzeltildi. 6 mevcut sabit boyutlu disk parçası ve 12 RAM değer alanı güncellendi; özgün RAM guard, kaynak metin yuvası, kontrol işaretleri, diğer DOL baytları ve tüm diğer yama içerikleri korunmuştur. Bağımsız doğrulama HATA 0: 258 DOL metni, 153 RAM hedefi, 31 disk parçası / 3.473.401 B. Cihaz testi yapılmadı.

31.12.2026: HOME üretim kaynağı bağımsızlaştırıldı. RMLEH4 gerçek WBFS FST `/HomeButton2/` ve `/HomeButton3/` altında üçer kaynak (home.csv 3.590 B, home_nosave.csv 2.520 B, ARC 432.160/444.160 B) doğrulandı; altısı kendi diskinden seçmeli yeniden çıkarıldı. ROLP8P ile yalnız HomeButton2 U8 ARC birebir; iki CSV ve HomeButton3 ARC farklı, kullanılmayan `home.py` sibling sabiti kaldırıldı. `ceviri/home_sources.json` kaynak disk, FST yolları, boyut ve SHA256; `araclar/home_source.py --extract` yalnız altı kaynağı oyun-özel temp yoluna hazırlar; `home_source_dogrula.py` bağımsız gerçek disk FST/hash denetimi. Altı HOME yaması oyun-yerel CSV/codec ile bellek içinde yeniden üretildi ve mevcut çıktıyla birebir. Bütün 31 disk parçası ve 153 RAM bildirimini içeren XML byte-exact; tam HATA 0. ROM/oyun içeriği, kaynak E: ve ses/müzik/video değiştirilmedi; cihaz testi yapılmadı.

### Düzenlenebilir native varlıklar (31.12.2026)

`varliklar/native/` içinde 67 PNG ve SHA/ölçü/ROI manifesti: beş FPSFONT için 42 native C8 glif hücresi, üç C8 kayış dokusunda altı yazı alanı, ortak HOME fontu için dört I4 glif (sekiz fiziksel), 15 benzersiz HOME I4 yazı maskesi (29 fiziksel). C8 maskeleri paletteki gerçek 0–255 indeksleri taşır; RGB5A3 paletteki 256 native sözcük manifestte saklanmıştır. I4 PNG değerleri 17’nin katı olan 16 gerçek gri seviyedir. Native FNT eski/yeni metrikleri, yeni satırın tam sayısal biçimi, kaynak/çıktı SHA ve GCBARTB FNT alias kanıtı, HOME gerçek kaynak/çıktı üye SHA değerleri ayrı kayıtlıdır. Orijinal atlas, ROM, sanat, ses, müzik ve video depoya kopyalanmadı.

Normal `araclar/yama_uret.py` bu düzenlenebilir girdileri doğrudan kullanır. `python -B araclar/native_assets.py --check` mevcut iki POD seyrek çıktısı ve iki HOME U8 arşivini bellekte byte-exact doğrular; `dogrula.py` bağımsız disk/RAM/CRC ve native dış alan denetimidir. Bellek denemesinde her dört girdi tipi için tek piksel düzenlemesi yalnız bir native baytı değiştirdi. Kayış metin CSV değişikliği için eşleşen PNG de güncellenmelidir. Mevcut 31 disk parçası, XML ve çeviri tabloları değişmedi; cihaz testi yapılmadı.

01.01.2027: Menü/DOL 258, röportaj 89, galeri 31, HOME 8+15 ve kayış 6 olmak üzere 407/407 canonical metin/görsel etiket satırı EN/TR tek tek incelendi. HOME gerçek JA/DE/FR/ES/IT/NL kaynakları mevcut; diğer metinlerin diskinde yalnız EN röportajı bulunuyor. 2 menü kaydı (iki disk ve iki RAM uygulaması) ve 5 röportaj paragrafı düzeltildi: Gör: %s, Allen O'Neil'in sağ dönmesi, konseptin geliştirilememesi, casual oyuncu, odaklanma. CP1254 yuva boyutu, satır sonu, paragraf ayraçları ve eski grafik/fontlar korundu. Tam üretim 31 disk/153 RAM/3.473.384 B; bağımsız HATA 0. Cihaz testi yok.
