# Wii Sports Resort Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Wii Sports Resort |
| Title ID | `RZTP01` |
| Bölge | PAL |
| WBFS klasörü | `WSP2 EU(P) [RZTP01]` |
| Kaynak imaj | `E:\wbfs\WSP2 EU(P) [RZTP01]\RZTP01.wbfs` (1032 MiB) |
| Veri dosyası sayısı | 577 |
| Durum | Tamamlandı — 3050/3050 dolu BMG mesajı çevrildi, 2 BRFNT fonta Türkçe glifler eklendi, 5 dil için Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | font (brfnt/bfn): 12, U8 arşivi (.arc): 3, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RZTP01.txt`](../raporlar/dosya-listeleri/RZTP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Metin arşivi: `files/<Dil>/Message/message.carc` — Yaz0 + U8; içinde tek `sports2.bmg` (3398 mesaj).
- **Çeviri:** 3398 mesajın **3050/3050 dolu olanı** çevrildi (`ceviri/msbt/RZTP01.csv`;
  kalan 348 mesaj zaten boş).
  - BMG `0x1A` kaçış dizileri `[[n]]` yer tutucularıyla korundu; kaynak kaçış içerikleri
    birebir aynı kaldı.
  - Satır sonları cümle çevirisinden sonra aynı satır sayısına dengeli sarıldı; 0 fark.
  - Çeviri makine destekli üretildi; spor terimleri ve kontrol talimatlarına kaynak karşılaştırmalı redaksiyon uygulandı.
- **Fontlar:** `files/<Dil>/Font/font.carc` içindeki 2 BRFNT yazı tipine `ğ, Ğ, ı, İ, ş, Ş`
  glifleri eklendi:
  - `00_WS2_nRodB_32_IA4.brfnt` (ana metin fontu; `ç, ö, ü, Ç, Ö, Ü` ve PUA simgeleri mevcut)
  - `01_WS2_nRodEb_60_IA4.brfnt` (başlık/süs fontu; altı Türkçe glif eklendi)
- **Riivolution yaması:** `yama/riivolution/RZTP01.xml` + 5 dil × (`Message/message.carc`,
  `Font/font.carc`) = **10 dosya**. Diller: EN, FR, GE, IT, SP.
- **Doğrulama:**
  - 5 dilde 16.990 BMG mesajı kaynak kaçış dizileriyle birlikte karşılaştırıldı: **0 hata**.
  - XML'de eksik dosya yok; her bir dış dosya yolu doğrulandı.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

```
SD:/riivolution/RZTP01.xml
SD:/riivolution/RZTP01/files/{EN,FR,GE,IT,SP}/Message/message.carc
SD:/riivolution/RZTP01/files/{EN,FR,GE,IT,SP}/Font/font.carc
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `RZTP01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Wii Sports Resort Türkçe Yama` → `Türkçe yama: Açık`.

## Çalışma dosyaları

- Çeviri: `ceviri/msbt/RZTP01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "WSP2 EU(P) [RZTP01]"`

## Sıradaki adımlar

1. Dolphin/gerçek cihazda menü, spor dalları ve eğitim talimatlarını kontrol et.
2. Ekran görüntülerini `raporlar/` altına ekle.

## Redaksiyon (30.12.2026)

- 3.398 kaynak kayıt tarandı; 3.050 dolu metinden 41 benzersiz kaynak
  ifadesi, 88 fiziksel kayıt düzeltildi (5 dilde 440 karşılık).
  İngilizce ile Fransızca/Almanca/İtalyanca/İspanyolca PAL kaynakları
  karşılaştırıldı. Örnek: Double Digit → Aynı Rakamlar (iki rakam aynı
  olmalı), Rack 'Em Up! → 100 Ok İsabeti!, Frisbee Dog → Köpekle Frizbi,
  Turkey → Üç Strike, Match Point → Maç Puanı.
- Yer tutucu sırası, özel kontrolcü glifleri (PUA) ve satır sonu sayıları
  birebir korunur. 2.419 kaynak metninden farklı TR kayıt; 348 boş/aktif
  olmayan kayıt aynen korunur.
- Üretici U8 başlık uzunluğunu kök ofsetine göre yazar ve özgün U8
  başlığı/düğüm/isim tablosunu koruyarak yalnız mesajı değiştirir. Önceki
  hatalı mutlak başlık boyutu (69) kaynak biçimindeki 37 bayta döndü.
- `python -X utf8 araclar/yama_uret.py --message-only` beş metin arşivini
  yeniden üretir. Beş font arşivi ve XML önceki SHA-256 ile aynı;
  tam üretimde font arşivi yeniden hesaplandığında da aynı baytlar elde edildi.
- `python -X utf8 araclar/dogrula.py` bağımsız Yaz0/U8/BMG ve RFNT
  doğrulaması: 16.990 fiziksel kayıt, kaynak kontrol baytları, INF1
  nitelikleri, MID1 kimlikleri, 12/12 Türkçe glif ve 10 hedef
  (4.402.060 bayt), **HATA 0**. Beş PAL dilinde MID1 kimlikleri aynı;
  Türkçe metnin kontrol/yerleşim şablonu İngilizce kaynaktır.
- Orijinal müzik, ses, video ve diğer medya değiştirilmedi.
  Dolphin/gerçek Wii testi yapılmadı.

31.12.2026: Düzenlenebilir özgün dil karşılaştırma tablosu `ceviri/dil_karsilastirma.csv`. Gerçek PAL FST yalnız EN/FR/GE/IT/SP `Message/message.carc` dosyalarını içerir; beşi seçmeli ve kendi RZTP01 diskinden çıkarıldı (DE=GE, ES=SP, NL yok). 3.398 benzersiz MID1 kimliği ve sırası beş dilde birebir; canonical `ceviri/msbt/RZTP01.csv` EN/TR aynen snapshot, FR/DE/IT/ES özgün, NL `missing_locale`. Her dilde 297 inactive; EN/FR/IT/ES 51, DE 45 gerçek active-empty alan; kontrol dizileri EN/FR/DE/IT/ES sırasıyla 1261/1273/1270/1271/1274. Datanın native DAT offset, INF1 nitelik hex ve tam kaçış payload hex değerleri satır bazlı saklanır; metin + kontrol dizileri, sonlandırıcı dahil özgün UTF16BE kaydı birebir yeniden kurar. `ceviri/dil_kaynaklari.json` gerçek disk/FST/SHA/boyut; `python -X utf8 araclar/dil_karsilastirma.py --extract --export --check` sadece beş mesaj arşivini geçici kaynakta hazırlar ve karşılaştırmayı tekrar üretir; `--check` kaynak/native kontrol ve canonical eşleşmesini denetler. Canonical çeviri CSV ve 10 yama dosyası/XML birebir; tam HATA0, 4.402.060 B. Medya/E: değişmedi; cihaz testi yapılmadı.

### Düzenlenebilir Türkçe font glifleri (31.12.2026)

- `varliklar/font/` altında 18 ayrı native I4 P2 PGM maskesi: `00` fontu 6 adet 30×32, `01` fontu 12 adet 55×55; piksel değerleri 0..15. Yalnızca eklenen Türkçe glifler, kaynak atlası veya medya yok. `plan.json` kaynak RFNT / CARC ve ilk çıktı / maske SHA-256, GID/Unicode, görsel ROI, CWDH metrikleri, native doku geometrisi, mevcut eşleme/alias düzenini kaydeder. İlk maske hash'i tarihsel köken bilgisidir; düzenlemeyi engellemez. `00` fontundaki altı Japonca kaynak GID aliası (U+3001/3002/300C/300D/3012/3041) ve altı eski silinmiş CMAP kaydı (U+E028/E06B/FF0B/FF0C/FF0D/FF0E) mevcut yamanın birebir aynı durumudur; TR metinde kullanılmaz ve bu iş ek alias yaratmaz. `01` fontunda tüm 122 kaynak eşleme korunur.
- `araclar/font_varliklari.py` kaynak RFNT ve mevcut native yerleştirme planını kontrol ederek maskeleri `font_yama.py` üretimine uygular. `python -X utf8 araclar/yama_uret.py --font-only` veya tam üretim. `araclar/font_dogrula.py` ve tam `araclar/dogrula.py` bağımsız RFNT/CWDH/CMAP okumasıyla maskeleri, metrikleri, mevcut alias planını ve hedef ROI dışındaki tüm texture nibble değerlerini doğrular; kaynak metrikleri hedef GID'ler dışında birebir.
- Mevcut 5 dil font arşivi byte-exact yeniden üretildi (bellekte), 10 FST /4.402.060 B, XML, canonical çeviri ve kaynak karşılaştırma dosyaları değişmedi; HATA 0. Cihaz testi bekliyor.

## Resim yazıları

Depo kökündeki `araclar/home_menu_resim.py` `EN/Static/local.carc` içindeki HOME menüsü ve spor bildirimi resimlerini (22 doku) Türkçe çizer. Strike ve Spare metin çevirisinde de aynı kaldığı için değiştirilmedi. Yazı tipi M PLUS Rounded 1c (OFL).

