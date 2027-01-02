# Cabela's Survival: Shadows of Katmai Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Cabela's Survival: Shadows of Katmai |
| Title ID | `SAJP52` |
| Bölge | PAL |
| WBFS klasörü | `Cabela's Survival - Shadows of Katmai [SAJP52]` |
| Kaynak imaj | `E:\wbfs\Cabela's Survival - Shadows of Katmai [SAJP52]\SAJP52.wbfs` (2370 MiB) |
| Veri dosyası sayısı | 70 |
| Durum | Yerel metin ve font yaması hazır — fiziksel cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 1, U8 arşivi (.arc): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/SAJP52.txt`](../raporlar/dosya-listeleri/SAJP52.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SAJP52.xml` ve `riivolution/SAJP52/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

### Yerel kapsam

- Fun Labs ARC v512, 6.087 gerçek ARCH üyesi ve 2.048 bayt sektörleri. Sonda zlib sıkıştırılmış indeks ile ARC footer bulunur. 15 yerel üye değiştirilip yeni indeksle arşiv sonuna yerleştirilmiştir; kaynak arşivin indeks öncesindeki tüm verileri/6.072 diğer üye (ses, video, diğer diller ve metin dışı varlıklar) aynen korunur.
- İngilizce Lua biçimli menü, kontrol, kayıt, yükleme ipuçları, bölüm/ödül isimleri ve sesli günlük altyazı tablolarında 697 doğrudan kayıt ve 12 değişken tanımı incelendi; 709 metin/685 değişen. Etiketler, kaçış dizileri, format işaretleri, kaynak anahtarları ve metin dışı kod aynen korunur. `ceviri/texttable.csv`, `other.csv`, `extra.csv` düzenlenebilir.
- Font01 ve Font02 FNT4/GCT C8 atlaslarında altışar yeni Türkçe glif, toplam 12 yeni glif ve her fontta 12/12 Türkçe harf kapsamı. 196→202 glif; 4.212 yeni atlas pikseli boş alanlara yerleştirildi, özgün gliflerin piksel, UV, metrik ve kerning değerleri aynen korundu. Görsel temas sayfası incelendi.
- HOME: 8 İngilizce CSV alanı, 14 I4 grafik etiket, 4 ikon aynen korunmuştur; RFNT 108→121, sayfa 14→16.
- Gerçek FST hedefi `/Data/DATA.arc`, 1 Riivolution tail parçası, 282.624 bayt. Bağımsız doğrulama HATA 0; iki üretimde birebir aynı çıktı. Patch yalnız indeksin başladığı 0x354a8800 ofsetten itibaren yeniden boyutlandırır; 894 MB arşivin geri kalanı değişmez.
- Kredilerde NOT LOCALIZED olarak işaretlenmiş özel adlar ve görev betiklerinin dahili sembolleri korunmuştur. Video içine gömülü yazılar ve diğer grafik metinler ayrı inceleme kapsamındadır. Dolphin ve fiziksel Wii testi yapılmamıştır.

### Yeniden üretim

Orijinal WBFS kaynak E: diskinde salt okunurdur. Gerekli iki dosya dışında başka oyun varlığı çıkartılmaz:

```powershell
python araclar/kaynak_cikar.py
python araclar/yama_uret.py
python araclar/dogrula.py
```

Varsayılan kaynak `%TEMP%\opencode\wii\SAJP52\kaynak`. Alternatif kaynak için `--kaynak` kullanılabilir. Çıktı `yama/riivolution` içindedir.


### Wii güvenlik ekranları (30.12.2026)

İki EN/US kaynak çifti (STRAPA/STRAPB), 4 fiziksel CMPR doku ve 8 metin alanı. 4.613 benzersiz/9.226 fiziksel değişen 4x4 blok; kumanda resmi, semboller ve dış baytlar aynı. Önceki 15 sıkıştırılmış üye birebir; ceviri/strap.csv ve ana üretici/doğrulayıcı entegrasyonu. Tek ARC aralığı 360.448 B, HATA 0; cihaz testi bekliyor.

### Menü ve kayıt redaksiyonu (31.12.2026)

- 20 benzersiz anahtar/29 fiziksel metin satırı, özgün EN ve FR/GER karşılıkları ile doğrulandı: zorluk seviyesi, diyalog ve ses efektleri, ana menü, yeni macera, hikâye modu, kayıt/yükleme/silme ve sistem belleği uyarıları. Örneğin "Speech" → "Diyaloglar"; POWER/RESET düğme adları ve boş alan blok birimi netleştirildi.
- Yalnız `ceviri/other.csv` (20), `ceviri/texttable.csv` (9) düzenlendi. Önceki yama ile sıkıştırılmış ARC üye içerikleri karşılaştırıldı: yalnız `MCSTRINGS_WII_EN.DEF`, `MCSTRINGS_WII_EN.INC` ve `TEXTTABLE_EN.INC` değişti; diğer 16 yama üyesi, fontlar, HOME/STRAP görselleri ve 6.068 kaynak üyesi aynen korundu.
- `yama/riivolution/SAJP52/files/data_tail.bin`: 360.448 B, SHA-256 `7620196601a30901178e8349e8818c70124455de5300109f29068d1d1ec32727`. XML değişmedi; bağımsız doğrulama HATA 0: 709 metin/değişken, 685 değişen, 19 ARC üyesi, iki FNT4 fontunda 12/12 Türkçe harf. Dolphin/fiziksel Wii testi yapılmadı.

## Özgün Fun Labs yerel dil karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv gerçek ARC indeksindeki EN/FR/GER/IT/SP adlandırılmış kaynak metin üyelerini dosya ailesi + özgün id ve açık Lua değişken/branch kimliği üzerinden karşılaştırır. Aynı yerel dosyada tekrarlanan id değerleri (FR Wii DEF dahil) sırasına göre zorla eşlenmez; bütün fiziksel kaynak kayıtları ve ayrı duplicate alanı saklanır. Eksik locale banka ile mevcut bankada eksik id ayrı işaretlenir. Wii canonical ailelerinden farklı PC/PS2/PS3/PSP/XBOX360 ve credits kaynakları yalnız bağımsız kaynak karşılaştırmasıdır, yama kapsamına eklenmez.

ceviri/dil_karsilastirma_fiziksel.csv native id, açık literal ataması, kaynak üye, fiziksel byte ofset, CP1252 ham metin, belirteç byte konumu/hex ve mevcut canonical TR (yalnız yamalanan gerçek İngilizce kaynak) alanlarını saklar. ceviri/dil_kaynaklari.json gerçek kaynak FST/ARC indeks metadata SHA, native üyeler ve özgün kod/boşluk aralığı SHA bilgilerini içerir; kaynak metin dışı Lua kodu kopyalanmaz. Saved ham metin ve yerel özgün wrapper aralıkları ile bütün seçili özgün üyeler byte-byte yeniden kurulur. Bağımsız seçili canonical EN kaynak ve ARC tail çıktısı 709 kayıt düzeyinde doğrulanır; büyük DATA.arc yeniden çıkarılmaz ve medya üyeleri okunmaz.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur. ARC tail, XML ve tüm canonical CSV dosyaları SHA256 birebir; ses/müzik/video, font ve diğer kaynaklar değiştirilmedi.

31.12.2026: varliklar/native/ içinde 12 gerçek FNT4/C8 glif PNG, 13 HOME RFNT I4 glif PGM, 14 native HOME I4 yazı PNG ve 4 CMPR STRAP ROI PNG (8 fiziksel kopya), toplam 43 düzenlenebilir girdi. Kaynak SHA, native ROI/UV/metrik/palet planlı. Normal üretici girdileri kullanır; 19 ARC üyesi ve 360.448 B eski seyrek kuyruk byte-exact. Tam HATA 0, DIL HATA0; büyük özgün ARC yeniden çıkarılmadı, yama/çeviri/medya değişmedi.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/texttable.csv`: 391 kayıt (2 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.

02.01.2027: Wii Zapper uyarı ekranları (ZAP_BH, ZAP_EX_BHA/B, ZAP_SH; EU ve US) da Türkçeleştirildi (araclar/strap.py: zapper). Tek ARC aralığı artık 495.616 B.
