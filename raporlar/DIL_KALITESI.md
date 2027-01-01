# Türkçe dil kalitesi denetimi — 31.12.2026

Bu rapor çeviri kapsamı veya cihaz testi raporu değildir. Otomatik tarama aday bulur; doğrulanmış dil düzeltmeleri sadece mevcut gerçek kaynak diller ve native kayıt kimliğiyle manuel karşılaştırılarak yapılır. Font, kontrol kodları, satır düzeni ve native veri yapısı oyun-özel bağımsız doğrulamayla ayrıca denetlenir.

## Ortak tarama

- 111 oyunun `ceviri/` altındaki aktif CSV/TSV tabloları 378.652 satır düzeyinde tarandı. Arşiv/kanıt tabloları ikinci düzenlenebilir hedef olarak sayılmadı. Gerçek diğer dil sütunları (`FR/DE/IT/ES/NL/JA/...` ve doğrulanmış bölgesel alanlar) tanınır; hash/ofset/palet gibi metadata dil metni olarak ele alınmaz.
- Kaynakta mevcut ve aynen korunan native kontrol karakterleri bozuk çeviri sayılmaz. Yama oyun-özel doğrulayıcıları özgün kontrol dizisini denetlemeye devam eder. 647 önceki genel kontrol adayı bu ayrımla kayboldu; bu, metin değişikliği değil tarayıcı düzeltmesidir.
- Son tarama (bazı son redaksiyonlardan önce): 27.414 kaynakla aynı değer (isimler ve bilinçli korunanlar dahil), 7.257 kapsam dışı, 711 boş, 1.305 token farkı adayı, 93 Japonca karakter adayı, 1 kodlama adayı, 0 beklenmedik ham kontrol karakteri. Bunlar sayı olarak doğrulanmış dil hatası değildir. Örneğin RFPP01 35 Japonca karakter içeren kayıt bütün kaynak dillerdeki kullanılmayan yer tutucu `★未使用` ile aynı; Punch-Out msg_34 ise özgün test karakterleri repertuvarı. Bunlar bilinçli korundu. RDSPAF 37 Japonca adayının tamamı kaynakla birebir aynı `<PAD=...>` kumanda belirteçleridir; hedefte başka Japonca sözcük yok. Bu gibi tam eşlenmiş PAD belirteçleri artık taramada ayrı tutuluyor. Bu ayrımdan sonraki 111 oyun taramasında Japonca aday sayısı 56; değişiklik yalnızca doğru sınıflandırmadır. R9IP01 ana oyun eksik font/yerleşim sorunu ayrı kapsamdır.
- Ayrıca EN→TR temel Evet/Hayır, Açık/Kapalı, sağ/sol, kaydet/yükle gibi tam kelime tersliği için tüm aktif tablolar tarandı; bu dar otomatik kontrolün anlam tersliği bulgusu yok. Spor quizinde `Back`→`Sırt` ve `Round`→`Yuvarlak` gerçek DE/FR/IT/ES/NL kaynaklarıyla doğrulandı; sahte pozitifler düzeltilmedi.

## Manuel, kaynak doğrulanmış düzeltmeler

| Oyun / ID | Benzersiz ifade | Fiziksel native kullanım | Kanıt ve örnek |
|---|---:|---:|---|
| Don King Boxing R2KP54 | 170 | 201 | Özgün bağımsız EN XML. Altı ayrıca mevcut dil bankası bu iki XML'e doğrulanmış anahtar ile eşleşmiyor. Spikerin kroşe/direkt yumruk/özne-yön hataları ve 5 kayıp kaynak noktalama yerine anlamı koruyan Türkçe düzeltildi. |
| Metroid Prime Trilogy R3MP01 | 45 | 115 | EN/FR/DE; 51 farklı gerçek yerel varyant; harita, ana bilgisayar, kayıt kartı, günlük/uyarı anlamı. |
| Disney Epic Mickey SEMP4Q | 81 | 184 | EN + gerçek FR/DE/IT/ES; Sprite→Peri (Elfe/Luciole), anahtar türü, tiner bağlamı. |
| BASARA SB3P08 | 62 | 191 | 66 hizalı diyalog; DE/FR/ES/IT, bağlam ve konuşmacı kişi eki. |
| Fire Emblem RFEP01 | 46 | 46 | EN/FR/DE/IT/ES, 12 arayüz/34 karakter epilogu. |
| Xenoblade SX4E01 | 51 | 59 | Gerçek DE/FR/IT/ES/JP; 'Nope' yanlış olumlu anlamı düzeltildi, karakter konuşması ve kayıt uyarısı. |
| Punch-Out R7PP01 | 26 | 26 | Aynı NLOC native hash anahtarı EN/FR/DE/ES; gösteri maçı modu, nakavt deyimleri, arayüz. |
| Pikmin 1 R9IP01 | 35 | 177 | 137 launcher ve 42 etkin ASCII oyun etiketi, 27 launcher ve 8 BLO etiket düzeltmesi; beş yerel kaynak, ASCII alan ve glif sınırı korunur. |
| Wii Party SUPP01 | 54 | 58 | EN/FR/DE/IT/ES/NL, oyun yönergelerinde kaynak anlamı ve terimler (legend→Açıklamalar). |
| Super Mario Galaxy 2 SB4P01 | 51 | 306 | Yaklaşık 800 fiziksel satır incelendi, gerçek FR/DE/IT/ES; Boss Blitz ve Speed Run anlamı, altı dilde 12 başlık. 9 fazla geniş aday uygulanmadı. |
| Skyward Sword SOUP01 | 42 | 42 | EN/FR/DE/IT/ES, 7.707 native anahtar doğrulaması; karakter konuşmaları, yerleşim ve gündelik Türkçe. |
| Wii Fit Plus RFPP01 | 10 | 50 | EN/FR/DE/IT/ES; arayüzde kez/zaman, rekor eşitliği; 35 kullanılmayan Japonca native işaret korundu. |
| Super Paper Mario R8PP01 | 17 | 44 | Yaklaşık 570 fiziksel satır incelendi, gerçek FR/DE/IT + US/UK; mini oyun, bitki adı, kumanda yönergesi, altı fazla geniş aday uygulanmadı. |
| Mario Kart Wii RMCP01 | 25 | 1.220 | EN/FR/DE/IT/ES; 26 hizalı native satır, manevra-yol tutuşu ayrımı, kupa sırası ve ayırıcı tur anlamı, 11 rakip, kayıt ve pil uyarıları. |
| Mario & Sonic Winter Games ROLP8P | 62 | 206 | 75 kaynak satır incelendi, EN/GE/FR/IT/SP. Boss→Son Rakip, Board→Kızağa bin, patenci değişimi ve gerçek kaynak derece işaretleri. Checker id424 özgün glif envanteri aynen; 632 maskenin tamamı değişmedi. |
| **Toplam (bu tur)** | **777** | **2.925** | **15 oyunda kaynakla doğrulanmış düzeltme; tüm oyuna özel bağımsız native doğrulamalar başarılı.** |

Her değiştirilen oyun için bağımsız native doğrulama HATA 0 alınmıştır. Cihaz/Dolphin testi yapılmamıştır. Bu tablo tüm özgün repliklerin insan dilbilimci tarafından okunmuş olduğunu iddia etmez; yalnız gerçekten kaynakla incelenip düzeltilen kayıtları gösterir.

## 01.01.2027 — satır satır redaksiyon, tur 1–2

Kayıt sayısı otomatik tarama değil, okunan canonical EN/TR kayıtlarının sayısıdır; boş/teknik kayıtlar dahil. Doğrulanan adaylar diğer hizalı kaynak dillerle karşılaştırıldı. Aynı kaydın yeniden kontrolü ikinci kez kapsama dahil edilmedi.

| Oyun | İncelenen kayıt / kapsam | Düzeltilen TR satırı | Fiziksel dil kullanımı | Native doğrulama |
|---|---|---:|---:|---|
| Wii Play: Motion SC8P01 | 1.452/1.452, 26 CSV tamamı | 41 | 246 | 132 FST/2.313.847 B, HATA 0; DATA yol hatası onarıldı |
| Kirby's Adventure Wii SUKP01 | 1.792/1.792, 20 CSV tamamı | 79 | 395 | 109 FST/7.202.156 B, HATA 0; staff names/telif korundu |
| Donkey Kong Country Returns SF8P01 | 679/679, credits dahil tamamı | 92 | 1.082 | 2.552 sparse parça/8.698.820 B, HATA 0; 73 eski parça güvenli kaldırıldı, UK override onarıldı |
| Pandora's Tower SX3P01 | sıfır tabanlı 0–1479, 1.480; sonraki 1480 | 72 | 432 | 9.745 FST/21.721.008 B, HATA 0, ayrı dil arşivi HATA 0 |
| Twilight Princess RZDP01 | indeks 229–1228, 1.000 +3 terminoloji kontrolü; sonraki 1229 | 66 | 68 | 12 FST/1.459.740 B, 8/8 regresyon, HATA 0; BFN görünür genişliği sınırı korunuyor |
| **Toplam** | **6.406 ayrı kaynak kaydı** | **350** | **2.223** | 5 oyun native HATA 0; 12.550 disk hedefi statik Git HATA 0 |

Tam satır bazlı inceleme ilk üç oyun için bu turda tamamlandı. 111 oyunun tamamı için dil redaksiyonu devam ediyor. Cihaz/Dolphin testi yapılmadı. Yapay numaralı çeviri parçası 0 (111 oyun). Kaynak dil, kontrol kodu ve font/görsel girdileri korundu; yalnızca gerekli native dosyalar yenilendi. Commit geçmişinde düzenleme ve yama çıktısı ayrıdır. Yayımlanmış eski ZIP/Release varlıklarına bu yerel redaksiyon otomatik olarak yüklenmedi.

## 01.01.2027 — üçüncü doğrulama grubu

| Oyun | Bu grupta okunan kapsam | Yeni TR satırı | Fiziksel dil kullanımı | Doğrulama |
|---|---|---:|---:|---|
| Big Beach Sports RVVP78 | 514/514 tüm tablo | 41 | 369 | 9 yerel kaynak, 18 FST/8.733.069 B; font geometri denetimi ve regresyon HATA 0 |
| Metal Slug Anthology RMLEH4 | 407/407 CSV, DOL/röportaj/galeri/HOME/kayış | 7 | 9 | 31 disk +153 RAM/3.473.384 B, native HATA 0 |
| Pandora's Tower SX3P01 | 1480–2239, 760; sonraki 2240 | 54 | 324 | 9.745 FST/21.717.264 B, native + dil HATA 0 |
| New Super Mario Bros Wii SMNP01 | 495/495 ana BMG; diğer grafik tabloları ayrıca | 9 | 45 | 1.980 FR/DE/IT/ES kaynak hücresi canonical tabloya eklendi; 38 FST/11.315.260 B HATA 0 |
| Mystery Case Files SFIP01 | 1–800 (bir tabanlı) + iki bağlı kayıt #863/#1311; sonraki 801 | 44 | 440 | 14 FST/3.716.516 B, dil arşivi + native HATA 0 |
| Spyborgs RSWE08 | ID 0–749, 750; sonraki 750 | 43 | 87 | LCL'de 87 fiziksel giriş, WAD'da aynı 87 kopya; 6 FST/23.410.148 B, iki HATA 0 |
| Twilight Princess RZDP01 | 1229–1728, 500; sonraki 1729 | 37 | 37 | 12 FST/1.459.596 B, 8/8 test ve HATA 0 |
| **Bu grup** | **4.228 kayıt** | **235** | **1.311** | Bütün üreticiler/bağımsız doğrulamalar geçti |
| **1 Ocak kümülatif** | **10.634 ayrı kayıt** | **585** | **3.534** | **10 oyunda** redaksiyon, doğrulanmış yerel commit'ler. |

Güncel tam canonical inceleme SC8P01, SUKP01, SF8P01, RVVP78, RMLEH4; SMNP01 ana BMG tamamı. Diğer sıralı aralıklar devam ediyor. Diğer dil kaynakları korunur, SMNP01'de aynı canonical dosyada saklanır. RVVP78'in no-op font denetimi gerçek 84 hedef glife uygun geometri, eşleme, çakışma ve mürekkep regresyonlarıyla değiştirildi; 355 legacy glif genişlik kuralına yanlış zorlanmadı. SF8P01'in bu tur çıkarılan 77 geçici PAK kopyası (2.147.125.888 B) HATA0 ve commit sonrası temizlendi; var olan iki kaynak paketi ve E: özgün disk korunuyor. Cihaz testi yok.

## 01.01.2027 — dördüncü doğrulama grubu

| Oyun | Bu grupta okunan ayrı kayıt | Yeni TR satırı | Fiziksel dil kullanımı | Doğrulama |
|---|---|---:|---:|---|
| Mystery Case Files SFIP01 | 801–1600, 800 okundu; 2 bağlı kayıt önceki kapsamda, 798 yeni; sonraki 1601 | 35 | 350 | 14 FST/3.717.796 B, HATA 0 |
| Spyborgs RSWE08 | 750–1428, 679; tüm 1.429 kayıt tamam | 79 | 156 | 6 FST/23.410.264 B, HATA 0; eşleşen WAD kopyaları |
| Donkey Kong Jungle Beat R49P01 | 269/269 tüm canonical | 8 | 48 | 1.614 kaynak hücresi, 12 FST/10.191.288 B HATA 0 |
| Pandora’s Tower SX3P01 | 2240–3039, 800; sonraki 3040 | 42 | 252 | 9.745 FST/21.716.688 B, native/dil HATA 0 |
| Twilight Princess RZDP01 | 1729–2228, 500; sonraki 2229 | 35 | 35 | 12 FST/1.459.596 B, 8/8 test ve HATA 0 |
| **Bu grup** | **3.046** | **199** | **841** | 9.789 disk hedefi statik Git HATA 0 |
| **1 Ocak kümülatif** | **13.680 ayrı kayıt** | **784** | **4.375** | **11 oyunda** kaynak karşılaştırmalı redaksiyon |

Kapsam yalnızca sırayla gerçekten okunan kayıtlar; diğer diller ve native kaynaklar korundu. RSWE08 ve R49P01 tam canonical tamamlandı. Cihaz testi yok. Oyunların çeviri ve yama commit'leri ayrı; yayınlanmadı.

## 01.01.2027 — beşinci doğrulama grubu

| Oyun | Bu grupta okunan ayrı kayıt | Yeni TR düzeltmesi | Fiziksel dil kullanımı | Doğrulama |
|---|---|---:|---:|---|
| Tatsunoko vs. Capcom STKE08 | 416 SEQ (204 metin, 212 kontrol), 8 HOME, 169 grafik = 593 | 8 (5 benzersiz ifade) | 8 | 26 disk/114 RAM, 7.715.648 B, HATA 0; native font planı hatası düzeltildi |
| WarioWare RODP01 | 26/26 konu (52 paragraf) | 4 (3 ifade) | 24 | 151 FST/1.719.031 B, native ve dil HATA 0 |
| Twilight Princess RZDP01 | 2229–2728, 500; sonraki 2729 | 41 | 42 | 12 FST/1.459.488 B, 8/8 test, HATA 0 |
| Mystery Case Files SFIP01 | 1601–2425, 825; 2.425/2.425 tamam | 58 | 580 | 14 FST/3.718.436 B, native ve dil HATA 0 |
| Rampage RPGE5D | 503/503 LOC canonical | 24 | 27 | 19 parça/18 FST/13.164.770 B, HATA 0 |
| Pandora’s Tower SX3P01 | 3040–3839, 800; sonraki 3840 | 42 (41 benzersiz ifade) | 252 | 9.745 FST/21.716.016 B, native ve dil HATA 0 |
| **Bu grup** | **3.247** | **177** | **933** | 6 oyunda HATA 0 |
| **1 Ocak kümülatif** | **16.927 ayrı kayıt** | **961** | **5.308** | **14 oyunda** kaynak karşılaştırmalı redaksiyon |

STKE08, RODP01, SFIP01 ve RPGE5D bu kapsamda tam canonical inceleme tamamlandı. Tüm depo statik Git doğrulaması 107 XML / 20.490 disk hedefi / 267 RAM hedefi / 20.347 farklı native yama dosyası, HATA 0. Cihaz testi yapılmadı. Yerel commitler, yayımlanmadı.

## 01.01.2027 — altıncı doğrulama grubu

| Oyun | Bu grupta okunan ayrı kayıt | Yeni TR düzeltmesi | Fiziksel dil kullanımı | Doğrulama |
|---|---|---:|---:|---|
| Donkey Kong Barrel Blast RDKE01 | 338/338 (EN + gömülü Japonca özgün) | 10 | 12 | 71 FST/170.640 B, 2/2 test HATA 0 |
| Angry Birds Star Wars S7DP52 | 535/535 (505 oyun +30 sistem) | 12 | 96 | 13 FST/2.468.606 B, native/dil HATA 0 |
| Pandora’s Tower SX3P01 | 3840–4639, 800; sonraki 4640 | 47 (44 benzersiz ifade) | 282 | 9.745 FST/21.715.824 B HATA 0 |
| Twilight Princess RZDP01 | 2729–3228, 500; sonraki 3229 | 53 | 53 | 12 FST/1.459.236 B, 8/8 test HATA 0 |
| DiRT 2 R69P36 | 560 canonical + HOME/grafik/strap | 15 | 30 | 16 FST/5.742.912 B HATA 0; 1.338 kayıp kaynak dil alanı eklendi |
| Kirby’s Dream Collection S72E01 | 932/932 ana MSBT (809 dolu +123 boş) | 44 | 44 | 48 XML hedefi/44 FST/7.640.803 B HATA 0 |
| **Bu grup** | **3.665** | **181** | **517** | 6 oyunda doğrulanmış yerel commitler |
| **1 Ocak kümülatif** | **20.592 ayrı kayıt** | **1.142** | **5.825** | **18 oyunda** kaynak karşılaştırmalı redaksiyon |

RDKE01, S7DP52, R69P36 ve S72E01 ana MSBT incelemeleri tamamlandı. R69P36 canonical tabloya gerçek Kanada Fransızcası, Latin Amerika İspanyolcası ve Japonca kaynak hücreleri eklendi; 446×8 alan doğrudan native bankalarla denetlendi. S72E01 VC/manual, RDKE01 özgün geliştirici kayıtları, S7DP52 jenerik ve kaynak-only EULA korunur. Cihaz testi yok.

## 01.01.2027 — yedinci doğrulama grubu

| Oyun | Bu grupta okunan ayrı kayıt | Yeni TR düzeltmesi | Fiziksel dil kullanımı | Doğrulama |
|---|---|---:|---:|---|
| NFS Hot Pursuit SNHE69 | 1.273/1.273, 446 metadata/jenerik kaynak korundu | 20 | 140 | 7 FST/1.234.128 B HATA 0 |
| Pandora’s Tower SX3P01 | 4640–5254, 615; 5.255/5.255 tamam | 28 | 168 | 9.745 FST/21.716.784 B HATA 0 |
| Kirby Epic Yarn RK5P01 | 1–1700 tüm olağan TX (800+900) | 107 | 108 | 15 FST/261.713 B, native/dil HATA 0; ses başlıkları ve jenerik korundu |
| Twilight Princess RZDP01 | 3229–4228, 1.000; sonraki 4229 | 157 | 159 | 12 FST/1.458.696 B, 8/8 test HATA 0 |
| Just Dance Kids SJZP41 | 758/758, 113 salt metadata kaynak korundu | 15 | 126 | 9 FST/507.518 B HATA 0; çifte EN başlık hatası giderildi |
| Mario Power Tennis RMAP01 | 992 canonical (839 raster, HOME ve diğer bölgesel) | 5 | 10 | 273 FST/12.373.599 B HATA 0; üç düzenlenebilir PNG güncellendi |
| Super Paper Mario R8PP01 | 0–499, 500; sonraki 500 | 18 | 36 | 22 FST/2.658.375 B HATA 0; iki BFN genişliği |
| **Bu grup** | **6.838** | **350** | **747** | Tüm değiştirilen oyunlar HATA 0 |
| **1 Ocak kümülatif** | **27.430 ayrı kayıt** | **1.492** | **6.572** | **23 oyunda** kaynak karşılaştırmalı redaksiyon |

SX3P01 5.255/5.255: toplam 285 düzeltme, 1.710 fiziksel dil kullanımı, kaynak FR/DE/IT/ES/JP. RK5P01 1.700/1.700 olağan TX; 104 özgün ses başlığı, jenerik korundu. SNHE69, SJZP41, RMAP01 incelenen canonical tablolar tamamlandı. SPM ilk 500, RZDP01 4229'dan devam. Kullanıcının eşzamanlı R9IP01 değişikliği commit kapsamına alınmadı. Cihaz testi yok. Yerel commitler, yayınlanmadı.

## 01.01.2027 — sekizinci doğrulama grubu

| Oyun | Bu grupta okunan ayrı kayıt | Yeni TR düzeltmesi | Fiziksel dil kullanımı | Doğrulama |
|---|---|---:|---:|---|
| Punch-Out R7PP01 | 899/899 | 23 | 23 | 3 FST/2.905.640 B HATA 0 |
| Super Paper Mario R8PP01 | 500–1499, 1.000; sonraki 1500 | 51 | 101 | 22 FST/2.658.010 B, BFN sınırları HATA 0 |
| Twilight Princess RZDP01 | 4229–5228, 1.000; sonraki 5229 | 105 | 107 | 12 FST/1.458.084 B, 8/8 test HATA 0 |
| Dragon Ball R7GPAF | 1.708/1.708 (938 dolu +770 boş) | 12 | 12 | 3 FST/83.434 B, 7/7 test ve native/dil HATA 0 |
| Mario Kart Wii RMCP01 | 1.230/1.230 canonical (1.900 native ID) | 38 | 1.575 | 51 FST/24.395.352 B, kaynak/yerel HATA 0 |
| FlingSmash R22P01 | 166/166, 7 CSV/92 grup | 14 | 126 | 116 FST/14.745.546 B, HATA 0 |
| Sonic Colours SNCP8P | 651 metin +149 raster, 800; sonraki 93 raster | 43 | 1.148 | 64 aralık/26.571.396 B, HATA 0; eski artık CPK parçası onarıldı |
| Pikmin 2 R92P01 | 1–471 öykü; #567 bağlamsal kontrol ayrı, sonraki 472 | 8 | 40 | 15 FST/3.121.460 B, native/dil HATA 0 |
| **Bu grup** | **7.274** | **294** | **3.132** | Tüm değiştirilen oyunlar native HATA 0 |
| **1 Ocak kümülatif** | **34.704 ayrı kayıt** | **1.786** | **9.704** | **29 oyunda** kaynak karşılaştırmalı redaksiyon |

R7PP01/R7GPAF/RMCP01/R22P01 incelenen canonical kapsam tamamlandı; SNCP8P ana metin tamam. R8PP01, RZDP01, R92P01 sıra redaksiyonu devam. 578 CSV/TSV başlığında yinelenen sütun taraması: 0. Sonic'in 8→64 aralığı, toplam yama boyutu 26.573.272→26.571.396 B; 56 kaynak slotuna geri sığan hint bankası, yalnız eski XML ve SHA kanıtı olan 4.512 B parça kaldırıldı. Üretici ve bağımsız denetleyici artık dosya kümesini doğrular. Güncel tüm depo statik Git denetimi: 107 XML/20.546 disk/267 RAM/20.403 farklı native yama dosyası HATA 0. Kullanıcının eşzamanlı R9IP01 ve RFEP01 CSV değişiklikleri dokunulmadan bırakıldı. Cihaz testi yok; yerel commitler, yayınlanmadı.

## 01.01.2027 — dokuzuncu doğrulama grubu

| Oyun | Bu grupta okunan ayrı kayıt | Yeni TR düzeltmesi | Fiziksel dil kullanımı | Doğrulama |
|---|---|---:|---:|---|
| Super Paper Mario R8PP01 | 1500–1579, 80; sonraki 1580 | 10 | 20 | 22 FST/2.657.916 B HATA 0 |
| Twilight Princess RZDP01 | 5229–6228, 1.000; sonraki 6229 | 160 | 162 | 12 FST/1.457.184 B, 8/8 HATA 0 |
| Wario Land RWLP01 | 577/577 | 17 | 17 | 4 FST/913.800 B, 4 font/24 yeni glif, native/dil HATA 0 |
| Sonic Colours SNCP8P | son 93 raster, 242/242 | 10 | 94 | 86 aralık/26.572.524 B, 55 gerçek locale görsel tanığı HATA 0 |
| Wii Play RHAP01 | 0–499, 500; sonraki 500 | 8 | 40 | 10 FST/11.711.320 B, native/dil HATA 0 |
| **Bu grup** | **2.250** | **205** | **333** | Bağımsız native HATA 0 |
| **1 Ocak kümülatif** | **36.954 ayrı kayıt** | **1.991** | **10.037** | **31 oyun** |

RWLP01 canonical tablo, SNCP8P tüm metin ve görsel redaksiyonu tamam. RHAP01 500, RZDP01 6229, R8PP01 1580 devam. RFEP01/R9IP01 eşzamanlı kullanıcı düzenlemeleri korundu. Cihaz testi yok; yerel commitler.

SOME01 Rhythm Heaven Fever ek checkpoint: 734–1233 arası 500 ayrı kayıt; 40 düzeltme/40 fiziksel BMG. Mevcut üç font advance sınırı, LF/kontrol, 1777 önceki ham mesaj, diğer 4 BMG, font/XML aynı. 4 FST/15.380.813 B HATA 0; ritim/ses/medya kaynakları değiştirilmedi. Sonraki 1234. Kümülatif 37.454 kayıt, 2.031 düzeltme, 10.077 fiziksel kullanım, 32 oyun.

01.01.2027 02:25 TSİ — kullanıcı redaksiyonu ayrı: R9IP01 4 canonical/20 native launcher (242 FST/3.237.208 B), RFEP01 445 TR (433 metin+3 grafik+1 HOME+8 menü) 64 değişen FST (133 hedef/12.597.185 B). Kullanıcıya ait 6 CSV byte-exact; RFEP01 normal görünür LF ve deterministik native reflow iki exact SHA ile sınırlandı, dört font advance sınırı ve native doğrulama HATA 0. Tüm depo Git denetimi: 107 XML/20.568 disk/267 RAM/20.425 farklı native dosya, HATA 0. Git geçmişi yalnız eski üretilmiş payloadlardan temizlendi (12.444 blob; source blob kaybı 0, 2.800 önceki commit ve 7 etiket korundu, güncel ağaç SHA eşit), 3,82→2,25 GB. GitHub değiştirilmedi. E: çıkarıldı; yeni kaynak çıkartma yapılmadı. Cihaz testi bekliyor.
