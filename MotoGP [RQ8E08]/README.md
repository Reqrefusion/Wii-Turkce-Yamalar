# MotoGP 08 — RQ8E08 (USA)

İngilizce / US English menü, yarış, kariyer, kontrol, eğitim, kayıt mesajları ve ortak varsayılan metin bankaları için Türkçe yama. Yerleşik diğer dillerin metin bankaları, XML tasarım referansları, ses, müzik, videolar, pistler ve oyuncu/araç verileri değiştirilmez. Özel adlar, düğme/klavye sembolleri, eser adları ve hak sahipliği bilgileri gerektiği yerde özgün biçimde tutulur.

- Birbirinden farklı 1.932 metin; 694 iki endian'lı yerleşik mesaj bankası.
- MENU.MIX içinde 4.442 özgün üye; adı şifrelenmiş dizin kayıtları, sıralama ve meta alanları korunur. Arşiv yeniden üretiminde 32 bayt hizalama kullanılır.
- 7 native HelveticaNeue LT 65 Medium fontunun METRICS1/texture çiftlerinde Türkçe karakter desteği: ğ Ğ ı İ ş Ş eklenir; ç Ç ö Ö ü Ü mevcut glifleri korunur. Yeni glifler, özgün atlası yeniden boyutlandırmadan boş alanlara çizilir.
- Riivolution hedefi oyun FST'sindeki gerçek /MENU.MIX (tek dosya). Diğer disk üyeleri değiştirilmez.
- Fiziksel Wii/Dolphin oyun içi testi yapılmadı.

## Yeniden üretim

Kaynak oyun imajı diskte salt okunur kullanılır. Yalnız MENU.MIX ve FST gerekir; E: sürücüsüne yazılmaz.

PowerShell:
```powershell
$repo = (Resolve-Path ..).Path
$src = "$env:LOCALAPPDATA\Temp\opencode\wii\RQ8E08\kaynak"
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\MotoGP [RQ8E08]\RQ8E08.wbfs' --dest $src --overwrite --psel DATA --files '+*MENU.MIX' --files '+*fst.bin'
python -B araclar/yama_uret.py --source $src
python -B araclar/dogrula.py --source $src
```

Oyun klasöründe çalışan doğrulayıcı, kaynak İngilizce kayıtların CSV ile eşleşmesini, native anahtar/satır dizisini, Türkçe metinleri ve denetim belirteçlerini, değişmeyen üyelerin bayt eşitliğini, atlas glif kapsamasını ve Riivolution dosya hedefini kontrol eder.
## Doğrulama sonucu

HATA 0 — 1.932/1.932 kayıt incelendi; 1.022 Türkçeleştirilmiş, 910 özel ad/teknik simge/özgün kayıt değişmeden korunmuştur. 19.032 boş olmayan native metin kullanımı, 9.644 değişen kullanım; 592 metin üyesi ve 14 font üyesi değiştirilmiştir. MENU.MIX yaması 17.041.282 bayttır (16,25 MiB).

SHA256: `e6ca5aaf33e87287dc98024aba2fab769ee4290d3533b3599d88d5c871ac5e59`

Oyun içi dil seçiminde Türkçe yama İngilizce yerel ayarını kullanır; mevcut diğer dil seçeneklerinin kendi adları korunmuştur.

28.12.2026: 336 ek native EN-default UTF16 BE/LE mesaj bankası, 2.550 fiziksel kullanım ve 60 yeni benzersiz metin saptandı. Toplam 1.992 benzersiz, 1.108 değişen, 21.582 yerel kullanım, 11.402 değişen kullanım; 882 metin üyesi, 14 font üyesi, MENU.MIX17.045.570B, HATA0. 168 birebir BE/LE çift; diğer diller, ses, müzik ve diğer kaynaklar aynen. Cihaz testi bekliyor.

29.12.2026: İki ayrı HOME (HomeButton2/3) menüsü ve ağ/işletim kılavuzu yerelleştirildi. 17 fiziksel EN uyarı kaydı, 32 fiziksel native I4/I8 etiket (18 farklı), iki RFNT fontuna 4 ek glif; öteki diller, eski font glifleri, layout/animasyon/ikonlar ve tüm arşiv üyeleri kaynakla birebir. Önceki MENU.MIX yaması değişmedi. Kaynağı ayrı komutla çıkarın:

```powershell
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\MotoGP [RQ8E08]\RQ8E08.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\RQ8E08\home" --overwrite --psel DATA --files '+*HomeButton2/home.csv' --files '+*HomeButton2/home_nosave.csv' --files '+*HomeButton2/homeBtn_ENG.arc' --files '+*HomeButton3/home.csv' --files '+*HomeButton3/home_nosave.csv' --files '+*HomeButton3/network.csv' --files '+*HomeButton3/homeBtn_ENG.arc' --files '+*HomeButton3/homeBtn_nwm_eng.arc'
```

HATA 0; 9 FST hedefi, 17995868 bayt. Fiziksel Wii/Dolphin testi yapılmadı.

## Wii güvenlik görselleri (GFXPAK.MIX)

18 ayrı yerelleştirilmiş güvenlik ekranı içinden 3/15/31/55 numaralı dört İngilizce 640x480 RGBA8 TPL doku (iki birebir kaynak çifti) doğrulandı. `ceviri/strap.csv` ile 3 özgün metin bölgesi, 8 fiziksel bölge, 95.526 piksel Türkçeleştirildi. Nintendo logosu, el/kumanda/bağlantı çizimleri, diğer diller, FPK/MIX dizini, tüm diğer üyeler ve kaynak müzik/ses/video korunur. 3 benzersiz sabit ofsetli parça 614.400 B, sekiz fiziksel aralık 1.638.400 B; 117.700.717 B özgün GFXPAK.MIX'in tümü yamaya kopyalanmaz. Önceki 9 dosya yamaları birebir; toplam 10 FST hedefi, 17 XML düğümü, 19.634.268 fiziksel yama baytı, 18.610.268 B disk depolaması. Bağımsız HATA 0; Wii/Dolphin testi yapılmadı.

Üretim ve doğrulamadan önce bu ek kaynak salt okunur çıkarılır:
```powershell
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\MotoGP [RQ8E08]\RQ8E08.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\RQ8E08\dot_gfxpak" --overwrite --psel DATA --files '+*GFXPAK.MIX'
```

30.12.2026: İngilizce kaynakla ve eş anahtarlı Fransızca/Almanca/İtalyanca/İspanyolca bankalarla karşılaştırılarak 23 menü, yarış turu ve kayıt metni redakte edildi; 254 fiziksel metin, 26 native MENU.MIX üyesi değişti. Otomatik kayıt seçeneğinde özgün tek ters eğik çizgi geri getirildi ve araç denetimine eklendi; diğer metin, font, HOME ve güvenlik görselleri ile tüm kaynak medya birebir. MENU.MIX 17046786 B SHA256 `d0142ac6c4bf2ec1d67f61570280ef6fec13a8e946e35b280a8ea2c51027049a`. HATA 0; Wii/Dolphin testi yapılmadı.

31.12.2026: Native İngilizce kaynak ve Fransızca/Almanca/İtalyanca/İspanyolca eş anahtarları temel alınarak 33 yarış, ayar ve kayıt metni redakte edildi; 220 fiziksel metin, 24 native MENU.MIX üyesi değişti. Kaynak metadata, denetim belirteçleri, diğer metinler, fontlar, HOME, güvenlik görselleri ve tüm medya korunmuştur. MENU.MIX 17048450 B SHA256 `6afe31a5ed28c15159fee87914bbf55f65d1a4a4ef3a71c478e355a1600506a0`. HATA 0; Wii/Dolphin testi yapılmadı.

## 31.12.2026: Kaynak dil arşivi

`araclar/dil_karsilastirma.py --export / --check`: gerçek kaynak MENU.MIX içinde 2.874 UTF-16 mesaj üyesi, 63.898 fiziksel metin alanı. 8 gerçek dil dizini (EN/FR/DE/IT/ES, ayrı EN/FR/ES varyantları); bölgenin gerçek adı şifrelenmiş olduğu için varyantlara tahmini ülke adı atanmadı. 153 BE/LE eş üye her dizinde, ortak göreli üye sırası + native anahtar + fiziksel kayıt/slot ile 7.012 karşılaştırma satırı; 8 eksik slot (aynı anahtarın dört dizinde iki endian karşılığı), 0 EN karşılığı olmayan dolu hücre. Tekrarlı anahtarlar fiziksel sıra ile ayrı tutulur. 82 fallback, 336 common ve 8 dil kimliği kanıtlanmamış auxiliary üye bağımsız fiziksel kaynak tablosunda korunur. HOME ayrı 5 gerçek UTF16BE CSV, 167 fiziksel alan, 10 kaynak sütun (network 7); raw tırnak ve boşluklar korunur. `ceviri/dil_karsilastirma.csv`, `dil_fiziksel.csv`, `dil_home_fiziksel.csv`, `dil_kaynak.json`: native kaynak ad, meta, SHA, endian, offset, ham sonlandırıcılı metin ve 538 kontrol belirteci. Yerel kaynak metin dışı boşluklarla 2.874 üye ve 5 HOME dosyası bayt eşit yeniden doğrulanır. Kanonik çeviri ve yama değiştirilmez; büyük arşiv veya medya kopyalanmadı.

31.12.2026: Gerçek yeni native glyph kaynakları düzenlenebilir: `varliklar/menu_font/` yedi font yüzü/14 MENU.MIX üyesindeki 42 ek Türkçe RGBA8 PNG crop (eski 42 aksanlı glif ve tüm atlas aynen); `varliklar/home_native/` 32 fiziksel HOME I4/I8 etiketinin 18 tekil PNG L maskesi ve iki özdeş RFNT kaynakta dört Türkçe glyph PNG (fiziksel x2). Kaynak SHA, actual native ROI/metric/gid/palette formatı, target ve mask hash planları saklanır. Normal üreticiler gerçek maskeleri kullanır; `yama_uret.py --check` MENU.MIX, 8 HOME dosyası, 3 önceki GFX sparse parça ve 17 XML düğümü yazmadan byte-exact. Bağımsız `dogrula.py` HATA 0; MENU.MIX 17.048.450 B SHA `6afe31a5ed28c15159fee87914bbf55f65d1a4a4ef3a71c478e355a1600506a0`. Yeni kaynak dosyaları sadece metin/glif maskeleridir, tüm mevcut canonical/yama/medya ve diğer diller aynen; cihaz testi yapılmadı.

31.12.2026: GFXPAK gerçek mevcut üç yazı ROI'si `varliklar/gfxpak_strap/` altında native RGBA PNG olarak saklanır (8 fiziksel sparse aralık). Kaynak GFXPAK/4 source üye SHA, source/target ROI, 8 exact disk sparse offset/length ve önceki 3 sparse payload SHA planı kayıtlı. Normal strap üreticisi PNG'leri kullanır; ROI dışı pikseller, metadata/çizim/logo aynen. `strap_assets.py` ve `yama_uret.py --check` tüm önceki çıktı/XML byte-exact; bağımsız `dogrula.py` HATA 0 ve native strap 95.526 değişen piksel. `test_strap_assets.py` tek native byte in-memory edit başarılı. Mevcut yama/canonical/medya değişmedi; cihaz testi yok.
