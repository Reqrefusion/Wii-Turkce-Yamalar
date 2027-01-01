# Donkey Kong: Jungle Beat Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Donkey Kong: Jungle Beat |
| Title ID | `R49P01` |
| Bölge | PAL |
| WBFS klasörü | `DONKEY KONG JUNGLE BEAT WII [R49P01]` |
| Kaynak imaj | `E:\wbfs\DONKEY KONG JUNGLE BEAT WII [R49P01]\R49P01.wbfs` (978 MiB) |
| Veri dosyası sayısı | 669 |
| Durum | Tamamlandı — `Eu*/MessageData/Message.arc` 6 dilde `message.bmg` (269 mesaj) Türkçe; `Eu*/LayoutData/Font.arc` içindeki `messagefont28`, `messagefontsimple28` ve `menufont48` RFNT fontlarına Türkçe glifler eklendi; 12 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 546, metin (txt/xml/json/ini): 2, CSV tablo: 1, Yaz0 arşivi (.szs/.lz): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/R49P01.txt`](../raporlar/dosya-listeleri/R49P01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/R49P01.xml` ve `riivolution/R49P01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/Eu{English,French,German,Italian,Spanish,Dutch}/MessageData/Message.arc` (Yaz0 + RARC; `messageid.tbl`, `struct.tbl`, `message.bmg`).
  - `message.bmg` (`MESGbmg1`): `INF1` 269 kayıt, giriş boyutu 4, metin ofsetleri tablosu `INF1+0x10`'da (her giriş doğrudan `DAT1` yüküne göreli ofset); `DAT1` UTF-16BE, NUL sonlu; `0x001A` + uzunluk baytı biçiminde kaçışlar (tuş/simge kodları).
  - `ceviri/message_tr.csv`: 269 satır; güncel 196 satır kaynak İngilizceden farklı, 73 satır aynen korunuyor (özel adlar, simgeler, sayılar ve krediler dahil). İngilizce, Almanca ve Fransızca karşılaştırmasıyla 17 metinde doğal Türkçe/anlam düzeltmesi yapıldı. `[[n]]` kaçış yer tutucuları korundu; 222 tekil paragraf Google Translate ile çevrildi, marker uyuşmayanlar parça parça tamamlandı. Oyun terimleri (banana→muz, kingdom→krallık, crest→arma, combo→kombo, barrel→varil) ve özel adlar elden geçirildi; tümü büyük harfli kaynaklar Türkçe büyük harfe çevrildi.
  - Yerel BMG DAT1 başındaki boş dize (2 bayt) ve kaynakla aynı 32 baytlık bölüm hizalaması geri kazandırıldı; kaynak EN, ESCS, ID ve kaçış sırası üretimden önce denetlenir.
  - Aynı Türkçe BMG (İngilizce kaçış baytlarıyla) 6 dilin arşivine yazıldı; RARC 0x20 hizalı yeniden paketlendi, Yaz0 literal bloklarla üretildi.
- **Font:** `files/Eu*/LayoutData/Font.arc` (Yaz0 + RARC, 5 RFNT).
  - `messagefont28.brfnt` (IA4): eksik Türkçe harfler (dile göre 8–11 adet) `harf_ekle` ile eklendi; `ç/Ç` c/C+çengel, `ö/Ö/ü/Ü` o/O/u/U+çift nokta, `ğ/Ğ` g/G+breve, `ı/İ` noktasız i / I+nokta, `ş/Ş` s/S+çengel. Kullanılan diğer karakterler (×, ~, ©, Á, é, ñ vb.) korundu.
  - `messagefontsimple28.brfnt` (I4): eksik 6 harf (`ğ, Ğ, ı, İ, ş, Ş`) aynı yöntemle eklendi; özgün karakterleri yeniden eşlemeden yeni glif hücreleri ve CMAP bloğu eklendi.
  - `menufont48.brfnt` (IA4): boş glif yuvası yetmediğinden gerektiği kadar yeni doku sayfası eklendi (`TGLP` sheets/size, `CWDH` metrikleri, `CMAP` tarama kayıtları, `FINF` işaretçileri ve RFNT boyutu güncellendi); 12 Türkçe harfin tamamı elde.
  - `miifont28.brfnt` ve `picturefont.brfnt` (fmt 5) değiştirilmedi.
- **Yama:** `yama/riivolution/R49P01.xml` + 6 `Message.arc` + 6 `Font.arc` = **12 dosya** (XML hariç 10.191.720 bayt).
- **Doğrulama:** 6 dilde 269/269 mesaj CSV ile birebir, kaçış baytları özgünle aynı; RARC giriş sırası ve tablolar değişmedi; üç fontta 12 Türkçe harf CMAP'te; `messagefont28`/`messagefontsimple28` önceki metin karakterlerini kaybetmedi; XML 12 dosyayı listeliyor. `araclar/yama_uret.py` ile yeniden üretilebilir.
- Bağımsız tam doğrulama: `python -X utf8 -B araclar/dogrula.py` HATA 0; 269 kayıt × 6 dil, 214 kaçış × 6, BMG başlangıç boş dizesi/32 bayt hizalama/INF1 metadata, özgün RARC yan girdileri, 18 RFNT/169 yeni glif ve 12 FST hedefi. Font.arc dosyaları bu redaksiyonda değişmedi.
- **Font regresyonu:** `python -B araclar/font_dogrula.py` gerçek method-2 CMAP sayısını ve code/gid sırasını, blok zincirlerini, TGLP/CWDH yerleşimini, 18 fontta tüm özgün karakterlerin glif ve metrik eşitliğini, 169 yeni glifin piksel/metrik doğruluğunu ve diğer RARC girdilerini bağımsız doğrular. IA4 iki nibble kanalı korunur; sinema/menü benzeri bitişik i noktası ve gövde ayrılır. `python -B araclar/yama_uret.py --font-only` sadece altı Font.arc dosyasını hash/varlık denetimiyle günceller. Metin CSV, 6 Message.arc ve XML dosyalarına dokunmaz.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek 6 PAL Message.arc bankasındaki aynı byte-exact BCSV messageid.tbl ve struct.tbl üzerinden 269 özgün sayısal indeks + benzersiz ASCII native anahtarı eşler (EN, FR, DE, IT, ES, NL; JP yok). 1.614 fiziksel özgün kayıt. Hollandaca kaynak BMG özgün İngilizce kaynakla byte-byte aynıdır; ayrı gerçek FST bankası olarak belgelenir, yapay Hollandaca üretilmez. Her kaydın UTF-16BE metni, NUL dahil bayt uzunluğu, mutlak BMG offseti ve native kontrol bloklarının byte konumu/hex dizisi kayıpsız saklanır; altı özgün BMG dosyasının tamamı byte-exact geri kurulup doğrulanır. Mevcut canonical EN/TR/ESCS aynı native ID ve kaynakla kontrol edilmiştir.

`ceviri/dil_kaynaklari.json` özgün RARC/GFA olmayan Yaz0 arşiv SHA-256 değerlerini ve üç native üyenin boyut/hash değerlerini belgeler. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız 6 seçmeli gerçek Message.arc kaynak dosyasını yerel diskte okur; `--check` mevcut kaynakla salt okunur doğrulama. Mevcut canonical çeviri, 12 yama dosyası/XML, font ve medya birebir değiştirilmedi.

### Düzenlenebilir Türkçe native font glifleri (31.12.2026)

- `varliklar/font/`: 18 fiziksel RFNT, aynı kaynak font SHA-256 değerine sahip kopyalar 12 benzersiz font tanımında birleştirildi; 169 fiziksel glif, 122 benzersiz yeni Türkçe glif ve 232 düzenlenebilir P2 PGM kanal dosyası (12 I4 maske + 110 IA4 glif × iki native nibble). Orijinal atlas/medya dahil değil. `plan.json` kaynak ve ilk yama arşiv/font SHA-256, maskelerin köken hash'leri, gerçek RFNT block sayısı, GID/Unicode, hedef ROI/CWDH metrikleri, native geometri ve fiziksel dil kopyalarını içerir. Tüm özgün CMAP eşlemeleri aynen ve alias yok.
- `araclar/font_varliklari.py` maskeleri mevcut `araclar/yama_uret.py --font-only` / tam üretimde tüketir. Bağımsız RFNT denetimi gerçek/hüviyetli blok sayısı, FINF pointer'ları, bütün CMAP döngüsüz zincir ve sıfır terminali, maskeleri ve metrikleri, hedef dışı eski ve yeni atlas nibble'larını, diğer RARC üyelerini kaynakla denetler. Altı sıkıştırılmış Font.arc bellekte byte-exact yeniden üretildi, HATA 0. 12 yama hedefi, canonical/dil karşılaştırma/XML ve kaynak disk değişmedi; cihaz testi bekliyor.

### 01.01.2027 — Tam satır redaksiyonu

269/269 canonical EN/TR kayıt sırayla incelendi; kredilerde isimler korundu. FR/DE/IT/ES/NL gerçek kaynaklarıyla adaylar karşılaştırıldı. 8 ifade düzeltildi (ID 9, 10, 11, 50, 69, 72, 73, 205), 48 fiziksel kullanım. Altı Message.arc yenilendi; altı Font.arc ve XML byte-exact. Kaynak dil doğrulaması 269 x 6 = 1.614 native kayıt, native HATA 0: 196 özgünden farklı, 214 kaçış x 6, 18 RFNT, 12 FST/10.191.288 B. Cihaz/Dolphin testi yok.
