# Büyük dünya PAK arşivleri: kaynak tabanlı küçük yama

## Kapsam ve kaynak

Seçili küçük PAK yamalarıyla çakışmaz. Wii diskinde yer alan kalan 46 PAK birer birer WIT ile geçici klasöre çıkarılmış, yalnız gerekli STRG/FONT metadata envantere eklenip PAK dosyaları silinmiştir. E: diski değişmez.

- 8.504 STRG bankasında 19.922 İngilizce kullanım; 6.153 benzersiz metin.
- 2.044 metin önceki küçük PAK kataloğundaki birebir İngilizce kaynakla eşleşir (11.515 kullanım). Güncel küçük katalogdaki Türkçe değer kullanılır.
- 4.109 yeni kayıt (8.407 kullanım), world.csv dosyasında ayrı tutulur.
- 223 FONT örneği; 26 farklı FONT yükü, bunların 12'si küçük katalogda bulunmayan yeni yüklerdir.
- 26 metin veya FONT içeren PAK, 4.517.481.152 bayt özgün kaynak. Bu büyük dosyalar depoya eklenmez.

## Üretim

Yerel oyun kaynağı ve WIT gereklidir. Arşiv SHA-256, gerçek disk yolu, kaynak alanları, ilgisiz kaynaklar ve kontrol kodları denetlenir. Geçici PAK dosyaları tek tek çıkarılıp işlendikten sonra silinir. Üretilen dosyalar calisma/world_overlay altında kalır; mevcut yama/riivolution dosyaları değiştirilmez.

    python -B araclar/world_overlay.py --mode inplace
    python -B araclar/world_dogrula.py --mode inplace

Aynı kaynak yuvasına sığan yerel zlib/LZO/CMPD verisi, uzunluğu değişmeden değiştirilir. FONT ve ilgili bütün TXTR örnekleri atomik ele alınır. Sığmayan kaynaklar manifest.json içindeki overflow listesinde kalır. Bu mod tek başına tüm dünya metinleri ve Türkçe font kapsamı için yeterli değildir.

    python -B araclar/world_overlay.py --mode append
    python -B araclar/world_dogrula.py --mode append

Bu deneysel mod sığmayan yeni kaynakları PAK sonuna ekler, ilgili dizin kaydının boyut ve konumunu günceller. Özgün diğer kaynakların baytları ve ofsetleri değiştirilmez. PAK v3 MD5 de güncellenir. Riivolution offset/length ve resize=false kullanır. Format ve bağımsız sanal kaynak okuması doğrulanmıştır; gerçek Wii ve Dolphin çalışma testi henüz yoktur. Özellikle özgün motorun yeniden konumlandırılmış, sırasız kaynakları okuduğu donanım üstünde teyit edilmelidir.

    python -B araclar/world_localfull.py --path MP3/NoARAM.pak

Büyük özgün içeriği dağıtmadan alternatif: kullanıcının kendi diskinden yerel, geleneksel ve kesintisiz bir tam PAK üretmek. Her değişmeyen yük özgün baytlarla kopyalanır, dizin kayıtları ve MD5 yeniden hesaplanır. Örnek MP3/NoARAM doğrulandı. --all-local açıkça belirtilirse tüm 26 kaynak yerelde üretilir; yaklaşık 4,3 GiB disk alanı gerekir. Bu yerel tam PAK çıktıları depoya veya yama dağıtımına eklenmemelidir.

Her üretimden önce CSV işlemleri durdurulmalıdır. Katalog hash'i değişirse doğrulayıcı yeni kararlı bir üretim ister. XML ve offset yükleri geçici aşamadır; cihaz testinden önce mevcut çalışır küçük PAK yaması değiştirilmemelidir.

Kaynak: Riivolution resmi XML biçimi (https://riivolution.github.io/wiki/Patch_Format/), Dolphin RiivolutionPatcher.cpp uygulaması (https://github.com/dolphin-emu/dolphin/blob/master/Source/Core/DiscIO/RiivolutionPatcher.cpp). 

Önerilen bütünleşik yerel yöntem, aynı-yuva yamasını önce üretip doğrulamaktır:

    python -B araclar/world_overlay.py --mode inplace
    python -B araclar/world_dogrula.py --mode inplace
    python -B araclar/world_localfull.py --from-inplace --verify-only

Son komut sığmayan arşivlerin geleneksel tam PAK'larını yerelde birer birer üretir, bütün kaynakları doğrular ve her tam dosyayı doğrulama biter bitmez siler. Böylece birleşik kapsamı test ederken çok GB disk tüketilmez. Gerçekte kurulabilir dosyaların üretilmesi için son komut --verify-only olmadan çalıştırılır. Oluşan calisma/world_overlay/localfull klasöründe sığan küçük dosya yamaları ve yalnız sığmayan PAK'ların yerel tam kopyaları bulunur. Birleşik XML her disk yolunu yalnız bir yöntemle değiştirir. Dağıtım için yalnız çeviri, üretim araçları ve küçük aynı-yuva yaması kullanılmalıdır; özgün yük içeren tam PAK dosyaları yerelde kalır.
