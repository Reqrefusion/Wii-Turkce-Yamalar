# FlingSmash Türkçe yama

## Dolphin kontrolü ve ek kaynaklar

İngilizce kaynakların 12 CSV dosyası da kapsanıyor. Ek beş tablo \`ceviri/ek_dil\` içinde. Bunlar İngilizce dil seçimiyle çalışır. 67 CSV ve 58 font toplam 125 hedefe yazılır. Menü düğmeleri ve görsel başlıklar ayrı dokulardır. 0x28 akışı dört baytlık küçük sonlu sözcüklerle çözülür. Menü ve eğitim fontları IA4 biçiminde yeniden sıkıştırılır.

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | FlingSmash |
| Title ID | `R22P01` |
| Bölge | PAL |
| WBFS klasörü | `FlingSmash [R22P01]` |
| Kaynak imaj | `E:\wbfs\FlingSmash [R22P01]\R22P01.wbfs` (1432 MiB) |
| Veri dosyası sayısı | 1122 |
| Durum | Tamamlandı — 7 diyalog CSV'si (92 çeviri grubu) 9 dil koduna yazıldı; RFNA fontlar RFNT'ye dönüştürülüp Türkçe glifler eklendi; Riivolution yaması hazır. |
| Aday dosyalar | CSV:182, font:125, metin:2 |
| Dosya listesi | [`raporlar/dosya-listeleri/R22P01.txt`](../raporlar/dosya-listeleri/R22P01.txt) |
<!-- OTOMATİK:SON -->

## Durum: ÇEVİRİ VE FONT DESTEĞİ TAMAMLANDI

- Diyalog dosyaları: `files/event/ev_*mes.en.csv` (7 dosya; `{{F40}}`, `{{P0}}`, `{{C184,37,37}}`
  gibi kontrol etiketleri korunarak 92 konuşma grubu çevrildi).
- Çeviri tabloları `ceviri/msbt/` altında; her dosya 9 dil koduna (`en, fr, ge, it, jp, sp, ue, uf, us`)
  yazıldı (62 CSV).
- **RFNA font çözümü:** `event/font_{ed,ep,op}/en/poko_*.brfna` dosyaları RFNA arşiv fontuydu
  (`GLGR`, `FINF`, `TGLP` `texType=0x8000` / 0x28 sıkıştırmalı 17 sheet).
  - Sheet'ler 0x28 Huffman codec'i ile açıldı (128×256 I4, 3×5 hücre).
  - Fontlar ham I4 sheet'li **RFNT** yapısına dönüştürüldü ve `brfnt_tr` ile `ğ, Ğ, ı, İ, ş, Ş`
    glifleri eklendi; aynı isimle `poko_*.brfna` olarak yazıldı.
  - 6 font × 9 dil = 54 font dosyası.
- **Riivolution yaması:** `yama/riivolution/R22P01.xml` + 62 CSV + 54 font = **116 dosya, ~14,07 MB**.
- **Doğrulama:**
  - 7 CSV'de 92 grup; `{{...}}` kontrol etiketleri kaynakla aynı: 0 hata.
  - 6 fontun tamamı RFNT olarak okunup `ğ, Ğ, ı, İ, ş, Ş` glifleri doğrulandı.
  - XML'de 116 dosya mevcut, eksik yok.
- **Test edilmedi** (Dolphin/gerçek cihaz görünüm kontrolü bekliyor).

## Çalışma dosyaları

- Çeviri: `ceviri/msbt/*.en.csv`
- RFNA→RFNT dönüştürücü: `araclar/rfna_donustur.py`
- Üretim: `python -X utf8 "araclar/yama_uret.py"`
- Kalite taraması: `python -X utf8 araclar/kalite_tarama.py --proje "FlingSmash [R22P01]"`

## 27.12.2026 redaksiyon ve onarım

- Özgün yerel kaynaktan 166/166 satır (7 CSV, 92 grup) karşılaştırıldı; 158 Türkçe satır düzeltildi. 2 İngilizce kalan satır çevrildi, konumu değişmiş etiketler kaynak satırına döndürüldü.
- RFNT CMAP tarama tablosundaki u16 kayıt sayısı ve karakter/glif sırası artık doğru okunup yazılıyor. Önceki hatalı sayım ve eşlemeler özgün altı RFNA fontundan yeniden üretildi; kullanılan eski karakterlerin glifleri piksel düzeyinde aynı, tüm Türkçe harfler mevcut. 54 font ve 62 CSV yenilendi.
- Üretici mevcut yamayı silmiyor, hatalı grup/boş çeviri/kontrol etiketi yazmadan reddediliyor. Regresyon testi başarılı; bağımsız dogrula.py 166×9 diyalog, 54 font, 116 dosya: HATA 0. Cihaz/Dolphin testi yapılmadı.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` gerçek FST'deki 13 dil bankasının 107 UTF-8 CSV dosyasını bankaya özgü sayısal grup ID üzerinden karşılaştırır: en/fr/ge/it/jp/sp ve ayrı ue/uf/us bölge kodları; NL yoktur. 307 farklı banka/grup ID, 2.731 dil-grup oluşumu. Birden fazla fiziksel satıra ayrılan veya aynı sayısal grup ID'yi tekrar eden özgün iletiler sıra düzenindeki JSON dizi olarak korunur; farklı diller arasındaki satır sayısı değişebildiği için fiziksel indisle yapay eşleme yapılmaz. Mevcut yedi çevrilmiş bankanın 166 fiziksel satırı, 92 açık sayısal grup satırı ve 63 benzersiz banka/grup ID'si TR sütununda aynen saklanır. Diğer özgün tutorial, first-message, genel yerelleştirme ve test bankaları yalnız kaynak karşılaştırmasıdır, yamaya eklenmedi. Eksik locale ve grup ayrı işaretlenir.

`ceviri/dil_karsilastirma_fiziksel.csv` 7.274 özgün satırı (yorumlar, bağlanamayan satırlar ve boş devam anahtarı dahil) gerçek byte ofseti, byte uzunluğu, raw satır hex'i, UTF-8 metin ve kontrol etiketinin byte konumu/hex'i ile saklar; BOM ve satır sonları dahil her özgün dosyanın tamamı yeniden kurularak bayt düzeyinde doğrulanır. `ceviri/dil_kaynaklari.json` kaynak SHA-256 ve boyutları belgeler. Mevcut canonical çeviri tabloları, 116 yama dosyası/XML ve fontlar değişmedi.

`python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` seçmeli gerçek locale CSV'leri çıkarır ve denetler; `--check` mevcut yerel kaynaklarla salt okunur doğrulamadır. Cihaz/Dolphin testi ayrı kapsam.

## Düzenlenebilir Türkçe font girdileri (31.12.2026)

varliklar/fontlar/glyph_plan.json ve iki I4 PNG şeridi, altı fiziksel RFNA kaynak fontu (iki benzersiz kaynak SHA-256) ve 54 fiziksel RFNT yama kopyasının 12 benzersiz Türkçe glifini saklar. 324 fiziksel Türkçe glif eşlemesi; özgün atlas kopyalanmaz. RFNA/RFNT/atlas SHA, altı emekliye ayrılan U+E002–U+E007 eşleme kodu, altı yeni (önceden eşlenmemiş) hedef hücre kaynak piksel/metrik SHA, temel donor metrik/bitmap SHA ve native hedef hücre konumu kayıtlı. Üretici PNG maskelerini tüketir; bağımsız dogrula.py tüm eski gliflerin ve metriklerin yanı sıra hedef altı hücre dışındaki her I4 nibble değerini, fiziksel dil kopyalarını ve PNG-native eşleşmesini denetler. PNG boyutunu ve 17 katı yoğunluk seviyelerini koruyarak düzenleyin. python araclar/font_work.py doğrulanmış mevcut yamadan başlangıç şeritlerini dışa aktarır (düzenlenen PNG dosyalarını önce saklayın). 116 payload ve XML ile canonical/kaynak karşılaştırma CSV dosyaları SHA256 birebir. Cihaz/Dolphin testi yapılmadı.

01.01.2027: 166/166 canonical diyalog satırı (7 native CSV, 92 grup) sırayla kaynakla okundu. Adaylar FR/DE/IT/ES/JP gerçek banka-grup değerleriyle karşılaştırıldı; 14 TR satırı/126 fiziksel kullanım (4 CSV ×9) düzeltildi. Tekil/çoğul anlatım ve karanlık bariyer, son karşılaşma, alaycı diyaloglar. Native grup ID, her satırdaki kontrol dizisi ve kaynak banka alanları aynen. DIL HATA0 107 özgün CSV/7.274 fiziksel satır/2.731 grup occurrence; native HATA0 166 diyalog/62 CSV/54 font/116 FST 14.745.546 B. Yalnız 36 mesaj dosyası değişti, 54 font, kalan 26 mesaj, XML aynı. Cihaz testi yok.
