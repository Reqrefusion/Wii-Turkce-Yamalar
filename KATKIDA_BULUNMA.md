# Katkıda Bulunma

Bu depo, Wii oyunları için Türkçe yama çalışmalarını içerir. Her proje kendi klasöründe bağımsızdır; ortak bir derleme sistemi yoktur. Bir projede değişiklik yapmadan önce o projenin `README.md` dosyasını ve varsa `belgeler/` altındaki notları okuyun.

## Kısa kurallar

- **Kaynak metni esas alın.** Türkçe ifadeyi İngilizce ve varsa aynı gerçek native kayıt kimliğine eşlenen diğer özgün dillerle karşılaştırın. İngilizcenin çok anlamlı bir sözcüğü, esprisi ya da eksik/bozuk karakteri varsa Almanca, Fransızca, İtalyanca, İspanyolca, Japonca vb. karşılıklar anlamın doğrulanmasına yardımcı olur. Anahtar/ofset eşlemesi kanıtlanmamış kaynak metni eş kabul etmeyin; diğer dildeki farklı satır/etiket düzenini de Türkçe yamaya körlemesine kopyalamayın.
- **Doğal Türkçe ve doğru oyun bağlamı.** Sözlük anlamı yerine sahnedeki anlamı seçin; arayüzde tutarlı terimler, diyalogda karakterin sesine uygun doğal konuşma kullanın. Olumlu/olumsuz anlam, eylemin öznesi, hedefi, yönü ve zamanını özellikle kontrol edin. Espriyi koruyun, fakat yabancı deyimleri sözcük sözcük çevirmeyin. Makine taraması yalnız aday bulur; manuel kaynak incelemesi olmadan yanlış kabul etmeyin.
- **Kontrol kodlarını ve yer tutucuları koruyun.** `[ba]`, `[bb]`, `{0}`, `\n`, `MSBT:0E...` gibi diziler oyunun kendi biçimidir; sayısını, sırasını ve yazımını koruyun.
- **Türkçe karakterleri doğru kullanın.** Oyunun fontu desteklemiyorsa ilgili proje belgesindeki kurala uyun (örneğin eksik glifler için geçici ASCII karşılığı); keyfi olarak değiştirmeyin, mümkünse fontu düzeltin.
- **Karakter ve marka adlarını koruyun.** Resmî Türkçe karşılığı yoksa özgün ad kalır.
- **Kısa tutun.** Menü ve arayüz metinlerinde taşma riski vardır; mümkünse oyun içinde veya Dolphin'de görünümü kontrol edin.
- **Yalnızca gerçekten incelediğiniz satırları "tamamlandı" sayın.** Örnekleme yaptıysanız bunu raporda belirtin.
- **Telifli oyun dosyalarını depoya koymayın.** Orijinal MSBT/arşiv dosyaları yerine yalnızca çeviri tabloları, betikler ve üretilmiş yama dosyaları eklenir. Gerekli orijinal dosyalar `E:\wbfs` imajından `wit` ile yeniden çıkarılabilir.

## Klasör düzeni

Her oyun klasöründe yalnız ihtiyaç duyulan alt klasörler bulunur:

| Klasör | İçerik |
|---|---|
| `ceviri/` | Düzenlenecek çeviri dosyaları (CSV/TSV) |
| `araclar/` | Projeye özel üretim, düzenleme ve doğrulama araçları |
| `varliklar/` | Font ve görsel kaynaklar |
| `kaynaklar/` | Üretim girdileri ve referans dosyalar |
| `belgeler/` | Kullanım ve teknik açıklamalar |
| `raporlar/` | Denetim ve test kayıtları |
| `yama/` | `riivolution/<ID6>.xml` ve `riivolution/<ID6>/` çıktısı (SD karta kopyalanır) |
| `calisma/` | Ara çıktılar; kanonik veri değildir, git'e girmez |

Bir projede kanonik çeviri dosyası hangisiyse o projenin `README.md` dosyasında yazar. Aynı kaynak dosya veya aynı mantıksal kaynak tablosu için yalnız bir düzenlenebilir kanonik CSV/TSV kullanın. `metin_0000.csv`, `metin_0400.csv` gibi yapay çalışma parçalarını `ceviri/` altında bırakmayın; satırların kimliğini, sırasını, diğer dil sütunlarını ve kontrol kodlarını koruyarak tek tabloda birleştirin. Birden fazla gerçek kaynak dosyayı ayırt etmek için kaynak yolu, kayıt kimliği veya kaynak ailesi sütunu kullanılır. Ayrı native dosyalara ait anlamlı tablolar ve düzenlenebilir font/grafik girdileri korunur; arşivlenmiş kaynak kanıtı ikinci bir Türkçe çeviri otoritesi değildir. Üretici ve bağımsız doğrulayıcı doğrudan kanonik tabloyu okumalı, yeni numaralı parçalar oluşturmamalıdır.

## Çeviri tablosu biçimi

`msbt_arac.py` ile dökülen tablolar CSV'dir ve şu sütunları taşır:

```csv
anahtar,EN,TR
mn000_000,"Press [ba] and [bb].","[ba] ve [bb] tuşlarına basın."
```

- `anahtar`: MSBT etiketi (dosya içindeki mesaj kimliği).
- `EN`: kaynak metin (oyunun İngilizce metni). Diğer dil sütunları (`DE`, `FR`, `IT`, `ES`) istenirse eklenebilir.
- `TR`: hedef Türkçe metin. Boş bırakılan satırlar "eksik" sayılır.

Satır sonları `\n` olarak yazılır; `[ba]` gibi oyun içi düğme etiketleri aynen korunur.

## Araçlar

```powershell
# Envanteri yenile (E:\wbfs)
python araclar/envanter.py

# Dosya taramasını yenile
python araclar/dosya_tara.py

# Oyun klasörlerini ve README iskeletlerini oluştur/güncelle
python araclar/proje_olustur.py

# MSBT dosyasını CSV'ye dök
python araclar/msbt/msbt_arac.py dokum --girdi ornek.msbt.lz --cikti ceviri/ornek.csv

# CSV'den MSBT üret (şablon orijinal dosya)
python araclar/msbt/msbt_arac.py paketle --csv ceviri/ornek.csv --sablon ornek.msbt.lz --cikti yama/riivolution/SC8P01/files/.../ornek.msbt.lz

# Kanonik çeviri dosyası düzeni
python araclar/ceviri_duzeni_dogrula.py

# Kalite taraması
python araclar/kalite_tarama.py
```

## Doğrulama

Bir çeviri dosyasını değiştirdikten sonra en az bir doğrulama yapın:

1. `python araclar/kalite_tarama.py --proje "<Oyun Adı>"` ile eksik/bozuk satır kalmadığını kontrol edin.
2. Üretilen MSBT dosyasını `msbt_arac.py dogrula` ile orijinaliyle karşılaştırın (etiket sayısı, uyarı sayısı, yer tutucular).
3. Mümkünse Dolphin'de ekran görüntüsü alın; gerçek cihaz testi ayrı değerlendirilir.
