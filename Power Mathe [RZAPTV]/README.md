# Lernerfolg Grundschule: Power Math (Power Mathe) Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Lernerfolg Grundschule Power Math |
| Title ID | `RZAPTV` |
| Bölge | PAL |
| WBFS klasörü | `Power Mathe [RZAPTV]` |
| Kaynak imaj | `E:\wbfs\Power Mathe [RZAPTV]\RZAPTV.wbfs` (434 MiB) |
| Veri dosyası sayısı | 1208 |
| Durum | Tamamlandı — oyunun kendi resmi Türkçe XMLData dosyaları tüm dillere kopyalandı; klavye BRFNT fontuna Türkçe glifler eklendi; Riivolution yaması hazır. |
| Aday dosyalar | metin: 6, XML: 43, JSON: 1, CSV: 5, ARC: 30, BRFNT: 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RZAPTV.txt`](../raporlar/dosya-listeleri/RZAPTV.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Oyun diskinde **resmi Türkçe yerelleştirme** (`files/plm/language/tr/XMLData/*.xml`) zaten mevcut:
  6 XML dosyası (`application`, `freddy`, `gui`, `i18n`, `messages`, `systemerrors`), toplam 1105 değer.
- Bu resmi Türkçe dosyalar `en, de, es, fr, it` dil klasörlerine kopyalandı (30 XML).
  Makine çevirisi kullanılmadı.
- **Font:** `files/plm/data_wii/keyboard/WiiBitmapFontType1.brfnt` içine `ğ, Ğ, ı, İ, ş, Ş`
  glifleri eklendi (`ç, ö, ü, Ç, Ö, Ü` zaten vardı).
- **Riivolution yaması:** `yama/riivolution/RZAPTV.xml` + 30 XML + 1 font = **28 dosya, ~4,57 MB**.
- **Doğrulama:**
  - 5 dilde 30 XML'deki 1105 değer resmi Türkçe kaynakla birebir aynı: 0 fark.
  - Fontta altı Türkçe glif doğrulandı.
  - XML'de 28 dosya mevcut, eksik yok.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Çalışma dosyaları

- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "Power Mathe [RZAPTV]"`

### Özgün resmi dil arşivi
33 gerçek kaynak XML, altı dil (EN/DE/ES/FR/IT ve resmi TR), 221 native anahtar/1326 fiziksel kayıt. Kaynak XML satır baytları, yorumlar, konuşmacı ve i18n kategori metadata kayıpsız tutuldu. ES/FR/IT messages.xml fiziksel olarak yok; kaynak arşivinde açık durum. `python -B araclar/dil_karsilastirma.py --check` ve `python -B araclar/dogrula.py`: HATA 0 (27 XML+1 font). Resmi TR ve yama değişmedi.

6 Türkçe klavye glifi gerçek native I4 30×36 PGM ve kaynak SHA/GID/ROI/metrik/alias planına ayrıldı; üretici maskeleri okur, bağımsız denetim 24 RFNT blok, 21 döngüsüz CMAP ve terminal sıfır ile hedef dışı kaynak atlas/metrikleri doğrular. Eski font byte-exact, 28 FST HATA 0.
