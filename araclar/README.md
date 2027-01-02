# Araçlar

Bu klasör depo kökünde paylaşılan araçları içerir. Oyunlara özel araçlar her oyunun
kendi `araclar/` klasöründe durur; giriş noktaları ilgili oyunun `README.md` dosyasında yazar.

Metin ve arşiv araçlarının bir bölümü standart Python ile çalışır; grafik/font araçları ayrıca Pillow, NumPy, fontTools ve bazı oyunlarda SciPy/python-lzo kullanır. Doğrulanan yerel sürümler `araclar/requirements.txt` dosyasındadır; yeni ortam kurulurken gereksinimleri kurun. Windows python-lzo için uygun yerel derleme/kitaplık gerekebilir. `python -X utf8 araclar/ortam_dogrula.py` Python, paket ve sistem fontu SHA-256 değerlerini salt okunur kontrol eder. Lisanslı sistem fontlarının kendileri depoya eklenmez.

### Düzenlenebilir üretim girdileri

- `ceviri/`: TR hedefiyle birlikte kaynakta gerçekten bulunan ve native kimliği eşleşen diğer dil sütunları/ayrı karşılaştırma tabloları; bulunmayan kaynak boş ve açıkça işaretli. Kontrol kodları ve özgün kaynak değerleri değişmez.
- `varliklar/`: Grafik ROI/maske/palet, glif yerleşim planı ve indexed/alpha PNG gibi düzenlenebilir küçük gerçek üretim girdileri. Kaynak SHA, native kimlik, boyut ve dış alan korunumu kanıtı ile yerel üretici/doğrulayıcı bunları doğrudan kullanmalı veya tekrar üretebilmelidir.
- `kaynaklar/` veya `ceviri/native_index/`: WBFS'den otomatik çıkarılamayan elle doğrulanmış OCR/index/manifest gibi gerekli küçük dosyalar. Orijinal büyük arşivler ve medya yeniden depoya kopyalanmaz.
- `calisma/` ve temp: yalnız yeniden üretilen önizleme/cache ve salt okunur özgün kaynak çıkarımı; kalıcı düzenlenebilir tek kopya burada bırakılmaz. Kaynak oyun diski salt okunur.

Windows'ta Türkçe karakterler için `python -X utf8 ...` kullanmak en güvenlisidir.

## wit/ (Wiimms ISO Tools v3.05a)

WBFS/ISO imajlarını listeleme, dosya çıkarma ve paketleme için hazır ikili dosyalar.
`wit.exe`, `wwt.exe`, `wdf.exe` ve gerekli cygwin DLL'leri buradadır. Ayrıntılı kullanım
`wit/doc/wit.txt` içindedir.

```powershell
# İmajdaki dosyaları listele
araclar\wit\wit.exe files --recurse "E:\wbfs\Wii Play - Motion [SC8P01]\SC8P01.wbfs"

# Sadece belirli dosyaları çıkar
araclar\wit\wit.exe extract "E:\wbfs\...\SC8P01.wbfs" --files "+/files/common/mess/*" --dest C:\temp\kaynak --overwrite
```

> Not: wit (cygwin) ASCII olmayan klasör yollarında çıkarma yapamıyor. Çıkarılan kaynakları
> geçici bir ASCII yola (ör. `%TEMP%\opencode\wii\<ID6>\kaynak`) çıkarın; üretim çıktılarını
> oyun klasörüne Python ile kopyalayın.

## envanter.py

`wit list -lll` çıktısından `raporlar/wbfs-envanter.json` ve `raporlar/Wii_Oyun_Envanteri.md`
dosyalarını üretir.

```powershell
python -X utf8 araclar/envanter.py
```

## dosya_tara.py

Envanterdeki her oyunun dosya listesini `raporlar/dosya-listeleri/<ID6>.txt` dosyasına yazar
ve çeviri adayı türleri (msbt, bmg, csv, font, arşiv...) sayar. Sonuç:
`raporlar/dosya-tarama.json` ve `raporlar/DOSYA_TARAMASI.md`.

```powershell
python -X utf8 araclar/dosya_tara.py            # önbelleği kullan
python -X utf8 araclar/dosya_tara.py --yenile   # listeleri yeniden çıkar
python -X utf8 araclar/dosya_tara.py --id SC8P01
```

## proje_olustur.py

Her oyun için klasör ve `README.md` iskeletini oluşturur. Mevcut README'lerde yalnızca
`<!-- OTOMATİK:BASLANGIC --> ... <!-- OTOMATİK:SON -->` arası güncellenir; el yazısı notlar korunur.

```powershell
python -X utf8 araclar/proje_olustur.py
python -X utf8 araclar/proje_olustur.py --id SC8P01
```

## msbt/ (MSBT çeviri araçları)

| Betik | İş |
|---|---|
| `msbt/lz77.py` | Nintendo LZ10 (0x10) ve LZ11 (0x11) açma/sıkıştırma |
| `msbt/msbt_arac.py` | `.msbt` / `.msbt.lz` ↔ CSV dönüşümü, doğrulama, bilgi |
| `msbt/toplu_dokum.py` | Dil klasörlerini (EU_English, EU_French...) tek çok dilli CSV'de birleştirir |

```powershell
# Tek dosya: MSBT -> CSV (anahtar,EN,TR)
python -X utf8 araclar/msbt/msbt_arac.py dokum --girdi menu_ent.msbt.lz --cikti ceviri/msbt/menu_ent.csv

# CSV + şablon -> MSBT (şablonla aynı sıkıştırma türünde)
python -X utf8 araclar/msbt/msbt_arac.py paketle --csv ceviri/msbt/menu_ent.csv --sablon menu_ent.msbt.lz --cikti yama/.../menu_ent.msbt.lz

# Üretilen dosyayı CSV ve şablonla karşılaştır
python -X utf8 araclar/msbt/msbt_arac.py dogrula --csv ceviri/msbt/menu_ent.csv --sablon menu_ent.msbt.lz --uretilen yama/.../menu_ent.msbt.lz

# Çok dilli CSV üret
python -X utf8 araclar/msbt/toplu_dokum.py --kok C:\temp\mess\bin --dil EN=EU_English --dil DE=EU_German --dil FR=EU_French --dil ES=EU_Spanish --dil IT=EU_Italian --dil NL=EU_Dutch --hedef "Oyun [ID6]/ceviri/msbt"
```

Kurallar:

- CSV sütunları: `anahtar, EN, DE, ES, FR, IT, NL, TR` (diller oyuna göre değişebilir; `TR` hedeftir).
- Satır sonları CSV'de görünür `\n` olarak yazılır; `paketle` bunu gerçek satır sonuna çevirir.
- MSBT biçim etiketleri `⟦MSBT:0E...⟧` / `⟦MSBT:0F...⟧` biçiminde köşeli parantezle yazılır
  (3DS deposundaki kuralla aynı). Çeviride etiketlerin sırası ve sayısı korunmalıdır.
- `paketle` yalnızca TXT2 bölümünü yeniden yazar; LBL1/ATR1/TSY1 şablondan bayt bayt korunur.
- `.lz` çıktıda sıkıştırma türü şablonla aynı tutulur (LZ10 → LZ10, LZ11 → LZ11).

## wii_cek.py — seçici, disk dostu çıkarma

WBFS imajından tüm oyunu değil yalnızca gereken dosyaları `wit extract --files` filtresiyle
geçici ASCII dizine (`%TEMP%\opencode\wii\<ID6>\kaynak`) çıkarır. Çıkarılan tipik kaynak
100 KB – 2 MB arasındadır; GB'lık imaj kopyalanmaz.

```powershell
python -X utf8 araclar/wii_cek.py --id SC8P01 --kural "+/files/common/mess/*" --kural "+/files/common/font/*"
python -X utf8 araclar/wii_cek.py --id SC8P01 --boyut     # ne kadar yer kaplıyor
python -X utf8 araclar/wii_cek.py --id SC8P01 --temizle   # geçici kaynağı sil
```

## brfnt_tr.py — Türkçe glif ekleme

BRFNT (`RFNT`) yazı tipine dosya boyutunu büyütmeden `ğ, Ğ, ı, İ, ş, Ş` glifleri ekler.
TGLP doku biçimi olarak I4 (fmt 0) ve IA4 (fmt 2) destekler. Oyunda kullanılmayan 6 glif yuvasını
otomatik seçer (kana, simge, kullanılmayan Latin harfleri); bitkileri mevcut harflerden türetir
(`i`→`ı`, `I`+nokta→`İ`, `g`/`G`+breve→`ğ`/`Ğ`, `s`/`S`+çengel→`ş`/`Ş`), CWDH metriklerini
kopyalar ve son CMAP tarama tablosunda hiç kullanılmayan 6 kaydı Türkçe kodlara çevirir.
`--kullanilan-metin` ile oyunda geçen tüm karakterleri içeren dosya verilirse yalnızca
gerçekten kullanılmayan kayıtlar değiştirilir.

```powershell
python -X utf8 araclar/brfnt_tr.py --girdi text_box01.arc.lz --cikti text_box01_tr.arc.lz --kullanilan-metin kullanilan.txt
```

## brfnt_kapsama.py

BRFNT (`RFNT`) yazı tipinin Türkçe harf kapsamasını denetler. `.brfnt`, `.arc` veya `.arc.lz`
girdisi kabul eder; gerekirse LZ kabuğunu açıp içindeki `RFNT` bloğunu bulur ve CMAP
bloklarını okur.

```powershell
python -X utf8 araclar/brfnt_kapsama.py --girdi text_box01.arc.lz
python -X utf8 araclar/brfnt_kapsama.py --girdi font.brfnt --bloklar --karakterler "çğıİöşüÇĞÖŞÜ"
```

Varsayılan Türkçe kümede `ç, ö, ü, Ç, Ö, Ü, â, î, û` glifleri çoğu PAL Wii oyununda vardır;
`ğ, ı, İ, ş, Ş, Ğ` genellikle yoktur. Eksik gliflerin eklenmesi font yaması gerektirir
(TGLP dokusu + CWDH genişlikleri + CMAP eşlemesi). O zamana kadar yama üreticileri eksik
harfleri okunabilir karşılıklara (g, i, I, s, S, G) çevirebilir.

## jade_font_tr.py — ABBA ve Michael Jackson oyun fontu

Bu iki oyun ekrandaki yazıyı BRFNT ile değil, .bf içindeki Jade motoru fontuyla
çizer. Araç eksik Ğ ğ İ ı Ş ş ç harflerini fontun kendi parçalarından üretip
harf dokusunun boş yerine yazar. `yama_uret.py` bunu kendiliğinden çağırır;
elle çalıştırmak için:

```powershell
python -X utf8 araclar/jade_font_tr.py SMOY41
```

Ortak parça ve CMPR yardımcıları `uef_cmpr.py` içindedir.

## riivolution_xml.py

`yama/riivolution/<ID6>/` altındaki dosyaları tarayıp `yama/riivolution/<ID6>.xml` üretir.
Çıktı klasörü SD karta `SD:/riivolution/` altına olduğu gibi kopyalanır.

```powershell
python -X utf8 araclar/riivolution_xml.py --id SC8P01 --hedef "Wii Play - Motion [SC8P01]/yama" --ad "Wii Play: Motion Türkçe Yama"
```

## kalite_tarama.py

3DS deposundaki tarayıcının aynısı: tüm proje klasörlerindeki CSV/TSV çeviri tablolarında
eksik, kaynakla aynı kalan, Japonca kalıntı, mojibake, yer tutucu farkı ve kontrol karakteri
aranır. Varsayılan olarak hiçbir dosyayı değiştirmez.

```powershell
python -X utf8 araclar/kalite_tarama.py
python -X utf8 araclar/kalite_tarama.py --proje "Wii Play - Motion [SC8P01]"
python -X utf8 araclar/kalite_tarama.py --json raporlar/kalite_tarama.json --md raporlar/KALITE_TARAMASI.md
```

Üretim varlıkları ve kaynak dili kapsamını görünür kılmak için `python -X utf8 araclar/uretim_envanteri.py` çalıştırın; `--json raporlar/uretim-envanteri.json` seçenekli ayrıntılı dosya listesi üretir. Bu sayım sadece Git tarafından izlenen dosyaları kapsar; her oyunun gerçekten mevcut dil seçenekleri ve cihaz kapsamı ayrı doğrulanmalıdır.

## buyuk_indir.py — büyük dosyaları oyun bazlı GitHub Releases'ten indirme

Git geçmişinde tutulmayan 50 MiB üstü 7 yama dosyası `buyuk-dosyalar/manifest.json` listesindedir. Her
dosyanın bulunduğu oyunun tam yama paketi kendi GitHub Release sürümünde (`<ID6>` etiketi, `<ID6>.zip`
varlığı) durur. Komut ilgili ZIP'i geçici olarak indirir, büyük dosyayı çıkarır ve boyut + SHA-256 ile
doğrular; doğru olan dosyalara dokunmaz. `--dogrula` yalnızca kontrol eder, `--id` ile tek oyun seçilir.

```powershell
python -X utf8 araclar/buyuk_indir.py
python -X utf8 araclar/buyuk_indir.py --dogrula
python -X utf8 araclar/buyuk_indir.py --id S2EP41
```

## Tipik iş akışı

1. `wii_cek.py` ile yalnız gereken dosyaları `%TEMP%` altına çıkar.
2. Oyunun `araclar/yama_uret.py` betiğiyle yamayı üret, `araclar/dogrula.py` ile denetle.
3. `riivolution_dogrula.py --game <ID6>` ile XML'i disk listesine karşı denetle.
4. `dolphin_test.py` ile ekranda gör.
5. `wii_cek.py --temizle` ile geçici kaynağı sil.

Aşağıdaki komutların hepsi depo kökünden çalıştırılır. WBFS imajları yalnız okunur.

## dolphin_test.py — oyun içi test

Her oyun için Riivolution tanımlayıcısı ve boş bir Dolphin kullanıcı klasörü hazırlar, oyunu
açar, 4 saniyede bir görüntü alır, süre dolunca kendi açtığı Dolphin'i kapatır.

```powershell
$env:DOL_SPEED = "1.0"
python -X utf8 araclar/dolphin_test.py 30 k1 SC8P01 SUKP01
```

- Dolphin yeri: `%TEMP%\opencode\wii\dolphin\Dolphin-x64\Dolphin.exe` (başka yer için `DOL_EXE`).
- İmaj kökü: `E:\wbfs` (`WII_WBFS`).
- Pencere ekranın dışında açılır ve odağı almaz; başka işle uğraşırken test sürebilir. Görmek için `DOL_GORUNUR=1`.
- `DOL_DOKU=1` oyunun yüklediği dokuları `user/Dump/Textures/<ID6>` içine döker (ekrandaki bir yazının hangi dokuda olduğunu bulmak için).
- Parça yaması (`offset`/`length`) yazarken `resize="false"` ekle: yoksa Dolphin dosyayı parçanın bittiği yerden keser.
- Çıktı: `%TEMP%\opencode\wii\dt\<ID6>_<etiket>` içinde `NN_*.png` ve `user\Logs\dolphin.log`.
  **Aynı etiketle yeniden çalıştırmak bu klasörü siler**; görüntü saklanacaksa yeni etiket verin.
- Varsayılan olarak Wii Remote'un A tuşu düzenli aralıkla basılır.

| Ortam değişkeni | Etkisi |
|---|---|
| `DOL_SPEED` | Emülasyon hızı; `1.0` gerçek zaman, verilmezse sınırsız |
| `DOL_NOINPUT=1` | Hiçbir tuşa basma |
| `DOL_WIIMOTE` | `WiimoteNew.ini` içeriğini değiştir (`\n` satır sonu) |
| `DOL_CLICK=<n>` | Her görüntüden sonra pencere ortasına n kez tıkla (IR imleci) |
| `DOL_VANILLA=1` | Yamasız özgün oyunu aç (karşılaştırma) |
| `DOL_XROOT=<klasör>` | Depodaki yerine `<klasör>\riivolution\<ID6>.xml` kullan |

`errlines` sayısı logdaki hata benzeri satırlardır; tek başına yamanın bozuk olduğunu göstermez.
Metnin Türkçe göründüğü yalnız ekran görüntüsünden anlaşılır.

## Ortak güvenlik ekranı araçları

Aynı bilek kayışı görselini kullanan oyunlar için çeviri bir oyunda yapılır, diğerlerine taşınır.
İki araç da hedefin özgün dosyasını SHA-256 ile tanır; farklıysa dosya yazmadan durur.

### strap_ortak.py: desteklenen biçimler

Kaplar: Yaz0, LZ10/LZ11, LZ77, U8 (`.cmpres` üyeli), RARC, bres, GFAC (Kirby's Epic Yarn), Retro `.pak` (Metroid Prime; baş aşağı TXTR için kutuda `ters`), ALAR/ALIG, tek `.bti`, Ghost Recon `.data`.
Dokular: RGB565, RGB5A3, RGBA8, CI8, CMPR. Kutu seçenekleri: `tuval` (ekranda esnetilen doku), `orta`, `sag`, `zemin: "kenar"` (geçişli zemin).
Manifestte `konumlar` verilen hedefler (büyük `.pkb`) oyun imajından değil, yamalı dosyadan yerinde güncellenir.

### gorsel_metin.py (görsele gömülü yazılar)

Menü, sonuç ve bölüm yazıları çoğu oyunda fontla değil resim olarak durur. Bu araç dokunun
kendi stilini (dış çizgi rengi ve kalınlığı, dikey renk geçişi) okuyup Türkçe metni aynı stille
çizer. Paletli (CI8), IA8, RGB565, RGB5A3, RGBA8 ve CMPR dokular desteklenir.

```
python -X utf8 araclar/gorsel_metin.py --tara --id R22P01   # desene uyan tüm dosyaları tara ve üret
python -X utf8 araclar/gorsel_metin.py --id R22P01          # bilinen dosyaları yeniden üret
python -X utf8 araclar/gorsel_metin.py --dogrula            # salt okunur
python -X utf8 araclar/gorsel_metin.py --id R22P01 --onizle DIZIN   # önce/sonra görselleri
```

`gorsel_metin.json` içinde oyun başına `desen` (wit dosya desenleri), `yazilar` (özgün doku
özeti → metin) ve `dosyalar` (araç doldurur) bulunur. İsteğe bağlı `metinler` eşlemesi, yerleşim dosyalarının (brlyt) içine gömülü metinleri değiştirir (gerekirse metin alanı büyütülür). Kayıt biçimleri:

- `{"tr": "Oyun Bitti"}`: saydam zeminli yazı, doku baştan çizilir (satır sonu `\\n`).
- `{"tr": "Ayarlar", "kutu": [x0, y0, x1, y1]}`: tabela/düğme; kutudaki eski yazı zeminden
  silinip yenisi yazılır (`renk`, `cizgi`, `kalinlik`, `esik` isteğe bağlı).
- `{"bolumler": [[x0, x1, "Ateş:"], [x0, x1, "sn!"]]}`: araya oyunun sayı ya da tuş simgesi
  koyduğu yazılar.

Yazı tipi Rockwell Extra Bold'dur (Windows); içinde olmayan İ, Ğ, ğ, Ş, ş taban harfe işaret
eklenerek kurulur.

`strap_ortak.py` ayrıca RARC ve `bres/TEX0` arşivlerini, U8 içindeki `.cmpres` üyelerini ve
`ciz` kayıtlarını (kutuyu zemine boyayıp düz metin yazma) destekler.

### strap_ortak.py (Nintendo düzeni: TPL, U8, Yaz0/LZ)

```powershell
python -X utf8 araclar/strap_ortak.py                # tüm hedefleri üret (E:\wbfs gerekir)
python -X utf8 araclar/strap_ortak.py --id SC8P01
python -X utf8 araclar/strap_ortak.py --dogrula      # salt okunur, imaj gerekmez
```

Yapılandırma `strap_ortak.json` dosyasındadır:

- `dokular`: özgün dokunun SHA-256'sı → Türkçe dokuyu taşıyan bağışçı dosya, U8 içi yol,
  görsel indisi ve Türkçe verinin SHA-256'sı.
- `hedefler`: ID6 → disk yolu → özgün dosya (`kaynak`), üretilen dosya (`cikti`) ve değişen
  dokuların özetleri.

Oyunun `yama_uret.py` betiği `strap_ortak.ekle("<ID6>")` çağırır; `dogrula.py` kendi dosya
listesinden `strap_mi()` ile bu dosyaları ayırıp `dogrula("<ID6>")` çağırır.

### jd_strap.py (Just Dance ailesi)

Bağışçı SJDX41'in dört TPL dosyasıdır; dosyalar bütün olarak kopyalanır.

```powershell
python -X utf8 araclar/jd_strap.py                     # hedeflere kopyala ve XML'e ekle
python -X utf8 araclar/jd_strap.py --dogrula           # salt okunur
python -X utf8 araclar/jd_strap.py --kaynak <klasör>   # çıkarılmış özgünlerin özetini karşılaştır
```

## Doğrulayıcılar (dosya değiştirmez)

| Komut | Neyi denetler |
|---|---|
| `python -X utf8 araclar/riivolution_dogrula.py` | XML yolları disk listesiyle, dış dosyalar, offset/length |
| `... riivolution_dogrula.py --game SC8P01 --git` | Tek oyun; izlenen dosya boyutunu Git dizini ile de karşılaştırır |
| `python -X utf8 araclar/yerel_yama_dogrula.py` | RVYP52, RZJP69, S2EP41, SMOY41, SF8P01, SC2E8P çıktılarını çeviri CSV'leriyle |
| `python -X utf8 araclar/rfnt_yapi_dogrula.py [dosya...]` | RFNT başlığı ve CMAP zinciri (argümansız: izlenen yama fontları) |
| `python -X utf8 araclar/csv_checkout_dogrula.py --game SC8P01` | Git satır sonu filtresinin çeviri alanlarını bozup bozmadığı |
| `python -X utf8 araclar/ceviri_duzeni_dogrula.py` | Çeviri tablolarının yapay numaralı parçalara bölünmediği |

`riivolution_dogrula.py` çalışma testi değildir. Bilinen açık: `SOUP01_sistem.xml` içinde 4'e
hizalı olmayan 17 `player.dol` offset'i hata olarak raporlanır.

## Paketleme ve yayın

```powershell
python -X utf8 araclar/riivolution_paketle.py C:\temp\paket --id S2EP41
```

`<çıktı>\<ID6>.zip` içinde oyunun tüm yaması (`riivolution/<ID6>.xml` ve dosyalar) bulunur;
disk sürümü `disk_surumu.json` dosyasından alınır. Var olan ZIP'in üzerine yazılmaz. Release'e
yüklendikten sonra `buyuk-dosyalar/manifest.json` içindeki `boyut` ve `sha256` güncellenmelidir.

## Raporlar ve kaynak okuma

```powershell
python -X utf8 araclar/uretim_envanteri.py --json raporlar/uretim-envanteri.json
python -X utf8 araclar/uretim_raporu.py            # ekrana yaz
python -X utf8 araclar/uretim_raporu.py --write    # raporlar/URETIM_KAPSAMI.md
```

`ubiart_loc8_kaynak.py` doğrudan çalıştırılmaz; UbiArt oyunlarının betikleri `main(kök, ID6)`
ile çağırır (`--check` verilirse yazmadan karşılaştırır).

## Skyward Sword (SOUP01) araçları

| Komut | İş |
|---|---|
| `zelda_moc5_derle.py <MobiclipDecoder.zip> <boş klasör>` | Video kodlayıcısını SHA-256 denetimiyle derler |
| `zelda_moc5.py <kaynak> <parça klasörü> [--encoder-zip Z] [--manifest M]` | Gömülü yazılı videoları Türkçe parçalara üretir |
| `zelda_sistem.py <kaynak> [--wbfs] [--check]` | Sistem katmanını üretir; `--check` yalnız karşılaştırır |

## Ortam ve testler

```powershell
python -X utf8 araclar/ortam_dogrula.py
python -X utf8 -m unittest discover -s araclar -p "test_*.py"
```

## font_arama_dogrula.py — oyunun bulamadığı Türkçe harfler

Wii yazı tipi kütüphanesi bir harfi, CMAP zincirinde kodu aralığına alan **ilk** tabloda arar ve
tarama tablosunda ikili arama yapar. Fonta sonradan eklenen ayrı bir tablo, öncesinde
`0x0000–0xFFFF` aralıklı bir tablo varsa hiç okunmaz; ekranda harf kaybolur ya da kutu olur.
Yalnız CMAP'i okuyan denetimler bunu yakalamaz.

```powershell
python -X utf8 araclar/font_arama_dogrula.py                # tüm yamalar, salt okunur
python -X utf8 araclar/font_arama_dogrula.py --onar --id SMNP01
```

Onarım tarama tablolarını eskilerin yerine sığan sıralı tek tabloda birleştirir; font boyutu ve
arşiv konumları değişmez. Üretici betikler bunu çıkışta `ekle("<ID6>")` ile kendiliğinden yapar.
Yeni font üretirken harfi eklemek yetmez; bu denetimden de geçmelidir.

## home_aktar.py — HOME menüsü etiketleri (bütün oyunlar)

HOME menüsü Wii SDK'sından geldiği için etiket dokuları oyunlar arasında aynıdır. Araç, yaması olan
oyunlardaki (özgün doku → Türkçe doku) çiftlerini toplar ve HOME menüsü İngilizce kalan oyunlara
yazar; XML satırını da ekler. Kayıt `home_aktar.json`.

```powershell
python -X utf8 araclar/home_aktar.py --id RMCP01
python -X utf8 araclar/home_aktar.py
python -X utf8 araclar/home_aktar.py --dogrula
```

Sınırlar: yalnız etiket dokuları aktarılır, `home.csv` içindeki uyarı metinleri aktarılmaz. Bir
oyunun kendi üreticisi XML'i baştan yazarsa bu araç o oyun için yeniden çalıştırılır.

## gorsel_dok.py — resme gömülü yazıları arama

Çıkarılmış bir oyun klasöründeki dokuları numaralı sayfalara döker; sayfalara gözle bakılır.
`dizin.json` her numaranın dosyasını, arşiv içi yolunu ve doku özetini tutar.

```powershell
python -X utf8 araclar/gorsel_dok.py <çıkarılmış dizin> <çıktı dizini> --sayfa 8
```

`--hepsi` dil süzgecini kapatır. Yalnız TPL/TEX0/BTI benzeri bilinen dokular açılır; özel biçimler
görünmez, boş sayfa "yazı yok" demek değildir.

## statik_tara.py — bütün oyunlarda yamasız dosya araması

İçeriğe bakarak font, doku, video ve İngilizce cümle arar; sonuç `raporlar/statik/<ID6>.tsv`.
Biten rapor yeniden üretilmez. Elle doğrulanan bulgular `raporlar/statik/BULGULAR.md` dosyasına yazılır.

```powershell
python -X utf8 araclar/statik_tara.py
```

## Gömülü fontlar: `main.dol` (02.01.2027)

Bir Türkçe harf yalnız açılış ekranında boş çıkıyorsa ve oyun fontuna eklenmişse, ekran `main.dol` içindeki ikinci font kopyasını kullanıyor olabilir. Denemek için yamadaki glif kaydını değiştirin; ekran değişmiyorsa `main.dol` içinde font verisini arayın. Örnek çözüm: `Crash 2008 [RC8E7D]/araclar/dol_font.py` (Riivolution `<memory>` yaması, `main.dol` dağıtılmaz).

## gfn_yerinde.py — EA `FntG` fontlarına yerinde Türkçe harf (02.01.2027)

Bazı EA oyunları (MoH Vanguard) büyütülen atlası ve yeni kayıtları göstermiyor. Bu modül dosya boyunu ve kayıt sırasını koruyarak kullanılmayan aksanlı yuvalara `Ğ ğ İ ı Ş ş` çizer.

- `kodla(metin)`: metindeki Türkçe harfleri yuva harflerine çevirir (oyuna yazılan her metne uygulanır).
- `font_yamala(font, dolu, new_glyph)`: tek bir 12 bayt kayıtlı fontu yamalar; `dolu` metinlerde geçen, üzerine yazılmaması gereken harflerdir.
- `xml_ekle(...)`: arşivlerin (`.viv`, `.str`) içindeki gömülü fontlar için parça dosyaları yazar ve XML'e ekler.

**Dikkat:** Riivolution `offset` değerinin son iki bitini yok sayar (Dolphin de böyle davranır). Parça yamaları her zaman 4 baytın katından başlamalıdır; aksi halde veri kayar ve oyun yüklemede takılabilir.

RM2E69 de bu aracı kullanır: 16 baytlık kayıtlar desteklenir; `esleme=` ile oyuna özel yuva verilebilir (bu oyunda `ğ Ğ` → `ñ Ñ`). Bir oyunda harf `?` çıkıyorsa önce arşivlerde `FntG` aratın; tek başına duran `.gfn` dosyaları kullanılmıyor olabilir.

## kayis_ciz.py — beyaz zeminli güvenlik ekranları (02.01.2027)

Görseli aynen bırakır, yalnız İngilizce yazı kutularını beyaza boyayıp Türkçesini yazar. Doku konumu, boyutu ve kutular betiğin `OYUNLAR` tablosundadır; yeni oyun için bir satır eklenir.

```powershell
python -X utf8 araclar/kayis_ciz.py --id RM4P41 --onizle <klasör>
```

Şu an: RM4P41 (TPL), RLGP64 (CTX), RMVE69 (EA .gsh), RSPP01 ve RHAP01 (`DOL_OYUNLAR`: `main.dol` içindeki `strap.arc`, `<memory>` yaması). Dolphin'de doğrulandı.

RM2E69 (`VIV_OYUNLAR`): EA `BIGF` arşivindeki RefPack'li `.gsh` açılır, yazılır, `refpack.py` ile yeniden sıkıştırılıp yerine parça yaması olarak konur. Sıkıştırma ekran başına yaklaşık 25 sn sürer.

`riivolution_xml.uret` artık var olan `<memory>` satırlarını yeniden üretimde korur.

Nintendo şablonunu kullanan oyunlarda kutular _sablon() ile verilir (RDKE01, R2KP54, SERP4Q, RVVP78).
Desteklenen sarmallar: ham RGBA8, U8 içi TPL, NIF, .asset ve zlib'li .ppg (dosya boyutu korunur).
Sıkıştırılmış dosya (RSVP8P .onz, LZ11) özgününden küçük olursa oyun siyah ekranda kalır; geri uzaklık da en az 2 olmalı.
Bir oyunda aynı ekranın birden çok kopyası olabilir (R2KP54: 4:3/16:9, .arc ve .tpl); hepsi yazılmalı.

## Tuş planlı test (Felk Dolphin)

Stok Dolphin yalnız otomatik A basar. Menüye girmek için [Felk'in Python betikli Dolphin sürümü](https://github.com/Felk/dolphin/releases) (`scripting-preview4`) kullanılır; ayrı klasöre açılır.

```powershell
$env:DOL_EXE="$env:TEMP\opencode\wii\dolphin-felk\Dolphin.exe"; $env:DOL_SPEED="1.0"; $env:DOL_TUSLAR="14:A 20:Down 22:A 30:@0,0"; python -X utf8 araclar/dolphin_test.py 60 tus R7GPAF
```

`saniye:tuş` 8 kare basar (`A B One Two Plus Minus Home Up Down Left Right`); `saniye:@x,y` imleci (-1..1) orada tutar.

## kayis_ciz.py: ekrana özel üreticiler

`python -X utf8 -B araclar/kayis_ciz.py --id <ID6> [--onizle <klasör>]`

Standart dosya/doku tablosuna sığmayan oyunların ayrı üreticisi vardır (`main` içindeki `uretici` sözlüğü):
`main.dol` içindeki sıkıştırılmış dokular bellek yaması olur (Angry Birds, NFS Nitro/Carbon/ProStreet/Hot Pursuit, Cars);
Cars 2 ve Lernerfolg için XML de bu araçla oluşturulur. Bir oyunun `yama_uret.py`'si XML'i yeniden yazarsa
`kayis_ciz.py` ardından yeniden çalıştırılmalıdır.

- Carbon geniş ekranda ayrı, HUFF sıkıştırılmış bir kopya gösterir (`0x59CEE4`).
- Lernerfolg görselleri tek dosyalardan değil `precache/startup.pak(b)` içinden okur.
- Bir doku beklenen yerde değişmiyorsa Dolphin doku dökümüyle ekrandaki kopyayı karşılaştırın.

## Oyuna özel resim yazısı çiziciler

`<oyun>/araclar/resim_yazi.py` (Zack & Wiki, Dragon Ball): özgün stile uygun PNG'leri
`araclar/gorsel_resim/` altına üretir ve `gorsel_metin.json` kaydını yazar. `--onizle dosya.png`
özgün/Türkçe karşılaştırma sayfası verir. Ardından `gorsel_metin.py --tara --id <ID6>` çalıştırılır.

## aksan_onar.py

BRFNT'lerde noktaları harften taşan, satır çizgisinin altına inen ya da çengeli kopuk üretilmiş harfleri
`aksan_kur.py` ile yeniden kurar: `python araclar/aksan_onar.py <ID6> --yaz`.
`font_arama_dogrula.ekle` çağıran üretici betiklerde kendiliğinden çalışır.

## home_harf.py

HOME menüsü arşivi büyütülemez (oyun açılışta kararır). Araç, arşiv boyunu değiştirmeden metinde
kullanılmayan aksanlı harflerin yerine eksik Türkçe harfleri koyar:
`python araclar/home_harf.py <homeBtn_ENG.arc> <home.csv> [...]`.

MotoGP notu: HomeButton2 csv dosyaları XML'e eklenince oyun Dolphin'de kararıyor; yalnız HomeButton3
csv dosyaları bağlıdır.

## nokta_onar.py

`ı` noktalı ya da `İ` noktasız çizilen fontları denetler: `python araclar/nokta_onar.py`.
`--yaz` bilinen iki kusuru (Wii Sports Resort, Smash Bros. Brawl) onarır; bu iki oyunun
üretici betikleri bunu kendiliğinden yapar.

## mpls.py

Wii MotionPlus tanıtım videosu oynatıcısını (`sys/mpls_movie`) çevirir. Diskten yalnız
`player.dol` ve `font/` çıkarılır: `python araclar/mpls.py <ID6> <mpls_movie klasörü>`.
Çeviriler Virtua Tennis 4 tablosundan ve `araclar/mpls_ek.csv` dosyasından gelir.
