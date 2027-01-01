# The Legend of Zelda: Skyward Sword Türkçe yama

## PAL sürümü için güncel kapsam

İngilizce (en_GB) seçilmelidir. Güncel paket 23 tam dosya ile klavye için toplam 98 baytlık 7 aralık içerir. 80 ana MSBT’ye ek olarak 25 arayüz MSBT’si ceviri/msbt/SOUP01_layout.csv üzerinden üretilir. Başlık fontu special_00.brfnt dahil üç font denetlenir. Ana kaynakların yanında EU/Layout, SKB/sofkeybd.arc ve rels.arc içindeki klavye modülü gerekir. Üretici eksik ek girdileri özgün PAL diskinden alır. MotionPlus eğitim oynatıcısı, HOME ve videolara gömülü yazılar bu kapsamın dışındadır.




<!-- OTOMATİK:BASLANGIC -->

| Alan | Değer |

|---|---|

| Oyun | The Legend of Zelda: Skyward Sword |

| Title ID | `SOUP01` |

| Bölge | PAL |

| WBFS klasörü | `The Legend of Zelda Skyward Sword [SOUP01]` |

| Durum | Tamamlandı — 7707/7707 kayıt tek tek redakte edildi; 6962 dolu metin, 745 özgün boş kayıt; 80 MSBT ve Türkçe fontlarla Riivolution yaması hazır. |

<!-- OTOMATİK:SON -->



- **Metin:** `files/EU/Object/en_GB/` altındaki 6 U8 arşivinde (`0-Common` … `5-CenterField`) 80 `.msbt` dosyası; 7707 kayıt tek tek incelendi, 6962 dolu kayıt, 745 özgün boş kayıt; kaynakla karşılaştırmada 6830 farklı kayıt (özel adlar ve efektler özgün tutuldu).

- **Font:** `files/EU/Font/en_GB/normal_00.brfnt` ve `normal_02.brfnt` (I4); `ğ, Ğ, ı, İ, ş, Ş` eklendi, `ç, ö, ü, Ç, Ö, Ü` zaten vardı.

- **Yama:** `yama/riivolution/SOUP01.xml` + 6 arşiv + 2 font = **8 dosya, 2.955.780 bayt** (XML hariç).

- **Doğrulama:** 80 MSBT kaynak ve üretilen metinleri tek tek karşılaştırıldı; kontrol etiketleri sırası ve görünür satır sonları korundu, 85 metin dışı dosya özgün baytlarıyla aynı; iki fontta 12 Türkçe harf mevcut ve özgün ASCII glifleri korunmuş; tüm görünür karakterler font kümesinde yer alır. İkinci üretimde XML dahil 9 dosyanın SHA-256 değerleri aynıdır. HATA 0.

- **Test edilmedi** (Dolphin/gerçek cihaz).



## Yeniden üretim ve doğrulama

- Yerel orijinal imajdan WIT ile altı İngilizce Object arşivini ve iki fontu %TEMP%/opencode/wii/SOUP01/kaynak/DATA/files/EU ağacına salt okunur çıkar.
- python -B araclar/yama_uret.py: özgün MSBT metnini, CSV kaynak satırını, kontrol sırasını, satır sonlarını ve kaynak SHA-256 değerini denetleyerek yama üretir.
- python -B araclar/dogrula.py: gerçek disk yolunu, tüm MSBT kayıtlarını, TXT2 dışı bölümleri, metin dışı varlıkları ve fontları bağımsız doğrular.
- araclar/redaksiyon_birlestir.py: ayrı inceleme parçalarını özgün kaynak sütunları ve önceki TR SHA-256 ile karşılaştırır; yalnızca tam aralık doğrulanırsa ana CSV'ye atomik olarak birleştirir.


28.12.2026: Kullanıcının 403 Türkçe metin düzenlemesi işlendi; 29 satırdaki native MSBT kontrol sırası veya satır sonu uyumsuzluğu Türkçe anlam korunarak düzeltildi. 7.707 kayıt, 80 MSBT, 85 değişmeyen diğer varlık, 2 BRFNT, 8 dosya/2.954.948 bayt; HATA 0.

## Kaynak dil karşılaştırması (31.12.2026)

Orijinal PAL FST’de en_GB, fr_FR, de_DE, it_IT, es_ES dillerinin her biri altı `EU/Object/<dil>/*.arc` içerir; NL yoktur. 80 MSBT/7.707 kaydın tamamı gerçek U8 arşiv, üye yolu, label ve native indeksle dört diğer dilde eşleşmiştir (745 özgün boş satır her dilde aynen). `ceviri/dil_karsilastirma.csv` EN ve dört kaynak dilde 30.828 ek değer saklar, her metin kendi ham MSBT kontrol baytlarına kayıpsız dönüştürülebilir. Ana `ceviri/msbt/SOUP01.csv` ve EN/TR düzenleme/üretim akışı byte-exact kaldı; mevcut redaksiyon aracı üç ana sütunu beklediğinden karşılaştırma ayrı dosyada tutulur. Yerel orijinal WBFS’den WIT ile sadece dört dilin altı Object ARC dosyasını `%LOCALAPPDATA%/Temp/opencode/wii/SOUP01/locale_source/files/EU/Object` altına çıkartın (ör. `--psel DATA --files +*/EU/Object/fr_FR/0-Common.arc`). `python -B araclar/dil_karsilastirma.py --write` yeniden üretir, `python -B araclar/dil_karsilastirma.py` kaynak ve kayıtları bağımsız denetler. Tam yama denetimi HATA 0, önceki 8 FST + XML SHA-256 birebir; diğer yerel kaynak ve yama dosyaları değiştirilmedi.

## Editable RFNT font glyphs

`varliklar/fonts/` contains twelve native I4 grayscale PNG masks (6 each, 34x40 and 28x34) and a source-proven `glyph_plan.json`. It records original/source slot and donor metrics and pixel SHA-256, native CMAP additions/removals/remaps, TGLP layout, glyph coordinates, and the baseline digest outside the editable pixels. `yama_uret.py` uses these editable masks directly; `font_dogrula.py` independently checks native pixel data and all other bytes. No original atlas is copied.

### Çok dilli Türkçe redaksiyon (31.12.2026)

42 doğallık/anlam düzeltmesi (Skyloft kasaba 7, dükkân 6, Zelda 11, falcı 13, arkadaş 4 ve sistem 1) `ceviri/msbt/SOUP01.csv` içinde yalnız TR alanına uygulandı. Gerçek EN/FR/DE/IT/ES metinleri ARC, MSBT, label ve native indeksle eşleştirilerek karşılaştırıldı; 7.707 anahtar ve 30.828 diğer dil değeri tekrar bağımsız doğrulandı. Kontrol kodları ve fiziksel satır sonları aynı. Yalnız `0-Common.arc` ve `1-Town.arc` içindeki 6 MSBT üyesi/42 fiziksel metin değişti; diğer 7 çıktı/XML byte-exact. Geçici üretimde ve yayın sonrası tam bağımsız HATA 0: 7.707 kayıt, 80 MSBT, 85 metin dışı varlık, 2 font ve 8 FST/2.954.852 B. Cihaz testi yapılmadı.
