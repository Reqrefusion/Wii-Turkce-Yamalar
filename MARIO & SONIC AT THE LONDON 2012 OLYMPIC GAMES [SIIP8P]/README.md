# Mario & Sonic at the London 2012 Olympic Games Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Mario & Sonic at the London 2012 Olympic Games |
| Title ID | `SIIP8P` |
| Bölge | PAL |
| WBFS klasörü | `MARIO & SONIC AT THE LONDON 2012 OLYMPIC GAMES [SIIP8P]` |
| Kaynak imaj | `E:\wbfs\MARIO & SONIC AT THE LONDON 2012 OLYMPIC GAMES [SIIP8P]\SIIP8P.wbfs` (3898 MiB) |
| Veri dosyası sayısı | 3839 |
| Durum | Kısmi - tüm yerel İngilizce XTB ve HOME metinleri Türkçe; font ve CPK doğrulandı. Yerel SurfRide CI8 grafik etiketleri kısmen çevrildi; diğer grafik/video kapsamı ve cihaz testi bekliyor. |
| Aday dosyalar | metin (txt/xml/json/ini): 1 |
| Dosya listesi | [`raporlar/dosya-listeleri/SIIP8P.txt`](../raporlar/dosya-listeleri/SIIP8P.txt) |
<!-- OTOMATİK:SON -->

## Klasör düzeni

Bu projede yalnız ihtiyaç duyulan alt klasörler bulunur:

- `ceviri/`: Düzenlenecek çeviri tabloları ve sözlükler.
- `araclar/`: O oyuna özel üretim, düzenleme ve doğrulama betikleri.
- `varliklar/`: Font ve görsel çalışma kaynakları.
- `kaynaklar/`: Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar.
- `belgeler/`: Kullanım ve teknik açıklamalar.
- `raporlar/`: Denetim ve test kayıtları.
- `yama/`: Üretilmiş yama (`riivolution/SIIP8P.xml` ve `riivolution/SIIP8P/`).
- `calisma/`: Geçici çıktılar (git'e girmez).

## Yerel metin biçimi ve kapsam

- İngilizce seçili olduğunda kullanılan `/William.cpk` içindeki 143 `Text/English/*.xtb` dosyasından 7.334 fiziksel metin ve 5.714 tekil kaynak metin çıkarıldı. Almanca, Fransızca, İtalyanca, İspanyolca ve Hollandaca karşılıkları aynen saklanır; `ceviri/metin.csv` dosyasında yalnızca TR alanı çevrilir.
- XTB başlıkları, stil tabloları, grup/anahtar sırası, UTF-16LE ve bütün kontrol etiketleri (`@@c#RRGGBB|`, `@@`, `<...>`, CR/LF) korunur.
- Ana `Font/font.brfnt` üzerinde beş eksik Türkçe glif eklenir, 12 Türkçe özel harfin tamamı mevcuttur. Kaynak gliflerin piksel ve metrikleri doğrulanır. Japonca furigana için ayrı `font_ruby*` kaynaklarına dokunulmaz.
- HOME menüsünün İngilizce dört uyarı satırı ve 14 görsel etiketi çevrilir; ilgili yazı tipi gerekli Türkçe gliflerle genişletilir. Diğer HOME dilleri, giriş ekranı, görsel olarak gömülü diğer metinler ve video altyazıları bu aşamanın dışında tutulur. Ses/müzik kaynakları değiştirilmez.
- CPK'nin şifreli @UTF dizin tabloları korunarak güncellenir. Yalnız değiştirilmiş kaynaklar orijinal arşivin sonuna, 32 bayt hizalı ve sıkıştırmasız geçerli CPK üyesi olarak eklenir; mevcut yerleşimdeki diğer tüm kaynaklar ve ETOC bilgileri değişmez. Riivolution yaması diskteki gerçek `/William.cpk` yoluna uygulanır.

## Üretim ve doğrulama

Kaynak WBFS salt okunur. Yalnız `William.cpk` dosyasını Wiimms ISO Tools (WIT) ile geçici klasöre çıkarın:

```powershell
wit extract "E:\wbfs\MARIO & SONIC AT THE LONDON 2012 OLYMPIC GAMES [SIIP8P]\SIIP8P.wbfs" --dest "$env:LOCALAPPDATA\Temp\opencode\wii\SIIP8P\source" --files "+*William.cpk"
python -X utf8 -B araclar/yama_uret.py
python -X utf8 -B araclar/dogrula.py
```

`araclar/metin_parcala.py` yerel kaynaktan çeviri tablolarını yeniden çıkarabilir; mevcut tabloları ezmez. `dogrula.py` bağımsız seyrek yama görünümüyle CPK dizinini, tüm 9.965 üyeyi, kaynak metinleri, çeviri sırasını, kontrol kodlarını, İngilizce HOME kaynaklarını ve ana fontun eski/yeni gliflerini inceler. Donanım/Dolphin çalışma testi henüz yapılmadı.

## Doğrulama sonucu (27.12.2026)

- HATA 0: 9.965 CPK kaydı, 5.714 tekil/7.334 fiziksel metin, 6.205 değişen kullanım, 146 kaynak, 12 Türkçe glif; iki kompakt Riivolution parçası 3.616.320 bayt. Cihaz testi bekliyor.


## SurfRide CI8 menü grafikleri (30.12.2026)

- İngilizce seçili olduğunda yüklenen 12 SurfRide/.../*_en.arc U8 üyesindeki kaynak SHA-256 ile eşleşen 47 benzersiz, 50 fiziksel metin bölgesi Türkçeleştirildi: yardım düğmeleri, veri seçme/silme, ayarlar, yarış kategorileri, yükleme yazıları, ana menü ve kayıt pencereleri.
- ceviri/surfride_ci8.csv özgün arşiv, SWTD üyesi, kaynak özeti, doku ve piksel dikdörtgenini, EN/TR ve stil alanlarını içerir. araclar/surfride_ci8.py yalnız özgün CI8 indeks paletindeki renkleri kullanır; kaynak UV/doku boyutları, şeffaflık, diğer atlas bölgeleri, palet ve SWIF/SWTD/U8 yapısı korunur.
- araclar/surfride_dogrula.py her Türkçe bölgeyi bağımsız native piksel adresleri üzerinden doğrular. Bu bölgeler dışındaki U8 arşiv baytları (diğer dokular, betikler, zamanlama ve gömülü sanat dahil) birebir aynı kalır. Diğer CPK üyeleri orijinal disk aralıklarında kalır; ses/müzik değiştirilmez.
- Görsel önizleme statik olarak incelendi; özgün simgeler, logo, karmaşık gölgeli grafikler, dil adları ve diğer görsel/video kaynaklarının devam eden denetimi ayrı iş kalemidir. Wii/Dolphin çalışma testi yapılmadı.

- Sonuç: HATA 0; 9.965 CPK kaydı, 146 önceki taşınan kaynak bayt düzeyinde aynı, 12 yeni U8, 109.827 değişen CI8 indeksi, toplam 158 taşınmış kaynak; iki Riivolution parçası 10.288.704 bayt. Önceki 7.334 fiziksel metin/5.714 tekil/6.205 değişen kullanım ve 12 Türkçe glif korunur.

30.12.2026: Aynı native XTB anahtarlarının İngilizce/Almanca/Fransızca karşılıklarıyla karşılaştırılan 19 menü/kayıt/ayar metni redakte edildi (19 fiziksel karşılık, 1 CPK üyesi). Bilgisayar rakiplerinin zorluğu ve hızlı kayıt uyarıları belirginleştirildi; diğer 9,964 native CPK üyesinin gerçek içeriği, kontrol etiketleri, font, HOME, SurfRide grafikleri, diğer diller ve tüm ses/müzik/video aynen korundu. 2 seyrek parça 10,288,704 B, tam HATA 0; cihaz testi yapılmadı.
31.12.2026: İngilizce native XTB kayıtlarının Almanca ve Fransızca karşılıklarıyla denetlenen 24 başarı unvanı ve 11 Londra Partisi diyaloğu (35 tekil/fiziksel kayıt) redakte edildi. Bayrak değişimi, uzun atlama, paralel bar, senkron yüzme ve şut terminolojisi iyileştirildi; yanlış anlamlar ve yapay cümleler düzeltildi. Önceki seyrek yama ile native CPK karşılaştırmasında yalnız challenge_list.xtb ve athretic_talk.xtb içerikleri değişti; diğer 9.963 üye aynı kaldı. HATA 0: 9.965 CPK kaydı, 7.334 fiziksel/5.714 tekil metin, 6.205 çevrilmiş kullanım, 12 Türkçe glif, 50 görsel etiket, 158 taşınmış kaynak ve 2 parça/10.288.704 bayt. Cihaz/Dolphin testi yapılmadı.

### Ek CI8 menü, kayıt ve yarış arayüzü (31.12.2026)

197 özgün İngilizce SurfRide U8 arşivi, CI8 doku/palet SHA-256 ve gerçek kaynak alanları üzerinden yeniden denetlendi. Üç yeni U8 içindeki dört birebir kaynak dokuya ait 9 eski grafik etiketi aktarıldı; beş yeni U8 içinde 40 fiziksel onay/kayıt, yarış seçimi ve rekor etiketi kaynak görüntüsüne göre yerelleştirildi. İki özgün onay atlası birebir aynı; kayıt ve çıkış düğmeleri, oyuncu verisi/etkinlik rekorları, puan/deneme/toplam/süre, karşılıklı/takım/ortak oyun ve Nintendo WFC sıralaması bağlantısı. Özgün alpha bölge sınırları, 256 renkli CI8 paletler, SWIF/SWTD/U8 yapısı ve buralar dışındaki tüm baytlar korunur. Önizlemeler incelendi. Toplam 99 grafik etiketi / 20 U8, 239.044 değişen CI8 indeksi; 166 taşınmış kaynak, önceki 146 metin/font/HOME kaynağı ve 12 grafik U8 aynen. 9.965 CPK kaydı, 5.714 benzersiz / 7.334 fiziksel metin, 6.205 farklı kullanım ve 12 Türkçe glif. 2 seyrek parça / **14.214.720 bayt, HATA 0**. Ses, müzik, video, diğer diller ve cihaz testi kapsamı değişmedi.

#### Düzenleme çalışma girdileri

`ceviri/surfride_ci8.csv` düzenlenebilir ana tablo. `ceviri/surfride_kaynak.csv` 99 etiketin özgün atlas ölçüleri, native palet ve doku SHA-256 değerleri, FR/GE/IT/SP/DU eş arşiv, üye ve doku referanslarını saklar (diğer diller düzenlenmez). `varliklar/surfride_kaynak/ci8_roi_palette.npz` her özgün/çeviri bölgesinin ayrı indeks dizisini ve 256 renkli RGBA paletini içerir; `etiket_onizleme_*.png` kaynak/çeviri görsel karşılaştırması, `font_donor_masks.npz` ve `font_source.json` özgün fontun ilgili 13 glif maskesini ve yerel kaynak kimliğini korur. 297 grafik dizisi, 99 kaynak referansı ve 13 font maskesi doğrulandı. Çalışma girdileri yaklaşık 1,37 MB; büyük CPK/ISO/medya kopyası oluşturulmadı. Değişikliklerden sonra `python -X utf8 -B araclar/grafik_kaynak_uret.py` ile bu girdiler/önizlemeler yeniden üretilebilir. Normal `yama_uret.py` ve `dogrula.py` zinciri kullanılmaya devam eder.

31.12.2026: mevcut SurfRide NPZ ve donor arşivine ek 9 gerçek oyun/HOME RFNT glifi ve 14 HOME I4 etiket PNG, native kaynak/SHA/metrik planıyla saklandı. Mevcut native font/HOME üyeleri birebir ve tam CPK bağımsız HATA0.

### Tek düzenlenebilir çeviri tablosu (31.12.2026)

`ceviri/metin.csv` eski 15 numaralı yapay parçanın 5.714 satırını (başlık hariç) aynı alan, sıra, denetim kodu ve dil değerleri ile birleştirir. Üretim ve doğrulama bu tek tabloyu okur. Ayrı kaynaklara ait font ve grafik girdileri değişmedi.
