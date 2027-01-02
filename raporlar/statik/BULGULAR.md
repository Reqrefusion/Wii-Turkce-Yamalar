# Statik taramadan çıkan, elle doğrulanmış açıklar

Tek tek `.tsv` raporları ham sonuçtur; içlerinde geliştirici notu ve kullanılmayan dil kopyası da
vardır. Burada yalnız açılıp bakılmış olanlar yazılır.

| Oyun | Bulgu | Durum |
|---|---|---|
| RKMP5D Armageddon | Konquest (hikâye) diyalogları `art/<bölüm>.ssf` içindeki `string_list` tablolarında: en az 12 dosya, 60 tablo, 7.852 benzersiz dize (3.732'si cümle), ~292 bin karakter İngilizce. `screen_engine.ssf` ve yamalı 6 arşiv hariç sayıldı. İç içe arşivler ayrıca bakılmalı. | Çevrildi (Konquest diyalogları, karakter yaratma, kopya tablolar); oyun içinde denenmedi |
| S5TPAF Ben 10 Omniverse | `.et`, `.rgn`, `.map` içindeki İngilizce, geliştirici açıklaması; oyuncuya gösterilmiyor gibi (oyunda doğrulanmadı). | İş yok |
| SAVX5G Alvin | Yamasız `.dat` dosyaları başka dillerin ve PC/US sürümünün kopyaları; `_EN` dosyaları yamalı. | İş yok |
| RDKE01 Donkey Kong Barrel Blast | `data/text/*Arc.dat` (9 arşiv: eğitim, duraklatma, yarış sonu) özgün İngilizce `.bin` kopyalarını taşıyordu. | **Düzeltildi** (`araclar/rdke01_arsiv.py`); oyun içinde o ekranlar görülmedi |
| RTAE41 H.A.W.X. 2 | `data/movies/**/*.srt` video altyazıları (210 dosyada 8.990 satır, Fransızca/Almanca vb. kopyalar dahil) ve `data/missions/**/*.ccd` içindeki telsiz konuşmaları. Yalnız `english.ccd` yamalı. | Çevrilmedi |
| R2KP54 Don King Boxing | `GP_Data/.../MasterPundit.xml` (357 `<TEXT>`) ve `videos/**/*.srt` (159 dosya). | Çevrilmedi |
| R2KP54 Don King Boxing | `Package/gpdata.pak` özgün `MasterCommentary.xml`'in birebir kopyasını içeriyor; oyun paketten okuyorsa spiker çevirisi görünmez. | Doğrulanmadı |
| R7GPAF Dragon Ball | `B_ENG/EVNT/MessageFunc.cnut` içinde İngilizce konuşma satırları (~335 parça). Oyunda gösterildiği doğrulanmadı. | Çevrilmedi |
| S7DP52 Angry Birds Star Wars | `Data/localization/eula_wii_en.txt` (kullanıcı sözleşmesi, 66 KB). | Çevrilmedi |
| R22P01, R6OP78, R49P01, RFEP01 | Bakılan dosyalar yanlış alarm: başka dil kopyası, geliştirici notu, jenerik ya da dolgu verisi. | İş yok sayıldı |

## Zelda denetimi (2027-01-01)

- SOUP01 ve RZDP01'in resim dokuları döküldü; THP videolarının her birinden 4 kare bakıldı, yazı görülmedi.
- HOME uyarıları, MotionPlus videoları ve TP'nin 60 Hz / "bir tuşa basın" görselleri `*_sistem.xml` katmanında Türkçe.
- Ana XML ile sistem XML'i aynı dosyaları yamalıyordu (SOUP01 2, RZDP01 3 dosya); ana XML'deki kopyalar kaldırıldı. Denetim: `python -X utf8 araclar/xml_cakisma.py`.
- `dolphin_test.py` artık `<ID6>_*.xml` yamalarını da yüklüyor. İki oyun 60 sn açıldı (kayış ekranı Türkçe).
- İngilizce kalan: Skyward Sword "Game Over" (`GameOver.arc/tr_gameOver_08`) ve "The End" (`endFinish_03.arc/th_fin_06-07`). Oyunun yazı tipi ve bakılan dafont sonuçları yeterince benzemediği için değiştirilmedi.

## Dolphin'de görülen font hatası (giderildi, 02.01.2027)

- ABBA dil seçiminde `İ`, Michael Jackson açılışında `ş` yerine `!` çiziliyordu. Bu yazılar `.bf` içindeki Jade fontundan geliyor; `araclar/jade_font_tr.py` eksik harfleri ekliyor. İki oyun Dolphin'de doğrulandı, release paketleri yenilendi.
- Michael Jackson açılışındaki sözcük sırası ve ABBA dil seçimindeki "SVENSKKA" düzeltildi (aşağıda).

## Açık: main.dol içine gömülü kaynaklar (02.01.2027)

- **S7DP52 (Angry Birds Star Wars):** açılıştaki kayıt uyarısında ğ ı ş yerine ? çiziliyor, "Create Save Data" penceresi ve bilek kayışı resimleri İngilizce. Bunlar diskteki .fnt/.xlc dosyalarından değil, main.dol içindeki gömülü XPK arşivinden (font_embedded, Text_EU_Wii_Embedded.xlc, strap*.xgt) geliyor. Denendi: diskteki fontta Š harfini değiştirmek bu ekranı etkilemedi. Arşiv sıkıştırması henüz çözülmedi.

## Açılmamış oyunların Dolphin turu (02.01.2027)

Her oyunun yalnız ilk 75 saniyesi görüldü; menü ve hikâye içi taranmadı. Tur sürüyor.

- **Giderildi:** Crash 2008 (RC8E7D) açılış ekranında "ı" boş çıkıyordu; ekran `main.dol` içindeki gömülü fontu kullanıyor (`araclar/dol_font.py`).
- **Açık, bozuk yazı:** Medal of Honor Vanguard (RMVE69) başlıkta "HERHANG BR TUA BAS"; Medal of Honor Heroes 2 (RM2E69) alt yazılarda "?".
- **Açık, İngilizce resim:** Wii Zapper ekranı (RVYP52, RJAP52, SAJP52, RZJP69, RGSP8P, RM2E69); bilek kayışı ekranı (RBBP99, SAVX5G, SF8P01, SERP4Q, RLGP64, RM4P41, RMVE69, RNSE69, RZJP69); "Nunchuk gerekli" (RMVE69, RZZP8P).
- **Açık, İngilizce başlangıç metni:** Bomberman Land "PRESS THE A BUTTON"; LEGO Star Wars "Press A to START"; Monster 4x4 bilgi ekranı; MadWorld "PRESS A".

### Turun kalan oyunları (02.01.2027)

- **Bozuk yazı tipi:** RVVP78 (Türkçe harfler boş), SNHE69 (ı/ş yerine `#`), R7GPAF, RM2E69.
- **İngilizce metin:** STKE08 ("There is no Save Data."), RTZP08 ("Press A Button"), RSVP8P (kumanda uyarısı), RZZP8P (Nunchuk uyarısı, "PRESS A").
- **İngilizce bileklik kayışı ekranı:** RSVP8P, RVVP78, SAVX5G, SERP4Q, SF8P01, SNHE69, STKE08.
- **İngilizce Wii Zapper ekranı:** RZJP69, SAJP52, RVYP52.
- **Düzeltildi:** RMVE69 açılış ekranı; SOUP01 sistem yamasının hizasız 17 parçası (ekranda ayrıca denenmedi).

### 02.01.2027 sonunda durum

- **Düzeltildi, Dolphin'de görüldü:** RMVE69 (harfler, kayış, Nunchuk), RVVP78 (harfler), SNHE69 (harfler), RC8E7D (harfler), RM4P41 ve RLGP64 (kayış).
- **Bozuk yazı tipi:** R7GPAF ve RM2E69 düzeltildi, Dolphin'de görüldü. R7GPAF'de açılıştaki kayıt sorusu betikli tuşlarla da geçilemedi (yamasız oyunda da aynı); sonraki ekranlar denenmedi.
- **İngilizce kayış ekranı, açık:** RSVP8P, RVVP78, SAVX5G, SERP4Q, SF8P01, SNHE69, STKE08, R7PP01, R8PP01, RWLP01, RDKE01, R2KP54, RBBP99, RNSE69, RZJP69. Her birinin doku biçimi ayrı.
- **Sonradan düzeltildi, Dolphin'de görüldü:** RSPP01 ve RHAP01 (kayış ekranı `main.dol` içindeki Yaz0'lu `strap.arc`).
- **Sonradan düzeltildi:** RM2E69 kayış ve Wii Zapper ekranları (Dolphin'de görüldü). R7GPAF'in kayış ekranı hâlâ İngilizce; dosyası henüz bulunamadı.
- R8PP01, RWLP01 ve RDKE01'de görsel henüz bulunamadı: tarananlar arasında kayış dokusu çıkmadı.
- **Diğer İngilizce, açık:** STKE08 kayıt uyarısı, RTZP08 "Press A Button", RSVP8P kumanda uyarısı, RZZP8P Nunchuk uyarısı, Wii Zapper ekranları (RZJP69, SAJP52, RVYP52), RMVE69 "LOADING".

### Kayış ekranlarında son durum (02.01.2027, akşam)

Yukarıdaki "açık" kayış listeleri eskidir. Kayış commit'i olmayan oyunlar tek tek açılıp kontrol edildi;
Carbon, ProStreet, Hot Pursuit, Cars 2 ve üç Lernerfolg oyunu eklendi.
Açık kalan tek kayış ekranı **RJ2E52**: ekranlar Bink video (`strap640_eng.bik`) içinde, elde Bink kodlayıcı yok.

## Güncel durum (02.01.2027, son tur)

Yukarıdaki tabloda ve tur notlarında "açık" görünen Don King Boxing, Angry Birds, Sonic Unleashed,
H.A.W.X. 2 altyazıları, Donkey Kong ve kayış ekranları sonradan tamamlandı. Aşağıdaki liste günceldir.

Bu turda eklenenler (oyun içi menülerde görülmedi, yalnız açılış denendi):

| Oyun | İş |
|---|---|
| Zack & Wiki (RTZP08) | 173 arayüz resim yazısı |
| Dragon Ball (R7GPAF) | 69 menü, bölüm adı ve dövüş resim yazısı |
| Smash Bros. Brawl (RSBP01) | `menu/*.brres` içindeki başlık ve sonuç yazıları, ödül metinleri |
| FlingSmash (R22P01) | GREAT!/GOOD/BAD |
| Pikmin, MOH Vanguard, Just Dance 2020 | bozuk/İngilizce kalan satırlar |

Sonraki turda eklenenler:

| Oyun | İş | Dolphin |
|---|---|---|
| MadWorld (RZZP8P) | Yükleme/dövüş başlıkları, dövüş göstergesi, duraklatma ve ayar menüleri, başlık ekranı, ana menü ve bölüm adları, Nunchuk uyarısı, "PRESS A" | Nunchuk uyarısı ve "BASIN A" görüldü; menüler ve dövüş içi görülmedi |
| Bomberman Land (RBBP99) | "A DÜĞMESİNE BAS", "ATLA", "YÜKLENİYOR", "İptal", "Karakterler" | "A DÜĞMESİNE BAS" ve "YÜKLENİYOR" görüldü |
| Cars Race-O-Rama | Açılıştaki yasal metin | görüldü |

Giderilen yama hatası: MadWorld'de iki parça satırında `resize="false"` yoktu; `core2_us.dat` ve
`subscr000_us.idd` parçanın bittiği yerden kesiliyordu. Bütün oyunların XML'leri disk boylarıyla
karşılaştırıldı, başka kesilen dosya çıkmadı.

Doğrulayıcılar: RE4, Smash `arc_dogrula.py`, MOH `dogrula.py` ve Just Dance (SDNP41) HATA 0 veriyor.
Öteki Just Dance ve ABBA doğrulayıcıları büyük kaynak paketleri istediği için çalıştırılmadı.

Açık kalanlar:

- **RJ2E52 kayış ekranı:** Bink video; kodlayıcı (RAD Video Tools) kurulmadan değiştirilemiyor.
- **Resim yazısı:** MadWorld mücadele modu adları (ROCKET REAMER, MAN DARTS vb.; özel ad sayıldı); RKMP5D kumanda ekranı (dil etiketleri çizimin
  üstüne biniyor); Bomberman oyun içi grafikleri; RE4 kılavuz fotoğraflarının içindeki küçük oyun arayüzü yazıları; Cars Race-O-Rama
  küçük "LOADING" simgesi (dosyası bulunamadı).
- **Kaynağı bulunamadı:** STKE08 "There is no Save Data." ve GameCube kumandası uyarısı. `main.dol` ile
  `fpack` altındaki menu, cmn, game, mini, tcg, eft, story, stg, gallary, chr üyeleri arandı; yalnız chrtex
  (karakter dokuları) aranmadı.
- **Benzer yazı tipi bulunamadığı için:** Skyward Sword "Game Over"/"The End", WarioWare "Yummy!",
  Nintendogs sözcükleri.
- **Yasal metin resimleri:** Rampage'de logo ve fikrî mülkiyet bildirimi çizimleri özgün.
- **Ekranda denenmedi:** ABBA ve Michael Jackson düzeltmelerini içeren S2EP41 ve SMOY41 release paketleri.
- **Kullanılmayan metin:** SAJP52 ve S2EP41 `main.dol` içindeki PC/SDK dizeleri yamalanmadı.

## 2027-01-02: resim yazıları

| Oyun | Çevrildi | Eksik / bırakıldı (neden) |
|---|---|---|
| FlingSmash | Miss, Time Up, The End | — |
| Wii Sports Resort, Wii Sports, Wii Play, Wii Fit Plus | HOME menüsü ve skor bildirimleri (`araclar/home_menu_resim.py`) | Strike, Spare (metin çevirisiyle aynı); ekranda denenmedi |
| Mario & Sonic Olimpiyatları | 54 menü/talimat dokusu + 79 Mario tarzı başlık | Oyun ve mağaza logoları, PRESS A+B, GC Version, 1-4 players; yalnız açılış Dolphin'de görüldü |
| Medal of Honor Vanguard | Yükleme ekranındaki "LOADING" → "YÜKLENİYOR" | Ekranda denenmedi |
| MadWorld | Arayüz atlasındaki 22 soru ve menü kutusu | Kesik uçlu başlık yazıları (NOW LOADING, FINISH, bölüm ve mod adları): yeterince benzer yazı tipi yok. Kutular oyunda görülmedi, yalnız açılış denendi |
| Pandora's Tower | Başlık ekranı daha önce | "Game Over": dafont korku kategorisinin ilk sayfasında yeterince benzer yazı tipi yok; özgün bırakıldı |
| MadWorld (küçük font) | BEST/TIME/HIGH/KILL/SCORE/HARD/YES/CANCEL sözcükleri ve RANDOM → "RASTGELE" | Menüler oyunda görülmedi, yalnız açılış denendi |
| Resident Evil 4 | 19 oyun kılavuzu sayfası ve bölüm kartı (`araclar/resim_el.py`); sonuç ekranı, dükkân düğmeleri, "sıradaki bölüm" şeridi, görev başlangıcı ve kamera ipuçları (`araclar/etiket_el.py`) | STEREO ve Dolby adları özgün; ekranda denenmedi |
