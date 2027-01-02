# Cars 2 Türkçe yama durumu

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Cars 2 |
| Title ID | `SCYY4Q` |
| Bölge | EURO |
| WBFS klasörü | `Cars 2 [SCYY4Q]` |
| Kaynak imaj | `E:\wbfs\Cars 2 [SCYY4Q]\SCYY4Q.wbfs` (1644 MiB) |
| Durum | Resmi Türkçe mevcut — oyun diskinde Türkçe yerelleştirme dosyaları var; ek çeviri/yama gerekmez. |
<!-- OTOMATİK:SON -->

## Resmi Türkçe dosyalar

- `files/assets/lang/lang.zip`:
  - `turkish_rvl.dct`
  - `turkish_win32wii.dct`
  - `turkish_rvl_all.chars`, `turkish_rvl_default.chars`
- `files/assets/ui/languageselection/` ve `langselectnames/` içinde Türkçe dil seçimi görselleri.
- `files/UI/Icons/Languages/Language_Turkish_tex.nif`, `files/UI/Localized_Logos/TMP_DEM2_Black_TUR_tex.nif`.

Oyunun kendi dil menüsünden Türkçe seçilebiliyorsa ek yama gerekmez. Cihaz/Dolphin testi yapılmadı.

### Resmi özgün dil arşivi
Orijinal lang.zip içindeki 19 gerçek dil/varyant (resmi TR dahil), RVL 2766 native anahtar/52554 fiziksel kaynak; Win32Wii 7352 native anahtar/139688 fiziksel kaynak. İki StringIDs banka (10118 yardımcı kayıt) ayrı, dil olarak gösterilmez. 40 DICT üyesinin tüm özgün byte değerleri, native header/offset/UTF8 ve ZIP CRC/SHA doğrulandı. `python -B araclar/dil_karsilastirma.py --check` DIL HATA 0. Resmi Türkçe oyun kaynağı değişmedi; ek yama üretilmedi.

## Açılış kayış ekranı yaması (02.01.2027)

Wii'de Türkçe sistem dili olmadığı için oyunun açılıştaki bilek kayışı ekranı İngilizce geliyordu.
`yama/riivolution/SCYY4Q.xml` yalnız bu ekranı Türkçeleştirir (Dolphin'de görüldü); oyunun metinleri için resmî Türkçe kullanılır.
Yeniden üretmek: `python -X utf8 -B araclar/kayis_ciz.py --id SCYY4Q`.
