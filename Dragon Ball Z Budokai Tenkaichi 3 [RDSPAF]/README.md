# Dragon Ball Z: Budokai Tenkaichi 3 Türkçe yama – RDSPAF (PAL)

**Kısmi, bağımsız yapısal doğrulama HATA 0.**
- 3.548 benzersiz İngilizce diyalog kaydının tamamı tek tek incelendi, 3.385'i Türkçeleştirildi; 4.629/4.876 fiziksel dolu yuva değişti. İncelenmemiş kayıt kalmadı; 10.124 boş yuva aynı; sabit UTF-16LE kapasiteleri ve kontrol karakterleri korunuyor.
- 698 karakter PAK'ında 1.396 özgün İngilizce komut kaydı, 518 benzersiz etiket ve 134.072 fiziksel etiket kullanımı. Tüm 1.396 kayıt değişti, kapasite nedeniyle özgün etikete dönüş sayısı sıfır; İspanyolca, PAD komutları ve ilgisiz varlıklar korunuyor.
- 58 savaş metni, 9 kontrolcü uyarısı; yerel Fnt5WII 2-bit alfa düzleminde 5 gerçek Türkçe glif (Ğİğış), 12/12 Türkçe harf. 208 özgün glif/piksel, ölçü, harita ve AFS1 dışındaki alanlar aynı.
- Savaş ekranı: 16 yerel GX C4/C8 dokusunda 22 gerçek İngilizce grafik etiket Türkçeleştirildi; 5 ayrı PAK yuvası ve 144.425 piksel indeksi değişti. Çift paletler, ölçüler, etiket dikdörtgenlerinin dışı ve diğer veri aynı.
- Açılış: AFS0 üye 4 içinde üç İngilizce uyarı ekranının 5 metin alanı/22 yerel C4/C8 dokusu Türkçeleştirildi. BPE 41/68 blok yeniden kodlandı, 66.649 piksel indeksi değişti. Nintendo logosu, çizimler, palet ve diğer bloklar/diller byte-exact. Sabit 115.360 B yuvaya sığdı.
- Menü 450–476 (İngilizce metinli üyeler): İngilizce düello ve savaş ayarları, zorluk, harita adları ve seçimler; 276 yerel dokuda 658 grafik etiket, 4.167.610 indeks ve 1.265 BPE blok değişti. Turnuva, görev, Evolution Z, mağaza, ayarlar, veri merkezi, hikâye, eğitim, ağ ve karakter menüleri eklendi. BPE alt üyeleri sabit kapasiteye sığdı; diğer üyeler, paletler, müzik adları ve veriler aynı.
- AFS1 üye 475 içindeki üç İngilizce açılış uyarı ekranı özgün AFS0 ekranlarıyla bayt düzeyinde aynı; doğrulanan Türkçe kopya 24 gerçek dokuya aktarıldı, diğer diller/logolar aynen.
- HOME: 8 İngilizce uyarı, 14 I4 etiket, 13 RFNT glifi; dört oyuncu ikonu, tüm diğer diller ve üyeler aynen.
- 780 ayrı AFS aralığı ve 3 HOME hedefi, toplam 783 XML dosya eşlemesi; 70.935.746 B. AFS1'in büyük model/ses bölümleri gönderilmez ve kaynak oyun değişmez.
- Kaynak E: salt okunur; fiziksel Wii/Dolphin testi yapılmadı. 212 gerçek BPE/UTF-16LE menü bankasındaki 3.314 benzersiz kaydın tamamı incelendi, 3.167 benzersiz değişiklik (31.989 fiziksel kayıtta 25.740 değişiklik); 3.254 boş yuva aynen. Karakter biyografileri, eğitim, Z eşyaları, sistem mesajları ve fiziksel kopyaların tamamı kapsandı. 1.757 BPE blok değişti; 477 üye boyutu doğrulanmış boşluğa sığdı, hiçbir sarmalayıcı PAK tablosu taşınmadı. Kalan karma dekoratif/eğimli ikon ve Fight çizimleri orijinal bırakıldı; cihaz testi yapılmadı.

## Yeniden üretim

Kaynak seçmeli olarak `%LOCALAPPDATA%/Temp/opencode/wii/RDSPAF/kaynak` altında tutulur. Gereken WIT çıkarımı ve yolları `araclar` betikleri/AFS kodunda tanımlıdır. Yalnız TR sütununu, kontrol kodlarını ve UTF-16LE kapasitesini koruyarak düzenleyin.

```powershell
python -X utf8 -B araclar/yama_uret.py
python -X utf8 -B araclar/dogrula.py
```

`yama/riivolution/` içeriğini SD karta kopyalayın ve İngilizce oyun dilini kullanın.

### Grafik etiket gölgeleri / font denetimi

Özgün 453/4/1/7 Battle Record ve 456/-1/8/1 Victory gölge katmanları daha önce Türkçe ön katmanlarına rağmen İngilizce şekliyle kalmıştı. İki bağımsız, yalnızca alfa gölgesi içeren native C8 dokusu artık Türkçe ön katmandan türetiliyor; özgün çift palet, etiket dışı indeksler ve geometri aynen. 14.581 ek indeks ve üç ek değiştirilen BPE blok; iki ilgili AFS üyesi önceki boyutunda, diğer 781 yama dosyası SHA256 birebir. Toplam 783 eşleme/70.935.746 B. Düzenlenebilir gölge satırları `ceviri/grafik_menu.csv`; yerel `gfx_menu.py` ve bağımsız `menu_all_dogrula.py` kapsamına dahil. Kaynak AFS0/AFS1 genelinde iki Fnt5WII imzası bulundu: üye 42 ana Latin fontu zaten 12/12 Türkçe harf içeriyor, ikinci 425 glifli font ise Latin ASCII içermeyen Yunanca/Kiril/sembol desteği, aynen korunuyor. Karma eğimli, dekoratif görsel etiketler korunmuştur; ses, müzik, video değişmedi. Cihaz testi yapılmadı.

30.12.2026: EN/FR/DE source karşılaştırmalı 49 tekil/568 fiziksel redaksiyon: 8 dialogue/20 use,12 menu/12 use,29 extra menu/536 use. 30 AFS range değişti, 753 diğer hedef byte exact; toplam783 XML 70.935.746 B, bağımsız GRAFIK/BOOT/ALL MENU/SKILL/HOME/AFS HATA0. Diğer source diller/metadata/media korunuyor; cihaz testi yok.
31.12.2026: EN source doğrulamalı 20 tekil/32 fiziksel diyalog, mağaza, menü ve ayar redaksiyonu. 16 yama dosyası değişti; 768 dosya SHA256 aynı. Bağımsız HATA 0; cihaz testi yok. Müzik/ses/video ve fontlar aynen.

## Duzenlenebilir grafik ve font kaynak girdileri

varliklar/native_editable/ dizininde 1393 L PNG maskesi (22 battle etiket cifti, 5 boot, 656 menu etiket cifti, 14 HOME, 5 resident ve 13 HOME glifi) ve 2 otomatik golge tarifi, kaynak SHA/ROI/palet/metrik manifesti saklanir. Varsayilan uretici bu maskeleri tuketir. RDSPAF_MASK_MODE=generated onceki render yoludur. Skill/diyalog UTF16 CSV yolunda kalir; buyuk AFS, medya, kaynak grafik/cache kopyalanmadi. Kaynaktan render edilen 783 payload mevcut dosyalarla byte-exact. Ayrinti: varliklar/native_editable/README.md.


### Birleşik çeviri tabloları

Numaralı düzenleme parçaları, aynı kaynak grubunun tek CSV tablosunda birleştirildi: `ceviri/metin.csv`, `ceviri/menu_text.csv`, `ceviri/menu_extra_text.csv`, `ceviri/skill.csv`. Satır sırası, diller ve kontrol kodları aynen korundu; diğer bağımsız kaynak tabloları ayrıdır.
