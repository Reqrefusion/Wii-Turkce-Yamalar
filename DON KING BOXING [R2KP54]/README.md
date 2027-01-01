# Don King Boxing Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Don King Boxing |
| Title ID | `R2KP54` |
| Bölge | PAL |
| WBFS klasörü | `DON KING BOXING [R2KP54]` |
| Kaynak imaj | `E:\wbfs\DON KING BOXING [R2KP54]\R2KP54.wbfs` (2390 MiB) |
| Durum | Tamamlandı — iki XML metin dosyası (2355 tekil metin) Türkçeleştirildi; font CP1252 yedek glifleriyle Türkçe; Riivolution yaması hazır. |
| Aday dosyalar | metin/XML/CSV: 817, BRFNT: 1 |
<!-- OTOMATİK:SON -->

## Durum

- `English-Ingame.xml` (1662 `<contents>` metni) ve `MasterCommentary.xml` (1552 `<TEXT>` yorumu)
  CP1252 yapısı korunarak çevrildi; `[BOXERA]` gibi etiketler korundu.
- Çeviri makine destekli üretildi; 2355 tekil metin çevrildi.
- 8-bit XML dosyalarında Türkçe harfler CP1252 yedek glifleriyle taşınır:
  `ğ→¦`, `Ğ→¨`, `ı→¡`, `İ→¢`, `ş→£`, `Ş→¥`.
- `WiiBitmapFontType1.brfnt` içindeki yedek glif yuvaları Türkçe gliflerle değiştirildi.
- **Riivolution yaması:** `yama/riivolution/R2KP54.xml` + 2 XML + 1 font = **3 dosya, ~4,93 MB**.
- **Doğrulama:** XML'de 3 dosya mevcut, eksik yok; yedek glifler metinlerde ve fontta doğrulandı.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## 27.12.2026 — Yeniden üretim ve metin biçimi onarımı
- İki özgün CP1252 XML'den ve mevcut Türkçe yamadan `ceviri/boxing.csv` altında 3214 düzenlenebilir kayıt geri kazanıldı. 3157 çalışma zamanı metni kaynak metinden farklı.
- Eksik `\n` belirteçleri olan 49 benzersiz satır (83 kayıt) yeniden çevrildi; toplam 100 kayıt düzeltildi. Sıfır genişlikli karakterlerin `??` olarak bozulması temizlendi. Tam redaksiyon ayrıca sürüyor.
- `araclar/yama_uret.py` artık çevrim içi makine çevirisi veya geçici önbellek gerektirmez; CSV, kaynak sıra ve kontrol kodlarını doğrulayarak üç yama dosyasını atomik günceller.
- Altı CP1252 yedek koduna gerçek Türkçe glif ve metrik kopyalandı; kullanılan kaynak glifleri korunur. `araclar/dogrula.py`: **HATA 0**, 3214 mesaj, 3157 değişiklik, altı alias glifi; cihaz testi yapılmadı.

31.12.2026: Özgün English-Ingame.xml 61ea90b2eaa218829686023493fafd0ff0fc6500a1b1c0864e185ef4eee00891 SHA256 kaynağında 25 gerçek EF BF BD (U+FFFD) dizisi bulunuyor; CP1252 okuma bunları ï¿½ olarak gösterir. 14 ad satırındaki 20 bozuk karakter, özgün CP1252 stats.xml ad alanları (CHAVEZJR, JLCASTILLO, JOANGUZMAN, JULIODIAZ, JUANMARQUEZ, PONCEDELEON) ve aynı İspanyolca pequeño sözcüğünün UTF16 kaynak yazımıyla düzeltildi. JUANDIAZ ad alanı boş, ancak DÍAZ soyadı JULIODIAZ özgün adında doğrulandı. Orijinal CSV EN kaynak alanları, XML kapsayıcıları ve kontrol kodları birebir korunur; mevcut RFNT fontunda é/á/í/ñ/ó glifleri özgündür. 210,818,1072,1326,1561 kayıtlarındaki 5 kayıp noktalama karakterinin özgün işareti kaynakta da kayıp, bunlar tahmin edilmedi. Cihaz testi yapılmadı.

## Özgün dil kaynakları (31.12.2026)

ceviri/dil_karsilastirma.csv gerçek _Res/Language English/French/German/Italian/Mexican/Spanish.txt bankalarını özgün benzersiz # anahtarı ile eşler: 2.353 kimlik, 14.118 fiziksel kayıt. Kaynak biçimi iki byte BE kayıt sayısı ve her kayıt için dört NUL-sonlu UTF-16BE alanı (anahtar, özgün sayısal alan, metin, boş dördüncü alan) + özgün kapanış NUL sözcüğüdür. Kaynak sayısal alan, yerel metin ve gerçek kontrol belirteçleri saklanır. Mexican ayrı kaynak varyantı olarak korunur. ChineseNames.txt FST envanterinde vardır fakat yerel çıkarılmış kaynaklar arasında yoktur; bağımsız isim bankası olarak kaynak erişimi bekler, doğrulanmamış Çince dil bankası sayılmaz.

ceviri/dil_karsilastirma_fiziksel.csv bütün kaynak locale kayıtlarının ham UTF-16BE byte dizisi, alan byte ofsetleri ve marker konum/hex bilgilerini saklar. ceviri/dil_xml_fiziksel.csv mevcut 3.214 bağımsız CP1252 XML metnini ayrı native BANK/BUCKET ordinal + ID ve LINE ID ile kaydeder. English-Ingame BANK kimlikleri benzersizdir; MasterCommentary BUCKET ID tekrarlarından dolayı fiziksel bucket ordinal kimliği korunur. XML metni ve _Res/Language anahtarları arasında doğrulanmamış eşleme yapılmaz. XML wrapper aralıkları özgün yerel kaynak SHA ile denetlenir, XML metin ham byte alanları ve mevcut TR değerleri saklanır. ceviri/dil_kaynaklari.json kaynak envanteri, özgün dosya SHA, başlık/sonlandırma ve wrapper aralığı hash bilgilerini içerir. Kayıpsız yeniden kurulum altı özgün locale bankasının ve iki bağımsız XML kaynağının tüm byte değerlerini doğrular.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur denetim. 3 yama, XML ve canonical boxing.csv SHA256 birebir; hiçbir yeni locale yamaya eklenmedi. Font, ses, müzik ve video değişmedi.

31.12.2026: varliklar/font/ içinde mevcut altı gerçek Türkçe glifin düzenlenebilir 30×36 native I4 PGM maskesi, altı CP1252 alias için aynı maske/metrik (12 fiziksel hücre). Kaynak SHA, native GID/ROI/CWDH, byte alias ve önceki kullanılmayan CMAP eşlemeleri planlı. Üretici maskeleri varsayılan kullanır; eski 4.571.612 B RFNT ve iki XML payload byte-exact. 24 fiziksel blok/21 finite CMAP zinciri ve tüm hedef dışı atlas/metrik, tam HATA 0, DIL HATA0. Kaynak/yama/çeviri/medya değişmedi.

31.12.2026: Dil kalitesi denetimi; 170 benzersiz kaynak ifade/201 fiziksel Türkçe kayıt yeniden düzenlendi. Boks spiker ve antrenör dilinde gerçek terim/özne/yön hataları düzeltildi (kanca→kroşe, gol atma→yumruğun isabeti, heteroseksüel→direkt yumruk, üst kat→başa; 5 kayıp kaynak noktalama yerinde doğal Türkçe noktalama, özgün kayıp işaret uydurulmadı). Altı özgün dil bankası kontrol edildi; ilgili English-Ingame/MasterCommentary kayıtlarına doğrulanmış anahtar eşlemesi bulunmadığından başka dil satırı icat edilmedi. 201 kaynak XML TR karşılaştırma alanı güncellendi; diğer kaynak hücreleri, kontrol kodları, font ve XML şablonu aynen. HATA0 3214 XML/3165 TR, 14.118 özgün çok dilli kayıt ve 6 gerçek alias glifi. Cihaz testi bekliyor.
