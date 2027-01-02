# WarioWare: Smooth Moves Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | WarioWare: Smooth Moves |
| Title ID | `RODP01` |
| Bölge | PAL |
| WBFS klasörü | `WarioWare - Smooth Moves [RODP01]` |
| Kaynak imaj | `E:\wbfs\WarioWare - Smooth Moves [RODP01]\RODP01.wbfs` (3340 MiB) |
| Veri dosyası sayısı | 1196 |
| Durum | Tamamlandı — `Stage/Msg/*.msg` 150 dosyada 26 konu Türkçe; `Common/Font.tplp` 7. görüntüye 9 Türkçe glif işlendi; 151 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | metin (txt/xml/json/ini): 154, BRRES kaynağı: 97, U8 arşivi (.arc): 17, CSV tablo: 4 |
| Dosya listesi | [`raporlar/dosya-listeleri/RODP01.txt`](../raporlar/dosya-listeleri/RODP01.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RODP01.xml` ve `riivolution/RODP01/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Metin:** `files/Stage/Msg/*.msg` (25 konu × 5–7 dil + `Tet_jp` = 150 dosya).
  - `ceviri/msg_tr.csv`: 26 satır; her dosyanın 2 paragrafı (`EN`/`TR`, boş satırla ayrılmış) çevrildi. Çeviri Google Translate üzerinden paragraf bazında yapılıp değerler düzenlendi.
  - `araclar/yama_uret.py` metni 32 sütuna sarar; `<speed cost=0>`, `<wait v=...>`, `<br>`, `<end>` etiketlerini üretir; Türkçe harfleri `<code v=0x..>` etiketlerine çevirir. 150 dosyanın tamamı aynı Türkçe içerikle yazıldı.
- **Font:** `files/Common/Font.tplp` (özel LZSS + TPL, 8 I4 görüntü).
  - LZSS: `0x10` + 24-bit LE boyut; bayrak biti 0 = literal, 1 = eşleşme (`len=(u16>>12)+3`, `disp=(u16&0xFFF)+1`, MSB-first). Yama literal-only yeniden paketlendi (1.621.156 bayt).
  - Görüntü 7 (1024×320, 32×32 hücre): `<code v=0xNN>` batı dilleri için hücre `NN + 0x37` (0xC0→247 … 0xD5→268); `0x11`→269 (`ß`).
  - Kullanılmayan kod/hücreler: `C0`→Ç, `C1`→Ö, `C2`→Ü, `C3`→ğ, `C5`→Ğ, `C6`→ı, `C7`→İ, `C8`→ş, `C9`→Ş. `C4`=ç, `D1`=ö, `D5`=ü zaten mevcut.
  - Ç/Ö/Ü mevcut büyük harf gliflerinden kopyalandı; ğ/Ğ `g`/`G` + breve, ı `i` noktasız, İ `Ï` tek nokta, ş/Ş `s`/`S` + ç/Ç çengeli.
- **Yama:** `yama/riivolution/RODP01.xml` + `files/Common/Font.tplp` + 150 `.msg` = **151 dosya** (~1,64 MB).
- **Doğrulama:** 150 `.msg` dosyası; kullanılan kodlar (C1,C3,C4,C6,C8,D1,D5) geçerli glif hücrelerine gidiyor; 12 Türkçe/latin glif hücresi dolu; Font.tplp LZ açılıp TPL 1.441.024 bayt olarak doğrulandı; XML 151 dosya listeliyor. `araclar/yama_uret.py` ile yeniden üretilebilir.
- **Test edilmedi** (Dolphin/gerçek cihaz).

### 30.12.2026 – redaksiyon ve native CRLF düzeltmesi

26 iki paragraflı konu, özgün İngilizce/Japonca MSG ile kaynak etiketlerini ayıklayıp karşılaştırarak denetlendi. 15 TR konu metni doğal Türkçe ve şakaların bağlamsal anlamı açısından iyileştirildi; yön, el, kumanda tutuşu, konu anahtarları ve kaynak sütunlar değişmedi. 89 fiziksel dil kopyasında içerik değişti.

150 özgün MSG dosyasının tüm satır sonları CRLF; dördü son `<end>` etiketinden sonra satır sonu taşımıyor. Mevcut üreticinin çıkışı da CRLF (son satır dahil). Git daha önce 150 MSG’yi LF’ye dönüştürmüş; oyun köküne `yama/riivolution/RODP01/files/**/*.msg -text -diff` kuralı eklendi. 61 dosyada sadece native satır sonu düzeltildi, diğer 89 dosyada hem içerik hem CRLF düzeldi. Kural yama dizini dışında olduğundan XML hedeflerine dahil olmaz.

Yeni bağımsız `python -X utf8 -B araclar/dogrula.py` kaynak/CSV eşleşmesini, 150 özgün ve çıktı CRLF biçimini, iki paragrafı, 2.968 native kelime/bekleme etiketini, 32 sütun sınırını, 9 değiştirilen glif hücresinin haricindeki font baytlarını ve XML/FST yollarını doğrular. **151 hedef / 1.718.881 bayt, HATA 0.** Font.tplp öncekiyle aynı; ses, müzik, video değiştirilmedi. Fiziksel Wii/Dolphin testi bekliyor.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek FST'deki 150 özgün Stage/Msg scriptini 26 dosya adı konusu ve native locale sonekiyle eşler. us/de/es/fr/it her biri 25 dosya, jp 24, Cho_fe ayrı bir fiziksel kaynak varyantı; Hollanda yok. Cho_fe ile Cho_us görüntü metni native etiket ve boşluklar ayıklandığında aynı olsa da özgün byte dizileri farklıdır, fe için uydurma dil adı kullanılmaz. İki Japonca kaynak dosyası yoktur; Tet yalnız jp kaynaklı ayrı konudur. Her eksik konu/locale ayrı işaretlenir. Canonical kaynak sütununun özgün scriptle eşleşmesi doğrulanmıştır; mevcut EN/TR aynen korunur.

Bütün kaynak scriptler raw hex, gerçek FST adı, byte-exact geri dönüş sağlayan UTF-8 (122 dosya) veya CP932 fallback (28 dosya), özgün CRLF ve son-satır durumuyla saklanır. 7.627 özgün native etiketin byte ofseti/hex değeri korunur; KobL_es kaynağındaki özgün birleşik <br<wait...> etiketi aynen işaretlenir, düzeltilmez. `ceviri/dil_kaynaklari.json` tüm özgün SHA-256 değerlerini belgeler. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` seçmeli 150 özgün MSG'yi yeniden okuyup tablosunu üretir; `--check` mevcut kaynakla salt okunur doğrular. Önceki çeviri, 151 yama dosyası/XML, font ve medya bileşenleri değiştirilmedi.

31.12.2026: varliklar/font/ içinde mevcut 9 native TPL I4 hücresinin 32×32 düzenlenebilir PGM maskesi; kaynak paket/atlas SHA, gerçek kod/hücre/ROI, sabit metrik ve donor kaynak özeti planlı. Normal üretici maskeleri kullanır; önceki 1.621.156 B Font.tplp byte-exact, tam 151 FST HATA 0, DIL HATA0. Kaynak/yama/çeviri ve medya değişmedi.

01.01.2027: 26/26 canonical konu (52 paragraf) tek tek EN/TR ve Japonca asli kaynakla okundu. FR/DE/IT/ES/JP karşılaştırmasıyla 4 satırdaki 3 ayrı ifadeyi (beklenmedik yumruk, kanal kanal gezmek, sosyete servis şakası) doğal Türkçeleştirdik. 24 değişen fiziksel dil MSG; diğer 126 MSG, Font.tplp, XML ve kaynak SHA byte-exact. DIL HATA0 150 özgün script/7.627 etiket; native HATA0 150 CRLF MSG/26 konu/32 sütun/9 glif/151 FST 1.719.031 B. Cihaz testi yok.

### 02.01.2027 – program içi metinler (main.dol)

`.msg` dosyaları yalnız form açıklamalarıdır. Hikâye anlatısı, karakter konuşmaları, menüler, bina ve oyun adları, mikro oyun komutları, albüm şarkıları, Mii ve hata iletileri `main.dol` içindedir (önceki "Tamamlandı" durumu bunları kapsamıyordu). Her metin yedi işaretçili tablodadır: `[JP, EN, FR, DE, IT, ES, EN-US]`.

- `ceviri/program_metni.csv`: 1.598 metin (EN/TR). `“ 【 】 ・ ～ ★ ’` oyunun çift baytlı işaretleri, `{xx}` denetim baytıdır.
- `araclar/program_metni.py`: tabloları bulur, Türkçeyi Batı dillerinin kapladığı yere yazar, 1–6. işaretçileri oraya çevirir; koddan doğrudan başvurulan metinlerin üstüne yazmaz. Çıktı: `yama/riivolution/RODP01_metin/*.bin` ve XML'deki `<memory>` satırları (özgün bayt denetimli).
- `araclar/font_sayfalar.py`: bu metinler `Font.tplp` 0–4. sayfalarından çizilir; 9 Türkçe glif bu sayfalara da üretilir (1 ve 3 kontur eşidir).

Sınama: Dolphin'de açılış anlatısı Türkçe ve harfleri doğru görüldü. Otomatik girdi başlık ekranını geçemediği için menü ve konuşma ekranları oyunda henüz görülmedi; satır taşması olabilecek yerler elle oynanarak denetlenmeli.
