# Call of Duty: World at War (Wii) Türkçe yama

| Alan | Değer |
|---|---|
| Oyun | Call of Duty: World at War |
| Title ID | `RVYP52` |
| Bölge | PAL (UK/FR) |
| WBFS klasörü | `Call of Duty (Wii) UK FR [RVYP52]` |
| Kaynak imaj | `E:\wbfs\Call of Duty (Wii) UK FR [RVYP52]\RVYP52.wbfs` (4108 MiB) |
| Durum | Tamamlandı — `DATA/files/english/*.ff` içindeki 20 FastFile'daki 12.452 localize metni (9.206 benzersiz anahtar) Türkçe; `code_post_gfx.ff` ve `code_post_gfx_mp.ff` içindeki 7 oyun fontuna 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) eklendi; 20 FF dosyalık Riivolution yaması hazır. |

## Klasör düzeni

- `ceviri/strings.csv`: `ANAHTAR, DOSYA, EN, TR` (9.206 anahtar; İngilizce kaynak ve Türkçe çeviri).
- `araclar/yama_uret.py`: metin + font yamasını üretir, `yama/riivolution/RVYP52.xml` dosyasını yazar.
- `araclar/dogrula.py`: üretilen FF/XML/font yapısını kaynakla karşılaştırır (`HATA 0`).
- `yama/riivolution/RVYP52.xml` + `yama/riivolution/RVYP52/files/english/*.ff`: SD karta `SD:/riivolution/` altına kopyalanacak yama.

## Çalışma notları

- **Kaynak çıkarma:** `wit extract "E:\wbfs\Call of Duty (Wii) UK FR [RVYP52]\RVYP52.wbfs" --dest %TEMP%\opencode\wii\RVYP52\kaynak --files="+/files/english/*" --files="+/files/french/*" --files="+/files/*.str" --overwrite`. Yalnızca `english/` klasörü yamanır; `french/` dokunulmamıştır.
- **FF biçimi:** `IWffu100` + sürüm `00 00 01 9B` (big-endian) + tek zlib akışı. Açılan zone: 56 baytlık başlık (`ZoneSize` @0x00, `BlockSizeLarge` @0x18, `scriptStringCount` @0x28, `assetCount` @0x30), script string havuzu, asset tablosu (8 bayt/asset: tür BE + `0xFFFFFFFF`) ve asset verisi. Wii, PC asset tür numaralarını kullanır (`localize`=0x17, `rawfile`=0x20, `font`=0x14).
- **Metin:** Satır içi localize kayıtları `8 x 0xFF + değer\0 + ANAHTAR\0` biçimindedir; değerler Latin-1 baytlarıdır, yeni uzunluklarında yeniden yazılır ve `ZoneSize` ile `BlockSizeLarge` farka göre güncellenir. Aynı değeri paylaşan işaretçili kayıtlar (tipik olarak `WEAPON_*_SCOPED/BAYONET` gibi türev anahtarlar) değiştirilmedi; metinleri kendi satır içi kayıtlarından gelir. Çeviri Google çeviri toplu uç noktasıyla üretilip `^1` renk kodları, `&&1` yer tutucuları ve buton kontrol baytları korundu.
- **Türkçe bayt kodları:** `ç, Ç, ö, Ö, ü, Ü` Latin-1'de zaten var; fontta boş duran C1 kodları kullanıldı: `ğ`=0x81, `Ğ`=0x8D, `ı`=0x8F, `İ`=0x90, `ş`=0x9D, `Ş`=0x9E.
- **Font:** `code_post_gfx.ff` ve `code_post_gfx_mp.ff` içinde 9 font asseti ve ortak `~gamefonts_wii-a` atlası (512x1024, I4, 8x8 kutucuklu) bulunur. Her font kaydı 24 bayt: `letter(u16 BE), x(u8), y(s8), dx(u8), genişlik(u8), yükseklik(u8), dy(u8), s0,t0,s1,t1 (4 float BE)`; UV = `((x+0.5)/512, (y+0.5)/1024, ...)`. Atlasın alt boş şeridine (y>=888) 7 oyun fontunun her biri için g/G + breve, G + breve, noktasız i, noktalı I, s/S + çengel glifleri yazıldı (42 glif). 253 glifli fontlarda 0x81.. kodları hazır boş kayıtlardı; 206 glifli fontlarda kullanılmayan `¡¢£¤¥¦` (0xA1..0xA6) kayıtları bu kodlara çevrildi. Yalnızca ASCII içeren 2 geliştirici fontu (`devfonts_glow`, `bigDevFont`) atlandı.
- **Yama:** `yama/riivolution/RVYP52.xml` + `files/english/` altında 20 `.ff` dosyası (~252 MB). `araclar/yama_uret.py` kaynaktan yeniden üretir; `araclar/dogrula.py` başlık/zone boyutu/localize baytları/paylaşımlı kayıtlar/font glifleri/XML için **HATA 0** verir.
- **Bilinen sınır:** Yama yalnızca İngilizce dil klasörünü hedefler; oyunu Fransızca dilde başlatan konsolda etkisi olmaz. Gerçek donanım/Dolphin üzerinde oyun içi test yapılmadı.

## Özgün dil karşılaştırması: yalnız olağan arayüz

`ceviri/dil_karsilastirma.csv` gerçek UK/FR kaynaklarında İngilizce ve Fransızca code_post_gfx.ff / code_post_gfx_mp.ff dosyalarındaki açıkça izinli olağan menü, görüntü, ses, dil, altyazı, profil, kayıt ve bağlantı etiketlerini native ASCII key ve dosya adı ile karşılaştırır. 268 farklı dosya/anahtar, 535 fiziksel kaynak kullanımı; bir dil anahtarı eksik, birden çok aynı anahtar yok. UI/UI_MP kaynakları da seçmeli kaynak olarak denetlendi, byte biçiminde bu inline anahtarlara sahip kayıt bulunmadı. DE/IT/ES/JP/NL kaynak dil klasörü gerçek FST'de yoktur. Silah, hedefleme, çatışma ve taktik metinleri kapsam dışıdır; bunların metinleri açılmadı veya tabloya alınmadı.

`ceviri/dil_karsilastirma_fiziksel.csv` seçili özgün kaydın marker+Latin-1 raw değer+NUL+native ASCII key+NUL dizisinin birebir kaynak byte kanıtını, zone içi mutlak offset/uzunluk ve kontrol bloklarının byte konumu/hex değerini içerir. Her iki kaynak locale farklı ham değerleri aynen korunur; mevcut TR yalnız aynı seçili anahtarın önceki yama içindeki değerinden okunur. `ceviri/dil_kaynaklari.json` sekiz özgün FST FF/zone SHA değerlerini ve tam ordinary allowlist'i belgeler.

`python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız seçili sekiz kaynak FF'yi yerel diskten okur; `--check` salt okunur olağan UI doğrulamasıdır. Mevcut canonical ve 20 yama dosyası/XML byte-byte değişmedi. Tüm oyun FF arşivleri yeniden çıkarılmadığından eski tam doğrulayıcı bu kaynak denetiminde çalıştırılmadı; kapsam yalnız kaynak ordinary UI karşılaştırmasıdır.

## Düzenlenebilir native oyun fontu girdileri

`varliklar/glifler/I4_42glif_calisma.png` mevcut 7 yazı tipindeki 42 Türkçe I4 glif hücresini kayıpsız 4-bit alfa ×17 L PNG olarak saklar. İki code_post kaynağının font tablosu ve kaynak/target atlas SHA'ları birebir aynı: 42 benzersiz çalışma hücresi, iki FF içinde 84 fiziksel glif kaydına bağlanır. `glif_manifest.json` her gerçek FST FF dosyası SHA/ofset, özgün atlas/font kayıt SHA, kaynak temel glif native kaydı/ROI/piksel SHA, özgün hedef yuva kaydı/alias, hedef native 24 bayt metrik/UV ve çalışma ROI SHA kanıtını tutar. Geliştirici fontları ve özgün atlasın yama alanı dışında kalan pikselleri değiştirilmez.

Normal `font_yamala` artık kayıtlı PNG'deki glif maskelerini doğrudan native I4 atlasına yükler; kaynak atlas/native font kayıt SHA, kaynak yuva ve temel glif, hedef kayıt/ROI doğrulanır. Yalnız 42 izinli atlas hücresinin nibble'ları ve 42 önceden uygulanmış hedef native kayıt yazılır; zone'un diğer baytları birebir korunur. `python -B araclar/glif_varliklari.py --check` iki mevcut FF'nin yalnız özgün font/atlasını geri koyduğu bellek görünümüne kaydedilmiş maskeleri uygular ve tam mevcut zlib payload'larını byte eşit yeniden üretir. `--export` mevcut yama maskelerini çıkarır, düzenlenmiş girdilerin üzerine yazmaz. Bellek içi tek piksel düzenlemesi yalnız bir I4 nibble'ını değiştirdi, native metrikler aynı. Bu salt font denetiminde oyun metinleri açılmadı/çevrilmedi, büyük kaynaklar çıkarılmadı; tam eski oynanış doğrulayıcısı çalıştırılmadı. Cihaz testi bekliyor.

## Güvenli yeniden üretim

`yama_uret.py` mevcut yama dizinini artık silmez. Mevcut doğrulanmış XML'nin 20 gerçek İngilizce FF hedefi sabit preflight kapsamıdır; XML byte'ları değiştirilmez. `--preflight` kaynak ve hedef yollarını denetler, eksik kaynak varsa hiçbir yama dosyasına dokunmaz. `--check` yalnız tüm gerekli kaynaklar hazırsa 20 hedefi oyun-özel ayrı geçici dizinde üretip mevcut payload SHA'larıyla karşılaştırır, yayınlamaz. Normal üretim tüm hedefleri önce hazırlar/doğrular, kaynak/CSV/XML ve mevcut payload SHA'larının değişmediğini tekrar kontrol eder; yalnız farklı olan beklenen hedefleri atomik olarak değiştirir. Önceki payloadların hard-link yedekleri, yayın hatasında geri yüklenir; geri yükleme de başarısız olursa eski yedekler korunur. Aynı payloadlar ve ilgisiz dosyalar yazılmaz/silinmez.

Mevcut yerel kaynak setinde yalnız 2/20 gerekli orijinal FF (code_post_gfx ve code_post_gfx_mp) hazır; diğer 18 kaynak çıkarılmadı. `--preflight` ve `--check` güvenli şekilde eksik kaynakla durdu, mevcut 20 FF + XML toplam SHA256 birebir kaldı. Küçük sentetik dosyalarda tek değişen hedefin atomik yayını ve ikinci hedefte yapay hata sonrası önceki iki payload'ın geri yüklenmesi doğrulandı. Tam oyun yeniden üretimi yapılmadı; iki font FF payloadının exact denetimi ayrı HATA 0.


### Dolphin 2612 açılış testi

Önceki değişken uzunluk yöntemi açılışta bellek hatası veriyordu. FF içindeki paylaşılan konumları korumak için kısa çeviriler boşlukla tamamlanır. Sığmayanlar CSV’de korunur ve oyun içinde özgün dilde kalır. 13.408 fiziksel kaydın 5.725 tanesi değişti. Dolphin 2612 Türkçe profil ekranına ulaştı. Tüm bölümler ve gerçek Wii test edilmedi.
