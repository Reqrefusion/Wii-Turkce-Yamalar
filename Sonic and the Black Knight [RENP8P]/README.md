# Sonic and the Black Knight Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Sonic and the Black Knight |
| Title ID | `RENP8P` |
| Bölge | PAL |
| WBFS klasörü | `Sonic and the Black Knight [RENP8P]` |
| Kaynak imaj | `E:\wbfs\Sonic and the Black Knight [RENP8P]\RENP8P.wbfs` (3658 MiB) |
| Veri dosyası sayısı | 928 |
| Durum | Genişletilmiş Türkçe yama — hikâye altyazıları, bölüm içi diyaloglar, görev/ekipman ve arayüz metin tabloları; bağımsız doğrulama HATA 0. |
| Aday dosyalar | metin (txt/xml/json/ini): 21, U8 arşivi (.arc): 11, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RENP8P.txt`](../raporlar/dosya-listeleri/RENP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RENP8P.xml` ve `riivolution/RENP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).


## Yama kapsamı ve doğrulama

İngilizce Wii yerel metin arşivlerinden üretilen Türkçe yama, gerçek
hikâye (event) altyazısı, bölüm içi rehber ve konuşma satırları,
görev açıklamaları, eşya/ekipman adları ve açıklamaları, Savaş Modu,
kilit açma, hazine, sıralama ve diğer FCO arayüz metinlerini kapsar.

- 29 seçili özgün İngilizce ONE dosyası tarandı, 66 FCO tablosunda
  7.166 fiziksel kayıt incelendi. 3.057 tekil kaynak ifade için CSV
  oluşturuldu; 2943 tekil ifade Türkçeleştirildi.
- Yama 4.875 fiziksel kayıt değişikliği içeren 17 ONE arşivi ve
  Riivolution XML'den oluşur (arşivler toplam 13.926.156 bayt).
- ONE: big-endian dosya dizini, her iç üye Sega PRS sıkıştırmalı.
  FCO/FTE: metin glif kimlikleri ve doku koordinatları. GVR: gerçek
  Wii I4 yoğunluk biçimi. Türkçe metin için yeni glif atlasları
  eklenmiştir; tüm özgün atlaslar ve hedef dışı sıkıştırılmış üyeler
  byte-birebir korunur.
- `ceviri/metin.csv`: düzenlenebilir Türkçe karşılıklar ve kaynak
  glif atlası görsel okuması (`EN_OCR`). Kaynakta karakter kodları
  değil glif indisleri bulunduğu için bazı I/l, noktalama veya
  tipografik görsel tanıma farklılıkları oluşabilir. Yama üretiminde
  özgün glif dizisi ve kaynak arşiv SHA-256 birebir doğrulanır.
- Bağımsız PRS okuyucu, 1.706 özgün metin/atlas üyesinde diğer
  okuyucuyla aynı sonucu verdi. Üretim sonrasında `araclar/dogrula.py`
  **HATA 0**: 7.166 kayıt, 4.875 değişiklik, 17 arşiv, 12 Türkçe glif
  her değişen atlas grubunda görünür; tüm XML FST yolları özgün
  WIT dosya listesinde mevcuttur.
- Boş kayıtlar, yapım ekibi isimleri, ASCII klavye düzeni, Japonca
  yer tutucu/isimler ve bir gelişmiş biçemli satır korunmuştur.
  Görsele gömülü menü yazıları ve oyun metni dışındaki varlıklar
  bu kapsamın dışındadır. Ses ve müzik dosyaları değiştirilmemiştir.
- Gerçek Wii veya Dolphin görsel/oynanış testi henüz yapılmamıştır.
  Ekrana sığma ve oyun içi uyumluluk ayrıca sınanmalıdır.

## Yeniden üretim

Python 3, Pillow, NumPy ve Windows Georgia TTF gerekir. Kaynak
RENP8P WBFS kullanıcının diskinden WIT ile salt okunur biçimde
geçici konuma çıkarılır; özgün disk değiştirilmez.

```powershell
python -B araclar/metin_ocr.py
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

`metin_parcala.py` ilk çıkarım için yardımcıdır; mevcut CSV'nin üzerine
yazmaz ve düzenlenmiş çeviri tabloları varken yeniden çalıştırılması
gerekmez. Riivolution yamasında oyunun İngilizce dil yolu kullanılır.

HOME yerel Türkçe: 8 uyarı/14 I4 etiket/13 yeni RFNT glifi; 20 hedef14.432.636B; 17 ONE/PRS aynı. Bağımsız kaynak ve ana oyun doğrulaması HATA 0; diğer diller/üyeler, önceki oyun yaması korunur. Cihaz testi bekliyor.

### Wii güvenlik ekranları

`adv_strap_eng.one` ile `adv_strap_us_eng.one` özgün SHA256 değeri birebirdir (`d18b7f8ba21aadd3c7fb567dc150d76f2e55965fca76809194155ff2a1b4511b`). İki Sega PRS iç üyesi `STRAPA.GVR` ve `STRAPB.GVR` gerçek 1024×512 RGB565 paletli CI8 dokulardır. Ekran başına iki metin alanı Türkçeleştirildi: 4 benzersiz / 8 fiziksel metin alanı, 45.315 benzersiz / 90.630 fiziksel değişen piksel indisi. Özgün 256 renkli palet, GVR başlıkları, çizimler, logolar ve hedef dışı tüm indisler birebir korundu. İki arşiv aynı yama verisini taşır (87.544 B/arşiv, SHA256 `cedee7391c9f61dc09f49628a72d84dcb376130cc3a12b3ca9d0ac698cf92f39`). Düzenlenebilir `ceviri/strap.csv` ve yerel `araclar/strap.py`, `strap_dogrula.py` normal `yama_uret.py` ve bağımsız `dogrula.py` içine bağlanmıştır. Kaynak yalnız eski seçili WIT çıktısından okunur. Önceki 20 hedef ve XML düğümleri aynen; toplam 22 FST hedefi 14.607.724 B, tam HATA 0. İki native Türkçe önizleme incelendi; cihaz/oynanış testi yapılmadı.


### Yerel ana menü grafikleri (30.12.2026)

MAIN_MENU.TXD/MMENU_TEXT içinde 6 İngilizce CI8 RGB5A3 etiket (Macera, Savaş, Sıralama, Hazine, Galeri, Seçenekler). 10.352 değişen native piksel indeksi, özgün dekoratif çizimler/palet/başlık/diğer ONE üyeleri birebir. `ceviri/mmenu_labels.csv` düzenlenebilir, `araclar/mmenu_labels.py` ve `mmenu_labels_dogrula.py` üretim zincirine bağlı. 22 önceki çıktı aynen, 23. gerçek FST adv_main_menu_eng.one; toplam 16.314.188 B, HATA 0. Cihaz testi bekliyor.

30.12.2026: Özgün İngilizce FCO glif dizisi, arşiv özeti ve kaynak anahtarlarıyla 20 sıradan Wii sistem/kumanda/kayıt uyarısı redakte edildi (21 fiziksel kullanım). Yalnız inter_war_msg_eng.one yeniden üretildi; diğer tüm arşiv/medya ve özgün glifler korunmuştur. 23 FST hedefi 16,314,312 B; bağımsız HATA 0. Cihaz testi yapılmadı.


31.12.2026: Özgün İngilizce FCO metin/glif anahtarları esas alınarak 28 tekil menü, görev ve kilit açma ifadesi (321 fiziksel kullanım) redakte edildi. `ceviri/metin.csv` düzenlenebilir kaynak; `adv_resident_eng.one`, `adv_unlock_eng.one` ve `inter_ath_resid_eng.one` yeniden üretildi. 17 metin ONE arşivinde 7.166 kaynak kayıt, 4.875 değişen kayıt ve 3.057 tekil kaynak doğrulandı; HOME, strap, MMENU ve hedef dışı varlıklar korunur. XML'de 23 gerçek FST hedefi (toplam 16.314.540 bayt), bağımsız HATA 0. Gerçek Wii/Dolphin testi henüz yapılmadı.

31.12.2026 kalıcı native OCR girdisi: varliklar/native_index/knight_index.csv (7.166) mevcut yerel indeks SHA256 birebir saklandı. Üretim, doğrulama ve metin parçala betikleri repo-local indeksi kullanır; RENP8P_INDEX_DIR alternatif dizindir. OCR aracı yeni taslağı temp’e yazar; onaylanmış girdiyi otomatik ezmez. Tüm payload ve XML SHA256 aynı; tam HATA0.

## Düzenlenebilir native font ve grafik girdileri

- `varliklar/glifler/` 17 gerçek ONE arşivinde 34 oyun FTE font grubunun 34 **yalnız yeni eklenmiş** native I4 GVR glif sayfasının düzenlenebilir L PNG maskelerini saklar: 2.132 fiziksel yeni glif kaydı (boşluk metrik kayıtları dahil). `glif_manifest.json` kaynak ONE/FTE/özgün GVR SHA256, hedef FTE SHA, gerçek texture adı/indeksi, native 20 bayt FTE kayıtları, metin boyutu/Unicode/gid ve yeni atlas hücre ROI/maske SHA bilgilerini taşır. Tam özgün atlas veya sanat/medya kopyalanmaz. Varsayılan üretici bu maskeleri ve doğrulanmış FTE kayıtlarını kullanır; 4 bit alfa ×17 kayıpsızdır, glif dışı piksel düzenlemeleri reddedilir. Yeni karakter/boyut kapsamı eklenirse mevcut native manifest ile uyuşmazlık açık hata verir; yeni maskeler ayrı kaynak doğrulaması gerektirir. TTF, mevcut metin satırlarının düzenini hesaplamak için kullanılır, glyph rasterini tekrar çizmez.
- `varliklar/sistem/`: 13 HOME RFNT I4 glif hücresi, 14 text-only HOME TPL I4 etiket maskesi, iki byte-eş strap ONE arşivindeki 4 benzersiz (8 fiziksel) RGB565 CI8 yazı ROI'si ve 6 MMENU RGB5A3 CI8 etiket ROI'si. `sistem_manifest.json` kaynak SHA/ofset, gerçek atlas paleti, fon/ROI değişmezliği ve hedef native indeks/metrik bilgilerini saklar. HOME font üretimi doğrudan kayıtlı glif/metric girdilerini, HOME etiket/strap/MMENU üretimi native PNG maskelerini kullanır. Özgün 108 HOME glifi, dört ikon, diğer kaynak dilleri, paletler, çizimler ve ROI dışı pikseller aynıdır.
- `python -B araclar/glif_varliklari.py --check` 17 gerçek ONE/PRS metin/font arşivinin mevcut yamaya tam byte eşit üretimini; `python -B araclar/grafik_varliklari.py --check` HOME, iki strap ve MMENU ONE'ın tam byte eşit üretimini doğrular. `--export` mevcut yamadan çalışma girdilerini çıkarır, düzenlenmiş mevcut PNG'lerin üzerine yazmaz. Bellek içi düzenleme denemelerinde oyun glifi ve HOME etikette birer I4 nibble, strap ve MMENU'da birer native CI8 indeks değişti; önceki payloadlar değiştirilmedi. Tam bağımsız HATA 0: 7.166 kayıt, 4.875 değişen, 3.057 tekil, 17 oyun ONE ve toplam 23 FST hedefi. Cihaz testi bekliyor.

Çeviri tabloları: `ceviri/metin.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.
