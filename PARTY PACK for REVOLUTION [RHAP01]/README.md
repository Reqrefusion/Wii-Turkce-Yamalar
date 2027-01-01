# Wii Play Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Wii Play |
| Title ID | `RHAP01` |
| Bölge | PAL |
| WBFS klasörü | `PARTY PACK for REVOLUTION [RHAP01]` |
| Kaynak imaj | `E:\wbfs\PARTY PACK for REVOLUTION [RHAP01]\RHAP01.wbfs` (100 MiB) |
| Veri dosyası sayısı | 137 |
| Durum | Tamamlandı — 572/572 dolu BMG mesajı çevrildi, 5 BRFNT fonta Türkçe glifler eklendi, 5 dil için Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/RHAP01.txt`](../raporlar/dosya-listeleri/RHAP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Metin arşivi: `files/<Dil>/Message/message.carc` — **Yaz0 sıkıştırmalı U8** arşivi; içinde
  `common_message.bmg` (133 mesaj) ve `party_message.bmg` (581 mesaj) bulunur.
- **Çeviri:** 714 mesajın **572/572 dolu olanı** çevrildi (`ceviri/msbt/RHAP01.csv`,
  sütunlar: `dosya,anahtar,EN,TR`; kalan 142 mesaj zaten boş).
  - BMG `0x1A` kaçış dizileri `[[n]]` yer tutucularıyla korundu; 145 mesajdaki 155 özgün (beş dilde 775 fiziksel) kaçış
    dizisi İngilizce kaynakla birebir aynı kaldı.
  - Satır sonları cümle çevirisinden sonra aynı satır sayısına dengeli sarıldı; 0 fark.
  - Çeviri makine destekli üretildi; kaynak karşılaştırmalı redaksiyon uygulandı.
- **Fontlar:** `files/<Dil>/Font/font.carc` (Yaz0 + U8) içindeki 5 BRFNT yazı tipine
  `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi:
  - `pac_nRodDb_32_I4.brfnt` (ana metin fontu — çeviride kullanılan tüm karakterleri kapsar;
    PUA tuş simgeleri ve `㌧` dahil)
  - `pac_nRodDb_32_IA4.brfnt`, `pac_nRodDb_62_IA4.brfnt`, `pac_nRodEb_32_I4.brfnt`,
    `pac_nRodEb_70_IA4.brfnt` (süs/başlık fontları; altı Türkçe glif eklendi)
  - `araclar/brfnt_tr.py`, `ç`/`c` glifi olmayan fontlar için sentetik cedilla üretecek şekilde
    genişletildi.
- **Riivolution yaması:** `yama/riivolution/RHAP01.xml` + 5 dil × (`Message/message.carc`,
  `Font/font.carc`) = **10 dosya, 11.711.680 bayt**. Diller: EN, FR, GE, IT, SP.
- **Doğrulama:**
  - 5 dilde 3.570 BMG kaydı (2.860 dolu) yeniden okunup TR metinlerle karşılaştırıldı: **0 hata**.
  - Tüm 775 `0x1A` kaçış dizisi ve eski/yeni BMG yapısı korundu.
  - XML'de eksik dosya yok; dış dosya yolları doğrulandı.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

`yama/riivolution/` klasörünün içeriğini SD kartın köküne kopyalayın:

```
SD:/riivolution/RHAP01.xml
SD:/riivolution/RHAP01/files/{EN,FR,GE,IT,SP}/Message/message.carc
SD:/riivolution/RHAP01/files/{EN,FR,GE,IT,SP}/Font/font.carc
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `RHAP01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Wii Play Türkçe Yama` → `Türkçe yama: Açık`.
  Orijinal, değiştirilmemiş WBFS/ISO gerekir.

## Çalışma dosyaları

- Düzenleme kaynağı: `ceviri/msbt/RHAP01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"` (gerekirse WBFS'den EN arşivlerini çıkarır,
  BMG'leri yeniden yazar, BRFNT'leri yamalar, Yaz0+U8 arşivlerini kurar, XML üretir).
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "PARTY PACK for REVOLUTION [RHAP01]"`

## Sıradaki adımlar

1. Dolphin/gerçek cihazda menü, açıklama ve mini oyun talimatlarını kontrol et.
2. Ekran görüntülerini `raporlar/` altına ekle.

## Redaksiyon (30.12.2026)

- 714 BMG kayıt kaynakla (EN; Fransızca/Almanca/İtalyanca/İspanyolca
  karşılıkları) incelendi. 35 benzersiz ifade / 36 fiziksel Türkçe kayıt
  düzeltildi (5 dilde 180 karşılık). Örnek: Pitch → Top Atma,
  Nibbler → Obur Balık, Touchy Fish → Ürkek Balık, My Record →
  Rekorlarım; ıstaka, madalya ve kumanda terimleri tutarlı hale getirildi.
- 455 kayıt kaynak metninden farklıdır; kalan dolu kayıtlar özel ad,
  rakam, ortak simge veya yalnızca yer tutucudur. 9 oyun adı ve oynanış
  metinleri gerçekten Türkçedir. `common_message.bmg` (133) ve
  `party_message.bmg` (581) tam kapsamda.
- Önceki üreticinin 140 aktif olmayan sıfır ofsetini sıradan mesaja
  dönüştürme hatası giderildi; iki açık boş kayıt ayrı korunur. BMG
  INF1/DAT1/MID1 32 bayta hizalandı. U8 başlığı özgün kaynaktaki gibi
  bağıl 74 bayttır (önceki yanlış 106 bayt); düğüm/isim tablosu korunur.
- 5 font ve XML önceki SHA-256 ile birebir, tam font üretiminin
  bellekteki sonucu da byte-exact. 5 fontun tümünde 12 Türkçe glif ve
  ana metin fontunda kullanılan tüm karakterler mevcut.
- `python -X utf8 araclar/yama_uret.py --message-only` yalnız beş metin
  arşivini üretir. `python -X utf8 araclar/dogrula.py`: 3.570 fiziksel
  kayıt, 775 fiziksel kontrol dizisi, PUA/satır sonu, 140 sıfır ofset
  ve 2 açık boş kayıt, INF1/MID1, font ve 10 hedef (11.711.680 bayt)
  bağımsız doğrulamada **HATA 0**.
- 14 yerel grafik arşivinin iç içe üyelerinde başka BMG bulunmadı;
  135 BRLYT içinde karışık dil/test yerleşim örnekleri ve TPL grafikler
  bulunur. Bunlar runtime'da BMG ile doldurulma durumu ayrıca cihazda
  değerlendirilmelidir; statik grafik/yerleşim varlıkları değiştirilmedi.
  Ses, müzik ve video korunmuştur. Dolphin/gerçek Wii testi yapılmadı.

### Özgün dil karşılaştırması

Beş gerçek kaynak CARC, 714 özgün MID1 kimliği ve 3570 fiziksel kayıt. EN, FR, DE, IT, ES değerleri yerel INF1, kontrol baytları ve UTF16BE kayıtlarıyla saklandı; NL kaynak bulunmadı. FST yolları ve özgün kayıt baytları `python -B araclar/dil_karsilastirma.py --check` ile doğrulanır (DIL HATA 0). Türkçe tablo, yama ve XML değişmedi.

31.12.2026: Beş native RFNT fontundaki 54 Türkçe glif, 90 düzenlenebilir PGM kanalı ve varliklar/font/plan.json kaynak SHA/GID/ROI/metrik/alias planına ayrıldı. Yerel üretici maskeleri tüketir; bağımsız doğrulama hedef dışı atlas nibble’larını/metrikleri korur ve mevcut beş sıkıştırılmış font arşivini birebir yeniden üretir. HATA 0, 10 FST/11.711.680 B. Ayrıntı: varliklar/font/README.md.


## Redaksiyon (01.01.2027)

- Sıfır tabanlı 0–499 arası 500 canonical BMG kaydı (common 0–132, party 0–366) tek tek incelendi. EN ve gerçek FR/DE/IT/ES karşılıkları ile sekiz ifade düzeltildi; beş dilde 40 fiziksel kayıt. Pil uyarısı, kişisel rekorlar, ek kumanda, Aut, ek tank/ikmal ve hedeflere ateş etme eğitimi bağlamları.
- BRFNT ana metin fontunda en uzun satır genişliği önceki metni aşmadı; kaçış belirteçleri, PUA simgeleri ve LF sayısı değişmedi. Kaynak karşılaştırma tablosu yeniden üretildi; yalnız 8 TR alanı farklı.
- 714 MID1 kimliği, 3.570 fiziksel kaynak kaydı, 155 özgün kontrol ve beş dilde 775 fiziksel kontrol, 140 özgün sıfır ofset, iki açık boş kayıt, beş font ve 10 FST / 11.711.320 bayt: native ve dil doğrulaması HATA 0. Yalnız beş Message CARC dosyası değişti; fontlar, düzenlenebilir glif girdileri ve XML aynen korundu. Cihaz testi yok. Devam: canonical indeks 500 (party_367).
