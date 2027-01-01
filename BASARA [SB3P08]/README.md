# Sengoku Basara: Samurai Heroes Türkçe yama



<!-- OTOMATİK:BASLANGIC -->

| Alan | Değer |

|---|---|

| Oyun | Sengoku Basara: Samurai Heroes |

| Title ID | `SB3P08` |

| Bölge | PAL |

| WBFS klasörü | `BASARA [SB3P08]` |

| Kaynak imaj | `E:\wbfs\BASARA [SB3P08]\SB3P08.wbfs` (4154 MiB) |

| Veri dosyası sayısı | 19467 |

| Durum | 14.270/14.270 gerçek İngilizce MSG metni incelendi; diğer diller özgün, HATA 0. Grafik ve cihaz testi kapsam dışı. |

| Aday dosyalar | U8 arşivi (.arc): 8114, metin (txt/xml/json/ini): 3, font (brfnt/bfn): 1 |

| Dosya listesi | [`raporlar/dosya-listeleri/SB3P08.txt`](../raporlar/dosya-listeleri/SB3P08.txt) |

<!-- OTOMATİK:SON -->



## Klasör düzeni



Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:



- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.

- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.

- `varliklar/`: Font ve görsel çalışma kaynakları.

- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.

- `belgeler/`: Kullanım ve teknik açıklamalar.

- `raporlar/`: Denetim ve test kayıtları.

- `yama/`: Üretilmiş yama (`riivolution/SB3P08.xml` ve `riivolution/SB3P08/`).

- `calisma/`: Geçici çıktılar (git'e girmez).



## Yama kapsamı

İngilizce dil seçimi için Capcom MT Framework ARC/MSG metinleri doğrudan yerelleştiriliyor.
21.527 benzersiz kayıt arasında İngilizce kaynaklarında bulunan 14.270 kayıt hedef kapsamındadır.
14.270/14.270 hedef kayıt incelendi; 13.816 benzersiz kayıt değişti, 454 gerçek özel ad/teknik/sabit kayıt aynen. İngilizce çalışma zamanındaki
351.274 metin parçasından 343.401 değiştirildi (%97,76). Menü, eşya, teknik ve öykü
açıklamalarındaki hedef İngilizce MSG kapsamının tamamı incelendi.
Tek CSV tablosunda (ceviri/metin.csv) kaynak sütunları ve kontrol kodları korunur.
Kapsam kimlikleri ceviri/ingilizce_kapsam.json içinde kaynak adediyle listelenir.
Yalnız GER/FRE/SPA/ITA kaynaklarında bulunan 7.257 benzersiz kayıt kapsam dışıdır;
128 özgün yabancı dil MSG varlığının sıkıştırılmış baytları aynen korunur.
İngilizce kapsamda boş TR hücresi kalmadı. Üretici ve denetleyici, kontrol etiketlerinin satır sonlarıyla birleşik sırasını doğrular.

Türkçe fontta özgün 184 glif korunur; iki rezerve glif ve Ğ, İ, Ş, ğ, ı, ş, &
eklenir. Ç, Ö, Ü, ç, ö, ü özgün fontta zaten vardır. Hem disk üzerindeki
font dosyaları hem ana arşivdeki gömülü kopyalar güncellenir.

Riivolution için yama/riivolution klasörünü SD kartın köküne kopyala,
SB3P08 oyunu için Türkçe seçeneğini etkinleştir. Yama 1.098 yer değiştirme dosyası
ve 72.491.901 bayt (manifest/XML hariç) içerir. Diğer diller değiştirilmez.

HOME menüsü 4 İngilizce alan, 14 özgün I4 grafik etiket ve 13 yeni RFNT Türkçe glifi ile yamalanır; 4 ikon, diğer diller, ses U8 arşivleri ve yapılandırma aynen korunur. Strap arşivindeki 2 İngilizce ekran, 4 metin alanında yerelleştirildi (50.868 piksel); 12 diğer üye ve hedef dışı özgün çizim/logo korunur.

Yerel TEX etiket paketleri 614 gerçek grafik yazısı, 300 özgün doku ve 1.240 fiziksel kopyayı yerelleştirir. 8.068.759 hedef piksel referansı değişir; palet ve hedef dışı hücreler ayrı doğrulanır. 44 görev başlığı mantıksal 512×34 şerit olarak işlenir; iki 256×34 parça halinde saklanan başlık ve y≥68 özgün görsel alanı korunur.

## Yeniden üretim

- Orijinal PAL imajı salt okunur tutulur. WIT ile nativeWii/msg/**,
  nativeWii/rom/eng/msg/**, nativeWii/rom/eng/id/** ve
  nativeWii/rom/eng/*.arc dosyalarını geçici %TEMP%/opencode/wii/SB3P08/kaynak/files/nativeWii
  ağacına; rom/eng/{demo,tenka,pause,panel,gallery,result}/** arşivlerini
  aynı yapıyla extra/files/nativeWii ağacına çıkar. HOME/strap için gerçek nativeWii/rom/id ve nativeWii/system hedeflerini gfxsource/files/nativeWii altında seçerek çıkar.
- Oyun klasöründen python -B araclar/yama_uret.py: CSV metinlerini, fontu
  ve değişen ARC arşivlerini üretir. Önceden üretilmiş dosyalarda SHA-256
  denetimi yapar ve eşzamanlı giriş değişikliği varsa yazmaz.
- python -B araclar/dogrula.py: kaynağın gerçek ARC/MSG verilerini,
  kontrol sırasını, özgün sıkıştırılmış varlıkları, font gliflerini ve disk
  yollarını bağımsız olarak denetler. Sonuç: HATA 0.

MIF metadata, ses ve video varlıkları değiştirilmez. Gerçek cihazda/donanımda
oyun testi yapılmadı; yerel MSG metinleri tamamlandı, diğer gömülü grafikler ayrı kapsamdadır.

Görsel denetim: 525 benzersiz İngilizce-locale TEX dokudan 300 tanesi düzenlendi; kalan 225 genellikle özel ad, ikon, sayı, logo ve özgün sanat. Sekiz karma eğitim kartı, yedi özel sanatlı unvan atlası, iki etkinlik resmi ve bazı karma menüler için arka planı bozmadan kesin metin maskesi henüz yok; bunlar değiştirilmedi.

### Yerel menü paneli etiketleri

14 yeni gerçek arayüz etiketi (seviye/can/saldırı/savunma/fiyat/para, iki zorluk seçeneği, beş sıralama ölçütü ve mevcut durum) üç native TEX dokusunda, 13 fiziksel kopyada yerelleştirildi. RGB5A3/IA8 kaynakta düz yarı saydam panel arka planı satır başı kaynak pikselinden korunarak yalnız izole yazı alanı düzenlendi; beyaz kapsüllerin çerçevesi, Normal ve OK, ibreler, ok ikonları, palet ve hedef dışı piksel adresleri aynen. 47.596 ek fiziksel piksel referansı, 9 ARC hedefi (8 güncelleme, yeni rom/eng/pause/system_panel.arc), önceki 1.089 hedef SHA256 birebir. Düzenlenebilir ceviri/gfx_labels.csv, yerel araclar/gfx_menu.py ve mevcut bağımsız texture_dogrula.py doğrulaması. Tam üretim ve dogrula.py HATA 0; cihaz testi yok. 525 kaynak atlasın kalanları incelendi; özel adlar, sayı/simgeler, karışık sanatlı etiketler, eğitim çizimleri ve logolar korunmuştur. FST üzerinde İngilizce ASCII fontunun yalnız bir .fnt ve bir atlas dosyası görüldü; mevcut üretici hem bunları hem gömülü kopyalarını doğrular. Ses, müzik ve video aynen.

### 31 Aralık Türkçe redaksiyon

Özgün İngilizce MSG kaynak segmentlerinden doğrulanan 24 gündelik diyalog, kayıt ve arayüz ifadesi Türkçeleştirme açısından iyileştirildi (58 fiziksel kullanım). CSV kontrol imzaları ve satır sonları korundu, mevcut araçla yeniden üretildi. 12 ARC hedefi değişti, 1086 hedefin SHA-256 değeri ve Riivolution XML birebir aynı kaldı. Bağımsız dogrula.py: HATA 0. Donanım/Dolphin testi yok. Diğer içeriklere dokunulmadı.

### Özgün dillerin yerel MSG kaynak karşılaştırması (31 Aralık)

- 16 tenka ARC içindeki 32 beş dilli native MSG grubu (128 GER/FRE/SPA/ITA varlığı), FST, aynı normalize member adı/ARC entry offset, native row ve segment kimliği ile denetlendi. Toplam 25.533 fiziksel ek dil segmenti (DE 6453, FR 6391, ES 6283, IT 6406); mevcut kaynak-only 7257 benzersiz metnin tamamı canonical ID ile bağlıdır.
- `ceviri/dil_karsilastirma.csv`: 1712 EN fiziksel segmentine 4275 tam yapısal eşleşen dil değeri (DE 1074, FR 1103, ES 971, IT 1127). Aynı MSG member, row, segment sayısı ve sıra, tam native komut/argüman izi (satır sonu dahil) ve word başlangıcı zorunludur; farklı bitişler gerçek kaynak glif uzunluğuyla gösterilir. PRESENT sütunu güvenli eşleşen dilleri belirtir.
- `ceviri/dil_kaynak_corpus.csv`: eşleştirilemeyen 21.258 fiziksel segment (11.929 yapısal komut izi, 5330 word başlangıcı, 3999 segment sayısı farkı), yalnız kendi özgün dil/metin/native konumuyla saklanır. Tahmini çeviri veya eşleşme üretilmez. Ham 16-bit glif/kontrol dizileri ve kaynak MSG/row SHA-256, canonical kimlik ve yeniden encode eşitliği korunur.
- `python -B araclar/dil_karsilastirma.py --write` iki yeni CSV'yi mevcut seçili kaynaklardan üretir; parametresiz komut salt okunur doğrular. Önceki bütün canonical girdiler, 1098 FST payload, manifest/XML dahil 1160 dosyanın SHA-256 değeri aynıdır. Medya, müzik, ses ve mevcut yama değişmedi. Cihaz/Dolphin testi yok.


### Yerel düzenlenebilir varlıkların korunması (31 Aralık)

Mevcut 300 TEX grafik doku (614 metin alanı / 1.240 fiziksel kopya) ve iki strap doku (4 metin alanı) gerçek yama çıktılarından, kaynak SHA256 ve ARC üye kimlikleri ile çıkarıldı. varliklar/native_textures/ altında 593 benzersiz PNG, 618 metin ROI kaydı, format/ölçü, kaynak palet SHA, kaynak/çıktı native piksel SHA ve 1.242 fiziksel ARC üye referansı bulunur. CI4/CI8 PNG'ler kaynak palet indekslerini, IA8/RGB5A3 PNG'ler 16-bit native kelimeleri, RGBA8 PNG'ler dört kanalın tümünü korur. Yalnız eski yazı bölgeleri saklanır; değişmeyen sanat, medya ve tüm özgün arşivler kopyalanmaz.

varliklar/native_fonts/ altında oyunun dokuz gerçek 22x26 native CI4 yuvası (iki rezerve boş yuva, altı Türkçe glif ve &), 13 gerçek HOME RFNT yeni glifi ve 14 HOME I4 metin etiketi, toplam 36 PNG ve kaynak/çıktı SHA, glif ID, yerel metric/ROI planı saklanır. Önceki 184 oyun font kaydı ve HOME özgün eşlemeleri aynen korunur. Normal üreticiler arşivlenen düzenlenebilir maskeleri kullanır; önceki prosedürel grafik fonksiyonları açık çağrıyla ayrıdır. Mevcut çeviri tabloları değişmedi.

Kontrol: python -B araclar/native_assets.py; python -B araclar/font_assets.py; python -B araclar/yama_uret.py --check (yazmadan üretim); python -B araclar/dogrula.py. Cihaz/Dolphin testi yapılmadı.

### Birleştirilmiş düzenlenebilir çeviri tabloları

`ceviri/metin.csv`: 21527 kayıt (54 eski bölümün eksiksiz birleşimi). Kaynak dil alanları, kimlikler, kontrol biçimleri ve kayıt sırası birebir korunur; üretici ve denetleyici bu tekil tabloyu okur. Ayrı kaynak/veri türlerine ait tablolar ve grafik/font girdileri bağımsız kalır.

### 31.12.2026 çok dilli anlatı redaksiyonu

`metin.csv` içindeki 66 kaynak eşleşmeli diyalog satırı İngilizce ve mevcut gerçek DE/FR/ES/IT yerel kayıtlarıyla kontrol edildi. 62 Türkçe ifade düzeltildi (191 fiziksel çalışma zamanı karşılığı), diğer sütunlar, satır/segment sırası ve kontrol kodları aynen korundu. Örnek: Gelincik kuşu düşürmüyor; kaynak DE/FR ve bağlama göre kuş Gelincik’in yakınına iniyor. `varliklar/kalite_20261231/proof.json` doğrulanmış kayıt kimliklerini ve gerçek dil eşleşmelerini saklar. 16 ARC içinde 16 native MSG üyesi değişti; XML, fontlar ve diğer üyeler birebir. Bağımsız tam HATA0; cihaz testi yapılmadı.
