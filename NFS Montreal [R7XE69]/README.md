# Need for Speed: Nitro Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Need for Speed: Nitro |
| Title ID | `R7XE69` |
| Bölge | USA |
| WBFS klasörü | `NFS Montreal [R7XE69]` |
| Kaynak imaj | `E:\wbfs\NFS Montreal [R7XE69]\R7XE69.wbfs` (2064 MiB) |
| Veri dosyası sayısı | 1301 |
| Durum | Türkçe yama üretildi ve doğrulandı (`araclar/dogrula.py` HATA 0). |
| Aday dosyalar | U8 arşivi (.arc): 12, metin (txt/xml/json/ini): 4, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/R7XE69.txt`](../raporlar/dosya-listeleri/R7XE69.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R7XE69.xml` ve `riivolution/R7XE69/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

### Biçim

- **Metin:** `LANGUAGES/English_Global.bin` bir EA "Global" tablosudur: 0x24 baytlık
  başlık (`00 90 03 00`, havuz işareti, kayıt sayısı 1402, 0x1C, son tablo girişi),
  ardından 1402 adet `(u32 hash, u32 havuz_ofseti)` kaydı; metin havuzu `0x24+n*8`
  adresinden başlar. `Labels_Global.bin` aynı hash sırasında anahtar adlarını taşır.
  Yalnızca metin havuzu ve ofsetler yeniden yazılır; dosyanın sonundaki gömülü
  font/veri bloğu bayt bayt korunur.
- **Font:** `GLOBAL/GLOBALB.BUN` (ve JDLZ sıkıştırılmış kopyası `GlobalB.lzc`) içindeki
  `0xb3300000` TPK parçasında `_NFSBOLD`, `_NFSCONDENSED`, `_NFSMEDIUM` atlasları
  (512×256, GX I4 8×8 kutucuklu, 4bpp paletli) ve `0x30201` parçalarında FNTG
  (EA FntG, 198 glif, 16 baytlık kayıtlar) bulunur. Bu fontlarda ğ, Ğ, ı, İ, ş, Ş yoktur.
- **Türkçe kodlama:** Metin tek baytlık olduğundan Türkçe harfler boş `0x87..0x8C`
  baytlarına eşlenir (ğ Ğ ı İ ş Ş); aynı kodlarla altı yeni glif her üç fonta eklenir.

### Yama

`python -X utf8 -u araclar/yama_uret.py` → `yama/riivolution/R7XE69.xml` ve 3 dosya:

- `files/LANGUAGES/English_Global.bin` — 1402 kaydın 1149'u kaynak metinden farklı Türkçe (kalanlar marka,
  araç/pist/sanatçı adları ve bazı yasal metinler).
- `files/GLOBAL/GLOBALB.BUN` — atlaslara 6 Türkçe glif çizilmiş, FNTG tablolarına
  6 kayıt eklenmiş (198 → 204) hali.
- `files/GLOBAL/GlobalB.lzc` — güncel BUN'un JDLZ kopyası.

`python -X utf8 -u araclar/dogrula.py` → HATA 0.
Çeviri tablosu: `ceviri/English_Global.csv` (ID, KEY, EN, TR).

## Redaksiyon (30.12.2026)

- 1.402 kayıt kaynak İngilizce ile karşılaştırıldı; aynı hash sırasındaki
  Fransızca, Almanca, İtalyanca, İspanyolca ve diğer PAL dil tabloları
  bağlam için incelendi. 63 benzersiz ifade / 75 CSV satırı düzeltildi.
  Örnekler: Speedtrap → Hız Kamerası/Radar, Drafting → Hava Koridoru,
  Shift Up/Down → Vites Yükselt/Düşür; Classic Controller drift eğitimi
  ve hafıza kartı uyarısı artık Türkçe.
- `%0`–`%4`, `%s`, `%d`, yüzde belirteci, `^` satır ayırıcısı ve
  0x81–0x86 kontrol baytları sıralı olarak doğrulanır. Üç kayıtta yanlış
  yerleştirilen kontrol/yer tutucular düzeltildi. Anahtar ve kaynak EN
  sütunları değiştirilmedi.
- EA 0x39000 parça boyutu ve sonraki parçanın 32 bayt hizası düzeltildi;
  yeni havuzun sonunda 11 sıfır dolgu baytı, özgün 8.472 baytlık
  gömülü veri kuyruğu birebir korunur. Üretici yama dizinini topluca silmez.
- `python -X utf8 araclar/yama_uret.py --text-only` yalnız metin
  tablosunu yeniden üretir. GLOBALB.BUN, GlobalB.lzc ve XML önceki
  SHA-256 ile birebir.
- `python -X utf8 araclar/dogrula.py`: 1.402 kaynak kayıt, 1.149
  farklı Türkçe metin; üç fontta 204 glif, altı Türkçe eşleme ve tüm
  kullanılan görünür karakterler doğrulandı. 3 hedef, 4.988.441 bayt,
  **HATA 0**. Sanatçı/şarkı adları, ses, müzik ve video değiştirilmedi.
- Dolphin/gerçek Wii testi yapılmadı.

## Özgün dil karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv altı gerçek kaynak dilini (English, French, German, Italian, Spanish, Dutch) özgün benzersiz u32 hash ve Labels_Global.bin anahtarı ile eşler. Largest_Global.bin ayrı yardımcı kaynak bankasıdır; her kimliğin metni gerçek yerellerin en uzun byte dizilerinden biriyle birebir eşleşir, ayrı bir dil olarak sunulmaz. EN boş/diğer yerel dolu kayıtlar ayrı işaretlenir, özgün yerel belirteçler ve metinler korunur. ceviri/dil_karsilastirma_fiziksel.csv sekiz kaynak bankasının fiziksel hash/indis, byte ofseti, NUL terminatörlü Latin1 ham dize, yüzde belirteçleri, kontrol byte konumu ve ^ satır ayırıcısı/başlangıç UI işareti verilerini saklar. ceviri/dil_kaynaklari.json kaynak dosya ve text chunk SHA, header, havuz boşlukları ve özgün metin dışı kuyruk SHA/boyutunu belgeler; kuyruk/font verisi kopyalanmaz. Her özgün text chunk saved verilerden yeniden oluşturulur, yerel özgün kuyrukla tüm dosya SHA ve byte eşitliği doğrulanır.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check mevcut yerel kaynakları salt okunur denetler. 3 yama, XML ve canonical English_Global.csv SHA256 birebir. Logo, sanatçı/şarkı adları, font, medya/müzik/ses/video değiştirilmedi.

### Düzenlenebilir native FNTG font girdileri (31.12.2026)

Üç yerel TPK/FNTG fontun daha önce eklenen 18 Türkçe glif ROI'si (I4 nibble ×17 L PNG) `varliklar/native_font_inputs/` altında source/target FNTG metrik, donor ROI, native atlas offset ve SHA manifestiyle saklanır. Normal üretici saved maskeleri tüketir; R7XE69_FONT_MODE=generated eski kaynak render yoludur. Bağımsız native doğrulayıcı tüm hedef-dışı atlas piksellerini ve 594 eski glif kaydını birebir, actual maskeleri native ROI ile doğrular. 3 payload + XML staged SHA-birebir; yerel CRLF XML biçimi korunur. Tam HATA=0; canonical/source locale corpus/yama/XML ve medya değişmedi.
