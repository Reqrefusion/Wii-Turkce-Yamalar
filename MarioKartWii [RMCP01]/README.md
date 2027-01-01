# Mario Kart Channel Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Mario Kart Channel |
| Title ID | `RMCP01` |
| Bölge | PAL |
| WBFS klasörü | `MarioKartWii [RMCP01]` |
| Kaynak imaj | `E:\wbfs\MarioKartWii [RMCP01]\RMCP01.wbfs` (2852 MiB) |
| Veri dosyası sayısı | 2062 |
| Durum | Tamamlandı — `Scene/UI/*_[EFGIS].szs` arşivlerindeki 5 BMG (Common/Menu/Race/StaffRoll/Number; 1230 benzersiz metin) Türkçe; `Font.szs` içindeki `kart_kanji_font.brfnt` fontuna 6 Türkçe glif eklendi; 51 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | Yaz0 arşivi (.szs/.lz): 1798, BRRES kaynağı: 17, U8 arşivi (.arc): 7, metin (txt/xml/json/ini): 3, CSV tablo: 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RMCP01.txt`](../raporlar/dosya-listeleri/RMCP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RMCP01.xml` ve `riivolution/RMCP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/Scene/UI/*_[EFGIS].szs` (Yaz0 + U8; 50 arşiv: Award, Channel, Event, Globe, MenuMulti, MenuOther, MenuSingle, Present, Race, Title × 5 dil) içindeki `Common.bmg`, `Menu.bmg`, `Race.bmg`, `StaffRoll.bmg`, `Number.bmg`.
  - MKWii BMG (`MESGbmg1`): `INF1` 16 bayt başlık + 8 baytlık girişler (u32 metin ofseti + u32 öznitelik; öznitelikler korundu), `DAT1` UTF-16BE dizeler (NUL sonlu; `0x001A`/`0x0802` gibi 16-bit kontrol birimleri `⟦HEX⟧` token'ı olarak korundu), `MID1` mesaj kimlik tablosu değiştirilmeden eklendi. `INF1` boyutu/sayısı sabit; yalnız ofsetler ve `DAT1` yeniden kuruldu, dosya boyu güncellendi.
  - `ceviri/messages.csv`: 1230 benzersiz kaynak metin (1021 değişen; 209 korunan). Metinler çevrildi; token'lar `qxzNzxq` ile korundu, `⟦HEX⟧` gösterimi geri yazıldı. Çok satırlılar özgün genişliğe sarıldı; tamamı büyük harfli olanlara Türkçe büyük harf uygulandı. İngilizce `_E.szs` BMG'leri şablon alındı; aynı Türkçe BMG tüm dillerin arşivlerine yazıldı.
  - U8 arşivleri: düğüm tablosu/string tablosu korunarak dosya verileri 0x20 hizalı yeniden paketlendi, düğüm data_offset/size değerleri güncellendi; Yaz0 literal bloklarla üretildi.
- **Font:** `files/Scene/UI/Font.szs` (Yaz0 + U8) içindeki 6 RFNT'den `kart_kanji_font.brfnt` (RFNT fmt 2 IA4, cmap 851): `ç, Ç, ö, Ö, ü, Ü` zaten vardı; eksik `ğ, Ğ, ı, İ, ş, Ş` `brfnt_tr.font_isle` ile eklendi (boyut değişmedi). `tt_kart_font_rodan_ntlg_pro_b.brfnt` (cmap 31, özel başlık/logo alt kümesi) ve fmt 5 fontlar (`indicator_font`, `mario_font_number_blue/red`, `tt_kart_extension_font`) değiştirilmedi.
- **Yama:** `yama/riivolution/RMCP01.xml` + 50 UI `.szs` + `Font.szs` = **51 dosya** (~23,33 MB).
- **Doğrulama:** 50 arşivde 120 BMG kopyası / 83035 mesaj CSV ile birebir, token'lar ve MID1 korunmuş, BMG olmayan dosyalar özgünle aynı; `Font.szs` içinde hedef dışı dosyalar aynı, `kart_kanji_font` 12 Türkçe harfi ve çeviride geçen tüm karakterleri kapsıyor; XML 51 dosyayı listeliyor, 0 hata. `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Test edilmedi** (Dolphin/gerçek cihaz).

30.12.2026: Üreticiden bağımsız `araclar/dogrula.py` eklendi. Native uzunluklu BMG kontrol komutları, MID1, INF1 öznitelikleri, 50 Yaz0/U8 arşivi, 120 BMG kopyasında 83.035 fiziksel kayıt, diğer arşiv üyeleri ve 12 Türkçe glif, 51 gerçek FST hedefi doğrulandı. 1.230 benzersiz CSV, HATA 0. Yama çıktısı değişmedi.

31.12.2026: `ceviri/dil_karsilastirma.csv` ayrı düzenlenebilir kaynak dili tablosu: 1.900 native ARC/BMG/index/MID1 kimliği, EN/FR/DE/IT/ES 9.500 kaynak hücresi ve eşlenen TR değeri. `SOURCE_STATE` N (yok), E (özgün boş), T (metin) durumlarını dil sırasıyla saklar. Native kontrol ve satır sonu `⟦HEX⟧` gösterimiyle kayıpsız dönüşür. `python araclar/dil_karsilastirma.py --write` özgün WBFS kaynaklarından yeniden üretir; parametresiz çalıştırma bağımsız kaynağa göre doğrular. Kanonik `messages.csv` ve yama değiştirilmedi. HATA 0.

## Kalıcı font çalışma girdileri (31.12.2026)

`varliklar/kart_kanji_font/` altında yalnız sonradan eklenen altı Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) 42×51 piksel LA (luminance/alpha) PNG biçiminde saklanır; özgün büyük font atlası kopyalanmadı. `glyph_plan.json` özgün ve ortak algoritmayla birebir üretilen başlangıç fontunun SHA-256 kimliğini, gerçek IA4 atlas geometrisini, 6 glif kimliğini/yerleşimini, kaynak yuva CMAP ve metrik/piksel hashlerini, yeni CMAP değişikliklerini, yeni metrikleri ve düzenlenmeyen tüm native font baytlarının maskeli SHA-256 değerini içerir. 7 dosya, toplam 7.153 bayt.

`araclar/font_assets.py` yalnız özgün `kart_kanji_font.brfnt` ile normal `brfnt_tr.font_isle` algoritmasının sabit native yapısını doğrulayıp yerel PNG maskelerini gerçek IA4 hücrelerine uygular. PNG dosyaları düzenlenebilir; LA modunu ve 42×51 boyutu koruyun. Üst native nibble alfa, alt nibble parlaklık; 8-bit PNG düzeyleri en yakın 4-bit düzeye kuantize edilir. CMAP ve metrik alanları korunur. `araclar/font_assets_dogrula.py` bağımsız raw IA4 adresleriyle altı glif pikselini PNG ile, diğer tüm font baytlarını maskeli kaynak-bazlı SHA ile denetler. Başlangıç çıktısı ortak algoritmanın önceki yamayla birebir eşleşmesinden üretildi. Normal `yama_uret.py` veya `--font-only` yerel maskeleri kullanır. `font_assets.py --bootstrap` yalnız ilk kaynak doğrulanmış çıkarım içindir; mevcut düzenlenebilir maskeleri üzerine yazmaz.

Tam yeniden üretimde 51 FST / 24.389.412 bayt, XML ve 51 dosyanın tamamı önceki Git HEAD ile byte-byte aynı; `messages.csv` ve `dil_karsilastirma.csv` de birebir. 1.230 tekil, 120 BMG ve 83.035 fiziksel kayıt, 12 Türkçe glif, altı editable maske ve tüm diğer native font baytları bağımsız **HATA 0**. Cihaz testi yapılmadı.

31.12.2026 redaksiyon: 25 benzersiz Türkçe ifade (26 hizalı native kayıt, 1220 fiziksel mesaj, 60 BMG/50 arşiv) İngilizce, Fransızca, Almanca, İtalyanca ve İspanyolca kaynaklarıyla karşılaştırılarak düzeltildi. Kaynak hücreler, kontrol kodları ve mevcut satır sonları korundu. Manevra, isabet sayıları, oda açma ve belirleyici tur ifadeleri netleştirildi. Kanonik CSV ve karşılaştırma TR sütunu eşleşiyor; 1.900 kaynak kimliği/9.500 dil hücresi ve 51 FST ayrı doğrulayıcılarla HATA 0. Font.szs ve XML bayt-bayt değişmedi. Cihaz testi yapılmadı.

## 01.01.2027 ikinci dil redaksiyonu — kanonik tablonun tamamı

`ceviri/messages.csv` 1–1.230 tüm benzersiz İngilizce/Türkçe satırları (ilk yarış süresi bildirimi ile son Drift açıklaması dahil) tek tek gözden geçirildi. Karar gerektiren satırların doğal BMG dizgileri `decode_csv` ile aynı native ARC/BMG/MID1 kimliğinde eşlenip FR/DE/IT/ES karşılıklarıyla karşılaştırıldı; kaynak İngilizce, özel adlar ve aynı bırakılan telif dışı krediler/rol bilgileri korundu. Bir önceki 31.12 tarihli 25 redaksiyon anahtarı aynen kaldı.

38 benzersiz yeni kaynak düzeltmesi / 39 native kimlik / 1.575 fiziksel mesaj (Common 50, Menu 1.450, Race 60, StaffRoll 15; 115 BMG kopyası, 50 UI arşivi). Örnek: sınıf ve CPU zorluk açıklamaları, yerelleştirme/seslendirme kredileri, yarış sonucu Rank → Derece (FR Classe, IT Voto), hayalet verileri ve arkadaş rekorları, ödül-podyum ifadeleri, Wii menüsü bildirimleri ile dört çok maddeli yardım/abonelik/kullanıcı tercihi metninde birleştirilmiş madde işaretlerinin gerçek satırlarına ayrılması, son Drift kontrol rehberinin okunur başlık ve açıklamalara bölünmesi. Sıralı token/yer tutucu dizileri ve önceki TR satır sonu sayıları değişmedi. Kaynak EN alanları ile karşılaştırma tablosundaki tüm TR dışı kaynak kimlikleri/9.500 dil hücresi birebir; 39 TR hücresi yenilendi.

`yama_uret.py` ve bağımsız `dogrula.py`, ardından `dil_karsilastirma.py --write` ve salt okunur denetim: HATA 0. 1.230 benzersiz, 120 BMG kopyasında 83.035 fiziksel kayıt, 51 FST / 24.395.352 B, 1.900 hizalı kaynak kimliği/9.500 dil hücresi. Font.szs, altı düzenlenebilir IA4 glif maskesi, 12/12 Türkçe glif ile XML içeriği HEAD ile byte-exact; diğer arşiv üyeleri ve BMG MID1/INF1 öznitelikleri bağımsız doğrulandı. Yeni disk kaynağı çıkarılmadı. Cihaz/Dolphin testi yapılmadı.
