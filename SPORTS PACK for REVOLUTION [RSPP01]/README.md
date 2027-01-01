# Wii Sports Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Wii Sports |
| Title ID | `RSPP01` |
| Bölge | PAL |
| WBFS klasörü | `SPORTS PACK for REVOLUTION [RSPP01]` |
| Kaynak imaj | `E:\wbfs\SPORTS PACK for REVOLUTION [RSPP01]\RSPP01.wbfs` (636 MiB) |
| Veri dosyası sayısı | 1156 |
| Durum | Tamamlandı — 1077/1077 dolu BMG mesajı çevrildi, 5 BRFNT fonta Türkçe glifler eklendi, 5 dil için Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/RSPP01.txt`](../raporlar/dosya-listeleri/RSPP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Metin/font arşivi: `files/<Dil>/SportsStatic/local.carc` — **Yaz0 sıkıştırmalı U8** (44 girdi).
  İçinde `common_message.bmg` (133 mesaj), `sports_message.bmg` (1200 mesaj) ve 5 BRFNT font bulunur.
- **Çeviri:** 1333 mesajın **1077/1077 dolu olanı** çevrildi (`ceviri/msbt/RSPP01.csv`,
  sütunlar: `dosya,anahtar,EN,TR`; kalan 256 mesaj zaten boş).
  - BMG `0x1A` kaçış dizileri `[[n]]` yer tutucularıyla korundu; kaçış içerikleri birebir aynı.
  - Satır sonları cümle çevirisinden sonra aynı satır sayısına dengeli sarıldı; 0 fark.
  - Kaynak metindeki `①-⑧`, `⇒`, PUA tuş simgeleri gibi özel karakterler korundu.
  - Çeviri makine destekli üretildi; isim/terim gözden geçirmesi önerilir.
- **Fontlar:** Arşivdeki 5 BRFNT yazı tipine `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi:
  `pac_nRodDb_32_I4`, `pac_nRodDb_32_IA4`, `pac_nRodDb_62_IA4`, `pac_nRodEb_32_I4`,
  `pac_nRodEb_70_IA4`.
  - `pac_nRodDb_32_I4` ana metin fontudur; Türkçe harfler ve `ç, ö, ü, Ç, Ö, Ü` kapsanır.
  - Kaynakta bulunan `①-⑧` gibi özel simgeler özgün durumdaki gibi ilgili font/fallback üzerinden
    gelmeye devam eder.
- **Riivolution yaması:** `yama/riivolution/RSPP01.xml` + 5 dil × `SportsStatic/local.carc`
  = **6 dosya, ~45,6 MB**. Arşivdeki diğer 37 girdi (arc/brres/model vb.) değiştirilmeden korundu.
  Diller: EN, FR, GE, IT, SP.
- **Doğrulama:**
  - 5 dilde 6.665 BMG mesajı kaynak kaçış dizileriyle birlikte karşılaştırıldı: **0 hata**.
  - 2.530 `0x1A` kaçış dizisi korundu; arşiv 44 girdi olarak kaldı.
  - XML'de eksik dosya yok.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

`yama/riivolution/` klasörünün içeriğini SD kartın köküne kopyalayın:

```
SD:/riivolution/RSPP01.xml
SD:/riivolution/RSPP01/files/{EN,FR,GE,IT,SP}/SportsStatic/local.carc
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `RSPP01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Wii Sports Türkçe Yama` → `Türkçe yama: Açık`.
  Orijinal, değiştirilmemiş WBFS/ISO gerekir.

## Çalışma dosyaları

- Düzenleme kaynağı: `ceviri/msbt/RSPP01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"` (gerekirse WBFS'den EN arşivini çıkarır,
  BMG'leri yeniden yazar, BRFNT'leri yamalar, Yaz0+U8 arşivini kurar, XML üretir).
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "SPORTS PACK for REVOLUTION [RSPP01]"`

## Sıradaki adımlar

1. Dolphin/gerçek cihazda menü, spor dalları ve eğitim talimatlarını kontrol et.
2. Ekran görüntülerini `raporlar/` altına ekle.

## Kaynak dilleriyle karşılaştırmalı redaksiyon

- İngilizce kanonik tablodaki 52 satır düzeltildi (tenis, bowling, golf ve beyzbol terimleri; eğitim adı/sonuç açıklamaları). İngilizce 1.333 kimlik ve kaynak satırları değişmedi; 1.077 dolu mesaj ve yer tutucular korundu.
- Önceki üretici EN arşivini beş hedefe kopyaladığı için diğer yerel arşivlerin özgün hiyerarşisi, yerel HOME üyeleri ve bazı görsel/veri üyeleri kayboluyordu. Artık her dil arşivi kendi disk kaynağından üretilir; 171 özgün metin dışı üye bayt düzeyinde korunur. 5 Türkçe BRFNT fontunun önceki yama SHA-256 değerleri değişmedi.
- `ceviri/msbt/locale_overrides.csv` özgün FR/GE/IT/SP tablolarında farklı belirteç, düğme simgesi veya boş alan içeren 81 satırı taşır. Kaynak locale INF1 meta bilgileri, MID1 bölümü ve tüm kaçış baytları aynen korunur. BMG bölümleri özgün biçimde 32 bayta hizalanır; ortak/boş ofsetler gerektiğinde korunur.
- Tam kapsam: 6.665 fiziksel mesaj, 5.319 dolu, 2.533 yerel kaçış dizisi, 5 FST hedefi, 45.449.936 bayt. `python -B araclar/dogrula.py` bağımsız doğrulama **HATA 0**; XML içerik kapsamı aynı. Wii/Dolphin testi yapılmadı.
- Ses, müzik ve video hedeflerine dokunulmadı.

## Özgün locale kaynak karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv gerçek EN/FR/GE/IT/SP local.carc içindeki common_message.bmg ve sports_message.bmg üyelerini özgün MID1 u32 kimliği ile eşler. Her iki bankanın 133+1200 benzersiz kimliği beş yerelde aynıdır; metinler, boş kaynaklar ve her yerelin kendi TR sonucu ayrı alanlardır. EN boş/diğer yerel dolu kayıtlar açık source-only durumu olarak işaretlenir; özgün yerel kontrol belirteçleri zorla EN ile eşitlenmez. ceviri/dil_karsilastirma_fiziksel.csv her fiziksel INF1 kaydının indis/metadata, MID1 kimlik, DAT1 byte ofseti, UTF-16BE ham dize/terminatör ve 0x001A kontrol dizisi konum/hex değerini korur. ceviri/dil_kaynaklari.json özgün disk/arşiv/BMG SHA-256, header/section metadata ve referanssız DAT boşluklarını belgeler; bağımsız veri yeniden kurulumu tüm özgün 10 BMG dosyasını byte-byte doğrular.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check mevcut kaynakla salt okunur karşılaştırma. 5 yama payloadı, XML, canonical RSPP01.csv ve locale_overrides.csv SHA256 birebir. Diğer arşiv girdileri, font/medya/müzik/ses/video değişmedi.

31.12.2026: 5 native EN kaynak fontun Türkçe glif maskeleri `varliklar/font_cells` altında intensity/alfa PNG, alan/metrik/donor/SHA planıyla saklandı. Önceki 25 fiziksel font kopyası birebir, kaynak bölgesel arşiv hiyerarşisi ve diğer üyeler aynen, HATA0.
