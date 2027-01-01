# Mortal Kombat: Armageddon Türkçe yama (RKMP5D)

## Durum

**Kısmi, yapısal doğrulama HATA 0.** PAL / RKMP5D. Çeviri, oyun diskindeki özgün İngilizce verilerden hazırlanmıştır. İngilizce seçeneği üzerinden çalışır.

- 3.142 benzersiz metin, 6.426 fiziksel kullanım incelendi; 2.980 metin değiştirildi; 162 özel ad, yorum, teknik veya değişmez kayıt kaynakta bırakıldı.
- `mk7.dol` içindeki 70 İngilizceye özel sabit uzunluklu dize incelendi; 69 Türkçeleştirildi. Orijinal kapasite aşılmadı, diğer dil işaretçileri ve ikili kod değiştirilmedi.
- `gameart.ssf` içindeki 10 gerçek İngilizce metin fontuna Türkçe karakter desteği eklendi/doğrulandı (12 glif × 10 font = 120). Native CI8 GX doku ve RGB5A3 palet, diğer glifler ve alt dosyalar korunur.
- 9 diskteki gerçek dosya yoluna eşlenen Riivolution çıktı dosyası (yaklaşık 53,5 MiB). 6 SEC arşivi, iki Krypt tablosu ve `/mk7.dol`.
- Biyografiler, hareket listesi, Konquest, Krypt, genel oyun dizeleri, Motor Kombat ve yerelleştirilmiş DOL metinleri kapsamdadır.
- `screen_engine.ssf` ve diğer aday görsel/komut arşivlerinde aynı native string_list tablosu bulunmadı. Görüntüye gömülü arayüz yazıları, sesler/filmler ve tespit edilen dışındaki yürütülebilir metinler Türkçeleştirilmemiştir. Cihaz/Dolphin testi yapılmadı.

## Yeniden üretim

Kaynak disk `E:\wbfs\Armageddon [RKMP5D]\RKMP5D.wbfs` yalnız okunur. Gerekli oyun dosyaları
`C:\Users\furka\AppData\Local\Temp\opencode\wii\RKMP5D\kaynak` altına WIT ile seçmeli çıkarılır:
`files/art/bio_text.ssf`, `gameart.ssf`, `kart.ssf`, `konquest_common.ssf`, `krypt.ssf`, `movelist.ssf`, `kryptdata.bin`, `kryptdata_en.bin`, `files/mk7.dol`, `sys/fst.bin`. Kaynak disk değiştirilmez.

```powershell
python araclar/yama_uret.py
python araclar/dogrula.py
```

- `ceviri/metin.csv`: özgün metin, fiziksel kullanım sayısı, sınıflandırma ve Türkçe metin. `ceviri/dol.csv`: bağımsız DOL sabit alanları.
- `araclar/ssf_codec.py`: native SEC, string_list, Krypt kayıt/işaretçi çözümleyici ve yeniden paketleyici. CP1254 Türkçe dizeler, özgün kontrol kodları, 4/32/2048-byte hizalamalar ve kapsam dışı üyeler korunur.
- `araclar/font_native.py`: gerçek CI8 atlas içindeki Türkçe glifler; değişmeyen metrik ve pikseller karşılaştırılır.
- `araclar/dol_native.py`: yalnızca İngilizceye özgü ve aynı dil tablosu dışından referans alınmayan DOL dizelerini sabit kapasiteli değiştirir.
- `araclar/dogrula.py`: kaynak metin ve CSV metadata, sıralı kontrol kodları, tüm yeniden paketlenmiş metinler, değişmeyen arşiv üyeleri, Krypt kayıtları, DOL byte aralıkları, fontlar ve FST yolları tekrar okunarak doğrulanır.
- `raporlar/yerel_durum.json`: doğrulanmış CSV SHA256 özetleri ve kapsam sayıları.

Kurulum: `yama/riivolution` içindeki XML ve oyun klasörünü SD kartın `riivolution` dizinine kopyalayın, Türkçe seçeneğini etkinleştirin. 

HOME yerel Türkçe: 8 uyarı/14 I4 etiket/4 yeni RFNT glifi; 12 FST56.508.036B, 9 eski dosya aynı; tam bağımsız HATA 0. Cihaz testi bekliyor.

Bağımsız Wii güvenlik ekranı: RGB5A3 768×512 HomeButton2/wii-strap.tpl; iki metin alanı, 22.049 değişen native kelime, kırmızı vurgu ve özgün çizimler korunur. Önceki 12 hedef birebir, toplam 13 FST, tam bağımsız HATA 0. Cihaz testi bekliyor.

Native grafik metinleri: üç mevcut SEC/SSF arşivinin yalnız İngilizceye ait alt üyelerinde 11 görsel etiket (RAUNT, DAYANIKLILIK, KIRICI, HADİ!, KONTROL NOKTASI, MÜKEMMEL!, AFERİN!, HARİKA! ve üç HARİTAYA DÖN). Kaynak CI8 paletleri, başlıklar, özgün B simgeleri, metin alanı dışındaki pikseller ve tüm diğer alt üyeler birebir; toplam 86.271 değişen CI8 indeksi. `ceviri/raster.csv`, `araclar/raster_native.py` ve `araclar/raster_dogrula.py` ile yeniden üretim ve bağımsız denetim. 13 FST yolu ve XML değişmedi; 10 diğer yama dosyası birebir. Oyun içinde test yapılmadı. Wii kumanda seçim ekranında tüm dil kopyalarında ortak metin pikselleri nedeniyle özgün sanatın güvenli geri kazanımı mümkün olmadığından ekran korunmuştur.

## Screen Engine yerel menü kaynakları

`screen_engine.ssf` 440 SEC alt arşivinde İngilizce, İspanyolca, Almanca, Fransızca ve İtalyanca ayrı gruplar halinde saklar. İlk İngilizce kaynak taramasında 1.115 fiziksel `Strings/English-US/<anahtar>/\uXXXX...\u0000` metni ve 527 farklı kaynak metin (sayı, yer tutucu ve özel adlar dahil) bulundu. Ana menü, duraklatma ve uyarı penceresi İngilizce grupları 5, 35, 55 içinde `ceviri/screen_menu.csv` ile 65 fiziksel metin (57 farklı) Türkçeleştirildi. Her STRINGS üyesinin özgün byte uzunluğu, satır sırası, dil adı, anahtar, CRLF, NUL sonlandırıcı, kullanılmayan kayıt ve SEC dizin ofsetleri aynıdır. Türkçe karakterler yerel 8-bit font yuvasındaki CP1254 kodlarıyla kaçış dizisine çevrilir; 9 gerçek isim eşleşmeli MET/CI8 font çiftinde tüm 12 Türkçe glif (108 kapsam) doğrulandı. 4.655 yerel CI8 indeksi / 721 metrik baytı değişti; palet ve diğer glifler birebir. Global minionCond_18 zaten yamalıdır.

`araclar/screen_native.py` ve bağımsız `araclar/screen_dogrula.py`: 353.161.216 B arşiv yerine 21 sabit ofsetli 396.676 B parça. Önceki 13 FST yama dosyası birebir; toplam 14 FST yolu / 34 Riivolution düğümü 57.691.208 B. Müzik/ses/video, diğer diller, özgün sanat ve hedeflenmeyen bütün üyeler değiştirilmez. HATA 0; cihaz/Dolphin testi yapılmadı. Kalan Screen Engine İngilizce metinleri ayrı kapsamdır.

Ek kaynak salt okunur çıkarılır:
```powershell
& "..\araclar\wit\wit.exe" extract 'E:\wbfs\Armageddon [RKMP5D]\RKMP5D.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\RKMP5D\dot_menu" --overwrite --psel DATA --files '+*screen_engine.ssf'
```

Screen Engine ikinci kapsam: Galeri, duraklatma/kayıt, profil, ekran/ses ayarları ve oyun oturumu gruplarında 128 ek fiziksel EN kayıt; bütün 60 yükleme ekranında SCREEN yerleşimindeki LOADING___ → loading_font kaynak bağı doğrudan doğrulanarak 60 ek kayıt. Yükleme metni YÜKLEME... özgün 10 karakterlik yuva ve 181→182 doğal glif piksel genişliğine uyar. Her 69 STRINGS üyesinin byte uzunluğu, tüm anahtarlar/CRLF/NUL ve denetim işaretçileri korunur. Toplam 253 fiziksel/138 benzersiz menü metni; 76 font yüzü ×12 Türkçe glif = 912 kapsam; 151.351 değişen CI8 indeks ve 13.217 metrik baytı. 221 sabit kaynak aralığı 3.308.588 fiziksel B; ortak yükleme fontu ve aynı parça içerikleri yeniden kullanılmakta, 83 ayrı dosya 841.476 B. Önceki 34 XML düğümü ve dosyaları birebir. Toplam 14 FST yolu / 234 düğüm, 60.603.120 mantıksal B, 58.136.008 depolama B. Tüm kaynak taraması 1.115 fiziksel/527 benzersiz kayıttır; 862 fiziksel/439 benzersiz kaynak kullanımına henüz dokunulmadı (389 tamamen çevrilmemiş farklı metin; yer tutucular, rakamlar ve özel adlar dahil). HATA 0; cihaz testi bekliyor.

Screen Engine üçüncü kapsam: 10/30/45/75/80/85/90/100 İngilizce gruplarında görünüm ve biyografi, yarış/pist, duraklatma, oturum ve çevrim içi menülerde 256 ek fiziksel metin, 16 ek isim eşlemeli font çifti. Özel komut/ikon fontları ve özgün kontrol mekanikleri değiştirilmedi. Toplam 509 fiziksel / 292 farklı kaynak metin, 92 font yüzü / 1.104 Türkçe glif kapsamı, 161.680 değişen CI8 indeksi ve 14.636 metrik baytı, 261 sabit ofset aralığı 4.194.568 fiziksel B; 123 benzersiz parça 1.727.456 B. Toplam 14 FST yolu / 274 XML düğümü, 61.489.100 fiziksel B / 59.021.988 depolama B; önceki 234 XML düğümü ve çalışma ağacındaki fiziksel veri korunur. Sekiz eski ASCII içerikli .bin dosyasının Git LF normalizasyonu kaynak CRLF boyutunu bozduğu saptandı ve düzeltildi; parts/.gitattributes tüm .bin verisini ikili olarak korur. Kalan kaynak 606 fiziksel / 249 benzersiz kullanım (290 sayısal/tek karakterli/yer tutucu, 316 diğer; 235 tamamen çevrilmemiş farklı kaynak) henüz uygulanmadı. HATA 0; cihaz testi yapılmadı.

Screen Engine dördüncü kapsam: 126 ek fiziksel EN metin; görünüm, galeri, ana menü uyarıları, profil kayıt/bellek hataları, yeniden başlatma, görüntü ayarı, çevrim içi izin/hesap uyarıları ve genel oynatma arayüzü etiketleri. Şarkı adları, müzik/ses/video, özel isimler, oyun kontrol birleşimleri, kontrol mekanikleri ve sabit yer tutucular korunmuştur. 509 önceki çeviri satırı ve 274 önceki XML düğümü birebir; yalnız 17 mevcut STRINGS parçasında bu yeni satırlar değişti, önceki satırlar ve dosya boyutları aynen kaldı. 1 yeni 808 B STRINGS parçası. Toplam 635 fiziksel / 378 benzersiz kaynak menü metni, 92 font yüzü / 1.104 Türkçe glif kapsamı, 262 sabit aralık 4.195.376 fiziksel B; 124 farklı parça 1.728.264 B depolama, 14 FST / 275 düğüm 61.489.908 fiziksel B / 59.022.796 depolama B. Kalan 480 fiziksel kullanım / 151 benzersiz kaynak (149 tamamen çevrilmemiş farklı kaynak): 290 sayısal/tek karakter/yer tutucu; diğer 190 arasında özgün adlar, özel komut alanları ve sınırlı yükleme başlığı glifleri bulunuyor. OptimusPrSemiBold 21 yükleme grubundaki dayanıklılık/eğitim başlıkları özel atlas/metrik eşlemesi güvenle doğrulanmadığı için korunmuştur. Bağımsız HATA 0; Wii/Dolphin testi yapılmadı.


Screen Engine beşinci redaksiyon: 14 klavye düğmesi (SİL, BİT, BOŞ, BÜY.) beş İngilizce menü grubunda İspanyolca, Almanca, Fransızca ve İtalyanca karşılıklarıyla ve SCREEN düğme bağlarıyla doğrulandı. Ayrıca dört fiziksel yeniden deneme/bölümü baştan başlatma ifadesi düzeltildi. Toplam 649 fiziksel / 382 benzersiz kaynak menü metni; yalnız sekiz mevcut STRINGS parçası değişti. XML, fontlar, özgün sanat, diğer diller, medya, özel komutlar ve 262 sabit aralık korunur. Cihaz/Dolphin testi yapılmadı.


### Düzenlenebilir yerel varlıklar (31.12.2026)

Mevcut yamanın gerçek CI8 glifleri ve görsel yazı bölgeleri \`varliklar/native_ci8/\` altında yerel palet indeksli PNG olarak saklanır. 102 fiziksel font yüzü, 28 benzersiz kaynak font çifti, 204 benzersiz metrik değişikliği ve 11 görsel etiket; 163 benzersiz PNG. Kaynak SEC üye kimlikleri, kaynak atlas/metric SHA256, kutular, eski/yeni 36 bayt metrik, özgün RGB5A3 palet, native indeks özeti ve ortak kutu eşlemeleri plana dahildir. Aynı glif kutusunu paylaşan alias kayıtları tek PNG'yi kullanabilir. Diğer atlas bölgeleri korunur.

\`varliklar/sdk_native/\`: 14 gerçek HOME I4 etiket PNG'si, 4 RFNT glif PNG'si (native 4-bit değerleri ×17, kaynak/donor/yuva/metrik kanıtı), iki güvenlik ekranı RGB5A3 metin bölgesi (16-bit ham native kelime PNG). Özgün resimler ve arşivler kopyalanmaz. Normal üreticiler artık bu düzenlenebilir maskeleri doğrudan okur; eski prosedürel CI8/SDK raster kodu yalnız açıkça çağrıldığında kullanılır. Yeni glif veya metin düzenlemesinin ardından native plan ve kontrol çıktıları bilinçli olarak güncellenmelidir.

\`python -B araclar/native_assets.py\`, \`python -B araclar/sdk_assets.py\`, \`python -B araclar/yama_uret.py --check\` ve \`python -B araclar/dogrula.py\`: mevcut 137 çıktı üretimi ve XML byte-birebir, HATA 0. Canonical CSV, mevcut yama ve kaynak disk değiştirilmedi; cihaz testi yapılmadı.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/metin.csv`: 3142 kayıt (11 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.

## Konquest diyalogları ve karakter yaratma menüsü

- Bölüm arşivlerindeki `chapterN_dialog_text` tabloları (51 tablo, 655 benzersiz satır), karakter yaratma menüsü (`cap.ssf`, 738 satır) ve bölümlere kopyalanmış arayüz/biyografi tabloları (`armory`, `kata`, `kon_*`) Türkçeleştirildi.
- Yalnız İngilizce tablo, dosyadaki kendi yerinde sabit ofsetli parça olarak değiştirilir (`RKMP5D/parts/dlg_*.bin`); bölüm arşivlerinin tamamı pakete girmez.
- Üretim: `python araclar/diyalog_native.py` (`--dogrula` ile denetim); çeviri `ceviri/diyalog.csv`, envanter `ceviri/diyalog_tablolar.csv`.
- Oyun içinde bu ekranlar henüz görülerek denenmedi.
