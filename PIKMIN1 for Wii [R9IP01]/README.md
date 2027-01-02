# Pikmin 1 (New Play Control!) Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Pikmin |
| Title ID | `R9IP01` |
| Bölge | PAL |
| WBFS klasörü | `PIKMIN1 for Wii [R9IP01]` |
| Kaynak imaj | `E:\wbfs\PIKMIN1 for Wii [R9IP01]\R9IP01.wbfs` (3658 MiB) |
| Veri dosyası sayısı | 577 |
| Durum | Kısmi — 137/137 launcher mesajı ve 434/434 oyun içi BLO kaydı (788 pano) Türkçe; 242 dosyalık Riivolution yaması. bigFont.bti'de 6 kullanılmayan sembol hücresi Türkçe harflere ayrıldı; dar pano, ikinci font geometrisi ve cihaz testi bekliyor. |
| Aday dosyalar | metin: 59, BMG: 5, CSV: 5, font: 5 |
| Dosya listesi | [`raporlar/dosya-listeleri/R9IP01.txt`](../raporlar/dosya-listeleri/R9IP01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ORTAK LAUNCHER ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Mesaj dosyası: `files/pikmin12/EngEU/message/pik12message.bmg` (137 mesaj, 12 mesajda `0x1A` kaçışı).
- **Çeviri:** **137/137 mesaj** çevrildi (`ceviri/msbt/R9IP01.csv`).
  - `0x1A` kaçış dizileri `[[n]]` yer tutucularıyla korundu; token ve satır sonu farkı 0.
  - Çeviri makine destekli üretildi.
- **Font:** `files/pikmin12/EngEU/font/pikmin12.brfnt` özgün 575 eşlemenin glif/metriklerini koruyarak 6 Türkçe harfle genişletildi (574→580 son CWDH indeksi, mevcut 45 TGLP sayfası yeterli; gerçek method-2 CMAP kayıt sayısı, code/gid sırası ve bağlı blok işaretçileri). 12 Türkçe harfin gerçek pikselleri doğrulandı; noktasız ı, i glifinden 20 piksel farklı.
- **Riivolution yaması:** `yama/riivolution/R9IP01.xml` + 5 dil × (BMG + font) = **10 dosya, ~1,82 MB**.
  Diller: EngEU, FreEU, GerEU, ItaEU, SpaEU.
- **Doğrulama:** 5 dilde 685 mesaj yazıldı, tümünde altı Türkçe glif doğrulandı; XML'de eksik dosya yok.
- **Font regresyonu:** `python -B araclar/font_dogrula.py` 575 özgün eşleme/metrik/pikseli, altı yeni glifi ve 5 dilde aynı fontu bağımsız denetler. `python -B araclar/yama_uret.py --font-only` yalnız font dosyalarını üretir, metin ve XML değişmez.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Kurulum

```
SD:/riivolution/R9IP01.xml
SD:/riivolution/R9IP01/files/pikmin12/<Dil>/message/pik12message.bmg
SD:/riivolution/R9IP01/files/pikmin12/<Dil>/font/pikmin12.brfnt
```

## Çalışma dosyaları

- Çeviri: `ceviri/msbt/R9IP01.csv`
- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "PIKMIN1 for Wii [R9IP01]"`

30.12.2026: 25 kaynak karşılaştırmalı ortak launcher/sistem metni redaksiyonu, beş dilde125 fiziksel kayıt; 137 CSV/127 kaynak-farklı. Native BMG DAT1/MID1 hizası onarıldı, 575 özgün glif/metrik/piksel ve 6 ek Türkçe glif doğrulandı. 10 FST1.910.840 B bağımsız HATA0. Bu kapsam pikmin12 ortak başlatıcı tablosudur; ana oyun içi metinler ayrıca denetlenmelidir.

## Ana oyun BLO metinleri (kısmi kaynak denetimi, ilk native batch aşağıda)

30.12.2026: Pikmin1 ana oyun kaynak J2D BLO kayıtları bulundu. 1.519 dil arşiv üyesi loose kaynak kopyalarıyla birebir, 23.224 fiziksel metin referansı denetlendi. `ceviri/gameplay_blo.csv` 445 benzersiz aday/837 İngilizce kaynak referansı (kaynak bytes, dosya/ofset, pane koordinat/boyut ve BE16 metin uzunluğu); 368 TR taslağı (184 manuel redaksiyon, 184 makine taslağı), 77 uzman incelemesi bekleyen kaynak. `araclar/gameplay_inventory.py` Inventory HATA0. 305 İngilizce `.blo` ve 2 legacy suffix dosyası. `bigFont.bti` gerçek 504×1008 IA4, 24×24 hücre ve DOL’daki PPC P2DFont parser/lookup yapısı saptandı. 0x81AD..0x81B2 eşleme yuvaları boş ve 23.224 kaynak kaydında kullanılmamış; fakat aynı atlası kullanan 21×36 geometry başka bağlamda doğrulandığı için altı Türkçe glifin mevcut glifleri etkilemeden eklenmesi henüz kanıtlanmadı. Font/DOL ve ana oyun XML/çıktısı değiştirilmedi. Önceki 10 launcher hedefi aynı ve HATA0. Ana oyun metinleri taslaktır; cihaz testi ve güvenli glif çözümü bekliyor.

### İlk sınırlı ana oyun native BLO batch (30.12.2026)

- Kaynak P2DFont true ASCII harflerini kullanan doğal Türkçe 11 etiket (Kaydet/Kaydetme, Grup, Sil/Siliniyor..., Ses, Mesajlar, BAS, Terazi, Son, Geri) seçildi; Türkçe glifleri kaldırılmış metin kullanılmadı. 27 gerçek görünür veya aynı pano gölge kopyası ve kaynak arşivde birebir aynı 27 kopyası, toplam 54 fiziksel metin alanı. İngilizce sistem diline özgü 10 loose BLO ve aynı boyutta blo__eng.arc; diğer dört ana oyun yereli değiştirilmedi.
- Kaynak native BE16 byte length, metin ve var olan sıfır padding dışında hiçbir bayt değiştirilmedi. Yeni metin aynı 4 bayt hizalı kayıt sonuna sığar, ardından gelen pane/child opcode ve tüm arşiv üye adresleri/boyutları aynen; blo__eng.dir özgün dosya olarak kalır. Her pano için muhafazakâr tam glif hücresi genişliği + pozitif karakter aralığı ve kaynak yükseklik sınırı içinde sığma doğrulandı. Kaynak SHA ve loose/ARC aynı veri kontrolü, bağımsız özgün baytları geri koyma ve gerçek diskin FST yolları denetlendi.
- Düzenleme ana gameplay_blo.csv içindeki TR sütunundadır; gameplay_ascii_scope.csv yalnız güvenli kaynak kopya hedefleri/özgün SHA listesini tutar. gameplay_ascii.py ve gameplay_ascii_dogrula.py mevcut üretim/doğrulama zincirine bağlıdır. Önceki 10 ortak launcher/font dosyası birebir aynı; toplam **21 FST / 2.409.752 bayt, HATA 0**.
- Ana oyun fontu henüz tamamlanmadı. Özgün DOL'daki native P2DFont iki karakter lookup yolu, 599 tablo alanı ve 588 kanji girdisi toplam 882 glif alanını kullanır. Aynı bigFont.bti için 21×42 ve 21×36 farklı geometrili gerçek çağrılar bulundu; başka kullanımların mevcut glif/piksel alanı korunmadan donor/atlas değişimi yapılmadı. Mevcut altı Türkçe harfi barındırmayan ana oyun fontu ve diğer 434 adayı tamamlanmış saymıyoruz. DOL, font atlası, arşiv dizini, görsel/ses/müzik/video ve diğer yereller aynen; Wii/Dolphin çalışma zamanı testi yapılmadı.

### İkinci sınırlı ana oyun native BLO batch ve font ölçüm denetimi (30.12.2026)

- Sekiz ek doğal ASCII Türkçe etiket: Devam et, Toplam, Evet, iki farklı kaynak ses seçeneğinde Efekt sesi, Geride kalan, Tamamen dolu!, Mavi Pikmin bulunmuyor. Çeviri sözlüğünün beş TR satırı kaynak pano bütçesine göre doğal biçimde düzenlendi; diakritik silinmedi. Arşivde olmayan legacy data_m_org.blo içindeki Evet tasarım kopyası gerçek çalışma yolu kanıtlanmadığı için özgün kaldı.
- 33 yeni native pano + 33 arşiv kopyası, önceki 27 +27 ile toplam 60+60 fiziksel/19 benzersiz kaynak etiket. İkinci denetim özgün IA4 P2DFont marker satırı, sol/sağ boş sütun, advance ve bearing hesaplarını kaynak main.dol ve bigFont.bti SHA ile iki farklı gerçek 24×24 ve 24×28 geometri için tekrar hesaplar; iki geometride de muhafazakâr metin sınırı pano içine sığar. TextBox BE16 uzunluğu ve 4-byte hizalı footprint değişmedi. Bağımsız kaynak restorasyonunda diğer tüm byte'lar özgün, önceki arşiv ile karşılaştırıldığında yalnız 33 yeni kayıt içinde 335 bayt değişti.
- Ortak fontun native yapı denetimi: 599 alanlı 0x8140..0x8396 tablosu yanında 588 ayrı kanji kaydı GID294..881'e işaret ediyor. GameCoreSection.cpp içindeki 21×36 çağrısı (main.dol dosya ofseti 0x147650) gerçekten aynı bigFont.bti dosyasını yükler; 21×42 geometriye donor glifi eklemek diğer 24×28 kaynak hücrelerini etkileyebilir. Kaynak 504×1008 atlas, bu iki geometride hücre boyutları korunarak doğrudan yükseklik genişletmeye de elverişli değildir. Altı eksik Türkçe glifi kanıtsız eklemedik; hiçbir DOL/font/medya değişikliği yok. Bu nedenle kalan gerçek metinler kısmi durumdadır.
- Önceki 10 launcher payload değişmedi. 22 loose BLO + 1 aynı boyut source ARC + 10 launcher FST, toplam **33 hedef / 2.477.624 bayt, HATA 0**. Kaynak envanter HATA 0 (445 aday, 837 İngilizce kaynak referansı, 368 TR taslağı). Wii/Dolphin cihaz testi bekliyor.

### Üçüncü sınırlı ana oyun BLO etiket grubu (30.12.2026)

- Kaynak pano/metin bütçesiyle doğal ASCII Türkçe olarak 10 ayrı etiket eklendi: Filizler, Rekor, Yitik Pikmin, Bu uygun mu?, Kopya, Final Raporu, Toplam kaybedilen, Oyna, Ayarlar ve Rekor Puan. Diakritik kaldırma, yarım gölge/pano kopyası veya eşleşmeyen metin kullanılmadı. Her kaynak etiketin bütün native İngilizce kopyaları aynı şekilde düzenlendi.
- 39 yeni loose pano + 39 aynı arşiv kopyası. Her iki 24×24/24×28 gerçek gameplay font geometrisiyle genişlik/bearing kontrolü; özgün text uzunluğu, 4 bayt hizalı sonraki opcode ve padding korunur. Önceki Git blo__eng.arc ile yalnız 344 byte, tam olarak bu 39 yeni metin alanı içinde farklıdır; diğer tüm arşiv üyeleri/pano verisi aynı. Önceki launcher BMG/font payloadları birebir korunmuştur.
- Toplam 29 benzersiz etiket, 99 loose +99 arşiv kopyası; 26 loose BLO +1 aynı boyutta blo__eng.arc +10 launcher FST = **37 hedef / 2.490.488 B, HATA 0**. Ana gameplay fontunun birbirinden farklı gerçek iki geometrisi nedeniyle 6 Türkçe glif için kaynak güvenli yerleştirme henüz yok; font/DOL/medya değiştirilmedi. Wii/Dolphin testi bekliyor.

### Dördüncü ana oyun BLO etiket ve kaynak font yolu denetimi (30.12.2026)

- Kopya nereye? ve Dosya kopya edildi. etiketleri 4 loose +4 arşiv kopyasında kaynak pano/hizalama genişlik sınırları içinde yerelleştirildi. Önceki arşivden yalnızca bu 4 yeni metin alanı içinde 64 bayt fark; ilgisiz çıktılar birebir. Toplam 31 benzersiz etiket, 103 loose +103 arşiv kaydı; 37 FST /2.490.488 B, HATA 0.
- Kaynak J2D parser VA 0x80258584..0x802585e0 type2 için >=0xA0 Latin-1 baytını tek unsigned karakter olarak işler, VA 0x80253e7c /0x80253f58 boyut ve çizimde 256 altı kodın GID=kod-32 olduğunu gösterir. Kaynak 21x42 atlasındaki C7/E7/D6/F6/DC/FC glifleri gerçek ÇçÖöÜü; 21x36 geometride aynı ID’ler görsel olarak parçalanır. GameCoreSection+0x68 için VA0x8014be50 21x36 bigFont yüklemesi kesin; BLO panolarının bu bağlamda kullanılmadığı kaynakta henüz kanıtlanmadı. Altı eksik Türkçe glif için güvensiz alias, DOL veya atlas değişikliği yapılmadı. Kaynak envanter 23.224 fiziksel kayıt/445 aday HATA 0; medya aynen, cihaz testi bekliyor.

### Beşinci ana oyun BLO etiket grubu (31.12.2026)

- 11 yeni benzersiz kaynak metin: Kaydedildi., Pikmin adedi:, 1.–5. sıra etiketleri, iki farklı 100 Pikmin sınırı uyarısı, mavi Pikmin yok uyarısı ve dosya kaydetme hatası; 28 yeni loose + 28 birebir native arşiv kaydı. Doğal ASCII Türkçe kullanıldı; diakritik silinmedi. Üç tür kısa etiketin native 4 bayt kayıt sonunu koruması için sınırlı görünmez boşluk yerleştirildi (sıra pano örneklerinde özgün İtalyanca etiketler de boşluk içeriyor).
- Üretici ve bağımsız doğrulayıcı artık kaynak satır sayısı değişmeyen ASCII çok satırlı metinlerde her satırın gerçek iki P2DFont geometrisinde genişliğini, kaynak satır yüksekliği/aralığını, BE16 metin boyunu, 4 bayt hizalı opcode ve sıfır dolgusunu doğrular. Önceki arşivden yalnız 572 bayt farklı, tamamı 28 yeni native alan içinde; önceki etiketler, font ve launcher dosyaları birebir korundu.
- Toplam 42 benzersiz etiket, 131 loose + 131 arşiv fiziksel kayıt; 28 loose BLO + 1 aynı boyutlu arşiv + 10 launcher hedefi = **39 FST / 2.492.568 B, HATA 0**. Envanter 445 aday/837 İngilizce referans/23.224 gerçek kaynak kaydı HATA 0. Ana oyun fontunun 21×36 ve 21×42 farklı geometrisinde güvenli 6 eksik Türkçe glif ekleme hâlâ kanıtlanmadı; bu nedenle font/DOL, kaynak disk, medya ve diğer dil dosyaları değiştirilmedi. Wii/Dolphin cihaz testi bekliyor.

## Özgün dil kaynağı karşılaştırması

`ceviri/dil_karsilastirma.csv` launcher BMG'deki 137 özgün kaydı (EN, FR, DE, IT, ES) beş kaynakta aynı MID1 ID vektörüyle eşler; 685 fiziksel kayıt. UTF-16BE metin, NUL dahil uzunluk, native offset, INF1 ek alanı ve kontrol bloklarının tam bayt dizisi/konumu korunur. NL ve JP için bu launcher ve ana oyun yerel bankaları diskte bulunmaz.

`ceviri/dil_karsilastirma_blo.csv` tüm 11.743 özgün loose BLO metin kaydını ve 11.481 kanıtlanmış byte-identical arşiv kopyasının native konumunu (23.224 fiziksel toplam) saklar. Aynı dosya adı ve her iki dilde benzersiz native dört baytlı pano ID eşleşmesi ile 8.810 diğer dil kaydı EN'ye bağlandı; 364 tekrar eden pano ID, 135 eksik EN pano ve 43 eksik EN dosya kaydı ayrı durumlarla korunur ve bunlara uydurma EN/TR ataması yapılmaz. 2.391 EN kaynak kayıtları bağımsız kalır. Kaynak byte uzunluğu, raw hex, font, pano koordinatları, opcode/ESC konumu ve raw kontrol hex'i vardır; okunabilir sütunun yanında ham bayt alanı asıl kaynaktır. Legacy loose-only kayıtlar arşiv kopyası olarak gösterilmez. 1.547 gerçek FST kaynak dosyasının SHA-256 özeti ve boyutu `ceviri/dil_kaynaklari.json` içinde tutulur. Mevcut canonical tablolar, font, DOL, 39 yama dosyası ve XML birebir değişmeden kalmıştır.

`python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız manifestteki özgün dil kaynaklarını seçmeli okur; `--check` mevcut yerel kaynaklarla salt okunur denetim yapar. Ana oyun fontunun çözülmemiş geometrisine ve altı Türkçe glife dokunulmamıştır. Cihaz testi ayrı kapsamdır.

31.12.2026: ortak launcher fontunun altı gerçek native glif PNG girdisi `varliklar/launcher_font` altında saklandı; 5 yerel font birebir, HATA0. Ana oyun P2DFont iki farklı native geometri sorunu nedeniyle dokunulmadı.

### 31.12.2026 kaynak karşılaştırmalı redaksiyon

137 launcher MID1 kaydının ve mevcut native ASCII kapsamındaki 42 BLO etiketinin İngilizce ve gerçek DE/FR/IT/ES karşılıkları denetlendi. 27 launcher ifadesi ve 8 ASCII oyun etiketi düzenlendi; örn. `Dosya kopya edildi.` yerine `Kopyalama sona erdi.`, `Kopya nereye?` yerine `Hedef dosya?`. Launcher kontrol kodu/line count ve BLO iki native font geometrisindeki panel bütçesi/sonraki opcode korunur. BLO değişikliği 21 loose + aynı sayıda arşiv alanı içinde; beş launcher BMG yenilendi, font/DOL/XML ve diğer varlıklar birebir. Kaynak karşılaştırma tablolarında yalnız kanıtlanmış TR değerleri değişti; 137×5 ve 23.224 kaynak kayıtları yeniden doğrulandı. 39 FST / 2,492,568 B; native bağımsız HATA 0, cihaz testi yok. Ana oyun için çözülmemiş P2DFont geometrisi nedeniyle yeni kapsam/glif eklenmedi.

### Güncel oyun içi kapsam

İngilizce oyun dili seçilmelidir. gameplay_full.py, gameplay_blo.csv içindeki 434 dolu Türkçe kaydı 788 panele aktarır. 11 kayıt korunur. Makine çevirisi taslakları da dahildir. Önceki ASCII yöntemi artık varsayılan değildir.

bigFont.bti içindeki Latin-1 harflerine ek olarak @ $ * = | ^ hücreleri sırasıyla ğ Ğ ı İ ş Ş için kullanılır. Bu işaretler beş dilin BLO arşivlerinde bağımsız karakter olarak bulunmadı. DOL değişmez. Arşiv uzunlukları ve dizin konumları yeniden hesaplanır. 242 dosyalık pakette geri okuma ve kaynak karşılaştırması yapıldı. Dar panellerde yazı eni 11 piksele düşebilir. İkinci font geometrisi, arşiv yükleme ve görünüm cihazda sınanmadı.

01.01.2027: Kullanıcının 4 canonical çeviri düzenlemesi (46, 49, 52, 89) CSV SHA256 aynen korunarak 5 dilde 20 launcher BMG kaydına işlendi. 242 FST/3.237.208 B, 575 özgün glif +6 yeni, 434 oyun kaydı/788 panel; bağımsız HATA 0. Diğer 237 hedef ve XML byte-exact, cihaz testi yok.

## Bölge adı resimleri (02.01.2027)

`intro/eng_tex/map0…4.bti` içindeki İngilizce bölge adları `python -X utf8 -B araclar/bolge_adlari.py` ile
Türkçeleştirilir (Kristen ITC; özgün saydam harf görünümü üretilir, ğ ve ı gövde harflerden kurulur).
Oyunda henüz görülmedi.
