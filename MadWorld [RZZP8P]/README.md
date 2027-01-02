# MadWorld Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | MadWorld |
| Title ID | `RZZP8P` |
| Bölge | PAL |
| WBFS klasörü | `MadWorld [RZZP8P]` |
| Kaynak imaj | `E:\wbfs\MadWorld [RZZP8P]\RZZP8P.wbfs` (3472 MiB) |
| Veri dosyası sayısı | 2042 |
| Durum | Kısmi — native MSD/MTD oyuniçi metin/font ve HOME yaması hazır; grafik metinler ayrı inceleme bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 51, CSV tablo: 16, U8 arşivi (.arc): 11 |
| Dosya listesi | [`raporlar/dosya-listeleri/RZZP8P.txt`](../raporlar/dosya-listeleri/RZZP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RZZP8P.xml` ve `riivolution/RZZP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

### Yerel kapsam

- İngilizce `*_us` dil yuvasında 697 glifli MSD kaydı incelendi. 623 kayıt Türkçeleştirildi; 74 kayıt (72 Dummy yer tutucusu, aynı kullanılan "Bravo, Jack!" ve müzik/kişiler/lisans jeneriği) özgün kaldı. Beş bağımsız MSD + MTD çiftinin ve 15 İngilizce IDPAC kapsayıcısının metinleri dahildir.
- MSD dizgileri Unicode değil, her MTD'ye özgü 0x1000+n glif indeksleridir. Kaynak glif eşlemeleri native atlas temas sayfalarından ve şekil karşılaştırmasından çözüldü. `[[hhhh]]` biçimi kontrol sözcüklerini, `[[F0]]`/`[[F1]]` normal/kalın font geçişlerini belirtir; LF satır sonları da korunur. MSD kayıt anahtarları, uzunlukları ve yeni mutlak ofsetleri doğrulanarak paketlenir. Sığdırma/kesme yapılmaz; gerçek cihazda satır genişliği ve görünüm testi gerekir.
- MTD UV/ölçü tabloları ve CI4/IA8 TPL atlasları çözüldü. Kullanılan her font tarzında 12 Türkçe harf yerel gliflerle desteklenir. Toplam 20 MTD atlasına 478 gerçek raster glif eklendi (Türkçe harfler, yerel diğer gerekli harfler ve işaretler). Yeni Türkçe glifler mümkün olduğunca özgün oyun atlasının taban harfleri üzerinden üretilir. Yeni piksel alanı atlasın altına eklenir, UV'ler yeniden ölçeklenir; bütün özgün glif ID'leri, piksel indeksleri, palet ve metrikleri doğrulamada aynıdır. Normal ve kalın Türkçe glif temas sayfası görsel olarak incelendi.
- IDPAC bölüm boyutları yeniden hesaplanır; 15 özgün IDD bölümü bayt bayt korunur. Diğer dillerin dosyalarına, ses/müzik/video dosyalarına ve kaynak E: diskine yazılmaz.
- HOME menüsünde 8 İngilizce alan, 14 I4 etiket çevrildi; diğer dil sütunları/dört ikon aynen korunur. RFNT 108→121 glif, 14→16 sayfa; tüm Türkçe harfler desteklenir.
- Toplam 28 FST hedefi, 27.503.744 bayt (yaklaşık 26,23 MiB). `araclar/dogrula.py`: HATA 0. Wii/Dolphin testi yapılmadı.
- Henüz işlenmemiş IDD grafik arayüzleri, EVNT/IDD içindeki görsel metinler, resme ya da videoya gömülü yazı ve diğer çözülmemiş görsel öğeler çevrilmedi. Bu nedenle yama **kısmi** olarak işaretlendi.

### Yeniden üretim

Depo kökünden yalnız gerekli native girdileri geçici klasöre çıkarın:

```powershell
$dst = Join-Path $env:LOCALAPPDATA 'Temp\opencode\wii\RZZP8P\kaynak'
.\araclar\wit\wit.exe extract 'E:\wbfs\MadWorld [RZZP8P]\RZZP8P.wbfs' --DEST $dst --overwrite --files '+/files/subscr/*_us.msd' --files '+/files/subscr/*_us.mtd' --files '+/files/case*/idpac*_us.dat' --files '+/files/etc/idpac_core_us.dat' --files '+/files/hbm/HomeButton2/home*.csv' --files '+/files/hbm/HomeButton2/homeBtn_ENG.arc' --files '+/files/subscr/subscr000_us.idd' --files '+/files/subscr/subscr0fe_us.idd'
```

Oyun klasöründen:

```powershell
python -X utf8 -B araclar/yama_uret.py
python -X utf8 -B araclar/dogrula.py
```

`ceviri/metin.csv`, `ceviri/home.csv` ve `ceviri/home_labels.csv` dosyaları düzenlenebilir üretim girdileridir.

## İngilizce Wii güvenlik ekranları

`strap/strap_4_3.tpl`, `strap_16_9.tpl`, `*_eu.tpl` ve `*_us.tpl`: altı gerçek disk yolu. Her formatta varsayılan ile EU dosyası SHA256 birebir aynı; US ayrı kaynak. Dört tekil TPL, sekiz tekil 640×480 / 853×480 CMPR güvenlik görüntüsü ve 16 tekil/24 fiziksel metin bölgesi yerelleştirildi. Bilek kayışı, Wii Remote kılıfı, boş oyun alanı ve bağlantı kancası anlamı korunur. 34.740 tekil/52.110 fiziksel CMPR blok değişti; tüm dış bloklar, orijinal çizimler ve başlıklar birebir korundu. Sekiz native çıktı önizlemesi incelendi. `ceviri/strap.csv`, `araclar/strap.py`, `araclar/strap_dogrula.py`; diğer dil dosyaları değişmedi. Önceki 28 dosya SHA256 değişmedi; 34 FST hedefi, 29.658.752 bayt, bağımsız HATA 0. Cihaz testi yapılmadı.

## Native IDD menü etiketleri ve bağlantı uyarıları

İki gerçek İngilizce IDD dosyasındaki 17 menü etiketi ve yedi bağlantı/pil/Nunchuk uyarı parçası yerelleştirildi. Gömülü TPL, GX CI8 (8×4 indeks döşemeleri) ve RGB5A3 paletinde 25.220 indeks değişti. Kaynak boyutu, palet, TPL ve IDD geometrisi, kontrol/pil ikonları, diğer bölgeler, sanat, ses, müzik ve video baytları birebir korundu. Diğer grafikler kapsam dışı. Düzenlenebilir girdi: `ceviri/idd_ui.csv`; üretici: `araclar/idd_ui.py`; bağımsız doğrulayıcı: `araclar/idd_ui_dogrula.py`. Önceki 34 FST dosyasının SHA256 değeri birebir aynı; toplam 36 dosya, 31.234.656 bayt. Tam üretim + bağımsız doğrulama HATA 0; Wii/Dolphin testi yapılmadı.

## 31 Aralık 2026 — Sistem ve kayıt uyarıları redaksiyonu

Özgün MSD glif eşlemesiyle doğrulanan `subscr002_us` bankasında 27 Türkçe sistem/kayıt/kumanda uyarısı doğal ve tutarlı hale getirildi. Satır sonları, font geçişleri, native kontrol sözcükleri ve kaynak yer tutucuları korundu. Yalnız `ceviri/metin.csv` ve `files/subscr/MessSubscr002_us.msd` değişti; font atlasları ve diğer 35 hedef bayt düzeyinde aynı kaldı. Toplam 36 FST hedefi, 31.234.728 bayt. Bağımsız doğrulama aşağıdaki komutla yapılır; cihaz/Dolphin testi yapılmadı.

## Özgün kaynak dil MSD/MTD karşılaştırması (31 Aralık 2026)

- 22 EN native MSD/MTD banka grubunun FST'de gerçek FR/IT/SP karşılıkları vardır. Her dilde 814 fiziksel key+ordinal aynı, 697 canonical metin kaydı kaynak kimliğiyle bağlı. Toplam 2442 özgün ek dil kaydının ham 16-bit MSD kelimeleri, kaynak MSD/MTD SHA-256 ve gerçek key/ordinal `ceviri/dil_karsilastirma.csv` içinde saklandı; tüm MSD tabloları ve bitiş dolguları byte-exact yeniden kurulabilir.
- MSD Unicode değil atlas-yerel glyph-ID kullanır. `ceviri/dil_glif_esleme.csv`: 6274 özgün font glifi; boyut, tam binary ink maskesi, native metrik ve font stili birebir olup mevcut kaynak EN codebook'unda tekil karakter eşlemesi bulunan 3628 glif kanıtlanmıştır. Bu görünen şekil eşlemesidir, bulunmayan Unicode eşlemeleri uydurulmaz. FR/IT/ES 346 tam görünen metin kaydı (167/94/85), 614 kontrol-only (144/238/232), 1482 eksik glifli raw-only (503/482/497); ham kelime dizisi her durumda asıl kaynaktır.
- `ceviri/dil_kaynak_corpus.csv`: 1482 eksik glifli locale kaydı ve 19 dil etiketsiz base bankanın 753 fiziksel kaydı (2235 satır). Bunlar kendi özgün bankası ve ham verisiyle korunur. Base kaynaklar JP diye varsayılmadı; FST'de DE/JP/NL etiketli ayrı metin bankası yoktur. Başka kaynak/medya değiştirilmedi.
- `python -B araclar/dil_karsilastirma.py --write` yalnız üç kaynak CSV'sini üretir; parametresiz çalıştırma salt okunur doğrular. Seçili 104 gerçek kaynak dosyası RZZP8P locale_source altında, --locale-source ile eşdeğer çıkarım seçilebilir. Önceki canonical tablolar ve 36 FST payload + XML dahil 47 dosyanın SHA-256 değeri aynıdır. Yeni çeviri veya yama değişikliği yoktur.

31.12.2026: Düzenlenebilir native asset girdileri: `varliklar/mtd_glyphs/` 20 CI4 P PNG (478 gerçek ek glyph hücresi, 16 özgün IA8 palette; kaynak atlas yok), `varliklar/ui_native/` 24 IDD CI8 gerçek yazı bbox PNG (native RGB5A3 palette) ve 16 tekil/24 fiziksel CMPR strap metin ROI (RGBA PNG + önceki native compressed block dizisi). Kaynak SHA/ROI/palette/UV/metric ve önceki çıkış hash planları saklanır. Normal üreticiler kaydedilmiş native maskeleri okur; değişmeyen CMPR PNG için önceki compressed block byte’ları aynen, düzenlenmiş PNG için yalnız ilgili ROI yeniden sıkıştırılır. `yama_uret.py --check` tüm 36 mevcut payload ve XML'i yazmadan byte-exact kontrol eder; bağımsız `dogrula.py` HATA 0, 31.234.728 B. `test_native_assets.py` MTD, IDD ve CMPR in-memory edit sınırları. Canonical/yama/medya/diğer dil varlıkları değişmedi, cihaz testi yok.

31.12.2026: mevcut MTD/IDD/strap çalışma kaynaklarına ek 27 gerçek HOME RFNT/I4 düzenlenebilir PNG ve native kaynak/metric planı `varliklar/home_native` altında. Üreticinin beklenmeyen dosyaları silmesi kaldırıldı. Tam mevcut çıktı/XML birebir ve bağımsız HATA0.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/metin.csv` eski 5 numaralı yapay parçanın 697 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.

## Arayüz atlası kutu yazıları

`araclar/atlas_kutu.py` `etc/core_us.idd` içindeki beyaz kutu yazılarını (zorluk seçimi, kayıt silme/kopyalama soruları, menü adları) Türkçeleştirir; yazı tipi Electrolize (OFL). Oyunda henüz görülmedi. Kesik uçlu başlık yazıları (NOW LOADING, FINISH, bölüm ve mod adları) için yeterince benzeyen yazı tipi bulunamadığından İngilizce kaldı. Açılıştaki Nunchuk uyarısı ile “PRESS A” da henüz İngilizce.

Büyük başlık etiketleri (YÜKLENİYOR, BİTİR!, mod adları vb.) `araclar/baslik_harf.py` ile oyunun kendi İngilizce etiketlerinden kesilen harflerle dizilir; ayrı yazı tipi kullanılmaz. Oyun içinde bu ekranlar henüz görülmedi.

Dövüş arayüzündeki yazılar (SON DARBE!, ŞİDDET FIRSATI, DOLDUR! vb.) `araclar/hud_yazi.py` ile `etc/core2_us.dat` içindeki atlas dokusuna yazılır; yalnız doku parça olarak yamalanır. Bu yazılar oyun içinde henüz görülmedi.

Duraklatma ve ayar menüsü dokuları (`subscr/nl_us.idd`, `subscr/subscr000_us.idd`) `araclar/menu_yazi.py` ile Türkçeleştirilir: kalın yazılar oyunun kendi harfleriyle, ince yazılar Electrolize ile; V ve Z aynı üslupta çizilir. Oyun içinde henüz görülmedi.

Başlık ekranı ve ana menü dokuları (`caseE/idpac_ce0*_us.dat`; Nunchuk uyarısı, televizyon uyarıları, bölüm adları) `araclar/caseE_yazi.py` ile yazılır: menü atlaslarıyla aynı olan parçalar otomatik eşleştirilir. Küçük yazı atlasındaki sözcükler (EN İYİ, SÜRE, REKOR, ZOR vb.) de bu araçla yazılır. Mücadele modlarının adları (ROCKET REAMER, MAN DARTS vb.) metin yamasındaki gibi özel ad olarak bırakıldı.
