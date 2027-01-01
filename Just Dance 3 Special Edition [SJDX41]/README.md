# Just Dance 3 Special Edition Türkçe yama

| Alan | Değer |
|---|---|
| Oyun | Just Dance 3 Special Edition |
| Title ID | `SJDX41` |
| Bölge | EURO |
| WBFS klasörü | `Just Dance 3 Special Edition [SJDX41]` |
| Kaynak imaj | `E:\wbfs\Just Dance 3 Special Edition [SJDX41]\SJDX41.wbfs` (4140 MiB) |
| Veri dosyası | `DATA/files/JD3.bf` (ABE BigFile v5, 149.758.576 bayt, 2021 girdi) |
| Durum | Metin tamamlandı — `JD3.bf` içindeki 7 yerelleştirme tablosu (`5ecab2f0..f6.bin`, her biri 3157 dize) Türkçe; 1 dosyalık Riivolution yaması hazır. İki yerel LyN yazı tipine altışar Türkçe glif eklendi; 12 ilave eşleme bağımsız doğrulandı. |
| Yama boyutu | `JD3.bf` 149.758.576 → 153.598.634 bayt (~146 MiB) |

## Klasör düzeni

- `ceviri/localisation.csv`: `ID,BOLUM,EN,TR` — 3157 tag; `ID` = 32 bit hex string anahtarı, `BOLUM` = 0..8 yerelleştirme bölümü.
- `araclar/yama_uret.py`: JD3.bf ayrıştırma (ABE v5 + saf Python LZO1X), 7 tabloyu yeniden kurma, BF'yi yeniden paketleme, Riivolution XML üretme.
- `araclar/dogrula.py`: bağımsız doğrulama (BF, tablolar, CSV, XML).
- `yama/riivolution/SJDX41.xml` + `yama/riivolution/SJDX41/files/JD3.bf`.

## Çalışma notları

- **Kap (JD3.bf):** `ABE\0` + `u32 5` (v5). 0x14d8'de dosya tablosu: 12 baytlık başlık + 2021 × 200 baytlık kayıt (`ad[0x40]`, `0x10 ek`, klasör, önceki, `encap`, zaman, hash, 64 bit ofset, blok, `boyut`, ...). Veri 0x6403c'den başlar.
  - Girdi tipleri (32 baytlık motor başlığındaki 4. alan): `0` tek LZO1X akışı (+referans bölümü), `2` ham (32 bayt başlık + veri), `3` kısayol, `4` parçalı LZO1X (`0x3fffc` parça; imza `1`, parça sayısı, parça boyutları, parçalar). 7 tablo kaynakta tip 4 idi.
  - Yeni BF'de değişen 7 dosya ham (tip 2) yazıldı; diğer 2014 girdinin sıkıştırılmış/kısayol baytları aynen korundu, yalnızca ofsetleri yeniden hesaplandı (4 bayt hizalı).
- **Yerelleştirme tabloları:** BF içindeki `5ecab2f0.bin` (FR), `5ecab2f1.bin` (EN, kaynak), `5ecab2f2.bin` (EN), `5ecab2f3.bin` (DE), `5ecab2f4.bin` (IT), `5ecab2f5.bin` (ES), `5ecab2f6.bin` (EN). `fcf19953.bin` dil kimliği → tablo eşlemesini (0,1,3,5,6,7,29,30,31) tutar. `5ecab2f7.bin` yalnızca 138 kayıtlık "UPDATE/BLOCKED" yedek tablosudur; dokunulmadı. `5ecab2f8.bin` BF'de yok.
  - Dosya biçimi: 9 bölüm; her bölüm `[başlık][n × 28 bayt kayıt: tag u32, havuz birimi cinsinden ofset u32, 20 sıfır][u32 havuz birimi][UTF-16LE havuz, \0 sonlu]`. Kayıtlardaki tag tüm dillerde aynı; `0xe0802094` kaydı `0xffffffff` (boş) ofset taşır.
  - Bölüm başlığı boyut alanları: 6 alanlı bölüm 0 için `[0]=dosya_boyu-4`, `[2]=bölüm_boyu-12`, `[3]=bölüm_boyu+0x138`; 5 alanlı bölümler için `[1]=bölüm_boyu-8`, `[2]=[1]+8*n-4`; 7 alanlı bölüm 3 için `[3]=bölüm_boyu-0x10`, `[4]=[3]+3236`. Yeni havuz uzunluğuna göre yeniden hesaplandı.
  - `ceviri/localisation.csv`: İngilizce kaynak `5ecab2f1.bin` (3157 tag). Çevrilen 1054 satır; bölüm 1 (118 şarkı adı), bölüm 2 (110 sanatçı), bölüm 7 (36 tek karakter) ve kredilerdeki isim/şarkı/şirket satırları bilinçli olarak korundu. Biçimlendirme belirteçleri (`*`, `//`, `/S0.4/`, `/Cxxxxxx/`, `/f5/`, `%i%%`, `[VAR#1]`, `#NOE#NOAaA`/`bB` önekleri, `√ ≈ ◊ π ‡ ‰ ¤ ° ©`) korundu; NBSP normal boşluğa çevrildi. Google Translate toplu çevirisi + 307 elle düzeltme (menü fiilleri, gün kısaltmaları, marka adları, başarımlar).
- **İlk sürümdeki font incelemesi (tarihsel):** Oyunun LyN metin oluşturucusunun fontu BF içinde tek bir adlandırılmış kaynak olarak bulunamadı; `WiiBitmapFontType1.brfnt` ve `WiiFontEU.brfnt` (189 kod, yalnız ASCII + Latin-1) oyunun menü fontuyla eşleştirilemedi. Kaynak metinlerde bulunan özel simge kodları (`U+221A √`, `U+2248 ≈`, `U+25CA ◊`, `U+03C0 π`, `U+2030 ‰`, `U+2021 ‡`) oyunun kendi özel fontunda karşılık buluyor; bu fontun Türkçe `ğ Ğ ı İ ş Ş` gliflerini içerip içermediği **doğrulanamadı** ve font dosyası değiştirilmedi. Bu nedenle Almanca/Fransızca'daki gibi yeni glif eklenmesi gerekebilir; emülatör/cihaz testi yapılmadı.
- **Doğrulama:** `araclar/dogrula.py` — BF 2021 girdi (7 değişen, 2014 bayt bayt aynı), 7 tablo × 9 bölüm × 3157 dize CSV ile birebir, bölüm boyut formülleri ve havuz ofsetleri tutarlı, belirteç imzası farkı 0, XML tek dosya; **HATA 0**.
- Cihaz/Dolphin üzerinde test edilmedi.

Wii güvenlik ekranları: 4 yerel RGB5A3 ekran (16:9/4:3,MotionPlus),8 metin alanı,79.000 kaynak söz. 5 FST, yeni 4 grafik HATA 0. Bu güvenlik ekranı aşamasında önceki JD3.bf SHA256 birebir korunmuştu; daha sonra aşağıdaki font-only eklemesi yapıldı. Artwork, kontrol ikonları, diğer diller ve müzik/ses değişmedi.

## Yerel LyN font desteği (29.12.2026)

- İki gerçek C0DE v4 yazı tipi (`c5803f05`, `c5803f15`) ve üç CMPR doku atlası kaynak hash ile doğrulandı. İki 200 gliflik haritaya `ĞğİıŞş` eklendi (206+206), önceki 400 eşleme, fiziksel glif genişliği ve metrikleri aynen korunur; 22 karakterli sayısal font, diğer 531 kaynak ve sekiz doku birebir. Yatay atlas büyütme 256→512, eski CMPR sütunları yeniden sıkıştırılmadan aktarılır; X UV/yan ofsetleri yarı, font genişlik çarpanı iki katına çıkarılır, Y değişmez. Yeni glifler özgün Latin donörlerinden üretilir. Kaynak DOL SHA256 `e67f29eb2bdfd4d443c05cfa7abc47ff762163c3c9c0aa222f864dcf1d03656a`; C0DE v4 okuyucu VA 0x802C1528–0x802C19EC (u16 glif/eşleme sayıları, 34 bayt glif kayıtları), malzeme genişlik/yükseklik aktarımı VA 0x802C9898–0x802C98B0, üç yatay metrik çarpım yolu VA 0x802CB47C–0x802CB4F4, 0x802CB6E4–0x802CB758 ve 0x802CC208–0x802CC27C. İlgili yerel malzeme kayıtlarının boyut ve bağlantı verileri birebir; DOL değişmez. 12 Türkçe eşleme / 18 atlas katmanı glifi bağımsız doğrulandı.
- Sadece iki font kaynağı `fff19953.bin`, `fef19953.bin` BF sonuna eklenir; önceki 150.697.652 baytlık yama arşivi iki özgün kayıt yerine konularak SHA256 ile birebir yeniden elde edilir. Diğer 2019 BF kayıtları ve müzik/ses/medya baytları aynen; dört güvenlik TPL hash'i aynen. Çıktı 152.041.218 bayt. Cihaz/Dolphin çalıştırma testi henüz yapılmadı; gerçek metin oluşturucusu geometri ve glif haritası statik olarak doğrulandı.
- Tam kaynak varsa `python araclar/yama_uret.py`; önceki doğrulanmış BF ile büyük kaynak tekrar çıkarılmadan `python araclar/yama_uret.py --font-only`; `python araclar/dogrula.py --font-only` önceki BF hash, 7 yerelleştirme tablosu, 5 Riivolution hedefi, font kaynakları ve dört güvenlik grafiğini denetler. Bu mod yeni CSV değişikliğinin yeniden üretilmesi yerine geçmez; CSV değişiklikleri için tam kaynaktan üretim gerekir.

## Arayüz redaksiyonu (29.12.2026)

- 3157 kaynak tag denetlendi; 1054 eski çeviri, 2103 değişmemiş EN=TR kayıt (989 boş, 1114 dolu). Bölüm 1/2 şarkı adları ve sanatçılar, bölüm 7 tuş/simge tablosu, bölüm 8 kredi/lisans kayıtları ve kaynak boşlukları değiştirilmedi. Şarkı sözleri, şarkı verileri ve ses/müzik kaynakları kapsam dışıdır.
- 98 kaynak kontrollü arayüz düzeltmesi (7+58+6+21+6; bölümler 0/3/4/5/6), tüm yedi tabloda 686 fiziksel kayıt. Üç yeni çeviri, 89 mevcut çeviri düzeltmesi ve altı yanlış çevrilmiş değişmez harf/marka dizisinin özgün biçimine döndürülmesi. Örnek: hafta günleri, sıra sayısı ekleri, puan, klavye harfleri, oyun modları, eğitim metinleri. Son etkin sözlükte 1051 kaynak-farklı tag.
- `ceviri/ui_redaksiyon.csv` önceki TR değer ve EN SHA256 korumalı ayrı katmandır; özgün `localisation.csv` dosyası değişmez. `araclar/ui_baseline.json` önceki BF SHA256 ve yedi özgün tablo kaydını saklar. `python araclar/yama_uret.py --ui-only` mevcut doğrulanmış fontlu BF üzerinden tekrar üretir; daha önce üretilmişse bit-birebir yeniden üretip hash karşılaştırır. `python araclar/dogrula.py` yedi tablonun her birindeki 3157 kaydı, biçim belirteçleri, kaynak önceliği, önceki fontlu BF'nin birebir geri kazanımı ve 2014 diğer BF kaydını, fontları ve dört güvenlik grafiğini doğrular.
- Yeni BF 153.598.634 bayt, SHA256 `e70c007aea2aef3e8a6816f9af330c8770de00a3f4494914ab0120db02829f04`; toplam 5 FST hedefi 156.471.210 bayt. Önceki fontlu BF (152.041.218 bayt) hash `e79ba9ff5eda8f72aa0a8b0f94abc0b3b6f6d43872ef51d9d6d29ff8c5bc9355` eksiksiz geri kazanılır. Önceki font ve ses/medya verileri aynen. Statik doğrulama HATA 0; cihaz/Dolphin testi yapılmadı.

## HOME ve bağımsız Wii fontları

Yerel `kaynak2/DATA/files` içindeki İngilizce `HomeButton2` arşivi ve iki mesaj tablosu Best Of sürümüyle kaynak SHA-256 düzeyinde aynıdır. 14 native I4 menü etiketi ve toplam 8 fiziksel İngilizce istem Türkçeleştirildi; UTF-16BE/LE BOM, özgün satır sonları, ①/② göstergeleri, İngilizce dışındaki alanlar, U8 denetim/oyuncu ikonları ve diğer tüm üyeler aynen. HOME RFNT içine 4 gerekli Türkçe glif eklendi, mevcut eşlemeler/metrikler ve özgün glifler korundu.

`WiiFontEU.brfnt` 189→195 eşleme; ek atlas sayfası, 6 Türkçe glif, eski 7 atlas sayfası aynen. `WiiBitmapFontType1.brfnt` 7361→7367 eşleme; dev atlasın 69 sayfası büyütülmeden kullanılmayan 6 hücre kullanıldı. Tüm 7361 eski glif pikselleri ve metrikler, yeni hücreler dışındaki I4 nibble verisi byte-byte doğrulandı. İki ayrı Wii fontu artık tüm 12 Türkçe harfi kapsıyor; LyN motor fontu öncekiyle aynı.

Düzenlenebilir `ceviri/home.csv`, `home_grafik.csv`; `python -X utf8 -B araclar/yama_uret.py --home-only` ile önceki BF ve dört güvenlik grafiğine dokunmadan yeniden üretim, `python -X utf8 -B araclar/dogrula.py --font-only` ile tüm mevcut kapsam ve yeni HOME/font bağımsız denetimi. Tam kaynak üretimine de entegre. **10 FST hedefi / 161.614.818 bayt**; 5 yeni hedef 5.143.608 bayt. Önceki 5 yama dosyası, BF SHA `e70c007aea2aef3e8a6816f9af330c8770de00a3f4494914ab0120db02829f04`, mevcut arayüz metinleri, şarkılar, koreografi, ses/müzik/video birebir değişmedi. HATA 0, gerçek cihaz/Dolphin testi bekliyor.

30.12.2026: Gerçek özgün 149.758.576 B BF içindeki İngilizce/Almanca/Fransızca eş anahtarlı menü, profil ve sistem uyarıları karşılaştırıldı. 13 yeni UI redaksiyonu, 91 fiziksel karşılık. Ayrıca önceki ilk çeviride yanlışlıkla Türkçeleştirilmiş 284 özgün kredi kaydı (bölüm 8) kaynak CSV EN değerlerine birebir geri döndürüldü; 1988 fiziksel kaynak restorasyonu. 1/2/7/8 bölümlerindeki 2264 korunan kayıt ×7 tablo özgün kaynağın SHA256 özetiyle doğrulanmıştır (boş native işaretçi dahil). Yeni şarkı adı, söz, sanatçı, koreografi veya müzik/medya üretilmemiş/değiştirilmemiştir; 2014 diğer BF kaydı öncekiyle byte-exact. Yeni BF 153,590,010 B SHA256 `7bca47d9da7198257d726e228cc447ecf69cd1e8a24afb25271c52cd75108caa`. 10 FST hedefi 161,606,194 B. Cihaz testi yapılmadı.

31.12.2026: 3 kaynak dil tablosu hash ile doğrulandı. Menü, puan/hedef, indirme durumu, sıralama ve yasal sistem uyarılarında 23 yeni doğal Türkçe redaksiyon (161 fiziksel kayıt). 1/2/7/8 bölümleri ve tüm diğer BF girdileri birebir korundu; şarkı/sanatçı/kredi/söz/koreografi/ses/müzik/video değişmedi. `ceviri/ui_redaksiyon.csv`, `yama/riivolution/SJDX41/files/JD3.bf` güncellendi. Yeni BF 153,589,870 B SHA256 `b08a2521c9f538f8918edb0185c17e49991a6a94c01d143f62119d43fd6ec6fd`, 10 FST hedefi 161,606,054 B. Statik HATA 0; cihaz/Dolphin testi yapılmadı.

## Özgün native dil karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv özgün BF içindeki yedi ana dil tablosunun 3.157 benzersiz u32 tag kaydını ve gerçek bölümünü karşılaştırır. fcf19953.bin gerçek native eşlemesi: FR ID0, EN ID1, EN ID3, DE ID5, IT ID6, ES ID7, EN ID29. İngilizce üç kaynak varyantı ayrı tutulur; doğrulanmamış bölgesel isim verilmez. Özgün sıradan UI sözcükleri dil kanıtı olarak kayıtlıdır. İki yardımcı gerçek tablo 5ecab2f7.bin (ID30) ve 5ecab2f8.bin (ID31) ayrı kaydedilir: her biri 138 tag, sırasıyla 137 ve 11 dolu metin. Her ikisi de mevcut doğrulanmış BF içinde gerçekte vardır ve yerel özgün çıkarılmış byte dizileriyle birebir aynıdır (eski nottaki f8 yok ifadesi bu nedenle düzeltilmiştir). Yardımcı ID30/31 ayrı dil olarak varsayılmaz, yamaya yeni kapsam eklenmez.

ceviri/dil_karsilastirma_fiziksel.csv 22.375 fiziksel kaydın native tag/bölüm/record ve string byte ofseti, raw 28 byte kayıt, NUL-sonlu UTF-16LE ham veri, native 0xFFFFFFFF boş işaretçisi ve kontrol belirteci byte konum/hexini korur; mevcut yama değeri ayrı sütundur. ceviri/dil_kaynaklari.json özgün kaynak SHA-256, gerçek dil haritası, bölüm başlıkları/UTF-16 havuz uzunlukları ve referanssız havuz aralıklarını belgeler. Yerel özgün yedi kaynak tablonun SHA-256 değerleri önceden doğrulanan protected_source.json ile birebir; iki yardımcı kaynak ve dil haritası mevcut doğrulanmış BF içinden yalnız ilgili metin girdileri okunarak eşlenir. Saved ham fiziksel kayıt ve metadata ile dokuz tablo ve gerçek dil haritası tamamen byte-byte yeniden kurulur. Büyük BF veya ses/müzik/video verisi yeniden çıkarılmaz.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur. 10 yama, XML ve canonical CSV katmanları SHA256 birebir. Şarkı/sanatçı/kredi kaynak metadata, font, koreografi ve medya değişmedi.

## 31.12.2026 Native glif ve yazı bölgesi düzenleme girdileri

`varliklar/native/` 56 gerçek hedef girdisi içerir: iki LyN fontuna ait üç CMPR katmanında 18 özgün üretim öncesi RGB glif maskesi, HOME ve iki ayrı Wii RFNT için 16 yeni I4 glif hücresi, 14 HOME I4 etiket değişiklik bölgesi, 8 RGB5A3 güvenlik ekranı yazı bölgesi. Plan kaynak SHA-256, font/gid/donor, native UV ve ilerleme/metrikler, atlas yönü ve gerçek ROI koordinatlarını korur. RGB5A3 PNG kanalları doğrudan 0–31 native renk değerleri; I4 PNG örnekleri 0–15. Orijinal tam atlas veya medya saklanmaz. Var olan LyN CMPR sütunları byte-byte korunur; yalnız yeni maskeler sıkıştırılır.

Varsayılan üreticiler kayıtlı maskeleri kullanır. `python -B araclar/native_varliklar.py --check`: eski fontlu ve UI redaksiyonlu BF'nin SHA-korumalı kaynak snapshot'ından tam yeniden üretimi, tüm diğer 9 fiziksel yama, üç RFNT'nin fiziksel blok sayısı ve FINF bağlantılı CMAP zinciri, kaynak donor glif ve native metrikler doğrulanır. 10 FST / 161.606.054 B birebir; şarkılar, sanatçılar, şarkı sözleri, ses/müzik/video veya koreografi değiştirilmez. Cihaz testi yapılmadı. `--export` açıkça var olan yamadan girişleri yeniden çıkarır (önceki kullanıcı maskesi düzenlemelerini üzerine yazabilir).
