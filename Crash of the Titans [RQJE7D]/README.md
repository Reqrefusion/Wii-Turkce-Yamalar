# Crash of the Titans Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Crash of the Titans |
| Title ID | `RQJE7D` |
| Bölge | USA |
| WBFS klasörü | `Crash of the Titans [RQJE7D]` |
| Kaynak imaj | `E:\wbfs\Crash of the Titans [RQJE7D]\RQJE7D.wbfs` (3008 MiB) |
| Veri dosyası sayısı | 37 |
| Durum | Kısmi - E ve U İngilizce TextBible metinleri ve 2 font, HATA 0; HOME ve iki İngilizce Wii bilek kayışı uyarısı hazır; diğer görseller/cihaz testi bekliyor. |
| Aday dosyalar | U8 arşivi (.arc): 8, metin (txt/xml/json/ini): 3, CSV tablo: 2 |
| Dosya listesi | [`raporlar/dosya-listeleri/RQJE7D.txt`](../raporlar/dosya-listeleri/RQJE7D.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/RQJE7D.xml` ve `riivolution/RQJE7D/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Türkçe yamanın kapsamı

- Oyun içi İngilizce Pure3D TextBible kaynakları: 1.366 tekil kayıt, 4.186 fiziksel metin; 863 tekil, 2.843 fiziksel metin Türkçeleştirildi. Kişi adları, özgün özel adlar, simgeler ve teknik örnekler korundu.
- `default.rcf` içindeki 12 İngilizce TextBible dil tablosu (menü, kayıt uyarısı, bölüm, öğretici, görev, karakter bilgisi, oyun içi metinler); diğer dil tablolarının veri baytları aynen korunur. Düğme simgeleri, satır sonları, metin anahtarları ve sıra korunur.
- Titans_Large ve Titans_Small özgün Pure3D yazı tiplerinde 12 Türkçe harfin tamamı bulunur; altı eksik glif her yazı tipine özgün atlas gövdeleri ve yeni aksanlarla eklendi. Var olan glif ölçüleri ve pikseller aynen korundu; Small atlasındaki yeni alan için UV koordinatları ölçülü olarak güncellendi.
- Riivolution gerçek disk yolu `/default.rcf`: orijinal 685 MiB arşiv yerine tablo ve altı değiştirilmiş P3D üyesi olmak üzere iki parça (7.055.360 bayt). Yeniden yerleştirme yalnız bu altı üyeye uygulanır; diğer 1.845 RCF üyesi, ses arşivleri ve diğer dildeki bit eşlemli uyarı görselleri ve Wii HOME dışındaki değiştirilmemiş alanlar korunur.

## Yeniden üretme ve doğrulama

Kaynak WBFS dosyasından yalnız `default.rcf` dosyasını WIT ile `%LOCALAPPDATA%/Temp/opencode/wii/RQJE7D/kaynak/DATA/files/default.rcf` yoluna çıkartın. Çeviri tabloları `ceviri/metin.csv`; `rcf_codec.py` çıkarıcı olarak kaynak CSV'leri yalnız yoksa oluşturur. Düzenlenen veriler ve bağımsız kaynak doğrulaması ile:

```powershell
python -B araclar/yama_uret.py
python -B araclar/dogrula.py
```

Bağımsız doğrulama: HATA 0; 1.851 RCF girdi, 1.366 tekil ve 4.186 fiziksel kayıt, 2.843 fiziksel Türkçe düzeltme, 24 Türkçe glif ve altı yeniden yerleştirilmiş kaynak. P3D ağaç sınırları, İngilizce anahtarlar, diğer diller, değişmeyen veri baytları, özgün glif pikselleri, gerçek XML dosya yolları ve sparse arşiv yerleşimi denetlenmiştir. Bu dosya düzeyinde doğrulamadır; Wii/Dolphin çalışma zamanı testi yapılmamıştır.

HOME: 7 dil sütunu, 8 EN uyarı,14 I4 etiket ve 4 yeni RFNT glifi. Yerel 3 dosya; diğer dil alanları ve U8 üyeleri korunur. 2 RCF + 3 HOME = 5 gerçek patch parçası, 7503926B, HATA 0. Cihaz testi bekliyor.

## Wii bilek kayışı uyarıları (iki İngilizce görünüm)

`package/7efdcd91.p3d` içindeki `strap_640x480_English.bmp` ve `strap_16_9_853x480_English.bmp` gerçek Pure3D 0x19005 kompozitleri yerelleştirildi. DXT1 üst görselde yalnız yazı blokları (dikey ters çevrim korunarak); paletli PNG alt görselde yalnız yazı dikdörtgenindeki palet indisleri güncellendi. İki özgün metin alanı × iki görünüm, toplam 42.969 değişen piksel/indis: geniş ekran 21.413, standart 21.556. El, kumanda, bağlantı oku, resim yerleşimi, özgün DDS başlıkları, PNG paletleri ve şeffaflık, diğer dil kompozitleri, diğer P3D üyeleri ve ses/video verisi korunur.

`ceviri/strap.csv` düzenlenebilir EN/TR metinleri ve vurgu alanını içerir. `araclar/strap_native.py` yeniden üretir; `araclar/strap_dogrula.py` özgün başlıkları, tüm görsel parçaları ve yazı alanları dışındaki native baytları/indisleri ve CSV metninden bağımsız oluşturulan her yazı bloğunu karşılaştırır. Ana bağımsız doğrulama **HATA 0** (1.851 RCF üyesi; 1.366 benzersiz / 4.186 fiziksel metin; 2.843 fiziksel değişiklik; 24 glif; 6 yeniden yerleştirme). 2 RCF parçası + 3 HOME: 5 yama parçası, toplam 7.493.686 bayt. Gerçek Wii/Dolphin testi henüz yapılmadı.

## İngilizce yasal bilgilendirme ekranları (30.12.2026)

`package/7efdcd91.p3d` içindeki US ve UK İngilizce
`LEGAL_screen_English.tga` / `LEGAL_screen_English_UK.tga`
kaynakları (iki özgün Pure3D 0x19005 kompoziti) yerelleştirildi.
İki kaynak yazı alanı × iki ekran = dört fiziksel metin bölgesi.
Her ekranda 566, toplam 1.132 fiziksel DXT1 blok değiştirildi.
Özgün © 2007 Sierra Entertainment, Inc. satırı, şirket adları,
tarih, diğer dil sürümleri, beşer PNG dolgu dokusu, DDS başlıkları,
metin dışındaki tüm native baytlar ve ses/müzik/video aynen kaldı.
Görsel önizlemeler kontrol edildi.

Düzenlenebilir `ceviri/legal.csv`, `araclar/legal_native.py` ve
bağımsız `araclar/legal_dogrula.py` ana üretim/doğrulama akışına
entegredir. Önceki ek verinin iki yasal hedef dışındaki tüm baytları,
indeks, XML ve HOME dosyaları birebir korundu. Aynı altı P3D üyesi,
aynı beş disk parçası / 7.493.686 bayt: **HATA 0**. İncelenen
slot/hub/mojo ve tutorial grafik örnekleri yazı değil simge ve
çizim olduğu için değiştirilmedi; özgün oyun logosu, diğer karma
grafikler korundu. Wii/Dolphin testi bekliyor.

## Ayrı U İngilizce yerel bankı ve kaynak görsel denetimi (30.12.2026)

- Kaynak 1.445 Pure3D üyesindeki 34 TextBible ve 144 gerçek dil tablosu denetlendi. Önceki yama yalnız E yerel tablolarını değiştiriyordu; kaynakta ikinci İngilizce U yereli de vardır (aynı bootup/frontend mesajları ve ayrı package/7a88cba0.p3d ingameU/sharedU). Bölgedeki gerçek çalışma zamanı dil seçimi cihaz testi olmadan kesinleştirilemez; şimdi iki İngilizce yerel de kendi özgün kaynak tablolarına göre Türkçedir.
- Her 12 U tablosu karşılık gelen E kaynak tablosuyla aynı native hash sırası/anahtar vektörüne sahip. U: 1.367 tekil, 4.186 fiziksel kayıt; E ile 83 fiziksel kaynak farkı, 29 farklı (hash,E,U) varyantı. ceviri/locale_u.csv yalnız bu kaynak farklarını ayrı çeviri olarak saklar (bölgeye özgü metin ve isimler, noktalama/boşluk farkları); aynı kaynak anahtar/metin için mevcut 1.366 E sözlüğü kullanılır. İki İngilizce bankta ayrı ayrı 2.843 fiziksel metin Türkçeleştirildi, toplam 8.372 fiziksel kayıt/5.686 değişim.
- Önceki yama ile karşılaştırıldığında 12 E ve diğer 10 yerelin 100 native dil tablosu, 2.131 metin dışı yaprak chunk (font/native piksel/diğer P3D veriler dahil) birebir aynıdır. Yedi P3D üyesi yeniden yerleştirildi; diğer 1.844 RCF üyesi orijinal ofset/boyutunda, ses/video ayrı arşivleri ve HOME kaynakları korunur.
- Kaynak Pure3D kompozit envanteri 920 fiziksel/337 hash'e göre farklı/167 farklı ad. 130 sıradan FE/HUD/TUT bileşimi görsel olarak ayrı ayrı incelendi: kontrol çizimleri, simgeler, bölüm illüstrasyonları, sayı, oyun/Dolby logoları; ek ayrışmış İngilizce UI yazısı bulunmadı. Demo end ekranı kaynakta logonun, ticari duyurunun ve legal yazının karma arka planıyla birleşik; kaynak çizimi bozmadan ayrıştırılmadığı için dokunulmadı. Konsept çizimleri, diğer dildeki strap/legal, model texture'ları ve ayrı ses arşivleri değiştirilmedi. 2.020 native UI metin referansı, asıl TextBible'lara işaret eden isim/anahtar kaydıdır; referansları metin diye çevirmedik.
- locale_u.py üreticiye, bağımsız kaynak vektörü/CSV eşleştirme denetimi dogrula.py'ye entegre edilmiştir. 1.851 RCF üye; 24 glif; 1.132 yasal DXT1 blok; iki RCF sparse parçası 7.661.568 bayt + üç HOME dosyası, toplam **5 yama parçası / 8.099.894 bayt, HATA 0**. Wii/Dolphin testi bekliyor.


## Kaynak karşılaştırmalı Türkçe redaksiyon (31.12.2026)

Özgün E İngilizce metinleri, eş anahtarlı DE/FR/ES/IT yerelleri ve ayrı U İngilizce bankı üzerinden 73 benzersiz Türkçe ifade düzeltildi (E: 234, U: 234 fiziksel kayıt; toplam 468). Wii kumandası ve kayıt/bellek uyarıları, 20 Mojo odası tekrar oynama etiketi, yönlendirici menü ifadeleri ve olağan karakter replikleri doğal Türkçeye çekildi. Kaynak anahtarları ve diğer dil sütunları birebir, kaynak `(P1)/(P2)`, `²` ve satır sonu kontrol dizileri aynen korundu. U'ya özgü 29 kaynak varyantı değişmedi. Fontlar, HOME, strap, yasal görseller ve diğer özgün kaynaklar korunmuştur.

Tek `ceviri/metin.csv` tablosundan mevcut üretici ile yeniden üretildi. Bağımsız `dogrula.py`: **HATA 0**; 1.851 RCF üyesi, 1.366 benzersiz E metni, E/U ayrı ayrı 4.186 fiziksel kayıt ve 2.843 Türkçe değişiklik, 24 Türkçe glif, 7 yeniden yerleştirilmiş P3D üyesi; 5 yama parçası / 8.099.894 bayt. Wii/Dolphin çalışma zamanı testi henüz yapılmadı.

31.12.2026: HOME üretim kaynağı bağımsızlaştırıldı. RQJE7D özgün WBFS üzerinde `/homebutton/home.csv` (3.610 B), `/homebutton/home_nosave.csv` (2.540 B), `/homebutton/homeBtn_ENG.arc` (432.160 B) FST yolları doğrudan doğrulandı ve üç kaynak yeniden seçmeli çıkarıldı. `ceviri/home_sources.json` kendi WBFS yolu, kaynak FST, kaynak boyutu ve SHA256 kayıtlarını içerir; `araclar/home_source.py --extract` yalnız bu üç dosyayı oyun-özel geçici kaynak yoluna çıkarır. `home.py` kullanılmayan ROLP8P sibling sabiti kaldırıldı: iki HOME CSV kaynak dosyası ROLP8P ile farklı, yalnız U8 HOME arşivi birebir. `crash_home` yalnız RQJE7D source resolver kullanır; `home_source_dogrula.py` bağımsız gerçek FST ve SHA/size doğrulaması, sonuç HATA 0. Üç HOME çıktı oyun-yerel düzenlenebilir CSV ve codec ile bellek içinde yeniden üretildi ve mevcut üç dosyayla byte-exact. Tüm beş yama parçası (8.099.894 B) ve RCF/medya kaynakları değişmedi; tam `dogrula.py` HATA 0. Cihaz testi yapılmadı.

## 31.12.2026: Kalıcı düzenlenebilir native font ve grafik girdileri

`varliklar/native_work/plan.json` ve 28 küçük PNG: Titans_Large/Small için iki gerçek indeksli palette şeridinde 12 ek Türkçe glif, 4 legal ve 4 strap gerçek metin ROI'si (DDS/PNG katmanı, pre-encode kayıpsız metin maskesi), 14 HOME I4 kırpılmış hedef etiket ile 4 HOME RFNT glifi. Kaynak P3D SHA, özgün metrik kaydı/UV/rect/atlas palet-şeffaflık indeksleri, donor glyph ve kaynak ROI SHA, native DDS/PNG tile başlık/palet/byte kimliği, HOME kaynak archive/member/metrik/ROI kanıtı plan içinde tutulur. Normal native font/strap/legal/HOME üreticileri bu dosyaları gerçekten tüketir; özgün diğer pikseller, eski font kayıtları ve kaynak artwork dışı byte'lar korunur. `python -B araclar/native_work.py --check` iki font, iki strap, iki legal ve HOME arşivi mevcut native çıktı ile birebir. Bağımsız doğrulayıcı kayıtlı maskeleri ve gerçek native indeks/DXT1 blokları karşılaştırır. Orijinal RCF, atlas, arka plan, ses ve medya kopyalanmadı. Mevcut kanonik CSV, 5 yama parçası ve XML değişmedi. Fiziksel Wii/Dolphin testi yoktur.
