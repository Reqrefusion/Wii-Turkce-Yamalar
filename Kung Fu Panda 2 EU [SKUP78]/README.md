# Kung Fu Panda 2 Türkçe Yama — SKUP78 (PAL)

## Kapsam

- Durum: Kısmi — oyun metinleri, fontlar ve HOME menüsü doğrulandı; varsa oyun içindeki diğer gömülü grafik yazılar ayrıca incelenecek.

- İngilizce dil seçeneğinin oyun içi altyazıları, konuşmaları, menüleri, görev metinleri, eğitimler, uyarıları, hatıraları ve jenerik rolleri çevrilmiştir. Orijinal İngilizce metin, aynı anahtara sahip Fransızca ve Almanca metinle karşılaştırılabilecek şekilde CSV'de saklanır.
- 2.617 farklı metin ve 2.905 gerçek oyun içi metin kullanımı; 15 native Lua metin kaynağı.
- Özgün Lua kodu, kayıt adları, sıralama, metin dışı alanlar, kaçış dizileri, düğme belirteçleri, özel adlar ve kredi/jenerik sayısal kimlikleri korunur.
- RES arşivi 32 bayt hizalıdır. Dizin kayıtları ile iç indeksin 2.538 göreli kaynağa işaret eden adresleri yeniden hesaplanır. Yalnız Lua metin üyeleri değiştirilir; ses ile ilgili tüm 2.523 kaynak üyesi, diğer dillerin dosyaları, sesler ve video/müzik varlıkları aynen korunur. Değişiklik yapılmadan yeniden paketleme orijinal dosya ile bayt düzeyinde eşleşir.
- Türkçe font desteği hem native kaynaklardaki bitmap glifleri hem de Scaleform CFX vektör glifleri için hazırlanmıştır.
- Fiziksel Wii/Dolphin üzerinde oyun içi test yapılmamıştır.

## Yeniden üretim

Oyun klasöründen PowerShell ile çalıştırılır. Kaynak WBFS yalnızca okunur; E: sürücüsüne yazılmaz.

```powershell
$repo = (Resolve-Path ..).Path
$src = "$env:LOCALAPPDATA\Temp\opencode\wii\SKUP78\kaynak"
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\Kung Fu Panda 2 EU [SKUP78]\SKUP78.wbfs' --dest $src --overwrite --psel DATA --files '+*loc/eng.res' --files '+*loc/fre.res' --files '+*loc/ger.res' --files '+*fonts_embedded.res' --files '+*interface.res' --files '+*fonts_eng_p.gfx' --files '+*fonts_eng_ptemp.gfx' --files '+*gfxfontlib.gfx' --files '+*wiihomebutton.res' --files '+*wiihomebutton_eng.res' --files '+*fst.bin'
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\Kung Fu Panda 2 EU [SKUP78]\SKUP78.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\SKUP78\extra" --overwrite --psel DATA --files '+*loc/eng/levels/legal.res'
python -B araclar/yama_uret.py --source "$src\files"
python -B araclar/dogrula.py --source "$src\files"
```

Özgün metin kaynağı ve CSV'nin karşılaştırması, native dizin/pointer denetimi, Lua sözdizimi ve denetim kodları, glifler ve FST dosya yolları bağımsız doğrulanır.
## Doğrulama sonucu

**HATA 0:** 2.617 benzersiz kayıt incelendi; 2.272 kayıt Türkçeleştirildi, 2.528 native metin kullanımı değişti. 15 Lua kaynağındaki tüm 2.905 metin kullanımı yeniden okunup kaynakla karşılaştırıldı. Diğer 2.523 arşiv üyesi değişmedi. 18 gerçek bitmap glifi ve 57 gerçek vektör glifi eklendi; mevcut eksiksiz Scaleform fontlarına dokunulmadı. Arayüz fontu için 318 kaynak içi adres, aynı hedef kaynağa ve aynı iç konuma işaret ettiğinden doğrulandı.

Toplam yama: 2.382.121 bayt, yedi gerçek FST dosyası:

| Dosya | Bayt | SHA256 |
|---|---:|---|
| loc/eng.res | 936120 | 664fbf7cb5232828e8fe5ac17041fed0d12da6c84113216106253739da1ed744 |
| fonts_embedded.res | 82840 | 4af804690d1d225b89985c1360e515db887e8a8790142915e0b059b7056ea2bf |
| interface.res | 228864 | 68a56819f2430fbc5d67f57db4ba6d4fd924fa811f283c9aed690b0ccf63d237 |
| scaleform/fonts_eng_ptemp.gfx | 111337 | 7ea9ae0fa1b302d7a83acf9a80a6b3234f34308e3838b8fb70b7fa544b130fb9 |
| scaleform/gfxfontlib.gfx | 81600 | 8a1c59ab2cfb99b94556a1cc9eb0b99f6273bea8c40ff58f59c8b6f7caad4c15 |
| wiihomebutton.res | 442328 | f63c6e650ee2657222b501cb65e3e39718e522e4646786309244659f655320df |
| wiihomebutton_eng.res | 499032 | 9576b210e01df29a2d74c0cc8da283430b735c803095bb355ff0d2a8778f5635 |

HOME: 8 İngilizce metin alanı ve 14 yerel I4 grafik etiketi Türkçe. RFNT fontuna 13 gerçek glif eklendi, 108 eski glif aynen korundu (14 sayfa → 16 sayfa). 4 oyuncu simgesi, diğer dillerin CSV sütunları, ses kaynakları ve diğer HOME arşiv üyeleri değişmedi; 14 RES göreli adresi ve 64 baytlık RAW başlıkları bağımsız denetimden geçti. HOME dahil HATA 0.

## 29.12.2026: Yerel yasal bilgilendirme

Diskteki /loc/eng/levels/legal.res içinde iki ayrı lisans bildirimi yerel 512×512 CI8 dokularıdır. Her iki İngilizce metin Türkçeleştirildi; tüm şirket/marka adları, telif yılları ve hak sahipliği bilgileri korundu. Özgün Scaleform ve FMOD logoları, metin bölgesi dışındaki piksel indeksleri, 64 renk paleti, başlık/dizin/adres bilgileri ve dosya uzunluğu birebir. 92.801 native piksel indeksi değişti. Eski yedi yama çıktısının SHA256 değerleri değişmedi; sekiz FST hedefi 2.907.209 bayt. HATA 0.

21 İngilizce seviye RES arşivinde ek Lua metin kaynağı yok; yasal bildirim dışındakiler raw/wave kaynakları olduğundan değişmedi. Wii arayüzüne ait 246 DDS ve 180 TGA görsel ön izlemesi incelendi: ayrı İngilizce raster etiket bulunmadı. Wii GFX metin alanlarının yerelleştirme içeriği mevcut Lua kaynaklarıyla bağlantılı, boş/dinamik alanlar dışındaki görsel sanat değiştirilmedi. Fiziksel cihaz testi yapılmadı.

Ek kaynak çıkarma (üretmeden önce):
```powershell
& "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\Kung Fu Panda 2 EU [SKUP78]\SKUP78.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\SKUP78\extra" --overwrite --psel DATA --files '+*loc/eng/levels/legal.res'
```

Düzenlenebilir çeviri: ceviri/legal.csv.


## 30.12.2026: Wii başlangıç güvenlik ekranları

- Wiistartup.res içindeki 44 yerel CI8 yüzeyden strap/strapb ve uDraw GameTablet uyarılarının İngilizce normal/geniş kopyaları (6 gerçek yüzey, 3 ekran türü; 12 yazı bölgesi) yerelleştirildi. Strap ve strapb normal/geniş atlas piksel alanları ve paletleri kaynakta birebir; geniş tablet gerçek 853×480 / normal 640×480. 146.414 fiziksel piksel indeksi değişti. Nintendo markası, denetleyici/el/tablet çizimleri, oklar, uyarı resimleri, doku başlıkları, özgün renk paletleri, tüm adresler, geniş tabletin gizli dolgu sütunları ve hedef dışındaki tüm pikseller aynen. 38 diğer yüzey (diğer diller ve iki İngilizce Nunchuk geliştirme PLACEHOLDER görseli dahil) ile arşivin diğer tüm baytları korundu. Ses, müzik ve video değiştirilmedi.
- ceviri/startup.csv düzenlenebilir EN/TR ve yerel bölge bilgisi; araclar/startup_native.py ve araclar/startup_dogrula.py tam üretim ve bağımsız doğrulamaya bağlı. Kaynak olarak yalnız wiistartup.res şu geçici klasöre seçmeli çıkarılır: opencode/wii/SKUP78/startup-ui-source/files. Kaynak SHA256 78e514002b677995de53db0e52c43c6ad53760c93750f8be97c45722f1bf3088. Yeni FST dosyası 14.268.808 bayt, SHA256 ddce6ed7e7e146f2991ee04133608709c619b7c5c09a744fb1567ed39fc5d605. Önceki sekiz disk hedefi ve XML öznitelikleri Git HEAD ile birebir; toplam dokuz hedef, 17.176.017 bayt, HATA 0. Tam cihaz/Dolphin testi yapılmadı.
- Ek inceleme: 6 yükleme ekranı resim/logo; değiştirilmesi gereken ayrı metin yok. 108 Scaleform GFX kaynağından ortak ve Wii menülerindeki anahtarlar/dinamik alanlar incelendi; diğer platform varlıkları ve doğrulanmamış varsayılan taslak metinler değiştirilmedi.

Ek kaynak çıkarma:

    & "$repo\araclar\wit\wit.exe" extract 'E:\wbfs\Kung Fu Panda 2 EU [SKUP78]\SKUP78.wbfs' --dest "$env:LOCALAPPDATA\Temp\opencode\wii\SKUP78\startup-ui-source" --overwrite --psel DATA --files '+*files/wiistartup.res'

## 30.12.2026 İngilizce yerel menü redaksiyonu

- Kaynak FR/DE karşılıklarıyla 19 normal menü ve Wii kayıt bildirim metni düzeltildi (sec_menu ve sec_trc, 19 fiziksel kayıt; seslendirme, kayıt alanı, SD kart, kumanda bağlantısı). Önceki yamanın diğer 2886 fiziksel metin değeri, kaçışları, Lua sözdizimi ve metadata aynen; kaynak 2523 metin dışı arşiv üyesi değiştirilmedi.
- `python -X utf8 -B araclar/yama_uret.py --text-only` yalnız loc/eng.res üretir; gerçek 8 diğer FST dosyası, XML, fontlar, yasal/başlangıç ekranı ve HOME korunur. loc/eng.res 936120 bayt, SHA256 585e0ff9ae5c407092a9bcedff6e3d6a66c5276b6e77fb74c99639b7d732535d. 9 FST 17.176.017 bayt; 2617 tekil, 2905 fiziksel, 2528 kaynak-farklı kullanım (2272 benzersiz). Bağımsız HATA 0; cihaz testi yapılmadı.

## 31.12.2026 Diyalog ve genel arayüz redaksiyonu

- Özgün EN/FR/DE aynı anahtar kaynakları karşılaştırılarak 59 tekil/63 fiziksel doğal Türkçe düzeltme yapıldı (sec_dialog, sec_menu, sec_trc). Bozuk dil bilgisi, çeviri kalıpları, deyimler, hitap ve anlatım düzeltildi. Önceki 2842 fiziksel metin değeri, kaynak Lua sözdizimi, kaçışlar, tüm metin dışı kaynaklar, diğer sekiz yama ve XML aynen korundu.
- loc/eng.res 936280 bayt, SHA256 8633344ed37c74d72cc5495eddbda7f711b41e287ef6685dc92978980c237a49; 9 FST 17176177 bayt. `--text-only` ile yeniden üretim birebir; bağımsız doğrulama HATA 0. Cihaz testi yapılmadı.

## 31.12.2026 Native yazı ve glif düzenleme girdileri

- `varliklar/native/`: 18 gerçek CI4 glif, 57 CFX DefineFont3 vektör glifi (45 native Trajan/Impact şekli + diakritik, 12 eksiksiz kaynak Hayate/Adams glif kopyası), 13 HOME I4 glifi, 14 HOME I4 etiket ROI, 2 CI8 yasal metin ve 12 CI8 başlangıç metin ROI. Vektör JSON dosyaları düzenlenebilir L/Q konturları, dolgu, ilerleme ve native sınırları içerir. Kontur değişmediğinde orijinal bit kodlaması korunur. PNG L değeri gerçek palet/I4 indeksi olup ekranda görülen gri ton değildir.
- `plan.json` kaynak font/şekil, donor glif, native metrik/ROI, palet/başlık ve eski maske SHA256 bilgilerini tutar. HOME 13 glifinin önceden Arial ile üretilmiş gerçek native örneği kaydedildi; kaynak fonttan türetilmiş gibi gösterilmez. Orijinal tam atlaslar, medya ve yama dosyaları değiştirilmedi. Tam kaynak Hayate/Adams fontlarında hedef 15 karakterin hiçbiri boş/placeholder değil; İngilizce Nunchuk geliştirme placeholder görselleri korunur.
- Varsayılan üretici kayıtlı glif ve grafik girdilerini doğrudan okur. `python -B araclar/native_varliklar.py --check`: 9 önceki FST / 17.176.177 bayt birebir; bağımsız `dogrula.py` HATA 0, cihaz testi yapılmadı. `--export` açıkça mevcut yamadan girdileri yeniden çıkarır ve önceki düzenlemeleri değiştirebileceği için yalnız gerektiğinde kullanılır.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/metin.csv` eski 9 numaralı yapay parçanın 2.617 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.
