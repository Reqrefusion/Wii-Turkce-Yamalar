# Mevcut Türkçe Yama Araştırması

Tarih: 26 Aralık 2026

## patriotsceviri.com.tr

- `https://www.patriotsceviri.com.tr/yamalar.json` indirildi (176 kayıt).
- Platform dağılımı: PC 118, 3DS 11, PS2 9, PS1 8, PSP 8, Switch 7, GBA 6, DS 6, NES 3, GameCube 3,
  PS3 3, SNES 3, GBC 2, PS4 1, Wii U 1. **Wii platformunda kayıt yok.**
- İlgili görünen kayıtlar:
  - *The Legend of Zelda: Twilight Princess* → yalnızca **PC / GameCube** (Wii sürümü değil), ISO-Patch.
  - *Xenoblade Chronicles Definitive Edition* → yalnızca **PC / Switch** (Wii sürümü değil).
  - *The Legend of Zelda: Wind Waker* → **Wii U**.
- Bu nedenle kütüphanedeki Wii oyunları için doğrudan kullanılabilir bir yama yok; çevirilere
  kendi tablolarımızla devam ediliyor.

## Genel arama

- "Wii Türkçe yama" aramalarında indirilebilir, Wii'ye özel ve güncel bir Türkçe yama paketi
  bulunamadı (forumlarda Wii için Türkçe yama bulunmadığı belirtiliyor; bazı Wii U / Switch / PC
  çevirileri var).
- Sonuç: tüm Wii oyunları için çeviriler bu depoda sıfırdan üretiliyor. Başka bir yama kaynağı
  bulunursa `ceviri/` tablolarına aktarılabilir.

## Kaynak

- Ham veri: `%TEMP%\opencode\wii\patriots_yamalar.json` (geçici; repoya eklenmedi).

## Patriots paketlerinin incelenmesi (26 Aralık 2026)

- **Twilight Princess** paketi (patriots_tp.zip, 3,99 MB) indirildi ve açıldı: içinde
  TurkceYama.xdelta (3,7 MB), xdelta3.exe, Kurulum.bat, Beni_Oku.txt var.
  Beni_Oku'ya göre yama **GameCube PAL (GZ2P01)** ISO'suna yöneliktir; Wii sürümü
  (RZDP01) için doğrudan uygulanamaz. Paket metin tablosu değil ISO farkı (xdelta) içeriyor.
- **Xenoblade Chronicles Definitive Edition** paketleri PC (Monado) ve Switch (Atmosphère)
  romfs içindir; Wii sürümü (SX4E01) için değil. Boyut ~121-133 MB olduğundan indirilmedi.
- Sonuç: bu paketler Wii kütüphanesindeki oyunlara doğrudan uygulanamıyor; çeviriler
  kendi ceviri/ tablolarımızla üretilmeye devam ediyor. İleride GC/Wii metin biçimleri
  eşlenirse Twilight Princess metinleri referans olarak kullanılabilir.

## Patriots paket içerikleri (detaylı inceleme)

### Twilight Princess (GameCube PAL, GZ2P01)
- RAR içeriği: Beni_Oku.txt, Kurulum.bat, TurkceYama.xdelta (3,7 MB, VCDIFF), xdelta3.exe.
- TurkceYama.xdelta ikili bir ISO farkıdır; içinde okunabilir Türkçe metin tablosu yoktur
  (VCDIFF talimatları + sıkıştırılmış/binary literal baytlar). Yamanın çalışması için
  GameCube PAL ISO'sunun (1,35 GB, GZ2P01) birebir olması gerekir; depodaki Wii sürümü
  (RZDP01) için kullanılamaz.

### Xenoblade Chronicles Definitive Edition (Switch)
- Paket (126,9 MB RAR) geçici dizine indirildi ve açıldı (159 MB, 353 dosya):
  
omfs/bdat/gb/ altında 60 adet .bdat mesaj/veri tablosu, 
omfs/menu/ altında
  275 .wilay görseli, 9 .wisty, 7 .wifnt (Switch fontu) ve 2 .crt künye dosyası.
- .bdat dosyaları düz metin değil (sıkıştırılmış/özel kodlanmış); UTF-8/UTF-16 Türkçe
  arama anlamsız bayt dizileri döndürdü, okunabilir Türkçe metin bulunamadı. Ayrıca
  paket Switch Definitive Edition içindir, depodaki Wii sürümü (SX4E01) için değil.
- Sonuç: iki paket de hazır Türkçe metin tablosu olarak kullanılamıyor; indirilen geçici
  dosyalar disk tasarrufu için silindi.


## RK5P01 — Kirby's Epic Yarn (GFMC/GFA arastirmasi)

- `files/message/EnglishEU/*.bin` dosyalari `GFMC` konteyneridir. `FlfMessage_Game.bin` basliginda 0x1c, 0x81c, 0x1470, 0x188c offsetleri var; 0x188c'den baslayan metin bolumu `\x00\nPG` / `\x00\nTX` + uzunluk + UTF-16BE + `\x0bPG` kayitlarindan olusuyor.
- `files/env/CommonEU/GameFont1.gfa` (85270 bayt) ve `GameFont2.gfa` (50822 bayt) `GFAC` arsividir; icinde `GFCP` baslikli (0x60 offset) ozel sikistirilmis `GameFont*.arc` verisi bulunur.
  - GFCP basligi: `GFCP` + iki u32 (1,1) + sikistirilmamis boyut (GameFont1: 0x40714, GameFont2: 0x20744) + sikistirilmis boyut (GameFont1: 0x14ca2, GameFont2: 0xc612).
  - Veri ne zlib ne de dogrudan Yaz0/LZ10; GFCP tür 1 = Nintendo BPE (VGAudio/Switch-Toolbox `BPE` algoritmasi).
- **ÇÖZÜLDÜ (tamamlandı):** `gfa_bpe.py` ile BPE açıldı: `GameFont1.arc` = `RLYT` (0xa0, 0x1e0 bayt) + `RFNT` (0x280, 0x40494 bayt); `GameFont2.arc` = `RLYT` + `RFNT` (0x2c0, 0x20484 bayt). İkisi de BRFNT v0x104, TGLP fmt 0 (I4).
- GFMC yapısı: sec2 her kayıt 12 bayt (kimlik, 1, sec3 bayt ofseti); sec3 kayıt başına u32 metin ofseti; metin `00 0a 'PG'` + `00 0a 'TX'` + u32 uzunluk + UTF-16BE blokları + `00 0b 'PG'`.
- 14 dosyada 2050 kayıt / 1958 metin bloğu / 1790 tekil blok çözüldü. 13 dosya çevrildi; `DemoMessage_StaffCredits` (kredi listesi, `StaffRollFont1` fmt 2 fontu Türkçe içermiyor) atlandı.
- `GameFont1` ve `GameFont2` I4 fontlarına `brfnt_tr.py` ile Türkçe glifler eklendi (I4 destekli; `ı` için nokta/gövde ayırma hatası düzeltildi). `GameFontResult`, `Mission*`, `StageStart*` fontları TGLP fmt 5 (RGBA8) olduğundan kapsam dışı bırakıldı (bunlar arayüz ikon/afiş fontları).
- Yama: 13 GFMC + 2 GFA = 15 dosya, ~0,26 MB; BPE sıkıştırıcı `gfa_bpe.bpe_compress` ile yeniden paketlendi.


## RWLP01 — Wario Land: The Shake Dimension (GFAC cok girdili + BMG)

- Good-Feel oyunu; __PACK__.gfa dosyalari GFAC (kucuk-endian baslik) arsividir. RWLP01'de GFAC birden fazla girdi icerir (or. Message/English_EUR paketi 6 BMG) ve veri bolumu tek bir GFCP tur 1 (Nintendo BPE) blogudur; giris offsetleri data_off'a goredir.
- Mesajlar standart MESGbmg1 BMG'dir; INF1 giris boyu 8 bayttir (offset u32 + iki u16 ek alan), DAT1 goreli ofsetler kullanilir.
- Fontlar env/Common paketlerinin icindeki U8 .arc dosyalarindadir: common.arc/menu_bar.arc -> GameFont.brfnt (TGLP fmt 1 = I8), Ending.arc -> StaffRollFont.brfnt (fmt 3 = IA8), movie.arc -> movieFont.brfnt (fmt 3 = IA8).
- rfnt_tr.py I8 (8x4 tile, 1 bayt/piksel) ve IA8 (4x4 tile, 2 bayt/piksel I+A) destekleyecek sekilde genisletildi; noktasiz i turetimi noktasi olmayan fontlarda ve zayif ayirici satirlarda duzeltildi.
- 6 BMG'de 577 kayit / 520 dolu mesaj; 508 mesaj cevrildi. <...> yer tutuculari ceviride korundu (aksi halde oyun dinamik alanlari dolduramaz).
- Yama 4 dosya (~0,57 MB): Message/English_EUR/__PACK__.gfa + Common/Common, Common/Ending, Common/Movie paketleri.


## RTZP08 — Zack & Wiki: Quest for Barbaros' Treasure (TRES + BRFNT)

- `files/Message/msgENG.dat` bir `TRES` konteyneridir: 0x20 baslik, 4617 x 16 bayt giris (ilk u32 = metin ofseti, kalan 12 bayt korunur), havuz basi 0x120b0 (0x10 baytlik sabit "In Progress" oneki + 16 bayta hizalanmis NUL sonlu UTF-8 dizeler). Girislerdeki ofsetler havuz basina goredir.
- Diller `msgENG/FRN/GER/ITA/SPA/JPN/BRI.dat` olarak ayridir; PAL surumunde Ingilizce icin `msgENG.dat` yamalandi.
- `files/Message/Font/UNBlew.brfnt` standart BRFNT v0x104, TGLP fmt 0 (I4); `ş, Ş, ç, ö, ü, Ç, Ö, Ü` zaten vardi, `brfnt_tr.py` ile `ğ, Ğ, ı, İ` eklendi (toplam 6 hedef eklendi, dosya boyu degismedi).
- Metinlerde `<L>`, `<T>`, `<C:n>`, `<F:n>`, `<V:n>`, `<W>`, `<B:n>` gibi 186 cesit etiket var; ceviride `[[Tn]]` yer tutuculariyla korundu ve etiket multiset'i dogrulandi.
- 4617 kayittan 4327'si cevrildi; yama 2 dosya (~0,90 MB): Message/msgENG.dat + Message/Font/UNBlew.brfnt.


## SOUP01 — Skyward Sword (MSBT + BRFNT)

- Metinler `files/EU/Object/en_GB/*.arc` (6 U8 arşivi) içindeki 80 `.msbt` dosyasındadır; toplam 7707 kayıt, 6962 dolu. `msbt_arac.py` ile çözüldü/yeniden paketlendi.
- `files/EU/Font/en_GB/normal_00.brfnt` ve `normal_02.brfnt` (BRFNT fmt 0 I4) fontlarına Türkçe glifler eklendi.
- Yama: 6 U8 arc + 2 font = 8 dosya (~3,02 MB).


## S7DP52 — Angry Birds: Star Wars (XGSL + XGSF/XGST)

- Metinler `files/Data/localization` altindaki `text_game.xlc` (505 satir) ve `text_embedded.xlc` (30 satir) dosyalaridir; ikisi de `XGSL` bicimidir.
- XGSL basligi (kucuk-endian): `0x00` `XGSL`, `0x04/0x08` 0, `0x0c` = 9 (anahtar + 8 dil kolonu), `0x10` = satir sayisi n, `0x14` = dosya boyu, `0x18` = anahtar kolonunun bayt boyu, `0x1c` = 6, `0x20 + 8*i` (i=0..7) = i. dil kolonunun bayt boyu + dil kimligi (0,1,2,3,4,13,11,10). `0x60`'tan itibaren kolon sirasiyla n adet UTF-16LE NUL sonlu dize vardir: once anahtarlar (kolon 0), sonra 1..8 diller (Ingilizce, Fransizca, Almanca, Italyanca, Ispanyolca, Portekizce, Arapca, Rusca).
- Ceviride 8 dil kolonunun tamami Turkce dolduruldu; kolon boylari (0x18 ve 0x20+8*i) ve dosya boyu (0x14) yeniden hesaplandi. `text_game.csv` 455/505 (49 TEXT_CREDITS satiri + 1 [MISSING] haric), `text_embedded.csv` 30/30.
- Fontlar `font_{small,medium,large,headline,credits}.fnt` (XGSF) + `font_*_NN.xgt` (XGST) ciftleridir. XGSF: 20 bayt baslik (`XGSF`, `0x04`=512, `0x08`=glif sayisi 182, `0x0c`=sayfa sayisi, `0x10`=0) + her glif icin 12 bayt `<6H` = (sayfa, kod noktasi, x, y, w, h). Glifler kod noktasina gore sirali; 182 kod ASCII + Latin-1 + bazi Latin Extended-A (0x10C/10D, 11A/11B, 153, 158/159, 160/161, 16E/16F, 178, 17D/17E, 2013, 2019, 201C/201D, 2022, 2026, 2117, 2122) icerir; Turkce `0x11E/11F, 0x130/131, 0x15E/15F` yoktur.
- XGST: 32 bayt baslik (`XGST`, `0x10` = w,h u16, `0x14` ayni, `0x1c` = veri boyu) + w*h*2 bayt. Piksel 16-bit big-endian gri (0..65535, tam parlaklik 0xFFFF), 4x4 GX swizzle. `font_credits_01.xgt` (64x64, 4 bayt/piksel, kullanilmayan bos sayfa) bu duzene uymaz ve yamaya eklenmedi.
- 6 Turkce glif kaynak gliflerden turetildi: `g/G` + breve, `i`'nin noktasi kesilerek `i` (noktasiz), `I` + `i` noktasi, `s/S` + cedilla. Yeni kayitlar kod sirasina eklendi (182 -> 188); glif hucresi = kaynak genislik, atlas boslugu tarayici ile bulundu (headline sayfa 1, credits sayfa 0 alt satir dahil).
- Yama 13 dosya (~1,88 MB): 2 .xlc + 5 .fnt + 6 .xgt (small_00, medium_00, large_00, headline_00, headline_01, credits_00).


## RVVP78 — Big Beach Sports (stringTable/XGSL + fontimages 'Images')

- `files/locale/<dil>/stringtable/stringTable.asset`: buyuk-endian. `0x00..0x37` baslik (u32 alanlari: 44,1,1,32,0,E,0,4,0,E,514,0,514; `E` = ekstra dize sonu, `0x30` tabanli). `0x38`'da 513 x 8 bayt `(offset,id)` tablosu (offset'ler `0x30` tabanli). `0x1040` = ekstra dizenin ofseti (`Goals`/`Ziele`). `0x1044`'ten itibaren NUL sonlu UTF-8 dize havuzu (tablo sirasinda + ekstra dize). Ardindan 514 x 8 bayt `(8k,0)` kuyruk tablosu ve 32 baytlik `StringTable\0` footer'i.
- Ceviride ayni eski ofseti paylasan kayitlar korunarak havuz yeniden kuruldu, tablo ofsetleri ve `0x14`/`0x24` alanlari guncellendi. 513 tablo dizesi + ekstra dize = 514/514 cevrildi; `U+200B` kirli karakterler temizlendi.
- `files/locale/<dil>/fontimages/fontimages.asset`: `0x00..0x2f` baslik; `0x30`'dan itibaren 7 x `0x20000` baytlik atlas bloklari (her biri 256x256, 16-bit big-endian gri, 4x4 GX swizzle). Blok sirasi font sirasi degildir: font1..7 -> blok [3,2,1,4,7,6,5] (1 tabanli). Bloklarin ardindan (`0x30+0xe0000`) font tanimlayicilari: `font1..font7` isimleri, 7 x 12 bayt `(hash, isim_ofseti, blok_ofseti)` kaydi ve `Images\0` + 32 baytlik footer + 43 x 8 baytlik isaretci/relocation listesi.
- Her font blogunda ilk u32 glif metrik yapisina (`0x30` tabanli) isaret eder. Yapi: `u32 ptr3, u16 glif_sayisi (96; font7 95), u16 h1..h4`, ardindan `glif_sayisi` x 22 bayt = 11 x u16: `[0] ilerleme genisligi, [1] bayrak, [2] dikey ust ofset (isaretli), [4] atlas x, [5] atlas y, [6] hucresel genislik, [7] yatay ofset (isaretli), [9] x1, [10] y1` (hucre `[y..y1, x..x+w-1]`; yukseklik `y1-y+1`). Yapilar arasi dolgu yok, son blok 4 bayta hizali.
- `ptr3` yapisi: `u32 128`, ardindan 128 x 12 bayt `(kod_noktasi, kod_noktasi, kayit_indeksi)` ucuzlulari; ilk 32'si ozel/Bati Avrupa karakterleri (bos = `0xffffffff,0,0`), `32..127` ASCII (32→kayit 0 ... 126→kayit 94). de/fr/es/it/nl surumlerinde bu 32 yuva farkli sirada doldurulmustur; ayni karakter farkli dillerde farkli yuvada olabildiginden lookup dogrusal tarama kabul edildi; en kaynaginda yalnizca yuva 5 = bullet (8226→95) doludur (font7'de bos).
- Turkce glifler: ceviride kullanilmayan 12 ASCII kaydı (`# $ & * < > @ [ \ ] ^ _`) `Ç ç Ö ö Ü ü Ğ ğ İ ı Ş ş` icin yeniden kullanildi; kaynak ASCII glifinin hucresi kopyalanip ustune/altina isaret cizildi (cedilla alt, diaeresis/breve/nokta ust; `i` noktasi silinerek `ı`). Ust isaret icin hucre yuksekligi buyutuldu ve `[2]` dikey ofseti `up` kadar azaltildi; alt isaret icin yukseklik artirildi, `[2]` degismedi. Yeni hucreler atlasin alt bosluguna (son kayit y1'inin altina) shelf-packer ile yerlestirildi; boyut/x-y alanlari guncellendi. Turkce kod noktalari bos ozel ucuzlulara `(cp,cp,kayit)` olarak yazildi (bullet haric ilk 32 yuva temizlendi).
- Dosya boyutlari/offsetler degismedigi icin isaretci ve relocation tablolarina dokunulmadi. Yama en kaynagindan uretilen ayni iki dosyayi 9 locale klasorune de yerlestirir (`de,en,en-us,es,es-us,fr,fr-us,it,nl`), toplam 18 dosya (~8,7 MB).


## SNHE69 — Need for Speed: Hot Pursuit (XGSL + XGSF/TWI)

- `files/Data/Localisation/nfs_n2wii_hal.XLC`: XGSL, `0x0c=8` (anahtar + 7 dil kolonu), `0x10=1273` satir, `0x14` dosya boyu, `0x18` anahtar kolonu boyu, `0x1c=6`, `0x20+8*i` (i=0..6) dil kolonu boyu + dil kimligi (0=Ingilizce). Dizeler `0x58`'den (0x20+8*7) itibaren UTF-16LE NUL sonlu; kolon sirasi: anahtarlar, sonra 1..7 diller. 7 kolonun tamami Turkce dolduruldu; `0x18`, `0x20+8*i` ve `0x14` guncellendi. Ceviri: 836/1273 (CREDITS_* ve ozel isimler haric). `nfs_n2wii.XLC` 88 baytlik 0 satirlik bos XGSL, dokunulmadi.
- `files/Data/FE/Fonts/*.FNT`: XGSF. 16 bayt baslik (`XGSF`, `0x04`=0x00014000, `0x08`=glif sayisi 911, `0x0c`=sayfa sayisi) + her glif 12 bayt `<6H` = (sayfa, kod, x, y, w, h). Kayitlar sayfaya gore grupli; sayfa icinde kod sirali degil. 3 font: KarnivoreBlack (6 sayfa), ProLamina (3), YanoneKaffeesatz-Small (2). Ucunde de 911 kod var; `Ç ç Ö ö Ü ü` mevcut, `Ğ ğ İ ı Ş ş` yok.
- `*.twi`: Exient TWI, big-endian: `TWI\0`, `u32 w,h,mip_sayisi,format @0x04..0x10`; format 4 = C4 (4bpp paletli), `0x14=250`, `palet bayt boyu @0x18` (=32 → 16 adet RGB5A3 renk `0x20`'de), `veri boyu @0x1c` (tum mip seviyeleri, palet haric). Palet 0..7 = beyaz, artan alfa (0,36,73,109,146,182,219,255); 8..15 magenta. Veri GX 8x8 tile duzeninde: 32 baytlik tile = 8 satir x 4 bayt; her bayt iki piksel (dusuk nibble once, yuksek nibble sonra). Mip zinciri 32 bayta yuvarlanmis: 512^2/2 + ... = 174848 bayt.
- Glif sentezi: kaynak `G g I i S s` hucreleri (tam satir yuksekligi 41/28/22) icinde ust/alt bosluk yeterli oldugundan hucre yuksekligi degistirilmedi. `i` noktasi ayri blob olarak alinip `İ`'de `I` ustune, iki noktali harflerde `O o U u` ustune iki kopya olarak yerlestirildi; `ı` icin `i`'nin nokta+gecis satirlari silindi; `ğ/Ğ` icin breve (U yayi), `ş/Ş` icin cedilla alt bosluga cizildi (alfa indeksi 7). Yeni hucreler son sayfanin (K:5, P:2, Y:1) alt bos alanina (ymax+6'dan) dizildi; FNT'ye 6 kayit eklendi (911→917) ve ilgili `.twi` temel mip seviyesi ayni tile duzeniyle yeniden kodlandi (diger mip seviyeleri korundu).
- Yama 7 dosya (~0,93 MB): 1 XLC + 3 FNT + 3 TWI (KarnivoreBlack_05, ProLamina_02, YanoneKaffeesatz-Small_01).


## RSFP99 — Muramasa: The Demon Blade (FCMP + NMSB + FTEX/TPL)

- `.nms` dosyalari `FCMP` LZSS kabidir: 12 bayt baslik (`FCMP`, `u32 decomp_size`, `0x12340000`), ardindan bit akisi. Kontrol baytinin 8 biti LSB'den okunur; bit=1 → bir literal bayt, bit=0 → 2 baytlik eslesme: `off = b0 | ((b1 & 0xf0) << 4)`, `len = (b1 & 0x0f) + 3`. 4096 baytlik halka tampon sifirla baslar, yazma konumu `0xfee`; eslesme **mutlak** halka indeksinden (`ring[(off+k)&4095]`) kopyalanir ve yazilan her bayt halkaya tekrar yazilir. (Ilk denemede `r-off` goreli kullanildigi icin cikti bozuktu; nintoolbox `lib-muramasa.c` referansiyla duzeltildi.)
- NMSB (decompressed, little-endian): `"NMSB"`, `u32 size (= len-48)`, `u32 header_size=0x20`, `u32 0`, `u32 0`, `u32 string_count`, `u32 0`, `u32 0`; ardindan `count × u32` sifir yuva ve NUL sonlu dizeler (Avrupa dillerinde CP1252/Latin-1; byte 0x84,0x85,0x93,0x96,0x9c cp1252 noktalama). Ceviri tekrar paketlenirken ayni sira/bos yuvalar korundu, literal-only FCMP ile yeniden sikistirildi (dosya ~%12,5 buyur; gecerli).
- `_UK` ve `_US` msgsheet icerikleri 4 dosyada birebir ayni (staffroll haric; staffroll cevrilmedi, yamaya eklenmedi). `_DE,_ES,_FR,_IT,_NL` dosyalarinda da ayni sayida yuva vardir; bu yuzden ayni Turkce NMSB 7 dil klasorune de yazildi. Root `files/msgsheet` Japonca Shift-JIS oldugu icin dokunulmadi.
- Ceviride `@#(n)`, `@c(r,g,b)`, `@/c`, `@s(n)`, `@/sN`, `%s`, `%d`, `%2d` gibi dizgiler `qxz0zxq` bicimi markerlarla korundu; 2760/2760 dolu dize cevrildi (bir marker buyuk harfe dondugu icin `%s` elle duzeltildi).
- `.ftx`: `FCMP` → `FTEX` (little-endian: `FTEX`, total, header_size, count; `0x20`'den itibaren count × 0x30 kayit `{name[0x20], 0, size}`; `header_size`'tan itibaren 0x40 hizali `FTX0` chunk'lari: `FTX0`, size, data_off=0x40, TPL). TPL: BE `0x0020af30`, n_image, imgtab_off=0x0c; `tpl_imgtab_t` = (image_off, palette_off); palet basligi `u16 n_entry, u16 pad, u32 pform, u32 data_off` (16 RGB5A3 renk); goruntu basligi `u16 height, u16 width, u32 iform, u32 data_off...`; `iform=8` = GX CI4. 1024×1024 CI4 = 512 KiB, GX 8×8 tile, her bayt iki piksel (dusuk nibble once).
- Glyph eslesmesi: 1024×1024 sayfa 32×32 hucreye bolunur (32×32 px), **glyph indeksi = bayt - 0x20**; ilk sayfa 0x20..0xFF ASCII/Latin-1 baytlarini icerir (É=0xC9→indeks 169, é=0xE9→201; fransizca metinle dogrulandi). Uc font ailesi de (`font.ftx`, `font2a.ftx`, `font2b.ftx`) page0'da ayni duzeni kullanir; `Font_B.tpl` 16×16 yardimci dokudur.
- Turkce: `ç, Ç, ö, Ö, ü, Ü` Latin-1 baytlarinda zaten var. Avrupa metinlerinde kullanilmayan 6 bayt (`0x80,0x81,0x82,0x83,0x86,0x87` → indeks 96,97,98,99,102,103 = satir 3) `ğ, Ğ, ı, İ, ş, Ş` icin ayrildi. Her fontun kendi `G/g/I/i/S/s` hucrelerinden breve (U yayi), nokta (i'nin noktasi), cedilla (S/s alti) turetildi; palet indeksi 15 (beyaz) kullanildi. Hucreler TPL CI4 verisine geri yazilip FTEX yeniden FCMP literal akisiyla paketlendi; dosyalar hem `_US/other` hem `other` altina kondu (6 FTX).
- Yama 34 dosya: 28 NMS + 6 FTX.


## R8JPWR — The Lord of the Rings: Aragorn's Quest (.str + BTF/FNC)

- `files/Data/StringsNTSC/*_English.str` (32 dosya): little-endian baslik `{magic=0x0005A177, n, size, 0}` (16 bayt); ardindan `n x 60` baytlik kayitlar (`15 x u32`). Kayitlarda 4 dize isaretcisi vardir: alan 1, 2, 3 (bos) ve alan 7 (metin). Havuz `0x10 + 60*n`'den itibaren NUL sonlu UTF-16LE dizelerdir. Global bazi kayitlarda alan 5/8..14 float zaman/konum verisi tutar; dokunulmadi.
- Ceviride dolu alan 7 dizeleri (`<<< ...` gelistirici notlari haric) EN->TR sozluguyle degistirildi; ayni eski offseti paylasan kayitlar korunarak havuz eski offset sirasiyla yeniden kuruldu, alan 1/2/3/7 isaretcileri ve dosya boyu guncellendi.
- Kontrol kodlari: `\cXXX` (or. `\cRED`, `\cCDT`, `\cEBL`, `\cFFF`), `#T/#C/#S/#N/#P/#W`, `<A> <B> <+> <Z> <D> <S> <C> <->` dugme simgeleri, `%s/%d` ve `\n` markerlarla korundu. 5153 tekil dizeden 5105'i cevrildi; 48 dize (cogu renk kodlu marker duzensizligi) Ingilizce kaldi; 308 `<<<` notu kapsam disi.
- Fontlar: `Data/font/*.btf`: `FTBG`/`DXTG` (BE alanlar, 0x20 ad, I8) ve `FTBX`/`TXET` (LE alanlar, 0x10 ad, P8 + ` LAP` paleti) 128x128 GX tile doku bloklari. `*.fnc`: `fnc0`, `u16 version`, `u16 sayfa sayisi`, `0x20`, `0xf6`; 8 baytlik `(u32, u16, u16)` tablo + kerning/offset verileri. FNC dosyalarinda Turkce kod noktalari (0x11E, 0x11F, 0x130, 0x131, 0x15E, 0x15F) u16 olarak bulundugu icin fontlara mudahale edilmedi.
- Yama 32 `.str` dosyasini kapsar.


## R2VP01 — Sin and Punishment 2 (arastirma, tamamlanmadi)

- `files/comdat2e*.arc`: `NARC` baslikli, 0x70 tabanli ozel arsiv; icindeki dosyalar `SIGH02EEN`, `M_FONT02EU`, `MFONT02BEU`, `FONT0x`, `MENU*`, `MSICON*` adli `SPRX` bloklaridir. Bunlar metin degil, `sigh02een.tga`, `m_font02eu.tga`, `font02.tga` gibi TGA doku referanslari tasiyan sprite/UI tanimlaridir; oyun metni bulunamadi.
- `files/MsgFont_eu.brfnt`: standart BRFNT v1.4 (RFNT, 6 bolum, TGLP I4/I8 vb.) ancak metin kaynagi olmadan tek basina yeterli degil. Aday simdilik ertelendi.

## RODP01 — WarioWare: Smooth Moves (arastirma, tamamlanmadi)

- `files/Stage/Msg/*.msg` (150 dosya; 25 sahne adi x de/en/es/fr/it/us/jp; `Tet` sadece jp, `Cho` ayrica fe) duz ASCII metindir: `<speed cost=0>`, `<wait v=N>`, `<br>` zamanlama etiketleriyle cumle parcalari. Cevirisi kolaydir; ancak font/encoding tarafi cozulmedi.
- `files/Common/Font.tplp`: `10` + 24-bit LE boyut (0x15fd00) basligi ve MSB-once bayrak baytlariyla (bit 0 = literal, bit 1 = eslesme; `len=(u16>>12)+3`, `disp=(u16&0xfff)+1`) LZSS akisi; icinde 8 goruntulu standart TPL (iform 0 = I4, 1024x384, 1024x384, 1000x560, 1000x560, 1024x512, 1024x96, 512x48, 1024x320). Ilk iki sayfa 32x32 hucreli 32 sutun x 12 satir glif atlasidir; alt satirlarda Latin Extended-A/B glifleri (Ğ, ğ, İ, ı, Ş, ş dahil) gorunur. Ancak `.msg` dosyalari tek bayt ASCII oldugundan bu kod noktalarina nasil eslendigi (encoding tablosu) henuz bilinmiyor; font yamasi ve tam yama yapilmadi.

### RODP01 ek bulgular

- `<code v=0x..>` degerleri dil orneklerinden cikarildi: 0xC0=â, 0xC1=á, 0xC2=à, 0xC3=ä, 0xC4=ç, 0xC5=ê, 0xC6=é, 0xC7=è, 0xC9=î, 0xCA=í, 0xCB=ì, 0xCC=ï, 0xCD=ñ, 0xCE=ô, 0xCF=ó, 0xD1=ö, 0xD3=ú, 0xD4=ù, 0xD5=ü. Bu degerler dogrudan atlas hucre indeksi degildir; oyun icindeki kod->glif esleme tablosu gerekir.
- `Font.tplp` icindeki 8 TPL goruntusu: img0 1024x384 I4 (Japon+ASCII+Latin-1 aksanli glif sayfasi; satir 10 = À..ß, satir 11 = à..ÿ, 32'lik hucreler), img1 ayni duzenin ikinci varyanti, img2/3 1000x560, img4 1024x512 (CJK glif sayfasi), img5 1024x96, img6 512x48, img7 1024x320 (ayni temel gliflerin ikinci sayfasi, aksanli satirlar dahil). Tum goruntuler 32x32 hucre duzenindedir.
- LZSS: ilk 4 bayt `10` + 24-bit LE boyut; bayrak bayti MSB'den okunur, bit 0 = literal, bit 1 = 2 baytlik eslesme (`len=(u16>>12)+3`, `disp=(u16&0xFFF)+1`). Literal-only yeniden paketleme bu cozucuyle uyumludur.

### RODP01 ek bulgular 2

- `Font.tplp` cozuldukten sonra TPL goruntusu 0 (1024x384, I4, 32x12 hücre): satir 6 = A-Z + ozel simgeler, satir 7 = a-z + 0-9, satir 10 = À..ß (Latin-1 buyuk aksanli), satir 11 = à..ÿ (Latin-1 kucuk aksanli); hucre 352 = à, 353 = á, 354 = â, 356 = ä, 359 = ç, 360 = è, 361 = é, 362 = ê, 363 = ë, 364 = ì, 365 = í, 366 = î, 367 = ï, 369 = ñ, 370 = ò, 371 = ó, 372 = ô, 373 = õ, 374 = ö, 375 = ÷, 376 = ø, 377 = ù, 378 = ú, 379 = û, 380 = ü, 381 = ý, 382 = þ, 383 = ÿ.
- Goruntu 7 (1024x320) ikinci varyant glif sayfasidir; aksanli kucuk harfler satir 8'de (hucre 256'dan itibaren) bulunur.
- `<code v=...>` degerleri atlas hucre indeksi DEGILDIR: 0xC0=â, 0xC1=á, 0xC2=à, 0xC3=ä, 0xC4=ç, 0xC5=ê, 0xC6=é, 0xC7=è, 0xC9=î, 0xCA=í, 0xCB=ì, 0xCC=ï, 0xCD=ñ, 0xCE=ô, 0xCF=ó, 0xD0=ò, 0xD1=ö, 0xD2=õ, 0xD3=ú, 0xD4=ù, 0xD5=ü, 0xD6=û. Ornek: 0xC5 icin atlas hucre 362 (ê), 0xC0 icin 354 (â) - yani esleme 0xC0 tabanli ozel bir sira; Turkce icin kullanilabilecek bos kod degerlerinin hangi hucrelere gittigi bilinmiyor.
- Turkce ek glifler icin kod->hucre tablosu (oyun kodunda) cozulmeden `.msg` icine `<code v=...>` yazmak riskli; bu nedenle RODP01 tamamlanmadi.

### RODP01 ek bulgular 3

- `Font.tplp` goruntusu 7, goruntu 0'daki bazi gliflerin ayni bitmap kopyalarini farkli sirada tasir: ornek goruntu 0 hucre 352 (`à`) ile goruntu 7 hucre 271 neredeyse birebir ayni (ortalama fark 0.3/15). Yani goruntu 7 ikinci bir sayfa/varyant kopyadir; ancak `<code v>` -> hucre eslemesi hala dogrudan cozulemedi.
- `<code v=0xC0..0xD6>` degerlerinin sira kaliplari (a: â,á,à,ä; ç; e: ê,é,è,ë; i: î,í,ì,ï; ñ; o: ô,ó,ò,ö,õ; u: ú,ù,ü; û) oyun kodundaki sabit bir aksanli glif tablosuna benziyor; Turkce `ğ, ı, ş, İ, Ş, Ğ` bu tabloda yok ve yeni kod eklemek icin tablo/motor tarafi gerekli. RODP01 bu nedenle tamamlanmadi.

## R7XE69 — Need for Speed: Nitro (arastirma, tamamlanmadi)

- `files/LANGUAGES/English_Global.bin` (57.560 bayt) ve `Labels_Global.bin` (49.144 bayt): baslik `00 90 03 00`, `u32 0xbfb8`, `u32 0x57a` gibi alanlar ve `Global\0` sonrasi 8 baytlik artan girisler; metin havuzu sikistirilmis/karisik görunuyor (EA JDLZ/RefPack veya ozel paket olabilir).
- `files/LANGUAGES/LanguageTextures.bin`: icinde `LANGUAGETEXTURES`, `Global\LanguageTextures.tpk` ve `JDLZ` imzasi geciyor; EA TPK + JDLZ sikistirmasi kullaniliyor. Metin/font cozumu icin JDLZ/TPK ayristiricisi gerekiyor; bu turda cozulmedi.

### RODP01 ek bulgular 4

- Goruntu 0'da satir 11'in ilk hucresi (352) tek basina kucuk bir semboldur; aksanli kucuk harfler 353'ten itibaren baslar. Bu nedenle daha once 352=à kabulune dayanan hucre listesi bir hucre kaymistir; gercek esleme icin `code v` degerlerinin hangi hücreye gittigi hala oyun kodundaki tabloya baglidir.
- Goruntu 7'de ayni gliflerin ikinci kopyasi farkli sirada bulunur; ornek bazi hücreler birebir ayni bitmap (fark 0.3/15), bazilari ise yoktur. Bu, kod tablosunun tek bir dogrusal hucre formulu olmadigini destekler.

## RODP01 — WarioWare: Smooth Moves (cozum, tamamlandi)

- Onceden yanlis 352 hucre ve 800px'e kucultulmus `rodp_img0.png` uzerinden yapilan hucre incelemeleri duzeltildi; tam boy 1024px cozulmus goruntuler kullanildi.
- `Font.tplp` LZSS bayragi: bit 0 = literal, bit 1 = eslesme (`len=(u16>>12)+3`, `disp=(u16&0xFFF)+1`, MSB-first). Yama literal-only paketlendi (`0x10` + 24-bit LE boyut).
- Font 8 I4 TPL goruntusunden **goruntu 7 (1024×320, 32×32 hücre)** `Stage/Msg` icin kod tablosuyla birebir uyuyor:
  - A-Z hücre 162..187, a-z hücre 188..213, 1-0 hücre 214..223.
  - `<code v=0xNN>` (NN=0xC0..0xD5) hücresi = `NN + 0x37` → 247..268; sira: C0 â, C1 á, C2 à, C3 ä, C4 ç, C5 ê, C6 é, C7 è, C8 ë, C9 î, CA í, CB ì, CC ï, CD ñ, CE ô, CF ó, D0 ò, D1 ö, D2 û, D3 ú, D4 ù, D5 ü. `0x11` → hücre 269 (ß). Ayni kodlarin goruntu 0'daki (1024×384, farkli yerlestirme) karsiligi degildir.
  - Turkiye icin kullanilmayan kod/hücreler yeniden kullanildi: C0→Ç, C1→Ö, C2→Ü, C3→ğ, C5→Ğ, C6→ı, C7→İ, C8→ş, C9→Ş; C4=ç, D1=ö, D5=ü korundu.
  - Ç/Ö/Ü goruntu 7'deki mevcut büyük harf gliflerinden (hücre 229/242/246) kopyalandi; ğ/Ğ `g/G`+breve, ı `i` noktasiz, İ `Ï` tek nokta, ş/Ş `s/S`+`ç/Ç` çengeli ile türetildi.
- `Stage/Msg/*.msg` (150 dosya, 25 konu × 5–7 dil + `Tet_jp`): `ceviri/msg_tr.csv` paragraf bazli ceviri; `araclar/yama_uret.py` 32 sütuna sarip `<speed>`, `<wait>`, `<br>`, `<end>` ve `<code v=0x..>` etiketleriyle yazar. 150 dosyanin tamami Turkce ayni icerige getirildi.
- Yama: `RODP01.xml` + `Font.tplp` + 150 `.msg` = 151 dosya, ~1,64 MB.

## RMGP01 — Super Mario Galaxy (tamamlandi)

- **Message.arc / RARC / Yaz0:** `Eu{English,French,German,Italian,Spanish,Dutch}/MessageData/Message.arc` Yaz0 + RARC; RARC info+0x20, dosya girişleri 20 bayt (`u16 index, hash, flags, name_ofs; u32 data_ofs, data_size, unk`), veri tabani = `0x20 + u32@0x0c`. Arşiv yeniden paketlenirken dosyalar 0x20 hizalı yazıldı, başlık 0x04/0x10/0x14 güncellendi.
- **SMG message.bmg:** `MESGbmg1`; `INF1` (2464 giriş, 12 bayt; metin ofseti girişin +8'inde, giriş tablosu bölüm içi 0x20'de) + `DAT1` (UTF-16BE, NUL sonlu; 0x001A kaçışı: `u16 0x001A`, `u8 uzunluk`, `u8 tür`, parametreler) + `FLW1/FLI1` (başlıktaki toplam boyutun ötesinde, RARC dosya girişinde; korunarak yeni çekirdeğin arkasına eklendi). `messageid.tbl` ve `struct.tbl` değiştirilmedi.
- **Çeviri:** 2464 kayıt / 1745 dolu mesaj; 1634 tekil paragraf Google Translate ile çevrildi; `[[n]]` kaçış yer tutucuları, noktalama ve 38 sütun satır sarma uygulandı. Kaçış sayısı uyuşmayan az sayıda mesaj İngilizce bırakıldı veya elle düzeltildi.
- **Font.arc:** 5 BRFNT (`cinemafont26`, `menufont64`, `messagefont26`, `numberfont`, `picturefont`). `messagefont26` I4 ve `cinemafont26` I4 + `menufont64` IA4 için `brfnt_tr` ile 6 Türkçe harf; cinema için eksik `Ö` (O + çift nokta); menü için ayrıca `ç, Ç, ö, Ö, ü, Ü` (sentetik çengel/çift nokta) eklendi. `numberfont`/`picturefont` fmt 5 olduğu için dokunulmadı.
- **Yama:** `RMGP01.xml` + 6 Message.arc + Font.arc = 7 dosya, ~4,56 MB.

## SB4P01 — Super Mario Galaxy 2 (tamamlandi)

- **MessageData arşivleri:** `files/LocalizeData/Eu{English,French,German,Italian,Spanish,Dutch}/MessageData/*.arc` ham RARC (yalnız `MsgCheckReplace.arc`/`MsgCheckStyle.arc` Yaz0; onlar atlandı). RARC girişleri 20 bayt; `idx=0xFFFF` dizin girişleri (veri taşımaz), dosyalar 0x20 hizalı yeniden paketlendi, 0x04/0x10/0x14 güncellendi. 5 dil 233 arşiv, Felemenkçe 118 arşiv (İngilizce alt kümesi); tüm dillerin arşiv/msbt yapısı İngilizce ile aynı (aynı giriş adları, mesaj sayıları, etiketler).
- **MSBT:** `MsgStdBn`, çoğunlukla UTF-16BE (`küçük` bir kısmı LE olabilir) + `LBL1/ATR1/TXT2/TSY1`; `msbt_arac.ayristir/kur` ile yalnız TXT2 yeniden yazıldı. `0x000E` destek etiketleri (`⟦MSBT:0E...⟧`) token olarak korundu; `\n` CSV'de iki karakter (``+`n`) olarak durur ve `metin_ham` gerçek satır sonuna çevirir. `Layout_GameOver.msbt` 0 mesajlı olduğu için korundu.
- **Çeviri:** 303 MSBT, 2128 kayıt / 2118 dolu mesaj; 1802 tekil metin Google Translate (`clients5...translate_a/t`, en/ja) ile çevrildi. Kontrol etiketleri `qxzNzxq` yer tutucusuyla korundu; marker uyuşmayan 54 birim parça parça (marker'lar arasındaki metinler ayrı ayrı) çevrilerek eklendi. `U+200B` temizlendi; 2 satır (Japonca kalan `GambleDiceTest02PlanetZone` ve `PeachCastleFinalStartZone` 48) elle Türkçeleştirildi. Çok satırlı metinler özgün satır genişliğine sarıldı. Token imzaları tüm kayıtlarda özgünle aynı.
- **Font:** `files/LocalizeData/Eu*/LayoutData/Font.arc` (Yaz0 + RARC, 6 RFNT). `MessageFont26.brfnt` (fmt 0 I4, 26×32, cmap 808) `ç, Ç, ö, Ö, ü, Ü` içeriyor; eksik `ğ, Ğ, ı, İ, ş, Ş` `brfnt_tr.font_isle` ile eklendi (boyut değişmedi). `MenuFont64/96` ve `StaffFont18` başlık/kredi için sınırlı alt kümeler (ç/ö/ü yok) ve `NumberFont`/`PictureFont` fmt 5 olduğundan dokunulmadı. `MessageFont26` çeviride geçen 114 karakterin tamamını kapsıyor.
- **Yama:** `SB4P01.xml` + 1283 bölge arşivi + 6 `Font.arc` = 1289 dosya, ~11,77 MB; bağımsız doğrulamada 1701 MSBT / 12132 mesaj ve 0 hata.

## RLGP64 — LEGO Star Wars: The Complete Saga (tamamlandi)

- **Metinler:** `files/Stuff/Text/<dil>.txt` (english, french, german, italian, spanish, danish, japanese, Polish, Russian) UTF-8 BOM; `;` yorum, `ANAHTAR "metin"` satirlari; bazi dillerde deger satir sonuna kadar devam edebiliyor (literal newline) ve `` karakteri kacis degil literal. `english.txt` 1427 anahtar; `metin_tr.csv` ile tamami cevrildi.
- **Font:** `files/Stuff/Text/STARWARS_FONT_NGC.FNT` (265.760 bayt) = 0x60 bayt baslik + 177 glif kaydi (0x60, 12 bayt `>3f` = x, y, genislik; satir yuksekligi 48) + 179 girisli charmap (0x8ac, 4 bayt `>HH` unicode, glif id) + 0x40 baytlik gomulu CTX basligi (0xb80: 512x512, fmt=9 C8) + 512x512 8-bit palet indeksi (0xbc0..0x40bc0, GX 8x4 tile, hücre icinde satir-major) + 256 renk RGB5A3 palet (0x40bc0..0x40dc0).
- **C8 doku cozumu:** indeksler `raw.reshape(H/4, W/8, 4, 8).transpose(0,2,1,3).reshape(H,W)`; palet RGB5A3 (bit15=1: RGB555 opak, bit15=0: A3+RGB444). Glif goruntusu = palet rengi + alfa; glif kayitlarindaki x,y,genislik paletli dokudaki gercek ink kutusuyla birebir uyuyor.
- **Ayri dosyalar:** `starwars_font.CTX` (512x512 CMPR, GX 8x8 tile, alt-bloklar TL,TR,BL,BR ve **piksel indeksleri once yuksek 2 bit**) ve `starwars_font.FNT` (122 gliflik eski deskriptor) atlas icerigini iceriyor ama yerlestirme/konumlari NGC fontuyla uyusmuyor; Wii icin NGC.FNT kullanilir.
- **Turkce glifler:** charmap'te bulunmayan `ğ, Ğ, ı, İ, ş, Ş` icin kullanilmayan glif hucreleri (`ß/ÿ g137`, `Å g170`, `Í g156`, `´ g124`, `ø g153`, `Ø g27`) yeniden kullanildi; sahte Ermeni `U+0531..U+0536` girisleri Turkce kod noktalarina cevrildi. Glifler `g, G, i, I, s, S, ç, Ç` tabanlarindan turetildi; `ç, ö, ü, Ç, Ö, Ü` zaten mevcuttu.
- **Yama:** 9 `.txt` + 1 `.FNT` = 10 dosya, ~848 KB.

## R49P01 — Donkey Kong: Jungle Beat (tamamlandi)

- **Message.arc / RARC / Yaz0:** `DATA/files/Eu{English,French,German,Italian,Spanish,Dutch}/MessageData/Message.arc` Yaz0 + RARC; içinde `messageid.tbl`, `struct.tbl`, `message.bmg`. RARC dosya verileri 0x20 hizalı yeniden paketlendi; Yaz0 literal bloklarla üretildi.
- **BMG (`MESGbmg1`):** `INF1` başlık 16 bayt (sayı 269, giriş boyutu 4, `u32@0x0C=0x10000`), metin ofseti tablosu `INF1+0x10` (269 × u32, `DAT1` yüküne göreli); `INF1` sonu 28 bayt sıfır dolgu. `DAT1` UTF-16BE NUL sonlu dizeler; kaçış `u16 0x001A` + `u8 toplam uzunluk` + baytlar (SMG1'deki `ln=b[p+2]; esc=b[p:p+ln]` kuralı). Yeni BMG'de ofset tablosu ve `DAT1` yeniden kuruldu, `INF1` boyutu/dolgusu ve dosya boyutu güncellendi. Dillerde kaçış sayıları farklı olduğundan tüm dillere İngilizce kaçış baytlarıyla aynı Türkçe BMG yazıldı; `messageid.tbl`/`struct.tbl` dile özgü korundu.
- **Çeviri:** 269 mesaj; 231 metin çevrildi, simge/sayı/kredi satırları korundu. `[[n]]` kaçışları `qxzNzxq` ile korundu; Google marker uyuşmazlığında parça parça (marker araları ayrı) çevrildi. Çok satırlı metinler özgün satır genişliğine sarıldı; tamamı büyük harfli kaynaklara Türkçe büyük harf uygulandı. Oyun terimleri (banana→muz, kingdom→krallık, barrel→varil, crest→arma, combo→kombo) ve özel adlar elden geçirildi; `～` yerine ASCII `~` kullanıldı.
- **Font.arc:** `Eu*/LayoutData/Font.arc` Yaz0 + RARC, 5 RFNT (`menufont48`, `messagefont28`, `miifont28`, `picturefont`, `messagefontsimple28`). `messagefont28` (IA4, cmap 110) ve `messagefontsimple28` (I4, cmap 494) için brfnt_tr'deki `_scan_kayitlari_sec` filtresinin `kod in kullanilan` hatası (int/str) nedeniyle `kullanilan` karakterlerin tarama kaydı korunamıyordu; R49P01 betiğinde `_scan_kayitlari_sec_fix` ile `chr(kod) in kullanilan` denetimi ve eksik kayıt ekleme kullanıldı. `messagefont28`'de `ö` vardı; `ç, Ç, Ö, ü, Ü` + 6 harf eklendi (dile göre 8–11). `menufont48`'de boş yuva 2 olduğundan 2–3 yeni doku sayfası eklendi: `TGLP` sheets/size, `CWDH` metrik + son gid, `CMAP` method-2 kayıtları, `FINF` CWDH/CMAP içerik işaretçileri (+0x14/+0x18) ve RFNT boyutu güncellendi. `miifont28`/`picturefont` değiştirilmedi.
- **Yama:** `R49P01.xml` + 6 `Message.arc` + 6 `Font.arc` = 12 dosya, ~9,10 MB. Bağımsız doğrulama: 6 dil × 269 mesaj CSV ile birebir, kaçışlar özgün, 3 fontta 12 Türkçe harf, 0 hata.

## RBWP01 — Battalion Wars 2 (tamamlandi)

- **Metin (`Data/Strings/*English.str`, 71 dosya):** Kuju motorunun R8JPWR'deki `.str` biçiminin 56 baytlık kayıt sürümü: 16 bayt başlık `{magic=0x0005A177, n, size, 0}`, `n × 56` bayt kayıt (`14 × u32`), havuz `0x10 + 56*n`'den itibaren NUL sonlu UTF-16LE. Kayıtlarda 4 dize işaretçisi vardır: alan 1, 2, 3 (iç geliştirici adları) ve alan 7 (görünen metin). Ekran metinleri yalnız alan 7'de (6628 dolu kayıt, 3483 benzersiz ham metin; cp1252 düzeltmesiyle 3275 benzersiz). Diğer alanlar zamanlama/konum float'larıydı, dokunulmadı.
- **Çeviri:** `ceviri/strings.csv` (EN→TR, 3275 satır); 3232 metin çevrildi, 43 metin aynı kaldı (kısaltma/simge), 29 boş satır. cp1252 kontrol kodları (0x82/0x84/0x91–0x94/0x96/0x97/0x8C/0x9C) önce Unicode karşılıklarına çevrildi; TR'de tipografik işaretler ASCII'ye sadeleştirildi. `<UNIT INFO>` ve `<<LOCKED>>` token'ları `qxzNzxq` ile korundu; çok satırlı metinler açılıp özgün satır genişliğine sarıldı, tamamı büyük harfli olanlara Türkçe büyük harf uygulandı. `creditsEnglish.str` kredi listesi İngilizce bırakıldı.
- **Havuz yeniden kurulumu:** Eski offsetler sıralanıp havuz baştan yazıldı; yalnız alan 1/2/3/7 işaretçileri ve dosya boyu güncellendi, aynı offseti paylaşan kayıtlar korundu. 70 `English.str` dosyası üretildi (diğer diller dokunulmadı).
- **Font:** `Data/font/*.fnc` charmap dosyalarında `ğ, Ğ, ı, İ, ş, Ş` kod noktaları (0x11E, 0x11F, 0x130, 0x131, 0x15E, 0x15F) u16le olarak zaten var; R8JPWR'de olduğu gibi fontlara müdahale edilmedi. Per-mission `.btf`+`.wdf` (FTBG/DXTG doku + genişlik tablosu) ikilileri değiştirilmedi.
- **Yama:** `RBWP01.xml` + 70 `.str` = 70 dosya, ~1,10 MB. Bağımsız doğrulama: 8633 kayıt (5782 değişen) CSV ile birebir, başlık/işaretçi/alan bütünlüğü, 5/5 `.fnc` Türkçe kod noktası, 0 hata.

## RZDP01 — The Legend of Zelda: Twilight Princess (tamamlandi)

- **Metin (`res/Msguk/bmgres*.arc`, 10 arşiv):** Yaz0 + RARC; içinde `zel_00..08.bmg` (MESGbmg1) ve `zel_unit.bmg`. `zel_00..08`: `INF1` giriş boyutu 20 bayt; girişte +0 u32 metin ofseti (DAT1 yüküne göreli), +4 u16 mesaj kimliği, +6..+19 renk/font öznitelikleri. `DAT1` tek baytlık kod sayfası (ASCII) ve `0x1A` kaçışları (`1A 05 xx`, `1A 06 xx`, `1A 07`, `1A 09 xx`); `0x1A` + kontrol baytı dizisi (`1A 06 FF` dahil) token olarak korundu. Başlık 0x08 = çekirdek uzunluğu (FLW1 başlangıcı); `FLW1/FLI1` kuyruğu değiştirilmeden çekirdeğin arkasına eklendi, yeni DAT1/INF1 ofsetleri yazıldı.
- **Çeviri:** 9 BMG'de 9067 dolu kayıt / 6835 benzersiz metin; 6671 metin Google Translate (`clients5...`, 6795 benzersiz paragraf) ile çevrildi; 48 satırda token düzeni bozulduğu için İngilizce kaldı; simge/sayı satırları zaten aynı. `⟦HEX⟧` token'ları `qxzNzxq` ile korundu; çok satırlılar özgün genişliğe sarıldı, tamamı büyük harfli olanlara Türkçe büyük harf uygulandı. `zel_unit.bmg` (15 giriş, 8 bayt; +4/+6 tekil/çoğul STR1 ofsetleri) STR1 havuzu Türkçe adlarla (ok, Rupi, böcek, saat, dakika, saniye, keçi, bomba, puan, inç, mektup, hayalet, balık) yeniden kuruldu.
- **Kodlama:** `ç, Ç, ö, Ö, ü, Ü` Latin-1 baytlarıyla (E7, C7, F6, D6, FC, DC) yazılır (BFN'de zaten var). Eksik 6 harf için BFN'de boş kodlar ayrıldı: `ğ=A1, Ğ=A2, ı=A3, İ=A5, ş=A6, Ş=A7`.
- **Font (`res/Fonteu/fontres.arc` → `rodan_b_24_22.bfn`, `rubyres.arc` → `reishotai_24_22.bfn`):** `FONTbfn1` Kuju/JSystem BFN: `INF1` (1 baytlık font, ascent 21, descent 3, leading 24), `GLY1` (9 sayfa, I4 128×128 GX 8×8 tile, 5×5 hücre, 24×24 hücre, glif kodu = bayt - 0x20), `MAP1` (method 0, 0x20..0xFF doğrudan), `WID1` (0..224 kod için 2 bayt: kerning, genişlik; tablo +12'de). `A1/A2/A3/A5/A6/A7` hücrelerine `ğ/Ğ` (g/G + breve), `ı` (i noktasız), `İ` (I + nokta), `ş/Ş` (s/S + çengel) yazıldı; WID1 çiftleri g/G/i/I/s/S'den kopyalandı. BFN ve arşiv boyutları değişmedi.
- **Yama:** `RZDP01.xml` + 10 Msguk `.arc` + 2 Fonteu `.arc` = 12 dosya, ~1,06 MB. Bağımsız doğrulama: 15602 kayıt denetlendi, 0 hata; iki BFN'de yeni glifler mürekkepli ve ç/Ç/ö/Ö/ü/Ü glifleri değişmemiş; görsel örnekte 12 Türkçe harf doğrulandı.

## RMCP01 — Mario Kart Channel (tamamlandi)

- **Kapsayıcılar:** `DATA/files/Scene/UI/*_[EFGIS].szs` = Yaz0 + U8 (10 sahne × 5 dil = 50 arşiv). U8 düğümleri 12 bayt (`u8 type; u24 name_off; u32 data_off; u32 size`), dosya verileri düğümde mutlak ofsetlidir; string tablosu düğüm tablosundan sonra. Yeniden paketlemede düğüm/string tablosu korunup veriler 0x20 hizalı yazıldı, data_off/size güncellendi.
- **BMG (MKWii):** `MESGbmg1`; `INF1` 16 bayt başlık (u16 sayı, u16 giriş boyutu 8) + girişler (u32 metin ofseti + u32 öznitelik); `DAT1` UTF-16BE NUL sonlu dizeler; `MID1` mesaj kimlik tablosu. `0x001A`, `0x0802`, `0x2190` gibi 16-bit kontrol birimleri `⟦HEX⟧` token'ı kabul edilip aynen korundu. Beş BMG: Common (247 giriş, 233 dolu), Menu (1367/1015), Race (181/172), StaffRoll (100/100), Number (5/5); toplam 1126 benzersiz metin. İngilizce `_E.szs` şablonlarından üretilen Türkçe BMG, 10 sahnenin 5 dilindeki arşivlerine de yazıldı; öznitelikler ve `MID1` korundu.
- **Çeviri:** 1071/1126 metin çevrildi (83 EN=TR); `⟦HEX⟧` token'ları `qxzNzxq` ile korundu; token uyuşmayanlarda İngilizce kaldı; çok satırlılar özgün genişliğe sarıldı, büyük harfli kaynaklara Türkçe büyük harf uygulandı.
- **Font:** `Font.szs` (Yaz0+U8) 6 RFNT: `kart_kanji_font.brfnt` (fmt 2 IA4, cmap 851) ç/Ç/ö/Ö/ü/Ü içeriyordu; `brfnt_tr.font_isle` ile `ğ, Ğ, ı, İ, ş, Ş` eklendi (boyut 2102488 sabit). `tt_kart_font_rodan_ntlg_pro_b.brfnt` (cmap 31, özel logo alt kümesi) ve fmt 5 fontlar (`indicator_font`, `mario_font_number_*`, `tt_kart_extension_font`) değiştirilmedi.
- **Yama:** `RMCP01.xml` + 50 UI `.szs` + `Font.szs` = 51 dosya, ~23,33 MB. Bağımsız doğrulama: 50 arşiv, 120 BMG kopyası, 83035 mesaj; token/MID1/öznitelik korunmuş, BMG dışı dosyalar aynı, `kart_kanji_font` tüm TR karakterlerini kapsıyor, 0 hata.

## Just Dance Kids (SJZP41) tamamlandı
- **Metin (DBLE):** `files/message/*.bin`. Tek dil (version 2): 0x10 başlık + 1 bayt marker + 3 dolgu, 0x14'te `count` adet 4 baytlık kimlik dizisi, ardından `count` adet ofset (sonuncusu 2 bayt; diğerleri u16 BE + 2 dolgu) ve NUL sonlu UTF-16BE (anahtar dosyasında ASCII) havuz. Çok dil (`message_eu_wii.bin` version 6 / 5 dil, `message_us_wii.bin` version 4 / 3 dil): 0x10'dan sonra dil sayısı kadar 0x53 baytı, `total` adet 4 baytlık kimlik dizisi, `total` adet u32 BE ofset ve anahtar sırasına göre ardışık UTF-16BE havuzu. 758 benzersiz metin (771 satır) Google Translate ile çevrildi (`ceviri/strings.csv`); 8 yerelleştirme dosyasının tüm dil sütunları Türkçe yazıldı, anahtar dosyaları değiştirilmedi.
- **Font (SWF DefineFont3):** `files/system/SwfFont.arc` (U8) içindeki `SWFFont.swf` (CWS/zlib) tag 75 "Rockwell Std ExtraBold" (229 glif, 20480 EM, layout + 1418 kerning). `Ç, ç, Ö, ö, Ü, ü, ı` mevcuttu; eksik `ğ, Ğ, İ, ş, Ş` için kullanılmayan 0x110, 0x141, 0x142, 0x152, 0x153 kodları değiştirildi. Glif konturları SWF shape kayıtlarından çözülüp yeniden yazıldı: ğ/Ğ = g/G + kuadratik breve, İ = I + i'nin nokta konturu, ş/Ş = s/S + Ç'nin taban altı çengelinin (y≥400) kırpılıp ölçeklenmiş konturu. İlerleme genişlikleri taban harflerden kopyalandı; SWF yeniden sıkıştırıldı. Yama 9 dosya (~0,52 MB); bağımsız doğrulamada 0 hata.

## Just Dance 2014 (SJOP41) tamamlandı
- **Metin (UbiArt IPK + loc8):** `files/BundleLogic_WII.ipk` (magic 0x50EC12BA, v5, 1609 girdi; girdiler `u32 flag, size, zsize, u64 zaman, u64 offset(rel), ad/path, crc, u2`; tüm dosyalar ham) içindeki `localisation.loc8`. loc8: `u32 dil sayısı (11), u32 0, u32 dize sayısı (3795)`; ilk dil hemen `(u32 id, u32 uzunluk, UTF-8)` kayıtları; sonraki diller `(u32 dil kimliği, u32 kayıt sayısı, kayıtlar)`; 80 baytlık kuyruk. 3795 kayıt (3429 benzersiz metin) çevrildi (`ceviri/localisation.csv`), 11 dil bölümünün tamamı Türkçe yazıldı; IPK yeniden paketlendi (5787761 → 5870022 bayt).
- **Font (RFNT):** `files/WiiFontEU.brfnt` (115604 bayt; FINF/TGLP/CWDH/CMAP×2; 189 kod ASCII+Latin-1). Kullanılmayan 6 Latin-1 glifi donor yapıldı, `brfnt_tr.turkce_glifler` ile glifler türetildi ve RFNT sonuna yeni `CMAP` method 1 bloğu (0x011E–0x015F) eklenerek ğ, Ğ, ı, İ, ş, Ş kodları bağlandı (115604 → 115756 bayt). Yama 2 dosya (~5,71 MB); bağımsız doğrulamada 0 hata.

## R2VP01 — Sin and Punishment: Successor of the Skies (tamamlandı)

- **Metin:** `DATA/sys/main.dol` içindeki İngilizce dize havuzu `0x2e6b08`–`0x2e9bd0` (234 hizalı big-endian işaretçi, 231 benzersiz NUL sonlu dize; `0x2e8f05`–`0x2e8f4c` UTF-16BE slogan korundu). İşaretçi tabloları hizalı 32-bit VA'lardır; dizeler `ceviri/strings.csv` (ID=eski ofset, EN, TR) ile çevrildi (224 benzersiz çeviri).
- **Kodlama:** Metin motoru 0x80–0x9F baytlarını iki baytlık kod olarak tüketir (Fransızca `0x84 0x79` = é). `MsgFont_eu.brfnt` CMAP'inde mevcut kodlar: 0x8447=Ç, 0x8477=ç, 0x8456=Ö, 0x8487=ö, 0x845C=Ü, 0x848D=ü (ayrıca à/â/è/ê/ë/î/ï/ô/ù/û/ÿ/œ vb.). Eksik `ğ, Ğ, ı, İ, ş, Ş` için yeni kodlar 0x8540–0x8545 kullanıldı.
- **DOL yaması:** Çevrilen benzersiz dizeler İngilizce havuzun iki parçasına (12417 bayt) sığdıkça, artan 792 bayt PAL'de seçilemeyen Japonca dize havuzunun sonuna (`0x2e6500`–`0x2e6b08`) yazıldı; 234 işaretçi güncellendi. DOL boyu (3445920) ve başlığı değişmedi.
- **Font:** `MsgFont_eu.brfnt` RFNT 169816 → 176012 bayt; TGLP 165 → 171 IA4 sayfa (32×32), CWDH'ye 6 metrik, sona yeni CMAP method 1 (0x8540–0x8545 → glif 165–170); FINF işaretçileri, CMAP next zinciri, TGLP/CWDH boyutları güncellendi. ASCII `i` glifi noktasızdı; `i` glifine sentetik nokta eklendi, `ı` noktasız kopya, `İ` I+nokta, `ğ/Ğ` g/G+breve, `ş/Ş` s/S+çengel (mevcut ç/Ç'den).
- **Yama:** 2 dosya (~3,45 MiB): `sys/main.dol` + `files/MsgFont_eu.brfnt`; `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## RSBP01 — Super Smash Bros. Brawl (tamamlandı)

- **Metin:** `DATA/files/menu/msg/*_en.msbin` (21 dosya, 1002 dize; UTF-8, NUL yok). Biçim: `(N+1)` big-endian u32 ofset tablosu; ilk u32 = tablo boyu = `4*(N+1)`, son u32 = dosya boyu; dizeler ofset aralıklarıdır. Kontrol/renk baytları (`0x12 0x02 0x0C ... 0xFF ... 0x13`) korundu. `ceviri/mensajes.csv` (Dosya, Sıra, EN, TR); düşman adları özgün bırakıldı.
- **Font:** `DATA/files/system/font/font_melee.brfnt` RFNT 145836 bayt; FINF/TGLP/CWDH/CMAP×6; TGLP fmt 0 I4 20×24, 35 sayfa×15 = 525 yuva, 514 glif dolu; `Ç, ç, Ö, ö, Ü, ü` mevcut; `ğ, Ğ, ı, İ, ş, Ş` boş yuvalar 514–519, CWDH 0x618→0x628, yeni CMAP method 1 (0x011E–0x015F) → 146004 bayt.
- **Yama:** 21 dosya (~0,17 MiB): 20 `_en.msbin` + `font_melee.brfnt`; `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## Aday araştırmaları — 27 Aralık 2026 (R7GPAF, RTAE41, SUPP01, R2TP41)

- **R7GPAF (Dragon Ball: Revenge of King Piccolo):** `B_ENG/EVNT/Resident.bin` (33648 B) ve `SubResident.bin` (9918 B) içinde UTF-16BE metinler var (Resident ~766, SubResident ~138 İngilizce dize; menü/sistem/ayar metinleri). `B_ENG/Font/*.brfna` = RFNA font (GLGR+FINF+TGLP+CWDH+CMAP×3); TGLP RFNA varyantı: sheetCount u16 + 1 bayt bilinmeyen + format u8 (0x02=IA4); 21 sayfa Huffman sıkıştırmalı, 11 satır×1 sütun=231 yuva, 227 glif dolu (4 boş). Eksik `ğ, Ğ, ı, İ, ş, Ş` için glif eklemek Huffman yeniden sıkıştırma gerektiriyor; henüz yapılmadı.
- **RTAE41 (H.A.W.X. 2):** `DATA/files/data/ini/{english,french,german,italian,spanish}.ini` (düz metin `[STRINGS]` INI; english.ini 28 KB) ve `DATA/files/data/ini/*.ccd` (derlenmiş ikili: 0x1C başlık + 1375 ofset tablosu + yapılar/dizeler). Fontlar `DATA/files/data/textures/fonts/` altında 4 adet `.tpl` atlas + `.off` glif metrik dosyası (Digital_Hawx_18_italic_bold, Digital_Hawx_50_Bold, Tango_Charlie_360, Tango_Charlie_Menu48px). Metinler düz ini; ancak oyunun .ini mi .ccd mi yüklediği ve .off kayıt biçimi/TPL atlası henüz çözülmedi.
- **SUPP01 (Wii Party):** `DATA/files/locale/en_EU/layout/*.arc.lz` (LZ11+U8) içinde BRLYT/BRRES/BRTEX var; `common.arc.lz` içinde BMG/RFNT yok, metin başka arc veya gömülü olabilir. 6132 .lz dosyası taranmadı.
- **R2TP41 (TMNT Smash-Up):** `DATA/files/menu/0..8/LANGUAGE.PAC` (9 dil), diğer menü PAC'ları; içerik biçimi incelenmedi.

## RTAE41 — H.A.W.X. 2 (tamamlandı)

- **Metin:** `DATA/files/data/ini/english.ccd`: 0x1C başlık + 1375 u32 kayıt işaretçisi + 1375×44 bayt kayıt (`string`/`id`/`value` dize işaretçileri) + NUL sonlu cp1252 havuzu (0x101ec'den). `ceviri/strings.csv` (Sira, ID, EN, TR) ile value dizeleri değiştirildi, havuz yeniden kuruldu; 112036 → 113325 bayt.
- **Kodlama:** cp1252 + özel kodlar: ğ=0x81, Ğ=0x8D, ı=0x8F, İ=0x90, ş=0x9D, Ş=0x9E. Fontlarda olmayan `< > [ ] |` parantez/eğik çizgiye çevrildi.
- **Fontlar:** `Tango_Charlie_360` (512×188, RGB5A3, fmt5) ve `Tango_Charlie_Menu48px` (1024×588, IA4, fmt2): `.off` = 12 bayt başlık + 17 bayt/glif (u8 kod + u32 x,y,w,h); TPL'de 0x14'te u16 h,u16 w, 0x18 format, 0x1c veri ofseti (0x40). 6 glif alt bantta yeni döşeme satırlarına eklendi; TPL h 188→216 / 588→652, `.off` +6 kayıt; temel `i` noktalandı. `Digital_Hawx` fontları yalnız rakam/° olduğu için dokunulmadı.
- **Yama:** 5 dosya (~0,96 MiB): english.ccd + 2 TPL + 2 OFF; `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## SUPP01 (Wii Party) ek bulgu
- `DATA/files/locale/en_EU/mess.bin` (361632 bayt) `XMSG` başlıklı, UTF-16BE metinler içeren mesaj veritabanıdır (`Flycycle Team`, `Take a nap` gibi İngilizce dizeler; 6 dil için ayrı mess.bin). Metin tarafı çözülebilir; ancak oyunda `brfnt/brfna` font dosyası yok, yazı tipleri `locale/en_EU/layout/*.arc.lz` içindeki BRLYT/TPL kaynaklarına gömülü görünüyor; font kodlaması çözülmeden yama üretilemez.

## R7GPAF — Dragon Ball: Revenge of King Piccolo (tamamlandı)

- **Metin:** `B_ENG/EVNT/Resident.bin` + `SubResident.bin`: `u32 hdr`, `u32 0`, `(hdr-8)/4` u32 ofset (hdr'e göre), hdr'den itibaren 2 bayt sıfır + UTF-16BE NUL sonlu dizeler (1708 dize). `ceviri/strings.csv` ile çevrildi, tablo+havuz yeniden kuruldu.
- **Font:** `B_ENG/Font/Resident.brfna` RFNA (GLGR+FINF+RFNA TGLP+CWDH+CMAP×3). RFNA TGLP: sheetCount u16 +0x10, unknown u8 +0x12, format u8 +0x13 (2=IA4), rows/cols +0x14/+0x16, w/h +0x18/+0x1a, sheetPtr u32 +0x1c; başlık 0x24 + 32B hizaya kadar sıfır dolgu; sayfalar `u32 compSize + Wii Huffman akışı`. Huffman akışı: 0x28 + 3 bayt LE boyut + treeSize + ağaç tablosu (root 5. bayt, düğümler çift hizalı, 6 bit offset + end flag) + 4 baytlık LE uint32 grupları (bitler MSB) — akış 4 baytlık gruplarda ters okunur.
- **Yeni glif sayfası:** 0x00/0xFF iki sembollü ağaçla 8192/16384 baytlık yeni sayfa; 6 Türkçe glif + noktalı i (gid 231–237). Eski sayfalar/veri değişmeden kopyalandı. CMAP başına method 2 bloğu eklendi (0x69→noktalı i, Türkçe kodlar→gid 231–236); eski CMAP zinciri kaydırıldı. CWDH 237 glife uzatıldı; TGLP/CWDH/CMAP işaretçileri güncellendi.
- **Yama:** 3 dosya (~0,08 MiB); `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## S5EP41 (Just Dance 2019) ek bulgular
- `bundlelogic_wii.ipk`: `localisation.itf_language_english.loc8` (321409 bayt; `u32 1, u32 0, u32 0x1a6e=6766` dize; SJOP41 loc8 biçimiyle aynı görünüyor) + `fat.tfn.ckd` (19759 B) + `ui_font_regular.tfn.ckd` (14407 B). TFN başlığı: 0xEC'den glif kayıtları, `ui_font_regular_0.tga` / `fat_0.tga` atlas adlarına işaret eder.
- `bundle_wii.ipk`: diğer 11 dilin loc8 dosyaları + atlaslar `ui_font_regular_0.tga.ckd` (87468 B), `fat_0.tga.ckd`, `fat_1.tga.ckd` (699180 B). TGA.ckd = 0x2C başlık + her 4 baytlık kelimesi ters çevrilmiş DDS: ui_font_regular 512×128, 4 mip; fat 1024×512, 6 mip. DDS pixelformat fourCC'si `APMC`/`CMPA` (standart DXT5 değil; boyut DXT5 mip zincirine çok yakın). TFN glif tablosu ve APMC/DXT5 çözümü yapılırsa font atlasına Türkçe glif eklenebilir.
- İngilizce metin `bundlelogic_wii.ipk` içinde olduğu için Riivolution yaması yalnızca bu IPK + atlas/TFN değiştirebilir; diğer diller ayrı IPK'larda.

### S5EP41 atlas biçimi ek notlar
- `ui_font_regular_0.tga.ckd`: 0x2C başlık sonrası DDS başlığı (her 4 baytlık kelime ters çevrilmiş; 512×128, 4 mip) ve 87296 bayt veri. Veri iki eşit yarıya (43648 bayt) ayrılıyor: 1. yarı tüm bloklar `0000ffff55555555` (DXT1 beyaz/opak renk düzlemi), 2. yarı DXT1 benzeri 8 baytlık bloklar halinde gri kapsama verisi (ilk 21 KB sıfır, sonrası yoğun). 2. yarı doğrusal/sütun/2×2 döşeme ve farklı uçlar ile DXT1 çözülünce anlamlı glif şekli çıkmadı; blok sıralaması/biçim (CMPA) henüz çözülmedi. TFN glif tablosu da henüz ayrıştırılmadı.
- `fat_0.tga.ckd` aynı yapıda 1024×512, 6 mip.
- Ek deneme: `ui_font_regular_0.tga.ckd` 0xAC'den başlayan 87296 baytlık veri, ilk 43648 baytı 512×128 DXT1 renk düzlemine (tüm bloklar `0000ffff55555555` = beyaz/opak), kalan 43648 baytı ikinci bir DXT1 benzeri kapsama düzlemine karşılık gelir; ancak 512×128 DXT5 mip zinciri boyutu 87040+256=87296 ile de çakışır. DXT5 (alfa+renk) çözümünde son ~44 satırda anlamlı glif dizisi görünmeye başlıyor, üst ~84 satır tek renk; blok sırası/bayt düzeni (renk-önce mi alfa-önce mi, kelime takası) hâlâ kesinleşmedi. TFN `0xEC` ofsetindeki glif tablosu 24 baytlık kayıtlara benziyor; karakter kodu alanı henüz bulunamadı.



## S5EP41 atlas biçimi — UbiArt wii dönüştürücüsüne göre
- RN-JK/UBIART-Texture-Decoder `wii.py`: `.tga.ckd` başlığında 0x38'de `height`, 0x3C'de `width` (big-endian u32); 0x40'tan 64 bayt atlanır; 0x80'de fourCC gelir. `APMC` ise 40 bayt daha atlanır ve `height *= 2`; veri 0xAC'den başlar. Dönüştürücü bunu TPL `CMPR` (format 0x0E) olarak yazar; wimgt ile 512×256 PNG'ye çözüp **üst yarıyı renk, alt yarıyı alfa (L)** olarak birleştirir. Yani `ui_font_regular_0.tga.ckd` = 512×256 tek CMPR doku (üst 128 satır renk/beyaz, alt 128 satır alfa maskesi); ilk 65536 bayt taban görüntü, kalan 21760 bayt mip zinciri.
- Buna göre alfa düzlemi `0xAC+32768..0xAC+65536`; DXT1 blokları üzerinde 24 iç blok sırası, satır/sütun tile sırası, büyük/küçük endian renk ve indeks, 4 baytlık kelime takası ve indeks transpozu denendi; anlamlı glif çıkmadı (GX CMPR blok/bit düzeni hâlâ çözülmedi). `fat_0.tga.ckd` aynı biçimde 1024×512×2 = 1024×1024 CMPR.

## S5EP41 — CMPR atlas çözüldü, TFN kayıtları ayrıştırıldı (devam)
- GX CMPR blok biçimi: 8×8 döşeme = 4 adet 4×4 alt blok (TL,TR,BL,BR); her alt blok `>u16 c0, >u16 c1` + 4 bayt indeks (her satır bir bayt, sol piksel üst 2 bit; c0>c1 ise 5/8-3/8 karışım). Bu kuralla `ui_font_regular_0.tga.ckd` alfa düzlemi (0xAC+32768..+65536) 512×128 PNG'ye doğru çözüldü (`alpha.png`); glif dizileri görünür, üst ~48 satır beyaz dolgu.
- `ui_font_regular.tfn.ckd`: 322 adet 44 baytlık (11×u32 big-endian, 20.12 sabit noktalı) glif kaydı 0xEC'den başlıyor; kayıtlar karakter koduna göre sıralı (33..126, 160..382, 402, 710.., 8211.., 9674, 61441-61442). Alanlar: [0]=15.0, [1]=40.0 sabit; [2]=Unicode kod (<<8); [3..6]=x,y,w,h (×1024 sabit, 512×128 atlasa sığar); [7..9]=kerning/offset değerleri; [10]=0. TFN içinde Türkçe kodlar (U+011E/011F, U+0130/0131, U+015E/015F) zaten kayıtlı; ancak bu kayıtların koordinatları ile çözülen atlas konumları birebir doğrulanamadı (A kaydı doğru görünürken Ö/!/ı kayıtları kayıyor); TFN alan anlamları/atlas eşlemesi hâlâ kesinleşmedi.
- İngilizce metin `bundlelogic_wii.ipk` içindeki `localisation.itf_language_english.loc8` (u32 1, u32 0, u32 6766); SJOP41 loc8 okuyucusuyla uyumlu olması bekleniyor, ancak font/atlas eşlemesi çözülmeden yama üretilmedi.

## S5EP41 — Just Dance 2019 (tamamlandı)

- **Metin:** `bundlelogic_wii.ipk` → `localisation.itf_language_english.loc8`: `u32 1, u32 0, u32 6766` + 6766 × `(u32 id, u32 len, UTF-8)` + 104 bayt kuyruk. `ceviri/localisation.csv` (ID, EN, TR) ile çevrildi; `[C:...]`/`[var:...]`/`[icon:...]`/`[S:...]`/`{...}` belirteçleri korundu, 22 imza uyuşmazlığı İngilizce bırakıldı; 2 Çince metin Türkçeleştirildi; loc8 321409→358846 bayt. IPK 2695 girdi, yalnız loc8 değişti (6823044→6860481).
- **Font:** TFN glif tablosu 322 kayıt (0xEC'den 44 bayt): [2]=Unicode kod, [3..6]=x/y/w/h (20.12 sabit), TR kodları (U+011E/011F, U+0130/0131, U+015E/015F) zaten kayıtlı; atlas `APMC` = Wii TPL CMPR 0x0E (üst 128 satır renk, alt 128 satır alfa; 512×128). Font dosyaları değiştirilmedi; TR metinlerin tüm karakterleri (boşluk hariç 114 karakter) TFN'de mevcut.
- **Yama:** 1 dosya (~6,54 MiB): `files/bundlelogic_wii.ipk`; `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## S2UP41 — Just Dance 2020 (tamamlandı)

- **Metin:** `bundle_wii.ipk` → `localisation.itf_language_english.loc8`: `u32 1, u32 0, u32 7762` + 7762 × `(id,len,UTF-8)` + 104 bayt kuyruk. `ceviri/localisation.csv` ile çevrildi; 22 belirteç uyuşmazlığı İngilizce bırakıldı; `⁄`→`/`; loc8 372646→419074. `bundle_wii.ipk` 3601 girdi (bazıları zlib/lzma sıkıştırmalı), yalnız loc8 değişti; 63658411→63704839.
- **Font:** bundlelogic `ui_font_regular.tfn.ckd` 322 kayıt; Türkçe kodları (U+011E/011F, U+0130/0131, U+015E/015F) mevcut; TR metinlerin 114 farklı karakteri kapsanıyor (eksik 0). Font değişmedi.
- **Yama:** 1 dosya (~60,75 MiB): `files/bundle_wii.ipk`; `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## SUPP01 — Wii Party (tamamlandı)

- **Metin (`locale/en_EU/mess.bin`):** `XMSG` + u32 sürüm + u32 4390 kayıt; kayıt 16 bayt: (ASCII ad ptr, UTF-16BE metin ptr, ASCII anahtar ptr, blob ptr). ASCII havuzu 0x1126c–0x1c430, UTF-16BE metin havuzu 0x1c430–0x58050, blob havuzu 0x58050–son. 4390 kayıt 3449 benzersiz metin. Belirteçler `[c:#rrggbbaa]`, `\[` / `\]` (ör. `\[ba\]`, `\[0\]`), `[r:...]` / `[/r]` ruby. Çeviri sonrası yalnız metin havuzu + metin işaretçileri değişti; 361632→386368 bayt.
- **Font (`system/window/text_box.arc.lz`):** LZ11 + U8; `text_box.brlyt` (0xa0, 0x19c) + `wbf1.brfnt` (0x240, 0x152db8). U8 düğümü 12 bayt: `[u8 tür + u24 ad_ofseti][u32 veri_ofseti][u32 boyut]`; ad havuzu düğüm tablosundan sonra. RFNT: FINF, TGLP (I4 fmt 0, 32×39, 3×31 hücre, 21 sayfa, doku ptr 0x60, 65536 bayt/sayfa), CWDH (1898 glif), 4 method0 + 3 method1 + 1 method2 CMAP. Eksik 6 harf (`ğ, Ğ, ı, İ, ş, Ş`) `brfnt_tr` ile gid 285–290'a eklendi; font boyu değişmedi; arşiv LZ11 401563→437108.
- **Yama:** 2 dosya (~0,79 MB): `files/locale/en_EU/mess.bin`, `files/system/window/text_box.arc.lz`; `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## SE3P41 — Just Dance 2015 (tamamlandı)

- **Metin:** `Bundle_WII.ipk` → `localisation.itf_language_english.loc8`: `u32 1, u32 0, u32 5493` + 5493 × `(id,len,UTF-8)` + 84 bayt kuyruk. `ceviri/localisation.csv` ile çevrildi; 7 belirteç uyuşmazlığı İngilizce; `⁄`→`/`; loc8 238533→262532. `Bundle_WII.ipk` 3398 girdi (213 sıkıştırılmış), yalnız loc8 değişti; 50655566→50679565.
- **Font:** `BundleLogic_WII.ipk` → `ui_font_regular.tfn.ckd` (322 kayıt) ve `ui_font_fat.tfn.ckd` (378 kayıt); her ikisinde de Türkçe kodları (U+011E/011F, U+0130/0131, U+015E/015F) mevcut; TR metinlerin 111 farklı karakteri kapsanıyor (eksik 0). Fontlar değişmedi.
- **Yama:** 1 dosya (~48,33 MiB): `files/Bundle_WII.ipk`; `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## S2EP41 — ABBA: You Can Dance (tamamlandı)

- **Arşiv:** `DATA/files/EXP2.bf` (834448276 bayt) Ubisoft Magma "ABE" BigFile (`ABE\0`, sürüm 5). 0x14d8'de 1098 kayıtlık ad tablosu (200 baytlık kayıt: +12 ad, +100 disk boyu, +120 ofset); veri 0x36fec'den başlar. Kayıt başlığı 0x20 bayt: (sıkıştırılmış boy, açılmış boy, 0, tip). Tip 4 = LZO1X blokları, tip 2 = ham, tip 3 = `<$shadow$>`.
- **Metin:** `16304c48/63/6c/75.bin`: `DEAFBEEF` + anahtar + boyut-12 + hash + `4` + girdi sayısı; girdiler `(u32 anahtar, u32 UTF-16 kod birimi ofseti, 20 bayt ek)`; ardından `u32 birim sayısı` + UTF-16LE dizeler. `ceviri/metinler.csv` (4132 satır, 2612 çeviri); satır sonları ve `/Sxx/`, `/Cxxxxxx/`, `/Fw.../`, `//l2/`, `%s/%d` biçim belirteçleri korundu.
- **Yama:** `EXP2.bf` içinde 4 metin kaydı tip 2 ham blok olarak yeniden yazıldı; diğer 1094 kayıt bayt bayt aynı; 834448276→834449984 bayt. 3 BRFNT fonta (`ArialUnicodeMS_Latinfilter`, `ArialUnicodeMS_JapFilter`, `WiiBitmapFontType1`) Türkçe glifler eklendi. Toplam 4 dosya (~801 MB); `araclar/dogrula.py` 0 hata. Şarkı içi karaoke sözleri `fff*.bin` içinde kaldı, değiştirilmedi. Cihaz/Dolphin test edilmedi.

## RB4P08 — Resident Evil 4: Wii Edition (kısmi tamamlandı)

- **SS `.dat`:** BE `u32` kaynak sayısı + 12 sıfır bayt + `adet×u32` ofset + `adet×4` fourcc (`FNT\0`, `MDT\0`, `EFF\0`, `UWF\0`, `TPL\0`) + 0x20 hizalanmış gövdeler. Yalnız `ss_cmmn.dat` ve `ss_file.dat` yeniden paketlendi; seçilmeyen kaynaklar korundu.
- **MDT:** `u32 sihir, u32 adet, u32 ofset[adet]` + `u16 BE` dizeler (`0000` baş, `0001` son). Kodlar: boşluk `0x80`, `0-9` `0x83–0x8C`, noktalama `0x8D–0x9F`, `A-Z` `0xA7–0xC0`, `a-z` `0xC1–0xDA`, `’` `0x0123`; ç/Ç `0x10F/0x110`, ö/Ö `0xFE/0x104`, ü/Ü `0xFF/0x105`; yeni ğ `0x113`, Ğ `0x114`, ı `0x115`, İ `0x116`, ş `0x117`, Ş `0x118`.
- **FNT:** 8 BE u32 başlık (`0x20`, aralık tablosu ofseti); `0x20`'de TPL (sihir `0x0020AF30`, CI4 1024×H, 16 renkli palet, piksel `TPL+0x60`, 8×8 GX döşemeleri); sonda kod `0x80`'den 2 baytlık (sol boşluk, sağ sınır) aralık tablosu. 12 `_p` fonta ğ, Ğ, ı, İ, ş, Ş glifleri eklendi (0x113–0x118).
- **Kapsam:** `ceviri/strings.csv` 198 dize (`ss_cmmn` 67 + `ss_file` R6–R29 131); yama 2 `.dat` + 12 font = 14 dosya (~2,4 MB); `araclar/dogrula.py` 0 hata. Belgeler/kılavuz, item/düşman açıklamaları, `ss_term`/`ada_rep`, EVD sahneleri, `core.das`/`memcard.das` İngilizce kaldı. Cihaz/Dolphin test edilmedi.

## SJDX41 — Just Dance 3 Special Edition (kısmi tamamlandı)

- **Arşiv/metin:** `DATA/files/JD3.bf` Ubisoft Magma ABE v5 BigFile (2021 girdi; LZO1X parçalı bloklar). Yerelleştirme tabloları `5ecab2f0..f6.bin` (7 dil), her biri 9 bölüm × toplam 3157 dize; `5ecab2f7.bin` 138 kayıtlık BLOCKED yedeği olduğu için bırakıldı. `ceviri/localisation.csv` (ID, BOLUM, EN, TR): 1054 satır çevrildi; `*`, `//`, `/S0.4/`, `%i%%`, `[VAR#1]` belirteçleri korundu; şarkı adları/sanatçılar/kredi isimleri korundu.
- **Yama:** BF içinde 7 tablo ham (tip 2) yazıldı; diğer 2014 girdi bayt bayt korundu; JD3.bf 149758576→150697652 bayt; 1 dosya. `araclar/dogrula.py` 0 hata (2021 girdi/7 değişen, 7×3157 dize CSV ile birebir, belirteç farkı 0).
- **Font:** LyN metin fontu BF içinde tek adlandırılmış kaynak olarak izole edilemedi; `WiiBitmapFontType1.brfnt` / `WiiFontEU.brfnt` (189 kod, ASCII+Latin-1) menü fontuyla eşleştirilemedi; font değiştirilmedi, Türkçe glif varlığı doğrulanamadı. Cihaz/Dolphin test edilmedi.

## R7XE69 — Need for Speed: Nitro (tamamlandı)

- **Metin:** `LANGUAGES/English_Global.bin` EA Global tablosu: 0x24 başlık + 1402 × `(u32 hash, u32 havuz_ofseti)` + tek baytlık metin havuzu; `Labels_Global.bin` aynı hash sırasında anahtarlar. `ceviri/English_Global.csv` (ID, KEY, EN, TR): 1402 kayıttan 1144'ü Türkçe; havuz ve ofsetler yenilendi, sonda gömülü font/veri bloğu korundu.
- **Font:** `GLOBAL/GLOBALB.BUN` (`0xb3300000` TPK parçası) içinde `_NFSBOLD`, `_NFSCONDENSED`, `_NFSMEDIUM` 512×256 GX I4 atlaslar + `0x30201` FNTG kayıtları (198 glif, 16 bayt). Türkçe harfler tek baytlık metinde boş `0x87..0x8C` baytlarına eşlendi (ğ Ğ ı İ ş Ş); 6 glif her üç fonta eklendi, FNTG 198→204. `GlobalB.lzc` JDLZ yeniden sıkıştırıldı.
- **Yama:** 3 dosya (`LANGUAGES/English_Global.bin`, `GLOBAL/GLOBALB.BUN`, `GLOBAL/GlobalB.lzc`); `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## RVYP52 — Call of Duty: World at War (tamamlandı)

- **FF biçimi:** `IWffu100` + `0x19B` + tek zlib akışı; 56 baytlık zone başlığı, PC asset türleri, localize kayıtları. İngilizce 20 FastFile'da 12.452 satır içi localize kaydı (9.206 benzersiz anahtar) Türkçe; `^1` renk kodları, `&&1` yer tutucuları ve kontrol baytları korundu; `ZoneSize` (+0x00) ve `BlockSizeLarge` (+0x18) fark kadar güncellendi, paylaşımlı işaretçili kayıtlar değiştirilmedi.
- **Font:** `code_post_gfx.ff` / `code_post_gfx_mp.ff` içindeki ortak `gamefonts_wii` atlası (512×1024 I4) ve 7 oyun fontuna `ğ, Ğ, ı, İ, ş, Ş` (42 glif; kodlar `0x81, 0x8D, 0x8F, 0x90, 0x9D, 0x9E`); yalnız ASCII içeren 2 geliştirici fontu atlandı.
- **Yama:** `english/` altında 20 `.ff` (~252 MB); `araclar/dogrula.py` 0 hata. `french/` dokunulmadı. Cihaz/Dolphin test edilmedi.

## R6OP78 — Cars Race-O-Rama (tamamlandı)

- **Metin:** `E.arc` içindeki 15 `Loc/E_L_*.bin` dosyası (2591 giriş, benzersiz EN 1629) Türkçe; `CopiedToEnd` dinamik kopyaları dahil; `ceviri/metinler.csv`.
- **Font:** BodegaSans/GarageGothic (`gct` + `cel`, tüm kopyalar; 12 font dosyası) 6 Türkçe glif (`ğ, Ğ, ı, İ, ş, Ş`); Ç, Ö, Ü, ç, ö, ü zaten vardı. `NeutraDisplayTitling26` metrikleri `main.dol` içine gömülü olduğundan değiştirilmedi; o fontu kullanan sonuç metinleri desteklenen karakterlerle sınırlandı.
- **Yama:** `yama/riivolution/R6OP78/files/E.arc` (319592608 bayt) tek dosya (~319 MB); `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## SMOY41 — Michael Jackson: The Experience - Special Edition (tamamlandı)

- **Arşiv/metin:** `DATA/files/MJ.bf` (801110436 bayt) ABE BigFile (sürüm 5, 694 kayıt, LZO1X tip 4); 7 metin kaydı `DEAFBEEF` listeleri (`16304c48/63/6c/75...` ailesi). `ceviri/metinler.csv` 2660 satır, 1213 dize Türkçe; şarkı/albüm/kişi adları korundu. Ek: `ceviri/tutorial_satirlari.tsv`, `ceviri/kredi_sozlugu.py`, `araclar/ceviri_uret.py`.
- **Font:** `ArialUnicodeMS_JapFilter`, `ArialUnicodeMS_Latinfilter`, `WiiBitmapFontType1` BRFNT'lerine `ğ, Ğ, ı, İ, ş, Ş` eklendi; TR kapsaması tam (√ π ≈ kaynakta da yok).
- **Yama:** `MJ.bf` 7 kaydı tip 2 ham blok olarak yeniden yazıldı; diğer 687 kayıt bayt bayt aynı; 801110436→801110316 bayt. 4 dosya (~770,55 MiB); `araclar/dogrula.py` 0 hata. Cihaz/Dolphin test edilmedi.

## SJTP41 — Just Dance: Best Of (tamamlandı)

- **Arşiv/metin:** `DATA/files/JD3BESTOF.bf` ABE BigFile (sürüm 5, 1299 kayıt). Metinler `1730021a/1b/1f.bin` LyN localisation nesnesi: 9 bölüm, 28 baytlık `(tag, ofset)` kayıtları + UTF-16LE dize havuzu. `ceviri/localisation.csv` (3227 satır) + `ceviri/ek_dosyalar.csv` (37 satır); 1730021a'da 1021, 1b'de 1020, 1f'te 1035 dize değişti.
- **Font:** `WiiBitmapFontType1.brfnt` boyutu değişmeden `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi (7362 kod, TR karakter 108, eksik ≈◊ — kaynakta da yok).
- **Yama:** `JD3BESTOF.bf` 3 kayıt ham blok; diğer 1296 kayıt birebir; `JD3BESTOF.bf` + `WiiBitmapFontType1.brfnt` = 2 dosya (~71,38 MiB); `araclar/dogrula.py` 0 hata. FR/DE/IT/ES dosyaları değişmedi. Cihaz/Dolphin test edilmedi.

## RJ2E52 — 007: Quantum of Solace (tamamlandı)

- **FastFile:** `english/*.ff` 8 dosya (common, common_final, common_mp, ui, ui_mp, code_post_gfx, code_post_gfx_final, code_post_gfx_mp); her `.ff` 0xB4'te tek zlib akışı. Localize kayıtları inline `8×FF + metin\0 + anahtar\0` veya anahtar-only `4 bayt + 4×FF + anahtar\0` biçiminde ardışık bloklar. `ceviri/strings.csv` (KEY, EN, TR) 3190 benzersiz metin; blok toplam bayt uzunluğu korunarak yerinde uygulandı (ofsetler/işaretçiler değişmez).
- **Font (Scaleform GFx):** `gfxfontlib.gfx`, `CmFont1_glyphs.gfx`, `cm_ig_font1_glyphs.gfx` DefineFont3 vektör + FontTextureInfo atlas DDS glif ekleme; `cm_ig_font1.gfx` mevcut Türkçe glifler için byte-kod eşlemesi takası.
- **Yama:** 8 `.ff` + 4 `.gfx` + 6 `.dds` = 18 dosya; `araclar/dogrula.py` KONTROL 13, HATA 0. Cihaz/Dolphin test edilmedi.

## Aday araştırmaları (bu tur tamamlanmayanlar)
- **RDKE01 (Donkey Kong: Barrel Blast) TAMAMLANDI:** metin `files/data/text/*.bin` 70 dosyada 453 dize / 315 benzersiz metin (236 çeviri). Biçim: `u32 count` + `count × u32` ofset (UTF-16 kod birimi; gerçek konum `(4+4*count)+2*offset`) + NUL sonlu UTF-16BE havuzu; `FFFF` + komut dizileri (`000D` satır sonu, `000C`, `0004`, `0011`, parametreli `0006`, `0007`, `0009`, `001E`) token olarak korunur, ilk ofset öncesi önek korunur.
- **RDKE01 fontu ÇÖZÜLDÜ:** `files/data/text/font.fnt` (5760 = 0x80 + 11×512): 32×32 I4 GX 8×8 tile blokları (16 tile × 32 bayt), 0x80'den itibaren; kod tablosu 0x42'den 11 `u16`, metrikler 0x58'den 11×2 bayt — bu font tam çözüldü. `files/data/text/defaultfont.fnt` (110752 bayt): 0x40 başlık (`u16 455`), 0x40..0x3CE 455 `u16` kod tablosu, 0x3CE..0x75E **456** × 2 bayt metrik (`(a, c)` = sol boşluk, bitmap genişliği px; `kod[k]` → `metrik[k+1]`; ilk metrik girişi fazladan/boş), 0x75E'de 2 bayt dolgu, 0x760'tan itibaren bitmap akışı. Her kod için sırayla `tw = ceil(c/8)` adet 96 baytlık blok (3 × 8×8 GX I4 tile, satır-major, yüksek nibble soldaki piksel; yön ekranla aynı, çevirme yok). Toplam 1134 blok; dosya tam 0x760 + 1134×96 = 110752 baytta biter (`kuyruk` sanılan 288 bayt son glifin bloklarıdır). `Ç, ç, Ö, ö, Ü, ü` mevcut; eksik `ğ, Ğ, ı, İ, ş, Ş` için uzun karakter testi dışında kullanılmayan 0x391..0x396 kodları bu harflere çevrildi, metrikler `g, G, i, I, s, S`'den kopyalandı, glifler taban gliflerden türetildi (ı: noktasız + uzatılmış gövde; İ: I + nokta; ğ/Ğ: g/G + breve; ş/Ş: s/S + çengel). Yeni font 110560 bayt; `araclar/yama_uret.py` ile 70 `.bin` + font + XML = 71 dosya üretilir; bağımsız doğrulamada 0 hata.
- **R3RP8P (Sonic & SEGA All-Stars Racing, Sumo):** `Resource/SumoToolResources/**/*_{EN,FR,GE,IT,JP,SP,US}.stz` 1442 dosya dil bazlı UI dizgeleri; başlık `u32 0x48` + sıkıştırılmış gövde (yöntem çözülmedi); `*.sif` sahne, `*.xml` ses tanımları. Font dosyası listede yok.
- **RENP8P (Sonic and the Black Knight):** `files/*_{eng,fre,ger,ita,jpn,spa}.one` RenderWare paketleri (GVR/TXD/GNCP/FTE/FCO içeriyor); metin FTE/FCO font ve doku tabanlı; düz metin tablosu yok.
- **S5TPAF (Ben 10: Omniverse):** `Cinematics|EntityTemplates|Maps|Regions` altında `*.loc` (dil bazlı) dosyalar sıkıştırılmış/karışık ikili (başlık `2f a9 c0 56 cd 33 2e 57`), düz metin değil.
- **SF8P01 (Donkey Kong Country Returns):** `files/*.pak` Retro PAK: 0x40 başlık, `STRG` (kaynak adları), `RSHD`, `DATA`; `FrontEnd.pak` içinde `FSMC_*` durum makinesi adları var, yerelleştirilmiş metin kaynak veri içinde gömülü; font kaynakları `FONT_*` (özel Retro font biçimi).
- **RFEP01 (Fire Emblem: Radiant Dawn):** `files/Mess/*.m` (466 dosya, ikili mesaj betikleri; `common.m` içinde `#P035` gibi jetonlar) ve `files/Fonts/*.cms` (LZ10 sıkıştırılmış özel font biçimi); metin kodlaması/font yapısı çözülmedi.
- **SUPP01 (Wii Party):** `locale/<dil>/layout/**/*.arc.lz` LZ11+LZ/U8 NW4R `blyt/brlan/brtex` düzenleri; metin doku/düzen içinde, ayrı font dosyası listede yok.

## 27.12.2026 — redaksiyon ve araç onarımı

- **SJOP41:** 3795 EN kaydı özgün kaynakla birebir; 1396 TR düzeltme (4 boş ve 12 kontrol kodu düzeltmesi dahil). IPK hedefi tek LOC8, diğer 1608 girdi ve meta verileri aynı; 11×3795, 80 bayt kuyruk korunuyor. LOC8 1638795 → 1670621; IPK 5787761 → 5819587. Geçersiz girdi mevcut yamayı silmez; kaynak, ID, kontrol, satır sonu, uzunluk ve sıkıştırma meta verileri için ön kontrol, 4 regresyon testi. Font/XML birebir, bağımsız doğrulama HATA 0. Cihaz testi yapılmadı.
- **RBWP01:** 3275 benzersiz EN kaydı; 2812 TR düzeltme (29 boş dahil). 70 STR, 8633 kayıt, 5762 ekran metni değişti. Ortak metin/metadata işaretçileri ayrı tutulur; özgün metadata/zamanlama ve kontrol kodları korunur. 5 FNC fontun kapsaması tam; bağımsız `dogrula.py` HATA 0; font/XML aynı. Cihaz testi yapılmadı.

## 27.12.2026 — RFNT ortak araç ve R22P01 font düzeltmesi

- CMAP method 2, blok +20 konumunda u16 kayıt sayısı, +22 konumunda sıralı (karakter kodu, glif kimliği) çiftleridir; önceki +20 (glif,kod) okuma/yazma sayacı ve önceki glifleri bozuyordu. Gerçek R22P01 ve RBBP99 fontlarında doğrulandı. Ortak okuyucu, donor seçim filtresi, yazıcı ve 3 regresyon testi düzeltildi; gerekli haritalar doğru scan kayıtlarına yazılır, sınırlar/CMAP sırası korunur, kaynakta var olan harfler yeniden yazılmaz. Geçmiş BRFNT üreten diğer oyunların fontları yeniden denetleniyor.
- R22P01: 166 satır (92 grup), 158 TR düzeltme, 7 CSV×9 ve 6 özgün RFNA→RFNT font×9 = 117 dosya. Önceki yanlış CMAP sayacı (46→14) düzeltilerek 6 font asıl kaynaktan yeniden üretildi; 12 Türkçe harf haritalandı, kullanılan diğer gliflerin pikselleri birebir. Yama SHA aggregate edb99a8300e8cce53200bd2e9e3eb203ade8aa552a18f95c42bc179b66250395. Bağımsız doğrulama ve regresyon HATA 0; cihaz testi yapılmadı.
    
## 27.12.2026 — gerçek Riivolution disk yolları

- WIT çıkarım klasöründeki DATA/files ve files dizinleri gerçek FST yolu değildir. Dolphin RiivolutionPatcher.cpp ApplyFilePatchToFST ve Riivolution Patch Format belgelerine göre köklü disc yolu FST kökünden çözülür; main.dol özel yürütülebilir hedefi başında eğik çizgi olmadan kullanılır. External SD yapısı değişmedi.
- Ortak riivolution_xml.py gerçek disk envanteriyle eşleşir, belirsiz/bulunmayan hedefi reddeder, çıktı atomik yazılır. 56 eski XML/10847 yol düzeltildi, kalan 6 XML oyun bazında onarıldı; tüm 62 XML/12307 hedef bağımsız envanter kontrolünden geçti. 2 regresyon testi. R22P01 bir hayali ue dosyası, RZAPTV üç hayali messages.xml hedefi çıkarıldı. RB4P08 çift DATA/files sarmalı ve SB4P01 eksik LocalizeData kökü düzeltildi. 
- Kaynak: https://riivolution.github.io/wiki/Patch_Format/ ve https://github.com/dolphin-emu/dolphin/blob/master/Source/Core/DiscIO/RiivolutionPatcher.cpp; yalnız disk yolları doğrulandı, gerçek cihaz testi yapılmadı.

## SAVX5G — Alvin and the Chipmunks: The Squeakquel (tamamlandı)
- language.lua 852 kayıt (699 Wii kapsamı, 697 değişen; 153 başka platform özgün bırakıldı). 94 SumoTool DAT/REL çifti, 352 benzersiz UI metni / 732 kayıt; 207 benzersiz çeviriyle 467 kayıt değişti.
- 68 font tablosuna 408 Türkçe bitmap glifi, PTEX CMPR renk + I4 alfa. Özgün glif/doku ve REL işaretçileri korunarak yeniden üretildi. 20 DAT + language.lua = 21 disk dosyası, XML dahil 8.288.863 bayt. Bağımsız dogrula.py HATA 0 ve deterministik. Şarkı/ses/nota değiştirilmedi. Cihaz testi yok.

## 27.12.2026 — diğer redaksiyon ve font onarımları
- SB4P01: 2128/2128, 1529 TR düzeltme; 1289 arşiv, 1707 MSBT, 12132 kayıt, 30641 kontrol kodu, 6 gerçek RFNT font. XML FST yolu LocalizeData. Aggregate 4cccb13589f98dc10106201cd41d76d22a0c01868da20fcef2a4e950a9b5abdf. Bağımsız HATA 0.
- S5EP41: 6766/6766, 3088 düzeltme işlemi; 2694 IPK girdisi özgün, yalnız loc8 değişti, TFN 116 karakter kapsaması, disk yolu /bundlelogic_wii.ipk, HATA 0. Müzik/ses değişmedi.
- RMGP01: 3 font 25 yeni Türkçe glif, IA4 gerçek core/outline ayrı, i'nun noktasını doğru ayırma ve standart CMAP. Diğer RARC girdileri ve 6 metin arşivi aynı; HATA 0.
- R49P01: 6 RARC, 18 font, 169 yeni glif; gerçek TGLP sheet/CWDH genişletmesi, orijinal CMAP, piksel ve metrikler korunmuş; 6/6 HATA 0.
- RZAPTV: 27 yerelleştirme XML'si resmî Türkçe ile birebir, klavye RFNT gerçek CMAP düzeltildi, 28 gerçek FST hedefi, HATA 0.
- Cihaz/Dolphin testi yapılmadı.

## RBBP99 — Bomberman Land Wii (kısmi)
- 15 DIG arşivinde 8985 iç girdi; 150 mesaj tablosunda 9049 çalışma zamanı mesajı saptandı. Ana/ek 5678 benzersiz CSV kaydıyla 8653 (%95,6) mesaj kapsandı, 8046 değiştirilmiş; 396 (24 tablo) ve grafik yazıları bekliyor. 92 özel CI4/CI8 TPL fontunda Türkçe glifler; 29 bitmap etiket ve HOME metinleri.
- 79 offset/length/resize parçası 203337728 bayt; üç gerçek FST hedefi /cddata.dig, /cddata1.dig, /cddata2.dig. Bağımsız doğrulama gerçek kaynakların üstüne XML uyguladı; üç arşiv SHA eşleşti, HATA 0. Yama dosyaları tek tek 100 MB altında. Cihaz testi yapılmadı.
- Standart araclar/yama_uret.py ve araclar/dogrula.py giriş noktaları ana/ek metin üretimine ve bağımsız doğrulamaya bağlı.

## 27.12.2026 — RFNT glif piksel/metrik ve yeniden üretim onarımı
- Ortak BRFNT aracında i noktasını doğru ayırma, IA4/IA8 alfa/yoğunluk düzlemlerini ayırma; özgün CMAP/metrik/piksel korunuyor.
- Pikmin 1: beş dilde 575 özgün glif korunup 6 gerçek Türkçe glif eklendi; 12 Türkçe harf HATA 0. Pikmin 2: altı CP1252 yedek kodu doğru glif ve metriğe bağlandı, 575 diğer glif birebir; 5/5 dil HATA 0.
- Kirby Wii: 9 RFNT, 54 yeni glif; metin/XML değişmedi, font_dogrula.py HATA 0. FlingSmash: 54 RFNA, 166 diyalog/62 CSV, dogrula.py HATA 0. ABBA, Michael Jackson ve Just Dance Best Of üretici/doğrulayıcı yerel kaynak seçimi düzeltildi ve tüm üçü HATA 0. Just Dance Best Of fontunda Türkçe kapsamı tam; ≈ ve ◊ gibi kaynak sembolleri ayrı not edildi.
- Cihaz/Dolphin çalışma testi bekliyor.

## R2KP54 — Don King Boxing: kaynak CSV ile yeniden üretim
- Mevcut yama iki özgün CP1252 XML ile kıyaslandı: 3214 kayıt, 3157 TR değişiklik. 49 benzersiz kayıp `\n` belirteci 83 kayıtta onarıldı; diğer bozuk çeviriler dahil 100 kayıt düzeltildi. `ceviri/boxing.csv` tek kalıcı çeviri kaynağı, ağ/cache bağımlılığı kaldırıldı.
- 6 CP1252 alias glifi gerçek RFNT Türkçe glif/metrikleriyle eşleştirildi ve font tamponu kaydedildi. Özgün kullanılan glifler, XML metin dışı iskeletleri ve kontrol kodları korundu. 3 dosya; bağımsız dogrula.py HATA 0; cihaz testi bekliyor. Tam redaksiyon ayrı.
- SOUP01 Skyward: iki BRFNT font doğrulandı; üretim öncesi `rmtree` kaldırıldı, tüm çıktı bellekte hazırlanır, atomik değişim ve CSV hash koruması. RTZP08 Zack & Wiki: 4617 TRES kaydının 4328'i değişti; XML, kaynak kayıt metadata, etiketler, asli font karakterleri ve Türkçe glifler doğrulandı, HATA 0.

## RNSE69 — Need for Speed Carbon (tamamlandı)
- EA ZDIR 24 byte girişleri, ZZDATA2 arşivi; 5231 kayıt/5230 dolu, 3567 metin değişti. Native 0x39001 Unicode eşleme; title/body/debug FNTG 9+6+6 glif eklendi. HUFF canonical decoder, JDLZ yeniden üretim ve TPK atlas; startup GLOBALMEMORYFILE cache/metadata da düzeltildi. ZDIR CRC non-reflected 04C11DB7 (init FFFFFFFF, sıfıra kadar boyut LSB, xor FFFFFFFF), orijinal ve yeni hash doğrulaması.
- 8 offset dosya kaydı, 1.255.252 payload bayt; /NFS/ZDIR.BIN ve /NFS/ZZDATA2.BIN gerçek FST hedefleri. Bağımsız dogrula.py HATA 0. Cihaz testi yok.

## RNPE69 — Need for Speed: ProStreet (tamamlandı)
- 6863 kayıt; 19 CSV, 4934 TR kapsamı, 4743 değişen; 134 boş ve özgün içerikler korunmuş. Dil bazlı gerçek 0x39001 Unicode histogramı kaynak gösterimini düzeltir, raw_hex/hash/sıralama korunur. MENU/FX/TITLE/BODY 4 fontta 21 yeni glif, all 12 Türkçe harf; özgün piksel/metrikler aynı. JDLZ orijinal/yeni exact roundtrip; GLOBALMEMORYFILE startup cache.
- ZDIR, 01CARS append, 00MOVIES append/cache 4 offset dosya kaydı; 3.615.892 bayt XML dahil; actual FST doğrulandı. Bağımsız dogrula.py HATA 0. Cihaz testi yok.

## RMAP01 — Mario Power Tennis (kısmi)
- Camelot LZ sıkıştırması ve GX TPL çözücü; 296 STPL arşivi 2285 doku, ana menüde 9 raster etiket Türkçeleştirildi. Diğer 10 doku/header korunuyor. Arial Bold font kaynağı tüm 12 Türkçe glifi içerir; gerçek CMPR açılımı görsel doğrulandı. UI raster, oyun içi kodlanmış metin kapsamı henüz çözülmedi.
- /grp_noeeng/menu/mainmenu/mainmenu.stpl FST hedefi WIT ve envanterle doğrulandı; dogrula.py HATA 0. Cihaz testi yok.

## RSVP8P — Sonic Unleashed (kısmi)
- Nintendo LZ11 Sega ONE (ONZ), FCO/ FTE ve GVR IA4 glyph index/table çözüldü; 513 English ONZ tarandı, 451 FCO sheet ve 24707 hücre tanındı. 8 temel ONZ arşivinde 1006 kayıt, 684 Türkçe değişiklik, 132473 bayt yama; 12 gerçek Türkçe glif/arşiv, FTE/GVR özgün veriler ve kontrol kodları korunmuş. NPC/hikâye kapsamı bekliyor, müzik değiştirilmedi.
- 8 gerçek FST hedefi doğrulandı, bağımsız dogrula.py HATA 0; cihaz testi yok.

## 27.12.2026: BRFNT ve Virtua Tennis 4 regresyonu

- BRFNT ortak üretici 12 Türkçe glifi (6 eski hedef + çÇöÖüÜ) destekler. Gerçek font uçları/aksanları kullanılır, kaynak metrik ve kullanılan glifler korunur. S72E01 923 MSBT kaydı/8 font/25 XML; SMNP01 2.475 BMG kaydı/10 font/15 XML; bağımsız HATA 0. Araçlar geçici dizinde üretir; eski yamayı topluca silmez.
- SV4E8P: Sumo değil, Virtua Tennis oyun arşivi resource.bin; XML2/STO 6.236 tekil kayıt, 14.171 runtime kaydı, 7.384 değişik; 59 arşiv girdisi. 5 SFO fontta 30 glif, 24 RGB5A3 ve HOME 14 grafik etiket, 8 HOME metni. Yalnızca 3.830.400 baytlık kuyruk (0x3e658000) ofsetli Riivolution ile değiştirilir. HATA 0. Eğitim videoları ve kalan raster metinler kapsam dışı; cihaz testi yok, durum kısmi.

## 27.12.2026: Conduit 2 ve Sonic Unleashed kapsam genişlemesi

- SC2E8P: 495 BGIB GCS, 293 yerelleştirme arşivi, 3.432 anahtar/3.416 dolu, 17.883 başvuru/16.361 değişik; 124 GFX, DefineFont3 ve GX CMPR atlaslarında 750 ek glif. 291 arşivin yalnızca değişik aralıkları 522 dosya olarak 265.950.416 bayt; 2.319.291.904 akış baytı korunur. Bağımsız HATA 0, ana oyun metni tamamlandı, sistem HOME kapsam dışı.
- RSVP8P: FCO/FTE/GVR glif kaynaklarından elle etiketlenmiş OCR; 1.534 tekil hikâye ve 616 ek ifade. 23.781 fiziksel kayıt/12.867 değişik, 402 ONZ (46.463.143 bayt); NPC, Chip, görev, Wii uyarıları, duraklatma, galeri. FCO aux1 biçem aralığı, aux2 ruby; ayrı başlık/uyarı boyutları korunur. Her değişik atlas 12 Türkçe glif, yinelenen arşiv girdileri korunur. 3 bağımsız doğrulayıcı HATA 0; kalan özel biçimler/raster yazılar nedeniyle kısmi, cihaz testi yok.

## 27.12.2026: Dead Space ve SEGA Superstars Tennis

- RZJP69: GEOM / Filelist.bin indeks ve Filelist.000 içinde 7.196 kaynak/4.141 tekil; 5.541 eski çeviri düzeltildi, iki İngilizce tablonun 14.392 kaydı yamalandı, 28.784 diğer dil kaydı korunuyor. IA8 atlasında 161 eski glif ve 6 ek glif, 12/12 Türkçe. 36.192 indeks + 364.544 font parçası + 3.596.288 metin kuyruğu; arşiv yeniden kopyalanmıyor. HATA0, ana oyun metni tamamlandı; cihaz testi yok.
- RT5P8P: RESOURCE.PAC 4.526 hashli girdi, 56 İngilizce TEXT + 32 dinamik font arşivi. 14.274 runtime / 10.015 değişik; 1.697 tekil / 1.309 değişik. FONT tablosu ve PTEX fmt2 GX CMPR + I4 alpha, 5.712 gerçek glif; özgün iki doku düzlemi korunuyor. 73.728 indeks + 22.073.344 kuyruk baytı, HATA0. HOME ve kalan raster/video kapsam dışı, kısmi; cihaz testi yok.
- R2VP01 eski CMAP sayısı varsayımı düzeltildi, gerçek 165 kaynak kodu + 6 yeni = 171; 234 işaretçi, 12 harf doğrulandı (4 regresyon, HATA0).

## 27.12.2026: Donkey Kong Country Returns ve font regresyonları

- SF8P01: Retro PAK v2 RSHD/CMPD zlib, STRG v3; 79 PAK tarandı, 7.441 STRG, 8.543 runtime başvuru, 679 tekil anahtar. ENGL ve UKEN Türkçe, 8 diğer dil korundu. FONT v5 / TXTR C8 atlas, 6 fontta 42 yeni glif/placeholder onarımı, 370 font başvurusu. 75 PAK, 6.443 asset, 2.628 ofset parça, 8.761.954 bayt; PAK MD5 ve diğer veriler doğrulandı. HATA0, ana oyun metni tamamlandı; HOME/kapalı raster/video ve cihaz testi kapsam dışı.
- 12 glifli BRFNT ortak araç, boş donor bulunmadığında standalone TGLP/CWDH ve bağlı CMAP bloklarını genişletir (c9a5e80), orijinal harita/pikseller korunur. SC8P01 altı, SUPP01 bir, RMCP01 kart_kanji bir font yerel kaynaktan yeniden üretildi ve 12/12 glif HATA0; diğer arşiv üyeleri ve metin/XML aynı. Font-only üretim ve bağımsız denetim eklendi.

## 27.12.2026: Sonic Black Knight, All-Stars Racing ve SOME01

- RENP8P: BE ONE / Sega PRS (1.706 özgün üye), FCO/FTE ve doğal Wii GVR I4. 7.166 fiziksel kayıt/4.875 değişik; 3.057 tekil/2.943 değişik, 17 ONZ 13.926.156 bayt. Görev, hikâye, eşya, galeri, yerel 12 glif. HATA 0; bazı raster menü etiketleri ve bir ileri biçemli hücre kapsam dışı, kısmi.
- R3RP8P: 1.442 STZ 6 zlib blok ve RELO işaretçileri; native TEXT/FONT/PTEX, 12.820 runtime/9.895 değişik, 2.759 tekil/1.868 değişik, 23.670 glif. 359 STZ + 3 HOME dosyası (8 uyarı, 14 bitmap etiket), 38.845.472 bayt, HATA 0. Diğer raster/WristStrap/video kapsam dışı, kısmi.
- SOME01: eskiden arşiv sonuna eklenen ancak CMAP count alanı bozuk fontlar gerçek kaynak U8 üyelerinden yeniden üretildi. 3 metin fontu 12/12, 1.817 BMG mesajı ve 4 XML HATA0; font-only girişi ve bağımsız denetim.

## 27.12.2026: Sonic Colours ve Mario & Sonic Winter

- SNCP8P: CPK TOC/GTOC, U8, XTB dize+stil tabloları; 651 tekil/8.292 fiziksel, 5.332 değişik. 59 U8, RFNT 3.837 orijinal eşleme+6 yeni boş hücre, 12 Türkçe glif. 9 kompakt parça 1.099.144 bayt, 3.180 TOC girdisi doğrulandı; GNCP/TLS/HOME/video kapsam dışı. HATA 0.
- ROLP8P: Sega ONE/PRS dize tablosu, INF/BPP yerel font; 3.417 tekil, 12.560 fiziksel, 11.474 değişik; 632 glif/44 atlas. HOME 8 uyarı ve 14 raster etiket. 135 dosya 3.731.162 bayt. Jenerik/diğer CPK grafik/video kapsam dışı, cihaz testi bekliyor. HATA 0.

## 27.12.2026: Fire Emblem Radiant Dawn ve Twilight redaksiyonu

- RFEP01: 73 EN .m tablo, 21.051 benzersiz/23.452 kullanım, #P üç hane/diğer kontroller iki hane özgün baytlarla. İlk 4.400 segment işlendi; 5.573 dolu, 4.512 değişen kullanım, 3.750 değişen yerel kayıt, 1.240 nontext ve 6.499 diğer metin özgün. 36 .m + 10 native LZ10/I4 font, 60 yeni glif (6 ×10), 4.028.212 bayt. HATA 0. Kapsam kısmi.
- RZDP01: 5.760/8.556 satır dil denetimi yapıldı, 8 regresyon testi ve bağımsız HATA 0, 13.959 tam kontrol kodu; 2c13bc4 / 5a9133d.

## 27.12.2026: Sonic Riders Zero Gravity

- RS9P8P: CVMH/ROFS ISO9660, native OOCH LZ (orijinal sıkıştırma uzunluğu tekrar üretildi), FONTDATF/STLB ve C4 atlas. 879 tekil/1.101 fiziksel, 982 değişen metin; 20 gerçek metin/font paketi, 12/12 glif, özgün glif ID/piksel/palet/metrik korunur. 3 yerinde, 17 ek alana; /Image1.cvm 5 parça 376.273 bayt. 1.629 ISO satırı, CVMH/ZONE/PVD ve tüm diğer üyeler kontrol: HATA 0. Grafik/klavye/video ve cihaz testi kapsam dışı.

## 27.12.2026: Generator Rex

- SRXE52: ResourceLoc iki EN tablo, 1.672 benzersiz/4.792 fiziksel, 3.284 değişmiş; Data.pak chunked zlib/raw .dat yerel biçimi. GFX DefineFont3 41 metin fontu, 410 gerekli glif, 28 taşınan varlık, özgün glyph IDs/outline/metrik korunur. HOME 4 uyarı+14 bitmap etiket. 4 kompakt parça 6.701.706 bayt, HATA 0; sabit GFX grafik/video ve cihaz testi kapsam dışı.

## 27.12.2026: DiRT 2

- R69P36: UI DAT UTF-8 hash/sıra TEXT; 446 tekil, 609 fiziksel, 534 değişen; 5 gerçek /UI DAT. Native PTEX çift düzlemli CMPR renk + I4 alfa, FONT 6×6 yeni glif, 12/12 doğrulandı; orijinal glif/kerning/piksel/diğer dokular, RELO slotları ve .rel korunur. 1.867.968 bayt, HATA 0. Görsel lisans/kumanda uyarısı/diğer grafik yazılar ve cihaz testi eksik.

- RFEP01 güncel ilerleme: 5.600/21.051 segment, 6.899 dolu/5.808 değişen kullanım, 4.393 değişen yerel kayıt, 1.240 nontext ve 5.856 diğer İngilizce kayıt aynen; 50 .m +10 font, 4.498.925 bayt HATA 0.

## 27.12.2026: Sengoku Basara Samurai Heroes

- SB3P08: big-endian MT Framework ARC + GSM glyph-coded MSG, 2.138 EN arşivi, 1.658 MSG varlığı/1.275 özgün blob, 376.807 görünür segment, 21.527 tekil. 1.600 işlendi, 1.420 değişti, 11.590 runtime. Yerel loose+embedded MIF/atlas 184 özgün +2 rezerv+7 gerçek glif (6 Türkçe ve &), 193 toplam. 737 gerçek FST dosyası, 33.244.421 bayt, kontrol ve sıkıştırma korunarak HATA 0. Kalan metinler ve cihaz testi bekliyor.

## 27.12.2026: Red Steel 2 ve Sengoku İngilizce kapsamı

- RD2X41: ABE v4 9.197 directory girdisi, native LZO1X type4 42 hedef; 1.491 unique/1.995 UTF16LE metin, 332 unique/606 Magma UI, 17 font varlığı, 7×6 ek gerçek glif ve 2 native BRFNT (12/12). MotionPlus player.dol BMG153/24 dolu. 5 kompakt dir/EOF tail ve BMG/font dosyası, 23,2 MB, kaynak 792.416.203 bayt değişmedi, sanal uzunluk 813.703.285; iki deterministik üretim ve bağımsız HATA 0. English aktif dil, diğer diller özgün.
- SB3P08 ayrımlı kapsam: 21.527 toplam unique içinden 14.270 gerçek ENG, 351.274 ENG runtime /376.807 toplam. 1.530 ENG, 128 GER/FRE/SPA/ITA MSG varlığı; diğer dil varlıkları native payload byte-exact. 2.150 ENG dolu, 1.928 değişen, 13.207 runtime, 749 dosya 34.482.943 bayt, HATA 0; çeviri ve doğrulanmış yama kısmi.

## 27.12.2026: Twilight Princess tam redaksiyon

- RZDP01: 8.556/8.556 benzersiz metin denetlendi, 8.058 kayit duzeltildi; 15.592 INF1, 9.067 dolu ve 13.959 kontrol komutu eksiksiz. 12 dosya 1,39 MB; 8 regresyon testi OK, bagimsiz HATA 0. Cihaz testi bekliyor.

## 27.12.2026: Mario & Sonic London 2012

- SIIP8P: CIFRALI CRI CPK @UTF TOC, 9.965 girdi; 143 EN XTB, 5.714 tekil/7.334 fiziksel, 6.205 degisen. 146 native hedef (font+HOME dahil), 12/12 Turkce glif, 4 HOME uyarisi ve 14 grafik etiket. Sadece degisen 146 uye 32 bayt hizali CPK sonuna eklenerek 2 Riivolution parcasi, 3.616.320 bayt, HATA 0. Diger diller, ses/muzik ve orijinal kaynaklar korunur. Gorsel/video ve cihaz testi bekliyor.

## 27.12.2026: Avatar Into the Inferno

- RV9P78: PAK v2 BE dizin, UTF-8 LE STR, zlib; 30 EN PAK/348 STR, 920 tekil/14.358 fiziksel/13.774 degisen, 20 SUB 79 tekil/158 fiziksel/140 degisen zaman ve kimlik kodlari aynen; g4rc 44B glyh, normal/wide 6 font varyanti ve 90 kopya 12/12 TR glif. RGB5A3 atlas ikinci sayfa 256 piksel, asil glifler/pikseller ve alakasiz dokular aynen. 8 HOME uyari/14 etiket, 544 PAK uye/474 tasinan, 63 gercek FST parcasi 5.576.256B, HATA 0. Diger diller/ses/muzik korunur; gorsel/video/cihaz testi bekliyor.

- RFEP01 guncel ilerleme: 6.800/21.051 segment, 8.218 dolu / 7.058 degisen kullanim, 4.621 degisen yerel kayit, 1.240 nontext ve 5.628 diger metin aynen; 52 .m + 10 font, 60 Turkce glif eklemesi, 4.665.409 bayt, HATA 0.

- SB3P08 yuksek siklik metin_12400 400 EN tamam; 125.022 runtime karsiliklari. Guncel 2.550/14.270 EN dolu, 2.323 degisen tekil, 138.149/351.274 runtime degisimi, 128 diger dil varligi byte-exact, 749 dosya 34.923.954 bayt, HATA 0.

## 27.12.2026: Skyward Sword tam redaksiyon

- SOUP01: 7.707/7.707 kontrol; 6.962 dolu, 745 ozgun bos, 6.830 EN farkli. 80 MSBT tum source/TXT2/labels/tag/LF/CR ve metin disi metadata korunmus; 85 metin disi varlik byte exact. 2 BRFNT 12/12 TR ve ASCII glif/metrics/piksel aynen. 8 yama dosyasi 2.955.780B, iki deterministik uretim ve bagimsiz HATA 0; cihaz testi bekliyor.

## 27.12.2026: Crash of the Titans

- RQJE7D: 1.851 RCF entries, Pure3D text bibles 12 EN chunk/6 native package; 1.366 tekil/4.186 fiziksel, 863/2.843 degisen. Native Titans Large/Small atlas 237 glif + Turkce ekler, 2x12 TR, orijinal metrik/piksel aynen. 6 P3D member EOF relocation, native /default.rcf indeks ve tail iki parca 7.065.600 bayt HATA 0, diger diller/ses korunur. HOME/bitmap/cihaz testi bekliyor.

## 27.12.2026: Super Paper Mario tam redaksiyon ve PAL onarimi

- R8PP01: 8.538/8.538 tek tek incelendi, 8.528 dolu/10 ozgun bos; US+UK 17.076 native, 8.153 degisen her dil, 108 UK override ile native kontrol/whitespace aynen. Eski sozluk duplicate global|msg_window_item_cancel kaydini eziyordu, positional rebuild. BFN US/EU WID1/GLY1 son aralik 161/163→167/169, MAP3 sirasi ve glyph ID/metrik/pikseller dogrulandi, 162→168/164→170; her font 12 TR. 22 actual FST hedef, 2.658.777 bayt, bagimsiz HATA 0, cihaz testi yok.

## 27.12.2026: Crash Mind Over Mutant, Tatsunoko, Metal Slug

- RC8E7D: RCF 2556 entry, 1183 EN unique/3163 physical,1069/2648 changed,22 P3D member relocation, TGA 269 records six new glyph/12 Turkish, old RGBA/metrics exact, /default.rcf actual FST index+tail 34.891.776B HATA0, other languages and nontext unchanged.
- STKE08: FPK BE record48 and PRS MSB-first native compression; 130 visual rows/124 changed/264 native TEX0/TPL textures,8 FPK/16 parts 6.846.800B HATA0; palette and mipmap metadata, unrelated sources exact. SEQ/custom font and HOME still pending.
- RMLEH4: POD3 737 members CRC-MPEG2,15 changed; 133 unique/258 DOL UI,153 guarded RAM matches,89 Q&A/31 gallery,5 native C8 fonts 60 TR glyphs (42 new/rebound);25 FST parts 1.010.333B HATA0. Runtime memory timing, original arcade bitmap/HOME pending.

## 27.12.2026: Scooby-Doo First Frights

- RQNPWR: native PAK 1.384 indeksli kayıt; !ZLS/zlib, UTF16BE StringTable ortak sonekli dizeler. 1.860 tekil/4.642 tablo-anahtar/10.940 İngilizce kullanım/78 İngilizce tablo; 106 değişen blok. 32 UI +24 altyazı font kopyasında gerçek CI8 atlası altı yeni Türkçe glif, 12/12; kaynak dil glifleri ve ilgili olmayan veriler byte-exact. 69 gerçek FST aralığı (/packfile/packfile.dat), 155.839.350B, HATA 0, 3 regresyon OK; grafik/video/HOME ve cihaz testi bekliyor.

- SB3P08 metin_13600 400 EN tekil işlendi; güncel 2.950/14.270 dolu, 2.709 değişen, 161.425/351.274 runtime (%46), 749 dosya 34.964.657B, 128 diğer dil varlığı byte-exact, HATA 0.

- STKE08 ikinci snapshot: 148 görsel kayıt/138 değişen,278 native doku; HOME 8 EN CSV alanı, 14 grafik etiket, RFNT 108→121 (13 yeni) ve 14→16 sayfa, eski piksel/metrik/CMAP birebir. 371 SEQ opcode (162 UI/209 kontrol),157 değişen çeviri,79 gerçek sabit yuva yamalı; 78 glif/relocation bekliyor. 9 FPK/18 parça 7.048.112B HATA 0; kaynak ve diğer diller korunuyor, cihaz testi yok.

## 27.12.2026: Black Ops ve Far Cry Vengeance

- SC7E52: native IWffu100 v0x1DD zlib 33 FF, 31.646 localize assets (29.035 inline,2.611 shared pointers),13.598 unique. 1.200 incelendi,1.155 değişen,129 original/invariant toplam,12.314 boş; 3.495/29.035 physical changed. Tam kaynak byte budget, CTR, 216 Turkish glyphs (3 mode×6×12), 13 actual FST FF,128.152.096B HATA 0. CSV hash guard, diğer assets/dil/ses byte-exact.
- RCVP41: DAT2 LE 574 records, 23 EN XML/2.755 physical/2.085 unique, 32 brush indices intentionally unchanged, 18 level DAT+357 compiled Lua checked. Magma native maps 3 text fonts x12 Turkish actual DDS DXT3 visuals,470 original glyphs/pixels/maps retained; native icon conflicts use E000-E005 aliases plus UTF8 XML, game runtime untested. 29 updated/545 untouched native resources; original common.dat prefix exact, 2 FST overlays /common.fat and /common.dat tail,447.874B HATA0. Video/görsel ve cihaz testi bekliyor.

- 28.12.2026 SC7E52 ikinci snapshot: 3.080/13.598 dolu (2.806 değişen,274 original/invariant,10.518 boş),8.475/29.035 physical changed,216 gerçek glif,14 FF141.488.384B; native CTR ve byte budget,46 CSV snapshot hash,0 fallback/HATA0. Cihaz testi bekliyor.

- 28.12.2026 SX3P01: 46 yerel kullanıcı TR düzenlemesi korunarak işlendi. Üretici recursive yama silmesini kaldırdı, 1.626 kaynak MSBT anahtar/EN/fiziksel sırası preflight, eksik kaynak hata; bağımsız dogrula.py 1.624 gerçek MSBT/5.253 mesaj/4.008 değişen, 6 dilde 9.745 FST hedefi, 6 ALFT/ALIG glif sınırı+metrik, kontrol sırası ve literal LF sayısı HATA 0.

- 28.12.2026 SB3P08: metin_12000 ve 16400 toplam 800 uygun EN kayıt; 34.806 eligible runtime. Güncel 3.750/14.270 dolu,3.478 değişen,195.991/351.274 runtime (%55,8),749 dosya34.990.015B,128 diğer dil native byte-exact, HATA 0.

- 28.12.2026 R8PP01: 228 ana TR +4 UK kullanıcı düzenlemesi ayrı CSV commit; US/UK 8538 fiziksel each,8153 değişen/dil,2 BFN12/12,22 FST HATA0. SOUP01: 403 kullanıcı TR değişimi,29 native kontrol sıra/LF uyuşmazlığı korunmuş anlamla onarıldı; 7707 kayıt,6962 dolu,6830 native değişen,80 MSBT,85 other assets byte-exact,2 font,8 file2954948B HATA0.

- 28.12.2026 RTZP08 438 kullanıcı TR düzenlemesi işlendi,44 <L> sayısı düzeltilirken kullanıcının tüm kelimeleri korundu; 4617 TRES/4328 değişen, UNBlew.brfnt 4 yeni glif/12 TR, özgün ASCII metrik/piksel,2 dosya HATA 0.

## 28.12.2026: Ghost Squad

- RGSP8P: capdat_e.bin 499 native GVR IA4 caption textures (492 tekil); 4 CSV, OCR metni kullanıcıya ait native contact sheets ile ayrı EN olarak düzeltildi. 499 değişen, 8032B index ve gerçek kayıt boyutları sabit; 2 dinamik ok native piksel/koordinat aynen, IA4 low-nibble ve pad değişmedi. HOME 2/3 16 EN fiziksel metin,29 gerçek I4 etiket,8 P icon unchanged,2 RFNT 108→121 and 14→16 sheets,26 yeni glif. 7 gerçek FST dosyası11.679.140B HATA0, diğer diller/asset exact; GVX mode/HUD menü ve cihaz testi bekliyor.

## 28.12.2026: Modern Warfare Reflex

- RJAP52: 51 gerçek English FF tarandı; 26 native IWffu100 v0x1A2, 13.752 type23 localize (13.153 inline/599 pointer shared), 8.161 tekil. 2.400 incelendi,2.160 değişen/264 original-invariant/5.737 boş,4.381/13.153 physical changed. 2 mod×6 font×12 TR actual visuals, native 512×256 I4 alpha + CMPR color, kontrol simgeleri ve orijinal renk byte exact; Latin1 donor ËÕÌÍàÃ yalnız kullanılmayan EN. 7 gerçek /english/*.ff FST hedefi62.473.440B HATA0; CSV SHA guard ve native byte budget/CTR; kalan metin, HOME/video/graphics ve cihaz testi bekliyor.

- RGSP8P MODE: 60 yerel RGB5A3 sprite metin/etiketi, 4x4 native texture blocks, atlas hedef dikdörtgenleri dışındaki tüm baytlar ve texture/sprite indeks/geometri/UV aynen. MODE.gvx 3.907.100B; toplam 8 FST/15.586.240B, önceki 499 altyazı/HOME ve 26 Türkçe glif HATA0. Diğer GVX kapsamı bekliyor.

- RGSP8P ek HUD/training: /spr/GAME_EN.gvx 121 ve /spr/TRAINING_MODE.gvx 11 yeni RGB5A3 text sprite, tüm diğer atlas baytları/geometri/indeks kesin olarak aynı. Önceki MODE+HOME dahil 221 grafik etiket,499 caption,16 HOME,26 glif; 10 gerçek FST dosyası19.807.260B HATA0. Karışık resim/yazı, diğer format ve atlaslar/cihaz testi bekliyor.

- 28.12.2026 SB3P08 metin_12800,13200,14000,14400,14800 2.000 yeni EN kayıt; 5.750/14.270 dolu,5.408 değişen,261.079/351.274 çalışma zamanı (%74,3),749 dosya34.832.978B,128 diğer dil asset byte-exact, HATA 0.

- 28.12.2026 RJAP52 metin_2400,2700,3000,3300: 1.200 yeni incelenen, güncel 3.151 değişen, 451 reviewed original, 4.559 pending / 8.161 tekil; 5.424/13.153 fiziksel metin, 144 native glif, 11 gerçek English FF 128.395.904B. 26 native kaynak bağımsız doğrulama HATA 0.

- RPGE5D Rampage: Pipeworks BDG 15 native LOC, 503 tekil/758 fiziksel/521 değişen, yalnız İngilizce Wii slotları; diğer dil/platform baytları aynen. 4 native FDF I8/RGB5A3 atlas, 24 yeni Türkçe glif ve büyük harf alias, özgün tile ve metrik korunumu; HOME 8 EN alan,14 I4 grafik etiket,4 ikon aynı,13 RFNT glif. 18 gerçek FST/19 parça13.164.770B bağımsız HATA 0 ve iki deterministik build. Grafik/video ve cihaz testi bekliyor.

- RQ8E08 MotoGP: native MIX 4.442 member, variable opaque encrypted names, original offsets; no-edit byte-exact 17.037.506B; 694 text member (612 explicit English,82 shared fallback) semantic roundtrip 694/694. 1.932 tekil/19.032 fiziksel,1.022 çevrilen/9.644 değişen kullanım,592 değişen metin üyesi+14 font üyesi. 7 native METRICS1 / BABE6638 GX RGBA8 çiftte 42 yeni/42 mevcut Türkçe glif; özgün metrik ve hedef dışı pikseller aynen. English selector Türkçe; diğer diller ve nontext byte-exact. /MENU.MIX 17.041.282B SHA e6ca5aaf; bağımsız HATA 0. Görsel içerik ve cihaz testi bekliyor.

- S5TPAF Ben 10: Vicious Cycle native LZF LOC 195 EN, 2.296 tekil/4.726 fiziksel nonempty, 1.375 çevrilen (2.652 fiziksel),921 kaynak/kapasite/isim/lisans korunmuş. Native eFont 13-byte records 196 BadaBoom dual CMPR 512×512 atlas, 975 multilingual LOC/23.630 text slot scan C1 unused; 6 eşdeğer legacy alias yeniden eşleştirildi, Unicode donor ve özgün glif pikselleri/metric aynen, 12 Türkçe glif gerçek destek. Debug font değişmedi; 68 EN LOC+1 GAM 8.557.783B bağımsız HATA 0. Kapasite nedeniyle kalan metinler ve cihaz testi bekliyor.

- RSWE08 Spyborgs: LCL 1696 big-endian keys/UTF8 native escape tokens, 1.429 tekil/3.012 fiziksel, 1.225/2.600 değişen; iki English LCL ve iki WAD embedded copy, index/32B alignment/absolute name pointers yeniden kuruldu. Audio hash/name/time ve diğer üyeler aynen. 3 WMT/CTX I8/RGBA8 font 26 actual glif, iki HOME 8 EN alan/28 I4 labels/26 RFNT glif,8 icon korunmuş. 6 FST23.409.997B HATA 0; cihaz testi bekliyor.

- RIAP52 Ice Age3 Eurocom GEOM, 356 Filelist.bin records 28B encrypted names, 1.625.536B text.edb US+UK (0801/0803) 1.375 tekil/3.354 fiziksel,1.299/2.712 değişen, 76 invariant. 2 native IA8 512x256 font 12 new+12 existing Turkish glyph,3 digit-only unchanged. Native offsets font in-place and text appended to Filelist.000; 3 actual ranges 2.515.584B, nontext/other language byte-exact. Independent HATA 0, HOME/gömülü görsel, cihaz testi bekliyor.

- SAJP52 Cabela: ARC v512 6087 ARCH members, footer zlib index,2048B sector alignment, native Lua INC CP1254 697 quoted+12 variable=709 reviewed/685 changed; 15 members relocated 6072 exact. 2 native FNT4/GCT C8 fonts196→202 (12 new / 12 TR each),4212 atlas new pixels only, original UV/metrics/kerning unchanged. HOME 8 EN text,14 I4 labels,4 icons preserved,13 RFNT glif. /Data/DATA.arc offset 0x354a8800, single 282624B tail SHAaa65c024; HATA 0 and deterministic build. Embedded graphics/video and device test pending.

- SKUP78 Kung Fu Panda2 native RES Lua 15 text resources,2538 relative address index exact no-edit roundtrip; 2617 unique/2905 physical,2272/2528 changed, FR/DE by key, 2523 audio envelope resources byte-exact. 3 indexed native font atlases 18 new +7 CFX font faces57 vector glif (TR+sirkumflex), full source font already covers TR, 318 interface.res pointer targets exactly same. 5 actual FST1.440.761B HATA0; HOME wiihomebutton_eng.res/gömülü grafik, cihaz testi bekliyor.

- RZZP8P MadWorld: MSD local glyph id 0x1000+n, 8000 LF/8001 space/8002 end, local font-run [[F0/F1]] and native control escapes exact. 697 reviewed/623 changed,72 Dummy+2 invariants. 20 native MTD CI4/IA8 TPL atlas 478 genuine new glyph records; old codepoints/UV/metrics/palette indices exact, 15 IDPAC IDD sections byte exact. HOME 8 English text14 I4 labels13 RFNT glif,4 icons unchanged. 28 actual FST targets27.503.744B HATA0. IDD/EVNT, static graphics/video and device test pending.

- RKMP5D Mortal Kombat Armageddon native SEC string_list/Krypt: 3.142 unique/6.426 physical, 2.980 changed, comment/name invariant, CP1254 ordered control exact. 90 DOL multilingual groups, 70 validated English fixed slots/69 changed; other language and code unchanged. 10 actual font GX CI8 36B metric records120 TR glyph/72 new or alias, 6 digit/icon faces exact. 9 real FST56.069.710B HATA0. Screen-engine graphical/script and other DOL pending; device test pending.

- SKUP78 HOME: two native RES 64B wrappers and 14 relative index fixups, no-edit byte exact. 8 English fields,14 I4 labels,13 RFNT glif,4 icons preserved; 4 raw nontext members incl audio exact. wiihomebutton.res442328B and wiihomebutton_eng.res499032B, previous five output SHA exact. Total 7 FST2.382.121B HATA0; other embedded graphical text/device test pending.

- SDNP41 Just Dance: selective HOME 3 FST 506508B,8 English fields/14 native I4 labels/13 actual RFNT glyphs,4 icons and all original metrics/languages exact, HATA0. WD_bin_wii.bf BIG 19.965.527B, multilingual UTF16BE length-prefixed string rows ID_* around 0xca6e06, embedded Scaleform font markers; main menu/font codec pending. Original WBFS read-only; no music/video modification.


### R2TP41 – TMNT Smash-Up PAL: Nintendo LZH8 ve iki özgün font (28.12.2026)

- COMMON.PAC U8 içinde 0x40 LZH8, iki özgün Huffman tablosuyla yeniden kodlandı, 20 diğer üye byte-exact. On sütunlu sprinter_text.csv hatalı tırnaklardan dolayı 60 sahte satır üretiyordu; gerçek 1.202 kayıt konumsal ayrıştırıldı, PAL EU_ENG 1.012 değişiklik; diğer diller ve kontroller korunuyor.
- DOL IA4 Jkana fontunda altı kullanılmayan harita hücresi Türkçe gliflere ayrıldı, diğer 186 glif ve DOL adresleri aynen; name.brfnt I8 192→198 gerçek glif/13→14 sayfa, eski 192 glif aynen. Her font 12/12 Türkçe. 2 gerçek FST yolu, 12.098.432 B, bağımsız HATA 0 ve iki aynı SHA üretimi. HOME/raster/video kapsamı ve cihaz testi bekliyor.


### SX4E01 – Xenoblade BDAT, RFNA, HOME (28.12.2026)

- BDAT sağlama toplamı, iki baytlık karıştırma algoritması, bağlı özet tablosu ve UTF-8 işaretçileri; statik uygun metin havuzu append-only, ortak/harita paketleri sabit 2048 B sektör/PKH. 603 tabloda 49.409 gerçek referans; 16.204 uygun tekil kaydın 900ü incelendi, 782 değişiklik/1111 fiziksel kullanım. RFNA beş kaynak font, 42 gerçek glif; özgün Huffman ağaçları, GLGR bitleri, piksel/ölçü ve sektör düzeni korundu. HOME 4 EN/14 I4/13 RFNT, dört ikon/diğer diller aynı. Üç hedef 4.174.504 B, HATA 0.

### SEMP4Q – Disney Epic Mickey DICT, CFX DefineFont3 (28.12.2026)

- PACK v1/v2 yerel DICT sözlüğü UTF-8 ve 32 bit göreli işaretçiler, eski havuz korundu; PAL/NTSC ve küçük bootstrap 6.511 tekil/14.495 referans, 1.411 inceleme/1.378 değişiklik, 2.788 Türkçe referans. CFX font_en iki yüzden gerçek DefineFont3 çizim, advance/bounds ve kerning ile gfxfontlib iki yüzüne altışar eksik glif aktarıldı; dört yüzde 48 Türkçe glif, 12 yeni. 4 FST 1.253.242 B, HATA 0; kapsam kısmi.


### RDSPAF – Dragon Ball Z Budokai Tenkaichi 3 AFS1/PAK/Fnt5WII (28.12.2026)

- AFS1 4.039 üye, 50 TXT-UK-B ×300 UTF-16LE sabit yuva; 3.548 benzersiz/4.876 dolu fiziksel. 1.148 incelendi/1.125 değişti, 1.483 fiziksel kullanımı; boyut/işaretçiler ve kontrol karakterleri korundu. 698 yerel PAK, 1.396 İngilizce komut metni, 518 benzersiz etiket/134.072 kullanım, sıfır kapasite geri dönüşü, İspanyolca ve PAD etiketleri aynı. Fnt5WII 4-bit GX içi iki alfa düzleminden beş eksik Türkçe glif boş düzleme yazıldı; eski 208 glif korunur. 58 savaş/9 uyarı, HOME 8/14/13. AFS1 738 ayrı değiştirme aralığı +3 HOME, 15.387.202 B, HATA 0; kalan diyaloglar ve cihaz testi bekliyor.

- RDSPAF çapraz ajan diyalog tamamlaması: 3.548/3.548 incelendi, 3.385 değişiklik, 4.629/4.876 gerçek dolu kullanım, 10.124 boş aynı. 749 AFS aralığı +3 HOME =752 eşleme, 15.639.490 B; bağımsız HATA 0. Gömülü grafikler/cihaz testi bekliyor.


### R3MP01 – Metroid Prime Trilogy yerel PAK/STRG/FONT (28.12.2026)

- MP1/MP2 PAK 0x00030005 ve MP3/ön menü PAK v2, STRG v0/v1/v3; MP1 UTF-16/zlib, MP2 UTF-16/LZO ve MP3 UTF-8/CMPD LZO. Seçimli 25 kompakt PAK kaynak; 2.216 STRG/11.958 EN kullanım/5.121 tekil (3 boş). 2.100 incelendi, 1.705 değişiklik/4.876 kullanım; diğer dil/üyeler korunur. FONT v4/v5 74 native FONT/TXTR çifti, 624 Türkçe/şapkalı glif yeni atlas şeridinde, eski piksel/ölçü/kerning aynen ve UV normalizasyonu. 20 gerçek FST, 942 değişen native üye (794 STRG+148 FONT/TXTR), 76.022.716 B XML dahil, HATA 0. 3.020 dolu kayıt ve büyük dünya PAK kapsamı bekliyor.
- SEMP4Q ikinci paket: 2.611 incelendi/2.547 değişiklik/5.243 fiziksel kullanım; özgün DefineFont3 codepoint/kerning sırası korunacak şekilde alfabetik kod tablosu düzeltilmiş, gerçek glif ve metrikler aynen doğrulandı. 4 FST 1.393.512 B, HATA 0.

- TMNT HOME native menü 0/1 kaynakları byte-exact İngilizce, diğer 7 dil arşivi değişmedi. Her HBM 8 İngilizce/14 I4 etiket/13 gerçek RFNT glif, 4 ikon ve 4 dış/90 iç üye aynı. İki arşiv 878.688 B, SHA99d67687, toplam 4 FST 13.855.808 B; HATA 0 ve önceki COMMON.PAC/DOL aynı.

- SX4E01 ikinci paket: 604 ek kayıt, 600 değişiklik; 1.504/16.204 incelendi, 1.382 değişiklik, 2.788 native işaretçi/5.431 kullanım/59 tablo. common.pkb ve mapbdat.pkb sabit sektör paketleri korundu; 5 FST 6.247.080 B, 603 tablo/49.409 referans bağımsız HATA 0.

- SX4E01 üçüncü paket: 1.200 ek kayıt/1.139 değişiklik. 2.704/16.204 incelendi, 2.521 değişiklik/3.927 native işaretçi/6.887 kullanım/60 tablo. 5 FST 6.268.040 B; yalnız lang/en/static.arc önceki paketten değişti, 603 tablo/49.409 referans HATA 0.

- RDSPAF savaş grafikleri: AFS1 İngilizce üye 43 içindeki 5 yerel PAK yuvası/16 C4/C8 GX doku/22 İngilizce etiket Türkçeleştirildi; 144.425 indeks değişti, çift palet, ölçüler, dış dikdörtgenler ve ilgisiz varlıklar byte-exact. battle.bin SHA35efd3ec, 752 hedef ve XML değişmedi, bağımsız HATA 0.

- SEMP4Q üçüncü paket: 4.711/6.511 incelendi, 4.584 değişiklik, 9.937/14.495 fiziksel kullanım, dört yerel FST 1.624.168 B. Kaynak kontrol imzaları ve DefineFont3 glyph haritası bağımsız HATA 0.

- RDSPAF AFS0 üye4 BPE/DBT açılış: 3 İngilizce ekran, 5 yazı bölgesi/22 C4-C8 tile, 66.649 indeks değişti, 41/68 BPE blok tekrar kodlandı; diğer encoded bloklar, logo/uyarı çizimleri/palet/diller byte-exact. Sabit 115.360 B üyede 110.713 B BPE, offset32768; 753 eşleme/15.754.850 B, HATA 0.

- R3MP01 ikinci paket: 900 ek kayıt manuel incelendi, 3.000/5.121 toplam; 2.602 değişiklik/6.016 fiziksel kullanım, 2.120 dolu kayıt bekliyor. 20 PAK, 1.394 değişen üye (1.246 STRG+148 FONT/TXTR). 74 font çifti/624 gerçek glif aynı; XML dahil 76.019.836 B, HATA 0.

- SEMP4Q tam DCT metin paketi: 6.511/6.511 manuel incelendi, 6.316 değişti, 195 özel ad/teknik/yasal/kontrol kaynakta, 13.957/14.495 fiziksel kullanım. 65 satırda ortak terim düzeltildi; 4 FST 1.822.184 B, 48 gerçek Türkçe glif (12 yeni), kaynak ve denetim imzaları/fontlar bağımsız HATA 0. Gömülü grafik yazı ve cihaz testi kapsamı bekliyor.

- RDSPAF AFS1 üye450 düello/ayar menüsü: 96 İngilizce etiket/29 native GX doku, 483.545 indeks ve 180 BPE blok değişti; 2 sıkıştırılmış alt üye 729.855/769.664 ve 2.538.268/2.556.992 B sabit yuvalara sığdı. Offset314624000, 3.326.720 B. Diğer bloklar/üyeler, paletler, müzik adları ve veriler aynı. 754 eşleme/19.081.570 B, HATA 0.

- SX4E01 dördüncü paket: 1.200 ek kayıt/1.198 değişiklik. 3.904/16.204 incelendi, 3.719 değişiklik/5.125 native işaretçi/8.132 kullanım/63 tablo. 5 FST 6.338.904 B; static.arc ve common.pkb güncellendi, 603 tablo/49.409 referans/fontlar/HOME HATA 0.

- RDSPAF AFS1 450/451: 42 ek grafik etiket (ana menü, görünüm, seçim), toplam 138 EN etiket/48 doku, 642.411 indeks,249 BPE blok; iki native üye sabit slotlarına sığdı. 755 hedef/20.481.726 B, HATA 0.

- RDSPAF AFS1 452/453 turnuva/görev menüleri: 73 ek grafik etiket, toplam211 EN etiket/78 native doku, 1.110.304 indeks/380 BPE blok. Beyaz birincil/şeffaf ikincil paletler ve seçili/normal stiller doğrulandı, sıkıştırılmış çocuklar sabit yuvalarına sığdı. 757 eşleme/30.676.642 B, HATA 0.

- RDSPAF 454/455/461–465/474 273 ek gerçek İngilizce menü etiketi (Evolution Z, mağaza, ayarlar, veri merkezi, hikâye, eğitim, ağ, karakter, Shenron). Toplam484 EN etiket/196 native dokuda 2.517.626 indeks/835 BPE blok. Bütün slotlar özgün sabit kapasitede, paletler/diğer veriler/müzik adları aynen. 765 eşleme/50.600.418 B, HATA 0.

- SB3P08 28 Aralık 1.600 ek gerçek İngilizce kayıt incelendi (15600/16000/16800/17200); toplam7.350/14.270 dolu, 6.951 değişiklik, 294.691/351.274 fiziksel EN kullanım (%83,9), 128 diğer dil MSG varlığı byte-exact, 749 hedef34.649.776 B, bağımsız HATA 0.

- SX4E01 beşinci paket: 1.200 ek kayıt/1.183 değişiklik, 5.104/16.204 incelendi, 4.902 değişiklik/6.317 native işaretçi/9.483 kullanım/72 tablo. 5 FST 6.338.904 B; common.pkb sabit 464.896 B yuva güncellendi, 603 tablo/49.409 referans/fontlar/HOME HATA 0.

- R3MP01 seçili 25 kompakt PAK kaynak kapsamı tamamlandı: 5.121/5.121 kayıt incelendi (3 boş), 4.089 değişiklik/8.334/11.958 EN kullanım, 0 bekleyen kompakt kayıt. 20 FST, 2.284 değişen native üye (2.136 STRG +148 FONT/TXTR), 74 font çifti/624 gerçek glif. Çıktı XML dahil 77.046.076 B; bağımsız HATA 0. Büyük dünya PAK arşivleri ve cihaz testi bekliyor.

- RDSPAF doğrudan BPE üyeleri456–460/466–473/476: 156 ek gerçek hikâye, turnuva ve simülasyon etiketi; 640 menü etiketi/269 GX doku,4.117.364 indeks/1.247 BPE blok. Orijinal sabit kapasiteye güvenli renk/indeks kodla. 475 üç byte-exact EN boot DBT kopyası/24 doku, diğer dil/logolar aynı. 780 eşleme/68.187.234 B, HATA 0. Yeni keşif: AFS1 477/478/480 içinde UTF-16LE karakter/menu/training metin bankaları; kapsam araştırılıyor.

- SB3P08 28 Aralık ikinci ek paket: 1.600 gerçek İngilizce kayıt (15200/17600/18000/18400); toplam8.950/14.270 dolu, 8.533 değişiklik, 314.981/351.274 fiziksel EN kullanım (%89,7), 128 diğer dil MSG varlığı byte-exact, 749 hedef34.505.624 B, bağımsız HATA 0.

- SX4E01 altıncı paket: 1.200 ek kayıt/1.179 değişiklik. 6.304/16.204 incelendi, 6.081 değişiklik/7.497 native işaretçi/10.801 kullanım/78 tablo. 5 FST 6.338.904 B; common.pkb sabit 464.896 B yuva güncellendi, 603 tablo/49.409 referans/fontlar/HOME HATA 0.

- SX4E01 yedinci paket: 1.200 ek kayıt/1.187 değişiklik, 7.504/16.204 incelendi, 7.268 değişiklik/8.684 native işaretçi/12.281 kullanım/81 tablo. 5 FST 6.338.904 B; common.pkb sabit 464.896 B yuva güncellendi, 603 tablo/49.409 referans/fontlar/HOME bağımsız HATA 0.

- RDSPAF 477/478/480 BPE/UTF-16LE: 1.810 benzersiz menü/eğitim/karakter kaydı tamamı incelendi, 1.754/1.882 fiziksel değişiklik, 10 boş aynı. 477 TOC boyutu doğrulanmış boşluğa sığacak biçimde genişletildi, 478/480 sabit; ek 16 kontrolcü grafik etiketiyle toplam 656/274 doku, 4.153.029 indeks/1.265 BPE blok; 783 eşleme/70.935.746 B, bağımsız HATA 0. Ek 212 bankada keşfedilen 1.504 benzersiz kayıt ve kopyaların kapsamı sürüyor.

- RDSPAF tüm doğrulanmış yerel BPE/UTF-16LE menü bankaları: 212 bankada 3.314 benzersiz EN kaydın tamamı, 3.167 değişiklik; 31.989 fiziksel kayıtta 25.740 değişiklik, 3.254 boş aynı. 656 grafik etiket/274 doku/4.153.029 indeks, 3 uyarı kopyası, 1.754 BPE blok; 0 sarmalayıcı yeniden konumlandırma. 783 eşleme/70.935.746 B; bağımsız HATA 0. Kaynak diller, diğer varlıklar ve ses/müzik değişmedi. Karma dekoratif grafik/cihaz testi kapsamı bekliyor.

- SX4E01 sekizinci paket: 1.200 ek kayıt/1.187 değişiklik, 8.704/16.204 incelendi, 8.455 değişiklik/9.933 native işaretçi/13.764 kullanım/94 tablo. 5 FST 6.344.888 B; common.pkb sabit 464.896 B ve static.arc 2.300.920 B güncellendi, 603 tablo/49.409 referans/fontlar/HOME bağımsız HATA 0.

- SEMP4Q HOME ve GFX: 42 CFX, 197 DDS görsel denetimi ve 15 küçük menü PAK yinelenen GFX kontrolü. 8 native CFX içinde 38 DefineEditText gerçek görünür varsayılan Türkçeleştirildi, 2.055 diğer tag byte-exact; yerleşim/font kimliği/ActionScript/lookup/sanat aynı. HOME 8 uyarı/14 I4 etiket, 4 ikon aynen, 13 RFNT glifi eklendi. DCT 6.511/6.316 ve 13.957/14.495 kullanım korundu. 15 FST 2.727.440 B, bağımsız HATA 0. Cihaz testi yok.

- SX4E01 dokuzuncu paket: 1.200 ek kayıt/643 değişiklik; 9.904/16.204 incelendi, 9.098 değişiklik/10.609 native işaretçi/14.646 kullanım/97 tablo; 806 özel ad/teknik kod aynen. 5 FST 6.355.576 B; static.arc 2.311.608 B güncellendi, 603 tablo/49.409 referans/fontlar/HOME bağımsız HATA 0.

- SDNP41 WD_bin_wii.bf gerçek BIG TOC ve TextPackages UTF-16LE byte uzunlukları çözüldü. 215 EN UI/eğitim/sistem kaydı incelendi, 208 değişiklik, 7 invariant; 8 diğer dil/padding/HTML/LF/düğme belirteçleri aynen. FlashPackages 69 CLIP, 13 sabit görünür etiket ve 3 gerçek font yüzünde 18 yeni TR glif, 484 özgün glif/yüz korunarak 12/12 TR. 65 CLIP, 22/24 BIG üye ve tüm media/song names byte-exact; arşiv 19.966.204 B (+677). HOME 8/14/13 aynı; 4 FST 20.472.712 B, bağımsız HATA 0; cihaz testi yok.

- SX4E01 onuncu paket: 1.200 ek kayıt/424 değişiklik; 11.104/16.204 incelendi, 9.522 değişiklik/11.044 native işaretçi/15.200 kullanım/100 tablo; 1.582 özel ad/teknik kod aynen (debug komutları korunur). 5 FST 6.368.440 B; static.arc 2.324.472 B güncellendi, 603 tablo/49.409 referans/fontlar/HOME bağımsız HATA 0.

- SX4E01 on birinci paket: 1.200 ek kayıt/244 değişiklik; 12.304/16.204 incelendi, 9.766 değişiklik/11.298 native işaretçi/15.810 kullanım/102 tablo; 2.538 özel ad/npc/scenario/pc teknik kod aynen. 5 FST 6.373.656 B; static.arc 2.329.688 B güncellendi, 603 tablo/49.409 referans/fontlar/HOME bağımsız HATA 0.

- R3MP01 dünya: 46 ek PAK, 8.504 STRG bankası, 19.922 EN kullanım, 6.153 benzersiz (2.044 kompakt tekrar +4.109 yeni incelendi, 4.048 değişiklik), 13.682 fiziksel değişiklik ve 223 FONT/TXTR çifti/2.031 glif; 26 PAK hedefi 8.728 değişen üye. Varsayılan in-place 6.780 üye/1.948 taşma, 15.827.840 B, WORLD HATA 0. Güvenli yerel birleşik yöntem 25 sığmayan PAK toplam 4.482.357.312 B ve SlideShow 9.184 B küçük ofset yaması, COMBINED HATA 0 root tekrar doğrulandı; tam PAK deneme çıktıları tek tek silindi, depoda yok. Toplam 71 PAK/10.720 bankada 9.230/9.230 benzersiz incelendi, 8.137 değişiklik/22.016 fiziksel, 297 font/2.655 glif, 46 yerel hedef; mevcut 20 kompakt FST korunuyor. Cihaz testi yok.

- SB3P08 final İngilizce MSG paketi: 14.270/14.270 gerçek hedef incelendi, 13.816 değişiklik/343.401/351.274 çalışma zamanı (%97,76), 454 sabit özel ad/teknik; 7.257 yalnız diğer dil kaydı ve 128 diğer dil MSG varlığı aynen. 755 FST 34.812.272 B, bağımsız HATA 0. İlk doğrulama iki renk etiketi/satır sonu sırası sorununu yakaladı, iki kayıt onarıldı ve üreticinin preflight kontrolü birleşik tag+LF sırası olarak sıkılaştırıldı; tekrar HATA 0. Kaynak E salt okunur, grafik/video/cihaz testi kapsam dışı.

- RGSP8P ek native sprite paketi: 332 yeni gerçek RGB5A3 grafik etiketi, toplam 464 GVX/12 atlas, 60 MODE ve 29 HOME (553 etiket). 499/492 altyazı, HOME 16 alan/26 RFNT glifi aynı; sprite geometrisi, rütbe rozetleri, alt çizgi ve değişmeyen tüm baytlar aynen. 20 FST 50.160.200 B, bağımsız HATA 0. Remaining mixed-art/atlas and hardware test pending.

- SX4E01 on ikinci paket: 1.200 ek kayıt/983 değişiklik; 13.504/16.204 incelendi, 10.749 değişiklik/12.361 native işaretçi/16.960 kullanım/104 tablo; 2.755 invariant. 5 FST 6.391.880 B; static.arc 2.347.912 B güncellendi, 603 tablo/49.409 referans/fontlar/HOME bağımsız HATA 0.

- SX4E01 on üçüncü paket: 1.200 ek kayıt/610 değişiklik; 14.704/16.204 incelendi, 11.359 değişiklik/12.973 native işaretçi/17.601 kullanım/108 tablo; 3.345 teknik kod/özel ad invariant. 5 FST 6.402.936 B; static.arc 2.358.968 B güncellendi; 603 tablo/49.409 referans/fontlar/HOME bağımsız HATA 0.

- RGSP8P ikinci ek native sprite paketi 317 grafik (CARD90, ANIME_GAME137, ENDING75, MISSION1–3 15); 18 GVX atlasta 781, MODE60, HOME29=870 grafik etiket. ENDING kişi adları/özgün çizimler ve DOL referansı olmayan CARD2/ANIME_GAME___/GAME_ENNNN alternatifleri aynen. 26 FST 71.218.688 B, 499 altyazı/26 RFNT glif, bağımsız HATA 0. Karma paneller ve donanım testi bekliyor.

- SX4E01 tüm çıkarılan BDAT metinleri: 16.204/16.204 incelendi, 12.476 değişiklik, 3.728 teknik/özel ad invariant, 0 bekleyen. 14.181 native işaretçi/18.966 kullanım/122 değişen tablo, toplam 603 tablo/49.409 kullanım doğrulandı. 5 FST 6.425.016 B; static.arc 2.381.048 B, 5 RFNA font 42 gerçek TR glif ve HOME 4/14/13 korunarak bağımsız HATA 0. BDAT dışı script/grafikler ve donanım testi ayrı kapsam.

- RFEP01 4.000 ek metin parçası incelendi; 10.800/21.051 dolu, 10.129 benzersiz değişiklik, 12.454 dolu kullanım/11.200 değişen kullanım/5.147 değişen native kayıt. 52 metin +10 font, 62 FST 4.992.885 B, 60 Türkçe glif; 1.240 özgün nontext ve 5.102 diğer metin kaydı aynen; ordered HEX/LF ve native encode, bağımsız HATA 0. Kan Sözleşmesi ve Şafak Bakiresi terminolojisi tutarlı.

- RGSP8P üçüncü native grafik paketi: 33 döndürülmüş RGB5A3 etiket ve COMMON 5 CMPR gerçek metin (820 native 4x4 blok, hedef dışı blok/piksel ve artı ikonu exact). 814 GVX +5 CMPR+60 MODE+29 HOME=908 grafik etiket; 499 altyazı/26 RFNT glifi; 27 FST 71.599.216 B bağımsız HATA 0. Dinamik ASCII klavye, karma fotoğraf ve karışık sayısal boşluk alanları kanıtsız değiştirilmedi; donanım testi yok.

- SB3P08 HOME ve strap: 4 İngilizce HOME alanı/14 I4 etiket/13 RFNT glif/4 ikon aynen, diğer dil ve 2 ses U8/config byte-exact; strap 2 İngilizce ekran/4 metin dikdörtgeni/50.868 piksel, 12 diğer ARC üyesi ve dış piksel/çizim/logolar aynen. MSG kapsamı korunarak 757 FST 37.370.028 B (HATA 0 bağımsız tekrar). Diğer 525 özgün TEX görsel denetimi ve donanım testi sürüyor.

- SX4E01 script/en/script.pkb içindeki 670 SB blok/79.381 section4 kayıt (19.311 gerçek benzersiz görünür EN, 24.041 fiziksel kullanım) native sabit UTF8 kapasitesi, 2/4 bayt ofset, BE rotasyon ve sıralı kontrol imzasıyla çözüldü. İlk 200 kaydın 622 fiziksel kullanımı/25 blok değişti; script SHA ff7c0714. Menü 92 özgün +46 aynı kaynaklı TPL etiketi=138, özgün palet/format/boyut, ikon ve 82.796.928 hedef dışı bayt aynen; menu SHA40e4b2a0. Önceki 5 dosya SHA aynen; tüm 7 gerçek FST 113.783.224 B bağımsız HATA 0. 19.111 script çevirisi ve 373 eğitim görseli (248 benzersiz) ile cihaz testi bekliyor.

- SB3P08 ilk yerel TEX grafik paketi: 155 görünür metin etiketi, 31 özgün native doku, 67 fiziksel kopya, 840.017 değişen piksel referansı. Palet/ hedef dışı hücreler ve önceki MSG/HOME/strap doğrulaması aynen. 760 FST 37.943.589 B, bağımsız HATA 0; kalan grafikler ve cihaz testi bekliyor.

- SB3P08 A+B TEX: toplam 372 görünür etiket, 200 özgün doku, 1.103 fiziksel kopya, 5.561.795 değişen piksel; 44 görev başlığı 512×34 mantıksal şerit iki 256×34 parça halinde, y≥68 özgün art exact. 1.006 FST 67.016.960 B, bağımsız HATA 0; MSG/HOME/strap korunur. Diğer grafik ve cihaz testi bekliyor.

- SB3P08 C TEX: toplam 595 görünür etiket, 293 özgün doku, 1.217 fiziksel kopya, 7.999.649 değişen piksel; 1.097 FST 71.423.335 B, bağımsız HATA 0, MSG/HOME/strap exact. 232/525 EN-locale doku düzenlenmedi: çoğu özel ad/ikon/logo/sayı/boş; 8 karma tutorial kartı, 7 özel unvan atlası, 2 etkinlik art ve birkaç karma menü kanıtlı temiz zemin/maskesiz korunur; donanım testi yok.

- RFEP01 ek 4.000 kayıt: 14.800/21.051 dolu, 14.067 benzersiz değişiklik, 16.859 dolu kullanım/15.531 değişen kullanım/5.850 native değişen kayıt. 54 mesaj + 10 font=64 FST 5.377.982 B; 60 Türkçe glif, 1.240 nontext ve 4.399 diğer metin exact. 3 çok uzun ara sahne girdisi 69 alt diyalog; sıralı HEX/LF ve gerçek native encode doğrulandı, bağımsız HATA 0. 6.251 parça ve cihaz testi bekliyor.

- SB3P08 son kesin grafik etiketleri: 600 etiket/297 doku/1.227 fiziksel kopya/8.021.163 değişen piksel; 1.097 FST 71.429.790 B, HATA 0. Zenny birimi MSG sözlüğüyle aynı, Kaydet/Yükle parantezleri ve beyaz konuşma balonu sınırı exact. 8 karma tutorial kartı diğer dört dildeki özgün varyantlarla karşılaştırıldı, başlık örtüşmesi %5,4–40,9: ayrı metin ya da kanıtlı temiz arka plan yok, özgün art korundu. Kalan 228 TEX çoğu özel ad/logo/ikon/sayı veya karma art. Donanım testi yok.

- SX4E01 ikinci script paketi: 3.400 yeni, toplam 3.600/19.311 görünür kayıt incelendi; 3.597 benzersiz değişiklik/7.733 fiziksel kullanım/74 SB blok, 3 invariant; tüm 670 blok/79.381 giriş doğrulandı. script SHA8b6dc86e, sabit 23.973.888 B; diğer 6 dosya ve XML exact, 7 FST113.783.224 B, bağımsız HATA 0. 15.711 script ve 373 eğitim görseli/cihaz testi bekliyor.

- RFEP01 tam ana metin ve native HOME/TPL: 21.051/21.051 incelendi, 19.993 benzersiz değişiklik/1.058 invariant; 23.452 dolu/21.750 değişen fiziksel kullanım/8.871 değişen native; 1.240 nontext/1.378 diğer metin byte-exact. 60 mesaj +10 font +2 HOME +44 grafik=116 FST8.152.529 B; 60 native oyun glifi ve 13 RFNT HOME glifi, 4 EN alan/14 I4 HOME, 4 oyuncu ikonu/86 diğer U8/diğer 6 locale aynen. 42 İngilizce bölüm başlığı +4 saf RGB5A3 normal/geniş File Menu etiketi, 38 diğer TPL dokusu ve native metadata aynen. 3 karma art-back label için temiz zemin kanıtlanmadı, e_ch0000 Japonca yer tutucu, video/diğer sanatlı grafik ve donanım testi ayrı. Tüm üretim ve bağımsız HATA 0, CSV eşzamanlı hash guard, manifest6db4bb54 XML07091351.

- Ortak Git checkout regresyonu: önceki `*.csv text eol=crlf` kuralı native UTF-16BE HOME yama CSV’lerine hatalı CR baytı ekliyordu (RFEP01 home.csv 3.674→3.720 B; SHA0d7bfd0d→ddaca3b0). Yalnız üretilmiş `**/yama/**/home.csv` ve `home_nosave.csv` için -text -diff. 21 mevcut BOM FEFF native dosyanın çalışma ağacı, Git blob ve checkout-filter baytları artık birebir, HATA 0. Normal çeviri CSV’lerinin CRLF kuralı değişmedi.

- 28.12.2026 SC7E52: 4.080/13.598 dolu (3.774 değişen, 306 korunan, 9.518 boş), 11.246/29.035 fiziksel alan değişti; 216 doğrulanmış glif, 30 FF, 372.585.760B, native CTR/byte budget, bağımsız HATA 0. Cihaz testi bekliyor.

- 28.12.2026 RMAP01: 158 CMPR raster etiket, 8 Camelot LZ/STPL 1.317.725B. Menü fontu Türkçe glif destekli raster; RGB5A3 ve I4 gibi hedef olmayan formatlar karışık bankalarda korundu. Kaynak doku SHA, gerçek FST, TPL geometri ve hedef dışı baytlar bağımsız HATA 0. Opak siyah etiketler gerçek sınırda, transparan etiketler boş alan içinde yerleştirildi. Diğer ekranlar ve cihaz testi bekliyor.

- RMAP01 HOME: 8 gerçek FST dosyası (1.083.568B), 17 fiziksel EN alanı, 32 etiket (29 I4, 3 I8), 2 RFNT x14 glif; 8 ikon/diğer diller ve config korunmuş. Tüm yama 16 hedef/2.401.293B HATA0. 5 native UTF16BE HOME CSV, network dahil, Git checkout byte-exact.

- RMAP01 610 CMPR etiket/85 STPL (+8 HOME), 251 yeni görsel denetim +201 birebir format/boyut/SHA256 eşleşmesi. 93 FST/5331318B HATA0, 32 gerçek kodlanmış doku örneği görsel incelendi.

- SC7E52: 5.080/13.598 dolu, 4.725 değişen, 355 korunan, 8.518 boş; 14.100/29.035 fiziksel, 216 glif, 30 FF372.583.328B, HATA0. Kök *.csv eol=crlf 35 CSV snapshot hash’ini, 279 native LF kaydını checkout’ta değiştiriyordu; oyun yerel metin_*.csv -text ve 46 dosyada git cat-file --filters byte-exact regresyon testi.

- SX4E01 9.800/19.311 incelendi (9.760 değişen,40 korunan,9.511 boş), 14.259 native kullanım 294/670 blok; 7 FST 113.783.224B HATA0, script bbb1153c, 155 CSV checkout birebir. BDAT/menu/font/HOME aynı.

- RJAP52 4.602/8.161 dolu, 4.074 değişen 528 korunan 3.559 boş, 6.351/13.153 fiziksel, 144 glif, 11 FF128.395.968B HATA0; CSV checkout exact.

- RBBP99 8662/9049 runtime, 8068 değişen, 92 TR font +8 CP932 56 donor glif, 9 coffee istemi ASCII geçici; 383 gameplay listesi bicimli korunmuş, 4 bilinmeyen, 88 fiziksel parça209.870.848B HATA0.

- STKE08 137/157 native SEQ, 58 ek gerçek TR alternatif, 148 grafik/278 doku, 9 FPK7048096B, HOME8/13, HATA0. 20 aksan/slot, native mapping kanıtlanmadan DOL/font bozulmadı.

- Native CSV checkout regresyonu: RFEP01 54 CSV/14.215 ve SB3P08 55 CSV/15.154 kayıt Git CRLF filtresiyle gerçek alan içi LF değiştiriyordu. Oyun yerel *.csv -text ve --renormalize; doğrulanmış çalışma ağacı baytları yeni blob/checkout ile birebir, iki oyunda yeniden HATA 0.

- RQ8E08 336 ek EN-default mesaj bankası (168 BE/LE exact pair), 60 yeni unique, 1992/1108 değişen, 21582 physical/11402 değişen,1030 selected banks882 changed members14 font. MENU.MIX17045570B HATA0; DATA/GFX native message bank bulunmadı.

- RGSP8P +33 karma native sprite; 847 GVX +60 MODE+5 CMPR+29 HOME=941 graphics, 499 captions/492 unique,26 RFNT,27 FST/71599216B HATA0. Kaynak sabit arka plan ve dinamik alan/ikonlar byte-exact, fotoğraf kompozitleri korunmuş. CSV checkout exact.

- SC7E52 6080 incelendi, 5559 changed/521 invariants/7518 pending,16430/29035 physical,216 glyph,31 FF391556064B HATA0.

- RMAP01 834 CMPR/126 STPL (+8 HOME) =134 FST/5892790 B HATA0, 123 görsel tanım +101 birebir SHA/geometry, 32 native doku örneği. Skor, servis, mini oyun/kredi rol metni.

- RZDP01 326 TR user revision only, EN metadata unchanged; 8 test OK, HATA 0 15592 INF1/9067 filled/8556 unique/13959 controls; 12 FST regenerated, native CSV checkout exact.

- SC7E52 7080 reviewed,6472 changed608 invariants6518 pending,18361/29035 physical,216 glyph,31 FF391556032B HATA0.

- RGSP8P +8 exact isolated native sprite,855 GVX+60MODE+5CMPR+29HOME=949,499 caption,26 RFNT,27 FST HATA0; 7 photo/2 mixed frames preserve.

- RMAP01 STRAP 4 EN screens,8 rects 15338 CMPR blocks, outside byte-exact,4 encoded preview visually verified. 126 STPL+8 HOME+2 STRAP=136 FST/5985804B independent HATA0.

- Depo genelinde Git CSV checkout regresyonu: 416 kaynak CSV dosyasında 73.048 literal LF kaydı saptandı. Oyun bazında ceviri/.gitattributes *.csv -text, git add --renormalize ve HEAD filter/worktree byte-exact kontrolü; doğrulanmış yerel girdiler değişmedi. python -B araclar/csv_checkout_dogrula.py tam depo denetimi: 966 CSV, 0 değişen yerel alan, 0 UTF16BE yama bozulması, 0 filtre hatası. 15 byte farkı yalnız aktif SC7E52/SX4E01 çalışma CSV’leri; checkout bozulması değil. Araç salt okunur, aktif çalışmaları değiştirmez.

- SC7E52 8080 reviewed,7432 changed648 invariants5518 pending,19752/29035 physical,216 glyph,32 FF411923072B HATA0.

- RMAP01 caution RGB5A3 7 text rect,55257 pixels exact outside; 2 source warning bubble+1 tutorial title. 139 FST/6352443B HATA0.

- SX4E01 12800/19311 filled,12732 changed68 invariant6511 remaining,17354 physical343/670 blocks,7 FST113783224B HATA0. UTF8 BOM bug fixed using utf-8-sig + exact header; 155 editable CSV checkout exact. Script9b60db37.

- RQNPWR PAK502 HOME U8 exact 8EN/14I4/13 RFNT/4 icons,16 character-title copies +4 strap rectangles,21582 CMPR changed blocks, all outside/padding/3 lowest mips exact;1384 records112 changed78 tables10940 EN1860 unique56 fonts;74 XML ranges156374885B HATA0.

- SC7E52 9080 reviewed,8415 changed665 invariants4518 pending,21383/29035 physical,216 glyph,32 FF411921184B HATA0.

- RMAP01 8 shot tutorial bodies RGB5A3: source donor rows per column constant, independent edge-connected component checks preserve swoosh/frames/icons; all 8 actual decoded preview read. 15 caution/tutorial rect197280 changed pixels, 139 FST HATA0 script da18bbab; decorative header words retained.

- SC7E52 10080 reviewed,9398 changed682 invariants3518 pending,22837/29035 physical,216 glyph,32 FF411920544B HATA0.

- RMAP01 3 additional tutorial window bodies RGB5A3; exact opposing native row donor, semitransparent alpha and independent edge checks, all 3 native decoded previews checked. 18 rects 250665 changed pixels, 140 FST6433005B HATA0 hash bbce2545. Stylized headers and non-English texture unchanged.

- SX4E01 16800/19311 filled,16713 changed87 invariant2511 remaining,21345 physical421/670 blocks,7 FST113783224B HATA0. Script4217cbfc.

- R69P36 3 HOME source SHA-256 exact ROLP8P, locally reproducible CV/bitmap/font patches, source/out SHA match, 8 English messages/14 I4/4 RFNT glyphs; full HATA0 446 unique/609 physical/534 changed,6 native fonts,8 actual disc targets2307840B. Sparse status corrected using fresh validators SRXE52,ROLP8P and documented prior checkpoints RD2X41/SNCP8P/RS9P8P (original giant archive extractions absent after cleanup; no unnecessary extraction).

- RJAP52 5602 reviewed,4613 changed989 invariant2559 pending,7231/13153 physical,144 glyph,12 FF145274624B HATA0.

- R69P36 single CMPR PTEX format0 safety textures, 2 screens,4 exact text rectangles1186 changed blocks, all non-target raw data/header exact; both decoded previews visually verified,9 FST2538368B HATA0. Legal source graphics preserved.

- SC7E52 11080 reviewed,10379 changed701 invariant2518 pending,24469/29035 physical,216 glyph,32 FF411921184B HATA0.

- RQJE7D/RC8E7D HOME sources: exact same source ENG U8/RFNT, RQJE7D original seven columns (EN unique quoted, no TW fallback); RC8E7D ten columns exact R69 source. Each 8 English fields/14 I4 labels/4 RFNT glyphs, other locale/member exact, native full RCF HATA0. RQJE7D 5 parts7503926B, RC8E7D 5 parts35331648B; RCF payload unchanged.

- RJAP52 6602 reviewed,5052 changed1550 invariant1559 pending,8100/13153 physical,144 glyph,24 FF343660704B HATA0.

- SX4E01 complete extracted script 19311/19311 reviewed,19193 changed118 invariants0 blank,23858 physical489/670 blocks,7 FST113783224B HATA0. Script b3d01c4c; BDAT16204/16204 remains complete. Remaining tutorial graphics/device test, no claim of whole game complete.

- RMLEH4 HOME2 and HOME3 exact source hashes, seven columns; 16 EN fields,29 I4 labels (HOME3 tx_btn_L_12 Operations Guide -> Kullanım Kılavuzu),8 RFNT additions. Actual visual guide preview checked. Full DOL/POD base HATA0 plus 6 HOME;31 file nodes153 RAM1898905B.

- STKE08 155/157 fixed-slot SEQ,18 new reviewed exact native text synonyms, source opcode/sizing verified, DOL unchanged. 2 entries CROUCH/LOAD native CFont glyph mapping not proven, retained. 148 graphic/278 textures,8 HOME/13 glyph,9 FPK/18 parts7048064B HATA0.

- SC7E52 strict complete 13598/13598 reviewed,12706 changed892 invariants0 pending,26991/29035 physical,216 glyph,33 FF422322272B independent HATA0. Main native text corpus complete, graphics/device test pending.

- RJAP52 strict complete 8161/8161 reviewed,5964 changed2197 invariant0 pending,9071/13153 physical,144 glyph,25 FF359934432B HATA0. Main native text complete; graphics/device testing pending.

- RIAP52 HOME 8/14/4,6 targets2955456B; RSVP8P HOME8/14/4,405 targets46903015B,402 baseline exact; RENP8P HOME8/14/13,20 targets14432636B,17 baseline exact; S5TPAF HOME4/14/4 (no home_nosave in FST),71 targets8994487B,69 baseline exact. Root separately reran each full independent native validator; HATA0. Source locale/member/metrics preserved.

- RKMP5D HOME8/14/4 and full HATA0 12 FST56508036B; RCVP41 HOME2+3 16/29/8 and full HATA0 8 parts1336446B; RD2X41 HOME8/14/4 targeted HOME-only HATA0,8 parts23648009B, 5 prior files and XML nodes byte-identical, large original ABE not reextracted (prior validation preserved). All actual source verified, no changes to E source.

- SX4E01 tutorial CMPR first group 15 unique/22 physical,50 CSV ROIs/67 physical text regions,30390 native 4x4 subblocks; all outside pixels, icons and baked gameplay screenshot exact. Actual previews checked. Menu c820c151, 7 FST113783224B full HATA0; script/BDAT unchanged.

- R3MP01 four exact identical source HOME U8 archives: 56 I4 labels,40 native odd-width I4 prompt rows,16 player icons/8 button icons/156 other members exact. Compact base 20 PAK2216 STRG11958 uses8334 changed74 fonts624 native glyphs, independent full HATA0. 24 compact targets78423296B; 26 local world targets unchanged.
- RBBP99 2 native CMPR Wii safety textures, 4 text regions2179 changed tiles; 88 patch parts209870848B, 87 outputs byte exact, only group16 changed. Native independent HATA0; 383 gameplay puzzle entries and 4 EN/FR identical raw entries with unproven glyph map preserved.

- RMAP01 3 controller-isolated instructional labels (mirrored Next preserved) +8 minigame name atlas RGBA8. 29 text rectangles297717 native pixels; artwork/non-ROI exact,141 FST7482568B HATA0. Source 21 photo rules labels merge into art/arrows, preserved.

- R3RP8P 2 native CI8 RGB565 palette safety screens4text regions138328 changed indices; exact palette/headers/outside pixel indices, source artwork and native text proof, 363 FST39461056B HATA0. 359 STZ+3 HOME prior output exact.

- SX4E01 tutorial second group +19 unique/+28 physical. Cumulative34 unique50 physical,130 CSV ROIs185 physical,93564 changed CMPR 4x4 blocks; previous first group and source screenshot/art exact. Actual native decoded previews inspected. Menu SHA8169f891, full 7 FST113783224B HATA0. 323 physical/214 unique remaining.

- SRXE52 StrapReminder/en.tpl native 2 RGBA8 safety textures,4 text regions55163 changed pixels, all non-ROI/raw palette/header art exact, both decoded visually checked. Prior main and HOME outputs exact,5 output parts9159434B full HATA0.

- SDNP41 four actual English RGB5A3 straps (A0/A7 byte-identical per aspect),8 text ROIs84008 changed pixels; source native proof,8 FST23345288B full independent HATA0 (old BIG/65 CLIPs/media exact). SJDX41 four RGB5A3 straps with MotionPlus variants,8 ROIs79000 words, independent native HATA0 and source padded columns exact; original existing JD3.bf SHA0d2f4235... identical, no original BF reextraction; 5 XML file nodes. Music/audio untouched.

- RZZP8P six English strap TPL paths,4 unique source hashes+2 exact aliases,8 unique images,16 unique/24 physical source-proven ROIs34740/52110 CMPR blocks. All eight native previews visually verified, prior 28 outputs exact,34 FST29658752B full HATA0.

- STKE08 2CBE native debug text renderer (not CFont), actual IA4 256x80 + 96 source UV rectangles: source DOL SHA and dispatcher/GX code guard, all original aliases/full linear halos identical, native resized donor glyphs ÇÖÜ mapped unsigned 0x80..82; 114 guarded RAM ranges 9039 payload/6027 actual changed bytes, source outside data and code/section untouched. 157/157 SEQ HATA0, 148 gfx278 copies8HOME13glyph9FPK18parts7048080B. Runtime hardware/Riivolution timing not tested.

- SX4E01 third tutorial group reviewed temp proposal, preserved all 130 prior CSV field values exactly (no embedded LF normalization) and added140 new rows; cumulative59 unique80 physical270 CSV ROIs352 physical regions169773 native CMPR blocks. Full independent HATA0 source outside/existing assets exact, same proposed menu SHA e54a22c1,7 FST113783224B. 293 physical/189 unique remaining.
- RB4P08 standalone Wii strap_eng.tpl RGB565 512x336,2 exact source text regions10946 changed pixels, red highlight and artwork preserved. Prior 14 output SHA exact,15 FST2864082B root full HATA0.

- RKMP5D standalone HomeButton2/wii-strap.tpl RGB5A3 768x512, 2 text-only regions 22049 changed native words, red highlight and art/source outside preserved, 12 prior targets exact, full 13 FST HATA0.
- RD2X41 16 actual English native RGB5A3 strap paths (8 unique, 8 exact aliases), standard/MotionPlus and both aspects, 16 unique/32 physical rectangles, 185850/371700 changed pixels, 708 warm edge pixels untouched. 8 prior payloads/XML exact. SYSTEM-ONLY HATA0, no fresh ABE re-extraction; 24 FST35138313B.

- SX4E01 fourth tutorial group verified, appended 157 draft rows with all previous 270 original CSV fields exact. 31 unique/50 physical additional; cumulative 90 unique/130 physical,427 unique ROI rows/598 physical regions300905 native CMPR blocks. Full 7 FST HATA0, menu SHA466673f9 matches draft; 243 physical/158 unique remaining.
- RJAP52 standalone native IWI10 CMPR 640x480 (4 paths/2 unique), 4358 changed physical tiles, old artwork and native headers preserved, prior25 FF exact. Full HATA0 29 FST360548944B.

- RB4P08 native ss_file member1 document catalog 164/154, ss_item/ss_cap/ss_pzzl/omk_pzzl identical 272/139 each, ada_rep member1 English25/25, other five languages byte exact. 461 unique reviewed/318 changed/143 invariant; 1277 physical,735 changed,542 raw exact; 20 FST6979826B independent HATA0. Original14 of15 outputs exact; only prior ss_file updated.

- R69P36 40 native CMPR/I4 PTEX menu labels (front21/race16/wiifront3), 13263 changed paired tiles, all native artwork/blank tiles/other textures and FONT/TEXT/RELO structures exact. Same nine FST2538368B, full HATA0.

- SC7E52 actual standalone four English IWI v11 CMPR safety textures (2 unique 640x480, duplicate EU variants), 4358 changed physical tiles; native header and art/outside bytes exact; old33 FF unchanged. 37 FST422936800B full HATA0.

- S5TPAF four original standalone English RGB5A3 safety TPL (2 unique and exact aliases), 4 unique/8 physical text regions, 48859/97718 changed pixels,4 warm source pixels and art/outside exact. Previous71 payloads exact; full 75 FST11452343B HATA0.

- RB4P08 EVD native audit304 scripts,257 MDT,367 EN slots (78 blank,254 internal cue,35 visible); 5 sparse fixed-size English-slot overlays,4128B payload/1994 actual changed. 35 physical/19 unique reviewed,33 physical/18 unique changed,2 exact; native trailers,other5 locales,all outside EVD bytes and previous20 payloads exact. 25 FST6983954B HATA0.

- RENP8P English/US identical ONE safety archives, two genuine 1024x512 RGB565 CI8 GVR,4 unique/8 physical regions45315/90630 changed indices. Palette/header/nontext art exact; original20 payload/XML exact, independent PRS/FST validation,22 FST14607724B HATA0.

- SJDX41 native LyN C0DE v4 two 200→206 glyph maps, three CMPR atlases horizontal width×2, original columns/pixel and all old400 mappings/metrics preserved via proven X scaling, numeric map unchanged. 12 Turkish mappings/18 layer glyphs; 531/533 native records and8/11 textures exact; archive append replaces only two font resources, previous BF reconstructed exact hash,2019 other records and4 prior strap TPLs exact. FONT-ONLY HATA0,5 FST154913794B, BF SHAe79ba9ff. Full source BF not re-extracted; device runtime untested. No audio changes.

- SX4E01 fifth group: 240 new exact CSV ROIs appended, previous427 fields exact. 40 unique/54 physical added,316 physical ROIs166437 CMPR blocks; cumulative130 unique/184 physical,667 CSV rows/914 physical ROIs467342 blocks. Full HATA0 menu SHA5ae4b25d, 7 FST113783224B,189 physical/118 unique remaining.

- RKMP5D 11 physical/9 unique native nested CI8 labels across gameart/kart/konquest_common, 86271 changed native indices. All original palettes/descriptor/outer ROI/art+button icons and other nested members exact; previous10 payloads exact,3 intended same-size native changes, 13 FST57294532B XML unchanged SHA46eb236a, full HATA0.

- SJDX41 98 actual UI corrections (3 new,89 revision,6 source restore), separate old-TR and EN SHA guarded shard;7×98 physical table changes,3157 total1051 changed final, all song/artist/credits and other tags exact to previous localization. Exact font-bearing baseline BF recovered, 2014 other entries unchanged including font/media; 5 FST156471210B HATA0; BF SHAe70c007a.

- RB4P08 DAS native wrapper 5 English slots (core4,memcard1) fixed length,543 physical/463 unique reviewed,450 physical/426 unique changed,93 raw source exact. 41216B overlay,20233 native bytes changed; other language/member/data exact, prior25 nodes/payloads exact. Total30 nodes27 distinct paths7025170B full HATA0. ss_term/movie empty EN.

- R2TP41 exact duplicate standalone English STRAP.PAC LZH8/U8 archives; original codebook unchanged, two native 832x456 CMPR TPL four text-only ROIs8801 unique/17602 physical blocks. All other decoded bytes/art/animation/member exact; previous4 payloads unchanged,6 FST13940472B full HATA0.

- RQJE7D two genuine English Pure3D native Wii strap composites: DXT1 flipped heading and palette PNG body,4 text-only areas42969 changed pixels/indices, original art and nested nontext exact. Existing RCF target count stable,5 parts7493686B full HATA0, editable CSV exact rerun.

- SX4E01 sixth group: 127 new CSV ROI rows, previous667 exact. Added45 unique/46 physical,130 physical ROIs127146 blocks; cumulative175 unique/230 physical,794 rows1044 physical ROIs594488 blocks, full 7 FST HATA0 menu SHA57351c82; 143 physical/73 unique remaining.

- SJTP41 actual LyN two 200→206 maps,3 horizontal CMPR atlases,12 mappings18 layered glyphs,400 old mappings and metrics exact; matching source loader/render five code guards,531/533 font resources and8/11 textures exact. Previous70277834B BF reconstructed SHA exact,1297 other entries+standalone WiiBitmapFont exact,2 FST76193822B FONT HATA0, runtime pending.
- RQ8E08 two native HOME implementations (standard+network),17 English prompts,32 physical/18 unique texture labels,8 glifs total, other locale and members exact; prior MENU.MIX exact SHA991c2724;9 FST17995868B full HATA0.

- RB4P08 HOME source verified 8 English fields/14 I4 labels/13 RFNT glyphs;4 P1-P4 icons and other source language/member data exact. Standalone Nunchuk wpad_eng.tpl CMPR606 changed subblocks, source art/header untouched, editable CSV. Prior30 nodes/payloads exact;34 FST nodes31 distinct paths7616212B full HATA0.

- RC8E7D 16 physical/8 unique original Pure3D native strap composites,32 physical/16 unique DXT1/TGA text areas388674 physical/194337 unique changed native indices. Native palettes/header/other artwork and all unrelated resources exact; editable CSV,5 existing parts35331648B unchanged size, XML/index exact, full HATA0.

- RB4P08 SS raster group1 40 real native text-only CI4/IA4 labels (title14, ada_ttl5, option21), original palettes/header/padding/outside exact; fixed size overlays120832B/91020 changed source bytes. Prior34 nodes and all payloads exact; total74 nodes34 distinct paths7737044B HATA0.

- SX4E01 seventh group: 173 new CSV ROI rows, previous794 exact;41 unique/80 physical,342 physical regions271096 blocks added. Cumulative216/248 unique310/373 physical,967 rows1386 regions865584 native CMPR blocks, menu SHA1d8973af full 7 FST HATA0;63 physical/32 unique remaining.

- RS9P8P four additional actual native packs FNT_ME, FNTPECE, FNTPECEUK, FNTENM;825 new distinct rows incl mission/Eggman/save/name; cumulative1704 nonempty unique2212 physical1926 changed,24 native packs/fonts,9 sparse parts498570B. Source old20 decoded payloads and1605 unrelated ISO members exact, 12/12 TR glyphs each, name entry six redundant slots only, page lengths intact; HATA0.
- SV4E8P MotionPlus actual English BMG in player.dol153 physical36 nonempty33 translated, exact outside5984B and FR/ES BMG;4 EN/US BRFNT96 new glyph maps (48 Turkish),193 old exact. 5 new FST1847288B plus existing resource tail SHA exact,6 targets5677688B MOTIONPLUS-ONLY HATA0, no full giant source reextract.

- RB4P08 SS group2 40 physical/11 unique labels, complete chapter (12 end,12 total,8 next) +8 map groups; 87200B overlays73143 changed source bytes; prior74 exact; cumulative80 labels208032B164163 changed;114 nodes47 distinct paths7824244B full HATA0.

- RB4P08 SS group3: 53 physical/15 distinct source labels (40 result copies,6 shop,6 Mercenaries menu/record,1 mission end). 98656B overlays/77479 changed source bytes; previous114 targets and payloads exact; cumulative133 labels306688B/241642 changed,167 nodes52 paths7922900B, full HATA0.

- SKUP78: 21 locale level RES,19 Wii GFX,246 DDS,180 TGA audited; two 512x512 CI8 legal paragraphs in actual English legal.res, 92801 changed native indices, all logos and nontext pixels, palette, metadata exact. Prior7 payloads unchanged, total8 FST2907209B full HATA0. 446 redundant audit copies58828044B removed; audio untouched.

- SRXE52: 111 native DefineEditText labels in 17 existing GFX assets, all text fonts cover Turkish, append-only 1434329B; prior 1901400B tail exact prefix, unrelated index/resources/fonts/scripts/media exact. Total 5 FST10593763B independent full HATA0.
- RIAP52: two English native Wii safety screens, four CMPR tiles, four text regions, 7559 changed blocks across 512/256/128/64/32 mips; coarse 16-to-1 shared art retained; source art and section metadata exact. Prior six parts exact, 7 targets3659968B, full HATA0.

- RB4P08 inventory: 14 text-only labels in ss_cmmn member2 and ss_item member1 applied to rebuilt full DAT using member-relative source anchor, 8192 pixel span bytes/5527 changed; all other bytes and prior165 payloads, XML exact. Total147 SS labels,167 nodes52 paths7922900B full HATA0.

- SX4E01 eighth group: 73 new CSV rows previous967 exact;31 unique/59 physical images,140 regions87878 changed blocks. Total247/248 unique369/373 physical,1040 rows1526 regions953462 CMPR blocks,138 standalone,45932352 untouched bytes outside selected assets. Final menu SHA c22f282411d79a47fa63eb06c882fd9f6aebe1d2af78716887a01d657931c8c6; other six files unchanged;7 FST113783224B full HATA0. Sole completely untouched four Japanese development placeholder copies; mixed controller/art regions retained.

- RV9P78: 4 unique English safety RCB/CMPR (A/B normal/wide),12 physical copies in common boot and EN boot normal/wide;8 source-backed text regions13059 changed native macroblocks, all other bytes/art/media exact. Previous63 payloads recovered exactly,65 parts5940800B, independent STRAP-ONLY HATA0; full giant baseline source not re-extracted. Runtime pending.

- SEMP4Q: 4 actual control DDS,13 distinct/52 physical labels9102 native BC1 changed blocks;4 EU/US NIF safety screens2 unique,4 distinct/8 physical text regions102290 changed native RGBA8 pixels, original art/alpha/header/footer exact. Prior15 exact,23 FST8258664B full HATA0. Legacy unreferenced alternate BMP preserved.
- RFEP01: 40 native labels20 unique normal/wide,10 localized CMS,374528 native texture bytes195258 changed, all original texture headers/non-target bytes including hidden RGB exact. Prior116 files/attrs exact,126 FST11086749B full HATA0; previous21051 text and HOME/fonts exact.

- RBBP99: 41 native UI labels in 12 unique RGBA8 TPL and7 DIG entries,105146 changed native pixels; source art, alpha/bounds, numbers and TPL metadata exact. All 383 linked puzzle dictionary/answers and 4 raw undecoded streams preserved (source mapping not verified). Previous HOME/strap/font/CP932 exact;89 parts211058688B full HATA0.

- SNCP8P: native IA4 218 distinct editable ROI rows,608 physical labels,14 named UI archives/69 copies,203 textures visually audited. All outside source text bounds/art/other languages and all non-target CPK entries exact, prior8292 text/5332 changes/59 U8/font and seven in-place payloads exact. Independent 3180 CPK entries HATA0,9 ranges14548360B; mixed RGB5A3/CMPR retained.

- RPGE5D: Original Shell.bdg member 4, 640x480 CMPR safety screen; two text-only regions, 667 changed macroblocks (275/392). Restoring source texture recovers previous Shell byte-exact; other payloads/art/audio/music unchanged. 18 FST/19 parts 13164770 B, independent HATA0 and regenerated outputs byte-exact; device/Dolphin test pending.

- RFEP01 second native menu batch: 16 physical/9 unique pure IA4/IA8/CMPR labels, 7 localized CMS (base, fukidasi, ranking, onbtlwin), 20416 native texture bytes/11889 changed. All 126 previous targets and other media exact; 133 FST/12599321 B, fresh full builder and independent HATA0. Device test pending.

- RFEP01 third batch: 4 unique/8 physical CMPR faction labels (Oyuncu, Dusman, Diger, Muttefik), 3584 native bytes/1600 changed; two Jyokyo CMS composed with original first group. All 131 other files and XML exact. 33 unique/64 physical extra labels, 133 FST/12599613 B, full HATA0. Device testing pending.

- RT5P8P: 4 native HOME CSV 16 prompts; 2 U8, 29 I4 labels, 8 icons unchanged, 26 RFNT glyphs, 172 other U8 members exact. Previous 88 PAC entries and 22073344 B append prefix exact; 94 PAC members, 2 disk parts 23175168 B HATA0. Device testing pending.

- SIIP8P: 47 unique/50 physical CI8 text-only labels in 12 native SurfRide U8, 109827 changed indices, original palette and all outside ROI bytes exact. Prior 146 relocated member contents exact; all 9965 CPK members HATA0, 158 relocated targets, 2 disk parts 10288704 B. Device testing pending.

- SNCP8P RGB5A3: 15 distinct labels/335 physical uses, 3 native textures, 49 affected archive copies, 573445 changed native bytes; original arrows and nontext pixels preserved. Previous 3030 untouched CPK entries, 101 patched native archives and seven standalone files exact. 233 distinct/943 physical graphics, 91 U8, 9 CPK ranges18701704 B full 3180-entry HATA0. Device testing pending.

- RMAP01: 3 additional Standart CMPR rasters and 4 icon-bearing text labels; 239 changed macroblocks, controller icons and all other bytes exact. Prior patches composed; 837 raster labels, 126 STPL+8 HOME+2 STRAP+5 CAUTION+2 ICON =143 FST/7587032 B. Full FST and independent HATA0. Device testing pending.

- RS9P8P: 2 native CMPR safety textures, 4 text regions, 3150 changed 4x4 blocks/19324 bytes, original controller/hand/art and other language/media exact. Prior 9 parts byte exact; 7 new compact ranges 100352 B, 16 ranges 598922 B, all 1629 ISO entries HATA0. Device testing pending.

- ROLP8P: 14 pure native TPL/TLS labels (8 pause,5 timing,1 loading), 47098 changed RGB5A3/IA4 pixels, original other language/art/CPK/audio/music/video exact. Prior 135 manifest entries exact; 138 targets 4086874 B HATA0. Device testing pending.

- RIAP52 additional audit: 14 HUD GEOM files, 402 native texture records (330 CMPR,30 RGBA8,27 IA8,15 RGB5A3), 401 visual previews. No new separable English UI labels; logos, art/annotations/numbers preserved. Existing 7-target 3659968 B patch fully HATA0; five source slices hash exact, verified redundant temporary 520794112 B removed. Device testing pending.

- RSVP8P: 57 unique/60 physical native CI4/CI8 GVR text labels, 85538 changed native indices, 5 previously untouched ONZ 1920712 B. Prior 405 nodes/files exact; 410 FST 48823727 B, full core/story/extra/HOME/GVR HATA0. Artwork, palettes, headers and all audio/music/video unchanged. Device testing pending.

- SV4E8P: 2 unique English CMPR safety textures, 3 unique/4 ROIs repeated in 4 AFR/AFP default+ENG records, 8 physical textures and 15572 changed 4x4 CMPR blocks. Prior 59 entries and tail prefix 3047946 B exact, 5 MotionPlus files exact, 14246 records 63 patched; six FST 6745016 B full HATA0. Device testing pending.

- RC8E7D: 16 identical physical LEGAL_screen_English.tga copies, two source text regions /32 physical, 766 unique/12256 physical changed DXT1 blocks; company/date/logo and remaining art exact. Prior append outside legal, index/XML/HOME exact; 2556 RCF members,22 relocated,5 disk parts35331648 B HATA0. Device testing pending.

- S5TPAF: exact duplicate BadaBoom startup .ls font now includes 12 Turkish glyph mappings, verified 196 mappings/1015 changed native bytes/2 LZF chunks. Prior 75 files exact, 76 FST11555805 B HATA0. Audit 197 GAM native texture records, 26 LS packages; no additional separable pure English graphics. Device testing pending.

- R69P36: 271 additional PTEX textures audited; 2 pure race UI labels POS/GO translated (1038 CMPR/I4 tiles) and 2 English native licence text regions (4536 CMPR blocks). Original logos/markings/outside bytes and all nine previous patch files exact. 42 raster labels, 14301 tiles; 11 FST3874944 B full HATA0. Device testing pending.

- RQJE7D: 2 native US/UK legal screen textures, 4 physical text regions, 1132 changed DXT1 blocks. Copyright/company/date and all other members/art exact; prior append outside two textures, index/XML/HOME exact. 1851 RCF records,6 relocated,5 disk parts7493686 B full HATA0; device testing pending.

- RQNPWR: 7 native Clubhouse labels (6 sound options and sold stamp), 1085 CMPR blocks across five mips and 2978 CI4 indices across four mips; prior chunk21 outside two textures exact. 112 PAK members changed, 1384 native chunks verified, prior 73 XML ranges and payloads exact; 74 ranges156372922 B full HATA0. Device testing pending.

- SKUP78 startup: 44 native CI8 surfaces audited, six English startup safety screens (strap/strapb/uDraw normal/wide), 12 native ROIs/146414 changed indices, 38 other surfaces exact incl placeholder, original palettes/source art and previous eight targets exact. 9 FST17176017 B full HATA0. Device testing pending.

- R3RP8P: two distinct native source textures / eight physical 'HOLD!' labels in four EN/US normal/wide CommonHud STZs, 544 CMPR blocks/5704 alpha pixels changed. Controller art outside text exact; prior 359 unaffected targets and XML exact, full source regeneration matched 4 modified files byte exact. 363 FST39461248 B HATA0. Device testing pending.

- STKE08: 21 unique/42 physical source-identical normal/wide native CI8 HUD labels, 241702 changed indices/279296 selected bytes. Prior compressed entries and 16 other binary pieces exact; 169 logical/320 physical textures, 9 FPK/18 parts7622576 B, 157 SEQ/114 guarded RAM/HOME unchanged, independent HATA0. Device testing pending.

- RV9P78: two normal/wide flying HUD formal_big_large fonts, 203->209 glyph records each, 12 additional Turkish mappings total, original atlas pages/icons/records and previous four part hashes recovered exactly. Multi-page native font tooling guarded; prior 61 other parts exact, 65 parts6125120 B (+184320). Targeted independent flying-font and strap HATA0; full giant baseline and device testing pending.

- R2TP41: 7 distinct metal menu titles, 9 RGBA8 textures/variant, 18 physical labels/82328 changed native pixels. Seven LZH8 PACs each 2 locale copies byte-identical, codebook/decoded nontext exact; prior six files/nodes exact. 14 new FST6740352 B; total 20 FST20680824 B independent HATA0. Device testing pending.

- RENP8P: MAIN_MENU.TXD/MMENU_TEXT 6 genuine CI8 main menu labels, 10352 changed indices; original palette, rose/helmet/book/potion ornament art and unrelated ONE members exact. Prior22 payloads exact;23 FST16314188 B full HATA0. Device testing pending.

- SEMP4Q additional audit: 42 CFX/435 DefineEditText (38 previously patched; remaining lookup keys/empty/numeric/placeholders), 18 additional small PACKs, five real packed CFX byte-identical to loose originals. No additional verified pure native text; original art/media preserved; prior 23 FST8258664 B full HATA0 unchanged. Device testing pending.

- RBBP99: 20 additional RGBA8 menu/sound/dance labels, six actual native textures/four DIG entries, 86275 changed pixels; total61 labels/18 textures/191421 changed pixels/10 items. 90 parts213497856 B full HATA0. Prior86 parts exact, linked383 puzzle plus4 raw unresolved preserved. Device testing pending.

- RZZP8P: 24 pure menu and connection/battery/Nunchuk English labels in two IDD files, 25220 native CI8 indices changed. Original palettes/UV/art/metadata/icons preserved; prior34 files exact. 36 FST31234656 B full HATA0. Device testing pending.

- RQ8E08: four actual English RGBA8 safety textures (two identical pairs), three unique/eight physical text regions, 95526 changed pixels. Three compact stored chunks614400 B, eight fixed offset ranges1638400 physical B. Prior nine payloads and all other original members/index exact; 10 FST17 XML nodes19634268 physical B/18610268 stored B HATA0. Device testing pending.

- RB4P08: three additional pure native TPL textures (ten map legend/title/audio setting text labels), 13952 overlay bytes/6915 source changed; prior 167 nodes and payloads exact. 136 SS sparse +14 full-DAT textures, 150 distinct physical textures; 170 XML nodes/52 FST paths7936852 B full HATA0. Device testing pending.

- SRXE52: one genuine static native DefineText quantity label NANITES->NANIT with existing Turkish glyph mapping, original layout/style/metadata and all other tags exact. Prior tail prefix3335729 B exact, append65314 B, one of44666 index offsets updated. Earlier111 labels/410 glifs/41 fonts and media exact; 5 FST10659077 B full HATA0. Device testing pending.

- SAJP52: four native English strap textures (two byte-identical locale pairs), three unique warning texts/eight physical regions, 4613 unique/9226 physical changed CMPR 4x4 blocks. Original controller art/headers/other archive assets exact; prior15 relocated compressed members exact,19 ARCH members/6068 untouched. Same single compact ARC range360448 B full HATA0. Device testing pending.

- R3MP01: 290 distinct CMPR graphics audited in seven frontend/GUI PAKs. Two physical identical native TXTR_PressStart labels in MP1/MP2 NoARAM.pak, 342 BC1 blocks/2164 text ink pixels, original bracket/header/other members exact. Existing 20 compact PAKs +4 HOME (24 targets78429792 B) HATA0 incl74 font pairs624 glyphs; world PAKs not re-extracted. Device testing pending.

- SDNP41: 25 unique/69 physical ordinary non-song native GFX fallback UI labels in 12 CLIP records, now 82 fixed labels. Original embedded art, fonts/layout, 57 previous CLIP records and 53 unchanged CLIP/22 BIG entries exact; all song/lyrics/artist/choreography/audio/music/video untouched. Prior seven other targets exact;8 FST23345273 B full HATA0. Device testing pending.

- SJTP41: 8 physical HOME prompts, 14 I4 labels, 4 HOME RFNT glyphs and six native WiiFontEU glyphs (189->195 mappings); all old glyph pixels/metrics and seven original atlas pages exact. Prior BF and WiiBitmapFontType1 exact, 1297 other BF records/track/lyrics/music/video unchanged. Four new FST571928 B, six targets76765750 B full HATA0. Device testing pending.

- RKMP5D: uncovered screen_engine.ssf 1115 English-US physical strings/527 distinct incl placeholders; initial three menu groups 65 physical/57 unique actual menu strings and 9 local MET/CI8 fonts each 12 Turkish coverage. Original fixed-size text members, keys, locale/control metadata preserved; 4655 changed pixel indices/721 metric bytes,21 sparse ranges396676 B. Prior13 files exact;14 FST34 nodes57691208 B full HATA0. Device testing pending.

- RCVP41: six real English native LZO TPL safety variants, ten physical text regions /four distinct notices, 7547 changed CMPR blocks; original controller/hand/arrow/logo art unchanged. Prior29 redirected resources exact,35 updated/539 untouched, six HOME outputs exact. 8 FST1434848 B total, common FAT+tail546276 B full HATA0. No other media changed. Device testing pending.

- RDSPAF: two matching pure shadow layers for previously translated menu foregrounds, 14581 new native indices, 658 total graphics/276 textures/4167610 changed indices, 1757 BPE blocks. Only menu_0453 and menu_0456 changed, other781 payloads exact. 783 targets70935746 B, all independent AFS/BOOT/SKILL/HOME/MENU HATA0. Device testing pending.

- RD2X41 additional audit: 16 localized native save/required warning TPL variants, two distinct/four physical English screens; text overlaps faint game watermark and no complete exact clean donor blocks. Kept original art; four NAND candidates icon/brand art only. Previous 24 system payloads exact, targeted system-only HATA0, giant ABE source not re-extracted. Device testing pending.

- SJDX41: 8 genuine HOME prompts/14 I4 text labels/4 RFNT glyphs; WiiFontEU 189->195, Type1 7361->7367 original native atlas pages, mappings and metrics exact. Five new targets5143608 B; prior BF plus4 safety assets byte-exact, song/music/lyrics/choreography/audio/video unchanged. 10 FST161614818 B FONT+UI+HOME HATA0; device testing pending.

- RGSP8P: four true native English split GVR tiles (two 640x480 composite ordinary controller safety screens), three unique warning messages/four physical text areas, 4640 changed CMPR blocks, original hand/controller/arrow/logo/art/padding exact. Prior27 paths byte-identical; 31 FST71927024 B full HATA0. No unrelated UI or media changed. Device testing pending.

- RMLEH4: three native C8 English Wii controller safety textures, two unique notices/six physical text regions/57185 changed indices. Original art/headers/palettes and all previous 15 font members and 153 guarded RAM records exact; 31 parts3473401 B HATA0. Device testing pending.

- RKMP5D second screen engine batch: 128 more menu rows plus 60 loading labels, cumulative253 physical/138 unique,76 CI8 MET fonts,912 Turkish glyph coverage,151351 pixel indices/13217 metric bytes. Prior34 XML nodes and binary payloads exact. 221 sparse screen ranges3308588 physical B,83 dedup files841476 stored B; total14 FST234 nodes60603120 physical B/58136008 stored B full HATA0. Remaining862 physical/439 unique incl proper/numeric placeholders. Device testing pending.

- SC7E52: Native HOME SDK 17 prompt fields, 32 physical/18 unique I4/I8 labels and 8 verified RFNT glyphs. Eight new FST resources, prior 37 payloads exact; 45 FST423887305 B full HATA0. Device testing pending.

- RJAP52: Native HOME SDK with 17 prompt fields, 32 physical I4/I8 labels and 8 RFNT glyphs. Eight new FST targets, prior 29 FF and safety payloads exact; 37 FST361499242 B full HATA0. Device testing pending.

- SB3P08: 14 new genuine labels across 3 textures and 13 physical copies, 47596 new pixel refs. Total 614 labels/300 textures/1240 native copies/8068759 refs. Eight former ARC payloads changed and one new pause/system_panel.arc; 1089 old outputs exact. 1098 FST72491901 B, 14270 MSG and 128 other language assets exact, full HATA0. Device testing pending.

- RKMP5D third batch: 256 additional native menu fields and 16 fonts; total509 physical/292 unique,92 font faces/1104 glyph coverage,161680 CI8 indices and14636 metric bytes. 261 sparse ranges4194568 physical B,123 deduplicated parts1727456 B; 14 FST274 nodes61489100 physical B. Earlier Git LF normalization on eight binary blobs corrected with parts/.gitattributes and checked all committed binary payloads byte-exact. Remaining606 physical/249 unique incl290 numeric/placeholder/single characters. Full HATA0, device test pending.

- SX3P01 Turkish redaction: 31 semantically corrected dialogue/interaction entries in 31 MSBT, six locales 186 target MSBT regenerated, source IDs, control codes, newline counts and line widths preserved, other 9559 outputs exact. 1624 source MSBT/5253 messages/4008 changed, 9745 FST21723024 B, 6 glyphs; HATA0. Device test pending.

- RSFP99: 69 source-aligned redactions (49 story/20 UI,483 physical across 7 locales), source marker and newline signatures preserved. Repaired omission of NMSB exact native FEOC footer and 16-byte padding, size=len-48. 28 source-proven locale containers regenerated; six font files and all other message text exact. Independent decoder/validator 2891 CSV/2760 nonempty/2491 changed,34 FST15446874 B HATA0. Device test pending.
- Checkout byte equality: SAVX5G language.lua, 44 ROLP8P font .inf and two RMLEH4 text/tabular payloads require native CRLF. All three independent validators HATA0, `-text -diff` narrowly scoped in game roots. Committed payloads exact.

- SX4E01 expanded non-tutorial audit: three previously missed separable native labels (Story Memo, Steal, Set), 2435 changed bytes in 83384320 B menu.pkb, 141 physical/95 unique native graphics. All prior 247 unique/369 physical tutorial illustrations (1526 regions/953462 changed blocks) and all six other outputs/XML byte-exact. Full BDAT/RFNA/HOME/MENU/SCRIPT HATA0; 7 FST113783224 B. Device test pending.

- RODP01: 26 bilingual source topics reviewed, 15 improved/89 physical content changes, 150 source-native CRLF payloads preserved in Git. New independent validator: 2968 native timing/word control tokens, two paragraphs, max32 columns,9 Turkish glyph cells unchanged; 151 FST1718881 B HATA0. All 150 committed message bytes verified exact; runtime pending.

- RMCP01: independent read-only Yaz0/U8/BMG/MID1/INF1 and native glyph validator, 1230 complete source-bound CSV keys (104 formerly missed), 120 BMG copies/83035 native records, 51 real FST targets. All other U8 members and 12 Turkish glyphs verified. HATA0; existing outputs unchanged and device test pending.

- SFIP01: 2424 nonempty records reviewed against English/French/German/Spanish/Italian source;209 actual TR corrections (188 unique EN). Ten native MSBT rebuilt, four font files unchanged. Builder adds original source/CSV coverage checks, removes recursive output deletion. Independent UTF8/TXT2/LBL1/control/raw sections and 12 glyph rects, 24250 physical/24240 nonempty,14 FST3716036 B HATA0. Device testing pending.

- RKMP5D fourth batch: 126 further verified native menu fields;635 physical/378 unique,92 faces/1104 glyph coverage. 262 sparse ranges4195376 B,124 storage parts1728264 B;14 FST275 nodes61489908 B physical. 509 previous rows exact,17 old STRINGS blocks only new rows changed, other old parts exact; one new 808B range. 480 residual incl290 numeric/placeholders, 21 unsupported title-atlas mode names preserved. HATA0 and 124 committed payloads exact; device test pending.
- Native checkout protection additional: R22P01 62 CSV, RZAPTV 27 official Turkish XML, RM4P41 16 dictionary TXT, RLGP64 seven TXT, R2KP54 two XML. Exact previous working bytes preserved, checks confirmed solely CRLF normalization. R22P01/RZAPTV/R2KP54 native validators HATA0.

- RFEP01: 46 source-matched Turkish dialogue/UI edits, 47 physical uses/46 native entries; e_common.m and e_tut.m only outputs changed, other 131 payloads exact. Independent validator now rejects stale CSV hash or exact translation snapshot mismatch (negative test verified). 21051/21051 filled segments,23452 uses/21750 changed,8871 native changed entries,133 targets12599569 B full HATA0. Runtime test pending.

- R3MP01: 48 compact UI/menu revisions (73 native uses in 9 STRG members of three PAK); other 21 compact targets and font/media exact. 20 PAK/2216 STRG/11958 uses/8334 changes,74 font pairs/624 glyphs,24 FST78429920 B HATA0. World snapshot scoped to actual 6153 rows including 2044 compact reuse, manifest and source SHA; old/new semantic input same, 6228 existing local stage segments manifest SHA/offset/size/XML independently verified (15827840 B), payload not rebuilt. World dependency regression detected both reused compact and world TR changes. Runtime pending.

- SUKP01: 22 source-aligned language corrections in four CSV,20 physical MSBT regenerated;100 original source MSBT with 5 language columns, control signature exact. Added source-guard and independent native LBL1/ATR1/TXT2/header and font/XML validation. 1792 EN/1658 nonempty/1358 changed,2263 native tokens x5,100 MSBT+9 fonts,109 FST7202396 B HATA0; 80 other MSBT,9 fonts and XML exact. Runtime pending.

- SERP4Q official Turkish: source SHA manifest and non-destructive offline builder; independent actual disc/official Turkish source/target byte validation 4 FST1237686 B HATA0. All existing official content and patch files unchanged.
- RM4P41 baseline migration: all 2727 native physical rows editable source-bound CSV, 16 dictionary source hashes and source-native CRLF/alias encoding checks. Offline builder no longer uses external translator/cache or recursively deletes output. All 17 existing FST117678 B byte-exact; 1721 changed rows,1793 alias uses,926 changed font pixels independent HATA0 with inherited French row257 missing + flagged for redaction.

- SC8P01: seven source/multilingual context corrections, 12 physical MSBT regenerated; 114 others,6 fonts/XML exact. Builder validates 26 CSV x6 locales and controls; independent LZ11/MSBT metadata/font/XML check156 source MSBT,1452 EN/663 nonempty/657 changed,699 exact controls,126 output MSBT+6 fonts,132 FST2314489 B HATA0. Device testing pending.

- RK5P01: 1804 GFMC blocks/1884 native refs reviewed with source languages;141 unique redactions/149 physical blocks/10 message files. CSV migration 2725 dictionary entries and141 block overrides exact; tracked original sozluk.json retained as archive. GFMC UTF16 code-unit count fixed, builder no recursive deletion, independent GFMC/BPE/GFAC/RFNT/XML validator;1684 changed native blocks,12/12 glyphs in both fonts,15 FST261701 B HATA0. Other payloads and source Sound unchanged; runtime pending.

- RLGP64: 36 source-aligned translations plus11 native locale-specific control overrides,306 physical changes compared to previous outputs. 1427 EN keys,11100 physical targeted records,9734 source-different,238 untouched across9 locales. Independent mixed line endings/UTF8/BOM/placeholder/record and source font native verifier,6 remapped cells and all other original metrics/pixels/palette exact,10 FST852594 B HATA0. Runtime pending.

- RWLP01: 51 actual Turkish UI/story/treasure redactions. Independent verifier restores native 32-byte DAT1 alignment across6 BMG and directory nodes in4 U8 archives (18 dirs/203 members,199 nonfont exact), original control bytes/INF1 metadata and other 526 rows exact. 1932 original glyphs/metrics/pixels exact,24 Turkish additions,577 source records/510 differing,4 native FST913518 B HATA0. Device testing pending.

- RDKE01: 13 natural source-aligned tutorial/UI edits,8 native BIN files. Source key/FFFF and placeholder checks; independent UTF16BE offset/prefix/tail/command/font/XML verifier. 338 unique/440 game records/402 changed,13 debug untouched/1366 exact control commands,449 original glyphs +6 Turkish,71 FST170588 B HATA0. 62 other BIN/font/XML exact. Device testing pending.

- RM4P41 translation revision: 1714 physically revised rows (1312 unique source) across EN/ES/FR/DE/IT,2,727 source rows/2169 nonblank/1513 unique,2045 source-different. Restored lost FR plus marker and removed legacy exception, all native markers exact. 16 dictionaries regenerated, previous font/XML exact,2297 Turkish alias uses,926 changed original font pixels,17 FST115572 B independent HATA0. Runtime pending.

- R49P01:17 source-aligned edits, six Message.arc rebuilt. Restored native BMG reserved empty string offset2 and DAT1/INF1 32-byte alignment, metadata, CSV ID/EN/ESCS/control guards. 269 records/196 source-different,214 exact escapes x6,18 fonts169 glyphs,12 FST10191720 B HATA0. All six font arcs/XML unchanged, device testing pending.
- RMGP01:22 source-aligned Turkish revisions (132 physical uses in six Message.arc). Other2442/2464 messages raw bytes exact, control and font archive unchanged. Independent Yaz0/RARC/BMG INF1/DAT1/FLW1/FLI1/font/XML verifier2464 CSV/14784 physical/10074 changed,25 Turkish glyphs,7 FST4639828 B HATA0. Device pending.

- R9IP01: 25 source-aligned launcher/system string corrections, five locales 125 uses. Fixed native DAT1/MID1 alignment and added source/marker guard and independent native BMG/font/FST validator.137 CSV/127 changed,575 old glyphs and 6 added glyphs exact,10 FST1910840 B HATA0. Scope is common launcher/control/system table; main game text coverage requires audit.

- RVVP78:49 source-aligned Turkish edits and 12 restored plus-control markers. Nine locales x514 rows=4626 native records,510 pool offsets/4 original shared,84 glyph mappings. Builder source/marker guards and no recursive deletion; independent metadata/pool/tail/font/FST validation 18 FST8732358 B HATA0. Nine fonts and media byte-exact. Runtime pending.

- R9IP01 scope correction: original native `pikmin1/EU/dataDir/screen/eng_blo/tu_tx00.blo` 608 B, 0010 ROOT header and English Captain Olimar narrative confirmed independently; 305 loose EN BLO files plus archived language copies outside earlier launcher. Status reclassified partial until native gameplay coverage. No previous completed work lost.

- R92P01: 61 source-aligned story changes across5 locales/305 physical. Native source common 139 vs old copied137, own 139 CSV/127 differing, seven missing/changed records restored. Five story archives RARC MRAM and native DAT1/MID1 alignment fixed; five BMC exact. Removed dependency on R9 output; own RFNT source reproduces five fonts byte-exact,569 protected glyphs,12 TR+6 aliases. 2047 story/1864 changed,10235 story +695 common=10930 physical,15 FST3121280 B independent HATA0. Device pending.

- SNCP8P critical actual FST correction: WIT FILES of original WBFS lists DATA/files/sonic2010_0.cpk, not subdirectory sonic2010. Corrected 9 XML disc paths, builder and source inventory-based verifier; all binary ranges exact. Full CPK HATA0,651 distinct/8292 physical/5332 changed,943 native UI labels/91 UI arcs,9 patches18701704 B.
- R7PP01 critical verification: previous patched English LOC was byte-identical to actual original WBFS (WIT source verified). Actual NLOC hash-key/UTF16BE builder now applies 821/899 records and 35 language improvements,702 control bytes/signatures preserved. Native 2 fonts case-sensitive width parsing/footer 0x40 and 32B alignment fixed; each 194 original glyphs/metrics/pixels exact +6 distinct new. 3 FST2905660 B independent HATA0. Runtime pending.

- RFPP01:21 distinct/27 CSV corrections and 135 physical edits across five languages. Native DAT1 alignment/BMG length+32/68 zero offsets fixed; independent U8/MID1/INF1/control and font verification6089 CSV/30445 physical/6003 nonempty/5289 source-different,29220 controls,10 FST15855640 B HATA0. Four actual local Message.carc only one BMG; common U8/MID1 exact, but locale-specific controls/metadata/blank units differ. Existing complete EN-TR template preserved across all5 without claiming locale-specific units/control mapping. Five font arcs unchanged.
- Shared read-only `araclar/riivolution_dogrula.py`: global actual FST inventory path/case, external existence/root, sparse length/offset/non-overlap, optional Git indexed native size preflight. 107 XML/19750 disk/267 RAM/19607 native paths HATA0 after Sonic CPK actual path repair. Not a runtime or source content validation.

- RZTP01: 41 unique/88 CSV redaction/440 physical counterparts, source EN/PUA/order/control/newlines exact. Fixed U8 header size native relative37 vs old absolute69; source root/node/string tables preserved, independent Yaz0/U8/BMG/BRFNT/XML verification3398 source/3050 nonempty/2419 changed,16990 physical/12 Turkish glyphs,10 FST4402060 B HATA0. Five font arcs and XML exact; existing English-template locale approach retained, actual PAL MID1 identical with different locale-specific control formatting. Device pending.

- RSPP01:52 source-aligned Turkish revisions and81 locale-specific control/PUA/blank overrides,6665 physical/5319 nonempty/2533 exact escapes. Previous EN-cloned archives replaced with each real locale native U8/INF/MID layout,171 original nontext members including local HOME/BRRES restored exact; prior five Turkish fonts byte-exact,524 protected cmap/metrics/pixels verified. DAT1 native 32B alignment,5 FST45449936 B HATA0. Locale graphics restored but not Turkish graphics redaction; runtime pending.

- S7DP52:16 source-aligned improvements and 78 untouched original language values restored from prior EN clone (408 physical cells). Credits font native 76-byte btnWiiOne metadata tail restored; 910 original glyphs/30 new, XLC native columns/metadata and XGST outside pixels exact. 535 source rows/444 EN-different/3641 physical changed,13 FST2468590 B HATA0. Other10 payloads/XML exact. Device pending.
- SX3P01 completeness: all 98 omitted English source MSBT independently parsed and each contains zero nonempty source text. Added required coverage check to validator;1624 source MSBT/5253 records/9745 FST HATA0, no new payload needed.

- R9IP01 gameplay inventory: 1519 archive members across5 languages exact loose source copies,23224 physical native text references. 445 source candidates/837 EN physical records with pane metadata and BE16 text lengths;368 TR drafts (184 manual context revisions,184 machine drafts),77 held for further review. Source inventory independent HATA0; reserved SJIS 81AD..81B2 zero table/unused across all records. Real native bigFont.bti IA4 504x1008 found via PPC P2DFont dataflow; same atlas used by 21x42 and 21x36 constructors, safe six-glif mapping across both not yet proven. No native DOL, font, gameplay XML or payload changed. Launcher10 targets preserved. Partial, device tests pending.

- R7XE69:63 unique/75 source-aligned translations;1402 source keys/1149 different. Restored control signatures in3 rows, native EA chunk size/32B alignment/padding,8472B original embedded members exact. No CDT/EATRAX/SONG change. Source Labels/controls and 3 native FNTG fonts 204 glyphs each/18 new TR, GLOBAL BUN/LZC/XML exact. 3 FST4988441 B HATA0. Runtime pending.
- SNHE69:16 source-aligned translations across7 columns/112 physical cells. Restored source metadata in664 credits and8 music metadata cells;446 original metadata entries3122 cells, no music/lyrics/audio/video changed. 1273 CSV/8911 cells/4847 source-different,867 nonempty TR/676 different EN; 3 fonts18 Turkish glyphs,2667 changed pixels and original911 glyph records/exterior/palette/mips exact. Six font payloads unchanged,7 FST1233638 B independent HATA0. Runtime pending.

- SE3P41:17 ordinary source-language UI/system edits. Other5476 previous LOC8 records unchanged, all3397 non-LOC8 IPK payloads and original metadata exact, song/artist/lyrics/media untouched. Builder unique IDs/percent token guard and non-destructive output, independent native IPK/LOC8/TFN validation5493 records/4541 source-different,262485B LOC8/84B tail,322+378 glyphs/111 used characters,1 FST50679518 B HATA0. Device pending.

- R2VP01 scope correction: independent source NARC header of texture_eu.arc 215877024 B,555 entries, names TX0_0_01_EN and TX4_1SUB_EN confirmed. Agent native TEX0 decode confirmed English story dialogue visual overlays. Prior patch covers only DOL menu/tutorial text and font, not gameplay dialogue. Reclassified partial; source-bound safe raster work in progress, SONG lyric/media intentionally untouched.

- R8JPWR and RBWP01 scope audit: source FNC tail 512 bytes is native little-endian 256 u16 glyph lookup; ASCII identity and Latin1 mappings directly verified (ç→222,Ö→205). Previous raw u16 scan did not prove Unicode>255 coverage. ğĞıİşŞ unsupported in respective actual mapping. R8JPWR 5753 physical translated rows need missing six; RBWP01 17647 physical six-glyph occurrences. Partial status pending source-backed font/renderer alias solution. Text HATA0 does not establish glyph rendering.

- RHAP01:36 source-aligned revisions (35 distinct/180 physical),140 null offsets restored,2 empty distinguished, DAT1 32B aligned and U8 native relative74 corrected. 714 source/572 nonempty/455 changed,3570 physical,155 controls x5,25 protected font members,10 FST11711680 B HATA0. Five font arcs/XML exact; device pending.
- R8JPWR:68 source-aligned edits,5153 CSV/4846 source-different,17195 native records/7227 nonempty/6522 changed,308 original developer notes,130292 gap bytes/51585 empty metadata preserved. 96 FR/PT/ES source banks checked;32 FST2084652 B native TEXT HATA0. 24 top-level text FNC only 256-code lookup; ~5753 physical messages require missing six. Unused donor alias candidates across128 source banks identified; native BTF 23/24 mapping, legal/debug/ModelView unresolved. No font or alias patch applied. Partial; device test pending.

- SJZP41:11 ordinary UI text revisions/102 physical DBLE;42 original locale song/artist metadata cells restored,3088 exact metadata records,7514 other non-UI prior cells exact. Font builder copies original raw224 DefineFont3 shapes instead of reserialization,5 Turkish glyphs and1418 kerning records, CWS/U8 remainder exact. 758 unique source/10704 physical/5991 source-different,9 FST508110 B HATA0. Song/lyrics/audio/music/video/choreo payloads not touched. Runtime pending.

- R2VP01 opening native subtitles:24 source-aligned menu UI revisions,231 DOL records/234 pointers/11672 of12417 byte pool. Real texture_eu.arc NAND/NARC 555 members,46 English TX0..TX7 subtitle atlas,25 SONG untouched. Opening TX0_0_EN17 SPRX frames3 IA4 atlases;16 translated and1 exact,176776 native changed IA4 bytes. Three sparse range offsets19125728/19388128/19519456 size262144/131072/262144,655360 B. Other NARC/TEX0/SPRX metadata and source media exact,5 XML targets4277292 B independent HATA0;43 atlas remain, runtime pending.

- RBWP01 independent FNC/BTF font audit:7 native 215-real-mapping x7,63 native bitmap samples,215 lookup/rect bounds. 502 original STR banks/68582 records donor candidates ÐðÞþØø unused also in TR. Six Turkish character codes unsupported;17647 physical uses in70 STR. Main/ModelView atlas donor region clearance insufficient for all symbols; DXTG multi-mip and per-page RGB5A3 palette conversion need verification. No alias/font/DOL/media changes. TEXT HATA0 70 STR/8633 records, FONT NOT COMPLETE isolated.

- S72E01: 11 source-aligned TR edits in 5 CSV/5 MSBT;18 source932 records,809 nonempty/619 different,1266 exact controls,17 MSBT+8 fonts48 glyphs,25 FST1892408 B HATA0. Wii Challenge source and collection UI covered. Actual FST independently lists six distinct VC games/DOL/ROM (GB_kby1, FC_yume, GB_kby2, SF_sdx, SF_kby3, 64_k64) and two English ST10 source error files. Previous global complete status corrected to partial, classic in-game ROM texts and emulator errors not yet patched. ROM and media untouched.

- R2VP01 chapters1–2: 87 native SPRX frames/84 translated/3 proper-name exact;14 additional IA4 sparse texture ranges3145728 B,971286 native changed bytes. Prior3 opening ranges/DOL/font exact. Cumulative17/46 English TX atlas,100 translated/104 frames,19 disk targets7423020 B HATA0, all other atlas pixels/native metadata/SONG/media preserved;29 EN subtitle atlas remaining, runtime pending.

- RTZP08:147 CSV/100 unique source-aligned edits;16 new source-different,4344/4617 changed, residual273 (136 blank/label,10 punctuation,127 names/laughter/arcade titles). Other PAL language metadata exact. TRES native prefixes/alignment/offset/ordered nonlayout controls checked. Font append fallback retains all253 original glyph maps/metrics/pixels and previous original en/em dash donors,4 new TR glyphs,17 to18 sheets/257 total,12/12 Turkish coverage. 2 FST950336 B HATA0/byte-exact reproduction; source media unchanged, device pending.

- SMNP01:19 canonical TR revisions/95 physical +3 native locale-specific formatting overrides,2377 other previous payloads exact. 5 source locale BMG/U8 preserved same MID/INF native zero-offset/alignment; restored ten actual locale RFNT fonts rather than EN clone (2809 original map/metric/pixels exact,114 new Turkish glyphs and exterior atlas guarded),2475 native records,15 FST7799948 B HATA0. Source verified HOME8 prompts/14 I4 labels, WiiStrap native imagery remain unmapped; partial until next batch.
- RBBP99 reproducible source-only puzzle audit:15 linked banks/387 unresolved rows, exact native type/SHA/glyph ID ranges; English and French native payloads equal,107 EN font hits/3 prefixes and 56 FR hits no new prefix. 81 and26 linked answer alphabets and raw records cannot be safely localized independently without verified semantics; no puzzle changes. Existing 90 parts/61 UI labels independent HATA0, partial.

- R2VP01 chapters3–5:109 native source SPRX frames,107 translated/2 proper names exact,14 new sparse atlas parts. Prior14 stage and3 opening atlases exact. Cumulative31/46 atlas,207 translated/213 frames,2518717 changed native IA4 bytes,33 XML targets11519020 B HATA0,15 remaining English atlas. All non-target metadata and SONG/media unchanged, device pending.
- S72E01 VC emulator ST10:2 native original English error files/12 source-bound records, editable full TR and RENDER_TR fallback only five unsupported glyph forms (16 occurrences), supported Latin1 and dotless i preserved. Native header/ID/double offset/double UTF8 byte lengths/NUL/BB padding and source JP proof HATA0; 2 new FST1456 B,27 total1893864 B, prior25 exact. No ROM/DOL/TTC changes. Six manual archives 90 source HTML Japanese Shift_JIS plus GIFs, and six classic ROM gameplay remain separate; full native font not claimed, device pending.

- R2VP01 final chapters6–7:15 final English TX atlas,95 physical/90 unique refs,87 physical/84 unique TR. Cumulative46/46 native TX story atlases,308 physical/303 unique,294 physical/291 unique translated,12 unique source-preserved,5 exact reused UV refs. Source-SHA/EN/TR/box equality required for duplicate, partial overlaps rejected.3414056 changed native IA4 B,46 sparse ranges11010048 B,48 disk targets14631980 B HATA0; prior31 ranges exact,25 SONG and all other source media unmodified. All English story subtitle atlas coverage complete; separate raster menu/strap and device testing pending.

- SUPP01:13 ordinary source-aligned UI revisions (actual FR/DE/IT and other languages compared;4390 key pairs aligned across6 locales). EN XMSG 4390 physical/3449 unique/3185 changed unique/3897 physical,2266 exact controls; native pointer/count/alias/JP control guards. 110 protected original glyphs+6 TR, prior font archive437073 B exact,2 FST799815 B HATA0; only EN target, device pending.

- RSBP01 scope correction: actual FST includes menu2/mu_menumain_en.pac (4,245,339 B), sc_tyfiglist_en.pac (1,095,215 B) and sc_seallist_en.pac. Native compressed ARC members include previous standalone UI runtime copies and new 544 trophy descriptions/1088 names, sticker and event/adv banks. Previously only standalone menu/msg 1002 keys. Partial until source-aligned native archive coverage; no music/SONG/media touched.

- SMNP01 HOME/strap:8 source English prompt cells,14 native I4 masks,4 invariant P1–P4 labels,108 original HOME glyphs exact+13 new;3 true native safety text regions/15355 RGB5A3 pixels and1679 CMPR blocks, original surrounding art/metadata/non-EN columns exact. Prior15 locale BMG/font payloads byte-exact,4 new FST,19 FST8761576 B HATA0. Other locale HOME/strap preserved. Common BRLYT literal text duplicates BMG labels, separate runtime use unproven; device test pending.

- R7GPAF:19 source-aligned Turkish dialogue edits, five locale sources/1708 records/854 source-different/938 nonempty. Prior RFNA invalid method2 count/range and ASCII i conflict corrected via source native method1, 3 CMAP chain/last scan table exact,226 original metrics+7 new,7 compressed original sheets byte exact,217→223 mappings,8 pages. Resident event text+font regenerated,SubResident exact,3 FST83542 B independent HATA0. Seven regression tests pass. Device pending.

- R6OP78: 444 CSV rows revised against original EN/FR15 source files/2591 records. 1913 main text and74 dynamic template rows changed;227 previous X buffer corruptions repaired,70 dynamic buffer sizes and71 insertion offsets corrected using proved native template+buffer byte formula;37 PS2-specific templates source exact. 4374 U8 nodes/text outside/font outside exact;6 CEL+2 GCT 12/12 Turkish, previous non-donor metrics/pixels exact. 1 full E.arc FST319547488 B HATA0, second reproduction SHA same. Source cache F.arc removed after verification, E.arc retained. Device pending.

### 30.12.2026 – R2VP01 UI/güvenlik ve RSBP01 native runtime

- R2VP01 SPRX ve UV alanı ile doğrulanmış 11 UI/güvenlik kutusu, 55.407 native IA8/RGB565 piksel ve 4 sparse hedef. Önceki 48 hedef birebir; 52 toplam, 15.778.860 B HATA0. Karışık illüstrasyon/metin ve cihaz testi ayrı kapsam.
- RSBP01: 62 LZ10/Brawl ARC kaynağı, 136 fiziksel MSBIN adayı / 24.982 satır; 13 gerçek runtime ARC içinde 22 kaynak-identik banka ve 717 fiziksel satır Türkçeleştirildi. 201 şarkı başlığı özgün EN, 17 embedded şarkı bankası birebir; 33 gerçek FST 10.950.089 B HATA0. 44 yeni banka/94 kopya ve dört RFNT zinciri sonraki kapsam.

### 30.12.2026 – SMNP01 native layout varsayılanları

66 kaynak layout ARC, 72 BRLYT, 492 txt1, 517 TPL envanteri. 19 gerçek native pane 11 ortak FST içinde kaynak SHA/UTF16BE kapasitesi ve tüm beş locale CWDH/FINF metrikleri ile doğrulandı; önceki 19 hedef ve layout diğer baytları birebir. Toplam 30 FST, 10.624.256 B HATA0. Animasyon başına harf dizileri, çok dilli placeholder ve karma görseller ayrı kapsam; cihaz testi yok.

### 30.12.2026 – S2UP41 native UI denetimi

25 gerçek normal UI düzeltmesi ve 38 native locale invariant özel ad/marka/artist kaynak restorasyonu. loc8 7762 kayıt, 63 değişiklik, 7699 önceki satır birebir. 3601 IPK üyesinden 3600 diğer girdi kaynakla birebir, 104 B loc8 kuyruk ve native metadata korunmuş. 63.704.704 B HATA0, regular 322/fat 443 kod, iki fontta 12 Türkçe glif; fat kaynak-only •‰√≈ istisnası. Müzik, şarkı, lyrics, ses, video ve choreography üyeleri birebir. Cihaz testi yok; önceki 7699 kayıt kapsamlı redakte edilmiş sayılmaz.

### 30.12.2026 – RSBP01 beş native RFNT fontu

Tüm beş RFNT fontunda 12 TR glif; 6 yeni method-2 CMAP ve CWDH kaydı/font, 30 toplam, 3431 eskisi birebir, 8455 hedef piksel. Melee önceki yanlış header blok sayısı onarıldı; 8→8 veya 9→9 gerçek blok. Hira ve melee BRFNT, latin1/latin12/watch native LZ10 RFNT bağımsız doğrulandı. 37 FST 11.893.077 B, FONT HATA0, ARC HATA0, HATA0. Cihaz testi yok.

### 30.12.2026 – RMAP01 kalan native skor etiketleri

315 wide ve 569 nonwide kaynak satırı güncel CSV ile karşılaştırıldı; iki kaynak-identik CMPR Adv. etiketi Türkçe, .4 ve .12 STPL 704 B. Önceki 143 hedef birebir, 839 raster / 145 FST 7.588.440 B HATA0 (WIT FST salt okunur). Karma artwork güvenli ayrıştırma olmadan değiştirilmedi.

### 30.12.2026 – RNSE69 ve SOME01 native denetimler

RNSE69: EN/labels/FR/DE/IT/ES 5231 kaynak kayıt, 53 redaksiyon/36 yeni TR, 33 yarış etiketi; 3603 EN!=TR. 7 müzik künye/filtre kaydı kaynak exact, EA TRAX öncekiyle exact. ZDIR 1352 kayıt, yalnız gerekli ZZDATA2 çıkarımı; üç fontun 21 yeni metrik, 12 TR, 2161 yeni hücre pikseli ve 366 mip denetimi; eski metrik/piksel, GLOBALA font payload ve diğer arşiv kaydı birebir. 8 FST 1.255.284 B HATA0.

SOME01: 17 gerçek sistem/menu/Mii/kayıt mesajı redakte; diğer 1800/1817 önceki raw kayıt birebir, kaynak 697 kontrol exact. Beş BMG DAT1 32 B hizası ve U8 header size düzeldi, INF1 ofset dışı ve MID1 exact. Font/layout/ritim/müzik/audio/medya dosyaları değişmedi. Önceki gameplay/lyrics kayıtları bu batch redaksiyonu dışında. 4 FST 15.381.317 B HATA0. Cihaz testi yok.

### 30.12.2026 – RQJE7D U locale ve RC8E7D tekrar tarama

RQJE7D: 34 TextBible/144 dil tablosu/1445 P3D, eşleşen 12 E/U banka; U 1367 tekil 4186 fiziksel, 83 kaynak varyantı/29 hash+E+U kayıt. U 2843 ek değişim; E+U 8372 fiziksel/5686 değişen, önceki E 12 banka, 100 diğer dil ve 2131 diğer leaf birebir. 7 relocate; 24 glif ve önceki HOME/güvenlik korunmuş. 5 parça 8.099.894 B HATA0 (RCF 7.661.568 B), cihaz dil seçimi testi yok. 130 FE/HUD/TUT tekil görsel audit ek ayrışmış EN metin göstermedi.

RC8E7D: 981 sprite/176 ad kaynak audit, 1183 tekil/3163 fiziksel, 2648 değişen, 12 glif, 2556 RCF kayıt; mevcut patch HATA0. Ek güvenli bağımsız İngilizce görsel etiket yok; karma sanat/demologosu ve fixed name-entry grid kaynakta, cihaz testi bekliyor.

### 30.12.2026 – RSBP01 native sistem ve etkinlik bankaları

299 kaynak SHA+sıra kayıt (92 sistem 88 TR; 207 event 162 TR), 250 tekil TR, 25 fiziksel kopya, 2415 fiziksel/2274 değişen. 30 ARC, 19 MSBIN ve 5 RFNT =54 FST 28.311.740 B, FONT/ARC/HATA0. Önceki 22 banka kopyası, 17 şarkı banka kaynak exact, diğer metadata/medya korunmuş. 42 tekil/69 fiziksel yeni banka bekliyor.

R3RP8P tekrar denetimi: tüm 1442 STZ, EN/US/FR/GE/IT/SP/JP 6410 TEXT ve 111 FONT each; gerçek EN+US 12820 fiziksel/2759 tekil, aynı CSV. 363 FST HATA0, 9895 değişen, 23670 glif kayıt, müzik title/artist kaynak korunmuş. Yeni güvenli izole etiket yok; karma controller artwork ve sabit keyboard layout kaynakta.

### 30.12.2026 – RQNPWR kaynak eşlemeli redaksiyon

27 tekil/157 fiziksel metin (21 FR/DE doğrulamalı telsiz çıkış söylemi, 6 UI/profil). 28 sıkıştırılmış native blok değişti, 61 önceki patch parçası birebir. 74 sparse aralık 156.372.955 B; 1384 kaynak PAK/112 değişen, 78 EN tablo/10940 fiziksel/1860 tekil, 32 UI +24 subtitle glif, HOME/painted/clubhouse HATA0. Kaynak medya ve hedef olmayan üyeler birebir; cihaz testi yok.

### 30.12.2026 – RFEP01 gerçek locale dispatch

DOL tablo @file 0x385a30 ve epilogue @0x390460, PPC indexed load proof: locale 1/6 aynı e_%s.m/e_epilogue.m, index0 ayrı dil. 63 English bank /11489 kayıt manifest; 1240 skipped kayıtta ASCII sözcük yok. 43 e_n JP alternatifte 1847 kaydın 1839 unprefixed n ile raw exact, e_c ile yalnız 37 raw exact; key aynı diye kaynak kopyalanmadı. Read-only runtime_locale_audit.py HATA0, mevcut 133 hedef 12.599.569 B HATA0; hiçbir yama/CSV/medya değiştirilmedi.

### 30.12.2026 – S5TPAF native LOC hizalama ve ROLP8P puan atlası

S5TPAF: 195 EN+4 PAL LOC, 4467/4726 hash+ordinal eşleşme; 259 belirsiz kullanılmadı. 37 tekil/51 fiziksel redaksiyon, 15 yeni TR; 20 fiziksel kayıtta native 24B metadata ve daha uzun PAL tanığıyla yalnız 2B hizalama tüketildi, mutlak record end ve diğer baytlar exact. 1390 tekil/2673 fiziksel değişen, LOC yalnız tek FST değişti; diğer 75 ve XML byte-exact. 76 FST 11.555.794 B HATA0, font/home/strap HATA0.

ROLP8P: commonGradeus.tls texture0 5 izole RGB5A3 native puan etiketi; 16.391 piksel, texture1 yıldız ve sayılar exact, önceki 138 hedef exact. 19 TLS etiket/63.489 piksel, 139 FST 4.205.786 B HATA0. CI8 animated grade/ceremony ayrı, cihaz testi yok.

### 30.12.2026 – R69P36 native DAT kaynak audit

22 UI kelime/redaksiyon, 26 fiziksel TEXT, FR/DE ve kaynak yer adları/marka kontrolü. 446 tekil/609 fiziksel/522 kaynak farklı; dört native DAT sadece TEXT, diğer section/padding ve önceki 7 hedef birebir. 11 FST 3.874.816 B, 6 font, 42 raster/14.301 tile, lisans/strap/HOME HATA0. Kaynak medya ve müzik değişmedi, cihaz testi yok.

### 30.12.2026 – RSBP01 kupa, SV4E8P ve R9IP01 gameplay native

RSBP01 544 exact kaynak kupa açıklama SHA+ordinal, ilk 80 içinde 76 TR; 468 kaynak korunmuş, font latin12 native advance max ve satır sayısı aşılmadı. Önceki 54 hedef birebir; 55 FST 29.497.887 B HATA0. 41 açılmamış banka/68 fiziksel kopya.

SV4E8P: 44 kaynak FR/DE destekli redaksiyon, 81 STO+80 XML fiziksel değer, 13 runtime entry. Diğer 50 runtime hash, 14183 nonpatch indeks ve 5 MotionPlus binary birebir; 6 FST 6.746.360 B HATA0.

R9IP01: 11 doğal ASCII Türkçe gerçek gameplay etiket, 27 loose +27 archive native pane, 10 BLO+same-size blo__eng.arc. BE16 uzunluk değişimi aynı 4B footprint ve muhafazakâr source cell/pane ölçüsü içinde; diğer tüm bytes, .dir, önceki 10 launcher hedefi birebir. 21 FST 2.409.752 B Gameplay ASCII HATA0. P2DFont 882 native glyph map, tüm atlas dolu; Türkçe özel glif ve diyalog çözümü henüz yok, DOL/font değişmedi.

### 30.12.2026 – ROLP8P CI8 tören bildirimi

GradeCeremonyus.tls texture8 native 542×40 pad544, FR/DE/IT aynı geometri değişken full-sentence source kanıtı; EN alpha bbox 58,6,483,39, TR 58,8,483,36. 10.058 native indeks değişti; 256 RGB5A3 palet, padding, diğer doku ve önceki 139 payload exact. 20 etiket/73.547 piksel+indis, 140 FST 4.407.930 B HATA0. Animated individual letter/UV CSD GNCP çözülmedi, kaynakta; cihaz testi yok.

### 30.12.2026 – SKUP78 native menu ve kayıt redaksiyonu

19 source FR/DE destekli UI/kayıt redaksiyonu, sec_menu/sec_trc 19 fiziksel değişim, diğer 2886 değer ve 2523 kaynak non-Lua kaynak birebir. 2617 tekil/2905 fiziksel, 2528 kaynak farklı/2272 tekil; builder --text-only, sekiz diğer FST/XML birebir. 9 FST 17.176.017 B HATA0, native RES/CFX/interface font ve HOME/legal/startup bağımsız doğrulandı; ses/medya aynen, cihaz testi yok.

### 30.12.2026 – RT5P8P native güvenlik ve legal fallback

14 PTEX/28 kaynak ekran taraması, 6 EN PAC/12 fiziksel uyarı ekranı, 8 tekil, 16 tekil/24 fiziksel alan, 164.830 RGBA8 piksel ve 14.010 CMPR blok; alpha, çizim/logo ve diğer bytes exact. 0bc4f552 English fallback TEXT source SHA 7544ca86 ile exact, kendi atlas 38 yeni glif/10 fiziksel çeviri. Ek 7 PAC deterministik; önceki 94 manifest girdisi ve 23.101.440 B tail prefix exact. 14284 fiziksel/1697 tekil/10025 değişen, 5750 glif, 101 PAC, 2 FST 32.428.032 B HATA0; cihaz testi yok.

### 30.12.2026 – SRXE52, RSBP01 ikinci kupa ve SEMP4Q kaynak denetimi

SRXE52 19 tekil/40 iki EN ResourceLoc fiziksel redaksiyon; kalan 4752 değer, 26 base GFX, 17 GFX UI ve 1 static hash birebir. 1672 tekil/4792 fiziksel/3284 source farklı; 410 glif/41 font, 5 targets 10.659.159 B HATA0.

RSBP01 ikinci kupa 80–199, 109 yeni TR, 11 source, 185/544 toplam TR; 359 source (15 ayrılan/344 henüz incelenmemiş). Önceki 734 CSV kayıt ve 54 payload/XML exact. 55 FST 29.496.159 B, ARC 28.381.481 B HATA0, tüm 185 source native RFNT genişlik ve satır denetimli.

SEMP4Q: 34 subtitle asset 400 fixed 76B ID+timing, gerçek insan dili metni yok, ID→DICT hash henüz source-proven değil. 3 language select NIF dil adları ve karma art kaynak, NTSC PC DICT aynı Wii DICT SHA. Mevcut 23 FST HATA0, yeni payload yok.

### 30.12.2026 – R9IP01 ikinci runtime BLO batch

8 ek doğal ASCII Türkçe etiket, 33 ek active loose +33 source-identik archive copy. P2DFont native IA4 marker-row advances/bearings ve her iki 24×24/24×28 geometri sığması bağımsız doğrulandı. Önceki 27 loose/27 archive etiket exact; yeni 33 archive record 335 byte değişti. Toplam 19 tekil/60 loose+60 archive, 22 BLO+1 ARC+10 launcher=33 FST 2.477.624 B HATA0. Tüm 882 GID map ve 1024 GX texture sınırı nedeniyle iki geometrinin ortak 6 glif çözümü henüz yok; DOL/font kaynakta.

### 30.12.2026 – S72E01 iki native HOME katmanı

Launcher hbm + VC HomeButton3 ayrı 4 UTF16 CSV 16 prompt; 2 U8 29 I4 grafik, iki RFNT 8 yeni glif, diğer 180 üyeler byte exact. VC native LZ10 little-endian bağımsız decoder. 6 ek FST 566.572 B, toplam 33 XML 2.460.436 B HATA0, önceki 932 MSBT/619 TR ve ST10 exact. Klasik altı ROM ve medya kaynakta; cihaz testi yok.

### 30.12.2026 – S72E01 native LZ11 strap

Main.US_ENG.arc.cmp native LZ11/U8, 3 CMPR (640×480,304×240×2) +1 IA4 (512×64), 5 metin alanı 6280 CMPR blok/8480 IA4 piksel; 13 başka U8 üyesi, tüm hedef dışı byte ve grafik exact. 1 FST 77.343 B, toplam 34 hedef 2.537.779 B HATA0; ROM, ses/müzik/video unchanged, cihaz testi yok.

### 30.12.2026 – RV9P78 native layered patch üretim onarımı

19 source DE/NL destekli UI/dialogue redaksiyon/488 fiziksel, 30 EN PAK/92 STR, diğer 13870 değer, SUB/font/grafik önceki patch birebir. Builder önce safety/flying katmanını doğruluyor, 63 base signature ve iki flying prefix hash kaynak+yeniden üretilmiş native output ile güncelleniyor; değiştirilmiş CSV artık eski hash engeline takılmıyor. 920 tekil/14358 fiziksel/13774 source farklı; 158 SUB/140 farklı, 92 font kopyasında 12 TR, 544 PAK/476 relocate, 65 parça 6.125.120 B HATA0. Kaynak medya exact; cihaz testi yok.

### 30.12.2026 – RSBP01 kupa üçüncü, RBBP99 CI8, RIAP52 ve SKUP78 audit

RSBP01 200–319 111 yeni TR; 296/544, 248 source (24 ayrılan/224 incelenmemiş); önceki 732 kayıt exact. 55 FST 29.493.927 B, 31 ARC 28.379.249 B HATA0.

RBBP99 3 source CI8 texture group685, 10 izole menü etiketi, 20.079 indeks; palette, çizim, eski 61 RGBA8 etiket ve diğer 89 payload/XML exact. 90 parça 213.497.856 B HATA0, 8662 runtime/8068 changed/92 font, 387 puzzle source no verified mapping.

RIAP52 18 source dil karşılaştırmalı UI/level/save redaksiyon/43 fiziksel US+UK, kalan 3311 EN ve tüm non-EN source bytes exact. 1375 tekil/3354 fiziksel/1299 TR/2712 değişen, 24 glif, 7 hedef 3.659.968 B HATA0; tek Filelist.000.text değişti.

SKUP78 8 base RES/393 Lua kaynak audit: legacy generic Play Game literal gerçek Wii dispatch kanıtlanmadı, kaynakta. 9 FST 17.176.017 B HATA0; hiçbir ek payload veya medya değişmedi.

### 30.12.2026 – R3MP01 kompakt native menu redaksiyon

32 kaynak EN/FR/DE UI/bağlantı/kayıt/galeri/map metni/44 fiziksel; 2044 dünya catalog kayıt SHA exact, yalnız 6 kompakt PAK değişti, diğer 18 hedef exact. 24 FST 78.429.888 B HATA0, 20 PAK 2216 STRG 11958 kullanım 8334 TR değişen, 74 font pair/624 glyph, HOME/title exact. Kaynak müzik/medya ve gameplay unchanged; cihaz testi yok.

### 30.12.2026 – RQ8E08 native MIX kontrol kodu düzeltmesi

23 source EN/FR/DE/IT/ES UI redaksiyon, 254 fiziksel değer/26 native MENU.MIX üyesi. Kaynak tek ters eğik çizgi önceki TR iki oluyordu; native kontrol imzası doğrulaması onarıldı. Önceki builder byte exact yeniden üretim, 4416 diğer üye önceki patch ile exact; 1992 tekil/21582 native/11402 changed, 882 metin/14 font, MENU.MIX17.046.786 B HATA0, toplam 10 FST/17 XML19.635.484 B; HOME, strap, medya unchanged; cihaz testi yok.

### 30.12.2026 – RSBP01 kupa dördüncü, RBBP99 CI8, R2TP41 ve RS9P8P HOME

RSBP01 320–439 113 ek TR/7 source, 409/544 kümülatif, 135 source (31 ayrılan/104 incelenmemiş). Önceki 730 CSV ve 54 payload/XML exact. 55 FST 29.492.532 B HATA0.

RBBP99 11 fiziksel/6 unique pure CI8 sonuç etiketi, 4 doku 22.487 ek indeks. Eski 86 part exact. 82 toplam fiziksel (61 RGBA +21 CI8) /25 doku, 42.566 CI8 indeks, 90 parça 213.497.856 B HATA0. 387 puzzle kaynak korunuyor.

R2TP41 72 EN/FR/DE karşılaştırmalı UI/dialogue redaksiyon, 5 yeni TR, 1017/1202 changed, 45 source empty. Yalnız COMMON.PAC 4.681.800 B, diğer 19 hedef exact, 20 FST 20.680.832 B HATA0. Font/HOME/STRAP/title ve medya exact.

RS9P8P HBMD 4 native EN prompt 2720 prefix (audio U8 öncesi), HBMME OOCH source U8 hash RMAP01 exact 14 I4 label +13 RFNT glyph;108 old glyph,4 icons+86 source assets exact. UI append 112.593 B, önceki 217.088B append prefix exact, başka 14 patch part exact. 17 range 714.282 B HATA0, deterministic full rebuild, medya byte exact. GVR atlas ayrı; cihaz testi yok.

### 30.12.2026 – SNCP8P native XTB redaksiyon

15 EN/FR/DE source UI/dialogue, 18 fiziksel XTB, 3 native CPK üyesi, diğer 3177/3180 exact. 651 distinct/8292 physical/5332 changed,59 text archive+1 font,91 UI archive/943 labels. 8 sparse aralık 18.700.760 B HATA0; eski 9 aralıktan bir gereksiz üretilmiş 5048 B part artık XML hedefi değil. Kaynak artwork, şarkı/müzik/audio/video unchanged; cihaz testi yok.

### 30.12.2026 – RSVP8P FCO warnings ve RS9P8P CI8 save/shop

RSVP8P: 18 genuine source native save/Mii/controller warning redaksiyon,31 fiziksel hücre, yalnız startup_save.onz 222983 B, diğer decoded cell/style/source original/metadata exact. Önceki builder byte-exact yeniden üretildi; 47 extra file,1100 records,834 changes,48 sheets/616 unique, HOME+GVR HATA0, 410 target 48.823.916 B.

RS9P8P: SAVE2DE/SHOPE 10 izole ordinary CI8 label, 11.756 native indeks. Native palette/UV/geometry, alpha bbox, prior329728B append prefix ve diğer15 hedef exact; iki OOCH üye append, toplam17 patch896554B HATA0. Artwork/music/audio/video exact; MISSION_E0 separate style-only candidates. Cihaz testi yok.

### 30.12.2026 – RSBP01 tüm kupa açıklaması denetimi

Son 440–543 grubu 91 yeni TR/13 source; toplam 544 source record tek tek incelendi, 500 doğal Türkçe/44 özgün alan. Tüm 500 native RFNT line advance/control/line count bağımsız denetlendi. Önceki 752 CSV kayıt ve 54 payload/XML exact. 55 FST29.491.463 B,31 ARC28.376.785 B; 3 extra banka/843 satır/750 unique changed,26 physical copies/2959 rows/2774 changed; FONT/ARC/HATA0. Kalan 41 source-native banka/68 kopya ayrı; cihaz testi yok.

### 30.12.2026 – RENP8P native FCO warnings

20 source normal Wii/system/save redaksiyon,21 fiziksel FCO cell, yalnız inter_war_msg_eng.one 29.332 B, eski builder source output exact, diğer logical text ve source glyph/style/metadata, 22 diğer hedef exact. 17 text archive/7166 record/4875 changed/3057 unique, HOME/STRAP/MMENU HATA0, toplam 23 FST 16.314.312 B, kaynak medya unchanged; cihaz testi yok.

### 30.12.2026 – R8JPWR gerçek PAL yerel kaynaklar ve RS9P8P mission atlası

R8JPWR PAL DOL iki StringsPAL literal ve sıfır StringsNTSC; 64 yeni gerçek PAL EN/UK kaynak bankı, eski 32 NTSC payload exact. Her PAL 17195 kayıt/7227 nonempty/6524 changed; 102 source variant row individually verified, 307 PAL/308 NTSC notes preserved. Toplam 51585 records/21681 nonempty/19570 changed, 5255 CSV key, 390844 native gap bytes/154755 empty metadata exact. 96 FST 6.253.880 B TEXT HATA0. Font source geometry:25 BTF paired 169+43 pages/5326 layer inbounds,150 disjoint donor,44/48 compressed donor shared blocks. Six TR glif unresolved impacting 17263 physical messages, no runtime glyph alias/DOL alteration. No false font complete.

RS9P8P Mission_02_E status texture 9 isolated labels, 34549 additional indices restricted to own source sprite palette and bbox, previous512000B append prefix and prior15 targets exact. 19 UI labels46305 indices; 17 sparse 1.025.578 B HATA0, source artwork/music/audio/video exact.

### 30.12.2026 – RDSPAF kaynak eşlemeli native AFS redaksiyonu

49 tekil/568 fiziksel (8 dialogue/20,12 menu/12,29 extra menu/536), 30 native AFS sparse range değişti, diğer753 target byte exact,783 XML70.935.746 B HATA0. 4876 dialogue physical/3548 reviewed/4629 changed,3314 menu unique/31989 physical/25740 changed,518 skill labels/1396 records,658 graphic labels/276 textures. GRAFIK/BOOT/ALL MENU/SKILL/HOME/AFS independent HATA0, native other languages/media preserved, cihaz testi yok.

### 30.12.2026 – STKE08 native SEQ menü slotları

21 source native ordinary label/3 SEQ/2 FPK; mevcut üç ÇÖÜ RAM kod eşlemesi proof, editor whitelist printable ASCII+existing ÇÖÜ. 21 exact slot source ranges dışında tüm decompress member byte exact, 114 RAM entries unchanged. 157/157 SEQ,320 native texture,169 logical,HOME 8/13 RFNT,9 FPK 18 part7.622.560 B HATA0. DOL code, diğer dil/medya exact; cihaz testi yok.

### 30.12.2026 – RSBP01 ek 3 native UI bankası

141 unlock/139 TR,19 controller/17 TR,59 rules/50 TR; 219 source SHA+ordinal/206 unique changed,6 physical/520 source rows/501 changed. Önceki843 CSV exact, iki yeni ARC+iki mevcut; 57 FST31.262.157 B,33 ARC30.147.479 B HATA0. Extra6 banks1062 rows/956 unique changed/32 copy/3479 physical/3275 changed. Kalan 38 native banka/62 fiziksel kopya. Kaynak şarkı/metadata ve medya korunmuş; cihaz testi yok.

### 30.12.2026 – R8JPWR HOME ve RS9P8P ranking

R8JPWR HOME Button2+3 5 CSV+3 EN archive, 17 EN prompt/32 fiziksel I4/I8/8 RFNT,222 U8 member. Seven source file RQ8E08 SDK SHA exact, unique UTF16LE network.csv BOM + irregular dummy/source formatting preserved, only EN field changed. 8 FST950488B, prior96 STR exact; total104 FST7204368B TEXT/HOME HATA0. Native gameplay six missing glyphs unresolved.

RS9P8P NRNK_E 20 native ranking/ghost label,14 RGBA8 25189 pixels +6 CI8 20762 indices. Source alpha seam proof, exact original bbox/palette and source SHA, art/media exact. Prior641024B append prefix and15 other targets exact. 39 UI label/92256 pixel-index,17 range1252906B HATA0.

### 30.12.2026 – SIIP8P ve RBWP01 source menu redaksiyon

SIIP8P 19 source EN/FR/DE UI/save/COM metni, tek native title_menu.xtb,9964/9965 CPK member exact. 5714 distinct/7334 physical/6205 diff,158 relocated,12 glyph,50 SurfRide label109827 indices,2 ranges10288704B HATA0.

RBWP01 frontend2 1378 EN/FR/DE source row,29 tekil/30 fiziksel UI/system; yalnız tek frontend2English.str,69 diğer STR exact. 3275 unique/3185 changed,8633 physical/5763 diff,70 FST1125426B TEXT HATA0. 7 FNC/215 lookup/63 source atlas,502 bank68582 records; 6 TR glyph missing,17656 uses. No donor guess, font not complete; source music/media/gameplay unchanged.

### 30.12.2026 – RSBP01 adventure, rules, sticker native bank

223 source SHA+ordinal,36 map/33 TR,147 rules/133 TR,40 sticker UI/40 TR;206 changed unique,6 physical banks/553 rows/505 changed,prior1062 CSV exact. 58 FST32034477B,34 ARC30919799B; extra9 banks1285 rows/1162 unique changed,38 copies4032 rows/3780 changed. FONT/ARC/HATA0, source names/metadata/music/media preserved. 35 native bank/56 physical copies remain.

### 30.12.2026 – RS9P8P native RGB5A3 result atlas

WINLOSE_E SurvivalBowl_E 6 isolated native text labels,9810 RGB5A3 changed pixels in source bounds with original color words only, all palette/alpha bounds/UV geometry, other texture/art/icons/source exact. GOAL standalone letter animation source preserved. Prior868352B append prefix,15 other payloads exact; additional OOCH40539B. 45 total UI labels102066 pixels/indices,17 range1293866B HATA0; audio/music/video unchanged.

### 30.12.2026 – R9IP01 üçüncü runtime BLO ve SEMP4Q DCT redaksiyon

R9IP01 10 ek doğal ASCII TR etiket,39 loose+39 byte-identical archive source panes, BE16 4B footprint and both glyph geometry fit. New ARC diff344 bytes only selected native records; previous launcher10 exact,26 BLO+1 ARC+10 launcher=37 FST2490488B HATA0. 29 distinct/99+99 physical; six gameplay glyphs unresolved.

SEMP4Q exact PAL FR/DE source DCT hashes,17 natural UI/dialogue revision/34 physical; former DCT source-proven rebuild exact, old/new 14461 other physical values exact. 2 English PAKs, other21 FST source prior exact, baseline hash updated only two validated DCT. 6511 unique/14495 physical/13957 changed,24 shared TR glyphs,23 FST8258728B HATA0; media unchanged.

### 30.12.2026 – RPGE5D native LOC menu

21 source-based EN/FR/DE/IT/ES UI/save warning redaksiyon/27 fiziksel. 3 slot candidate native capacity due prior unchanged. Common820/840, game1420/1420, memory2548/2996, shell1020/1020; 7 LOC/Shell target changed,12 previous exact, 503 unique/758 physical/521 changed,15 LOC/4 FDF/24 glyph,18 FST/19 part13.164.770 B HATA0. HOME/strap native and source media/gameplay unchanged; cihaz testi yok.

### 30.12.2026 – RS9P8P survival, record, mission loading

SURVIVALMESSAGE_E/TATKT_E ve MST01E..MST16E 22 physical/7 unique CI8 labels; per-texture SHA, original alpha bbox, own source palette, source/tr visual proof. 93585 new native indices (20571 survival+15881 record+57133 loading). Prior909312B append prefix and15 other payloads exact;499712B aligned append. 67 total UI labels195651 pixels/indices;17 patch1793578B HATA0. Artwork/action text geometry, source media/music/audio exact; cihaz testi yok.

### 30.12.2026 – RB4P08 native ordinary dialogue ve memory card

27 SS natural ordinary dialogue/menu and17 Wii memcard warnings,44 source-aligned physical CSV rows. EN MDT and EN/FR/DE DAS source slots verified; memcard12480/15200 B. 3 payload changed,167 others exact;170 XML nodes,52 disc paths,7.936.844 B HATA0;198 SS,461 extra/1277 physical,35 EVD,543 DAS,12 font and native graphics/HOME/strap exact. Technical content, gameplay, source media/music/audio/video and metadata untouched; cihaz testi yok.

### 30.12.2026 – SJDX41 source metadata restoration ve R2VP01 native labels

SJDX41 13 ordinary native UI redaksiyon/91 physical, previous98 ile111/777. 284 inherited changed credit tag özgün source exact recovery/1988 physical; tüm 2264 protected section1/2/7/8 kayıt ×7=15848 source exact, native None sentinel included. 2014 other BF records old/new exact; 2012 actual source exact (2 font additions only). BF153590010B,10 FST161606194B FULL original/source + snapshot HATA0. Actual song/audio/video/lyrics/media unchanged.

R2VP01 M_FONT02EU 2 pure button labels both IA8 mips, MENU02EEN 2 RGBA8 labels and duplicate UV exact; 4 unique labels/5 native refs/6 mip regions/4413 pixels;2 sparse294912B. All previous52 payloads and 46 EN story atlas/art/media exact.54 FST16073772B HATA0.

### 30.12.2026 – RS9P8P native keyboard funkc labels

KBD_E 3 genuine isolated UI labels Cancel/Symbol/Space, two CI8 textures 4022 indices. Key glyphs/key mapping, OK/Acc/Shift, arrows, original palette and geometry exact; previous1409024B append prefix and15 targets exact. OOCH55657B + alignment,17 sparse1850922B HATA0,70 total UI label199673 indices/pixels. MMSEA native 10-group archive 50 GVR, nested range proof required before changes; source art/media unchanged.

### 30.12.2026 – SDNP41 ordinary native UI

21 source EN/FR/ES/IT UI/score/system redaksiyon,215 TextPackages native ID source check,208 EN changed,7 invariant. Protected media/source metadata untouched; 22 BIG members (Sound/DS_SND/DS_SFX other resources),53 other CLIP,8 language, actual songs/lyrics/choreo/video exact. 1 BF19966207B, other7 prior exact,8 FST23345291B HATA0,18 glyph/82 GFX/HOME/strap; cihaz testi yok.

### 30.12.2026 – SJTP41 ve R7GPAF UI metadata source restoration

SJTP41 13 ordinary UI/39 physical;251 inherited credit tag×3=753 physical özgün source exact. 2334 protected tags×3=7002 exact and1296 other BF records old/new exact, all song/title/artist/lyrics/media unchanged; new source proof ui_baseline hashes, reproducible ui-only bit exact. BF72242910B,6 FST77386450B HATA0, prior5 exact. Source-only approximately and lozenge symbol coverage exception remains, no Turkish glyph issue. SJDX41 source audit extra duplicate exact file cleaned 149758576B, original E: verified.

R7GPAF 30 ordinary menu redaksiyon,37 source gallery song titles restored EN source UTF16 bytes exact. 5 language resident1149/subresident559,67 CSV rows,817 EN!=TR/938 filled/770 empty, two text files changed/font39516B identical,3 FST83432B HATA0/7 regressions. Actual audio/music/video/gameplay/credit names unchanged.

### 30.12.2026 – RSBP01 ek 4 UI bankası ve RBBP99 options/status

RSBP01 34 controller/33TR,38 friend list/37TR,44 rotation/32TR,56 tournament/41TR. 172 source rows/143 Turkish;5 bank copies216 rows175 changed. Prior1285 CSV exact. Native printable control params KK/MM/EE/44/::/...../ϴ/)333 independently checked. 60 FST32575223B,36 ARC31460545B;13 extra1457 rows1305 unique changed,43 copies/4248 phys/3955 changed. HATA0,31 banks/51 copies remain.

RBBP99 10 pure isolated CI8 options/status labels,4 native texture,33494 changed indices. g687 8403,cddata1 g63 652,g70 24439;87 prior parts/XML unchanged. 92 native UI labels/29 textures (61 RGBA191421 pixels+31 CI8 76060 indices),90 parts213497856B HATA0. Lap Time mixed art and387 puzzle source preserved, media unchanged.

### 30.12.2026 – RS9P8P gerçek nested MMSEA ana menü

5.775.104B source native 10 groups/29 sections;7 GVR tables/50 source textures,22 NGIF object/animation sections exact consumed chunks, no audio/music/video section. Independently verified cumulative table pointers and member extents. Atlas #27 group/section3 member9,101991 source-bounded CI8 indices,31 pure mode/options/tutorial label. Prior1466368B append prefix+15 other outputs exact,49 other textures, model/animation/geometry/art exact. New OOCH2201305B,101 UI labels301664 pixels/indices,17 ranges4052522B HATA0.

### 30.12.2026 – RMLEH4 source ordinary launcher/system menu

17 source EN ordinary UI/system redaksiyon,38 physical CP1254 fixed slots(20 main/18 ms6),12 prior sparse DOL parts and20 RAM values. RAM address/guard, control tokens, all code except fixed text slots, ROM/gameplay and music/media/credit exact. 258 native DOL text/153 RAM guards,89 interview/31 gallery,737 POD/15 font+3 strap,60 glyph,HOME16/29/8;31 disk parts3473401B HATA0.

### 30.12.2026 – RSBP01 UI 4 bank, RBBP99 score/count ve RS9P8P MMSEA rules

RSBP01 spectator31/28TR, share25/24TR, char selection33/24TR, result17/15TR;106 source/91 TR,7 physical banks189/163 changed; previous1457 CSV exact. Native Z/L/VTO signature proof,61 FST32816116B HATA0,37ARC31701438B,extra17 bank1563 source1396 diff,50 copies4437/4118 diff.27 bank/44 copies remain.

RBBP99 13 new native CI8 source isolated labels/6 textures,40 other source audit;18473 changed indices. 6 cddata1 groups (0,52,72,76,78,89) changed,84 other parts/XML exact;105 UI labels/35 textures,44 CI8 94533 with61 RGBA191421,90 parts213497856B HATA0,387 puzzle source unchanged.

RS9P8P MMSEA #5/#6/#7 22 pure rule/score/grade labels,26213 new CI8 indices, numbers/Normal source, source palette and geometry exact, previous #27 31 labels byte exact. Prior1466368B append prefix+15 other patch exact. 123 total UI labels327877 pixels/indices,17 range4044330B HATA0. Other model/art/media unchanged.

### 30.12.2026 – R8JPWR gerçek native additive FNC Unicode çözümü

Source main.dol lookup 0x8045B424 high Unicode byte selector at map+4 and u16 table +0x104; loader 0x80459798 endian swaps (base page count+nonzero selectors)*256. Existing base count1 retained, selector[1]=2, new 512B page. Terminal map offset proof all26 source FNC. csans0.fnc 215→221 native metric,6 actual U+01xx chars mapped GID247–252; all256 old lookup and215 old metric/layer bytes exact. csans.btf 5→6 source RGBA8 tiled pages, all5 chunks byte-exact, appended page with source-native donor pixel shapes and small marks. CSANS FONT/HOME/TEXT HATA0; prior104 payload exact,2 FST205120B added;106 FST7409488B. Other25 FNC including legal unresolved; no aliases or DOL edits, no hardware test.


### 30.12.2026 06:03 - Native font ve veri araliklari
- `R8JPWR`: 4 ek native RGBA8 font, 24 yeni gerçek Unicode glif; toplam 5 font/30 glif, 114 FST 8.166.908 B HATA0, 21 font ayri.
- `S72E01`: 3 VC DOL veri bölümünde 4 kaynak İngilizce prompt/24 fiziksel satır; 6 seyrek aralık, 37 özgün FST/40 XML 2.539.315 B HATA0, ROM ayri.
- `RSBP01`: 4 macera UI bankası, 31 kayıt/21 TR; 63 FST 33.154.541 B, toplam 21 ek banka/1594 kayıt/1417 değişen tekil, 23 banka/40 kopya bekliyor; HATA0.
- `RS9P8P`: MMSEA #25/#26 20 native label; toplam143 grafik/375598 piksel veya indeks, 17 range 4.034.090 B HATA0.
- `RBBP99`: 20 ek CI8 label/5 texture; toplam125 grafik/40 doku, 92 parça 220.504.064 B HATA0, 387 çözülmemiş kaynak korunur.
- 107 XML, 19.989 disk + 267 RAM hedefi; 58 tamamlanan, 4 resmi TR, 49 kismi. Cihaz testi bekliyor.


### 30.12.2026 06:05 - Ek yerel font ve UI
- `R8JPWR`: 5 ek P8 fiziksel font cifti (3 tekil, 2 birebir ModelView); 30 yeni fiziksel glif, toplam10 fiziksel font/60 glif; 124 FST 8.495.852 B HATA0. 16 metin fontu bekliyor.
- `RSBP01`: 4 ek UI bankasi/32 kayit/30 TR;64 FST 33.851.269 B, 25 banka/1626 kayit/1447 tekil degisen, 19 banka/36 kopya bekliyor. HATA0.
- `RS9P8P`: 24 ek izole native oyuncu/etap/gorev etiketi, 167 grafik/415407 indis veya piksel,17 range 4.025.898 B HATA0.
- 107 XML 20.000 disk +267 RAM.

R8JPWR fontb/NottkeL/NottkeO/KomikaDT: 24 glif,860 eski metrik/28 atlas exact;132 FST8.935.092 B HATA0,14 fiziksel font/84 glif; 12 bekliyor. 20.008 disk/267 RAM.

S72E01 N64 DOL original 10 Shift-JIS ST10 banks; 2 EN banks 8 warnings/16 physical,54 source unchanged,56 ASCII display fallback positions,8060B two data-only range,38 distinct FST/42 XML2547375B HATA0. 20.010 disk/267 RAM.


### 30.12.2026 06:09 - Ek atlas ve sistem metinleri
- `R8JPWR`: BSTWARS P8, valhallabig RGBA8, Chisel_CN I8 18 ek glif;17 fiziksel font/102 glif,138 FST10.281.972 B HATA0,9 font bekliyor.
- `RBWP01`: Gercek native R8 benzeri DOL loader/lookup kaniti; Chisel_CN, Chisel_CN_O, Techno_HB 18 Unicode glif/645 eski metrik/15 atlas exact.6 yeni FST272284 B;76 toplam FST1397710 B HATA0. 4 font bekliyor.
- `RSBP01`: 4 ek UI/13 kayit;66 FST35.064.516 B,29 banka1639 kayit1460 tekil TR, 15 banka32 kopya bekliyor HATA0.
- `S72E01`: 12 ek N64 ST10 uyari/24 fiziksel;40/70 degisen,30 kaynak exact,120 Shift-JIS fallback;42 XML2.547.375 B HATA0.
- 107 XML 20.024 disk/267 RAM.

RS9P8P #1/#11: 24 source-isolated gear and player menus,29322 new CI8 indices,191 labels444729 indices/pixels; 17 ranges4015658B HATA0, prior167 source output exact. Mixed masks, art, all source media preserved.

S72E01 N64 ordinary ST10 complete (32/35 ID,64/70 physical; six dummy/trial source preserved, 266 fallback chars, %ld exact),42 XML2547375B HATA0. ROM and full font separate.


### 30.12.2026 06:14 - Native CMPR layers and challenges
- `R8JPWR`: subtitles/Techno_HB layered CMPR+I4 12 yeni Unicode glif;283 source compressed blocks/2912 alpha exact,19 fiziksel font/114 glif,142 FST10.439.972 B HATA0;7 font bekliyor.
- `RSBP01`: 387 challenge source row,78 ordinary TR task instructions, titles/music metadata source exact;67 FST36.969.602 B HATA0;14 banks31 copies +178 remaining challenge instructions.
- `R9IP01`: 2 ek dogal ASCII kopyalama etiketi;31 unique/206 physical;37 FST2.490.488 B HATA0;J2D Latin1 source mapping proof, 21x36 shared geometry incompatible, six glyphs unresolved.
- 107 XML 20.029 disk/267 RAM.

ROLP8P GradeTeamus.tls 2 source-proven localized phrase x color and IA4 matching alpha,4 physical,34716 pixels,24 labels108263 pixels, old140 FST exact,141 FST4697850B HATA0; 20030 disk/267 RAM.

RBWP01 all 7 physical FNC/BTF native font pairs solved: Chisel_CN_L IA4 (source FNC6+BTF7 dynamic loader, append index7 count8), Debugging RGBA8, ModelView fonta/tcktape P8 exact source; 24 new +18 prior =42 glyphs,1505 old metrics/1792 lookup/47 atlas chunks exact, total84 FST1986512B HATA0. 70 STR source output unchanged. No DOL edit. 20.038 disk/267 RAM.

R8JPWR Chisel_CN_L/O, valhallabold CMPR+I4 18 real glyphs,old645 metrics/40 chunks exact;673 more source compressed blocks/7548 alpha exact; zero visible ink overlap. 22 physical pairs132 glifs,148 FST10885140B HATA0,4 font remains. 20.044 disk/267 RAM.

RSBP01 challenge source rows120-239 80 more ordinary instructions,158/258 TR; all reward titles/song data original,98 pending +2 protected. 67 FST36969816B,30 extra banks2026 rows/1618 changed; HATA0.


### 30.12.2026 06:19 - Native Mario UI layers
- `SMNP01`: 18 fiziksel/9 unique BRLYT default panes,5 locale source proof and66 animation records unchanged;37 panes,35 FST11.045.092 B HATA0.
- `ROLP8P`: 20 more source-proven pause/help/training RGB5A3 labels,46953 pixels,44 TLS labels155216 pixels;145 FST5.331.802 B HATA0.
- 107 XML 20.053 disk/267 RAM.


### 30.12.2026 06:20 - Native HOME and challenge coverage
- `RBWP01`: PAL actual71 EN STR,70 patched +credits source,7 font pairs all solved, native HOME16 prompts/29 labels/8 RFNT,4 safety texture/8 regions,9276 CMPR blocks.92 FST2.949.697 B HATA0.
- `RSBP01`: Challenge all reviewed,253/387 changed (250/256 ordinary instructions +3 dialog),128 reward titles and6 music instructions source exact.67 FST36.969.878 B HATA0;14 other banks31 copies remain.
- 107 XML20.061 disk/267 RAM.

R8JPWR Debugging source declared7/actual6 old layers only0-5; page6 now real, count remains7; valhalla native CMPR+I8; two fonts12 glyphs430 old metrics22 source chunks,223 copied CMPR blocks2329 exact alpha. nottke2 CMPR 12 Turkish glyphs incl six Latin1 real 8x13 source placeholder corrections, old215 metric/6 page exact;180 lossless source blocks. 25 paired fonts156 physical glifs,154 FST11092168B HATA0; legal0.fnc no paired atlas in FST. 20.067 disk/267 RAM.


### 30.12.2026 06:23 - Additional pane and native menus
- `SMNP01`: 4 ordinal suffix panes source BMG proof;41 total panes,36 FST11.274.244 B HATA0. Remaining unrelated sample placeholders/art preserved.
- `ROLP8P`: 10 more native select/top labels,27726 pixels;54 total TLS labels182942 pixels,148 FST6.372.346 B HATA0.
- 107 XML20.071 disk/267 RAM.

RSBP01 sticker effect bank799 rows x2,25 ordinary UI translations/50 physical,700 blank+30 control-only+44 source exact other fields. 68 FST37185515B,31 extra banks2825 rows1738 changed,65 copies6498 rows4485 changed,13 other banks29 copies. HATA0. 20.072 disk/267 RAM.

ROLP8P menuTitleHeaderus.tls15 source-localized RGB5A3 menu title regions (FR/DE/IT proof),native gradient/palette/ROI exact,20842 pixels,69 total labels203784 pixels;149 FST6615386B HATA0. 20.073 disk/267 RAM.

RBWP01 actual PAL Frontend2.xml language UK -> Frontend2UK.str, DOL globeng.str at0x48F9B4/globUK.str at0x48F9C0, old English suffix filter missed. 70 uppercase UK source incl credit;69 noncredit STR8582 rows5507 changed, both globeng.globuk1556 rows255 changed. 84 new ordinary exact-source TR; 267 UK and656 global unmatched physical/593 unique source-only preserved. 71 new FST1302370B, previous92 output exact,163 total4252067B HATA0. Other graphic/legacy WDF/residual global scope separate; 20.144 disk/267 RAM.


### 30.12.2026 06:28 - Startup safety and native UI coverage
- `R8JPWR`: 3 unique English safety warnings/8 physical CMPR regions,8967 blocks,156 FST11.167.735 B HATA0;legal0.fnc solo FST/no standalone DOL reference,source retained; other3 legal images separate.
- `RSBP01`: 25 more ordinary UI records38 physical;69 FST37.253.313 B HATA0. Remaining8 banks18 copies3770 logical12710 physical source titles/name/music/credit metadata;36 extra banks2927 rows1763 changed.
- `RMAP01`: Source audit296 STPL/2285 entries/129 distinct remaining wide visuals; 0 missed exact copies of839 raster labels, other mixed panels and SBN score geometry unresolved. 145 FST HATA0 unchanged.
- 107 XML20.147 disk/267 RAM.

### 31.12.2026 - UK/global redaksiyon ve startup uyarilari
- RBWP01: UI2 55 tekil/96 fiziksel, UI3 36 tekil/57 fiziksel; onceki 84 ek kaynakla cakismadan, native kayitlar ve diger alanlar exact. 245 UK +525 global physical source-only,502 unique. 163 FST4.251.299 B HATA0.
- R8JPWR: 7 tekil/9 fiziksel kaynak warning region; 3 native BTF,9.885 CMPR block, ikon/URL/diger block/header exact.159 FST11.472.258 B HATA0. Legal0 FNC eslesmeyen atlas ayri; cihaz testi yok.
- XML107, disk20.150, RAM267 (bu iki oyunla); diger aktif oyunlar ayri dogrulanacak.

RSBP01 HOME native source home_eng.pac: 4 English prompts,14 source-proven I4 labels,13 RFNT added glyphs; 86 other U8 and3 outer members byte-exact. 1 new FST919168B,70 total38172481B HATA0.
ROLP8P competition native SportsSelectus/OlympicMenuRecordus/TeamSelectus/resultNormalus: 20 new source-locale RGB5A3 labels,52678 changed pixels,89 total256462 pixels;153 FST9504474B HATA0,149 old payload unchanged.
107 XML20155 disk/267 RAM; device test pending.

RMAP01 title.stpl native CMPR text with original independent A icon, blank columns88-127 preserved. 100 changed blocks;5 icon labels339 blocks,145 FST7587825B HATA0.
RSBP01 strap source sc_strap_en.pac: 3 native CMPR safety and1 I4 loading texture,5070 blocks; header and untouched members exact;70 FST38165291B HATA0.
R9IP01 fifth native UI batch: 11 source-bound ASCII,56 physical;42 labels131 loose+131 archive,39 FST2492568B HATA0. Native font geometry separate.
107 XML20157 disk/267 RAM; no device test.

RS9P8P 11 more source-proven MMSEA CI8 labels/17343 indices; 202 total labels462072 pixels/indices,17 sparse ranges4011562B HATA0.
SEMP4Q 36 ordinary EN PAL hash-aligned French/German redactions,86 physical,2 native language banks,21 other payloads exact;23 FST8258856B HATA0.
R2TP41 13 unique native ordinary menu titles/23 TPL/46 physical 0/1 copies;265810 changed pixels,17 PAC pairs(+34 targets);54 FST53751560B HATA0,20 old payloads exact.
107 XML20191 disk/267 RAM (committed packages); device test pending.

SNCP8P new source-proven challenge badge ALL CLEAR -> Turkish; RGB5A3 original alpha6/7 and palette exact, 234 unique/944 physical labels,91 U8,8 ranges18700760B HATA0.
R2VP01 MENU02EEN four more source-locale native HUD labels/5768 changed pixels; 8 total physical7 unique,54 FST16073772B HATA0.
S72E01 GB1 VC manual: native English Shift-JIS HTML text was not a Japanese-only template. 10 pages/63 source-proven nodes Turkish numeric character references; exact tags/links and78 other members; added897954B,39 FST43 XML3445329B HATA0. Device browser/font runtime remains untested.
107 XML20192 disk/267 RAM.

SX4E01 38 ordinary source redactions87 uses,11 first-time TR22 uses; two native banks rebuilt, five FST exact,7 FST113783288B HATA0.
R69P36 source EN/FR/DE comparison 26 ordinary refinements28 physical,5 DAT and all remaining native data exact;11 FST3874880B HATA0.
RQNPWR exact EN/FR/DE source keys:58 refinements303 physical entries/23 PAK chunks;74 ranges156373197B HATA0.
RIAP52 source newline control bug:33 CSV rows (58 physical messages,103 original linebreaks) had doubled escape; game-local parser and validator now preserve full slash runs. 28 source-aligned ordinary UI entries60 physical.7 FST3659968B HATA0,24 glyphs.
S72E01 3 more U8 manuals, 226 new native text nodes (FC 11 pages63,GB2 12/84,N64 12/79), total4 manuals45 pages289 nodes,306 exact other members;42 FST46 XML5948343B HATA0. SNES LZH8 and device rendering separate.
107 XML20195 disk/267 RAM; device tests pending.

31.12.2026 global riivolution_dogrula --git: 107 XML / 20.193 disk /267 RAM /20.050 distinct native files, HATA 0. Exact XML range count supersedes estimated 20.195.

SKUP78 59 source-locale EN/FR/DE ordinary corrections63 physical; other2842 native uses and non-Lua members exact,9 FST17176177B HATA0.
RV9P78 76 text/700 physical and5 subtitles/10 physical source EN/DE/NL aligned;30 EN PAK,324 other members exact,92 fonts unchanged,65 parts6125120B HATA0.
RQJE7D 73 source-grounded ordinary redactions468 physical E/U;RCF1851 entries,source metadata/control/variant preserved;5 parts8099894B HATA0.
RT5P8P 35 source-aligned ordinary UI refinements438 physical in16 PAC entries; full 101 entry native regeneration,2 ranges32428032B HATA0.

S72E01 SNES LZH8 original Huffman tree encoding, independent direct-tree decoder and byte-exact raw roundtrip. Two native English manual archives (+205 text nodes,27 HTML pages); all6 manuals72 pages494 source-bound Turkish nodes,474 other members exact. 44 FST48 XML7640627B HATA0. ROM, audio/music/video unchanged; device layout/font not tested. Total committed disk20195 RAM267.

RC8E7D 57 ordinary source-grounded refinements116 physical;5 parts35331648B HATA0.
SV4E8P 45 EN/FR/DE ordinary refinements130 physical in7 resource members,56 other members exact;6 FST6747032B HATA0.
RSVP8P 8 native FCO gallery refinements7 ONZ,410 FST48823653B HATA0; original non-target metadata exact.
SIIP8P 35 ordinary achievement/party dialogue source-aligned EN/DE/FR;2 XTB changed,9963 other native members exact,2 parts10288704B HATA0.

RPGE5D 20 source-native ordinary UI redactions, EN/FR/DE/IT proof; 18 FST19 parts13164770B HATA0.
RFEP01 38 new source-bound Turkish redactions42 uses33 records/15 Mess;133 targets12599361B HATA0,118 other payloads exact.
S5TPAF 32 ordinary source-bound redactions45 physical in22 LOC,54 other FST exact;76 FST11555816B HATA0.
R3MP01 25 ordinary native source-aligned redactions69 physical,11 compact PAK,24 targets78429984B HATA0;13 other targets/world-catalog exact.

R3RP8P 61 ordinary source EN/FR redactions102 physical;15 STZ rebuilt,363 FST39461312B HATA0.
RENP8P 28 source-native UI redactions321 physical;3 ONE changed,23 FST16314540B HATA0.
SRXE52 12 source EN/FR/DE ordinary dialogue redactions30 physical,410 glyphs/41 fonts,5 FST10659396B HATA0.
SMNP01 17 natural 5-locale source corrections+1 original copyright trailing space restored;90 physical BMG,36 FST11273604B HATA0,41 native panes/66 animations exact.
RKMP5D 14 new source-proven native keyboard labels,4 menu redactions,649 native screen strings/382 unique,92 fonts unchanged;262 screen parts4195376B HATA0.

RQ8E08 33 source-locale UI redactions220 physical/24 native MENU.MIX members,17048450B MENU HATA0,other payloads exact.
SJDX41 23 new ordinary UI redactions161 physical,134 UI938 physical total;10 FST161606054B HATA0,original song titles/lyrics/credits/media untouched.
STKE08 8 physical7 unique ordinary SEQ native menu refinements;9 FPK18 parts7622560B HATA0,114 RAM guarded/DOL unchanged.
RBBP99 71 source-linked ordinary UI/dialogue redactions6 native DIG fragments;86 other fragments exact,92 parts220504064B HATA0,387 puzzle unresolved.
SDNP41 22 source-aligned ordinary UI redactions, all other languages/media exact;8 FST23345379B HATA0.

31.12.2026 global --git HATA 0: XML107, 20.197 disk,267 RAM,20.054 distinct native files; exact final range count.

SAJP52 20 safe source EN/FR/DE ordinary UI/save keys29 physical CSV,3 native text members,16 others exact;data_tail360448B HATA0.
RB4P08 9 source-bound ordinary DAS UI/save/disk warnings,3 fixed-length overlays,170 XML52 disk paths7936844B HATA0,167 other exact.
RD2X41 13 source-native ordinary menu/save/subtitle preference redactions15 physical MAGMA,24 parts35138407B HATA0;22 non-ABE unchanged. Selective RS2.bbf source only.

31.12.2026 kaynak dogrulamasi (devam):
RMLEH4 12 ordinary collection/system labels/22 physical;6 guarded sparse DOL parts/12 RAM fields;31 disk parts3473401B,153 RAM HATA0; ROM and media unchanged.
RZZP8P 27 ordinary UI/save/controller source-proven refinements,697/623 text,20 fonts/478 added glyphs;36 FST31234728B HATA0,35 other targets unchanged.
RCVP41 22 ordinary UI/profile distinct/30 physical;23 source EN XML,2755 physical/2085 unique TR,36 Turkish glyphs+470 originals,35 modified/539 other resources,8 FST1434948B HATA0.
RGSP8P HOME 16 EN/29 I4 labels/8 icons/26 RFNT;strap 4 split images/3 warnings/4 fields/4640 CMPR blocks verified;31 FST71927024B HATA0; no new edits.
R9IP01 raw P2DFont constructor source-confirmed 8x21x42 bigFont /1x21x36 bigFont /2x16x8 consFont; GID292/293 overlap active Japanese GID250/251 in 21x36; signed-byte text measurement function has live callers. No independently safe data-only six-glyph expansion. No edits; original atlas intact.

SB3P08 24 unique ordinary UI natural refinements/58 physical;12 ARC changed,1086 other payloads exact;1098 FST72491939B independent full HATA0 (HBM/strap/GFX).
SC7E52 15 source-verified benign system UI strings/45 physical,8 CSV;3 native FF changed,42 other payloads unchanged;45 FST423887305B independent strict HATA0.
RJAP52 13 source-verified benign system UI strings/26 physical,5 CSV;2 native FF changed,35 other payloads unchanged;37 FST361499178B independent strict HATA0.
RDSPAF 20 source-verified ordinary menu/settings/dialogue/32 physical,6 CSV;16 native AFS payloads changed,767 other +XML exact;783 targets70935746B independent full HATA0.
31.12.2026 00:55 TSİ global --git HATA0: 107 XML,20197 disk,267 RAM;20054 distinct native files. 49 partial titles re-audited,48 edited; status remains 58 complete/4 official TR/49 partial. Wii/Dolphin runtime pending.

31.12.2026 ikinci kapsam/kalite denetimi:
R2KP54 original EF BF BD source loss, stats.xml CP1252 and Spanish native spelling confirm 20 glyph repairs in 14 ordinary name rows;5 source punctuation irrecoverable,not guessed;3 FST5165508B HATA0.
SMNP01 517 TPL/283 unique audited,2 animated EN titles,21 letter positions/30 panes/27 changed,126 BRLAN targets all original;38 FST11315100B full HATA0.
RS9P8P MMSEA_GS 7 groups/23 sections/36 GVR,6 exact source counterparts43 labels56812 indices;245 total518884 indices;17 ranges5856810B HATA0.
R3RP8P 7 ordinary strings19 physical additional,8 STZ;363 FST39461376B HATA0;media untouched.
R2TP41 STAGE0 PLAYER OPTIONS source matches Lobby;one native label/2 copies12444 pixels;56 FST57795272B HATA0;54 previous payloads exact.
SUKP01 4 player labels20 physical,5 locale MSBT;18 intentional blank/metadata retained;109 FST7202396B HATA0.
SC8P01 16 new UI/measurement labels plus1 consistency,30 MSBT/6 locale;132 FST2314567B HATA0,6 fonts exact;93 remaining intentional.
S72E01 six original ROM formats found: FC embedded iNES mapper4,GB MBC1 256KiB+512KiB,SNES LZH8 decode 2x4MiB,N64 BE32MiB. No source-proven UI pointer/glyph mapping; no ROM/media edits.
RBWP01 502 source-only verified, no safe ordinary text;RQJE7D 503 distinct/2686 physical source-only exact names/credits/controls; both independent HATA0.
SNHE69 406 blank=402 credits+3 countdown+1 font tests;S7DP52 50 blank=49 credits+1 placeholder. Both independent HATA0.
SB4P01 165 generic token alerts explained by 164 wrapping/1 name;30641 native controls exact;SUPP01 82 generic alerts ruby/typography,2266 native physical controls exact;R7GPAF 225 alerts 273 source control sequences exact. All independent HATA0.
Shared quality scanner: known RNSE69 read-only master (5230 false missing) and SB3P08 non-EN MSG copies (7257 deliberate blanks) now distinguished;7 unit tests pass. Git checkout guard fixed 19 multiline source fields in 3 HOME CSVs and 2 UTF16 network CSV payloads;117 affected CSVs retested: literal_fields_changed=0, native_binary_changed=0, bad_filter=0. Three other RE4 worktree EOL-only diffs parsed identical, retained.

RDSPAF 230 unique generic flags/1832 physical, source native AFS and patch match; Japanese middle dot and source PAD tokens retained; 183 bracket warnings visible labels or names, not controls. No new edit.
R3MP01 source native ordered controls on9230 rows exact;106 generic bracket flags visible labels, large world catalog SHA exact and compact HATA0. No new edit.
31.12.2026 01:05 TSİ global --git after all latest commits HATA0:107 XML,20201 disk,267 RAM,20058 distinct native files.

SX4E01 220 source selection bullet flags and152 generic markup warnings native exact. 3 ordinary selection corrections/4 physical; script-only rebuilt,7 FST113783288B HATA0.
RVYP52 202 unique/395 physical/405 native control bytes source EN FastFile and patch exact; no U+FFFD, no write.
RB4P08 83 generic differences 81 line layout and2 native visible glyphs, no real control corruption;170 XML ranges/52 paths full HATA0.
RJ2E52 77 C0 rows/78 bytes exact,3190 CSV/6149 inline source;2 source-linked ordinary UI malformed labels4 physical,3 FF; strengthened native token guards and actual disc/external XML proof;18 FST27415403B HATA0.
Full repository CSV checkout check 1207 files: literal_fields_changed=0, native_binary_changed=0,bad_filter=0;3 known harmless RE4 parsed-identical EOL-only worktree differences. Generic quality scan 111 projects: missing candidates 710 (was13217), mojibake6 (was20;5 source losses+1 native font test), intentional other-language rows7257.

R69P36 40 US native raster copies identical source; five US TEXT banks 609 physical/522 changed,4 genuine US source variants,6 native FONT+36 Turkish glyphs. 1218 combined EN+US/1044 changed,12 fonts,82 raster/27564 tiles,16 FST5742784B HATA0. All prior raster and other 11 payloads exact; no media.
ROLP8P 15 new physical/14 distinct native TLS ordinary labels,48061 added pixels;104 total304523 pixels,4 new FST,157 total11006778B HATA0. Prior153 exact.
R2VP01 5 source-confirmed ordinary UI labels alpha-only,4899 added alpha pixels;13 labels/15 ROI,2 new sparse ranges,56 targets17646636B HATA0. Prior54,46 story subtitles and media exact.
RT5P8P 3 native common scene PTEX labels,2 PAC entries,103 total;prior101 and append prefix exact,2 ranges32591872B HATA0.
Shared quality scanner source-selection bullet U+30FB no longer counted as Japanese script: generic Japanese alerts454→89,8 regression tests passed. Reproducible audit-only S72E01 extracted temporary ROMs 39510359B removed after proof; original WBFS untouched.

RMAP01 128 named source US English STPL banks extracted selectively;105 whole banks exact,765 of839 physical raster payload+format+geometry exact across123 banks,74 source-different untouched;123 additional STPL4782839B. Prior145 exact,268 FST12370664B/1604 raster independent REGIONAL and full HATA0. Actual PAL US runtime route untested.
SNCP8P 8 new ordinary labels/176 physical copies,242 distinct/1120 physical native graphics,120 U8,29 additional UI U8;8 ranges26350040B independent HATA0,other6 binary parts exact.

RM2E69 3 LOCL size fields corrected (true source len-0x14),42 text GFN native 16B and2 icon12B verified;221 new/31 original Turkish glyphs,8415 source glyphs/1143 owner kerning exact;47 FST1330424B HATA0. Editable gfn_plan.json +19 indexed strip PNG,25 source SHA groups/113 unique new rasters,58760B;44/44 font byte-identical rebuild, no source atlas duplication.
RMAP01 62 additional true US source-different labels25 UI/37 credit roles,765 prior alias exact,5 more bank,273 FST12376969B HATA0;editable regional_text.csv native SHA/layout/render ROI/style. Persons/copyright preserved.
SIIP8P 49 new physical native CI8,99 total/20 U8/239044 indexes,166 relocated,2 parts14214720B HATA0. Repo-local source locale/ROI/palette reference,297 arrays/13 donor masks,export tool,small assets ~1.37MB.
RSVP8P 34 extra native GVR/48223 indices;94 labels and9 ONZ;414 FST50604069B full integrated HATA0. Repo-local source OCR/index 21675+1100 rows,5514836B exact,415 output SHA exact; producer/validator paths switched.
RENP8P local verified 7166 knight_index.csv rows1720KB,23 payload+XML SHA exact HATA0; production no ephemeral accepted OCR index.
RMCP01 multilingual source 1900 native BMG identities/9500 EN-FR-DE-IT-ES cells,exact raw control roundtrip,local standalone export/check and canonical TR unchanged.
SB4P01 2128 canonical rows exact,10004 original FR/DE/IT/ES/NL value cells,636 absent NL source left blank;1290 output hashes exact,HATA0.
SOUP01 7707 native keys/30828 FR-DE-IT-ES source values,745 native blank;local export/check,CANONICAL and output exact,HATA0.
Reproducibility baseline: 5 Python packages pinned,Python3.14.8 and22 local system font SHA256 fingerprints verified HATA0; no licensed system font files copied. `.gitattributes` raw varliklar reference CSV no normalization. User wants original language columns where present and usable editable graphic/font intermediate inputs, no large original game duplication.
RC8E7D read-only U locale proof 22 native banks/3163 physical,2978 source identical/185 variants;write review rejected, no changes/no retry.

RMAP01 839 editable target PNG (836 previous native source exact +3 source-generated exact),2285 source metadata,839 manifest ROI/SHA;841 files4992107B persistent,all273 output+XML previous SHA exact,HATA0;no original source PNG duplicates.
RMVE69 correct source ID and 8 real 12B GFN font tables:54 new native declared glyphs,12/12 each,1510 original entries/364 kerning/8 palette/trailer and original atlas exact.19 VIV localized payload SHA exact,13 24-bit length headers repaired;27 FST491454B HATA0. 16 small editable PNG/JSON23231B, local guard/producer/validator.
R69P36 own WBFS HOME three source SHA and standalone resolver;439856B source reconstructed selectively,16 FST+XML all SHA exact. RQJE7D own-source recipe, two locale CSVs differ from sibling and are never substituted;5 output parts SHA exact.
RZDP01 15622 native physical BMG/STR1 identities,62488 source FR/DE/IT/ES values;control lengths/CP1252/MID1 source exact,missing native blanks preserved. Canonical messages.csv and12 output files+XML SHA exact,HATA0.
Toolchain 5 packages,22 local system font SHA,Python3.14.8 environment HATA0. `araclar/requirements.txt`, `font_manifest.json`, `ortam_dogrula.py` and reproducibility policy; native varliklar CSV exact Git checkout.

SGHE41 source NLOC exact (771 physical/722 unique/714 translated), old producer erroneously deleted font outputs. Three native .res restored with28 new real declared glyphs/4132 base+1603 mip texels; source metadata, atlas outside, kerning exact. Waukegan/BOLD20/REG14 12/12, Impact18 10/12 (two missing), REG20 6/12 (six Latin1 missing); actual runtime font mapping unproven. Editable three LA PNG/JSON and independent validator;4 FST520790B HATA0. Status corrected from complete to partial.
RMCP01 six native IA4 editable glyph masks/source CMAP/metrics/ROI/SHA plan7153B,51 payload+XML+canonical source tables raw HEAD exact,HATA0.
RMLEH4 six own-disc source recipe/resolver/verifier;31 disk153 RAM targets+XML byte-exact independent HATA0.
R2VP01 15 editable native UI/mip PNG and7 IA4 glyph PNG plus manifest41812B;56+XML rebuild exact HATA0,story and song data untouched.
RBBP99 153 editable RGBA/CI8/I4 ROI PNG plus source palette/SHA manifest1105061B;92+XML exact HATA0,387 unresolved puzzles unchanged.
SMNP01 114 editable IA4 glyph masks across5 locales/10 BRFNT plan153916B;38+XML/canonical CSV raw exact HATA0.
RZTP01 3398 MID1 identities,5 native source locales16990 physical,NL absent explicit,shared source/target bytes and token/escape exact,local source SHA and export/check;10 FST unchanged HATA0.
31.12.2026 global --git verified 107 XML,20347 disk,267 RAM,20204 distinct native files HATA0. All107 patched projects have producer+independent validator. 57 complete,4 official TR,50 partial after SGHE41 verified gap.

SX3P01 5265 source MSBT identities,26285 FR/DE/IT/ES/JP reference cells;5255 shared source IDs and10 actual JP-only preserved separately,6 JP CRLF escaped losslessly. Native comparison exporter and full HATA0,9745 FST+XML and canonical hashes exact.
RMGP01 2464 native BCSV identities/14784 physical across6 actual PAL sources;JP absent,explicit; source raw text/controls exact,local export/check;7 output+XML+canonical hash exact HATA0.
R8PP01 actual Super Paper Mario 22 FST2658659B;2 native EU/US FONTbfn1 and12 editable I4 glyph PNG+MAP1/GLY1/WID1/source proof plan11436B;25 tracked patch/XML/CSV raw files exact,HATA0.
RZDP01 two Fonteu BFN×6 editable TR I4 24x24 masks+native source/ROI/metriks plan13207B;12 FST+XML+2 CSV SHA exact,8/8 tests,HATA0.
Read-only `araclar/uretim_envanteri.py` inventories tracked native assets/language comparison and tools;107 patched projects all producer+independent validator.

R92P01 2186 matched native MID1 ids/5 actual PAL locales,1150 real independent JP corpus;54 overlap uncertainty (not merged),CP1252 and UTF16BE native controls/state exact;separate editable comparison/source recipe and local export/check;15 FST+XML+canonical exact HATA0.
SOUP01 editable 2 native I4 RFNT×6 Turkish PNG+source CMAP/TGLP/CWDH/ROI plan18571B;8 FST+XML raw exact full HATA0,canonical/source comparison unchanged.
RSBP01 8508 physical source references:737 MSBIN,6843 extra ARC,924 runtime,4 HOME;33890 actual additional locale values,54 EN-only explicit missing. Verified native sidecar exact;70 FST+XML+5 canonical CSV (76 hash unchanged). Full HATA0.

STKE08 95 ordinary logical labels/155 physical native render targets byte-identical;97 editable RGBA/L PNG crops + source SHA/ROI/palette plan,HOME13 RFNT+SEQ3 IA4 glyph strips/plan. Existing18 parts+XML,114 RAM attributes exact;full HATA0, no source atlas/FPK/media duplication.
SUKP01 9 native RFNT font files54 editable mask PNG+CMAP/TGLP/CWDH/donor/ROI/SHA plan90519B;109 FST+XML+20 CSV before/after SHA exact,independent HATA0.
R7GPAF 1708 source Resident/SubResident identities×5 actual PAL locales,source offsets/raw control/terminator byte-exact,missing NL/JP explicit. Source-only music metadata unchanged;3 FST/XML/canonical SHA exact. Local comparison and exporter/check HATA0.

SUPP01 4390 native ASCII XMSG names/keys ×6 actual locales26340 physical;alias groups differ by locale, raw UTF16BE+control/ruby exact,JP no separate bank. Separate native comparison + source recipe/export/check;2 output+XML+canonical hash exact HATA0.
SB3P08 25533 physical foreign native segments in32 five-language groups;4275 reliable EN matches (same structural control trace/count/row/start),21258 independent source corpus no invented merge,all7257 unique foreign-only source rows included. Full1098 FST HATA0 and prior1160 hashes exact.
R92P01 six editable native I4 PGM masks30x38 and alias/Unicode/metrics/ROI source plan18262B;5 font output bytes exact,569 old glyphs/pixels/metrics preserved,15 FST/3121280B HATA0;canonical and multilingual corpus unchanged.

RDSPAF 1393 editable native masks PNG+manifest/recipes5762681B;22 battle/5 boot/658 menu/14 HOME labels and5 resident+13 HOME glyph masks,all saved-input default rebuild 783+XML SHA exact,full HATA0. No media/source cache.
R8JPWR 352 source native STR banks/11 real regional source variants,17195 native identity/189145 physical records,source UTF16LE/NUL/pointers/controls exact roundtrip;original regional values,TR_NTSC/TR_PAL separate;159 FST and previous CSV/XML hash exact. Source comparison CSV22587229B.
R8PP01 8538 US records,51218 additional UK/FR/DE/IT/ES/JP values,70 source TXT raw exact and ten JP final blanks absent explicit. Canonical22 FST/font editable plan SHA exact,HATA0.
RFEP01 10 native LZ10 font sources60 editable native I4 PGM+metrics/ROI/plan81335B;10 decompressed output fonts exact,full133 FST12599361B HATA0.
R9IP01 685 BMG and23224 BLO physical source records,8810 other-language same basename+unique native pane exact,364 uncertain/135 missing pane/43 missing file explicit. Source alias offset raw corpus,39 FST+XML/canonical exact HATA0;font geometry untouched.
RBWP01 502 actual source STR banks,9812 EN physical,58764 matched extra source cells+6 independent source corpus;58770 total,missing/empty/null/unaligned exact. 163 FST/canonical/XML SHA exact HATA0.
R2TP41 33 title RGBA masks +2 glyph strips for12 Turkish glyphs,37 assets383355B;66 physical titles,56 patch+XML exact HATA0.
ROLP8P 104 native TLS editable mask PNG,source palette/hash geometry plan845574B;22 TLS source rendering and157 FST+XML+manifest default saved masks byte-exact HATA0.
RZTP01 18 editable native I4 PGM glyph masks+source SHA/CMAP alias plan105892B;5 CARC outputs exact,10 FST/source comparison HATA0.


R69P36 Dirt 2: 12 native FONT editable PNG strips and glyph_plan 102126B,72 TR glyphs;16 FST/XML/canonical exact,10 native TEXT DAT exact,82 graphics unchanged,HATA0.
SC8P01 six RFNT/36 native I4 PGM masks plus source LZ/U8/RFNT SHA/CMAP/metrics. Six existing compressed output archives regenerated exact; source Japanese alias changes documented, all unused TR; 132 FST HATA0.
R22P01 107 actual source-locale CSVs (13 banks/9 source variants),7274 physical raw rows and2731 group occurrences; native group IDs, explicit missing/unaligned, exact BOM/CRLF/UTF8/control roundtrip; canonical and116 FST/XML exact,HATA0.
RZZP8P 2442 FR/IT/ES raw native key+ordinal records and753 unlabeled base rows retained. Unique source atlas glyph proof,346 full text records,614 controls only and1482 RAW_ONLY; no invented mapping or JP. Canonical/36 FST/XML exact,HATA0.
SNCP8P 242 native editable LA/RGBA masks including6 gradient labels,594644B;1120 physical occurrences/120 CPK archives,8 patch ranges+XML byte exact,26350040B HATA0.
R8JPWR 25 physical FNC/BTF font pairs/156 TR glyphs;23 unique cropped native PNG strips/194 layers+glyph_plan443096B; source and native metrics/lookup constraints,50/50 generated FNC/BTF exact,159 FST11472258B HATA0; canonical/source comparison unchanged.

RLGP64 nine actual TXT locales,1451 union numeric keys/11338 physical records/1273 source gaps byte-exact, duplicate IDs source-only; canonical and10 FST852594B unchanged HATA0. Git -text preserves six multi-line values.
RK5P01 140 GFMC real sources,10 locales/2071 native bank+u32 ID/20515 PG/18225 TX; JP EventDemo21 independent source IDs, Korean empty and missing explicit;15 FST261701B exact HATA0.
R7PP01 899 native 32-bit keys x10 source banks (8990 physical,7 localized/EN/2 metadata),31 authentic empty, markers and UTF16 offsets;12 source-derived editable RES native glyph PNG,2 fonts exact,3 FST2905660B HATA0,canonical unchanged.
R3MP01 compact74 physical FONT/TXTR pairs/624 TR glyphs,34 source hash pairs/312 native C4 editable PGM;24 FST exact HATA0. Large world PAKs unknown historical outputs not claimed; matching hash pairs use editable masks.
R22P01 54 existing RFNT outputs,2 unique RFNA source hashes/12 unique native I4 glyphs/324 physical;12,392B plan+3052B PNG. 116 payloads/CSV/XML exact HATA0.
SEMP4Q 7245 native common key+index x8 source values=57960; EN PAL/NTSC, JP 7187 true empty/58 nonempty,20 independent startup corpus across4 aliases. 23 FST and canonical SHA exact HATA0.
SFIP01 10 source MSBT x2425 unique LBL1=24250 physical records,16964 nonempty,JP/US FR/US ES genuinely empty,7 small legacy fixture files/18 rows source-only. 14 FST3716036B and canonical exact HATA0.

RLGP64 six native C8 editable glyph indexed PNGs/source palette/metrics plan23831B; existing font265760B byte-exact,10 FST852594B HATA0.
RMGP01 25 glifs,37 native PGM planes (I4 and IA4 independent),3 RFNT source pairs,Font.arc exact;7 FST4639828B and 6 source locale corpus HATA0.
RWLP01 10 native GFAC/60 BMG,5765 physical/4699 nonempty;3899 structural alignments/1866 unaligned independent native corpus,all 60 BMG byte roundtrip;4 FST HATA0.
RSPP01 Wii Sports five source local.carc/10 BMG 1333 native MID1/6665 physical,2533 native controls,81 locale overrides; all10 full BMG reconstructed exact;5 FST45449936B HATA0.
RHAP01 Wii Play five native CARC/714 MID1 source rows x5=3570,raw UTF16BE and markers exact; 5 RFNT/54 editable native glif/90 PGM planes,existing5 compressed outputs exact;10 FST11711680B HATA0.
RS9P8P 2069 EN rows/10486 additional native FONTSTLB source values/29 unaligned,135 native banks;24 HOME extra source values before audio prefix,17 ranges5856810B exact HATA0.
RGSP8P 499 native captions/745 editable line masks,1235892B;10567216B caption bank exact,31 FST HATA0.
R7XE69 six actual locale banks1402 keys/8412 source records+2804 auxiliary Labels/Largest;111 foreign-only,1462 raw markers;8 native text chunks exact,3 FST4988441B HATA0.
RODP01 150 native MSG source files/26 topics/7627 control labels, UTF8/CP932 original roundtrip, malformed native tag retained;151 FST HATA0 exact.
SJOP41 11 numeric native LOC8 language identities3795 keys/41745 physical records,whole native LOC8 exact;6 editable native I4 PGM masks,prior font exact;2 FST HATA0. Separate correction of inherited block count mismatch pending.

SJOP41 repaired prior RFNT declared block count6 (single byte 0x0F 05→06). All other yama/CSV exact; native font andsource 41745 LOC8/2 FST HATA0.
R2VP01 repaired RFNT count6→7 and cyclic terminal CMAP link to zero (exact4 bytes). Source original header and metric/CMAP/atlas reconstructed exact with 7 native PNGs; 56 FST HATA0. Shared independent araclar/rfnt_yapi_dogrula.py verifies direct62 RFNT fonts, all acyclic FINF/CMAP chains reach every block, RFNT HATA0. Nested archives separate.
SNHE69 1273 native XGSL keys/7 true locales=8911 physical locale cells+1273 keys,1045 raw marker occurrences; both native XLC full byte-exact,7 FST1233638B HATA0.
R49P01 6 source Yaz0 RARC/18 members,269 native BCSV numeric/ASCII IDs x6=1614 records,NL source genuine byte alias EN,JP missing; full BMG exact,12 FST10191720B HATA0.
RZJP69 6 original GEOM tables x7196=43176 values (28784 JP/FR/DE/IT extra; EN copies separate); raw UTF16/hash/tag/ordinal, GEOM/font/index/FST/XML source proof HATA0. Existing full prior HATA0 not re-run; giant Filelist original not present, no media extracted.
RT5P8P 49959 aligned +336 independent source-only physical records;6535 unique text,4 actual source order language slots,5001 proven legacy ALT matches,1787 blanks/0 mismatch, unverified slot explicitly separate. 14.16MB source corpus,103 PAC HATA0.
RM4P41 16 real source file dictionaries/2727 physical/2717 native ID/10 literal unaligned,490 family+ID keys across6 folder variants; all originals exact,17 FST115572B HATA0.
RFPP01 Wii Fit Plus (not Pikmin) 6089 exact MID1 IDs x5=30445 physical,5 actual source BMG roundtrip;10 FST15855640B HATA0.
SE3P41 and S2UP41 real 11 named LOC8 languages+DEV_REFERENCE per game;5493/7762 native IDs,65916/93144 physical records. All native LOC8 reconstructed byte exact; whole existing patch source checks HATA0; no music/audio/media payloads touched.
RTAE41 source CCD five true locales x1375;5500 additional values, separate 11631 physical INI lines/10420 assignments; source archive HATA0. Pre-existing dual Tango font checker missing ASCII angle/bracket/pipe glyphs, currently under renderer/marker investigation; no changed yama.

RTZP08 7 real native TRES locale files/4617 enum IDs/32319 physical source records; exact MessageId.H native enum ordinal and UTF8/CP932 controls/metadata,2 FST unchanged HATA0.
R49P01 18 physical RFNT/169 physical TR glyphs,12 unique source fonts/122 unique glyphs/232 native I4+IA4 PGM planes; six compressed clone archives exactly regenerated, native blocks and acyclic complete CMAP chains validated,12 FST HATA0.
R6OP78 Cars Race-O-Rama 15 actual native C.arc LOC keys,60 small BIN source members,2591 native source rows x4 genuine locales=10364 aligned,17 authentic empty,all canonical EN/EkEN exact,existing E.arc319547488B HATA0. No full original archive copied.
R2KP54 six native language banks2353 keys=14118 physical plus3214 independent XML records in separate namespaces; 7545+1404 markers, exact source files reconstructed. ChineseNames auxiliary source-only unverified locally; existing3 FST HATA0.
RVVP78 nine actual native locales514 keys incl EXTRA=4626 physical,shared tail4144B exact,18 FST8732358B HATA0.
S7DP52 two XGSL banks535 native keys x8 languages=4280 cells; Arabic/Russian native source real (explicit missing rows),five original source-only EULA files exact,13 FST2468590B HATA0.
RFPP01 five nested RFNT/53 new glyphs/89 PGM planes, all 5 original compressed clones unchanged, native strict count/CMAP complete acyclic,10 FST15855640B HATA0.
RSFP99 Muramasa 40 source FCMP/NMSB banks23520 physical records;7 Western locale bank+ordinal and independent JP2783/staffroll500,24386 native markers, all40 NMSB byte-exact,34 FST HATA0.
RDKE01 one verified EN source bank,70 BIN/453 physical/338 unique,13 debug records explicit; source whole native bytes exact.6 GX I4 editable PGM glif masks,449 other glyphs exact,defaultfont110560B byte-exact,71 FST170588B HATA0.
S5EP41 12 original LOC8 banks (11 named languages+separate DEV_REFERENCE),6766 native keys/81192 physical records,all source LOC8 exact,1 FST HATA0; no media modified.
31.12.2026 global after font repairs: 107 XML/20347 disk/267 RAM/20204 distinct native files HATA0; direct62 RFNT structure HATA0.

SOME01 Rhythm Heaven Fever USA only genuine main EN 5 BMG/1817 native MID1/697 escapes; 167 actual HOME SDK multilingual auxiliary fields separate, no unsupported main languages. Full4 XML HATA0.
SJTP41 7 original LyN source variants3227 keys/22589 physical +276 auxiliary separate; original native 28B record/meta/UTF16LE full roundtrip,6 XML HATA0.
SJDX41 9 native LyN map entries (7 genuine main variants +2 auxiliary),3157 native tags/22375 physical incl 276 auxiliary,9484 markers; f7/f8 actual source, native map exact. Font/UI/HOME scoped HATA0,10 targets161606054B unchanged, full original source archive not re-read.
R2VP01 story graphics 291 unique edited native LA PNG masks/294 physical translations,308 SPRX frames/46 true story atlases; default masks reproduce all46 previous ranges exact,56 FST HATA0; no SONG/audio/video data edited.
RZAPTV 33 actual source XML/6 genuine locales incl official TR,221 keys/1326 physical,3 missing messages.xml explicit/full source raw XML line byte reconstruction. 6 keyboard I4 editable PGM,24 RFNT blocks/21 complete acyclic CMAP chain,7361 source maps; 28 FST HATA0.
SDNP41 215 native IDs/2150 physical fields, real UI-linguistic C1 EN/C2 FR/C3 ES/C4 IT/C5 DE, C6/C8 unlabelled EN variants, C7/C9 unassigned space; native TextPackages exact,8 FST HATA0.
SJZP41 10 real DBLE files/1433 native key groups/10704 physical source text,14 source variant positions; no lyric/media,9 FST HATA0.
S72E01 VC system ST10 10 true N64 native locales and two per GB game,47 native identities/374 physical; source Shift-JIS/UTF8, raw offsets and alias records exact. 48 XML7640627B full HATA0. No ROM text completeness claim.
RSBP01 5 native main fonts+HOME,43 native I4 editable PGM masks; original outside cell exact, complete CMAP links acyclic, font and HOME output exact,70 XML HATA0 and source archive HATA0.
RJ2E52 24 EN+24 FR real FST FF source,12298 native aligned physical+1124 source-only,80 HOME separate, DE/IT/ES dirs empty.18 XML HATA0 exact.
SMOY41 restricted ordinary UI source archive382 keys/1910 physical,1528 historical untouched member-derived FR/DE/IT/ES and382 canonical EN only; 2278 excluded protected mixed entries. Current selected members byte-exact DIL HATA0, independent original raw/full validator unavailable; historical source evidence explicitly separate.
S2EP41 ordinary UI619 native keys x9=5571 physical,36 prior decoded native members,32 original-unchanged against current selected members and4 prior decoded source; no song/lyrics/media rows copied. Scoped DIL HATA0, full original BF missing, unchanged4 yama/XML exact.
RTAE41 marker checker correction: verified native original DOL pipe→LF at 0x800d23ac..23c8. Original < > [ ] missing all 4 source OFF maps; per-row identical native marker signatures, visibility unresolved explicitly, no invented font support. 14 native indexed mask PNG (6 glyphs+dotted i each two fonts),33272B, source donor/metrics/native palette and aliases, both output fonts byte exact. 12 tests PASS and static HATA0; current yama/canonical unchanged.
RM2E69 3 genuine eng_us LOCL banks3207 raw physical rows/2692 unique, native alias/gaps/header/UTF16LE source exact,47 FST HATA0 unchanged.

RMVE69 source gap closed: original actual FST includes seven little-endian LOCH/LOCI/LOCL SaveGame/sg_misc/story LOC. Native 229 records,122 source-grounded Turkish (48 save,2 misc,72 story),90 original blank timing slots,17 preserved title/technical/source exact. ID, alias, UTF16LE, per-record markers/newline/padding/alignment and font coverage independently verified. Prior 27 payload exact, XML34 real FST508402B HATA0; audio/music/video unchanged, device test pending.
PGM input SHA checkout proof: 1023 tracked P2 native glif channel files,941 old index differences only CRLF normalization,82 raw exact. Rule **/varliklar/**/*.pgm -text; game-scoped renormalize preserves verified actual working byte hashes; all1023 index raw hashes equal working files. No pixel changes.

SAJP52 70 native text members/4553 physical actual EN/FR/GER/IT/SP,977 family+key+branch groups,32 independent source-only platform/credits,4 ambiguous duplicate FR, native raw and all 70 source member byte exact;19 ARCH changes/6068 untouched HATA0.
RSWE08 8 original LCL source files x1696 native keys,6 real locale banks +2 empty true placeholders;9036 aligned fields/4532 source-only,80 HOME separate;6 FST HATA0.
S72E01 8 main RFNT/48 glifs plus HOME dedup4 glifs/8 physical,52 unique editable cells/82 native I4/IA4 planes; all existing compressed font/HOME outputs byte-exact;48 XML7640627B HATA0.
RMVE69 19 original VIV XML/1499 physical English records,1409 unique lexical values and6 authentic missing blank canonical occurrences;19 VIV complete byte roundtrip, no other actual language in these VIV. New 7 LOC and all34 FST remain exact HATA0.
SERP4Q official TR plus21 real source locale/variant banks,7700 native DICT keys/169400 physical values, Korean zero nonempty,Arabic4110 real nonempty;2 auxiliary DICT14950 fields independently preserved,24 DICT original bytes exact,4 official TR FST1237686B HATA0.
RVYP52 268 verified ordinary EN/FR native keys,535 physical/1 missing;8 selected actual source FST with scoped source proof HATA0, full previous 20 FF validator not re-run; prior canonical/yama hash exact.
RB4P08 101 ordinary EN rows/601 source physical native six slots,65 nonaligned,100 slot0 raw-only,25 Ada rows structural source SHA only. Scoped source HATA0; earlier yama/canonical exact.
SGHE41 five real NLOC languages x771 native hash rows,3084 other values+ID bank771 (not language),all6 native source exact;4 FST520790B HATA0. Missing 8 Turkish glyphs still explicit, deeper native multipage source proof pending.
R2TP41 native COMMON sprinter CSV1202 rows x9 actual fields,10818 physical locale values already preserved in canonical,source-only offset/index/duplicate ON000 proof,56 FST57795272B HATA0.
RQ8E08 2874 actual UTF16 source banks/63898 physical fields,8 dirs incl verified variants,167 HOME source fields,uncertain/missing and auxiliary separate,all native source exact; existing full HATA0.
SX4E01 BDAT source18 actual archives/6 real languages,49409 EN native table+row+column identities,286 JP differing shape fields standalone; all original encrypted native BDAT encode roundtrip exact. Six native script source PKB pools/480530 physical records,183174 opaque nonUTF8 preserved as raw hex,exact ROL2 native offsets/padding and table shape proof; uncertain block/entry/sig matches source-only. Existing canonical and 7 patch targets untouched.
STKE08 native source audit 425 SEQ slots,45 newly uncovered ordinary text;41 new safe TR,3 page counter and 1 constrained OCEANIA source exact.198 SEQ translated,13 FPK/26 ranges7715648B HATA0;18 old payloads/114 RAM/font/320 native gfx unchanged. No media modified.

SX4E01 graphical working inputs now complete for already translated ROI scope:1040 CMPR tutorial +95 native menu I4/IA4/IA8/CI8 =1135 PNG, verified all247 unique/369 physical tutorial textures and141 physical menu labels; complete menu.pkb83384320B SHA f51c19b350086cca9397ed209b05da94e6eb2bbd163b2276309217f4cfa11f94 byte-exact,full7 FST113783288B HATA0. Original art/ROM/media no copy.
RPGE5D 15 original LOC tables/758 physical native keys x9 source fields=6822, FR/DE/IT/ES and native unlabelled English variants,8 undecoded raw-only, full18 FST/19 parts13164770B HATA0. Four FDF fonts24 true new glyph crops native I8/RGB5A3 PNG and native source 36B metric/alias records; all19 current patch payloads byte exact,3 tests HATA0.
SAVX5G 1284 Lua source records (321 ordinary keys×4) &3262 native SumoTool ordinary UI across7 locales; ambiguity/missing outs separated, only ordinary UI. 408 existing bitmap glyphs archived with 19 editable RGBA input sheets+19 native-decoded proof; normal producer consumes,20 output DAT byte-exact; native metrics/outside ROI preserved. Full prior dogrula HATA0.
RNSE69 three editable RGBA font strips/15 new pixel ROIs/21 native records,5 debug mips native proof and all8 sparse outputs1255284B exact HATA0.
RNPE69 four native I4 editable masks for21 glyphs,source bundle/metrics/footer/ROI proof; all4 sparse outputs3614952B exact HATA0.
SF8P01 six native FONTv5/TXTR pairs42 editable PGM masks,738 physical font/texture references verified against existing source/output manifest. All75 PAK/2628 sparse parts8761954B SHA/XML exact;143 main parts regenerated exact. 72 world PAK cleaned earlier, current full-source rerun not claimed, historical full HATA0.
SCYY4Q official Turkish with19 native actual locale dictionaries for each RVL/Win32Wii (2766/7352 keys,52554+139688=192242 physical source values), 2 independent StringIDs10118 auxiliary fields,40 original DICT members byte-exact. No patch required or created.
SD5PTV/SD6PTV/SD7PTV: same six real global UTF16LE language files independently from each disc,317 IDs/1902 records per disc, official TR FLAG_TU. SD6 15 exercise banks75 files300 physical; SD7 122 exercise banks732 files3036 physical. Total9042 source records, all original bytes roundtrip, all DIL HATA0. No patch required.
SC7E52 scoped native ordinary UI proof:8 original UI/common FF 164 ordinary keys/492 physical incl35 unresolved native value pointers, 457 inline EN canonical exact; actual FST USA EN only,5 genuine multilingual HOME SDK CSV167 fields auxiliary separate. No large gameplay original/media extracted; historical full validator not freshly re-run; prior98 canonical/yama/XML exact.
SGHE41 native font page proof stored: 5 source fonts/8 actual pages/13 DOL slices source hashes, PageCount/slot ID/multipage geometry/hash/loader evidence. Opaque header+0x34 and outer+0x0c semantics not fully proven;8 missing glyphs remain, no speculative page. Scoped source and existing native HATA0.
31.12.2026 global after two expansions: 107 XML/20362 disk/267 RAM/20219 distinct native files HATA0;62 direct RFNT structure HATA0.

SNCP8P 32 real native XTB groups×6 locale=22212 aligned logical,193 logical/382 physical banks,54512 actual source rows,560 HOME auxiliary values. Genuine English _x 170 native IDs×28 physical copies=4760 prior untranslated source records, 164 canonical TR identities and two Colour variants; now translated with source key/order/control/empty/semantic style exact. 651 distinct/13052 physical/10092 differing source,87 text U8/120 graphics/1120 labels.8 ranges26573272B, old append prefix26136576B exact and six prior in-place outputs exact;223232B appended. Full HATA0. No protected other source/media changed.
RJAP52 true EN/FR FST; 214 ordinary key identities/423 physical/5 missing,167 genuine HOME SDK physical values separately; scoped DIL HATA0; original full gameplay validator not freshly re-run. Prior patch exact.

SC2E8P 124 actual GFX /750 source-proven native CMPR editable PNG alpha ROIs,1074209B assets,58 source native prefixes all original SHA,existing GFX+atlas byte-exact after saved-input generator; all291 archives/522 sparse parts265950416B and XML HATA0. Historical full stream source HATA0 distinguished from current exact native prefixes/sparse proof; no 2.3GB stream reconstruction.
RWLP01 18 unique editable native I8/IA8 glyph cells/24 physical,3 PNG strips/4 physical fonts,1932 old glyphs/metrics/palette exact,default mask producer,3 GFAC archives byte-exact,4 FST HATA0.
RMAP01 native locale FST 8 real regional directories,2631 STPL source entries/1678 proven actual texture source records/16 visual lexical labels and167 HOME fields; direct standard text elsewhere unverified. Existing273 FST HATA0.
R2VP01 native six JP/EN/FR/ES/IT/DE banks,388 slots×6=2328 physical;2159 NUL8,12 native UTF16BE,157 BSS source pointer metadata. Existing two EN UTF16 title/slogan refs incorrectly redirected, restored original pointers 0x802ece04/0x802ece20 and true NUL8 pool boundary0x2e8f04. Actual1494 byte DOL diff/zero exterior,232 NUL8 pointer refs and2 source-native wide refs,other five language banks and55 other yama exact,full HATA0 and5 regression tests.
RBWP01 7 actual native fonts42 source-proven editable PNG (6 I8/6 IA4/6 RGBA8/24 P8),122538B asset plan; full164 payload/XML byte-exact regeneration, native original metrics/map/source atlas exact, HATA0.
Native JSON plans checkout proof: 68 tracked source/working JSON files,62 only CRLF differences,6 exact; explicit global -text and game-scoped renormalize,all68 raw index SHA exact; no content or native payload changed.


### 31.12.2026: düzenlenebilir native font ve grafik girdileri (devam)

- SX3P01: ALIG 6 gerçek I4 maske; RZJP69: 6 IA8 maske; S7DP52: 30 native glif, 5 şerit; RK5P01: 12 RFNT I4 maske; R7GPAF: 7 RFNA IA4 maske. Önceki native çıktı birebir.
- SB4P01: 6 düzenlenebilir I4 hücre, 36 fiziksel kopya; RODP01: 9 I4 PGM; SNHE69: 3 native C4 şerit, 18 glif; R7XE69: 18 native I4 PNG, 3 font. Native kaynak, adres, metrik, palet/ROI ve önceki çıktı SHA kanıtları arşivlendi.
- SUPP01: 6 native PGM, 8 sonlanan CMAP, tüm hedef dışı nibble ve metrikler birebir; RV9P78: 8 RGBA PNG şerit, 48 tekil/552 fiziksel ek glif, 92 font. Varsayılan üreticiler kayıtlı maskeleri kullanıyor.
- RZZP8P: 20 CI4 şerit, 478 glif; 24 IDD etiketi ve 16 tekil CMPR metin ROI'si, değişiklik dışında kaynak native piksel korunuyor. S5TPAF: 25 native PNG (GAM, Warning, HOME ve RFNT), 76 FST birebir. 
- Bu arşivler orijinal büyük disk/GRF/PAK kopyalarını değil, düzenlenebilir çeviri girdilerini, native metrikleri ve yeniden üretimi kapsar. Önceki yama çıktıları değiştirilmedi; bağımsız HATA 0. Cihaz/Dolphin testi ayrı.

### 31.12.2026: gerçek düzenlenebilir native girdiler (ikinci seri)

- RM4P41: 6 CP1252 native hücre, 926 değişen piksel; R2KP54: 6 I4 PGM, 12 fiziksel Unicode/CP1252 hücre; RTZP08: 4 UNBlew I4 glif ve 253 özgün eşleme birebir.
- SC7E52 ve RJAP52: ayrı oyun diski kaynakları doğrulandı; her birinde 32 fiziksel I4/I8 etiket, 4 ayrı RFNT glifi (8 fiziksel) ve 8 HOME dosyası birebir. RCVP41: 29 I4 etiket+4 glif; RIAP52 ve RSVP8P: her biri 14 I4 etiket+4 glif. Kodlar oyun-yerel; kaynak farklı olsa bile piksel kanıtı ayrı.
- RQJE7D: 28 native PNG (12 yeni Pure3D glif, legal/strap text-only ROI, HOME), 5 yama parçası 8.099.894 B birebir. RQ8E08: 42 RGBA8 glif, 18 tekil HOME etiketi ve 4 RFNT; 3 GFXPAK ROI, 95.526 değişen native piksel; tüm MENU/HOME/GFX çıktıları birebir.
- SAJP52: 43 gerçek düzenlenebilir girdi, 19 ARC üyesi/360.448 B tail birebir. SRXE52: 410 glif yerleşimi/159 gerçek düzenlenebilir çizgi/quadratic şekil, 22 HOME ve strap PNG, 112 native yazı kaydı için kaynak/layout metadata; 5 payload/XML/2 manifest birebir.
- Kaynak envanteri: gerçek ana metin tablosu, ayrı HOME yardımcı dil arşivi ve görsel dil tanığını birbirinden ayırır; olmayan dilleri uydurmaz. Doğrulanmış mevcut font ve grafik çıktıları korunmuştur.

### 31.12.2026: native çalışma girdileri (üçüncü seri)

- RQNPWR: 25 tekil CI8/RFNT glif, 21 HOME/clubhouse gerçek metin maskesi; 56 font, 2 sıkıştırılmış PAK ve 74 aralık birebir. RSFP99: 3 CI4 şerit,18 gerçek glif ve 6 FTX çıktısı birebir. SFIP01: 12 TGA alfa hücresi ve BMP metric çerçevesi, 4 font dosyası birebir.
- SOME01: üç layout RFNT içinde 30 gerçek intensity/alpha glif PNG. RVVP78: 7 atlas/84 gerçek 16-bit native kelime PNG; 18 FST HATA0. R6OP78: 6 tekil CI8 palette indeks hücresi; eşit kaynaklı 2 GCT/6 CEL çıktı kanıtları ayrı, E.arc 319.547.488 B mevcut.
- RKMP5D: 183 gerçek CI8/HOME/native ROI PNG, 102 fiziksel font/28 kaynak çiftinde 204 metric değişikliğinin kanıtı. 137 çıktı ve XML birebir.
- RS9P8P: 288 gerçek PNG, 395 font glifi/245 metin ROI ve 17 CVM payload, mevcut XML birebir. SV4E8P: 172 gerçek PNG/PGM, 30 SFO ve 100 HOME+MotionPlus RFNT glifi, native RGB5A3 ve CMPR; 6 payload/63 manifest birebir.

### 31.12.2026: native çalışma girdileri ve gerçek glif düzeltmesi (dördüncü seri)

- R3RP8P: 844 fiziksel PTEX/23.670 glif kaydı, 562 tekil düzenlenebilir sayfa; HOME ve strap gerçek maskeleri. 222 STZ'nin native font çıktıları ve tam 359 STZ denetimi HATA0.
- SB3P08: 629 gerçek native PNG, 302 doku/618 ROI/1242 fiziksel üye, 1098 yama payload ve XML birebir. RSWE08: 53 küçük PNG; 26 oyun glifi, 13 HOME RFNT ve 14 HOME etiketi, 6 payload birebir.
- R9IP01: ortak launcher 6 native glif PNG/5 fiziksel font birebir; ana oyun P2DFont geometrisi ayrı ve çözümsüz. S2EP41/SMOY41: her biri 3 özgün BRFNT/18 gerçek I4 maskesi, yeniden kullanılan eski kodlar açıkça kayıtlı, 3 font birebir.
- RC8E7D: 84 PNG ve 20 gerçek DXT1 ROI blok girdisi, 5 payload/XML birebir. RT5P8P: 5750 gerçek glyph kaydı, 2581 tekil RGBA maske, 3595 kaynak donor kanıtı; 2628 ayrı düzenlenebilir maskede HOME/scene/Warning dahil, 103 manifest/index/tail birebir. 2454 önceki Arial fallback glif yerleşimi dürüstçe ayrı kayıtlı. RSPP01: 54 native I4/IA4 glif, 5 font x5 yerel kopya, tam 5 FST HATA0.
- SEMP4Q: 10 eski DefineFont3 kodu aslında eksik-glif kutusuna işaret ediyordu. İki Highlander yüzünün gerçek G/g/I/S/s taban çizgileri, kaynak Ï dot / U+00B8 cedilla ve yeni açıkça belirtilmiş aynı font ölçekli quadratic breve ile 10 gerçek glif oluşturuldu. Hem font_en.gfx hem gfxfontlib.gfx'de 20 fiziksel kayıt, ı özgün gerçek glifi bozulmadı. 22 eski diğer payload birebir; yeni 24 FST/8.403.681 B. Vektör şekilleri, native metric+kerning ve görsel önizleme `varliklar/font_repair`; tam bağımsız HATA0. Cihaz testi yapılmadı.
- Küresel statik denetim: 107 XML / 20.363 disk / 267 RAM / 20.220 farklı gerçek native dosya HATA0, doğrudan RFNT 62/62 HATA0. Arşiv içi fontlar ayrı oyun doğrulayıcılarında denetlenir.

### 31.12.2026: native kaynak arşivleri ve ikinci gerçek glif onarımı

- RVYP52: 42 tekil I4 maske/84 fiziksel font kaydı, iki mevcut FF birebir; üreticiden toplu klasör silme kaldırıldı, 20 beklenen hedef ön denetimi ve atomik yazım/rollback eklendi. Tam eski oyun üretimi 18 özgün FF eksik olduğundan çalıştırılmadı; 20 mevcut FF ve XML birebir korundu.
- RD2X41: 97 gerçek PNG, 12 MAGMA ve 51 MotionPlus glifi, HOME/strap. SKUP78: 116 gerçek düzenlenebilir maske ve vektör, 9 yama birebir. SJZP41: 5 gerçek DefineFont3 JSON çizgi/eğri ve SVG görünüm, SwfFont.arc exact; 224 özgün glif/1418 kerning korunmuş.
- RENP8P: 34 native oyun font sayfası, 2132 glif, HOME/strap/MMENU; 17 ONE birebir. RB4P08: 116 PNG/1 CMPR ROI, 12 font/150 fiziksel grafik etiketi; 170 çıktı birebir. SJDX41: 56 maskeli native girdiler (LyN, RFNT, HOME, strap), 10 FST birebir. SJTP41: 48 gerçek native maskeler, 6 FST birebir.
- SE3P41/S5EP41/S2UP41: değiştirilmemiş doğal Türkçe TFN fontlarda 700/765/765 gerçek 44 B kaynak kaydı; iki font/game, kaynak IPK/üyelerin SHA, metrik tablo offset/ham bytes ve native header/tail exact. Yeni yapay font veya texture yok. SERP4Q resmi kaynak Nazhdak fontu: 189 native glyph kayıt/metric ve 12 seçilmiş gerçek Türkçe outline, iki resmi PAK yama kopyası byte-exact.
- SDNP41: 18 gerçek source donor DefineFont3 vektörü + 82 native label layout/metadata, 29 gerçek HOME/strap PNG; 8 FST birebir. RMLEH4: 67 gerçek PNG (42 C8 game font glifi, 6 strap ROI, 4 HOME RFNT,15 benzersiz HOME etiket), POD sparse/HOME birebir. RGSP8P: mevcut 499 altyazı maskesine ek 870 gerçek düzenlenebilir PNG/5 native CMPR block sidecar; 949 native grafik etiketi/26 fiziksel RFNT, 31 payload/XML birebir. R3MP01: 23 tekil HOME I4 maskesi/24 üye x4, bir gerçek CMPR title ROI/iki TXTR birebir; eski 313 font varlık dosyası korunmuş.
- RJ2E52: iki FNT atlas ailesinde ve oyun içi fontta noktalı İ gerçek kaynak i noktasından yanlış ayrılamamıştı. 3 atlas hücresine kaynak I gövde ve özgün i noktası (aralarında sıfır satır), yalnız 232 alfa pikseli değişti. 18 FST/27.415.403 B, diğer 15 payload/XML birebir, gerçek CP1254 C4 yolunda 599 fiziksel İ kullanımı; vektör fallback ve Unicode alias belirsiz olduğu için değiştirilmedi. Eski 18 maske arşivi aynen korundu; yeni source/target PNG, native proof ayrı. Tam bağımsız HATA0.

### 31.12.2026: ikincil native grafik/font arşivi denetimi

- RBWP01: 27 ek HOME ve strap PNG (önceki 42 native font glifi korunmuş); R8JPWR: 35 tekil HOME/strap/warning maske,57 fiziksel,159 payload birebir; RBBP99: 8 ek HOME glif/strap PNG ve 4 native ROI block, 92 payload/XML exact; çözümsüz bulmaca verileri dokunulmadı. RPGE5D: 29 gerçek HOME/strap PNG, 19 parça birebir.
- R69P36: 65 maskeli native kaynak (82 fiziksel PTEX,2 licence,4 strap,HOME),16 FST/XML birebir. RFEP01: 110 gerçek native lexical grafik/73 tekil mask,14 HOME/13 RFNT, 135 output exact. RMAP01: 136 ek native mask incl 62 regional label ve HOME/RFNT/strap/caution/controller, 273 FST byte exact. RSBP01: 18 ek HOME/TEX0 native masks,70 FST exact; SIIP8P: 9 gerçek oyun/HOME RFNT ve14 I4 etiket, 2 sparse CPK parçaları birebir.
- SX4E01: 69 ek gerçek RFNA/HOME kaynak maskesi, 7 FST113.783.288 B exact. RV9P78: 26 HOME/strap native mask, 65 sparse targets unchanged. S72E01: 19 PNG +3 compressed native ROI, 48 output exact; R2TP41:31 ek HOME/strap mask, 56 FST HATA0. RCVP41:10 native CMPR text ROI mask+10 block sidecar, 8 output exact. RIAP52:4 pre-CMPR text-only ROI, 7559 değişen native block, 704.512 B sparse exact. RZZP8P:27 HOME mask, üretici ilgisiz dosyayı silmez, 36 payload exact. SMNP01:30 HOME/strap native PNG, 38 FST/XML exact.

### 31.12.2026: ek kaynak dil, grafik ve font girdileri

- ROLP8P: 76 tekil maskede 58 I2LSB glif girdisi/632 fiziksel glif ve HOME/strap; 157 çıktı, 11.006.778 B birebir.
- RGSP8P: 6 gerçek yerelleştirme bankası, 3.012 native caption kayıt metadata'sı (EN/DE/ES/FR/IT/JP), 2.448 tekil IA4 düzenlenebilir kaynak alfa PNG. 2.474 fiziksel güvenli beyaz metin ROI'si. Karma simge/renkli metin ve EN karşılığı kanıtlanamayan 18 JP kaydı metadata-only. OCR veya yapay metin yok; native kaynak roundtrip HATA0; özgün yama değişmedi.
- RJAP52: 18 tekil I4 glif/72 fiziksel glyph ve 4 native RGB safety ROI/8 fiziksel, iki FF ve dört IWI birebir. SC7E52: 6 gerçek I8 glif/108 fiziksel mapping, 4 IWI safety ROI/8 fiziksel, 3 FF ve 4 IWI birebir. Orijinal diğer içeriğe dokunulmadı. RQNPWR: 8 tekil RGBA maske/20 fiziksel ROI, 5 PAK, 21.582 gerçek değişmiş CMPR blok; fiziksel kaynak/mip kanıtı, tam bağımsız HATA0.
- RSVP8P: 75 palet indeksli PNG/94 CI4/CI8 fiziksel grafik ROI, 402 tekil I4 alfa glif/19.151 fiziksel FCO yerleşimi (409 boşluk), 419 native FTE sayfası ve 8 önceki çekirdek font atlası. Gerçek glyph UV/ID/metrik ve source SHA, mevcut 414 FST+XML birebir; bağımsız HATA0.
- RCVP41: 3 Magma fontunda 36 TR eşleme, 45 gerçek dedup donor/target alfa PNG, DXT3 kaynak/metric/UV, 8 mevcut payload ve XML birebir, bağımsız HATA0. R2VP01: 11 gerçek native IA8/RGB565 safety ROI, 4 sparse aralık, 1.146.880 B birebir; bağımsız 55.407 piksel HATA0. R3RP8P: actual 68x19 HUD maskesi, 8 fiziksel etiket/4 STZ ve iki PTEX; 544 CMPR blok ve 5.704 I4 piksel, önceki 363 payload hash'i birebir.
- 107 yamanın tamamında yerel üretim/doğrulama araçları ile düzenlenebilir çalışma arşivi mevcut. Orijinal büyük oyun dosyaları kopyalanmadı; gerekli native maskeler, şekiller, tablo/metrikler, kaynak karşılaştırma ve ara çalışma girdileri saklandı. Bu, cihaz testi veya %100 çeviri anlamına gelmez.

- RSVP8P ek glif onarımı: önceki Arial renderer 16 px güvenlik kenarıyla sekiz eski sayfayı birebir üretti. 6 sayfada 21 Ğ/İ/Ö/Ü glifi 65 UV dışı ve 59 fiziksel kesilmiş piksel içeriyordu; tam gerçek maskeler aynı native UV içine yalnız y+1/+2 kaydırıldı. 1.872 alfa pikseli değişti, FTE/FCO metrikleri ve GID aynı; yalnız altı ONZ içindeki tr_atlas_000.gvr değişti. Diğer 408 payload ve XML byte-exact. 414 FST 50.604.133 B, tam bağımsız HATA0. Tam kaynak ve onarım maskeleri 44 arşiv dosyasında, legacy aynen saklandı.

### 31.12.2026: aynı kaynağın parçalı çeviri tablolarını birleştirme

- Başlangıç Git revizyonu `39a2545e`: 41 oyunda 51 çok parçalı mantıksal tablo (668 CSV) + RNPE69 iki tek parçalı numaralı tablo. 670 numaralı CSV, 53 mantıksal kanonik tabloda toplandı. 202.132 kayıt, tüm sütunlar, sıra, gömülü satır sonu/kontrol kodları ve boş değerler Git kaynağıyla bağımsız satır düzeyinde eşleşti. Farklı native kaynak dosyaları ayrı tablolar veya açık kaynak ailesi/kimliği ile temsil edilmeye devam eder.
- RNSE69: `RNSE69.csv` artık tek kanonik düzenlenebilir tablo; eski 5.231 TR satırı, özgün kaynak sütunları ve TR boşaltıldığında eski kaynak SHA birebir. RZJP69: 4.141 benzersiz review kaydı 7.196 fiziksel `strings.csv` satırına `REVIEW_ID`/`OLD_TR` ile kayıpsız aktarıldı (ilk görünüm sırası ve önceki master sütunları birebir); ek ikinci düzenlenebilir çeviri tablosu yok. RQ8E08: 1.905 temel + 60 common +27 fallback, tek 1.992 kayıt; özgün 3 gömülü satır sonu varyantı korundu.
- RFEP01 aynı fiziksel kaynak SHA'lı grafik grupları 48 kayıt, RBWP01 aynı 71 kaynak banka bağlı 175 ek kayıt tek tabloda, 155 canonical kaynak referansı güncellendi. SNCP8P aynı arşiv/üye içindeki IA4/RGB5A3 grafik metinleri 242 kayıt tek tablo, gerçek native format dispatch'i korunur. Toplam mevcut 42 oyun dizininde 676 eski CSV kaldırıldı, 51 yeni CSV üretildi (net 625 daha az CSV); eski kayıtlar Git geçmişinde. Kullanıcının diğer dil, font, grafik maske, kaynak metric/ara girdi arşivleri korundu.
- Üretici/bağımsız denetleyici ve çıkarma araçları doğrudan kanonik tabloyu okur/yazar. Kaynak SHA manifestleri ve referanslar yeni tablolarla eşleştirildi; SEMP4Q eski hash'leri açık geçmiş kaydı olarak saklandı. Kök katkı kuralı ve `araclar/ceviri_duzeni_dogrula.py` eklendi: 111 oyun, 0 yapay parça HATA0. RNSE69 kanonik tabloda artık TR olduğu için kalite taraması istisnası kaldırıldı, regresyon testi başarılı.
- 42 oyundan 37'sinde tam bağımsız native oyun doğrulayıcı başarılı; SC7E52/RJAP52 yalnız yapısal satır, referans ve SHA doğrulaması; RZJP69, SF8P01, SC2E8P yerel özgün kaynakların eksikliği nedeniyle tam tekrar üretim yapılamadı (mevcut patch SHA korunmuş, tablolar ve ilgili manifestler doğrulanmış). SF8P01 2.628 mevcut sparse parça hash'i, SC2E8P 3.432 input rows HATA0. Diskteki özgün oyunlar değiştirilmedi, büyük tekrar kopyaları alınmadı.
- Başlangıç revizyonuna göre **hiçbir Riivolution XML veya ikili yama dosyası değişmedi**. Kök statik denetim 107 XML, 20.363 disk ve 267 RAM hedefi, 20.220 benzersiz native dosya HATA0, 62 doğrudan RFNT HATA0. Cihaz testi ayrı kapsamdır.

### 31.12.2026: gerçek diğer dillerle karşılaştırmalı dil redaksiyonu

- 111 oyunda 378.652 aktif CSV/TSV satırı yapısal kalite adayları için tarandı. 15 oyunda 777 oyun-içi benzersiz ifade/2.925 fiziksel native kullanım manuel kaynağa dayalı düzeltildi: R2KP54, R3MP01, SEMP4Q, SB3P08, RFEP01, SX4E01, R7PP01, R9IP01, SUPP01, SB4P01, SOUP01, RFPP01, R8PP01, RMCP01, ROLP8P. Ayrıntılı sayı, kaynak diller, örnek ve kapsam `raporlar/DIL_KALITESI.md`; game README ve kanıt tablolarında yerel kayıtlar.
- Tüm değiştirilmiş oyunlar bağımsız native HATA0; kaynak hücreleri ve gerçek native kontrol kodları korundu. Font genişliği/UTF8 byte bütçesi aşılan adaylar uygulanmadı. Kalan kaynaklar ve font/ara varlıklar değiştirilmedi. Bu tur, her bir metni tamamen insan redaksiyonuyla okuyup bütün 111 oyunu bitirdiğimiz anlamına gelmez.

### 31.12.2026: anlam taraması, hizalama onarımı, Pikmin oyun içi kapsam ve paketleme

- Kalite taramasının işaretlediği 82 oyunda 2.510 kayıt kaynakla karşılaştırılarak incelendi: 1.698 korundu, 633 özgün bırakıldı, 77 kapsam dışı; 102 kayıt düzeltildi (93 yama + 9 Pikmin taslağı). RVYP52'de 139 konuşmacı etiketi eklendi; toplam 241 kayıt (`Anlam_Duzeltmeleri.csv`). Düzeltmeler 29 oyun yamasına yansıtıldı; 28 oyunda oyun dosyası değişti, R9IP01 ayrıca 242 dosyalık tam paketle yenilendi (`Anlam_Yamalari.csv`). Ayrıca 6 oyunda 489 metin satırı güncellendi (RJ2E52 148, RVYP52 130, S2UP41 99, SE3P41 61, SC2E8P 48, S5EP41 3; `Ceviri_Degisiklikleri.csv`).
- SF8P01 ve SC2E8P'de Riivolution parça başlangıçları 4 bayta hizalandı: sırasıyla 2.478→0 ve 474→0 hizasız başlangıç; 2.625 parça/8.769.655 B ve 522 parça/265.951.480 B. SF8P01'de üç eski parça komşu aralıklara katıldı; 75 PAK ve 291 GCS'nin öneki yeni çıktılarla aynı. Bağımsız doğrulayıcılar HATA 0.
- R9IP01 Pikmin: launcher 137/137 mesaj; ana oyun 434/434 BLO kaydı 788 panoya aktarıldı, `bigFont.bti` içindeki kullanılmayan 6 sembol hücresi Türkçe harflere ayrıldı (DOL değişmedi), 11 kayıt korundu. 242 hedef/3.237.048 B, bağımsız doğrulayıcı HATA 0. Dar panolarda 11 px'e düşebilme ve ikinci font geometrisi riski sürüyor; cihaz testi yapılmadı.
- Statik denetim: 107 XML, 20.563 disk hedefi (15.811 tam dosya + 4.752 aralık), 267 RAM hedefi, 20.420 benzersiz yama dosyası, HATA 0. `Paketler.csv` 107 ZIP'in SHA-256 değerlerini doğruluyor; 22 ortak birim testi geçti. XML'siz 4 oyun (SCYY4Q, SD5PTV, SD6PTV, SD7PTV) resmî Türkçe.

### 01.01.2027 — dil redaksiyonu sırasında araç hatalarının düzeltilmesi

- SC8P01: belgelenmiş `--kaynak-dizin` DATA klasörü argümanı ikinci DATA ekleyip kaynak yolunu bozuyordu. Gerçek DATA ve çıkarma kökü iki girişle tam üretim + bağımsız denetim HATA 0. 156 özgün MSBT, 699 kontrol, 6 font değişmeden 132 FST hedefi.
- SF8P01: UKEN sabit 'defol' override canonical kaynakla uyumsuzdu; kaldırıldı. Kaynakla aynı `[placeholder nunchuk]` geri konulduğunda önceki manifestten 73 parça gereksiz kaldı. Üretici yalnız önceki manifestin sahip olduğu, çözümlenmiş güvenli oyun-yerel yol ve SHA doğrulamalı parçaları kaldırıyor; bağımsız denetleyici birebir manifest-dosya kümesini zorunlu kılıyor. 679 anahtar/8.543 ref, 7.441 STRG, 370 FONT, 42 glif, 75 PAK, 2.552 parça, 8.698.820 B; tekrar üretim aynı manifest SHA, iki bağımsız HATA 0.
- SUKP01, SX3P01, RZDP01 ve SC8P01 paketleyicilerinden etkilenen kaynak/metadata/kontrol/varlık ilişkileri kendi native doğrulayıcıları ile karşılaştırıldı; tümü HATA 0. Her oyun kendi commit çiftlerinde, hiçbir orijinal E: dosyasına yazılmadı.
- RVVP78: font producer içindeki `... or True` no-op genişlik denetimi kaldırıldı; 84 üretilen hedef glifte ölçüler, eşleme, atlas sınırı, çakışma, görünür mürekkep denetlenir. 355 legacy kaydın farklı X-right biçimi korunur. Pozitif 84 hücre + bozuk genişlik/çakışma/boş glif mutasyonlarının her iki ayrı doğrulayıcı tarafından reddedildiği test HATA0.
- SMNP01: 495 gerçek native ana mesaj kimliğinde FR/DE/IT/ES 1.980 kaynak değeri aynı düzenlenebilir canonical CSV'ye eklendi; üretici ve bağımsız denetleyici native U8/BMG kaynağıyla eşler. 38 FST ve 2.475 BMG kontrolü HATA0.

- STKE08: HOME font varlık planı, canonical redaksiyon kaynakta zaten bulunan karakterleri değiştirince gereksiz biçimde reddediyordu. Artık kaynak font hash ve CMAP sahipliği ile normal glif farkı kabul edilir, eksik glif seti, metrikler ve native yerleşim aynen zorunludur. 13 HOME + 3 SEQ glifi, 114 RAM aralığı, 155 editable UI hedefi byte-exact; bağımsız native HATA 0. 26 disk aralığı 7.715.648 B.

- R69P36: aynı canonical metin.csv'de eksik gerçek CA, HI, JP kaynak sütunları (446×3=1.338 hücre) native kaynaklardan eklendi. Bağımsız doğrulayıcı 3.568 hizalı yardımcı dil alanını native bankalardan denetler. 16 FST/5.742.912 B, HATA 0.

- SJZP41: kaynak karşılaştırma CSV üreticisinde canonical EN ve legacy EN alanı aynı başlıkla yazılıyor, Wii bankasında gerçek legacy EN yokken sahte kaynak hücresi oluşuyordu. Ayrı canonical_EN alanı, benzersiz başlık ve native bankaya göre canonical_EN/EN veya EU_EN eşleşmesi zorunlu. 1.053 Wii satırının legacy EN hücresi boş; 380 legacy +1.053 Wii key satırı, 10.704 yerel kaynak ve 10 DBLE dosya byte-exact, HATA 0. 2/2 DBLE regresyon testi.

- SNCP8P: kaynak içine sığan 56 hint U8 önceden ekli aralığa konuyordu; daha kısa kaynak doğrulanmış metinler native slotta kaldı. Yeni XML 64 aralık, 26.571.396 B. Önceki XML ve tam SHA256 eşleşmesi ile tek 4.512 B eski cpk_0121.bin silindi. Oyun-yerel generated_parts.py önceki tam XML/payload manifestini, güvenli çözümlenmiş yolu ve dosya SHA değerini zorunlu tutar; kullanıcı değiştirdiği parçayı silmez, doğrulayıcı exact set ister. Üretim/bağımsız HATA 0 ve sentetik regresyon başarılı. 578 okunabilir CSV/TSV başlığı tarandı; çift başlık 0.

01.01.2027 RFEP01: iki kaynakla ilişkilendirilmiş görünür LF istisnasında gerçek hex opcode dizisi aynı; native reflow yalnız sözcüğü bir sonraki satıra taşır, CSV ve anlam aynen, özgün dört font advance sınırı doğrulandı. Üretici/bağımsız doğrulayıcı exact-id ve TR SHA ile sınırlandırır. Grafik `Clear` kaydının TR metni artık CSV ve native ROI/kimliğiyle doğrulanır. R9IP01 beş bölgesel launcher BMG kullanıcı redaksiyonunu doğrudan okur; diğer yamalar korunur.

## 01.01.2027 — Oyunda kutu, yıldız ya da boşluk çıkan Türkçe harfler

Dosya düzeyindeki denetimler geçtiği hâlde ekranda bozuk çıkan harflerin nedenleri (Dolphin ile doğrulandı):

- **NW4R `RFNT`/`RFNA` CMAP:** zincirde kod aralığını kapsayan ilk blok karar verir; sonraki bloklara bakılmaz. `RFNA` yalnız `RFNA` olarak okunur, `RFNT`'ye çevrilirse yazı kaybolur (FlingSmash).
- **Super Paper Mario (`BFN`):** oyun ikinci doku sayfasını çizmiyor; yeni harfler ilk sayfada olmalı.
- **Punch-Out!! (`.res`):** piksel verisi sayfa başlığından `0x60` bayt sonra başlar, biçim RGB5A3, her sayfada 8 mipmap düzeyi vardır ve oyun küçük düzeylerden çizer; glif listesi kod sırasında olmalıdır.
- **Super Smash Bros. Brawl:** `system/font` fontlarının ikinci kopyaları `system/common2.pac` (hira, melee) ve `system/common3.pac` (latin1, latin12; üyeler ayrıca LZ10) içindedir. Kayıt penceresi bu kopyalardan çizer.

Genel ders: fontu yamalamadan önce diskteki arşivlerde (iç içe sıkıştırılmış üyeler dahil) ikinci kopyaları arayın.

İnternet araması: `.res` yazı biçimi ve Brawl'ın `common3.pac` font kopyaları için belge bulunamadı; yukarıdakiler dosyalardan ve oyunda denenerek çıkarıldı. İlgili ipuçları: [Punch-Out!! `.data/.dict` arşivleri (VG Resource)](https://vg-resource.com/thread-37249.html), [BRFNTify-Next](https://github.com/RoadrunnerWMC/BRFNTify-Next/releases).
