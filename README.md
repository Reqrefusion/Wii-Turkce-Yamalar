# Wii-Türkçe-Yamalar

Wii oyunları için yaptığım veya yapmakta olduğum Türkçe yamalar.

Sanat eseri asla bitmez, sadece terk edilir. Türkçe yamalar için de böyle düşünüyorum. Bu nedenle yamaları herkese açık ve kolayca değiştirilebilir yapmak gerektiği fikrini burada da uyguluyorum. Her oyun kendi klasöründe, kaynak dosyaları ve üretim araçlarıyla birlikte durur. Düzenlemek, düzeltmek veya eksik gördüğünüz yeri tamamlamak için ilgili oyunun `README.md` dosyasına bakın.

Oyun imajları (WBFS/ISO) telifli içerik olduğu için bu depoya **girmez**. Depoda yalnızca çeviri tabloları, betikler, belgeler ve üretilmiş yama dosyaları bulunur. Çalışma kopyaları `calisma/` klasörlerinde tutulur ve `.gitignore` ile dışarıda bırakılır.

## Sürüme göre güvenli paketleme

Dağıtım için boş bir hedef klasör seçin. Örneğin tek oyun için depo kökünden
`python -B araclar/riivolution_paketle.py calisma/paketler --id SF8P01` çalıştırın.
`--id` verilmezse her XML için ayrı bir ZIP üretilir. Mevcut ZIP dosyaları korunur.
Paketleyici yerel WBFS envanterinden alınan `araclar/disk_surumu.json` ile geliştirici ve disk sürümünü sınırlar.
Kaynak XML'ler bazı oyunlarda manifest özetiyle doğrulanmış olduğundan bu filtreler dağıtım kopyasında uygulanır.
Farklı bir revizyon için önce kaynak uyumluluğunu doğrulayın. Kurulumda ilgili ZIP'in içindeki
`riivolution` klasörünü SD kartın köküne çıkarın. WBFS dosyasını değiştirmeyin.

`wii_cek.py --temizle` yalnız aracın işaretlediği varsayılan kaynak klasöründe çalışır.
Özel hedefleri ve eski işaretsiz klasörleri silmez. Başarısız veya boş WIT çıktıları yayımlanmaz.
Özel XML eşlemelerini korumak için ilgili oyunun kendi üreticisini kullanın.

## Büyük dosyalar (oyun bazlı GitHub Releases)

50 MiB üstündeki 7 yama dosyası Git geçmişinde tutulmaz. Bu dosyaların bulunduğu 7 oyunun tam yama paketi
kendi GitHub Release sürümünde oyunun kimliğiyle (`S2EP41`, `SMOY41`, `R6OP78`, `SJDX41`, `SJTP41`,
`SX4E01`, `S2UP41`) ve `<ID6>.zip` varlığıyla yayımlanır. Eşleme, boyut ve SHA-256 değerleri
`buyuk-dosyalar/manifest.json` dosyasındadır. Depoyu klonladıktan sonra eksik büyük dosyaları ilgili
sürümün ZIP'inden çıkarıp doğrulamak için:

```powershell
python -X utf8 araclar/buyuk_indir.py
python -X utf8 araclar/buyuk_indir.py --dogrula
python -X utf8 araclar/buyuk_indir.py --id S2EP41
```

Çıkarılan dosyalar `.gitignore` ile Git dışında bırakılır. Paketleme ve `riivolution_dogrula.py --git`
denetimi bu dosyalar yerindeyken çalışır.

## Belgeler

- [Wii Oyun Envanteri](raporlar/Wii_Oyun_Envanteri.md) — `E:\wbfs` içindeki 111 oyunun listesi (ID, bölge, boyut, klasör).
- [Dosya Taraması](raporlar/DOSYA_TARAMASI.md) — her oyunun dosya sistemi ve çeviri adayı dosya türleri (msbt, csv, font, arşiv...).
- [Katkıda bulunma](KATKIDA_BULUNMA.md) — klasör düzeni, çeviri kuralları ve araç kullanımı.
- [Ortak araçlar](araclar/README.md) — depo kökündeki araçların listesi.

## Araçlar

- [`araclar/envanter.py`](araclar/envanter.py) — `wit list` çıktısından oyun envanteri üretir.
- [`araclar/dosya_tara.py`](araclar/dosya_tara.py) — her oyunun dosya listesini çıkarır, çeviri adayı türleri sayar.
- [`araclar/proje_olustur.py`](araclar/proje_olustur.py) — her oyun için klasör ve `README.md` iskeletini üretir/günceller.
- [`araclar/msbt/msbt_arac.py`](araclar/msbt/msbt_arac.py) — MSBT (`.msbt`, `.msbt.lz`) dosyalarını CSV'ye dökme ve geri paketleme aracı.
- [`araclar/msbt/toplu_dokum.py`](araclar/msbt/toplu_dokum.py) — dil klasörlerini (`EU_English`, `EU_French`, ...) çok dilli CSV'de birleştirir.
- [`araclar/brfnt_kapsama.py`](araclar/brfnt_kapsama.py) — BRFNT yazı tiplerinin Türkçe harf kapsamasını denetler.
- [`araclar/brfnt_tr.py`](araclar/brfnt_tr.py) — BRFNT yazı tiplerine `ğ, Ğ, ı, İ, ş, Ş` gliflerini ekler.
- [`araclar/wii_cek.py`](araclar/wii_cek.py) — WBFS'den yalnızca gerekli dosyaları seçerek çıkarır (disk dostu).
- [`araclar/riivolution_xml.py`](araclar/riivolution_xml.py) — yama klasöründen `riivolution.xml` üretir.
- [`araclar/kalite_tarama.py`](araclar/kalite_tarama.py) — CSV/TSV çeviri tablolarını denetler (eksik, aynı kalan, yer tutucu farkı...).

`wit` (Wiimms ISO Tools v3.05a, cygwin64) `araclar/wit/` altında hazır durur. Yeniden indirmek gerekirse: <https://wit.wiimm.de/download/wit-v3.05a-r8638-cygwin64.zip> (SHA-256: `049670558970f0cea2796d68e0ba1e48491474b5708bf12a95ab8a185f4e59c1`).

## Nasıl çalışıyoruz

Wii'de 3DS'teki gibi tek bir "yama klasörü kopyala" sistemi yoktur. İki yol kullanıyoruz:

1. **Riivolution (tercih edilen):** Orijinal ISO/disc hiç değişmez. Düzenlenmiş dosyalar SD karta `riivolution/<ID6>/` altına konur, `riivolution/<ID6>.xml` hangi dosyanın nereye gideceğini söyler. Dolphin'de *Load Game → Start with Riivolution Patches* ile, gerçek cihazda Riivolution kanalı veya USB Loader GX / WiiFlow üzerinden çalışır.
2. **xdelta/PPF yaması (gerekirse):** Değişen dosyalar ISO'ya gömülüp aradaki fark küçük bir yama olarak dağıtılır. Dağıtımı kolaydır ama değiştirilmiş ISO üretir.

Temel iş akışı:

```
WBFS/ISO (E:\wbfs) --wit--> dosya sistemi --araç--> düzenlenebilir kaynak (ceviri/)
      --çeviri + font düzeltmesi--> üretim (yama/riivolution/<ID6>/)
      --Dolphin / gerçek cihaz--> test
```

## Ortak klasör düzeni

Her oyun kendi klasöründe tutulur. Klasör adı WBFS klasörüyle aynıdır ve Title ID'yi köşeli parantez içinde taşır (`Wii Play - Motion [SC8P01]` gibi). Yalnız ihtiyaç duyulan alt klasörler bulunur:

| Klasör | İçerik |
|---|---|
| `ceviri/` | Düzenlenecek çeviri tabloları (CSV/TSV) ve sözlükler |
| `araclar/` | O oyuna özel üretim, düzenleme ve doğrulama betikleri |
| `varliklar/` | Font ve görsel çalışma kaynakları |
| `kaynaklar/` | Üretim girdileri, karşılaştırma için orijinal dosyalar, referanslar |
| `belgeler/` | Kullanım ve teknik açıklamalar |
| `raporlar/` | Denetim ve test kayıtları |
| `yama/` | Üretilmiş yama çıktısı: `riivolution/<ID6>.xml` ve `riivolution/<ID6>/` (SD karta olduğu gibi kopyalanır) |
| `calisma/` | Geçici çıktılar ve çalışma kopyaları (git dışında) |

## Durum

Envanterdeki tüm oyunlar için klasör ve README oluşturulmuştur. Çeviri çalışması dosya yapısı çözüldükçe oyun oyun başlatılır; güncel durum [raporlar/DURUM.md](raporlar/DURUM.md) dosyasında özetlenir. Oyun bazlı ilerleme ilgili oyunun `README.md` dosyasındadır.
