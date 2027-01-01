# ABBA: You Can Dance Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | ABBA: You Can Dance |
| Title ID | `S2EP41` |
| Bölge | PAL |
| WBFS klasörü | `ABBA - You Can Dance [S2EP41]` |
| Kaynak imaj | `E:\wbfs\ABBA - You Can Dance [S2EP41]\S2EP41.wbfs` (3874 MiB) |
| Veri dosyası sayısı | 84 |
| Durum | Tamamlandı — `EXP2.bf` (ABE BigFile) içindeki 4 İngilizce metin kaydı (16304c48/63/6c/75.bin: 4132 dize) Türkçe; 3 BRFNT fontuna Türkçe glifler eklendi; 4 dosyalık Riivolution yaması hazır. |
| Aday dosyalar | U8 arşivi (.arc): 12, font (brfnt/bfn): 5, CSV tablo: 2, metin (txt/xml/json/ini): 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/S2EP41.txt`](../raporlar/dosya-listeleri/S2EP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/S2EP41.xml` ve `riivolution/S2EP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- **Arşiv:** `DATA/files/EXP2.bf` (834448276 bayt) bir Ubisoft Magma "ABE" BigFile'dır (`ABE\0`, sürüm 5). 0x14d8'deki ad tablosu 1098 kayıttır (200 baytlık kayıt: +12 ad, +100 disk boyu, +120 ofset); veri 0x36fec'den başlar ve kayıtlar ardışıktır. Kayıt başlığı 0x20 bayt: `sıkıştırılmış boy, açılmış boy, 0, tip`. Tip 4 = LZO1X blokları (1 blok + boyut tablosu), tip 2 = ham, tip 3 = `<$shadow$>` (HD ses/video referansı, EXP2.wii.bik.bf0/1).
- **Metin kaynakları:** `16304c48.bin` (67 sistem/save mesajı), `16304c63.bin` (184 ana arayüz + 1472 kredi satırı + 29 şarkı sözü listesi), `16304c75.bin` (184 ana arayüz, 16304c63'ün kopyası), `16304c6c.bin` (184 ana arayüz + 856 eğitim/metin; MJ döneminden kalan eğitim metinleri dahil). Biçim: `DEAFBEEF` + anahtar + boyut-12 + hash + `4` + girdi sayısı; girdiler `(u32 anahtar, u32 UTF-16 kod birimi ofseti, 20 bayt ek)`; ardından `u32 birim sayısı` ve UTF-16LE dizeler. Dize tablosu fiziksel sırada tutulur, ofsetler bu sıraya göre yeniden hesaplanır.
- **Çeviri:** `ceviri/metinler.csv` (`Dosya, Nesne, Sira, Key, EN, TR`) 4132 satır; 2612 dize Türkçe'ye çevrildi. Ana arayüz, sistem mesajları ve menü metinleri elle düzeltildi; satır sonları, `/Sxx/`, `/Cxxxxxx/`, `/Fw.../`, `//l2/`, `√ ≈ π`, `%s/%d`, `_1/_2` biçim belirteçleri korundu. Kredi listesindeki `_3` kişi adları ve `_Lb` değiştirilmedi. Google çevirisiyle üretilen kredi/şarkı sözü satırlarında dilbilgisi pürüzleri olabilir.
- **ABE yaması:** Değişen 4 kayıt `EXP2.bf` içinde tip 2 (ham) blok olarak yeniden yazıldı (32 bayt başlık + veri + 64 bayt dolgu); diğer 1094 kaydın disk baytları birebir korundu. `EXP2.bf` 834448276 → 834449984 bayt. Riivolution tek dosya değiştirebildiği için yama bu arşivin tamamını (`yama/riivolution/S2EP41/files/EXP2.bf`, ~796 MiB) içerir.
- **Fontlar:** `ArialUnicodeMS_Latinfilter.brfnt`, `ArialUnicodeMS_JapFilter.brfnt`, `WiiBitmapFontType1.brfnt` (ana DOL'un adıyla çağırdığı BRFNT'ler) `araclar/brfnt_tr.py` ile yamalandı; ğĞıİşŞ glifleri eklendi, dosya boyutları değişmedi. Çeviride kullanılan tüm harf/rakam/noktalama bu üç fontta kapsanıyor (Romanian ă/ș/ț → a/s/t normalize edildi). `WiiFontEU.brfnt` DOL tarafından çağrılmıyor ve CMAP method 2 bloğu olmadığından değiştirilmedi.
- **Yama:** `yama/riivolution/S2EP41.xml` + `files/` = 4 dosya, 801,24 MiB. `araclar/yama_uret.py` kaynaktan yeniden üretir.
- **Doğrulama:** `araclar/dogrula.py` — ABE 1098 kayıt/4 değişen, değişmeyen 1094 kayıt bayt bayt aynı, 4 metin dosyasında 4132 dize CSV EN/TR ile birebir, nesne/girdi anahtarları ve ek alanları korunmuş, token imzaları eşit, 3 fontta TR kapsaması tam, XML 4 dosya; **HATA 0**.
- **Bilinen sınır:** Şarkı içi kayan karaoke sözleri (örn. `fff0202a.bin`) LyN nesneleri içinde gömülüdür ve bu yamada değiştirilmemiştir; "Şarkı Sözleri" ekranı ve ana arayüz Türkçe'dir. Cihaz/Dolphin üzerinde test edilmedi.

## Özgün dil karşılaştırması: yalnız olağan arayüz

`ceviri/dil_karsilastirma.csv` daha önce özgün diskten çıkarılmış 36 native LyN locale üyesindeki yalnız doğrulanmış save/sistem ve üç arayüz nesnesi grubunu eşler: FR, EN, DA, DE, IT, ES, SV, NO, RO. Her grubun benzersiz native 32 bit mesaj anahtarı vektörü aynı; 67 sistem + üç kez 184 arayüz = 619 grup/anahtar, 5.571 fiziksel özgün arayüz kaydı. NL/JP kaynak grubu yoktur; üç 184 arayüz kopyası ayrı tutulur. Güncel TR sütunu yalnız mevcut yamanın aynı doğrulanmış arayüz nesnesinden alınır. Başka nesnelerin (şarkı/lyrics/kredi/eğitim/hikâye) metin havuzu açılmamış ve karşılaştırmaya eklenmemiştir; ses/video/müzik dosyaları okunmamıştır.

`ceviri/dil_karsilastirma_fiziksel.csv` gerçek native üye adı, nesne indeksi/ID, key ve ordinal, 20 byte kayıt metadata, UTF-16LE NUL dahil uzunluk, gerçek byte offset, kontrol etiketlerinin byte konumu/hex değeri ile seçili metni kayıpsız korur. Her seçili özgün UI nesnesi byte-exact yeniden kurulmuştur. `ceviri/dil_kaynaklari.json` 36 önceden çıkarılmış özgün üyenin SHA-256 ve seçili nesne kaynak kanıtını içerir. 32 değişmemiş kaynak üye mevcut BF'deki eş native üyeyle byte-byte aynıdır; dört yama hedefi için önceden çıkarılmış özgün üyeler kaynak olarak kullanılır. 834 MB özgün EXP2.bf geçici kaynakta yoktur ve bu denetimde bütün arşiv yeniden kopyalanmamıştır. Bu nedenle eski tam BF doğrulayıcısı değil, seçili native kaynak denetimi çalıştırılmıştır. Önceki canonical, dört yama dosyası/XML ve fontlar byte-byte değişmedi.

`python -X utf8 -B araclar/dil_karsilastirma.py --export --check` daha önce seçmeli çıkarılmış özgün LyN üyeleriyle olağan UI tablosunu üretir ve doğrular; `--check` salt okunur denetimdir.

31.12.2026: üç BRFNT, 18 gerçek native I4 maskesi ve source/donor/metric/ROI, yeniden kullanılan eski CMAP kayıtları `varliklar/font_cells` altında. Varsayılan üretici kaydedilmiş maskeleri kullanır; üç önceki font çıktısı birebir.


### Dolphin 2612 açılış testi

ABE kök nesnesinin uzunluk alanları Türkçe dize havuzundan hesaplanır. Dolphin 2612 dil seçimi Türkçe. Türkçe menüler için sol üstteki İngilizce seçeneğini kullanın. Tüm bölümler ve gerçek Wii test edilmedi.
