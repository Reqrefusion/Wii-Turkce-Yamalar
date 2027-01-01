# The Legend of Zelda: Twilight Princess Türkçe yama

## PAL sürümü için güncel kapsam

İngilizce (Msguk) seçilmelidir. 10 mesaj arşivi ve iki ana font arşivi doğrulandı. İki falcı repliği ters yazım korunarak Türkçeleştirildi. Ana programdaki disk hataları, HOME ve bazı görüntülere gömülü yazılar bu kapsamın dışındadır.


<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | The Legend of Zelda: Twilight Princess |
| Title ID | `RZDP01` |
| Bölge | PAL |
| WBFS klasörü | `The Legend of Zelda Twilight Princess [RZDP01]` |
| Kaynak imaj | `E:\wbfs\The Legend of Zelda Twilight Princess [RZDP01]\RZDP01.wbfs` (1104 MiB) |
| Veri dosyası sayısı | 3734 |
| Durum | Kaynak/paket biçimi düzeltildi, Türkçe dil denetimi tamamlandı — `res/Msguk/bmgres*.arc` içindeki 9 `zel_*.bmg` (9067 dolu mesaj / 8556 tam benzersiz metin); `res/Fonteu/{fontres,rubyres}.arc` BFN fontlarına 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) eklendi; 12 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 1906, metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/RZDP01.txt`](../raporlar/dosya-listeleri/RZDP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RZDP01.xml` ve `riivolution/RZDP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/res/Msguk/bmgres*.arc` (Yaz0 + RARC) içindeki `zel_00..08.bmg` (biri `zel_unit.bmg`).
  - `zel_00..08.bmg`: `MESGbmg1`; `INF1` giriş boyutu 20 bayt, metin ofseti girişin +0'ında (u32), mesaj kimliği +4'te (u16), kalan alanlar renk/font öznitelikleri (dokunulmadı); `DAT1` tek baytlık kod sayfası; `0x1A` kaçışları ikinci bayttaki toplam komut uzunluğu ile okunur (NUL ve LF parametreleri dahil). `MID1` mesaj kimlik tablosu ile `FLW1/FLI1` kuyruğu özgün baytlarıyla korunur.
  - `zel_unit.bmg`: 15 girişlik 8 baytlık tablo + `STR1` ad havuzu (ok/Rupi/böcek/saat...); tekil/çoğul ofsetleri güncellenip Türkçeye çevrildi.
  - `ceviri/messages.csv`: 8556 tam benzersiz metin (9067 dolu kayıt). Eski 6835 benzersiz kısmi kaynak, 0x1A komutlarının içindeki NUL baytlarında kesiliyordu; 4350 farklı tam metnin eksik devamı yerel orijinalden geri kazanıldı ve önceki Türkçe önekler korundu. `⟦HEX⟧` her tam kontrol komutunu gösterir. Tüm metinler sırayla İngilizce kaynakla karşılaştırılarak Türkçe dil denetiminden geçirildi.
- **Kodlama:** Türkçe `ç, Ç, ö, Ö, ü, Ü` Latin-1 baytları (0xE7, 0xC7, 0xF6, 0xD6, 0xFC, 0xDC) ile yazılır. Eksik 6 harf için boş kodlar ayrıldı: `ğ→0xA1, Ğ→0xA2, ı→0xA3, İ→0xA5, ş→0xA6, Ş→0xA7`.
- **Font:** `files/res/Fonteu/fontres.arc` (`rodan_b_24_22.bfn`) ve `rubyres.arc` (`reishotai_24_22.bfn`): `FONTbfn1` / `INF1`,`GLY1`,`MAP1`,`WID1`; `GLY1` 9 sayfa, I4 128×128 GX tile, 5×5 hücre (24×24), glif kodu = bayt - 0x20; `MAP1` doğrudan eşleme; `WID1` glif kodu başına 2 bayt (kerning, genişlik). Ç/ç/Ö/ö/Ü/ü glifleri Latin-1 kodlarında zaten vardı. `0xA1..0xA7` glif hücreleri Türkçe harflerle dolduruldu: `ı` = i'nin noktasızı, `İ` = I + nokta, `ğ/Ğ` = g/G + breve, `ş/Ş` = s/S + çengel; WID1 genişlikleri taban harften kopyalandı. BFN boyutu değişmedi.
- **Yama:** `yama/riivolution/RZDP01.xml` + 10 Msguk arşivi + 2 Fonteu arşivi = **12 dosya** (~1,44 MB).
- **Doğrulama:** 9 normal BMG içinde 15.592 INF1 kaydı; 9.067 dolu kayıt, 8.556 benzersiz tam metin ve 13.959 tam kontrol komutu doğrulandı. MID1/FLW1/FLI1, INF1 öznitelikleri ve sıfır ofseti korunur; DAT1 32 bayt hizalıdır. STR1 birim ofsetleri ve XML 12 dosya listesi denetlendi. Font ve XML önceki doğrulanmış çıktıyla bayt bayt aynı.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Dil denetimi ve araç testleri

- Tam kaynak çıkarımı: `python -B araclar/kaynak_cikar.py <yeni-dosya.csv>` (mevcut çeviri dosyasının üzerine yazmaz).
- `python -B araclar/test_yama_uret.py`: 8 regresyon testi; `python -B araclar/dogrula.py`: 0 hata.
- Sırayla dil denetimi: 8556/8556 kayıt (0–8555) tamamlandı; 4350 eksik kaynak devamı özgün metinden geri kazanıldı, 8058 kayıt redakte edildi.

28.12.2026: kullanıcının 326 TR alanındaki revizyonlar korunarak yama yeniden üretildi; 8556 benzersiz, 9067 dolu, 13959 kontrol, 8/8 regresyon testi ve bağımsız HATA0. CSV Git checkout byte-exact.

## Kaynak dil karşılaştırması (31.12.2026)

PAL FST’de Msguk, Msgfr, Msgde, Msgit, Msgsp kaynaklarının her birinde 10 bmgres ARC bulunur; NL kaynağı yoktur. `ceviri/dil_karsilastirma.csv` 9 normal BMG içindeki 15.592 fiziksel kayıt ve `zel_unit.bmg` içindeki 15 yerel STR1 biriminin 30 tekil/çoğul biçimi (toplam 15.622 satır) için EN/FR/DE/IT/ES kaynaklarını saklar. RARC üye sıra/kimlik, BMG indeks, MID1=INF1 kimlik ve nitelikleri, STR1 birim kimliği/biçimi beş dilde birebir; kaynak boş satırların dil farkı aynen. 8.556 benzersiz EN canonical kayda EN_MASTER_IDX ile bağlanır (boş veya birim kayıtta bu indeks yoktur). 62.488 diğer dil kaynak değeri; her BMG’nin özgün kodlama bayrağı ve CP1252 yazısı (Fransızca œ/Œ, İspanyolca ¡ dahil), 0x1A komut uzunluğu ve gömülü NUL baytları kayıpsız saklanır. Kaynak dil arşivleri için WIT ile sadece dört Msgfr/Msgde/Msgit/Msgsp bmgres*.arc dizilerini `%LOCALAPPDATA%/Temp/opencode/wii/RZDP01/locale_source/files/res` altına çıkartın. `python -B araclar/dil_karsilastirma.py --write` tabloyu üretir, parametresiz çalışma kaynakla birebir doğrular. Ana messages.csv ve 12 yama + XML SHA-256 byte-exact; bağımsız HATA 0. Diğer dil kaynakları, yama ve cihaz testi durumu değişmedi.

## Editable BFN font masks

`varliklar/bfn/` contains 12 independent 24x24 grayscale I4 PNG glyph masks and `glyph_plan.json` documenting native MAP1, GLY1, WID1 offsets, source/base glyph and slot metrics, cell ROI and SHA-256. Both Fonteu BFN members are regenerated using these masks; editing a mask is sufficient for regeneration. The independent validator checks native pixels against the masks, original source identity and exact noneditable bytes. No original atlas is included.


## 01.01.2027 kaynak dil redaksiyonu

- `messages.csv` canonical indeksleri 229–728 (500 EN/TR satırı) sırayla incelendi. Diğer diller FR/DE/IT/ES ile eşleşen terim ve anlam adayları karşılaştırıldı; 212–213 kazanım mesajları da Mayıs Sineği terminolojisi için 339–340, 466–467 ve 4939 ile birlikte kontrol edildi.
- 36 benzersiz metin / 36 fiziksel INF1 kaydı düzeltildi: Rupi tüketen Sihirli Zırh, balık oltasını kaldırma hareketi, Ilia’nın hafıza kaybı, doktorun ödenmemiş bar hesabı, hedefe kilitlenme, konum ve Chu jölesi ifadeleri. Fener/kitap/peri yönergelerinde mevcut native düzen belirteçleri doğru satıra taşındı; kontrol dizisi ve diğer kaynak diller aynen.
- BFN WID1 glif genişliği toplamına göre değişen metinlerin en uzun satırı önceki TR veya özgün EN üst sınırını aşmıyor (kontrol ikonlarının cihazda gerçek yerleşimi test edilmedi). 8/8 regresyon ve bağımsız HATA 0: 15592 INF1, 9067 dolu/8556 benzersiz/13959 kontrol; sadece `bmgres.arc` değişti, 11 diğer dosya ve XML/font varlıkları byte-exact. 12 hedef / 1.459.848 B. Cihaz/Dolphin testi bekliyor.

### İkinci redaksiyon turu

- Canonical indeks 729–1228 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalanmış FR/DE/IT/ES karşılıklarıyla karşılaştırıldı. 30 benzersiz / 32 fiziksel INF1 kaydı düzeltildi.
- Balık vurma bildirimi, yarış bitişi, sapan ve Hâkimiyet Asası nişan/kumanda simgelerinin doğru işlevi, feneri ele alma, şişeyle peri yakalama, doktorun hesap fişi, Ilia’nın kendi belleğini geri kazanması, Işık Kabı’nın gösterdiği yaratıklar ve dağ halkının kutsal toprağı anlamları düzeltildi. Kontrol sırası ve satır sayıları korundu; 30 metnin görünür BFN WID1 azami satır genişliği eski TR veya kaynak EN sınırından büyük değil.
- 8/8 regresyon, bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; `bmgres.arc` dışında 11 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.459.740 B. Cihaz testi bekliyor.

### Üçüncü redaksiyon turu

- Canonical indeks 1229–1728 (500 EN/TR satırı) sırayla incelendi; anlam adayları karşılık gelen FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 37 benzersiz / 37 fiziksel INF1 kaydı düzeltildi.
- Goronların eski hâllerine dönmesi, ses tonu, Ilia’nın eski benliğine dönmesi, Eldin şamanının konumu, kara büyücülerin soy anlatımı, seçilmişlere verilen güç ve Hâkimiyet Asası kumanda/nişan simgelerinin doğru işlevi netleştirildi. Düzeltmelerde kontrol dizisi ve satır sayıları aynen; görünür BFN WID1 glif genişliği önceki TR veya kaynak EN en uzun satır sınırını aşmıyor.
- 8/8 regresyon, bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres.arc` değişti (333088 → 332944 B), 11 diğer yama, XML ve font maskeleri değişmedi. 12 hedef / 1.459.596 B. Cihaz/Dolphin testi bekliyor.

### Dördüncü redaksiyon turu

- Canonical indeks 1729–2228 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES karşılıklarıyla karşılaştırıldı. 35 benzersiz / 35 fiziksel INF1 kaydı düzeltildi.
- Olta misinasının suya indirilmesi ve kumandanın yönü, yiyeceklerin can yenileme miktarları, Ilia’nın hafıza ipuçları, Poe ruhlarının kime ait olduğu, Ooccoo’nun dükkâna ulaşım işlevi, Hylia Gölü’nün dibindeki tapınak ve sumo/kılıç hareketlerinin işlevleri netleştirildi. Kontrol komut dizisi, satır sayıları ve kaynak diller değişmedi; görünür BFN WID1 glif genişliği eski TR veya özgün EN azami satır sınırını aşmıyor.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres.arc` (332944 → 333016 B) ve `bmgres1.arc` (159856 → 159784 B) değişti; diğer 10 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.459.596 B. Cihaz/Dolphin testi bekliyor.

### Beşinci redaksiyon turu

- Canonical indeks 2229–2728 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 41 benzersiz / 42 fiziksel INF1 kaydı düzeltildi.
- Ordon köyü diyalogları, yardım isteme ve sır paylaşımı, keçi sürme/çit atlama, dükkân ve süt ödülü, çocukların kaçırılması, Talo’nun maymun tarafından yakalanması, uzaktan konuşma düğmeleri, sapan ve kamera yönergeleri anlam ve akıcılık açısından düzeltildi. Kontrol dizileri, satır sayıları ve diğer kaynak diller korundu; görünür BFN WID1 glif genişliği eski TR veya özgün EN sınırından büyük değil.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres1.arc` değişti (159784 → 159676 B), diğer 11 yama dosyası, XML ve font maskeleri değişmedi. 12 hedef / 1.459.488 B. Cihaz/Dolphin testi bekliyor.

### Altıncı redaksiyon turu

- Canonical indeks 2729–3228 (500 EN/TR satırı) sırayla incelendi; diğer diller mevcut olduğunda hizalı FR/DE/IT/ES karşılıkları kullanıldı. 53 benzersiz / 53 fiziksel INF1 kaydı düzeltildi.
- Colin’in oltası ve ailesi, köydeki diyaloglar, keçi yakalama kumandası, süt/fener yağı ürün açıklamaları, sumo kitabındaki avuç içi darbesi ve yana kaçma kuralları, kurt duyuları ve kazma yönergeleri netleştirildi. 2983–2984 kayıtlarında dört kaynak dilin tutarlı ortak anlamı olan “O şeyi almaya geldim.” geri kazanıldı. Kontrol dizisi, satır sayısı ve varsa diğer dil kaynakları korundu; BFN WID1 görünür azami satır genişliği önceki TR veya EN sınırını aşmıyor.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres1.arc` değişti (159676 → 159424 B); diğer 11 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.459.236 B. Cihaz/Dolphin testi bekliyor.

### Yedinci redaksiyon turu

- Canonical indeks 3229–3728 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 77 benzersiz / 78 fiziksel INF1 kaydı düzeltildi.
- Ordon hayvan diyalogları, sumo ve kılıç talimatları, Wii kumandası nişangâh simgesinin doğru işlevi, kamera ve keçi tutma komutları, Zora kraliçesinin konuşmaları, dükkân mesajları ve süt içim birimleri, Kakariko halkının diyalogları ve Ilia’nın hafızasıyla ilgili ifadeler düzeltilmiştir. Kontrol dizisi, satır sayısı ve diğer dil kaynakları korundu; görünür BFN WID1 glif genişliği eski TR veya özgün EN azami satır sınırını aşmıyor.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres1.arc` 159424 → 159388 B ve `bmgres2.arc` 136024 → 135844 B değişti. Diğer 10 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.459.020 B. Cihaz/Dolphin testi bekliyor.

### Sekizinci redaksiyon turu

- Canonical indeks 3729–4228 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 80 benzersiz / 81 fiziksel INF1 kaydı düzeltildi.
- Ilia’nın hafıza yolculuğu, Hylian Kalkanı tutarlılığı, Eldin Köprüsü/Gizli Köy tarifleri, Malo Market’in köprü onarım ve ucuz ürün kampanyası (iki yön varyantı), Shad’ın heykel araştırması, genç Goronun kaplıca suyu isteği ve Goron köyü diyalogları düzeltildi. Kontrol dizisi, satır sayısı ve diğer kaynak diller değişmedi; görünür BFN WID1 glif genişliği önceki TR veya özgün EN azami satır sınırını aşmıyor.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres2.arc` 135844 → 135520 B ve `bmgres3.arc` 37960 → 37960 B (içerik) değişti. Diğer 10 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.458.696 B. Cihaz/Dolphin testi bekliyor.

### Dokuzuncu redaksiyon turu

- Canonical indeks 4229–4728 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 43 benzersiz / 43 fiziksel INF1 kaydı düzeltildi.
- Goron güreş ve sıçrama diyalogları, Midna'nın ruhları algılama talimatı (ruhlar Link'i fark etmiyor), doktorun borç ve heykel konuşmaları, iskelet köpekleri, Malo Market'in satış metinleri ve direniş grubu üyelerinin konuşmaları düzeltildi. Kontrol dizisi, satır sayısı, diğer kaynak diller korundu; görünür BFN WID1 glif genişliği önceki TR veya özgün EN azami satır sınırını aşmıyor.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres3.arc` 37960 → 37960 B (içerik) ve `bmgres4.arc` 164320 → 164032 B değişti. Diğer 10 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.458.408 B. Cihaz/Dolphin testi bekliyor.

### Onuncu redaksiyon turu

- Canonical indeks 4729–5228 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 62 benzersiz / 64 fiziksel INF1 kaydı düzeltildi.
- Kar Zirvesi adı, sirk oyununun rövanş ve süre talimatı (STAR harf vurguları korunarak), iki elde kullanılan aygıt, falcı diyalogları, Agitha'nın böcek eşleri, Jovani'nin ruh görevleri ve duvar altından giriş tarifi, Goron satıcıların konuşmaları ve kentte su sıkıntısı ifadeleri düzeltildi. Kontrol dizisi, satır sayısı, diğer kaynak diller ve görünür BFN WID1 azami satır sınırları korundu.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres4.arc` 164032 → 163708 B ve `bmgres8.arc` 104056 → 104056 B (içerik) değişti. Diğer 10 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.458.084 B. Cihaz/Dolphin testi bekliyor.

### On birinci redaksiyon turu

- Canonical indeks 5229–5728 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 76 benzersiz / 76 fiziksel INF1 kaydı düzeltildi.
- Kale Kasabası su kesintisi, falcı ve dükkân konuşmaları, Hyrule kraliyet ailesi, ayna yönü varyantları, Ooccoo ve Rüzgâr Perisi, maymun ve Goron ihtiyarlarının anahtar parçaları; Midna'nın tapınak ve maden ipuçlarında bomba böceğini canavarın ağzına atma, kaygan zeminde tutunma, yayla alın gözüne vurma ve kılıç/yay kullanım talimatları düzeltildi. Kontrol dizisi, satır sayısı, diğer kaynak diller ve görünür BFN WID1 azami satır sınırları korundu.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres4.arc` 163708 → 163492 B ve `bmgres5.arc` 126412 → 126196 B değişti. Diğer 10 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.457.652 B. Cihaz/Dolphin testi bekliyor.

### On ikinci redaksiyon turu

- Canonical indeks 5729–6228 (500 EN/TR satırı) sırayla incelendi; anlam adayları hizalı FR/DE/IT/ES kaynaklarıyla karşılaştırıldı. 84 benzersiz / 86 fiziksel INF1 kaydı düzeltildi.
- Bumerangın çoklu hedef sırası, Nunchuk dönüş saldırısı vurguları, Göl Tapınağı su yolu ve zayıf nokta ipuçları, Büyük Peri sınavları, Yeta/Yeto konuşmaları (işaretli oda ve anahtar), heykel ile örümcek mücadelesi, Ooccoo ve gök şehri diyalogları, kırmızı iksirin sekiz kalbi doldurması düzeltildi. Kontrol dizisi, satır sayısı, diğer kaynak diller ve görünür BFN WID1 azami satır sınırları korundu.
- 8/8 regresyon ve bağımsız HATA 0: 15592 INF1/9067 dolu/8556 benzersiz/13959 kontrol; yalnız `bmgres5.arc` 126196 → 125728 B değişti. Diğer 11 yama dosyası, XML ve düzenlenebilir font maskeleri değişmedi. 12 hedef / 1.457.184 B. Cihaz/Dolphin testi bekliyor.
