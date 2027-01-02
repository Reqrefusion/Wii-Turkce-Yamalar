# Zack & Wiki: Quest for Barbaros' Treasure Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Zack & Wiki: Quest for Barbaros' Treasure |
| Title ID | `RTZP08` |
| Bölge | PAL |
| WBFS klasörü | `Zack and Wiki - Quest for Barbaros' Treasure [RTZP08]` |
| Durum | Tamamlandı — TRES mesaj havuzunda 4344/4617 kayıt çevrildi; UNBlew.brfnt fontuna Türkçe glifler eklendi; Riivolution yaması hazır. |
<!-- OTOMATİK:SON -->

## Durum

- **Metin:** `files/Message/msgENG.dat` — `TRES` konteyneri:
  - 0x20 başlık + 4617 × 16 bayt ofset tablosu; havuz başı `0x120b0`, 16 baytlık sabit ön ek (`In Progress`) ve 16 bayta hizalanmış NUL sonlu **UTF-8** dizeler.
  - 4617 kayıttan **4344'ü kaynak metinden farklı Türkçe**; kalanlar boş, yalnız etiket/noktalama veya birkaç ad/ünlem.
  - `<L>`, `<T>`, `<C:n>`, `<F:n>`, `<V:n>`, `<W>`, `<B:n>` gibi 186 çeşit oyun etiketi yer tutucu olarak korundu (etiket multiset'i birebir aynı; tüm güncel kayıtlar denetlendi).
- **Font:** `files/Message/Font/UNBlew.brfnt` (BRFNT v0x104, TGLP fmt 0/I4, 66×61 hücre):
  - `ş, Ş, ç, ö, ü, Ç, Ö, Ü` zaten vardı; `ğ, Ğ, ı, İ` eklendi (brfnt_tr altı Türkçe glifi ekler).
- **Yama:** `yama/riivolution/RTZP08.xml` + `files/Message/msgENG.dat` + `files/Message/Font/UNBlew.brfnt` = **2 dosya, 950.336 bayt**.
- **Doğrulama:**
  - Yamalı TRES yeniden çözüldü: 4617 kayıt, 4344 çevrilmiş, etiket uyuşmazlığı 0, ofsetler artan.
  - Yamalı fontta `ğ, Ğ, ı, İ, ş, Ş, ç, ö, ü, Ç, Ö, Ü` tamamı CMAP'te; glif hücrelerinde dolu piksel doğrulandı; çevrilen metinlerin tüm karakterleri fontta mevcut (`U+3000` orijinal metinde de olan boşluk).
  - XML'de 2 dosya var, eksik yok.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Araçlar

- `araclar/tres.py` — TRES okuma/yeniden yazma.
- `araclar/yama_uret.py` — `ceviri/msbt/RTZP08.csv` + kaynak dosyalardan yamayı üretir.
- `ceviri/msbt/RTZP08.csv` — `anahtar,EN,TR` (4617 satır).


28.12.2026: 438 kullanıcı düzenlemesi işlendi. 44 satırın `<L>` yerleşimi özgün kontrol sayısına göre, kullanıcının kelimeleri değiştirilmeden onarıldı. 4.617 native TRES kayıt, 4.328 değişen metin, 4 yeni BRFNT glifi ve 12 Türkçe harf, HATA 0.

## Redaksiyon (30.12.2026)

- 4.617 kaynak kayıt tarandı; İngilizce ile BRI/FRN/GER/ITA/SPA TRES
  tablolarının kayıt kimlikleri ve metinleri karşılaştırıldı. 100 benzersiz
  ifade / 147 TR satırı düzeltildi. Goon → Fedai (Fransızca Sbire,
  İspanyolca Matón gibi genel karakter adı); Yılan Kıskacı, Yarasa
  Şemsiyesi, Hizmetkâr Mumya ve Kâhin yazımı tutarlı hale getirildi.
- Önceden 4.328 yerine şimdi **4.344** kaynak metninden farklı Türkçe kayıt
  vardır (16 yeni Fedai adı). Kalan 273 kaydın 136'sı boş/yalnız etiket,
  10'u noktalama/simge, 127'si özel ad, arcade oyun adı veya ünlemdir.
  Kaynak EN sütunu ve BGM/SFX metinleri değişmedi; yalnız EN mesaj
  kaynağı Türkçeleştirilir.
- TRES okuma/bağımsız doğrulama, gerçek kayıt sayısı, tablo başlığı,
  16 bayt hizalı sıralı ofset, NUL sonu ve sıfır dolgu, kayıt
  bilgileri, <L>/<R> yerleşim sayısı ve diğer tüm kontrol etiketlerinin
  özgün sırasını denetler. PAL dillerinin 16–48 baytlık farklı ön
  ekleri de desteklenir. Diğer dil dosyaları değiştirilmez.
- Paylaşılan UNBlew fontunun önceki dört glif yaması, kullanılmayan
  glifleri yeniden eşliyordu; iki tire aliası da değişmişti (GER/SP
  kaynaklarında uzun tire kullanılıyor). Artık tüm özgün eşlemeler
  korunarak 4 Türkçe glif **yeni hücrelere** eklenir. 17 → 18 doku
  sayfası, 253 → 257 eşleme; 253 özgün glifin piksel/metrikleri birebir,
  12/12 Türkçe ve kullanılan tüm yazı karakterleri mevcut.
- `python -X utf8 araclar/dogrula.py` bağımsız TRES/RFNT/XML denetimi:
  **HATA 0**. İki yama dosyası (359.328 B mesaj, 591.008 B font,
  toplam 950.336 B) tam yeniden üretimde SHA-256 birebir; XML değişmedi.
  Ses, müzik, video ve şarkı sözleri korunmuştur. Dolphin/cihaz testi
  yapılmadı.

## Özgün kaynak dilleri

`ceviri/dil_karsilastirma.csv` 7 gerçek TRES dil bankasını (ENG, BRI, FRN, GER, ITA, SPA, JPN) 4.617 özgün native kimlikte karşılaştırır; 32.319 fiziksel kaynak kayıt (30.852 dolu). Farklı bölgesel İngilizce BRI ayrı kaynak; NL/KO locale yoktur. Bütün dillerde TRES header ve 12 baytlık kayıt metadata vektörü birebir aynıdır. Ayrıca diskteki özgün `MessageId.H` enum 4.618 ID içerir: ilk MSGID_DUMMY kaynak havuzunun ön ekidir, kalan 4.617 ID'nin Japonca yorum baytları native JPN metin satırlarına birebir eşleşir; böylece canonical msg_0..4616, gerçek native enum ID'leri ve ordinal +1 ilişkisi kanıtlanmıştır.

Japonca TRES CP932, diğer altı banka UTF-8'dir; bütün 7 özgün TRES dosyası source metin, NUL/padding, mutlak/göreli offset ve header/metadata/prefix üzerinden byte-exact geri kurulup doğrulanır. Her dilin kontrol etiketlerinin byte ofseti/hex değeri aynen saklanır. Kaynak boş durumlar ve 7 ayrı dummy ön ek manifestte korunur. Diskteki Message.xls geliştirme kaynak dosyasıdır; özgün runtime dil bankaları yerine kullanılmamış ve repo içine kopyalanmamıştır.

`ceviri/dil_kaynaklari.json` 7 TRES ve MessageId.H gerçek FST kaynak SHA-256 ve boyutlarını belgeler. `python -X utf8 -B araclar/dil_karsilastirma.py --extract --export --check` yalnız bu 8 seçmeli özgün dosyayı diskten okuyup doğrular; `--check` mevcut yerel kaynaktan salt okunur doğrulama. Mevcut canonical EN/TR, iki yama dosyası/XML, fontlar, ses/müzik/video değiştirilmedi.

31.12.2026: dört gerçek UNBlew I4 native PNG glifi, kaynak/bağış glifi metrik, ROI ve SHA planı `varliklar/font` altında; üretici varsayılan bu maskeleri kullanır. Metin ve font birebir, bağımsız RFNT HATA 0.

## Arayüz resim yazıları

Menü, düğme, sonuç ve jenerik yazıları resim olarak saklanır; 173 doku Türkçe çizildi (12 arşiv).
Yeniden üretmek için: `python -X utf8 araclar/resim_yazi.py` ve ardından depo kökünde
`python -X utf8 araclar/gorsel_metin.py --tara --id RTZP08`. Oyun içi menülerde görsel olarak henüz denenmedi.
