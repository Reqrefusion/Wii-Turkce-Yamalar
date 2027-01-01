# Just Dance Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Just Dance |
| Title ID | `SDNP41` |
| Bölge | PAL |
| WBFS klasörü | `Just Dance [SDNP41]` |
| Kaynak imaj | `E:\wbfs\Just Dance [SDNP41]\SDNP41.wbfs` (4222 MiB) |
| Veri dosyası sayısı | 1205 |
| Durum | Kısmi — HOME menüsü Türkçe, ana oyun menüleri ve fontları araştırılıyor. |
| Aday dosyalar | U8 arşivi (.arc): 11, metin (txt/xml/json/ini): 4, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SDNP41.txt`](../raporlar/dosya-listeleri/SDNP41.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SDNP41.xml` ve `riivolution/SDNP41/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

Native Ubisoft BIG arşivi ve HOME menüsü çözüldü; kaynak E: salt okunur.

## HOME menüsü doğrulanmış kapsam

- Kullanıcının yerel WBFS kaynağından yalnız gerekli üç HOME dosyası ve FST çıkarıldı. 8 İngilizce CSV alanı çevrildi, 14 native I4 TPL grafik etiketi, 13 gerçek RFNT glifi eklendi. 4 oyuncu simgesi, diğer diller, özgün font glifleri ve metrikleri aynen.
- `araclar/yama_uret.py` ve bağımsız `dogrula.py`: HATA 0, 3 gerçek FST hedefi, 506.508 bayt. Kaynak yolu `%LOCALAPPDATA%/Temp/opencode/wii/SDNP41/kaynak`.
- Ana `WD_bin_wii.bf` Ubisoft BIG arşivi (24 üye): gerçek UTF-16LE byte uzunluk önekli TextPackages 215 İngilizce menü/eğitim/sistem kaydı incelendi, 208 değişiklik ve 7 sabit sayı/marka/boşluk. 8 diğer dil kolonu ve padding/HTML/LF/düğme belirteçleri aynen. FlashPackages 69 CLIP içinde 13 görünür GFX etiketi; üç native DefineFont3 yüzüne 18 gerçek Türkçe glif kaynak eş yüzlerden eklendi (484 özgün glif/yüz, her yüz 12/12 TR). 65 CLIP ve 22 BIG üyesi aynen; yerel TOC/uzunluklar doğru yeniden üretildi. Arşiv 19.966.204 B (+677), 4 FST toplam 20.472.712 B, bağımsız HATA 0. Şarkı adları, müzik, dans videosu, görsel ve diğer diller değişmedi. Dolphin/fiziksel Wii testi yapılmadı.

Wii güvenlik ekranları: 4 yerel RGB5A3 ekran (A0/A7,16:9/4:3),8 metin alanı,84.008 piksel; 8 FST23.345.288B. Eski 4 yama byte-exact, tam HATA 0. Artwork, kontrol ikonları, diğer diller ve müzik/ses değişmedi.

## Native menü etiketleri ek kapsam

- 12 CLIP içindeki 69 fiziksel/25 tekil gerçek arayüz varsayılan etiketi `ceviri/gfx_menu.csv` ile Türkçeleştirildi: başlatma, zorluk seviyesi, profil, puan/sıralama, menü seçenekleri, sağ/sol el, önceki/sonraki, oyuncu ve kalan süre. Kaynak EN/FR metni, CLIP/etiket SHA256 koruması ve tüm HTML etiketleri korunur. Bunlar kaynak varsayılan değerleridir; çalışma zamanında bazılarının yerel ID tablosuyla değiştirildiği veya kullanılmadığı olasılığı bulunduğundan cihaz kapsamı ayrıca denenmelidir.
- Native CLIP v3 GFX'in önceki doku/bağımlılık tablolarını içeren öneki byte-exact kalır; sadece GFX uzunluğu ve hedef DefineEditText alanları değişir. Mevcut üç İngilizce paylaşılan fontun 12/12 Türkçe glifleri ve kaynak doğru font ölçüleriyle her yeni etiketin genişliği denetlenir. Diğer fontlar (Japonca, düşük kapsamlı özel görsel karakter fontları), şarkı/klip adları, sanatçılar, sözler, koreografi, ses ve video, diğer dil tabloları ve görsel veriler aynen.
- Önceki 13 GFX etiketi, 18 glif ve 215 TextPackages kaydı birebir korunur; 82 GFX etiketi/15 CLIP, 53 CLIP ve 22 BIG kaydı aynen. Önceki yamaya göre yalnız bu 12 CLIP değişir, diğer 57 CLIP ve yedi ayrı HOME/STRAP hedefi byte-exact. Son BF 19.966.189 B (-15), SHA256 `3227ae99c324fb089afe3f9f4f3037e281bc8e653874d84163167c4cc1ce2740`; 8 FST 23.345.273 B. Tam üretim `yama_uret.py`, bağımsız `dogrula.py` HATA 0. Wii/Dolphin testi yapılmadı.

30.12.2026: 21 EN/FR/ES/IT source karşılaştırmalı UI/system/score redaksiyon. 215 native TextPackage record source ID/SHA, 208 EN changed/7 invariant, şarkı/sanatçı/kredi kişi metadata satırı yok, Credits yalnız UI title, ALT10 untouched. 22 BIG member Sound/DS_SND/DS_SFX and all media source exact,53 other CLIP,8 language, actual songs/lyrics/choreo/video source untouched. 1 BF19966207B, prior7 FST exact;8 FST23345291B HATA0, 18 glyph/82 GFX/HOME/strap. Cihaz testi yok.

31.12.2026: 22 EN/FR/ES/IT kaynak karşılaştırmalı gündelik menü, skor, eğitim ve kayıt uyarısı redaksiyonu (`ceviri/ana_metin.csv`; native TextPackages). Ana oyun modu/kayıt/eğitim açıklamaları doğal Türkçeye uyarlandı; ana arşivin diğer 23 üyesi, sekiz diğer dil, belirteçler, tüm GFX/18 glif/82 etiket ve yedi HOME/STRAP çıktısı önceki yamayla byte-exact. Şarkı adları, sanatçılar, sözler, kredi, koreografi, ses ve video değiştirilmedi. BF 19.966.295 B, SHA256 `b1990be8c20ec212123df606f72c58b4e2ff2f5ae2dc359fb0fa922735bcc16f`; 8 FST 23.345.379 B; `yama_uret.py` + bağımsız `dogrula.py` HATA 0. Cihaz/Dolphin testi yok.

## Özgün native dil karşılaştırması (31.12.2026)

ceviri/dil_karsilastirma.csv gerçek WD_bin_wii.bf içindeki yalnız TextPackages.bin üyesinin 215 benzersiz native ID kaydını karşılaştırır. Dokuz kaynak metin kolonu vardır; gerçek explicit dil ID alanı yoktur, native alan indisleri kullanılır. Sıradan UI kaynak sözcüklerinden alan 1 EN, 2 FR, 3 ES, 4 IT, 5 DE, 6 ve 8 EN kaynak varyantı doğrulanır (bölge adı varsayılmaz). Alan 7 ve 9 bütün 215 kayıtta yalnız bir boşluk karakteri içerir; bilinmeyen dil adı verilmez, bağımsız atanmamış kaynak kolonu olarak korunur. Her gerçek source ve mevcut Türkçe kolon sonucu ayrı tutulur.

ceviri/dil_karsilastirma_fiziksel.csv 2.150 fiziksel (215 ID + 1.935 metin) alanın özgün u16 byte uzunluğu, UTF-16LE ham veri ve NUL padding sayıları, native alan/byte ofseti ve kontrol marker konum/hex verisini saklar. ceviri/dil_kaynaklari.json kaynak FST SHA, gerçek BIG TOC metadata, selected member SHA/header/footer ve sıradan UI dil kanıtlarını içerir. Native TextPackages üyesi saved fiziksel verilerden tamamen byte-byte yeniden kurulur; araç yalnız BIG TOC ve gerçek metin üyesini okur, diğer arşiv içeriğini çıkarmayı gerektirmez.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur. 8 yama, XML ve canonical CSV SHA256 birebir. Şarkı, sanatçı, kredi, sȩz, koreografi, ses/müzik/video veya başka medya üyesi okunup çıkarılmadı/değiştirilmedi.


### Düzenlenebilir gerçek native vektör ve bitmap varlıkları (31.12.2026)

varliklar/gfx_native/ altında üç gerçek DefineFont3 yüzünün 18 eksik Türkçe native SHAPE vektör kaydı, ikili .shape veri dosyası, source glyph donor tag SHA, gerçek advance/bounds ve font metric baytları saklanır. Bunlar raster resim veya varsayımsal çizim değildir; kaynak gfxfontlib yüzünden mevcut yamaya birebir kopyalanan gerçek native bitstream'dir. Önceden bulunan 484 glif/yüz korunur. 82 DefineEditText alanında CLIP/karakter kimliği, source tag SHA, native layout/flag/field öneki, özgün ve mevcut TR UTF-8 NUL-sonlu değerler planda bulunur. Normal üretici saved shape kayıtlarını ve mevcut düzenlenebilir GFX CSV etiketlerini native yerleşime uygular.

varliklar/sdk_native/ içinde 13 gerçek HOME RFNT glif ve 14 I4 etiket maskesi, dört fiziksel RGB5A3 strap ekrandaki sekiz gerçek metin ROI'nin 16-bit native kelime PNG'si (dört benzersiz kopya) saklanır. Kaynak SHA/ROI/metric ve çıktı değerleri doğrulanır; orijinal resimler, müzik/ses, şarkı adları/sözleri, video ve medya kopyalanmaz veya düzenlenmez.

python -B araclar/vector_assets.py, python -B araclar/sdk_assets.py, python -B araclar/yama_uret.py --check ve python -B araclar/dogrula.py HATA 0. Yazmadan tam sekiz mevcut payload ve XML byte-birebir; BF 19.966.295 B, toplam 23.345.379 B. Canonical çeviri ve mevcut yama değişmedi. Cihaz/Dolphin testi yapılmadı.
