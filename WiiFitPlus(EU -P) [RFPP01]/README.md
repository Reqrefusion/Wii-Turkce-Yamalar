# Wii Fit Plus Kanalı Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Wii Fit Plus Channel |
| Title ID | `RFPP01` |
| Bölge | PAL |
| WBFS klasörü | `WiiFitPlus(EU -P) [RFPP01]` |
| Kaynak imaj | `E:\wbfs\WiiFitPlus(EU -P) [RFPP01]\RFPP01.wbfs` (2146 MiB) |
| Veri dosyası sayısı | 1156 |
| Durum | Tamamlandı — 6003/6003 dolu BMG mesajı çevrildi, 5 BRFNT fonta Türkçe glifler eklendi, 5 dil için Riivolution yaması hazır; cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 4 |
| Dosya listesi | [`raporlar/dosya-listeleri/RFPP01.txt`](../raporlar/dosya-listeleri/RFPP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Metin arşivi: `files/<Dil>/Message/message.carc` — Yaz0 + U8; içinde `health_message.bmg` (6089 mesaj).
- **Çeviri:** 6089 mesajın **6003/6003 dolu olanı** çevrildi (`ceviri/msbt/RFPP01.csv`;
  kalan 86 mesaj zaten boş).
  - BMG `0x1A` kaçış dizileri `[[n]]` yer tutucularıyla korundu; kaçış içerikleri birebir aynı.
  - Satır sonları cümle çevirisinden sonra aynı satır sayısına dengeli sarıldı; 0 fark.
  - Kaynak özel simgeleri (PUA ikonları, tam genişlik karakterler, `★未使用` vb.) korundu.
  - Çeviri makine destekli üretildi; isim/terim gözden geçirmesi önerilir.
- **Fontlar:** `files/<Dil>/Font/font.carc` içindeki 7 girdiden metin içeren 5 BRFNT fonta
  `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi:
  - `pac_nRodDb_32_I4` (ana metin fontu; Türkçe harfler + `ç, ö, ü, Ç, Ö, Ü` kapsanır)
  - `pac_nRodDb_32_IA4`, `pac_nRodDb_62_IA4`, `pac_nRodEb_32_I4`, `pac_nRodEb_70_IA4`
  - `fit_kakouG5_52_I4` ve `pac_nRodDb_200_IA4` sayı/simge fontları olduğu için atlandı.
- **Riivolution yaması:** `yama/riivolution/RFPP01.xml` + 5 dil × (`Message/message.carc`,
  `Font/font.carc`) = **10 dosya, ~14,33 MB**. Diller: EN, FR, GE, IT, SP.
- **Doğrulama:**
  - 5 dilde **30.445 BMG mesajı** ve **29.220 `0x1A` kaçış dizisi** kaynakla karşılaştırıldı: **0 hata**.
  - XML'de eksik dosya yok; yollar `/files/...`.
  - `kalite_tarama.py`: `eksik 0`, `token 0`, `mojibake 0`, `degisken 0`; `japonca 35` kaynakta
    değişmeden kalan `★未使用` ifadesinden kaynaklanan yanlış pozitif.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

```
SD:/riivolution/RFPP01.xml
SD:/riivolution/RFPP01/files/{EN,FR,GE,IT,SP}/Message/message.carc
SD:/riivolution/RFPP01/files/{EN,FR,GE,IT,SP}/Font/font.carc
```

- **Dolphin:** Oyunun üzerine sağ tık → *Start with Riivolution Patches* → `RFPP01.xml` seç →
  *Türkçe yama: Açık*.
- **Gerçek Wii:** Riivolution kanalında `Wii Fit Plus Türkçe Yama` → `Türkçe yama: Açık`.

## Çalışma dosyaları

- Çeviri: `ceviri/msbt/RFPP01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "WiiFitPlus(EU -P) [RFPP01]"`

## Sıradaki adımlar

1. Dolphin/gerçek cihazda menü, ölçüm ve egzersiz ekranlarını kontrol et.
2. Ekran görüntülerini `raporlar/` altına ekle.

## Redaksiyon ve yerel biçim kontrolü

- İngilizceyi Fransızca, Almanca, İtalyanca ve İspanyolca özgün kayıtlarla karşılaştırarak 21 ayrı metin, tekrarlarıyla 27 CSV kaydı (135 fiziksel mesaj) düzeltildi. Kontrol belirteçlerinin sırası, satır sayısı ve kaynak simgeleri korundu.
- Önceki üreticide U8 başlık boyutu mutlak ofset olarak yazılıyor, BMG DAT1 hizası/özgün +32 boyut alanı ve 68 sıfır ofset korunmuyordu. Bunlar düzeltildi. MID1, INF1 metaverisi ve U8 kaynak başlığı özgün EN arşivine göre doğrulanıyor.
- Önceki tasarım gibi beş dilde EN tabanlı Türkçe şablon kullanılıyor; farklı yerel kontrol dizileri EN ile karıştırılmadı. Diğer 6062 mesajın ham baytı, beş Font/font.carc arşivi ve XML önceki yamayla aynı kaldı.
- Bağımsız doğrulama: python -X utf8 -B araclar/dogrula.py . Beş dilde 30.445 mesaj, 29.220 kontrol dizisi, 10 FST dosyası (15.855.640 bayt), beş dilde 5 metin fontu ve diğer üyeler: HATA 0. Sadece metin üretmek için python -X utf8 -B araclar/yama_uret.py --text-only. Cihaz/Dolphin testi yapılmadı.


### Yerel kaynak şablonu incelemesi

Dört özgün yerel Message.carc arşivi yalnızca health_message.bmg içerir; değişik bir grafik, medya veya başka üye yoktur. U8 biçim üstverisi (değişken BMG üye boyutu dışında) ve 24.384 baytlık MID1 tablosu beş dilde tamamen aynıdır, SHA-256: 53c790653ef044d8f5bb468bb66dcbb8781d928676b1db8fe8c14708b3419b18. Diğer yerel özellikler ise farklıdır:

| Dil | EN'den farklı ham kontrol dizisi (mesaj) | Farklı INF1 üstverisi (mesaj) | Farklı boş/dolu durum | Kontrol/üstveri/ofset uyumsuz toplam kayıt |
|---|---:|---:|---:|---:|
| FR | 738 | 359 | 12 | 1080 |
| GE | 457 | 317 | 6 | 753 |
| IT | 439 | 405 | 10 | 822 |
| SP | 487 | 301 | 3 | 768 |

Örneğin FR health_88 ağırlık eşiğini 2 kg, EN 4 lb olarak gösterir; GE health_88 ve health_89 boştur. Bunlar yalnızca çevrilebilir düz metin farkları değildir. Bu nedenle eski yamanın EN tabanlı Türkçe BMG şablonu beş dil için bütünüyle korunmuştur: EN kontrol/ölçü birimi ve INF1 şablonu kullanılır; yerel kontrol ve üstveri birebir korunuyor iddiası yoktur. MID1 ve U8 ortak şablonu tüm gerçek dil kaynaklarıyla aynı, hedeflenen arşivlerde korunması gereken başka grafik/medya üyesi yoktur. Dört yerel varyantın farklı kontrol yapısına uyumlandırılması, ayrı kaynak karşılaştırmalı çeviri ve doğrulama gerektirir; burada doğrulanmamış parametre eşlemesi yapılmadı. Önceki beş font arşivi olduğu gibi korunmuştur.

## Özgün kaynak dilleri

RFPP01 özgün disk ve health_message.bmg yapısı gerçekten Wii Fit Plus PAL oyununa aittir. `ceviri/dil_karsilastirma.csv` gerçek 5 dil bankasını (EN, FR, GE=DE, IT, SP=ES) aynı byte-exact MID1 bölümü ve 6.089 benzersiz native 32 bit MID1 kimliği ile karşılaştırır. 30.445 fiziksel özgün kayıt (30.008 dolu), 340 sıfır-ofset alias (her dilde 68); NL ve JP kaynak bankası yok. Her dilin metni, göreli/mutlak DAT1 ofseti, NUL dahil ham uzunluğu, ayrı 8 baytlık INF1 metadata ve native 0x001A kontrol bloklarının tam byte-offset/hex değeri kayıpsız saklanır. Özgün DAT1 havuzları, alias ve padding dahil tam BMG dosyasına byte-exact tekrar kurulup denetlendi. Farklı yerel kontrol/ölçü birimi veya INF1 verileri EN kaynakla birleştirilmez; yamanın önceki EN tabanlı tasarımı değişmedi.

`ceviri/dil_kaynaklari.json` gerçek 5 FST kaynağının SHA-256, boyut, BMG/MID1/INF1/U8 ve padding bilgilerini belgeler. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız seçmeli 5 özgün mesaj arşivini yerel diskten okur; `--check` mevcut kaynaktan salt okunur doğrulama. Mevcut canonical EN/TR, 10 yama dosyası/XML, font, sağlık/egzersiz metinleri ve medya değiştirilmedi.

### Düzenlenebilir Türkçe font glifleri (31.12.2026)

- `varliklar/font/` altında 5 native RFNT fontundaki 53 yeni Türkçe glif için 89 P2 PGM kanal maskesi: 17 I4, 36 IA4 glif × iki ayrı 0..15 kanal ayrımı. Yalnızca eklenen glifler; orijinal atlas/medya yok. `plan.json` ayrı kaynak/ilk çıktı CARC/RFNT SHA-256, GID/ROI/CWDH metrikleri, native geometri, gerçek blok sayısı, eski alias ve kaldırılmış CMAP kayıtları. `pac_nRodDb_32_I4` mevcut altı kullanılmayan alias GID ve altı kaldırılmış eşleme TR metinde kullanılmaz; diğer dört fontun bütün şu anki kaynak eşlemesi korunur. Yeni alias eklenmedi.
- `araclar/font_varliklari.py` maskeleri `font_yama.py` ile `yama_uret.py --font-only` ve tam üretime bağlar. Bağımsız `font_dogrula.py` ve tam `dogrula.py`: RFNT gerçek blok sayısı, FINF pointer TGLP/CWDH/CMAP, bütün döngüsüz CMAP zinciri ve sıfır terminali; hedef maskeler/metrikler, kaynak atlas nibble'ları ve hedef dışı yeni sayfa dolgu byte'ları, diğer iki font byte-exact. Beş mevcut Font.arc arşivi bellek içinde birebir yeniden üretildi (SHA-256 `615c7573747541a18230c0278af9e4b3818a3eba79534407444c44c51d1e79aa`). Tam HATA 0; 10 disk hedefi 15.855.640 B, XML/canonical/dil karşılaştırması ve kaynak disk değişmedi. Cihaz testi bekliyor.

31.12.2026 çok dilli kalite denetimi: Japonca karakter içeren 35 Türkçe alanın tamamı beş gerçek kaynak dildeki `★未使用` (kullanılmayan kayıt) yer tutucusudur; yalnız İspanyolcanın bir kaynak alanında ek baş boşluğu vardır. Hiçbiri oyuncuya gösterilecek Japonca cümle değildir; native işaretler aynen korundu. 10 sıradan menü/sayaç/sonuç etiketi FR/DE/IT/ES kaynak karşılaştırmasıyla düzeltildi (ör. `time` sayacı artık “kez”, eşitlenen rekor ayrı belirtilir). Ölçü birimi, sağlık/egzersiz talimatı, kontrol kodları, fontlar ve XML değişmedi; 5 mesaj arşivi yeniden üretildi, tam bağımsız HATA 0. Kanıt `raporlar/2026-12-31-redaksiyon-kaynak.json`. Cihaz testi bekliyor.
