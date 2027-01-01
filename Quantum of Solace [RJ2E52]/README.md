# 007: Quantum of Solace Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | 007: Quantum of Solace |
| Title ID | `RJ2E52` |
| Bölge | USA |
| WBFS klasörü | `Quantum of Solace [RJ2E52]` |
| Kaynak imaj | `E:\wbfs\Quantum of Solace [RJ2E52]\RJ2E52.wbfs` (2828 MiB) |
| Veri dosyası sayısı | 587 |
| Durum | Tamamlandı — FastFile localize metinleri çevrildi, Scaleform fontlarına Türkçe glifler eklendi, yama üretildi ve doğrulandı (HATA 0). |
| Aday dosyalar | U8 arşivi (.arc): 12, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RJ2E52.txt`](../raporlar/dosya-listeleri/RJ2E52.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RJ2E52.xml` ve `riivolution/RJ2E52/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- Kaynak `%TEMP%\opencode\wii\RJ2E52\kaynak` altına `wit extract --overwrite --files` ile çıkarıldı:
  `DATA/files/english/*.ff`, `DATA/files/scaleform/*.gfx` ve font atlas `*_F*.dds`.
- Metinler CoD Wii FastFile (`common.ff`, `common_final.ff`, `common_mp.ff`, `ui.ff`, `ui_mp.ff`,
  `code_post_gfx.ff`, `code_post_gfx_final.ff`, `code_post_gfx_mp.ff`) içindeki localize
  kayıtlarındadır. Her `.ff` 0xB4'te tek zlib akışıdır; zone içinde localize kayıtları
  `8×FF + metin\0 + anahtar\0` (inline) veya `4 bayt + 4×FF + anahtar\0` (anahtar-only)
  biçimindedir ve ardışık bloklar halinde durur.
- `ceviri/strings.csv` (KEY, EN, TR) 3190 benzersiz inline metin içerir. Çeviriler her blokta
  toplam bayt uzunluğunu koruyacak şekilde kısaltılmış, kalan boşluk uzun metinlerin sonuna
  boşluk olarak dağıtılmıştır; böylece zone içi ofsetler ve işaretçiler değişmez.
- Türkçe `ç,ö,ü,Ç,Ö,Ü` Latin-1 kodlarıyla zaten fontlardaydı. Eksik `ğ,Ğ,ı,İ,ş,Ş` için
  `gfxfontlib.gfx`, `CmFont1_glyphs.gfx`, `cm_ig_font1_glyphs.gfx` dosyalarına DefineFont3
  vektör ve FontTextureInfo atlas glifleri eklendi; metinlerde tek baytlık kodlar kullanılır
  (ğ=0xC0, Ğ=0xC1, ı=0xC2, İ=0xC4, ş=0xC8, Ş=0xC9). `cm_ig_font1.gfx` Türkçe glifleri zaten
  içerdiğinden yalnızca byte-kod ↔ Unicode glif eşlemesi takas edildi.
- Üretim: `python -X utf8 -u araclar/yama_uret.py` → `yama/riivolution/RJ2E52.xml` ve 18 dosya
  (8 `.ff`, 4 `.gfx`, 6 atlas `.dds`). Doğrulama: `python -X utf8 -u araclar/dogrula.py` → HATA 0.

31.12.2026 native denetim: 3190 benzersiz kayıt, 77 kontrol karakterli satır / 78 native kontrol baytı ve tüm numaralı değişkenler eksiksiz. Kamera numarası ve oyuncu sayısı etiketleri doğal, boşluklu ve doğru sırada gösterilir; iki CSV satırı, dört fiziksel kayıt (common, common_final, common_mp). Üretici ve bağımsız doğrulayıcı native kontrol baytlarını/format imzasını doğrudan kaynak ve çıktı üzerinde kontrol eder. Yanlış XML doğrulama öneki kaldırılarak gerçek disk ve external yolları karşılaştırılır; XML içeriği değişmedi. Toplam 18 FST, 27.415.403 bayt; diğer 15 payload, font ve diğer varlıklar aynı. Cihaz/Dolphin testi yapılmadı.

## Gercek EN/FR kaynak dil arsivi

USA FST: 24 EN + 24 FR FastFile, DE/IT/ES klasorlerinde FF yok. Native type 0x17 asset tablosu gercek sayim; 3190 canonical anahtar, 6149 EN inline fiziksel ve 6149 FR karsilik (6056 inline, 93 reference-only). 12.298 hizalanmis kaynak satiri; 1050 source-only reference ve 74 diger gercek native source-only kayit ayri; raw key/offset/asset table slot/format/native control SHA. HOME 80 gercek cok dilli SDK alani ayri ve ana oyunla eslestirilmedi. varliklar/source_comparison/ ve araclar/source_comparison.py --source-check HATA 0; 40 gecici tam FF 525.215.968 B SHA ve yol kontroluyle kaldirildi. Canonical/yama/XML degismedi, mevcut dogrula.py HATA 0.

## Native font calisma varliklari

varliklar/native_font_inputs/: 18 gercek native DDS alpha ROI, 36 outline alias ve 6 full-font native kod takasi; exact source SHA/FTI native geometry, metric ve editable vektor komutlari. Varsayilan font_patch.py bunlari okur; RJ2E52_FONT_MODE=generated eski kompozisyonu secen acik fallback'tir. 18 FST + XML ayri rebuild byte-exact, dogrula.py HATA 0. Eski subset vektorlerin aksansiz base kopyasi ve uc subset atlasinda U+0130 (İ) icin ayrik nokta eksikligi kaydedildi; bunlar onarilmadi. Tam font byte yolunda native TR glif var, Unicode takasi eski Latin glife bakar. Ayrinti varlik README'sinde; cihaz testi yok.

## Noktalı İ atlas onarımı

Eski font girdileri değiştirilmeden üç native DDS C4/U+0130 hücresi onarıldı (gfxfontlib_F1, CmFont1_glyphs_F1, cm_ig_font1_glyphs_F2). Aynı yüzün kaynak I gövdesi ve i noktasının gerçek alfa ROI'si, 1:1 native geometriyle birleştirildi. varliklar/font_dot_repair/ gerçek küçük kaynak ve hedef PNG'leri, FST/FTI haritasını, ROI/metric ve SHA kanıtlarını içerir. 232 alfa pikseli dışında bütün diğer atlas verileri, 15 diğer payload, tüm XML, GFX vektör ve Unicode takasları aynen. 3190 canonical, 6149 fiziksel kayıt; 436 fiziksel C4 kaydında 599 İ kullanımı. Yeni tam rebuild ve bağımsız dogrula.py HATA 0, 18 FST 27.415.403 B. Cihaz testi yok.
