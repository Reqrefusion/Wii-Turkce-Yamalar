# NFS: Hot Pursuit (Wii) Türkçe yama

- **Metin:** `files/Data/Localisation/nfs_n2wii_hal.XLC` (XGSL): 1273 satır × (anahtar + 7 dil kolonu; 1. kolon İngilizce). 867 dolu TR hücresinden 676 tanesi İngilizce kaynaktan farklıdır; 191 tanesi değişmeyen özel isim/marka veya aynı yazılan ifadelerdir. 406 boş TR hücresi kaynak korunumu veya İngilizce geri dönüşü kullanır. 7 dil kolonunda yerel müzik metadata/jenerik kayıtları özgün değerle, arayüz metinleri Türkçe ile doldurulur; kolon boyları ve dosya boyu güncellendi. `U+200B` kirliliği temizlendi.
- **Fontlar:** `files/Data/FE/Fonts/{KarnivoreBlack,ProLamina,YanoneKaffeesatz-Small}.FNT` (XGSF) + `*.twi` (Exient TWI: 512×512, C4 4-bit paletli, RGB5A3 16 renk, GX 8×8 tile; mip zinciri).
  - Fontlarda `Ç ç Ö ö Ü ü` zaten vardı; eksik `Ğ ğ İ ı Ş ş` glifleri eklendi (kaynak `G g I i S s` hücrelerine üstte breve/nokta, altta cedilla; `ı` için `i` noktası silindi).
  - 6 yeni kayıt FNT sonuna eklendi (911 → 917); glif hücreleri son atlas sayfasının boş alt bölgesine çizildi ve ilgili `.twi` dosyasının temel mip seviyesi yeniden kodlandı.
- **Yama:** `yama/riivolution/SNHE69.xml` + 1 `.XLC` + 3 `.FNT` + 3 `.twi` = **7 dosya** (1.233.638 bayt).
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Redaksiyon

- İngilizce ve yerel Almanca, İtalyanca, Fransızca ve İspanyolca kaynaklarla karşılaştırılan 16 arayüz metni düzeltilmiştir (112 fiziksel dil hücresi). Kupa ön koşulları, kumanda düzeni, kazanılan yarış sayısı ve arayüz terimlerinin anlatımı düzeltildi. Dinamik format belirteçleri ve satır sayıları korundu.
- Önceki üretici, müzik metadata ve jenerik satırlarını İngilizceye eşitlemekteydi. 446 özgün kaynak satırı (7 dilde 3.122 hücre) kendi yerel değerleriyle korundu; 664 jenerik ve 8 müzik metadata hücresi kaynak değerine döndürüldü. Şarkı sözleri, ses/müzik/video verisi veya müzik eseri değiştirilmedi. Başka dil hücresi önceki yamadan farklı değil.
- Altı font/atlas dosyası önceki yama ile bayt bayt aynı. Her fontta 911 özgün XGSF kaydı ve yeni 6 Türkçe glif, kaynak atlasın değişen 2.667 pikseli ve diğer bütün pikseller/palet/mip verilerinin eşitliği bağımsız doğrulandı. Kullanılan Türkçe metin karakterleri üç fontta da kapsanıyor.
- Üretimde kapsam dışı klasör silme kaldırıldı; yalnız metin için python -X utf8 -B araclar/yama_uret.py --text-only kullanılır. Bağımsız python -X utf8 -B araclar/dogrula.py: 1.273 CSV satırı, 8.911 dil hücresi, XGSL kolon sınırları ve üstverisi, gerçek FST'de 7 dosya, HATA 0. Dolphin/cihaz testi bekliyor.

## Özgün kaynak dilleri (31.12.2026)

ceviri/dil_karsilastirma.csv gerçek XGSL yerel kolon kimlikleri ile 1.273 benzersiz anahtarı eşler: ID 0 EN, 2 DE, 3 IT, 1 FR, 4 ES, 7 NL, 5 JP; özgün sıradan UI sözcükleri bu dil eşlemesini kanıtlar. Anahtar kolonu ID 6. nfs_n2wii.XLC gerçek FST üzerinde ayrı 88 byte sıfır satırlı yardımcı tablodur; kaynak manifestine ayrı kaydedilir ve yamaya eklenmez. EN boş/diğer yerel dolu kaynaklar ayrı işaretlenir. Her özgün yerel değer ve mevcut yamanın ilgili TR hücresi bağımsız kaydedilir; korumalı müzik metadata/jenerik kendi kaynak değeriyle kalır. ceviri/dil_karsilastirma_fiziksel.csv anahtar dahil 10.184 gerçek fiziksel hücreyi kolon/indis/kimlik, mutlak byte ofseti, NUL terminatörlü UTF-16LE ham veri, format ve kontrol belirteci byte konumu/hex değerleriyle korur. ceviri/dil_kaynaklari.json her iki XLC gerçek kaynak SHA-256, başlık, kolon sınır/kimlik/hash ve normal UI dil kanıtlarını saklar. Saved fiziksel kayıtlar ve başlık ile iki özgün dosya tam byte-byte yeniden kurulur.

python -X utf8 -B araclar/dil_karsilastirma.py --export --check; --check salt okunur. 7 yama, XML ve canonical strings.csv SHA256 birebir. Font, medya/müzik/ses/video değişmedi.

## 31.12.2026: Düzenlenebilir native font girdileri

`varliklar/font_native/plan.json` ve üç küçük indeksli PNG strip 18 gerçek Türkçe glif hücresini kayıpsız saklar. Her XGSF'nin 911 özgün metrik kaydı, kaynak FNT başlığı ve SHA, donor glif metrik/ROI SHA, tüm 11 gerçek TWI sayfasının SHA/header/palet/base-mip ve değişmeyen mip zinciri SHA değerleri korunur. PNG'ler gerçek C4 0–15 indeksleri ve RGB5A3 palet/alfayı içerir; kaynak atlas kopyalanmaz. Varsayılan `font_isle` artık PNG/JSON girdilerini tüketir; bağımsız `dogrula.py` gerçek GX nibble kodlamasını bu maskelerle, önceki metrikler/palet/mip/exterior alanlarını özgün kaynakla doğrudan doğrular. `python -B araclar/font_work.py --check` eski sentezle 6/6 font çıktısının ve 18 glifin byte-eşitliğini ispatlar. Düzenleme sonrası normal üretim/doğrulama kullanılmalıdır. Mevcut 7 yama/XML, kanonik ve kaynak dil arşivi değişmedi; cihaz testi yoktur.

01.01.2027: 1.273/1.273 canonical kayıt sırayla EN/TR incelendi (446 metadata/jenerik kaynak satırı korundu); FR/DE/IT/ES/NL/JP kaynağıyla adaylar kontrol edildi. 20 Türkçe satır/140 fiziksel hücre düzeltildi. İstatistikte sıçrama mesafesi ve en uzun havada kalma süresi ayrıldı (ES/JP kaynakları), nitro takviyesi ve tüketim, Tank oyun içi güçlendirmesi, geri düşme ve bellek uyarısı doğal Türkçeleştirildi. Sadece bir XLC değişti; 6 font/atlas, XML, kaynak SHA, müzik metadata/ses/video birebir. DIL HATA0 8.911 kaynak dil hücresi, 1.273 anahtar; native HATA0 1.273 CSV/8.911 dil/3.122 korunan metadata/7 FST 1.234.128 B. Cihaz testi yok.

## 02.01.2027 Dolphin düzeltmesi

- Atlas pikselleri (GX C4) yanlış sırada okunuyordu; eklenen harfler çizgili/bozuk çıkıyordu. Üretici ve doğrulayıcılar düzeltildi, `varliklar/font_native` yeniden dışa aktarıldı.
- Açılış kutuları ProLamina'yı diskten değil `main.dol` içindeki sıkıştırılmış kopyadan okuyor. `araclar/dol_font.py` bu kopyaya `<memory>` yamasıyla (`yama/riivolution/SNHE69_font/`) Türkçe harfleri ekler. Yer açmak için kullanılmayan CJK harfleri bu kopyadan çıkarılır.
- Dolphin'de kayıt kutusu doğru göründü. Bileklik kayışı ekranı hâlâ İngilizce.
