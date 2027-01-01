# Punch-Out!! Türkçe yama

<!-- OTOMATİK:BASLANGIC -->
| Alan | Değer |
|---|---|
| Oyun | Punch-Out!! |
| Title ID | `R7PP01` |
| Bölge | PAL |
| WBFS klasörü | `Punch Out [R7PP01]` |
| Durum | Tamamlandı — NLOC `english.loc` 899 kayıt, 821 kaynak metinden farklı Türkçe çıktı; iki `.res` fonta (geneva/geo 36) `ğ, Ğ, ı, İ, ş, Ş` glifleri eklendi; 3 dosyalık Riivolution yaması hazır. |
<!-- OTOMATİK:SON -->

- **Metin:** `files/art/fe/english.loc` (NLOC): 899 kayıt, UTF-16BE. 821 Türkçe değişim, 78 değişmemiş kaynak kayıt; 702 `{p}`, `{0}`, `{clr:...}` kontrol kodu birebir. Önceki üretici İngilizce kaynak dosyasını yamaya kopyalıyordu; WIT ile ayrı özgün çıkarma eşitliği doğrulandı ve `ceviri/nloc.csv` tablosundan gerçek NLOC üretimi eklendi. NLOC başlığı, 899 anahtar ve havuzun özgün fiziksel sırası korunuyor; ofsetler UTF-16 kod birimiyle yeniden hesaplanıyor. 35 anlam/akıcılık düzeltmesi uygulandı.
- **Font:** `files/art/fe/fonts/northamerican_genevacndn36.res` ve `northamerican_geo36.res`:
  - `.res` yapısı: 0x60 başlık, iki sayfa × 0xAAB00 (512×512 IA8 GX swizzle + mip), 0x155660'ta NLG Font Description footer'ı.
  - Atlas: 7 satır × 72 px, kolon `x = 3 + kümülatif Width`, satır dolunca (`x+w>512`) alt satır, 7 satır sonra sonraki sayfa.
  - Kaynakta küçük harfli `width` kaydı da dahil 194 özgün glif bulunur. Footer uzunluğu (RES dizin alanı 0x40) gerçek END konumuna göre güncellenir, dosya 32 bayta hizalanır. Sayfa 1 boş satırlarına `ğ(287), Ğ(286), ı(305), İ(304), ş(351), Ş(350)` eklendi; footer'a ilgili `Glyph` satırları yazıldı.
- **Yama:** `yama/riivolution/R7PP01.xml` + `english.loc` + 2 `.res` font = **3 dosya** (2.905.660 bayt, XML hariç).
- **Doğrulama:** `python -X utf8 -B araclar/dogrula.py`: HATA 0. NLOC 899 gerçek kaynak kaydı ve 702 kontrol belirteci; iki fontta 200 glif (194 özgün metrik/piksel aynen, 6 yeni glif), yeni hücreler dışında tüm atlas ve diğer payload baytları aynen; RES boyut/hizalama ve XML/FST doğrulandı. Üretim: `python -X utf8 -B araclar/yama_uret.py`.
- **Test edilmedi** (Dolphin/gerçek cihaz).

## Kaynak dil karsilastirmasi ve glif girdileri

varliklar/source_comparison/ native NLOC hash anahtarina gore 899 x 10 = 8990 kaynak kayit, UTF16 metin/SHA/ofset ve birebir kontrol belirteci dizisi. 7 yerellesmis dil kopyasi, EN, id.loc ve longest.loc ayri rol; eksik/eslesmeyen anahtar 0, bos yerel 31 acikca kayitli. python araclar/source_comparison.py ile HATA 0. varliklar/native_glyphs/ iki RES fontun 12 Turkce LA PNG hucresi ve kaynak/donor/metrik manifesti: varsayilan uretici bu girdileri tuketir. Iki font staging byte-exact ve bagimsiz HATA 0. Canonical CSV/yama degismedi; kaynak atlas/cache kopyalanmadi.

31.12.2026: 26 anlatım/arayüz ifadesi gerçek eşleşen EN/FR/DE/ES yerelleştirme kayıtlarıyla karşılaştırılıp düzeltildi. Exhibition → Gösteri Maçı (ilgili bütün atıflar), hedefe odaklanma, nakavt deyimleri, Great Tiger tekil mücevheri ve kontrol düzeni netleştirildi. Kaynak anahtar ve karşılaştırma kimlikleri `raporlar/2026-12-31-redaksiyon-kaynak.json` içinde; kaynak arşivi/iki font aynı. 899 NLOC / 702 kontrol kodu, 3 FST 2.905.690 B HATA0; tüm 8.990 kaynak karşılaştırma kaydı HATA0.

01.01.2027: 899/899 canonical EN/TR metin tek tek okundu; FR/DE/IT/ES kaynakları adaylarda eşleşen NLOC anahtarlarıyla karşılaştırıldı. 23 TR düzeltme/23 fiziksel kayıt; kariyer ve Doc Louis diyalogları, oyun kumandasının analog yön komutları, süre hedefi ve nakavt koşulu, espriler. 702 özgün kontrol işareti aynı; source HATA0 8.990 fiziksel veri, native HATA0 899 kayıt/821 EN-farklı/iki font 194+6 glif/3 FST 2.905.640 B. Yalnız english.loc değişti; iki font/XML aynen. Cihaz testi yok.
