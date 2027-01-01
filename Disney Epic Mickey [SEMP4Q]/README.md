# Disney Epic Mickey Türkçe yama (SEMP4Q)

## Durum

**Native DCT metin kapsamı tamamlandı — yapısal doğrulama HATA 0.** PAL / SEMP4Q. Kaynak oyun İngilizcesi esas alınmıştır.

- 6.511 / 6.511 benzersiz metin birebir incelendi; 6.316 Türkçeleştirildi. İncelenen ama bilinçli olarak değişmeyen 195 kayıt özel ad, yasal bildirim, teknik tanım veya değişmez metindir. 42 CFX ve 197 DDS grafik içeriği incelendi; gerçek görünür DefineEditText varsayılanları ayrı kapsama alındı. Son denetimde 18 CSV parçasında 65 terim/özel ad/teknik bildirim satırı dar kapsamla tutarlı hâle getirildi.
- İngilizce PAL ve NTSC PAK'ları, küçük Wii başlangıç sözlüğü dahil 14.495 native metin referansı. 13.957 referansı Türkçe dizeleri gösteriyor.
- English font yapılandırmasında kullanılan orijinal `font_en.gfx` iki yüzünde tüm 12 Türkçe glif zaten mevcut. Genel `gfxfontlib.gfx` iki yüzünün her birine eksik 6 glif orijinal eş yüzün gerçek DefineFont3 vektör çizimleri, advance/bounds ve uygun kerning verileri ile eklendi. Toplam 48 Türkçe glif, 12'si yeni. Orijinal diğer glifler ve tanımlar birebir korunmuştur; birleşik Unicode kod tablosu ve kerning çiftleri sıralıdır.
- 4 temel DCT/font FST hedefi: `/packfiles/English_PAL.pak`, `/packfiles/English_NTSC.pak`, `/English_NTSC.pak_wii`, `/HUDElements/Flash/cooked/gfxfontlib.gfx`.
- 8 native CFX dosyasında 38 gerçek görünür DefineEditText varsayılanı (ana menü, diyalog, pin, mağaza, filmi atlama, satış makinesi) Türkçeleştirildi; 2.055 diğer tag, layout/font ID, ActionScript/lookup anahtarları ve sanat byte-exact. 197 DDS görsel denetiminde gerçek menü raster yazısı yok; logolar, geliştirici placeholder çizimleri ve ikonlar korunuyor. HOME 8 metin/14 gerçek I4 etiket, 4 ikon korunarak 13 RFNT glifi eklendi. Toplam 15 FST hedefi, 2.727.440 B, bağımsız HATA 0. Ses/film değişmedi. Cihaz/Dolphin testi yapılmadı.

## Üretim

Kaynak `E:\wbfs\Disney Epic Mickey [SEMP4Q]\SEMP4Q.wbfs` yalnız okunur.
WIT ile `C:\Users\furka\AppData\Local\Temp\opencode\wii\SEMP4Q\kaynak` altına seçmeli çıkarılan kaynak dosyalar:
`files/packfiles/English_PAL.pak`, `files/packfiles/English_NTSC.pak`, `files/English_NTSC.pak_wii`, `files/HUDElements/Flash/cooked/font_en.gfx`, `files/HUDElements/Flash/cooked/gfxfontlib.gfx`, `sys/fst.bin`.

```powershell
python araclar/yama_uret.py
python araclar/dogrula.py
```

- `ceviri/metin.csv`: özgün dize, ilk hash/indis, fiziksel kullanım sayısı ve Türkçe sütunu. Boş TR kaynak İngilizceye döner; kontrol kodları aynen korunur.
- `araclar/dict_codec.py`: PACK v1/v2 ve DICT UTF-8 sözlüğü native yapısı, 32-bit relative pointers. Türkçe dizeler yeni pool alanına eklenir; yalnız ilgili işaretçiler ve dış arşiv uzunlukları güncellenir. Eski havuz ve metadata olduğu gibi korunur.
- `araclar/font_native.py`: CFX/DefineFont3 çözümleme, gerçek outline + metrik eş yüzler arasında kopyalama.
- `araclar/dogrula.py`: her kaynak/çeviri eşleşmesi, kontrol kodları, her native dize referansı, diğer byte alanları, font glifleri, orijinal metrikler ve FST yolu yeniden okunup doğrulanır.
- `raporlar/yerel_durum.json`: CSV SHA256 özeti, gerçek kapsam sayıları ve doğrulama sonucu.

Kurulum: `yama/riivolution` içindeki XML ve oyun klasörünü SD kartın `riivolution` dizinine kopyalayın, Türkçe seçeneğini etkinleştirin.

## 29.12.2026: Yükleme kontrol şeması ve güvenlik ekranları

Daha önce HUD kapsamı dışında kalan başlangıç/yükleme dokuları incelendi. 38 DDS/BMP ön izlemesinde gerçek İngilizce kullanıcı kontrol şeması dört DXT1 dosyada bulundu: İngilizce PAL MickeySplashScreen ve başlıktaki üç birebir kaynak varyantı. 13 farklı etiket/52 fiziksel etiket Türkçeleştirildi; 9.102 native BC1 bloğu değişti. Özgün 128 bayt DDS başlığı, kumanda çizimleri ve tüm metin dikdörtgenleri dışındaki bloklar aynen. Eski Wii_remote_screen_8bit.bmp geliştirme dönemi kontrol şeması (farklı hareket adları, eski stüdyo grafikleri ve tekstürle birleşik yazı), güncel çalışma zamanı referansı kanıtlanamadığından değiştirilmedi. Posta kartı sanatı, ticari logo, diğer dil dokuları ve açılış görselleri korundu.

Nintendo/Wii_Strap_Reminder EU/US içindeki iki ayrı İngilizce güvenlik ekranı, 640×480 Gamebryo native RGBA8 NIF dokusu olarak çözüldü. Dört farklı metin bölgesi/sekiz fiziksel kopya; 102.290 gerçek piksel indeksi değişti. Her kaynak metin bölgesi gri veya mavi yazı ve beyaz zemin; şeffaflık, başlık/footer, tüm çizimler ve logosu, metin dışı pikseller birebir. EU/US aynı kaynak çiftlerinin aynı çeviri çıktısı üretildi. Eski 15 yama içeriği SHA256 ile birebir doğrulandı; toplam 23 FST hedefi 8258664 bayt. Bağımsız HATA 0, cihaz/Dolphin testi yapılmadı.

Ek kaynak (üretim ve doğrulama öncesi):
```powershell
$repo = (Resolve-Path ..).Path
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\Disney Epic Mickey [SEMP4Q]\SEMP4Q.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\SEMP4Q\extra" --overwrite --psel DATA --files '+*LoadingScreens/Localize/English_PAL/MickeySplashScreen.dds' --files '+*MickeySplashScreen_01.dds' --files '+*MickeySplashScreen_02.dds' --files '+*MickeySplashScreen_03.dds' --files '+*Wii_Strap_Reminder/EU/strapA_English.nif_wii' --files '+*Wii_Strap_Reminder/EU/strapB_English.nif_wii' --files '+*Wii_Strap_Reminder/US/strapA_English.nif_wii' --files '+*Wii_Strap_Reminder/US/strapB_English.nif_wii'
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

Çeviri tabloları ceviri/controls_grafik.csv ve ceviri/strap_grafik.csv. Yerel görsel üretim için Pillow, NumPy ve SciPy gerekir.


## 30.12.2026: Ek yerel arayüz denetimi

42 özgün CFX arşivinde 435 DefineEditText etiketi ve iç sprite etiketleri ayrıştırıldı; 38 gerçek görünür varsayılan önceki yamada mevcut. Kalan 144 çalışma zamanı yerelleştirme anahtarı, 77 boş alan, 53 sayı/ölçü alanı, 72 açık test/yer tutucu ve 49 diğer dinamik/yer tutucu başlık, ad ve geliştirme dizeleri değiştirilmedi; 2 metinsiz alan. Statik DefineText/DefineText2 bulunmadı.

Başlangıçta kullanılan 18 ek HUD/efekt/ana menü/duraklatma paketinin yerel kaynak adları ve CFX akışları incelendi; pausemenu_main, map, pins ve quests paketleri içindeki 5 CFX özgün bağımsız dosyalarla SHA256 birebir (önceki yamada değişmeyen kaynaklar). Mevcut 8 yamanmış CFX'in burada ayrı bir kopyası bulunmadı. Yerel doku isimleri daha önce denetlenen DDS kaynakları veya efekt/gradient/ikon/arka plan varlıklarına karşılık geliyor. Collectibles/extras tabloları görünen metin değil, geliştirme kimlikleri ve varlık yolları. Karma çizimlerle birleşik, kanıtlanmamış etiketlere dokunulmadı. Doğrulanmış yeni saf grafik metin bulunmadığı için yama baytları değiştirilmedi; tam bağımsız doğrulama HATA 0 (23 disk hedefi, 8.258.664 bayt). Cihaz/Dolphin testi yapılmadı.

30.12.2026: Gerçek İngilizce PAL DCT hash anahtarlarının Fransızca PAL/Almanca sözlüklerle eşleştirilmesiyle 17 normal diyalog ve sistem metni redakte edildi (34 fiziksel karşılık). Çorak Diyar adının çekimi, Wii veri yönetimi uyarıları ve NPC üslubu düzeltildi. Önceki DCT çıktıları kaynaktan byte-birebir üretildi, sonrasında yalnız 34 kaynak karşılığı değişti; diğer tüm 14,461 metin karşılığı ile önceki grafik, font, HOME, ses/müzik/video ve metadata korunmuştur. DCT doğrulaması sonrası grafikleri koruyan SHA kayıtlarının sadece ilgili sözlükleri güncellendi. 23 hedef 8,258,728 B, HATA 0. Cihaz testi yapılmadı.

31.12.2026: PAL İngilizce DCT kayıt hash'leri aynı kaynak Fransızca PAL ve Almanca sözlükle eşleştirilerek 36 doğal diyalog ve yer adı çekimi redakte edildi (86 fiziksel kayıt; PAL 43/NTSC 43). Hatalı Çorak Diyar/Yarın Şehri/Macera Diyarı/Blot çekimleri, Donald, Amelia, Notilus gibi sıradan diyaloglar ve görev tanımları düzeltildi. Önceki üç DCT yaması kaynaktan bayt-birebir üretildi; yalnız iki sözlük değişti (diğer 14.409 native metin referansı, küçük Wii başlangıç sözlüğü, grafik, font, HOME ve tüm diğer 21 FST aynı). Baseline doğrulama SHA kayıtlarının yalnız iki değişen DCT girdisi güncellendi. Toplam 23 FST / 8.258.856 B, HATA 0; cihaz testi yapılmadı.

## Özgün PAL/NTSC kaynak sözlükleri (31.12.2026)

- `ceviri/dil_karsilastirma.csv`: 10 native packfiles DICT sözlüğünün her birinde 8696 tablo girdisi, 7245 gerçek metin kaydı. Özgün EN PAL ve NTSC; FR PAL ve NTSC, DE, IT, ES PAL ve NTSC, NL ve JP toplam 57.960 ek dil değeri. 7245 native hash+indis tüm dil bankalarında birebir ve tekildir; gerçek UTF-8 metin, göreli pointer ofseti, kontrol kodları ve özgün boş kayıtlar kaynak byte dizisine birebir encode edilerek doğrulanır. JP 7187 özgün boş ve yalnız 58 dolu kayıt içerir; bunlar başka dillerle doldurulmadı. 6511 mevcut canonical kimlik eksiksiz bağlıdır.
- `ceviri/dil_kaynak_corpus.csv`: 4 kök başlangıç PACK dosyasının 20 fiziksel kaydı. EN ve DE her biri 5 native hash içerir ve birbirleriyle hiç eşleşmez; tahmin yapılmadı. Little-endian .pak ile big-endian .pak_wii aynı dil içinde DICT payload SHA/indis/metin byte-exact alias; gerçek native kaynak dosya, hash, pointer ofseti ve dil ayrı tutulur.
- `python -B araclar/dil_karsilastirma.py --write` yalnız iki kaynak CSV'sini üretir; parametresiz salt okunur doğrular. Mevcut kaynak EN ve dot_locale dizinine ek sekiz küçük özgün sözlük SEMP4Q locale_source/DATA/files altında; --locale-source eşdeğer seçili kaynak dizini kabul eder. Önceki canonical girdiler ve 23 payload + XML dahil 53 dosyanın SHA-256 değeri aynıdır. Kaynak medya, müzik, ses, diğer oyun içeriği ve mevcut yama değiştirilmedi.

### Düzenlenebilir legacy native girdiler ve gerçek font görsel denetimi (31.12.2026)

12 mevcut DefineFont3 codepoint kaydı (native vector/metric/source SHA), 13 HOME RFNT +14 I4 label, 26 BC1 precompression ROI PNG ve exact native block (13 etiket x2 source varyantı/52 fiziksel), 4 strap ROI/8 fiziksel ve 38 native DefineEditText layout/source proof `varliklar/native_inputs/` içinde; normal üretici saved inputları kullanır. 23 payload + XML staged SHA-birebir; bağımsız HATA 0. Önemli: font_en.gfx iki yüzde Ğ/ğ/İ/Ş/ş kodlarının aynı gerçek 80 bayt eksik-glif kutusu outline'ını kullandığı (515 kaynak codepoint aynı shape) doğrulandı. 10 legacy eklenen codepoint gerçek harf şekli değildir; iki ı outline ayrı. Buradaki legacy kayıt yalnız önceki yama bytes'ını korur, gerçek görsel Türkçe font kapsamı henüz tamamlanmamıştır. Canonical, önceki kaynak dil corpus ve yama/XML aynen.

### Gerçek native Türkçe font onarımı (31.12.2026)

Önceki legacy font kopyasında Ğ/ğ/İ/Ş/ş için gerçek eksik-glif kutusu kullanılıyordu (iki Highlander yüzünde 515 kaynak kod aynı outline). Legacy byte-exact editable arşiv korunarak onarıldı: source G/g/I/S/s konturları ve base advance/bounds aynen, İ için gerçek Ï dot konturu, Ş/ş için gerçek U+00B8 cedilla konturu; Ğ/ğ için kaynakta gerçek breve olmadığından aynı yüzün özgün accent/dot geometrisiyle ölçülen yeni sentetik curved breve, açıkça belgeli. Mevcut iki gerçek ı glifi aynen. Hem gerçek English font_en.gfx hem gfxfontlib.gfx iki yüzünde beş farklı gerçek harf düzeltildi (20 fiziksel glyph kaydı); non-target glyph, kerning, code order ve tüm raw nonfont tag frame aynıdır. `varliklar/font_repair/repair_plan.json` editable native command/metric/source proof, `preview_native_outlines.png` görsel denetim. Önceki 22 diğer payload byte-exact; library+XML ve gerekli yeni English donor dosyası/2 baseline SHA güncellemesi. 24 FST 8.403.681 B, tam bağımsız HATA 0. Gerçek cihaz testi yapılmadı.


### 31.12.2026 dilsel redaksiyon

İlk 450 kanonik kayıt ve ek terim taraması elle gözden geçirildi. 81 özgün satır (184 fiziksel sözlük kaydı) düzeltildi. FR/DE/IT/ES kaynak karşılaştırmasında aynı kanonik ID, İngilizce metin ve özgün KEY doğrulandı. Pete Pan’in tüm 19 Sprite ifadesi, Luciole/Elfe kaynak kanıtıyla **Peri** olarak tutarlılaştırıldı; İngiliz anahtarı, Tiner ile silme ve doğal Türkçe ifadeler düzeltildi. Yalnız TR sütunu değişti; kaynak dilleri, kontrol sırası ve diğer yama dosyaları korundu. İki sözlük paketi yeniden üretildi, bağımsız HATA 0; üçüncü sözlük paketi bu satırları içermediği için birebir kaldı. Grafik doğrulayıcısının kaynak karmalarında yalnız değişen iki sözlük paketi güncellendi. Cihaz testi yapılmadı.
