# Alvin and the Chipmunks: The Squeakquel Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Alvin and the Chipmunks: The Squeakquel |
| Title ID | `SAVX5G` |
| Bölge | EURO |
| WBFS klasörü | `Alvin and the Chipmunks - The Squeakquel [SAVX5G]` |
| Kaynak imaj | `E:\wbfs\Alvin and the Chipmunks - The Squeakquel [SAVX5G]\SAVX5G.wbfs` (820 MiB) |
| Veri dosyası sayısı | 3844 |
| Durum | Planlandı — dosya taraması yapıldı, ayrıntılı inceleme bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 11, metin (txt/xml/json/ini): 3, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/SAVX5G.txt`](../raporlar/dosya-listeleri/SAVX5G.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SAVX5G.xml` ve `riivolution/SAVX5G/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Çalışma notları

- EURO İngilizce/UK Lua metinleri: 852 kayıt incelendi. 699 kayıt Türkçe kapsamına alındı, 697 metin değişti; 153 kapsam dışı platform şablonu/orijinal kayıt korundu. Fransızca ve Almanca tablolar değiştirilmedi.
- SumoTool İngilizce arayüz arşivleri: 94 DAT/REL çifti incelendi; 352 ayrı metin, 732 metin kaydı. 207 ayrı metin çevrildi ve 467 kayıt değişti. Şarkı adları, kredi/yasal bilgiler, yer tutucu ve kullanılmayan metinler korundu.
- 68 bitmap font tablosuna 408 yeni Türkçe glif eklendi. Eski glif kayıtları ve doku verileri korundu, tüm Türkçe harflerin varlığı ve yeni gliflerin saydamlık pikselleri doğrulandı.
- Riivolution yaması, orijinal FST yollarında language.lua ve 20 İngilizce UI DAT dosyasını değiştirir; REL dosyaları, müzik, ses ve nota verileri değiştirilmez.
- Orijinal kaynaklar yama deposuna eklenmez. Kendi WBFS dosyanızdan WIT ile language.lua ve Platform/Wii/SumoTool/*/*_EN.dat, *_EN.rel dosyalarını geçici klasöre çıkarın. Kaynak kartı/oyun imajı değişmez.
- Üretim: python -B araclar/yama_uret.py --source <language.lua> --ui-source <SumoTool klasörü>. Var olan farklı üretilmiş dosyaları yenilemek için açıkça --overwrite ekleyin.
- Doğrulama: python -B araclar/dogrula.py --source <language.lua> --ui-source <SumoTool klasörü>. Kaynak SHA256, Lua sırası/kaçış dizileri, metin kimlikleri, UTF-8, font atlasları, REL konumları ve XML eşlemeleri ayrı ayrı kontrol edilir.
- Cihaz/emülatör testi yapılmadı. Oyun içi görüntü, metin sığması ve oynanış doğrulaması henüz bekliyor.

## Kaynak dil ve düzenlenebilir bitmap glif arşivi

- `ceviri/dil_lua_karsilastirma.csv`: 321 mevcut sıradan UI anahtarı × dört gerçek Lua tablosu (English, English_UK, French, German), 1.284 kaynak/eksik kayıt; Lua değişmez anahtarı, kaynak bayt konumu, kaçış belirteçleri ve UTF-8 literal baytları. 309 eksik anahtar ve 5 farklı kontrol dizisi açık işaretli.
- `ceviri/dil_ui_karsilastirma.csv`: 466 sıradan İngilizce UI TEXT kaydı × yedi gerçek Wii DAT dil/region ek adı EN/FR/GE/IT/SP/US/JP; 3.262 kayıt. Native TEXT chunk + hash tekil eşleşmesi; 3.095 kesin eşleşme, 153 eksik FST dosyası ve 14 belirsiz anahtar. Özgün bayt konumu, ham UTF-8 ve dosya SHA korunur. Şarkı sözleri, şarkı adları, müzik/ses, animatik/interstitial hikâye metinleri ve diğer kapsam dışı kayıtlar eklenmedi.
- `ceviri/dil_kaynaklari.json` FST seçimlerini, gerçek kaynak dosyalarını, SHA256 ve eksikleri saklar. `python -B araclar/dil_karsilastirma.py --extract --export` yalnız seçilmiş özgün UI DAT dosyalarını oyun-özel geçici klasöre çıkarır; `--check` aynı kaynaklarla tabloları doğrular.
- `varliklar/glifler/`: 408 yeni bitmap glifin düzenlenebilir, native sıkıştırma öncesi RGBA çalışma maskesi ve sıkıştırılmış yamanın çözümlenen native RGBA rasterı; 38 PNG + JSON manifest. 4 bit alfa 0–15 → 0–255 (×17) kayıpsız; kaynak glif/cedilla metrikleri, hedef kayıt, çalışma sheet koordinatı ve her rasterın SHA256 değeri saklı. `python -B araclar/glif_varliklari.py --export` arşivi yerel kaynak ve mevcut yama ile yeniden oluşturur; `--check` raster, metrik ve yama byte eşitliğini denetler. Orijinal tam atlaslar/arşivler depoya eklenmez.
- Mevcut EN/TR ve Riivolution yaması değiştirilmedi; cihaz testi bekliyor.

- Glifleri güncelleme: `*_calisma.png` dosyalarında yalnız manifestteki ilgili glif dikdörtgenlerini düzenleyin; boyut/koordinatlar ve 4 bit alfa çarpanları değiştirilmemeli. `ui_uret.py` ve `yama_uret.py` artık bu düzenlenebilir maskeleri doğrudan native üretime alır. Kaynak DAT ve özgün temel glif SHA, hedef native metrikler, hücre sınırları doğrulanır; hücrelerin dışındaki değişiklikler reddedilir. `python -B araclar/glif_girdi.py --check` mevcut yamayı girdilerden byte eşit yeniden üretir, özgün atlas/metric/eklenen atlas dış alanını ayrıca doğrular. `glif_varliklari.py --check` değişiklik öncesi orijinal referans arşivi içindir; `--export` düzenlenmiş mevcut dosyaların üzerine yazmaz. Bellek içi deneme: ilk glif maskesindeki düzenleme native alfa alanında yalnız ilgili ROI'yi değiştirdi (43 piksel); FONT kayıtları aynı kaldı.

