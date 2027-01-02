# Lernerfolg Grundschule Türkçe durum

Bu oyun (SD5PTV / SD6PTV / SD7PTV) disk üzerinde **resmi Türkçe yerelleştirme** ile gelir:

- `files/global/strings/strings_tur.txt` (UTF-16LE, ~43 KB)
- `files/global/strings/copyright_tur.txt`
- `files/language/images/btn_flag_tu.img` ve `btn_flag_tu_down/over.img`
- `strings_eng.txt` içinde `FLAG_TU;Türkçe` dil seçeneği kayıtlı.

Oyun içi dil menüsünde Türkçe bayrağı/seçeneği bulunduğundan ek çeviri veya font yaması gerekmez. Cihaz/Dolphin testi yapılmadı.

## Özgün resmi dil arşivi

- Altı global UTF-16LE kaynak tablosunda 317 native anahtar ve 1.902 fiziksel kaynak değer bulunur. `dil_karsilastirma.csv` gerçek DE/EN/FR/IT/ES/TR değerlerini anahtar bazında karşılaştırır; `dil_kaynak_satirlari.csv` her özgün satırın bayt konumu, CR/LF, ham UTF-16LE ve kaynak değerini kayıpsız saklar.
- Altı global kaynak dosyanın SHA256 değerleri SD5PTV, SD6PTV ve SD7PTV disklerinden ayrı ayrı çıkarılıp doğrulandı; dilleri her üç diskte de birebir aynı. Her oyun kendi kaynak SHA manifestine sahiptir. Her altı dilde Türkçe seçim anahtarı `FLAG_TU;Türkçe` ve FST'de Türkçe bayrak/telif yolu doğrulanmıştır.
- Ek alıştırma yerelleştirmeleri: 15 native banka, 300 fiziksel satır; `dil_alistirma_karsilastirma.csv` gerçek kaynak metinleri ve değişmez ses/scene referansı *yalnız metadata* olarak saklar. Benzersiz, eşleşen metadata anahtarı olan satırlar karşılaştırılır; boş, farklı, belirsiz veya biçimi bozuk metadata satırları ayrı işaretlenir ve ham satırları korunur. Kaynak ses, görseller ve oyun içeriği kopyalanmadı.
  Bu 15 İngilizce alıştırma bankasında İngilizce locale CSV'si FST'de yok; mevcut DE/FR/IT/ES/TR kaynakları saklandı, İngilizce eksikliği açıkça belirtildi.
- `python -B araclar/dil_karsilastirma.py --extract --export` seçilmiş native TXT/CSV dosyalarını geçici klasöre tekrar çıkarır ve tabloları üretir; `--check` mevcut kaynaklarla byte eşit rekonstrüksiyon ve SHA256 doğrular. DIL HATA 0. Resmi Türkçe için ek Riivolution yaması oluşturulmadı; telif/yasal içerik değiştirilmedi.

## Açılış kayış ekranı yaması (02.01.2027)

Wii'de Türkçe sistem dili olmadığı için oyunun açılıştaki bilek kayışı ekranı İngilizce geliyordu.
`yama/riivolution/SD6PTV.xml` yalnız bu ekranı Türkçeleştirir (Dolphin'de görüldü); oyunun metinleri için resmî Türkçe kullanılır.
Yeniden üretmek: `python -X utf8 -B araclar/kayis_ciz.py --id SD6PTV`.
