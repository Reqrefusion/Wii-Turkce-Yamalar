# Wii Play: Motion Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Wii Play: Motion |
| Title ID | `SC8P01` |
| Bölge | PAL |
| WBFS klasörü | `Wii Play - Motion [SC8P01]` |
| Kaynak imaj | `E:\wbfs\Wii Play - Motion [SC8P01]\SC8P01.wbfs` (844 MiB) |
| Veri dosyası sayısı | 1235 |
| Durum | Üretim başladı — `yama/` altında çıktı var, test durumu README notlarında. |
| Aday dosyalar | Yaz0 arşivi (.szs/.lz): 759, MSBT mesaj dosyası: 156, CSV tablo: 98, font (brfnt/bfn): 12, U8 arşivi (.arc): 3, metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/SC8P01.txt`](../raporlar/dosya-listeleri/SC8P01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ TAMAMLANDI, FONT DESTEĞİ EKLENDİ

- Mesaj biçimi: **MSBT** (big-endian, UTF-16, 4 bölüm: LBL1, ATR1, TSY1, TXT2), sıkıştırma **LZ11 (0x11)**.
- Metin klasörü: `DATA/files/common/mess/bin/<Dil>/` — 6 dil, her dilde 26 `.msbt.lz`.
- **21/21 metin içeren dosya çevrildi** (663 TR satırı; kalan boş TR satırları yer tutucu/sayı/marka).
  1.452 kaynak kaydının 657 tanesi İngilizceden farklıdır. Menü ve dalış tablolarında yedi kaynak karşılaştırmalı anlam/akıcılık düzeltmesi yapıldı (12 fiziksel MSBT). Tüm 156 kaynak MSBT, CSV kaynak sütunları, 699 kontrol belirteci ve 126 çıktı MSBT'nin LBL1/ATR1/TSY1 bölümleri bağımsız denetlendi.
  Metinsiz 5 dosya (`mg111`, `mg120`, `mg122`, `mg130`, `sample`) boş yer tutucudan oluşur.
- **Türkçe karakter desteği eklendi:** 6 yazı tipinin (text_box01..03 + edge) tamamına
  `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi (`araclar/brfnt_tr.py`; CMap denetimi: eksik = yok).
  Yama artık **tam Türkçe karakterli** üretilir; ASCII yedeğe gerek yok.
- `yama/riivolution/` altında **Riivolution yaması**: 21 MSBT × 6 dil = 126 dosya + 6 font + `SC8P01.xml`
  (132 FST hedefi, XML hariç 2.314.489 bayt; tüm oyun kopyalanmaz, yalnızca değişen dosyalar).
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

`yama/riivolution/` klasörünün içeriğini SD kartın köküne kopyalayın:

```
SD:/riivolution/SC8P01.xml
SD:/riivolution/SC8P01/files/common/mess/bin/...
SD:/riivolution/SC8P01/files/common/font/...
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `SC8P01.xml` seç → *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalını açıp `Wii Play: Motion Türkçe Yama` seçeneğini açın; ya da USB Loader GX /
  WiiFlow'un Riivolution desteğini kullanın. Orijinal, değiştirilmemiş WBFS/ISO gerekir.
- Konsol dili fark etmez: tüm dil klasörlerine aynı Türkçe dosyalar yazılır.

## Font yaması nasıl çalışıyor?

- Orijinal fontlarda `ç, ö, ü, Ç, Ö, Ü, â, î, û` vardı; `ğ, ı, İ, ş, Ş, Ğ` yoktu.
- `araclar/brfnt_tr.py` dosya boyutunu büyütmeden:
  1. Kullanılmayan 6 hiragana glif yuvasını (あ い う え お か) Türkçe glifler için yeniden kullanır.
  2. Glif bitkilerini mevcut harflerden türetir: `i` → `ı`, `I` + nokta → `İ`, `g`/`G` + breve → `ğ`/`Ğ`,
     `s`/`S` + `ç`'nin çengeli → `ş`/`Ş`.
  3. CWDH metriklerini kaynak harften kopyalar.
  4. Son CMAP tarama tablosundaki kullanılmayan 6 kaydı (Japonca noktalama U+3000..U+3006)
     Türkçe karakterlere yönlendirir.
- Tüm oyun metinlerinde kullanılan karakter kümesi CSV'lerden çıkarılır; yalnızca hiç kullanılmayan
  kayıtlar değiştirilir.

## Çalışma dosyaları

- Düzenleme kaynağı: `ceviri/msbt/*.csv` (TR sütunu).
- Üretim: `python -X utf8 "araclar/yama_uret.py"` (gereken dosyaları WBFS'den geçici dizine çıkarır,
  paketler, doğrular, fontları yamalar, XML üretir).
- Kaynağı yeniden çıkarmak için: `--yeniden-cikar`. Fontsuz deneme için: `--ascii-yedek`.
- Bağımsız tam doğrulama: `python -X utf8 -B araclar/dogrula.py` (HATA 0; LZ11/MSBT, kaynak ve çıktı metinleri, 6 font arşivi, XML/FST).
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "Wii Play - Motion [SC8P01]"`
- Teknik ayrıntılar: [belgeler/KURULUM_VE_TEKNIK.md](belgeler/KURULUM_VE_TEKNIK.md)

## Klasörler

- `ceviri/msbt/`: 26 çok dilli CSV çeviri tablosu.
- `araclar/yama_uret.py`: bu oyunun yama üreticisi.
- `belgeler/`: teknik notlar ve kurulum.
- `yama/riivolution/`: SD karta kopyalanacak Riivolution yaması (`SC8P01.xml`, `SC8P01/`).
- `calisma/`: geçici çıktılar (git'e girmez).

## Sıradaki adımlar

1. Dolphin'de ve gerçek cihazda taşma/glif görünümü testini yap; ekran görüntülerini `raporlar/` altına koy.

31.12.2026: Boş TR kalite taraması: 1452 kayıt, 109 boş TR/boş olmayan EN ve 680 iki tarafı boş. 16 boş alan yerelleştirildi (3 oyuncu kısaltması, 5 ondalık metre, 4 süre gösterimi, 2 metre + 1 m/s birim boşluğu, 1 ölçüm boş değeri); mevcut oyuncu aralığı da O kısaltmasıyla tutarlılaştırıldı. Almanca/İspanyolca/Fransızca/İtalyanca özgün alanlar metin, ondalık virgül ve birim aralığını doğruladı. 93 kalan boş TR alanı saf belirteç, sayı, işaret, marka/telif veya bağlamı kesinleşmeyen Ex kısa etiketi olarak kaynak biçiminde bırakıldı; 680 iki tarafı boş kayıt değiştirilmedi. Kaynak dil sütunları ve MSBT kontrol imzaları aynen. Cihaz testi yapılmadı.

### Düzenlenebilir Türkçe font glifleri (31.12.2026)

- `varliklar/font/` altındaki 36 P2 PGM maskesi yalnızca altı metin fontundaki altı yeni Türkçe glifi içerir. Gerçek I4 değeri 0..15, native boyutlar (23×26, 25×28, 29×37, 32×41, 44×60, 48×64). `plan.json` kaynak LZ/U8 font SHA-256, başlangıç yama/maske SHA, GID/Unicode, hedef ROI, CWDH metrikleri ve mevcut CMAP alias planını kaydeder. Mevcut U+3000/3001/3002/3003/3005/3006 kaynak alias GID'leri ve U+9EC4/9ED2/9F3B/FFE0/FFE1/FFE5 eski kaldırılmış CMAP kayıtları aynen korunur; canonical TR'de kullanılmaz, yeni alias eklenmedi. Başlangıç maske hash'i tarihsel köken bilgisidir. Orijinal atlas/medya kopyalanmadı.
- `araclar/font_varliklari.py` maskeleri `araclar/yama_uret.py --font-only` ve tam native font üretiminde gerçekten tüketir. Bağımsız `font_dogrula.py` ve `dogrula.py`, RFNT/CWDH/CMAP, maskeler, metrikler, hedef dışı source GID metrikleri ve atlas nibble'ları, U8'de diğer BRLYT üyeleri kontrol eder. Altı sıkıştırılmış mevcut font paketinin bellek içinde yeniden üretimi byte-exact; 132 FST/XML, 26 canonical CSV/diğer yama payloadları değişmedi. Tam HATA 0; cihaz testi bekliyor.

### 01.01.2027 dil redaksiyonu

- `mg100ms`, `mg101ms`, `mg102ms`, `mg110ms`, `mg111ms`, `mg120ms`, `mg121ms`, `mg122ms`, `mg130ms`, `mg140ms`, `mg141ms` tablolarında 540 kayıt EN/TR tek tek incelendi (boş kayıtlar dahil); anlamı tartışmalı ifadeler mevcut hizalı DE/FR/ES/IT kaynaklarıyla karşılaştırıldı, NL sütunu bu adaylarda boş. 23 TR düzeltmesi, 7 MSBT × 6 dil = 42 değişen dosya / 138 fiziksel mesaj; kalan 90 yama dosyası, 6 font ve XML korunmuştur. Örnek: yakınlık uyarısı, hayaleti sürükleme, dondurmayı dengeleme, uzay gemisini ekrana yöneltme.
- `--kaynak-dizin` argümanının doğrudan DATA klasörü verildiğinde ikinci DATA yolunu eklemesi düzeltildi; gerçek DATA yoluyla tam üretim ve bağımsız doğrulama HATA 0. 156 özgün MSBT/1.452 EN/679 dolu TR/673 farklı, 699 kontrol belirteci, 126 MSBT + 6 font, 132 FST hedefi/2.314.141 B. Cihaz testi bekliyor.
- Aynı gün ikinci turda kalan 15 tabloda 912 kayıt EN/TR satır satır incelendi; boş EN kayıtlarında diğer kaynak dilde metin bulunmadığı da denetlendi. 18 yeni düzeltme/8 MSBT × 6 dil = 48 dosya, 108 fiziksel mesaj. Örnek: duvardan sektirme, taş atışında kumanda ve ön kol, tokmak rengi, iş birliği modu. Böylece 26/26 CSV ve 1.452/1.452 kayıt tam dil redaksiyonu (boş ve teknik kayıtlar dahil), 41 TR düzeltmesi/246 fiziksel mesaj. Son üretim çıkarma kökü verilerek de HATA 0: 132 FST/2.313.847 B; fontlar ve XML aynı. Cihaz testi bekliyor.
