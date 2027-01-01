# Rampage: Total Destruction Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Rampage: Total Destruction |
| Title ID | `RPGE5D` |
| Bölge | USA |
| WBFS klasörü | `Rampage - Total Destruction [RPGE5D]` |
| Kaynak imaj | `E:\wbfs\Rampage - Total Destruction [RPGE5D]\RPGE5D.wbfs` (1142 MiB) |
| Veri dosyası sayısı | 455 |
| Durum | Yerel metin ve font yaması hazır — fiziksel cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 8, metin (txt/xml/json/ini): 3, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RPGE5D.txt`](../raporlar/dosya-listeleri/RPGE5D.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RPGE5D.xml` ve `riivolution/RPGE5D/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

### Yerel kapsam

- Pipeworks Bundle 1.4 içindeki 15 gerçek `.loc` tablosunda 503 tekil kayıt, 758 fiziksel kullanım; 520 kullanım Türkçeleştirildi. Özel adlar ve değişmemesi gereken metinler korundu.
- Common, Shell, Game, MemoryCard ve sekiz şehrin görev/mahalle metinleri dahildir. İngilizce Wii yuvasının 4 bayt hizalı dizgi havuzu içinde yeni metinler paketlendi; diğer platform/dil yuvaları, anahtarlar ve kontrol kodları aynen bırakıldı. Metinler `ceviri/loc.csv` içindedir.
- ArialBlack24, Atrox60, TitleFont24 ve Lemiesz36 FDF atlaslarına 24 gerçek yeni Türkçe glif eklendi. Büyük harfli fontlarda yerel küçük/büyük harf eşleme sistemi kullanıldı. I8 ve RGB5A3 atlaslarında özgün gliflerin pikselleri ve metrikleri korunmuştur; büyüyen atlasın UV koordinatları düzenlendi. Dört font da 12/12 Türkçe harf kapsamına sahiptir.
- HOME menüsünde 8 İngilizce alan ve 14 I4 grafik etiket Türkçeleştirildi; dört kontrol ikonu aynen kaldı. RFNT 108→121 glif, 14→16 sayfa.
- 18 gerçek FST hedefi, 19 Riivolution parçası, toplam 13.164.770 bayt. Büyük şehir arşivlerinin yalnız değişen yerelleştirme aralıkları, font taşıyan Shell/CommonGUI ise kendi güvenli yeniden paketlenmiş dosyalarıyla değiştirilir.
- Bağımsız `araclar/dogrula.py`: HATA 0; iki üretimde aynı dosya karmaları. FDF yeni gliflerin görsel temas sayfası incelendi. Dolphin/fiziksel Wii testi yapılmadı.
- Bazı arayüzlerin XML yer tutucuları çalışma anında değiştirilir; statik resim/yer tutucu metinleri ve video içine gömülü metinler ayrı inceleme gerektirir.

### Yeniden üretme

Kaynak yol: `%TEMP%\opencode\wii\RPGE5D\kaynak`. Gereken girdileri yalnızca orijinal WBFS'den çıkarın (E: diski salt okunur):

```powershell
python araclar/kaynak_cikar.py
python araclar/yama_uret.py
python araclar/dogrula.py
```

`--kaynak` parametresiyle başka bir kaynak klasörü kullanılabilir. Çıktı `yama/riivolution` içindedir. Türkçe çeviri tablolarını düzenledikten sonra üretim ve bağımsız doğrulamayı yeniden çalıştırın.

### Açılış güvenlik uyarısı

Shell/Shell.bdg içindeki 4 numaralı özgün 640×480 CMPR Wii bilek kayışı güvenlik ekranının iki İngilizce metin bölgesi, `ceviri/strap.csv` üzerinden Türkçeleştirildi. 667 adet değişen 8×8 CMPR makroblok (üst 275, alt 392); orijinal Wii Remote, el ve bağlantı kancası çizimleri, oklar, renk vurgusu ve bölge dışındaki sıkıştırılmış piksel baytları korunur. Önceki Shell yaması, kaynak doku geri yerleştirildiğinde SHA-256 ile birebir doğrulandı; mevcut LOC ve FDF işlemleri değişmedi.

CommonGUI, Shell, Loading, Loading_Controller, MemoryCard ve WorldGui kaynak doku atlasları ile şehir yükleme adayları ayrıca tarandı. Logo, fikrî mülkiyet bildirimi, şehir adlarına ait çizimler, kontrol ikonları ve sayısal/font atlasları korunmuştur. Çeviri kapsamına müzik, ses, video veya diğer dil verisi eklenmedi. Tam üretim ve bağımsız `dogrula.py` iki kez aynı sonucu verdi: **HATA 0**, 18 hedef / 19 parça / 13.164.770 bayt. Görsel önizleme incelendi; Wii/Dolphin testi yapılmadı.

30.12.2026: 21 EN/FR/DE/IT/ES source karşılaştırmalı menü-kayıt-sistem redaksiyon/27 fiziksel, 3 candidate native slot sığmadığından önceki hali korunmuş. Common820/840, game1420/1420, memory2548/2996, shell1020/1020 B. 7 LOC/Shell target değişti,12 prior payload exact. 503 tekil/758 fiziksel/521 changed,15 LOC/4 FDF/24 TR glyph, 18 FST/19 parça13.164.770 B HATA0. Kaynak media/gameplay korunur; cihaz testi yok.

### 31 Aralık 2026 redaksiyonu

15 yerel LOC tablosu kaynak veriye karşı denetlendi. 20 CSV satırında Türkçe doğallık, hafıza kartı terminolojisi ve anlam düzeltildi; San Francisco cable car ifadesinin tramvay olduğu Fransızca, Almanca ve İtalyanca kaynaklarla doğrulandı. Yerel gösterge kodları, diğer diller ve yazı tipi değişmedi. Wii/Dolphin testi yapılmadı.

### Özgün kaynak dil yuvaları
15 gerçek LOC tablosu,758 fiziksel native anahtar / 6822 kaynak alanı. EN/FR/DE/IT/ES ve 4 İngilizce sayısal varyant yuvası, özgün anahtar/byte ofset ve ham kaynak değerlerle saklandı. 8 belirsiz CP1252 değer raw-only; uydurma dil/karakter yok. Kaynak FST, özgün fiziksel kayıt ve tüm native markerlar `python -B araclar/dil_karsilastirma.py --check` ile doğrulandı; tam dogrula HATA 0 18 FST/19 parça. Türkçe tablo/yama/XML değişmedi.

31.12.2026: Dört FDF fontun 24 gerçek Türkçe glifi kayıpsız native I8/RGB5A3 PNG crop olarak varliklar/fdf_glyphs altında saklandı; normal üretici maskeleri kullanır. Kaynak SHA/ROI/metrics/alias planı ve bağımsız raw glyph doğrulaması mevcut. 19 payload/XML byte-exact, HATA 0; cihaz testi yok.

31.12.2026: mevcut oyun FDF girdilerine ek 29 gerçek HOME RFNT/I4 ve strap CMPR PNG maskesi `varliklar/system_native`, source/metric/ROI plan ve üretim aracıyla saklandı. Önceki tüm payload/XML birebir ve bağımsız HATA0.

### 1 Ocak 2027 — tam metin redaksiyonu

`loc.csv` içindeki 503/503 kanonik satır sırayla okundu; tartışmalı anlamlar yerel FR/DE/IT/ES ve İngilizce yuva verileriyle karşılaştırıldı. 24 satır / 27 fiziksel LOC alanı değişti. Chicago ve Dallas'ın Jump-Punch ve Down-Punch talimatları iki ayrı hareket olarak ifade edildi; Karbonatör tankı hedefleri, Las Vegas ikramiyesi, pantomimci, polis türleri, skor/durum ve Wii bilek kayışı/POWER düğmesi ifadeleri düzeltildi. Tüm kaynak dil yuvalarında aynı kalan `DallasTen` adı özgün biçimine döndürüldü. `dil_karsilastirma.csv` türetilmiş TR sütununda 27 fiziksel satır güncellendi; diğer tüm alanlar öncekiyle aynı. Her LOC havuzu özgün sınırında: common 840/840, game 1420/1420, shell 1020/1020, memory 2548/2996 bayt; şehirlerde de taşma yok. 14 yama parçası değişti, 5 parça ve XML aynı kaldı. `yama_uret.py --check`, `dogrula.py` HATA 0 (503/758, 520 değişen, 15 LOC, 4 FDF/24 glif, HOME ve CMPR, 18 FST/19 parça/13.164.770 bayt) ve `dil_karsilastirma.py --check` HATA 0 (6.822 kaynak alanı, 8 raw-only) doğrulandı. Cihaz/Dolphin testi yapılmadı.
