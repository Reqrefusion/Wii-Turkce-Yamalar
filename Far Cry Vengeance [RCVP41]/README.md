# Far Cry: Vengeance Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Far Cry: Vengeance |
| Title ID | `RCVP41` |
| Bölge | PAL |
| WBFS klasörü | `Far Cry Vengeance [RCVP41]` |
| Kaynak imaj | `E:\wbfs\Far Cry Vengeance [RCVP41]\RCVP41.wbfs` (3212 MiB) |
| Veri dosyası sayısı | 167 |
| Durum | Türkçe metin ve font yaması üretildi; bağımsız statik doğrulama HATA 0. |
| Aday dosyalar | U8 arşivi (.arc): 16, CSV tablo: 4, metin (txt/xml/json/ini): 3 |
| Dosya listesi | [`raporlar/dosya-listeleri/RCVP41.txt`](../raporlar/dosya-listeleri/RCVP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RCVP41.xml` ve `riivolution/RCVP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Henüz özel bir inceleme notu yok. İlk adım: dosya listesinden çeviri adayı
dosyaları seç, `wit extract` ile çıkar, biçimi çöz ve `belgeler/` altına not al.


### Kapsam ve kurulum

PAL sürümün İngilizce dil kaynağı (`RCVP41`) hedeflenir. Wii konsol dilini
İngilizce seçin. `yama/riivolution/` içeriğini SD karttaki `riivolution/`
dizinine kopyalayın ve Türkçe yama seçeneğini etkinleştirin.

- `common.fat` 574 adet küçük endian DAT2 `(offset, size, hash)` kaydı içerir.
  İngilizce 23 gerçek stringtable kaynağında 2.755 fiziksel kayıt ve 2.085
  benzersiz dolu metin Türkçeleştirildi. Jenerikteki kişi adları korunmuştur.
  Kaynakta açıkça çevrilmemesi belirtilen 32 fırça indeks kaydı değiştirilmedi.
- Özgün 18 seviye arşivi (526.936.344 bayt) ve 357 derlenmiş Lua kaynağı
  incelendi; bu arşivlerde ek yerelleştirme stringtable/Magma fontu bulunmadı.
  Diğer dil kaynakları, ses/müzik, videolar ve seviye dosyaları değiştirilmedi.
  Önceden kaydedilmiş videolardaki gömülü metin/diyalog bu metin yamasının
  kapsamına girmez.
- Üç gerçek Magma metin fontu ve DXT3 DDS atlası düzenlendi; toplam 36 Türkçe
  glif doğrulandı. 470 özgün glifin pikseli, metriği ve eşleme girdisi, iki özel
  sayı fontu ve değiştirilmeyen atlas sayfaları aynen korundu. Birincil fontta
  bazı Türkçe Unicode kod noktaları kontrol simgesi olarak kullanıldığından,
  altı harf özel kullanım alanında U+E000–U+E005 eşlenerek mevcut simgeler
  korunur. CSV'ler gerçek Türkçe Unicode metin içerir. Üretilen XML açıkça
  UTF-8 belirtir ve özel kullanım eşlemesi ile gliflerin görünümü doğrulanır.
- Gerçek disk yolu WIT `FILES` çıktısındaki `./files/common.fat` ve
  `./files/common.dat` olup Riivolution eşlemesinde FST köküne göre
  `/common.fat` ve `/common.dat` kullanılmıştır. Yamaya tüm 13 MB arşiv
  eklenmedi: 29 değiştirilmiş kaynağın verileri özgün arşivin sonuna eklenir,
  FAT adresleri bu konumları gösterir. Kalan 545 yerel kayıt ve özgün DAT
  dosyasının tamamı sanal birleştirmede bayt düzeyinde değişmez.
  Yama verisi 447.874 bayttır (XML hariç).
- Bağımsız `araclar/dogrula.py` HATA 0: bütün kaynak/dil/ID/yer tutucu ve
  glif eşleme denetimleri, sanal Riivolution birleştirmesi başarılıdır.
  Wii/Dolphin üzerinde çalışma zamanı ve UTF-8 özel kullanım eşlemesinin
  ekranda uçtan uca testi yapılmadı; statik doğrulama oyun içi test değildir.

### Yeniden üretim

Kaynak WBFS'yi değiştirmeyin. WIT `extract --psel DATA --files +files/common.*`
ile `common.dat` ve `common.fat` dosyalarını geçici dizine çıkarın.
`araclar/yama_uret.py --source <kaynak-files-dizini>` ile yama üretilebilir.
`araclar/dogrula.py --source <kaynak-files-dizini>` bağımsız denetim yapar.
Her iki araç için Python ve Pillow gerekir. Kaynak SHA256 değerleri:

- `common.dat`: `471c279f8a3165921aa0762316c28336bfd418c18f9236bedafa0786ddc96e2c`
- `common.fat`: `7c30338bd7117700999f6162e181f4194515004b91bbcfc028bb6df883122a8b`

### HOME menüsü (iki SDK sürümü)

Diskteki `HomeButton2` ve `HomeButton3` sürümlerinin her birinden yalnızca
`home.csv`, `home_nosave.csv` ve `homeBtn_ENG.arc` dosyaları kullanılır.
İki sürümde toplam 16 İngilizce ileti alanı, 29 I4 görsel etiket (HOME3
Kullanım Kılavuzu dahil) ve 8 yeni RFNT glifi (ö, ğ, ı, ş × 2) yerel
biçimlerinde Türkçeleştirilmiştir. Özgün 7 dil sütunundan İngilizce dışındaki
6 sütun, mevcut font eşlemeleri/metrikleri/glifleri ve dokunulmayan U8
üyeleri aynen korunur. Mevcut common.fat ve common.dat.tail SHA256
değerleri değişmemiştir.

HOME kaynakları WIT ile ayrı dizine yalnız 6 hedef seçilerek çıkarılır.
`--home-source <home/files>` parametresi hem üreticide hem bağımsız
doğrulayıcıda bu dizini seçer. Tablolar `ceviri/home.csv` ve
`ceviri/home_grafik.csv` içindedir. Kaynak dosyalar eklenmez; sadece
yerel biçimdeki Türkçe altı hedef Riivolution çıktısına girer.

Bağımsız HATA 0: 16 İngilizce alan, 29 I4 etiket, 8 gerçek RFNT glif ve
eski gliflerin birebir matrisi/metrikleri; ana sanal DAT2 yama da HATA 0.
Wii/Dolphin üzerinde çalışma zamanı testi yapılmadı.


### Wii güvenlik uyarıları (30.12.2026)

Altı özgün EN normal/geniş Nunchuk ve bilek kayışı ekranının 10 fiziksel metin alanı, 7.547 CMPR 4x4 blok. Özgün kontrolcü/ok/çizimler korunur. ceviri/safety.csv, araclar/safety.py ve safety_dogrula.py ana zincire bağlıdır; yeniden üretim için Python lzo modülü gerekir. Önceki 29 kaynak ve 6 HOME dosyası birebir, toplam 8 FST/1.434.848 bayt, tam HATA 0. Cihaz testi bekliyor.


### Menü ve sistem metinleri redaksiyonu (31.12.2026)

Özgün İngilizce kaynaklarla karşılaştırılarak 22 benzersiz profil, kayıt, hata ve olağan menü ifadesi (30 fiziksel kayıt) doğal Türkçe için düzeltildi. Değişiklikler mevcut CSV tablolarında saklanır; mevcut üreticiyle yeniden üretilebilir. Diğer metinler, fontlar, kaynak dilleri ve HOME/güvenlik varlıkları aynen korundu. 8 FST hedefi, 1,434,948 bayt yama verisi; bağımsız HATA 0. Wii/Dolphin çalışma zamanı testi yapılmadı.

31.12.2026: native HOME metin ve RFNT glif PNG girdileri, ROM kaynak/target SHA, format, ROI, metrik ve üretim aracı `varliklar/sdk_home` altında kaydedildi. Mevcut HOME çıktıları byte-exact, bağımsız native mask denetimi HATA 0.


31.12.2026: varliklar/safety_native/ altında mevcut altı İngilizce LZO TPL güvenlik ekranının on gerçek metin ROI'si düzenlenebilir RGBA PNG ve aynı ROI'nin birebir native CMPR blokları olarak saklandı. Kaynak/çıktı DAT2 hash kimliği, FAT kayıt ofset/boyutu, LZO compressed/decompressed SHA-256, TPL başlığı ve gerçek ROI kaynak/çıktı hashleri plana bağlıdır. Normal üretici maskeyi okur; PNG değişmezse kabul edilmiş önceki CMPR blokları ve LZO çıktısı birebir, değiştirilirse yalnız değişen 4x4 metin bloğu yeniden kodlanır. Özgün kontrolcü çizimleri, oklar, dış pikseller ve diğer kaynak üyeleri saklanır; tam orijinal görsel veya arşiv kopyalanmaz.

python -B araclar/safety_assets.py HATA 0, python -B araclar/yama_uret.py --check yazmadan 8 mevcut payload/XML byte-birebir ve tam python -B araclar/dogrula.py HATA 0. 7.547 değişen native 4x4 blok, önceki HOME maskeleri, canonical çeviri ve mevcut yama byte-exact. Cihaz testi yapılmadı.


### Duzenlenebilir Magma DXT3 font girdileri

`varliklar/font_native/` uc native Magma font tablosundaki 36 Turkce eslemeyi saklar: 21 yeni glif, 15 kaynakta zaten mevcut glif. 45 benzersiz alfa PNG, native kaynak donor ve hedef glyph kaydi (UV, bearing, top, advance), kaynak atlas SHA ve konumlari, hedef font/atlas SHA ile kayitlidir. Normal `font_native.patch_font` yeni glifler icin saved maskeleri okur; eski render yolu `RCVP41_FONT_MODE=generated`. Ozgun atlasin ilk yari DXT3 bloklari ve tum 470 mevcut glif korunur. `python -B araclar/font_assets.py --export` gercek kaynak ve onceki yamadan yeniden uretir, `python -B araclar/font_assets.py` kaynak/maske ve alti native font/atlas kaydini dogrular. `python -B araclar/yama_uret.py --check` 8 payload ve XML byte-birebir; bagimsiz `python -B araclar/dogrula.py` HATA 0. Canonical ceviri ve mevcut yama degismedi; tam orijinal atlas kopyalanmadi.


### Birleşik çeviri tabloları

Numaralı düzenleme parçaları, aynı kaynak grubunun tek CSV tablosunda birleştirildi: `ceviri/metin.csv`. Satır sırası, diller ve kontrol kodları aynen korundu; diğer bağımsız kaynak tabloları ayrıdır.
