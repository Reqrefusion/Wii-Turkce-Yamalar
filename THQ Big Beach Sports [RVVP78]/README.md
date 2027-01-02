# Big Beach Sports Türkçe yama

- **Metin:** `files/locale/<dil>/stringtable/stringTable.asset` (513 `(offset, id)` girişi + UTF-8 NUL sonlu havuz + ekstra dize + 514×8 kuyruk tablosu + 32 bayt "StringTable" footer'ı).
  - 513 tablo dizesi + ekstra "Goals" dizesi = 514/514 çevrildi; aynı ofseti paylaşan kayıtlar korundu, kolon/dize ofsetleri ve `0x14`/`0x24` boy alanları yeniden hesaplandı.
  - Oyunun sistem diline göre seçtiği 9 locale klasörünün tamamına (`de, en, en-us, es, es-us, fr, fr-us, it, nl`) aynı Türkçe dosya yazıldı.
- **Fontlar:** `files/locale/<dil>/fontimages/fontimages.asset` (944.393 bayt, sabit boy):
  - 7 font atlası 256×256, 16-bit big-endian gri, 4×4 GX swizzle (blok sırası: font3, font2, font1, font4, font7, font6, font5).
  - Her fontun 128 × `(kod noktası, kod noktası, kayıt indeksi)` tablosu vardır; ASCII 32–126 doğrudan `kod-32` kaydına, 32 özel kod ise `0..31` arası üçlülere bakar.
  - Çeviride kullanılmayan 12 ASCII kaydı (`# $ & * < > @ [ \ ] ^ _`) Türkçe gliflerle değiştirildi: `Ç ç Ö ö Ü ü Ğ ğ İ ı Ş ş` (kaynak C/c/O/o/U/u/G/g/I/i/S/s + cedilla, iki nokta, breve, nokta; `ı` için `i`'nin noktası silindi).
  - Yeni glif hücreleri atlasların alt boşluğuna çizildi; kayıtların x/y/w/h ve dikey konum alanları güncellendi; Türkçe kod noktaları boş özel üçlülere eklendi.
- **Yama:** `yama/riivolution/RVVP78.xml` + 9 locale × 2 dosya = **18 dosya** (~8,7 MB).
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Kaynak karşılaştırmalı redaksiyon

- 9 orijinal dil tablosunun 514 kimliği ve 4.144 baytlık kuyruk yapısı karşılaştırıldı. İngilizce CSV kaynakları bire bir doğrulandı; Fransızca, Almanca, İspanyolca ve diğer yerel tablolar anlam denetiminde kullanıldı.
- 49 çeviri satırı düzeltildi; kriket eleme, petank, set ve disk golfü terimleri kaynak bağlamına göre düzenlendi. 12 satırdaki `+Control Pad` işareti geri getirildi. Eski üreticinin `strip()` ile sildiği başlangıç/son satır boşlukları korunuyor.
- 514 mantıksal × 9 fiziksel = 4.626 satır; 510 eşsiz havuz ofseti (4 ortak kayıt korunuyor), 84 Türkçe font eşlemesi (7 atlas × 12) ve önceki font dosyaları bayt düzeyinde aynı. Yama boyutu 8.732.358 bayt (18 dosya).
- `araclar/yama_uret.py` artık klasörü silmez; CSV kimlik/kaynak ve biçim işaretlerini doğrular. Bağımsız `araclar/dogrula.py` kaynak FST, metin havuz/kuyruk, kimlik, marker ve font atlas/özgün glif alanlarını kontrol eder: **HATA 0**. Oyun içi/Dolphin denemesi yapılmadı.
- Ses, müzik, film ve diğer medya hedeflerine dokunulmadı.

## Native kaynak dil arsivi

varliklar/source_comparison/ 9 FST locale (de/en/en-us/es/es-us/fr/fr-us/it/nl), 513 gercek u32 kimlik + 1 yapisal EXTRA, 4626 native kaynak kayit. Eksik/eslesmeyen/bos 0; tum EN kaynaklari canonical CSV birebir. Exact UTF8, kontrol isaret dizisi ve byte hex, konum/SHA, paylasilan offset kimlikleri ve ham native tail slotlari. 4144 B kuyruk her locale ayni. python araclar/source_comparison.py HATA 0; mevcut dogrula.py HATA 0 18 FST/8.732.358 B. Orijinal dosya/atlas/medya kopyalanmadi; canonical/yama/XML degismedi.

31.12.2026: 7 atlas, 84 gerçek native 16-bit glif hücresi `varliklar/font_cells` altında düzenlenebilir PNG ve native donor/metric/offset/SHA kanıtıyla saklandı. Üretici maskeleri doğrudan kullanır. Mevcut font birebir, 18 dosya HATA 0.

## 01.01.2027 satır satır redaksiyon ve font denetimi

- `ceviri/strings.csv` 1–514 kayıtları İngilizce ve Türkçe tek tek incelendi. Belirsiz anlamlar 9 gerçek yerel dilin `varliklar/source_comparison/native_aligned.csv` kaydından karşılaştırıldı (EN/EN-US, DE, FR/FR-US, ES/ES-US, IT, NL). 41 tekil kayıt düzeltildi, 9 locale üzerinde 369 metin hücresine yansıdı. Dört ortak havuz ofseti ve 289 kaynak belirteç dizisi, baş/son boşlukları ve diğer tüm kaynak sütunları korunuyor.
- Amerikan futbolunda topun el değiştirmesi, pas arası ve pasla touchdown hedefi; krikette 4/6 koşu puanı, kalenin vurulup elenme anlamı; petankta hedef topa temas ve puanlama; futbolun bir sonraki golüyle kazanma koşulu ve doğal Türkçe yönergeler netleştirildi. Özgün İngilizce kontrol kartı (ID 153: A) ile öğretici (ID 2245: B) pas arası düğmesi konusunda farklı; cihaz kanıtı olmadan bu özgün ayrım korunmuştur.
- Üretici içindeki işlevsiz `assert ... or True` kaldırıldı. Özgün 671 glif kaydından 355'i hedeflerdeki kapsayıcı sağ koordinat formülünü kullanmıyor; bu nedenle yalnız 84 yeni Türkçe glifin birebir kod/alias eşlemesi, x/y sınırı, genişlik, gerçek dolu pikseller ve çakışmayan hücreleri iki ayrı doğrulayıcı denetler. Özgün glif geometrisi değişmedi. `araclar/test_font_geometry.py` geçerli fontu ve bellek içi genişlik, çakışma, boş hücre bozukluklarını ayrı ayrı sınar; üç bozukluk her iki doğrulayıcı tarafından reddedilir.
- Güncel yama: 9 dilde 18 FST dosyası, 8.733.069 B; stringTable.asset 25.948 B, fontimages.asset 944.393 B. Dokuz font dosyası, XML, kaynak arşivi ve düzenlenebilir PNG girdileri önceki sürümle byte düzeyinde aynı. `araclar/dogrula.py` **HATA 0**, 4.626 gerçek metin kaydı, 510 havuz ofseti, 84 Türkçe glif. `araclar/source_comparison.py` **HATA 0**, 4.626 eşlenen ve 0 eşlenmeyen. `araclar/font_work.py` byte-exact **HATA 0**. Cihaz/Dolphin testi yapılmadı.

## 02.01.2027 Dolphin düzeltmesi

- Oyun ASCII dışı harfleri kendi karma tablosundan arıyor; eklenen kayıtlar bulunamadığı için Türkçe harfler boş çıkıyordu. Artık metne, Türkçe glifin çizildiği ASCII kaydının kodu yazılıyor (font dosyası değişmedi).
- Açılıştaki telif ekranı yamalanamayan ayrı bir font kullandığından o tek metin ASCII (noktasız/işaretsiz) yazılır.
- Dolphin'de kayıt uyarısı Türkçe harflerle doğru göründü. Bileklik kayışı ekranı hâlâ İngilizce.

