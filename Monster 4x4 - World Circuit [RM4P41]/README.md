# Monster 4x4: World Circuit Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Monster 4x4: World Circuit |
| Title ID | `RM4P41` |
| Bölge | PAL |
| WBFS klasörü | `Monster 4x4 - World Circuit [RM4P41]` |
| Kaynak imaj | `E:\wbfs\Monster 4x4 - World Circuit [RM4P41]\RM4P41.wbfs` (1192 MiB) |
| Durum | Tamamlandı — 16 sözlük dosyası (1513 benzersiz dolu kaynak metni) Türkçeleştirildi; font2.raw atlasına CP1252 yedek glifleriyle Türkçe harfler eklendi; Riivolution yaması hazır. |
<!-- OTOMATİK:SON -->

## Durum

- `files/data/others/dict/*/` altındaki 16 sözlük dosyası (`menu.txt`, `fore.txt`, `MCDic*.txt`) çevrildi.
- `font2.raw` 256×256 gri atlas, 16 sütun × 8 satır (kod = `0x20 + index`); CP1252 yedek yuvaları:
  `ğ→ƒ`, `Ğ→ˆ`, `ı→Š`, `İ→‹`, `ş→Œ`, `Ş→Ž`.
- `font3.raw` büyük logo/başlık fontu olduğu için dokunulmadı.
- **Riivolution yaması:** `yama/riivolution/RM4P41.xml` + 16 sözlük + `font2.raw` = **17 dosya, ~0,11 MB**.
- **Doğrulama:** 2727 sözlük satırı, 1793 yedek Türkçe glif; font hücrelerinde glifler doğrulandı; XML'de 17 dosya eksiksiz.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Çevrim dışı kaynaklı yeniden üretim

`ceviri/sozluk.csv` içindeki 2.727 fiziksel satır 16 özgün sözlüğün dosya adı, satır sıra numarası, yerel ID, kaynak metin (SRC) ve düzenlenebilir Türkçe TR alanı ile eşlenir. `ceviri/kaynaklar.csv` dosya başına özgün SHA-256, bayt ve satır sayısı içerir. Önceki yamada kullanılan altı CP1252 yedek kod TR alanında gerçek Türkçe harfler olarak saklanır: ğ/Ğ/ı/İ/ş/Ş ↔ ƒ/ˆ/Š/‹/Œ/Ž. Boş, kontrol ve ID'siz satırlar korunur; çıktı CRLF native kodlamadadır. Yeni `araclar/yama_uret.py` internet, Google Translate veya eski önbelleğe bağımlı değildir ve klasörleri silmez. İlk aktarımda önceki 17 yama dosyası (16 sözlük ve 65.536 B font) **bayt düzeyinde aynıdır**; 117.678 B, 1.721 değişen fiziksel metin, 1.793 yedek glif kullanımı, altı font hücresinde 926 piksel değişimi. Bağımsız `araclar/dogrula.py` kaynak SHA, satır/ID, CP1252/CRLF, yedek gliflerin çizimi ve özgün diğer font pikselleri, gerçek FST yolları ve XML dosyalarını denetler. Başlangıçtaki eski Fransızca menü 257. satırında + işareti kaybı tespit edildi; ayrı redaksiyon kapsamına not edildi. Diğer eski çeviri hataları da ayrı CSV değişikliğinde düzeltilecektir.

Kaynak diskten yalnız gerekli dosyalar çıkarılır; E: sürücüsüne yazılmaz:
```powershell
$src = "$env:LOCALAPPDATA\Temp\opencode\wii\RM4P41\kaynak"
& "..\araclar\wit\wit.exe" extract 'E:\wbfs\Monster 4x4 - World Circuit [RM4P41]\RM4P41.wbfs' --dest $src --overwrite --psel DATA --files '+*others/dict/*' --files '+*font2.raw'
& "..\araclar\wit\wit.exe" extract 'E:\wbfs\Monster 4x4 - World Circuit [RM4P41]\RM4P41.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\RM4P41\audit_fst" --overwrite --psel DATA --files '+*fst.bin'
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

HATA 0 yapısal; gerçek Wii/Dolphin testi yapılmadı.

## Kaynak karşılaştırmalı Türkçe redaksiyon

16 sözlüğün bütün 2.727 fiziksel satırı; 2.169 dolu kullanıcı metni (1.513 benzersiz kaynak) ve 558 boş/ID'siz/biçim satırı incelendi. İngilizce 0/0A kaynakları tek tek düzeltildi; İspanyolca, Fransızca, Almanca ve İtalyanca metinler anlam/ID ve çok satırlı uyarı bölümleri karşılaştırılarak düzenlendi. Aynı anlamlı kayıtlar tutarlı Türkçe terimlere getirildi; Almanca boş alanlar, kaynak dilde farklı anlam ve farklı satır bölünüşü olan bellek/yardım uyarıları ayrı korunarak çevrildi. 1.714 fiziksel TR satırı önceki yamadan farklı olarak redakte edildi (1.312 benzersiz kaynak); güncel 2.045 metin kaynak dilden farklı, 124 dolu kaynak metin marka/isim/işaret/teknik terim olarak aynıdır. 421 benzersiz Türkçe çıktı. Örnekler: En iyi izleme süresi→En iyi pist süresi, Dublörler→Akrobasi, HEDEFLER %d→GOL %d, Hacim→Ses Düzeyi, Canavar Püresi→Monster Mash. Fransızca menü ID 257'de kaybolan + işareti geri getirildi. %d, +, *, ×, Ø, <- ve diğer denetim işaretleri bütün kaynaklarla doğrulanır; legacy istisnası artık yoktur.

Güncel doğrulama: **HATA 0**, 2.727 satır / 16 sözlük / 2.297 Türkçe yedek kod kullanımı, 17 FST hedefi **115.572 B**. Özgün font ve XML önceki yamayla birebir; altı yedek font hücresinin dışında tek piksel değişmedi. Ses, müzik, video, şarkı içeriği ve diğer kaynaklar değiştirilmedi; gerçek Wii/Dolphin testi yapılmadı.

## Özgün dil karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv gerçek kaynak yollarındaki menu, fore ve MCDic sözlüklerini dosya ailesi ve özgün sayısal ID ile eşler; 0 EN, 0A ayrı EN kaynak varyantı (bölge varsayılmadı), 1 ES, 2 FR, 3 DE, 4 IT. Gerçek sıradan menü metinleri dil eşlemesini kanıtlar. 0A yalnız menu bankasına sahiptir; eksik banka ve mevcut bankada eksik sayısal ID ayrı kaydedilir. ID olmayan özgün literal/boş/kontrol satırları yapay eşlemeye sokulmaz; fiziksel tabloda ayrı kalır. EN boş/eksik ve diğer dilde dolu kayıtlar açıkça işaretlenir. ceviri/dil_karsilastirma_fiziksel.csv 2.727 özgün fiziksel satırı gerçek dosya/indis/ID, CP1252 raw satır hex ve byte ofseti, CRLF/son satır biçimi, denetim işareti byte konumu ve mevcut TR çıktısıyla korur. ceviri/dil_kaynaklari.json FST, özgün dosya ve mevcut yama SHA-256 değerlerini belgeler. Saved ham fiziksel satırların tamamı yeniden birleştirilerek 16 özgün dosyanın byte-byte eşitliği doğrulanır.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur denetim. 17 yama, XML, canonical sozluk.csv ve kaynaklar.csv SHA256 birebir. Font, ses, müzik, video ve diğer kaynaklar değiştirilmedi.

## 31.12.2026: Düzenlenebilir native font girdileri

`varliklar/font_native/font2_tr.png` yalnız 6 gerçek Türkçe yedek glif hücresini 96×32 gri şerit olarak saklar. `plan.json` kaynak 256×256 L8 atlas SHA, ham CP1252 slot/kod noktası, sabit 16×32 native metrik, satır stride/ofset, kaynak/önceki hedef hücre SHA ve ROI koordinatlarını korur. Varsayılan `font_patch` artık çalışma şeridini kullanır; bağımsız doğrulayıcı gerçek native atlas hücreleri ve altı hücre dışındaki bütün kaynak pikselleri denetler. `python -B araclar/font_work.py --check` önceki Arial sentezinin 65.536 baytlık font çıktısını byte-exact yeniden üretir. Düzenleme sonrası normal üretim/doğrulama kullanılır. Orijinal atlas veya font3.raw kopyalanmaz/değiştirilmez; 17 yama/XML, kanonik CSV ve kaynak dil arşivi değişmedi. Wii/Dolphin testi yoktur.
