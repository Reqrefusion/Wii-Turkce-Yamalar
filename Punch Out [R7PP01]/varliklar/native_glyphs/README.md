# Düzenlenebilir Türkçe harf hücreleri

İki `.res` fontu için altışar, toplam 12 LA PNG (ğ Ğ ı İ ş Ş). Her PNG 72 piksel yüksekliğindeki özgün hücrenin iki baytını (RGB5A3: yüksek bayt L, düşük bayt A kanalında) birebir tutar; kanal sırasını, kipi ve boyutu koruyun. `manifest.json` özgün font SHA'sını ve hücre konumlarını kaydeder. Üretici varsayılan olarak bu PNG'leri kullanır; `R7PP01_GLYPH_MODE=generated` harfleri özgün harflerden yeniden türetir.

## Font biçiminde dikkat edilecekler

- Sayfa verisi başlıktan `0x60` bayt sonra başlar (32 bayt hizalı). `0x58` okumak harfleri kaydırır.
- Her sayfanın 8 mipmap düzeyi vardır (512…4). Oyun ekrana küçük düzeylerden çizer; `mip_yaz` hepsini yazmalıdır.
- Glif listesi kod sırasında tutulur ve atlas bu sıraya göre dizilir; sona eklenen kod bulunamaz.
