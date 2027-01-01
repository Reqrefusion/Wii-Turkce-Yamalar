# Need for Speed Carbon Türkçe yama



<!-- OTOMATİK:BASLANGIC -->

| Alan | Değer |

|---|---|

| Oyun | Need for Speed Carbon |

| Title ID | `RNSE69` |

| Bölge | USA |

| WBFS klasörü | `Need for Speed Carbon [RNSE69]` |

| Kaynak imaj | `E:\wbfs\Need for Speed Carbon [RNSE69]\RNSE69.wbfs` (3474 MiB) |

| Veri dosyası sayısı | 21 |

| Durum | Üretildi — 5.231 metin kaydı, 3 font, bağımsız doğrulama HATA 0. |

| Aday dosyalar | metin (txt/xml/json/ini): 1 |

| Dosya listesi | [`raporlar/dosya-listeleri/RNSE69.txt`](../raporlar/dosya-listeleri/RNSE69.txt) |

<!-- OTOMATİK:SON -->



## Klasör düzeni



Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:



- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.

- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.

- `varliklar/`: Font ve görsel çalışma kaynakları.

- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.

- `belgeler/`: Kullanım ve teknik açıklamalar.

- `raporlar/`: Denetim ve test kayıtları.

- `yama/`: Üretilmiş yama (`riivolution/RNSE69.xml` ve `riivolution/RNSE69/`).

- `calisma/`: Geçici çıktılar (git'e girmez).



## Çeviri ve yama

- Global, Online, Demo, Frontend ve InGame bölümlerindeki 5.231 kayıt çıkarıldı. Kaynağı boş olan tek kayıt boş bırakıldı; diğer 5.230 kayıt çevrildi veya özel isim/işaret olarak aynen korundu. 3.603 metin kaynak İngilizceden farklıdır.
- `ceviri/RNSE69.csv` tek yetkili çeviri tablosudur. Yalnız TR sütunu düzenlenir; EN/FR/DE/IT/ES ve kaynak anahtarları TR boşaltılarak eski SHA-256 ile doğrulanır.
- Oyun kendi EA 0x39000 metin tablolarını ve 0x39001 karakter eşlemesini kullanır. Title, Body ve Debug fontlarının üçüne Türkçe karakterler özgün GX RGB5A3/RGBA8 atlaslarına eklenmiştir; 21 yeni metrik kaydı ve tüm 12 Türkçe harf doğrulanmıştır.
- ZDIR dizininde sektörler ve oyunun gerçek CRC32+uzunluk denetim değeri hesaplanır. Dört dil doku kopyası, GLOBALA font paketi ve GLOBALMEMORYFILE başlangıç önbelleğinin metin/doku girdileri güncellenir. Özgün arşivdeki diğer girdilerin içeriklerine dokunulmaz.
- Küçük Riivolution ofset yamaları: 1.255.284 bayt veri (yaklaşık 1,20 MiB); tam ZZDATA arşivleri dağıtılmaz. `yama/riivolution/RNSE69.xml` ve `RNSE69/` klasörü SD kartın `riivolution/` klasörüne birlikte kopyalanır. Gerçek disk yolları `/NFS/ZDIR.BIN` ve `/NFS/ZZDATA2.BIN` kullanılır.

## Üretim ve doğrulama

Yerel, kullanıcının sağladığı RNSE69 `DATA/files/NFS` kaynakları ile oyun klasöründe:

```powershell
python araclar/yama_uret.py
python araclar/dogrula.py
```

Varsayılan kaynak `%USERPROFILE%/AppData/Local/Temp/opencode/wii/RNSE69/kaynak/DATA/files/NFS` olup `--source` ile değiştirilebilir. `araclar/cikar.py` kaynak tablolarını çıkarır; `araclar/parcalar.py` kaynağı değiştirmeden tek çeviri tablosunu doğrular. `yama/manifest.json` bütün çeviri ve çıktı SHA-256 değerlerini içerir.

Bağımsız doğrulayıcı 5.231 metni, özgün sıralı anahtarları, gerçek FST ofset yamalarını, dosya CRC değerlerini, önbelleği ve üç fontu kontrol eder: **HATA 0**. Glifler görsel olarak da incelendi. Dolphin/gerçek Wii üzerindeki oyun içi açılış ve metin yerleşimi henüz denenmedi; bu doğrulama yapısaldır.

## Kaynak karşılaştırmalı redaksiyon

- Yeniden çıkarılan özgün ZDIR SHA-256 ve ZZDATA2 boyutu doğrulandı. EN/etiket/FR/DE/IT/ES kaynak 5231 satırının tamamı tek ana CSV ile birebir. Yalnız ZZDATA2 ve ZDIR üretim için gerekli; diğer 3 büyük arşivi çıkarmak gerekmiyor.
- 53 fiziksel CSV satırı redakte edildi, 36 daha önce değiştirilmemiş ana metin Türkçeleştirildi. 33 yarış adı kaydı (normal ve büyük harfli eşleri) kaynak anlamıyla birleştirildi; yer/özel adlar korunuyor. Keşifçi, Hız Kesici, hava koridoru ve polis baskısı terimleri standardize edildi.
- Bağımsız doğrulayıcı özgün dört karşılaştırma dili ve kaynak anahtarı, byte kodlaması, format belirteçleri, 7 müzik başlığı/künye kaydı, 1352 ZDIR girdisi, önbelleğin dışındaki kaynak baytları ve üç özgün fontun yeni glif bölgeleri dışındaki bütün piksellerini denetler. Title/Body/Debug yeni hücreleri dışında fark yok; 869/473/819 değişen piksel ve debug miplerde 366 piksel onaylandı. Native 21 yeni font kaydı (9+6+6) ve tüm 12 Türkçe karakter. Font doku paketi ile GLOBALA önceki yama SHA'sıyla aynı.
- 8 disk ofset/dosya hedefi toplam 1.255.284 bayt: HATA 0. Cihaz/Dolphin testi yapılmadı.

## 31.12.2026: Düzenlenebilir native font çalışma girdileri

`varliklar/font_native/plan.json` ve 3 küçük RGBA PNG strip yalnız 15 yeni glif piksel bölgesini (21 native kayıt; Title 9, Body 6, Debug 6, Title aliasları ayrı kayıt) saklar. Özgün atlas kopyalanmaz; kaynak FNTG, atlas, kayıt/kerning, ROI SHA-256, donor kayıtları, alias ve native metrikler, GX RGB5A3/RGBA8 biçimi ve debug mip zinciri manifestte korunur. Varsayılan üretici PNG ve JSON girdilerini gerçekten tüketir. Eski gliflerin metrik/kerning ve piksel alanları, font dışı veri ve mip dışı alan korunur; bağımsız doğrulayıcı düzenlenebilir maskeleri ve mip değerlerini denetler. `python -B araclar/font_work.py --check` özgün üretimin 21 kaydını ve üç atlası birebir yeniden oluşturur. Bu ilk striplerle mevcut sekiz sparse dosya/manifest/XML ve kanonik çeviriler bayt-eşit kalmıştır. Font düzenlemesinden sonra standart yama üretimi ve bağımsız doğrulama çalıştırılır; `--check` yalnız özgün baseline girdileri içindir. Fiziksel Wii/Dolphin testi yoktur.
