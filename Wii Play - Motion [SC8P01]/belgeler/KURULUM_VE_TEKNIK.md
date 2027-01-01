# Wii Play: Motion — Kurulum ve Teknik Notlar

## Kurulum (Riivolution)

1. `yama/riivolution/` klasörünün içindekileri SD kartın köküne kopyalayın:
   - `SD:/riivolution/SC8P01.xml`
   - `SD:/riivolution/SC8P01/files/common/mess/bin/...`
2. **Dolphin:** Oyun listesinde oyuna sağ tık → *Start with Riivolution Patches* → `SC8P01.xml`
   → *Türkçe yama* bölümünde *Açık* seçili → Başlat.
3. **Gerçek Wii:** Riivolution kanalında `Wii Play: Motion Türkçe Yama` → `Türkçe yama: Açık`.
   USB Loader GX / WiiFlow kullanıyorsanız ilgili "Riivolution" seçeneğini açın.
4. Orijinal (değiştirilmemiş) WBFS/ISO gerekir. Konsol dili fark etmez; altı dil klasörünün
   tamamı Türkçe dosyalarla değiştirilir.

XML `root="/riivolution"` kullanır; `external` yolları `SC8P01/...` biçimindedir. `id game="SC8P"`
Riivolution'un beklediği 4 karakterli disk kimliğidir.

## Dosya yapısı

- Disc içi metin yolu: `/files/common/mess/bin/<Dil>/<ad>.msbt.lz`
- Diller: `EU_English, EU_French, EU_German, EU_Italian, EU_Spanish, EU_Dutch` (26 dosya × 6 dil)
- Kaynak çıkarma: `wit extract ... --files "+/files/common/mess/*"` (ASCII geçici dizine; wit cygwin
  ASCII olmayan yollarda çıkaramıyor).
- `RI.mstl.lz` MSBT değildir (başka bir kaynak biçimi); şimdilik dokunulmadı.

## MSBT biçimi (bu oyun)

- Başlık 0x20 bayt: `MsgStdBn`, BOM `FE FF` (big-endian), kodlama `0x01` (UTF-16), sürüm `0x03`,
  bölüm sayısı `4`, dosya boyutu `0x12`'de big-endian.
- Bölümler: `LBL1` (etiket → TXT2 dizini), `ATR1` (öznitelik), `TSY1` (stil), `TXT2` (metinler).
  Bölüm başlığı 16 bayt (magic 4 + boyut 4 + 8 dolgu); boyut veri uzunluğudur, bölüm 16'ya hizalanır.
- `TXT2`: `u32 sayı`, `sayı × u32 ofset`, ardından `0x0000` sonlandırıcılı UTF-16BE dizeler.
- Metin içi biçim etiketi: `0x000E` + `grup(u16)` + `tür(u16)` + `arg boyutu(u16)` + argüman baytları.
  `0x000E` tek başına da görülebilir. CSV'de bunlar `⟦MSBT:0E...⟧` olarak yazılır.
- `[ba]`, `[bb]`, `[0]`, `[1]` gibi köşeli parantezli diziler oyunun kendi yer tutucularıdır;
  çeviride aynen korunur.
- `paketleme` yalnızca `TXT2` bölümünü yeniden yazar; `LBL1`, `ATR1`, `TSY1` bayt bayt korunur.
  Etiket sayısı/sırası değişmediği için bu bölümlere dokunmak gerekmez.

## Sıkıştırma: LZ11 (0x11)

Dosyalar `.msbt.lz` uzantılıdır ve başlık `0x11`'dir:

- `0x00`: `0x11` (LZ11); `0x01..0x03`: açılmış boyut, little-endian 3 bayt.
- Bayrak baytı (MSB→LSB): 0 = literal, 1 = geri başvuru.
- Geri başvuru: ilk nibble (b1>>4):
  - `0`: 3 bayt; uzunluk = `(((b1&0xF)<<4)|(b2>>4)) + 0x11`, mesafe = `(((b2&0xF)<<8)|b3)+1`
  - `1`: 4 bayt; uzunluk = `(((b1&0xF)<<12)|(b2<<4)|(b3>>4)) + 0x111`, mesafe = `(((b3&0xF)<<8)|b4)+1`
  - `>=2`: 2 bayt; uzunluk = nibble + 1, mesafe = `(((b1&0xF)<<8)|b2)+1`

`araclar/msbt/lz77.py` hem LZ10 (0x10) hem LZ11 açar/sıkıştırır. 26 dosyanın tamamı
`dokum → paketle → aç` turunda orijinaliyle bayt bayt aynı çıktı (kayıpsız).

## CSV kuralları

- Sütunlar: `anahtar, EN, DE, ES, FR, IT, NL, TR`.
- Satır sonu CSV'de `\n` olarak yazılır; `paketle` gerçek 0x000A'ya çevirir.
- Biçim etiketleri `⟦MSBT:0E...⟧` / `⟦MSBT:0F...⟧` olarak korunur.
- `EN` ile aynı sayıda `\n` ve aynı yer tutucu kümesi kullanılır (kalite taraması bunu denetler).

## Font denetimi ve Türkçe glif yaması

- Orijinal durum (6 font: text_box01..03 + edge): **ç, ö, ü, Ç, Ö, Ü, â, î, û var; ğ, ı, İ, ş, Ş, Ğ yok.**
- Fontlar \DATA/files/common/font/text_box0X(.edge).arc.lz\ içinde \wbf1.brfnt\ / \wbf2.brfnt\ olarak durur.
- BRFNT blokları: \FINF\, \TGLP\ (I4 doku, GX 8x8 döşemeli), \CWDH\ (glif başına 3 bayt metrik), \CMAP\ zinciri.
- \raclar/brfnt_tr.py\ dosya boyutunu değiştirmeden Türkçe glifleri ekler:
  - Kullanılmayan 6 hiragana glifi (あいうえおか; glif kimlikleri 308, 310, 312, 314, 316, 317) yeniden kullanılır.
  - Bitkiler mevcut harflerden türetilir: \i\→\ı\ (nokta silinir), \I\+nokta→\İ\, \g\/\G\+breve→\ğ\/\Ğ\,
    \s\/\S\+\ç\ çengeli→\ş\/\Ş\.
  - CWDH metriği kaynak harften kopyalanır.
  - Son CMAP tarama (method 2) tablosunda hiç kullanılmayan 6 kayıt (U+3000..U+3006) yeni Türkçe kodlara çevrilir:
    U+011F, U+011E, U+0131, U+0130, U+015F, U+015E → donor glifler.
- \rfnt_kapsama.py\ ile üretilen fontlarda denetim: \ar: çğıİöşüÇĞÖŞÜâîûÂÎÛ\, \eksik: -\.
- Yama klasörüne \iles/common/font/\ altına 6 yamalı font kopyalanır (Riivolution disc yolu eşleşir).

## Çeviri durumu

21 metin içeren MSBT dosyasının tamamı çevrildi (663 TR satırı). Kalan boş TR satırları:
sayı/yer tutucu (\[0]\, \[ba]\, renk etiketleri), marka adları (\Wii Play: Motion\, \© 2011 Nintendo\, \Mii\)
veya 0 mesajlı dosyalardır (\mg111ms\, \mg120ms\, \mg122ms\, \mg130ms\, \sample\).

## Doğrulama kayıtları

- \msbt_arac.py dogrula\: 21 üretilen MSBT için OK (etiket listesi ve metinler).
- Kalite taraması: \	oken = 0\, \degisken = 0\, \japonca = 0\, \mojibake = 0\.
- Round-trip: 26 orijinal \.msbt.lz\ dosyası LZ11 aç→paketle→aç turunda bayt bayt aynı.
- Fontlar: yamalı 6 fontta Türkçe harf kapsaması tam; dosya boyutları değişmedi; LZ11 aç→paketle→aç aynı.
- Yama boyutu: 133 dosya, ~2,3 MB (126 MSBT + 6 font + XML).
- Gerçek cihaz/Dolphin ekran testi: **bekliyor**.
