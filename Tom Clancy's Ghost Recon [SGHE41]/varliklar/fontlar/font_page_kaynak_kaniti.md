# SGHE41 native font sayfa araştırması (31.12.2026)

**Salt okunur kanıt; yeni sayfa veya yama üretilmedi.** Impact18 `öÖ`, REG20 `çÇüÜöÖ` eksik. İki fontun mevcut sayfa sayısı içinde tamamı sığmaz. Impact18 kaynak son hücre `(2,0,70,20,35)` ve son satırda yalnız 108 px yer; REG20 son hücre `(0,167,204,13,51)` ve 76 px yer. Donor glyph üretimi başarılı olsa da boş sağ padding kesimi + tüm sıralama olasılıklarının durum taraması (4082/1570 durum) bütün 12 glifi sığdırmadı. Eski gliflerin yerleri veya mürekkebi değiştirilmedi.

Beş gerçek `.res` kaynağının SHA-256'ları, bütün outer/inner sayfa kimlikleri, 32 B RES ve 112 B WII başlıkları, resource offsets/boyutlar, sayfa boyutu ve mip sayısı JSON kanıtında kayıplı olmayan hex/sayısal metadata olarak kayıtlıdır. Tam kaynak atlas veya DOL kopyası yoktur.

## Kaynak DOL

`E:/wbfs/Tom Clancy's Ghost Recon [SGHE41]/SGHE41.wbfs` DATA `sys/main.dol` yalnız geçici `SGHE41/font_parser_source/sys/main.dol` altına seçmeli çıkarıldı. SHA-256 `987303d74281cbf82e38199dd5e95f9c80bb386dba90207f505c7cc1ddd72c46`; 6.741.600 B. Adresler virtual PPC adresleri, aralık SHA'ları ekteki JSON içindedir.

- `0x801a65b0..0x801a65dc`: başlangıç -1, her ASCII bayt için `h = (33*h + byte) & 0xffffffff`.
- `0x801fd650..0x801fd658`: gerçek footer PageCount nesne +0 alanına yazılır. `0x801fdbcc..0x801fdbfc`: `x + width > PageSize` ise yeni satır, `y + RenderHeight > PageSize` ise sonraki sayfa. `0x801fdde4..0x801fddec`: dört bitlik sayfa indexi glyph metadata'ya yazılır.
- `0x8061e2b8`: kaynak `%s_%d` biçim dizesi. `0x801fe398..0x801fe43c`: PageCount kadar 1-bazlı sayfa adı üretimi, her sayfa hash'inin nesneye yazımı; `0x80200b00..0x80200c54`: font manager bu sayfa kimlikleriyle gerçek RES resource lookup yapar.
- `0x801cb1f8..0x801cb290`: ilk 16 B RES başlığını yükler; +0x00 offset birimi (32), +0x08 tabloda konum birimi (1), +0x04 kayıt sayısı ile 12 B kayıtları yükler. `0x801cb340..0x801cb404`: hash lookup; `0x801cb494..0x801cb4c4`: resource offset * 32 ve exact resource byte length okunur. +0x0c burada kullanılmaz fakat başka bağlamdaki anlamı kanıtlanmadı (Impact özgün 3, n=4; diğer örnekler count).
- `0x80260608..0x8026094c`: texture constructor 0x70 B native header kopyalar; GX payload +0x70. +0x20 format, +0x0e/+0x10 boyut, +0x18/+0x19 mip, +0x30 palette count kullanır; +0x34 değişken 32-bit kelime doğrudan okunmuyor. `0x801d641c`/`0x801d6ae0` registry zincirinde de doğrudan okunmadı; başka runtime yolunda kullanımı veya üretim kuralı kanıtlanmadı. Bu kelime float olarak yorumlanmadı; kaynak pixel/name CRC32 ve basit hash adayları eşleşmedi.

## Hash kimliği ve kalan engel

Outer resource adı `fe/fonts/<font+size>_<1-bazlı sayfa>`; footer `fe/fonts/<font+size>`. Inner ilk dört bayt `art/fe/fonts/<font>_<1-bazlı sayfa>`; Impact istisnasında `impact18`. Bütün özgün sayfalar ve footerlar yukarıdaki gerçek DOL hash'iyle birebir eşleşti. Örnek: Impact kaynak üç outer `d6edf3a9`, `d6edf3aa`, `d6edf3ab` (tam değerler JSON'da), inner `f649143f/40/41`; teorik 4. outer `d6edf3ac`, inner `f6491442`. REG20 ilk outer `ad679a31`, ikinci olası `ad679a32`; inner `590758a5`, ikinci `590758a6` (gerçek REG14 ikinci sayfa inner kimliğiyle aynı). REG14 ikinci sayfası aynı native 256 IA8 geometrisi/format/mip sayısı taşısa da farklı boyutlu fontun opaque başlığını REG20'ye aktarmak burada kanıtlanmış değildir.

**Blokaj:** +0x34 raw texture word ve +0x0c RES header semantik olarak doğrulanmadı; spekülatif yeni sayfa yazılmadı. Kanıt, kaynak sayfa kimliği/lookup/packing'i doğrular, yeni sayfanın tüm opaque alanlarının üretim kuralını veya runtime görüntüsünü doğrulamaz. Mevcut yama ve canonical dosyalar değişmedi; cihaz/Dolphin testi yoktur.

Yeniden kontrol: `python -B araclar/font_page_kanit.py` yalnız mevcut gerçek kaynakları ve kaydedilmiş SHA/metadata'yı okur, hiçbir çıktı yazmaz. DOL için istenirse `pip` kurmadan mevcut Capstone ile `CS_ARCH_PPC`, `CS_MODE_32|CS_MODE_BIG_ENDIAN` kullanıp yukarıdaki virtual adresleri DOL section tablolarından file offset'e çevirerek disassemble edilebilir.
