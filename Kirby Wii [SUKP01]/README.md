# Kirby's Adventure Wii Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Kirby's Adventure Wii |
| Title ID | `SUKP01` |
| Bölge | PAL |
| WBFS klasörü | `Kirby Wii [SUKP01]` |
| Kaynak imaj | `E:\wbfs\Kirby Wii [SUKP01]\SUKP01.wbfs` (1426 MiB) |
| Veri dosyası sayısı | 2531 |
| Durum | Üretim başladı — `yama/` altında çıktı var, test durumu README notlarında. |
| Aday dosyalar | MSBT mesaj dosyası: 100, font (brfnt/bfn): 14, U8 arşivi (.arc): 11, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SUKP01.txt`](../raporlar/dosya-listeleri/SUKP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ TAMAMLANDI, FONT DESTEĞİ EKLENDİ

- Mesaj biçimi: **MSBT** (big-endian, UTF-16, 3 bölüm: LBL1, ATR1, TXT2; sıkıştırmasız `.msbt`).
- Metin klasörü: `DATA/files/msg/<Dil>/` — 5 dil (EU_English, EU_French, EU_German, EU_Italian,
  EU_Spanish), her dilde 20 dosya (toplam 100 MSBT).
- **20/20 dosya çevrildi.** Güncel bağımsız denetim: 1.792 İngilizce kayıt, 1.658 dolu TR kaydı, 1.358 kaynak İngilizceden farklı kayıt. Boş alanlar, adlar ve işaretler kaynakla uyumlu korunur.
- Movie, Ship, Challenge ve Common tablolarında 22 kaynak karşılaştırmalı anlam ve Türkçe akıcılık düzeltmesi uygulandı (20 fiziksel MSBT). Beş dildeki 100 kaynak MSBT'nin sütunları ve anahtarları, TR kontrol etiketleri, tüm 100 çıktı MSBT'nin yerel bölümleri ve 2.263 kontrol belirteci × 5 dil bağımsız doğrulandı. Diğer MSBT'ler ve dokuz font değişmedi.
- **Türkçe karakter desteği:** 9 BRFNT yazı tipine (`CommonEB`, `CommonEBOL`, `CommonEBOLP`,
  `CommonEBP`, `GunShooting`, `Movie`, `Setsuna1`, `Setsuna2`, `StaffCredits`) `ğ, Ğ, ı, İ, ş, Ş`
  glifleri eklendi (`araclar/brfnt_tr.py`). CMap denetimi: `var: çğıİöşüÇĞÖŞÜâîûÂÎÛ`, `eksik: -`.
  - CommonEB **I4 (fmt 0)**, diğer sekiz font **IA4 (fmt 2)** kullanır. Gerçek method-2 CMAP sayısı ve sıralı code/gid çiftleri, 54 yeni glifin metrik ve piksel verileri, korunmuş kullanılan özgün gliflerin eşitliği bağımsız doğrulandı. IA4 çift kanalı korunur; dokuz fontta noktasız ı, i glifinden gerçekten farklıdır.
  - Sayı/ruby/özel fontlar (`*_Num`, `ExternalChar`, `Ruby`, `Setsuna3`) metin harfi içermez, atlandı.
- `yama/riivolution/` altında **Riivolution yaması**: 20 MSBT × 5 dil = 100 dosya + 9 font +
  `SUKP01.xml` (109 FST hedefi, XML hariç 7.202.396 bayt).
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

`yama/riivolution/` klasörünün içeriğini SD kartın köküne kopyalayın:

```
SD:/riivolution/SUKP01.xml
SD:/riivolution/SUKP01/files/msg/...
SD:/riivolution/SUKP01/files/font/jp/...
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `SUKP01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Kirby Wii Türkçe Yama` → `Türkçe yama: Açık` ya da
  USB Loader GX / WiiFlow Riivolution desteği. Orijinal, değiştirilmemiş WBFS/ISO gerekir.
- Konsol dili fark etmez: 5 dil klasörüne de aynı Türkçe dosyalar yazılır.

## Çalışma dosyaları

- Düzenleme kaynağı: `ceviri/msbt/*.csv` (TR sütunu; diğer diller EN, FR, DE, IT, ES sütunlarında).
- Üretim: `python -X utf8 "araclar/yama_uret.py"` (gereken dosyaları WBFS'den geçici dizine çıkarır,
  paketler, doğrular, fontları yamalar, XML üretir).
- `--yeniden-cikar` geçici kaynağı yeniler; `--ascii-yedek` fontları yamalamadan üretir.
- `--font-only` yalnız dokuz fontu kaynaklardan üretir; CSV, MSBT ve XML değişmez. Bağımsız font regresyonu: `python -B araclar/font_dogrula.py` (HATA 0).
- Bağımsız tam doğrulama: `python -X utf8 -B araclar/dogrula.py` (HATA 0; MSBT başlık, LBL1/ATR1 metadata, TXT2, FST/XML, font denetimleri).
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "Kirby Wii [SUKP01]"`

## Sıradaki adımlar

1. Dolphin'de ve gerçek cihazda menü/diyalog/ipucu ekranlarını kontrol et (taşma, glif görünümü).
2. Ekran görüntülerini `raporlar/` altına ekle.

## Boş çeviri alanları kaynak denetimi: 31.12.2026

Kaynak metni dolu, TR alanı boş olan 22 kayıt beş özgün dilin MSBT dosyalarında birebir doğrulandı. SubgameCommon içindeki P1–P4 oyuncu kısaltmaları, diğer dillerdeki J1/SP1/G1 gibi yerelleştirme örnekleriyle uyumlu O1–O4 olarak düzenlendi (4 tekil, 20 fiziksel kayıt). Kalan 18 kayıt bilinçli olarak özgün: Ship içindeki 3 test kaydı, 3 yalnız yerel MSBT denetim kodu, 3 karakter özel adı, 3 rekor yok çizgisi, 3 yıldız/derece simgesi, Ninja! (Türkçede de aynı), / ve % simgeleri. Yalnız beş dildeki `/msg/EU_*/SubgameCommon.msbt` değişti; diğer 104 FST verisi ve 9 font birebir. Bağımsız HATA 0: 100 kaynak MSBT, 1.792 İngilizce kayıt, 1.662 dolu TR, 1.362 kaynak-farklı, 2.263 denetim kodu × 5 aynen, 54 glif, 109 FST hedefi / 7.202.396 B. Wii/Dolphin testi yapılmadı.

## Editable native font masks

`varliklar/fonts/` holds 54 independent glyph PNG masks, six per original font (one I4 grayscale L font and eight IA4 luminance/alpha LA fonts). `glyph_plan.json` records original/source donor and target slot metrics and SHA-256, native CMAP additions/removals/remaps, TGLP dimensions and ROI coordinates, and the digest outside the editable pixels. `yama_uret.py --font-only` and normal generation consume these masks directly; `font_dogrula.py` independently verifies glyph bytes and all noneditable bytes. No original font atlas or media is stored.

## 01.01.2027 dil redaksiyonu

Pause ve StaffCredit dışında kalan 18 tablonun tamamı (815 anahtar) İngilizce ve mevcut Türkçe metinle satır satır incelendi. Anlamı değişen adaylarda FR/DE/IT/ES kaynakları da karşılaştırıldı; Pause içindeki 7 bağlı yetenek etiketi aynı terimlerle güncellendi. Örneğin Crash → Patlama (patlama yeteneği), Fountain Hover → Su Jetiyle Süzülme, Condor Head → Kondor Hücumu, clockwork stars → mekanik yıldızlar. 12 CSV'de 38 kayıt düzeltildi, beş dilde 190 fiziksel MSBT kullanımına yansıdı. Kaynak dil ve anahtar sütunları, yerel denetim belirteçleri ve satır sonu sayıları, 40 diğer MSBT ile 9 font ve XML'in kanonik içeriği değişmedi. Bağımsız `dogrula.py` HATA 0: 1.792 İngilizce kayıt, 1.662 dolu TR, 1.362 kaynak-farklı, 2.263 denetim belirteci × 5, 54 düzenlenebilir glif, 109 FST / 7.202.076 B. Pause tablosunun geri kalanı ile StaffCredit bu turda bütünüyle redakte edilmedi. Cihaz/Dolphin testi bekliyor.

### 01.01.2027 ikinci tur: tüm ana metin anahtarlarının redaksiyonu

`Pause.csv` 772/772 kayıt ve `StaffCredit.csv` 205/205 kayıt incelendi (977 kayıt; önceki turda bunların yedisinde bağlı terim düzeltmesi yapılmıştı). Böylece bütün 20 tablodaki 1.792 İngilizce anahtar en az bir kez Türkçe metinle satır satır karşılaştırıldı; değişiklik adayları FR/DE/IT/ES ile ve gerçek kontrol/menü etiketleriyle karşılaştırıldı. Pause içindeki 41 ek düzeltme beş dilde 205 fiziksel kayda yansıdı. Örnekler: Donmuş düşmana vurmak yerine dokunmak (FR *toucher*, DE *anstupsen*, IT *tocca*, ES *tocar*), 14 kumanda açıklamasında oyuncunun baktığı yönün netleştirilmesi, kamçıyla yakalanan düşmanın savrulma yönleri, güçle yapılan saldırıların tuş basış süresine bağlılığı ve Su Altı Fırıldağı. StaffCredit içindeki 38 çevrilmiş görev başlığı ile değişmeden bırakılan 167 özgün kayıt (boş öğe ve telif metni dahil) doğrulandı; kişi adları, kuruluşlar ve telif bildirimi korunmuştur. Tablolar arası aynı kaynak etiketleri kontrol edildi; kalan 3 fark yalnız kumanda yönergelerindeki eşanlamlı dizilim/ifade, yetenek adı tutarsızlığı değil. Yalnız Pause CSV ve beş çıktı MSBT değişti, diğer 104 FST ve XML değişmedi. Bağımsız HATA 0; 1.792 İngilizce anahtar, 1.662 dolu TR, 1.362 kaynak-farklı, 2.263 kontrol belirteci × 5, 54 düzenlenebilir glif, 109 FST / 7.202.156 B. İki turda toplam 79 CSV düzeltmesi ve 395 fiziksel kullanım. Cihaz/Dolphin testi bekliyor.

## Resim yazıları

`araclar/resim_yazi.py` EU_ENG arşivlerindeki bonus, arena, sonuç ve mini oyun yazılarını (45 doku) Türkçe çizip 17 arşive yazar. Yazı tipi Grandstander (OFL, `varliklar/font/`). Oyun logoları (Kirby's Adventure Wii, Scope Shot) değiştirilmedi; Ninja Dojo Türkçe metinde de aynı addır.

```powershell
python -X utf8 araclar\resim_yazi.py --onizle %TEMP%\kirby.png
```

