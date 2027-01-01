# Tom Clancy's Ghost Recon Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Tom Clancy's Ghost Recon |
| Title ID | `SGHE41` |
| Bölge | PAL |
| WBFS klasörü | `Tom Clancy's Ghost Recon [SGHE41]` |
| Durum | Kısmi — NLOC 771 kayıt; üç native .res font onarıldı, toplam 4 FST ve bağımsız HATA 0. İki fontun tam Türkçe glif kapsamı henüz tamamlanmadı. |
<!-- OTOMATİK:SON -->

- **Metin:** files/art/FE/english.loc (NLOC, UTF-16BE): 771 fiziksel kayıt, 722 farklı kaynak dize, 714 gerçek değişen. Mevcut Türkçe payload 73.590 B SHA-256 birebir. Hash tablosu, karakter-birimli ofsetler ve native UTF-16BE bağımsız doğrulandı.
- **Fontlar:** iki özgün TANGO_CHARLIE_BOLD20 ve REG14 12/12; Impact18 10/12 (öÖ eksik), TANGO_CHARLIE_REG20 6/12 (çÇöÖüÜ eksik), waukegan20 12/12. 28 yeni gerçek native glyph kaydı. Font→metin runtime bağlamı kanıtlanmadığından tüm oyun kapsamı kısmi.
- **Yama:** SGHE41.xml + english.loc + üç .res = 4 gerçek FST, 520.790 B. Bağımsız HATA 0; font kapsamı yukarıda açıkça belirtilmiştir.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## 31.12.2026 native font yapı ve üretim onarımı

Eski ana üreticinin yama dizinini topluca silmesi üç fontu kaldırıyordu. Artık NLOC ve font planı tek güvenli üretimde birleştirilir. Beş özgün .res dosyası gerçek outer resource tablosu (hash, 32-bayt ofset birimi, kaynak boyutu) ile çözüldü. WII/USH texture data kaynakta resource +0x70, mip boyutları native header ile eşleşir; glyph hücreleri x=0 başlayıp x=0 satır/sayfa sarmasıyla yerleştirilir. Her özgün glyph rect dışı base atlas sıfırdır. Eski +0x58, 3px wrap, footer resource size ve directory padding hataları giderildi. Mevcut NLOC payload hiçbir bayt değişmedi.

Impact18 10 yeni glyph, REG20 6 yeni ve waukegan20 12 yeni; REG20 yalnız yeni gliflerin boş sağ padding sütunlarından toplam 10 piksel keser, donor ink/advance/offset değişmez. Başka fontlarda donor genişlikleri aynı. Özgün glyph kayıtları, kerning/footer, diğer resource header/padding, eski base/mip pikselleri byte-exact. Alt mip yalnız bütünüyle yeni glyph hücresine düşen ve özgün texeli sıfır olan bölgede güncellenir. Kaynak ve Türkçe glyph şeritleri görsel olarak incelendi.

Düzenlenebilir 3 native LA PNG (2.433 B) + 16.653 B JSON kaynak-SHA/glyph/ROI planı varliklar/fontlar/ altında tutulur. Kaynak atlas kopyası yok; font_uret.py export/check/preview/rebuild-fonts, font_native.py native üretici ve font_dogrula.py bağımsız verifier. dogrula.py NLOC, XML, font metadata/glyph ve base/mip korunumunu doğrudan denetler. Tam 12/12 olmayan fontların hangi çevrilmiş metinlerde kullanıldığı mevcut kaynak çıkarımından kesin kanıtlanmadı; runtime/Dolphin testi yapılmadı.

31.12.2026: Kaynak NLOC dil arşivi. Gerçek FST `art/FE/{english,french,german,italian,spanish,id}.loc` bankalarında 771 özgün, benzersiz hash ve aynı ordinal dizisi bulunur. `ceviri/kaynak_diller/dil_karsilastirma.csv` İngilizce, Fransızca, Almanca, İtalyanca, İspanyolca 3.855 fiziksel kaynak değerini (3.084 ek dil kaydı), 771 gerçek `id.loc` kimliğini (çeviri dili değil) ve her bankanın native UTF-16BE karakter-birimi offsetini saklar. `nloc_manifest.json` özgün 20 B başlıkları ve SHA-256 değerleriyle altı NLOC kaynağını byte-exact yeniden kurar. `python araclar/nloc_kaynak.py` HATA 0, `--export` yalnız kaynak arşivini yeniden üretir. EN/TR canonical, dört eski yama hedefi ve XML SHA birebir; `dogrula.py` HATA 0, 520.790 B.

## Eksik gliflerin yer analizi (01.01.2027)

- Impact18 (öÖ): 128×128, 3 sayfa, 9 satırın tamamı dolu. Yer açmak için Türkçe metinde geçmeyen sembol kayıtları (ör. `®`, `@`) kaldırılıp atlas yeniden dizilmeli.
- TANGO_CHARLIE_REG20 (çÇöÖüÜ): tek 256×256 sayfa dolu; kullanılmayan yalnız `"` ve `q` var, yeterli değil. Yeni atlas sayfası ve kaynak tablosu girdisi gerekir; sayfa girdisi özetinin oyunda nasıl çözüldüğü doğrulanmadı.
- İki değişiklik de çalışma anında denenmeden güvenli sayılmaz; fontlar değiştirilmedi.
