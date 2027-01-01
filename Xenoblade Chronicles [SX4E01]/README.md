# Xenoblade Chronicles Türkçe yama - SX4E01 (USA)

## Kapsam

**BDAT metin kapsamı tamamlandı; oyun geneli kısmi.** Oyun içi ana menü, ayarlar, kayıt/yükleme, sistem mesajları, savaş, 6. Koloni inşası, ekipman, koleksiyon, yakınlık tablosu, hikâye özetleri, durum/beceri açıklamaları ve harita diyalogları, keşif noktaları ve teknik ad/açıklamaları, grup konuşmaları, eğitim başlıkları, görevler, ekipman ve eşya açıklamaları, beceri ve başarımlar, Baş Başa Konuşma başlıkları ve ana hikâye hedefleri, yaratık/düşman adları ve Mechon birim adları, eter taşı etkileri, harita betimlemeleri ve karakter tanımları ve etkileşim seçenekleri, koleksiyon eşyaları ve zırh setleri, malzemeler, görev eşyaları, silahlar, görev/başarım başlıkları ve yakınlık ilişkilerinin 16.204 kaydı incelendi; 12.477 benzersiz kayıt Türkçeleştirildi. 122 BDAT tablosunda 14.184 farklı metin işaretçisi ve 18.969 gerçek kullanım değişti. 3.727 kayıt (iç bağlantı kodları, özel adlar, değiştirilmesi gerekmeyen veya sığmayan metinler) özgün kaldı.

- 16.204 uygun benzersiz metin/bayt bütçesi kaydı (27.828 kullanım) yerel kaynaklardan CSV olarak çıkarıldı; tüm kayıtların incelemesi tamamlandı. Harita arşivindeki 375 uygun benzersiz kayıt, takas konuşmaları, etkileşim ve konum mesajları incelendi. Ortak görev metinleri, karakter/eşya adları, görev başlıkları ve yakınlık etiketleri de incelendi. BDAT dışındaki diyaloglar ve gömülü grafik metinleri ayrı kapsamdır.
- 603 BDAT tablosunun 49.409 gerçek metin işaretçisi (Japonca iç etiketler, boş ve teknik kayıtlar dahil) bağımsız olarak yeniden okundu. Oyun içinde diğer dil seçenekleri aynen kalır.
- Wii BDAT sağlama toplamı, iki baytlık yerel karıştırma algoritması, bağlı özet tablosu ve UTF-8 işaretçileri çözüldü. Statik BDAT tablosunda yalnızca değişen metinlerin işaretçileri yeni UTF-8 havuzuna yönlendirilir; sayısal veriler, özgün metin havuzu ve diğer U8 üyeleri korunur. common.pkb ve mapbdat.pkb 2048 baytlık sektör düzeni korunarak yeniden üretilebilir.
- 5 yerel RFNA fontunun tamamında 12 Türkçe harf desteklenir; 42 gerçek glif, eşlenmemiş boş hücrelere eklendi. Eski gliflerin görüntüleri, ölçüleri, eşlemeleri ve Huffman dokularının diğer tüm pikselleri aynen korundu. GLGR grup bitleri ve blok adresleri doğrulandı; font.pkb boyutu/PKH sektör tablosu değişmedi.
- HOME: 4 İngilizce metin, 14 grafik etiket ve 13 RFNT glifi; 4 oyuncu simgesi, diğer dil sütunları ve ses üyeleri değişmedi.
- Script PKB: 670 SB bloğunda 79.381 yerel kayıt doğrulandı; 19.311 benzersiz görünür İngilizce metin (24.041 kullanım) CSV denetimine çıkarıldı. 19.311/19.311 kayıt incelendi, 19.203 benzersiz değişiklik (489 blokta 23.877 gerçek kullanım) ve 108 sabit kaynak kayıt; incelenmemiş script kaydı kalmadı. Kontrol etiketleri, UTF-8 bayt bütçesi, adresler, sektör yapısı, diğer metinler ve kod baytları korundu.
- Menü PKB: 95 benzersiz İngilizce grafik etiket ve 46 birebir kopyası, toplam 141 fiziksel TPL doku Türkçeleştirildi; doğal Türkçe glifler, yerel doku biçimleri, boyutlar ve etiket dışı pikseller korundu. Eğitim görsellerinin yedi grubu 310/373 fiziksel (216/248 benzersiz),1386 yerel CMPR metin bölgesi ve865.584 blok; 63 fiziksel/32 benzersiz kalan. Oyun görüntüleri, simgeler ve hedef dışı bloklar aynen. HATA 0.
- Fiziksel Wii/Dolphin testi yapılmadı.

## Yeniden üretim

PowerShell'de oyun klasöründen çalıştırın. E: kaynak yalnızca okunur.

```powershell
$repo = (Resolve-Path ..).Path
$src = "$env:LOCALAPPDATA\Temp\opencode\wii\SX4E01\kaynak"
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\Xenoblade Chronicles [SX4E01]\SX4E01.wbfs' --dest $src --overwrite --psel DATA --files '+*common/en/common.pkb' --files '+*mapbdat/en/mapbdat.pkb' --files '+*lang/en/static.arc' --files '+*font.pkb' --files '+*hbm/en/hbm.arc' --files '+*menu/en/menu.pkb' --files '+*script/en/script.pkb' --files '+*fst.bin'
python -B araclar/yama_uret.py --source "$src\files"
python -B araclar/dogrula.py --source "$src\files"
```

CSV'deki boş TR alanları kaynak metin olarak saklanır. Kaynak alanları değiştirilmez. @, yerel kontrol etiketleri ve UTF-8 bayt bütçesi doğrulanır. BDAT biçim referansı: https://github.com/roccodev/bdat-rs (yerel Python uygulaması).

## Doğrulama

**HATA 0** - 7 gerçek FST dosyası, toplam 113.783.288 bayt.

| Dosya | Bayt | SHA256 |
|---|---:|---|
| common/en/common.pkb | 464896 | 48dc740448e223b98b6da9c9e828ac2466d9f4ba33f5bb0dc99834e1f56bdb4c |
| font.pkb | 604160 | 97ab3b91ac7001da48f098c635100ee741da6ca1eb2ac539ba2400d530cb8980 |
| hbm/en/hbm.arc | 1367232 | 8f56a0f6f2de822f987108c2caec694946c8db86145496cfde31642e9538263e |
| lang/en/static.arc | 2381112 | 78a09ffe8c813ad24fa5818ef6ed34281e6faabbc5c7e7b4b4e06e79b56de4f5 |
| mapbdat/en/mapbdat.pkb | 1607680 | 3e771184348960f5771a5c7c86858929bce1811b2c95282690ec51ee18553ada |
| menu/en/menu.pkb | 83384320 | f51c19b350086cca9397ed209b05da94e6eb2bbd163b2276309217f4cfa11f94 |
| script/en/script.pkb | 23973888 | c52fc25a54feb1d8f1d3f213c80ce7b4faed2e7ee6086723db5ac825bfcf99f4 |

XML SHA256: 2976cce625572fc9ca1b45bb99f0a1e0907e7b4ca872123f5642dcee08e4d812

CSV okuyucusu UTF-8 BOM ile veya BOM olmadan çalışır, aynı kesin sütun ve native kaynak eşleşmesini zorunlu tutar.

### Eğitim grafikleri, sekizinci grup (29.12.2026)

73 yeni düzenlenebilir CSV satırı, 31 benzersiz/59 fiziksel kaynak görselinde 140 yeni yerel metin bölgesi ve 87.878 CMPR blok değişikliği. Toplam 247/248 benzersiz, 369/373 fiziksel eğitim grafiği, 1.040 CSV satırı, 1.526 bölge, 953.462 blok. Tek tamamen değiştirilmemiş görsel dört kopyalı Japonca geliştirme yer tutucusudur; kontrol simgesi/çizimle ayrılması mümkün olmayan bazı gömülü metin bölgeleri korunmuştur. 138 önceki menü etiketi, kaynak dışı bloklar ve diğer altı yama dosyası aynen; 7 FST 113.783.224 bayt, tam HATA 0. Cihaz/Dolphin testi yapılmadı.

### Ek native menü etiketleri

Önceki 251 aday dışında 108 eşsiz dar TPL görseli ayrı olarak denetlendi. Üç kaynak metin eklendi: Story Memo → Hikâye Notu (BDAT terimi), Steal → Çalma, Set → Ayarla (BDAT terimi). AP/SP özgün kısaltmaları BDAT ile uyumlu olduğundan korundu; diğer adaylar simge/çizim/efekt/marka. Story Memo simgesi ve paleti, bütün native etiket alanı dışındaki baytlar birebir. Üç yeni düzenlenebilir satır `ceviri/menu_labels.csv` içinde, mevcut üretici ve bağımsız doğrulayıcı kullanılır; native önizlemeler incelendi. Önceki yama ile karşılaştırmada yalnız üç TPL aralığı ve 2.435 bayt değişti, diğer 138 etiket ve 247/369 eğitim görselinin tüm baytları aynen. Yeni toplam 95 tekil/141 fiziksel menü etiketi; 83.384.320 B menu.pkb; SHA256 `f51c19b350086cca9397ed209b05da94e6eb2bbd163b2276309217f4cfa11f94`, 45.926.816 hedef aralığı dışı bayt exact. Bağımsız menü HATA 0. Cihaz/Dolphin testi yapılmadı.


### 31.12.2026 — Ek doğal Türkçe redaksiyon

- 38 benzersiz kaynak doğrulanmış kayıt/87 fiziksel kullanım; 10 BDAT (14 kullanım) ve 28 Script (73 kullanım). Bunların 11 özgün İngilizce kaydı (22 fiziksel kullanım) ilk kez Türkçeleştirildi. Yüce Entia terimi ve doğal yakınlık etiketleri, konuşma ve hitaplar düzeltildi. Kontrol etiketleri, kaynak CSV alanları, Script UTF-8 bayt sınırları ve diğer tüm native unsurlar korunmuştur.
- BDAT: 12.477 Türkçe benzersiz kayıt/14.184 native metin işaretçisi/18.969 gerçek kullanım. Script: 19.203 Türkçe benzersiz kayıt/23.877 fiziksel kullanım, 108 kaynak sabiti. Doğrulanmış çıkış yalnız `lang/en/static.arc` ve `script/en/script.pkb` olarak değişti; diğer 5 FST dosyası byte-byte aynen. Üretici ve doğrulayıcı değişikliği gerekmedi. 7 FST / 113.783.288 B, HATA 0; fiziksel Wii/Dolphin testi bekliyor.

### 31.12.2026 - Native kontrol ve Japonca aday taraması

220 Japonca adayın tamamı kaynak `<sel>` seçeneklerindeki 443 adet U+30FB (・) iminden oluşur; gerçek Japonca kelime kalıntısı değildir. Tüm 220 yerel seçenek imzası birebir (ayraç/sayı/sıra). Genel token taramasındaki 152 adayın 146’sı eğitim görsellerinde baskı rengi için kullanılan dengeli {o}/{r}/{b} işaretleri, 6’sı ise seçenek metninin 20 karakterlik genel regex ile kontrol etiketi sanılmasıdır. Altı script imzası native kaynakla aynıdır. Seçenek bağlamı ayrıca incelendi: yaklaşık sayı ifadesi, olumsuz seçeneğin anlamı ve kesilmiş H seçeneği düzeltildi (3 tekil, 4 fiziksel kullanım; sonuncusu sabit 46 bayt yuvada E/H). Me/Kantz seçeneğinde üç fiziksel kaynak yuvası 48 bayt ve boşluksuz; Ben bir bayt taşır, özel adı kısaltmadan doğal çözüm kanıtlanmadığı için kaynak tutuldu. İki diğer çevrilmemiş seçenek yalnız özel addır. Kaynak BDAT ve 670 SB blok eşleşmesi, kontrol imzası ve gerçek UTF-8 sınırı doğrulandı. Yalnız script/en/script.pkb değişti; 4 fiziksel kaydın önceki yama farkı bağımsız doğrulandı, diğer 6 FST dosyası/XML aynen. Script SHA256 d6f69971e47eebaf64564deb87865dcbbfa3707b41adb6efb9b60cc7dde7c040, 23.973.888 B. Tam HATA 0; 7 FST/113.783.288 B, 19.203 script çevirisi/23.877 fiziksel kullanım, BDAT 12.477 tekil/18.969 kullanım. Cihaz/Dolphin testi yapılmadı.

### 31.12.2026 özgün kaynak dilleri ve düzenlenebilir grafikler

Altı gerçek kaynak dil (EN/DE/FR/IT/ES/JP): BDAT 18 kaynak arşiv, 49.409 EN native satır/sütun kimliği; 286 JP farklı tablo alanı ayrı kaynak korpusunda. BDAT encrypted kaynak tabloları byte-exact encode/decode ile doğrulanır. Script altı gerçek PKB: 480.530 özgün fiziksel kayıt; 183.174 non-UTF8 alan raw hex olarak saklandı. Native block/entry kimliği ve kontrol imzası farklı olan eşleşmeler ayrı, uydurma yok. `python -B araclar/bdat_dil_karsilastirma.py --check` ve `python -B araclar/script_dil_karsilastirma.py --check` DIL HATA 0.

1040 CMPR eğitim ve 95 native I4/IA4/IA8/CI8 menü PNG yazı bölgesi düzenlenebilir; kaynak geometrisi/paleti/SHA ve fiziksel ofset planı saklanır. Üretici varsayılan PNG girdilerini kullanır, 83.384.320 B menu.pkb eski çıktıyla birebir, tam 7 FST/113.783.288 B HATA 0. Türkçe CSV, mevcut yama ve XML aynen. Özgün büyük arşiv/grafik/medya kopyalanmadı.

### Düzenlenebilir native RFNA ve HOME glif girdileri

`varliklar/font_home/` 69 yeni hedef-only maske: beş native RFNA fontunun 42 ek Türkçe glifinin önceki Huffman nicemleme öncesi I4 yoğunluk girdileri (0–15), HOME RFNT'nin 13 gerçek I4 glif hücresi ve 14 HOME I4 etiket ROI. Plan kaynak SHA-256, donor GID ve metriği, hedef hücre/native geometri, yazı tipi grup listesi, kaynak sıkıştırılmış sayfa/Huffman ağacı SHA ve son native glif yoğunluk hashini saklar. HOME glifleri tarihsel Arial üretiminden alınmış gerçek native maskelerdir, özgün kaynak font donoru gibi sunulmaz. Önceki tutorial/menu çalışma görselleri ve orijinal tam atlas/medya değişmedi.

Varsayılan üreticiler kayıtlı maskeleri doğrudan tüketir. RFNA kaynak sıkıştırma ağaçları, kaynak dışı tüm sheet nibble/byte ve metrikleri, 5 adet fiziksel block sayısı ve bağlı CMAP zincirleri bağımsız doğrulanır. `python -B araclar/font_varliklari.py --check` 7 önceki FST / 113.783.288 B normal üretimi byte-exact; `dogrula.py` bağımsız HATA 0. `--export` mevcut yamadan girdileri yeniden çıkarır (düzenlemelerin üzerine yazabileceğinden açıkça gerektiğinde kullanılır). Cihaz testi yapılmadı.

Çeviri tabloları: `ceviri/metin.csv`, `ceviri/script.csv`. Eski numaralı parçalar aynı sütunlar ve satır sırası korunarak birleştirildi.

31.12.2026 çok dilli Türkçe redaksiyon: 27 script (toplam 35 fiziksel kullanım), 24 BDAT (24 native kaynak alanı) doğal Türkçe/bağlam düzeltmesi. Gerçek kaynak dil karşılaştırma arşivlerinden en az iki hizalanmış yerelleştirme her kayıt için denetlendi; anlamsal farklılık gösteren hizalamalar kullanılmadı. Kontrol imzaları ve byte limitleri korundu, diğer kaynak diller/metrikler değişmedi. Yalnız 4 doğrulanmış native hedef yeniden üretildi; bağımsız BDAT/script HATA 0. `raporlar/2026-12-31-redaksiyon-kaynak.json` kanonik kimlik ve kaynak dil kanıtı. Cihaz testi bekliyor.
