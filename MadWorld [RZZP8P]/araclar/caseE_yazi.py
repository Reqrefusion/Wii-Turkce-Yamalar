"""MadWorld başlık ekranı ve ana menü atlasları (caseE/idpac_ce0*_us.dat).

Bu atlaslardaki sözcüklerin çoğu menu_yazi.py'nin çevirdiği atlaslarla aynı çizimdir: özgün
parçalar piksel piksel eşleştirilir ve çevirisi taşınır. Kutulu uyarılar, listeler ve tekil
etiketler ELLE tablosundadır. Yalnız değişen doku aralığı, dosyanın kendi yerine parça olarak
yamalanır (metin yamasının yazdığı dosyaların üstüne).

python caseE_yazi.py [--onizle onek]
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_kutu as A  # noqa: E402
import baslik_harf as H  # noqa: E402
import menu_yazi as M  # noqa: E402

G, OYUN, ID6 = A.G, A.OYUN, A.ID6
DOSYALAR = [f"caseE/idpac_ce0{n}_us.dat" for n in range(4)]
BOS, BEYAZ, SIYAH = (0, 0, 0, 0), (255, 255, 255, 255), (0, 0, 0, 255)


def kalin(kutu, tr):  # siyah kutuda bıçak yazısı
    return (kutu, tr, False, BEYAZ, SIYAH)


def ince(kutu, tr, zemin=BOS, renk=BEYAZ):
    return (kutu, tr, True, renk, zemin)


def liste(x, satirlar):  # beyaz kutudaki siyah bölüm listesi
    return [ince((x - 62, y - 8, x + 62, y + 8), tr, BEYAZ, SIYAH) for y, tr in satirlar]


GORUNTU = "GÖRÜNTÜ ORTADA DURACAK ŞEKİLDE TELEVİZYONUNUZU AYARLAYIN."
KONUM = "EKRAN KONUMUNU AYARLAMA SEÇENEĞİ"
TV = "TV EKRAN AYARLARINIZI KONTROL EDİN"
YALNIZ = "YALNIZCA BAZI TELEVİZYONLARDA KULLANILABİLİR."
PATRON = "6. BÖLÜM PATRONU"
ZINDAN, RING, GAR, HANGAR = "ZİNDAN", "ÇILGINLIK RİNGİ", "MERKEZ GARI", "GİRİŞ HANGARI"

ELLE = {
    ("ce00", 0): [
        kalin((655, 322, 982, 339), KONUM), kalin((656, 345, 914, 366), TV),
        kalin((396, 524, 795, 543), "OYNAMAK İÇİN NUNCHUK GEREKLİ."),
        kalin((396, 548, 795, 568), "LÜTFEN WII KUMANDASINA NUNCHUK BAĞLAYIN."),
        kalin((395, 574, 822, 591), GORUNTU), kalin((395, 598, 630, 615), YALNIZ),
        ince((400, 652, 531, 669), PATRON, SIYAH),
        ((643, 684, 780, 699), "AŞIRI ÖLDÜRME FRAGMANI", False, BEYAZ, BOS),
        ince((246, 846, 314, 861), "SIRALAMA"), ince((324, 846, 386, 861), "GERİ DÖN"),
    ],
    ("ce01", 0): [kalin((6, 990, 264, 1007), TV)],
    ("ce01", 1): [
        kalin((666, 545, 991, 560), KONUM),
        ince((664, 566, 984, 580), "DEATHWATCH Dijital Yardım Sistemi  Sür. 0.2"),
        ince((12, 817, 140, 833), PATRON, SIYAH),
        ince((28, 1004, 105, 1018), "KULE", BEYAZ, SIYAH),
    ],
    ("ce01", 2): (
        liste(65, [(87, "ŞEHİR MERKEZİ"), (105, "TAPINAK"), (125, "BİSTRO"), (145, "ROBOT FABRİKASI")])
        + liste(195, [(87, "KIRMIZI HAT"), (105, HANGAR), (125, "SUMO ARENASI"), (145, "ŞERİT")])
        + liste(325, [(87, "ÇİN SEDDİ SK."), (105, "TESİS"), (125, "AVLU")])
        + liste(454, [(62, GAR), (81, "KIRMIZI HAT"), (101, "BİSTRO"), (121, "ROBOT FABRİKASI"), (142, ZINDAN)])
        + liste(585, [(62, "ŞEHİR MERKEZİ"), (81, "ÇİN SEDDİ SK."), (101, "SUMO ARENASI"), (121, "ŞERİT"),
                      (142, "TAPINAK")])
        + liste(714, [(61, RING), (81, GAR), (101, "AVLU"), (121, "KULE"), (142, HANGAR)])
        + liste(845, [(101, ZINDAN), (121, RING), (142, "TESİS")])
        + [ince((916, 76, 1009, 91), "BİLGİ")]
    ),
    ("core", 2): [  # core_us.idd küçük yazı atlası
        ((664, 106, 706, 119), "EN İYİ", False, BEYAZ, BOS), ((904, 106, 945, 119), "SÜRE", False, BEYAZ, BOS),
        ((712, 144, 756, 157), "REKOR", False, BEYAZ, BOS), ince((803, 146, 836, 160), "LEŞ"),
        ince((847, 143, 890, 156), "SKOR"), ince((955, 143, 993, 154), "ZOR"),
        ince((248, 154, 273, 166), "EVET"), ince((278, 154, 322, 166), "İPTAL"), ince((471, 154, 495, 166), "HAYIR"),
        ince((367, 192, 400, 206), "EN İYİ"),
        ((232, 210, 268, 222), "SÜRE", False, BEYAZ, SIYAH), ((278, 210, 316, 222), "REKOR", False, BEYAZ, SIYAH),
    ],
    ("ce02", 0): [
        kalin((6, 4, 431, 20), GORUNTU), kalin((442, 159, 769, 174), KONUM), kalin((781, 159, 1016, 174), YALNIZ),
        kalin((7, 197, 264, 215), TV), ince((744, 284, 874, 301), PATRON, SIYAH),
        kalin((614, 389, 720, 407), "KUMANDADAKİ"), kalin((7, 392, 158, 410), "TUŞUNA BASIN"),
        ((223, 487, 341, 502), "DÜŞMANA KİLİTLEN", False, BEYAZ, BOS),
        ince((948, 630, 990, 644), "ZOR"), ince((907, 657, 949, 672), "TUT"),
    ],
}
# eşleşmeyen kutu numaraları (menu_yazi.kutular sırası) -> (Türkçe, ince)
KUTU = {
    ("ce00", 0): {102: ("BASIN", False), 138: ("TUŞU", False)},
    ("ce01", 2): {36: ("ALAN VERİSİ", True)},
    ("ce02", 0): {110: ("GERİ DÖN", True)},
    ("ce03", 0): {25: ("TUŞU", False), 26: ("BASIN", False)},
}


def ikili(im):
    return im.getchannel("A").point(lambda v: 255 if v > 90 else 0)


def sablonlar(atlaslar: dict) -> list:
    """Özgün menü atlaslarından (maske, Türkçe, ince) parçaları; en genişten dara."""
    out = []
    for ad, im in atlaslar.items():
        k = M.kutular(im)
        for no, tr in M.CEVIRI[ad].items():
            nolar = no if isinstance(no, tuple) else (no,)
            kk = [k[i] for i in nolar]
            r = (min(a[0] for a in kk), min(a[1] for a in kk), max(a[2] for a in kk), max(a[3] for a in kk))
            out.append((ikili(im.crop(r)), tr, nolar[0] in M.INCE[ad]))
    return sorted(out, key=lambda s: -s[0].width)


def esle(im, k, sablon):
    m = ikili(im)

    def fark(t, x, y):
        d = ImageChops.difference(t, m.crop((x, y, x + t.width, y + t.height)))
        return sum(d.histogram()[128:]) / (sum(t.histogram()[128:]) + 1)

    kullanildi, bulunan = set(), []
    for t, tr, inc in sablon:
        for i, (x0, y0, x1, y1) in enumerate(k):
            if i in kullanildi or abs((y1 - y0) - t.height) > 2:
                continue
            f, x, y = min((fark(t, x0 + dx, y0 + dy), x0 + dx, y0 + dy) for dx in (0, -1, 1) for dy in (0, -1, 1))
            if f >= 0.12:
                continue
            r = (x, y, x + t.width, y + t.height)
            icinde = [j for j, q in enumerate(k) if q[0] >= r[0] - 2 and q[2] <= r[2] + 2 and abs(q[1] - r[1]) < 6]
            if any(j in kullanildi for j in icinde):
                continue
            kullanildi.update(icinde or [i])
            bulunan.append((r, tr, inc))
    return bulunan


def metin_maskesi(lib, tr, inc, cap):
    if inc:
        return M.ince_maske(tr, cap)
    buyuk = H.diz(lib, tr, cap, kirp=False)
    m = buyuk.resize((max(1, buyuk.width // 4), max(1, buyuk.height // 4)), Image.Resampling.LANCZOS)
    return m, round(1.45 * cap)


def ciz(im, anahtar, lib, sablon):
    k = M.kutular(im)
    isler = [(r, tr, inc, BEYAZ, BOS) for r, tr, inc in esle(im, k, sablon)]
    isler += [(k[i], tr, inc, BEYAZ, BOS) for i, (tr, inc) in KUTU.get(anahtar, {}).items()]
    isler += ELLE.get(anahtar, [])
    yeni, maske = im.copy(), Image.new("L", im.size)
    opak = im.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    for kutu, _, _, _, zemin in isler:  # önce bütün eski yazılar silinir
        if zemin[3]:
            yeni.paste(zemin, kutu, opak.crop(kutu))
        else:
            yeni.paste(BOS, kutu)
        maske.paste(255, kutu)
    for (x0, y0, x1, y1), tr, inc, renk, zemin in isler:
        cap = y1 - y0 - (5 if zemin[3] else 1 if inc else 0)
        m, taban = metin_maskesi(lib, tr, inc, cap)
        if m.width > x1 - x0:
            m = m.resize((x1 - x0, m.height), Image.Resampling.LANCZOS)
        px = x0 + (x1 - x0 - m.width) // 2
        py = ((y0 + y1 + cap) // 2 if zemin[3] else y1) - taban
        yeni.paste(renk, (px, py), m)
        maske.paste(255, (px, py), m.point(lambda v: 255 if v > 20 else 0))
    return yeni, maske, len(isler)


# RANDOM -> RASTGELE: aynı atlasın ince serif harfleri (harf: sol, üst, sağ)
SERIF = {"R": (137, 155, 161), "A": (162, 155, 191), "S": (877, 51, 903), "T": (723, 94, 754),
         "G": (573, 185, 600), "E": (304, 155, 325), "L": (633, 185, 656)}


def rastgele(im, yeni, maske):
    kutu, cap = (224, 226, 410, 265), 33
    harfler = [im.crop((x0, y, x1, y + cap)) for x0, y, x1 in (SERIF[c] for c in "RASTGELE")]
    dizi = Image.new("RGBA", (sum(h.width + 2 for h in harfler) - 2, cap))
    x = 0
    for h in harfler:
        dizi.paste(h, (x, 0))
        x += h.width + 2
    if dizi.width > kutu[2] - kutu[0]:
        dizi = dizi.resize((kutu[2] - kutu[0], cap), Image.Resampling.LANCZOS)
    yeni.paste(BOS, kutu)
    yeni.paste(dizi, (kutu[0] + (kutu[2] - kutu[0] - dizi.width) // 2, 227))
    maske.paste(255, kutu)


def atlaslar(b: bytes):
    """Dosyaya gömülü TPL'lerdeki büyük CI atlaslar: (sıra, konum, boy bayt, fmt, palet, en, boy)."""
    p, sira = b.find(bytes.fromhex("0020af30")), 0
    while p >= 0:
        n, tab = struct.unpack_from(">II", b, p + 4)
        if 0 < n < 20 and tab < 0x100:
            for i in range(n):
                h, pl = struct.unpack_from(">II", b, p + tab + i * 8)
                boy, en, fmt, off = struct.unpack_from(">HHII", b, p + h)
                if en >= 512 and fmt in (8, 9):
                    A.TPL = p
                    yield sira, p + off, en * boy // (2 if fmt == 8 else 1), fmt, A.palet_coz(b, p + pl), en, boy
                    sira += 1
        p = b.find(bytes.fromhex("0020af30"), p + 4)


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        kaynak = ["subscr/subscr000_us.idd", "subscr/nl_us.idd", A.DISK, *DOSYALAR]  # A.DISK: küçük yazılar
        d = G._cikar(ID6, [f"+/files/{x}" for x in kaynak], Path(t))
        veri = {x: (d / x).read_bytes() for x in kaynak}
    menu = {}
    for on, dosya in (("s", "subscr/subscr000_us.idd"), ("n", "subscr/nl_us.idd")):
        b = veri[dosya]
        for i, (bas, fmt, pal, boyut) in enumerate(M.dokular(b)):
            menu[f"{on}{i}"] = G.ac(b[bas:bas + boyut], 512, 512, fmt, pal).convert("RGBA")
    sablon = sablonlar(menu)

    core = veri[A.DISK]
    _, tab = struct.unpack_from(">II", core, M.TPL + 4)
    ozgun = {}
    for no in (1, 2):
        h, pl = struct.unpack_from(">II", core, M.TPL + tab + no * 8)
        _, _, fmt, off = struct.unpack_from(">HHII", core, M.TPL + h)
        A.TPL = M.TPL
        ozgun[no] = G.ac(core[M.TPL + off:M.TPL + off + 1024 * 1024 // 2], 1024, 1024, fmt,
                         A.palet_coz(core, M.TPL + pl)).convert("RGBA")
    lib = M.ek_harfler(H.kutuphane(ozgun))

    yama = OYUN / "yama/riivolution"
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    for dosya in [*DOSYALAR, A.DISK]:
        b = veri[dosya]
        kisa = "core" if dosya == A.DISK else dosya.split("_")[1]
        mevcut = yama / ID6 / "files" / dosya  # metin yamasının ürettiği dosya
        hedef_veri = mevcut.read_bytes() if mevcut.exists() else b
        # metin yaması dosyayı büyütüp dokuları kaydırabilir: konum yamalı dosyadan alınır
        hedefler = [x[1] for x in atlaslar(hedef_veri)]
        for sira, bas, boyut, fmt, pal, en, boy in list(atlaslar(b)):
            if kisa == "core" and (kisa, sira) not in ELLE:  # öteki atlaslar atlas_kutu.py işi
                continue
            eski, hbas = b[bas:bas + boyut], hedefler[sira]
            assert hedef_veri[hbas:hbas + boyut] == eski, (dosya, "metin yaması dokuyu değiştirmiş")
            im = G.ac(eski, en, boy, fmt, pal).convert("RGBA")
            yeni, maske, adet = ciz(im, (kisa, sira), lib, sablon)
            if (kisa, sira) == ("ce02", 0):
                rastgele(im, yeni, maske)
            if not adet:
                continue
            kod = bytes(G.kodla(yeni, eski, fmt, pal, maske))
            assert len(kod) == boyut
            fark = [i for i in range(0, boyut, 32) if kod[i:i + 32] != eski[i:i + 32]]
            ilk, son = fark[0], fark[-1] + 32
            parca = f"{Path(dosya).parent.as_posix()}/{Path(dosya).stem}_t{sira}.bin"
            (yama / ID6 / "files" / parca).parent.mkdir(parents=True, exist_ok=True)
            (yama / ID6 / "files" / parca).write_bytes(kod[ilk:son])
            satir = (f'<file disc="/{dosya}" external="{ID6}/files/{parca}" '
                     f'offset="{hbas + ilk:#x}" length="{son - ilk:#x}" resize="false" />')
            if f'files/{parca}"' not in s:
                i = s.rindex("\n", 0, s.index("</patch>")) + 1
                s = s[:i] + "    " + satir + nl + s[i:]
            print(f"('{dosya}','files/{parca}',{hbas + ilk:#x},{son - ilk:#x}),  # {adet} etiket")
            if "--onizle" in sys.argv:
                bg = Image.new("RGBA", im.size, (110, 0, 120, 255))
                bg.alpha_composite(G.ac(kod, en, boy, fmt, pal).convert("RGBA"))
                bg.save(f"{sys.argv[sys.argv.index('--onizle') + 1]}{kisa}_{sira}.png")
    xml.write_bytes(s.encode("utf-8"))


if __name__ == "__main__":
    main()
