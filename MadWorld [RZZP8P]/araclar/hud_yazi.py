"""MadWorld dövüş arayüzü yazıları (etc/core2_us.dat içindeki 1024x1024 CI8 atlas).

Harfler oyunun kendi fırça yazılarından kesilir; küçük "NOW LOADING"/"RELOAD" için
baslik_harf harfleri kullanılır. Yalnız atlas dokusu, dosya içindeki kendi yerine parça
olarak yamalanır. Fırça harflerinde K, P, Z yok.

python hud_yazi.py [--onizle cikti.png]
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atlas_kutu as A  # noqa: E402
import baslik_harf as H  # noqa: E402

G, OYUN, ID6 = A.G, A.OYUN, A.ID6
DISK = "etc/core2_us.dat"
TPL = 0x5895E0  # dosya içindeki gömülü TPL
PARCA = "etc/core2_us_hud.bin"

# harf -> (etiket, parça sırası)
SATIR = {
    "F1": (465, 292, 655, 318),  # FINAL BLOW!
    "V": (462, 322, 658, 350),  # VIOLENCE CHANCE
    "M": (782, 196, 990, 236),  # MEGA SLICER!
    "H": (0, 116, 270, 146),  # HURRICANE BLADE
    "C": (818, 310, 940, 336),  # CATEGORY
}
HARF = {"F": ("F1", 0), "I": ("F1", 1), "N": ("F1", 2), "A": ("F1", 3), "L": ("F1", 4), "B": ("F1", 5),
        "O": ("F1", 7), "W": ("F1", 8), "!": ("F1", 9), "E": ("V", 4), "G": ("M", 3),
        "S": ("M", 5), "U": ("H", 1), "R": ("H", 2), "D": ("H", 13), "T": ("C", 2), "C": ("V", 7), "V": ("V", 0)}

# (özgün metnin kutusu, Türkçesi)
FIRCA = [
    ((0, 116, 270, 146), "FIRTINA BIÇAĞI"), ((782, 155, 990, 192), "SON DARBE!"),
    ((782, 196, 990, 236), "MEGA DİLİMLER!"), ((465, 292, 655, 318), "SON VURUŞ!"),
    ((462, 322, 658, 350), "ŞİDDET FIRSATI"), ((818, 310, 940, 336), "TÜR"),
]
BEYAZ = (255, 255, 255, 255)
SIYAH = (0, 0, 0, 255)


def firca_harfleri(im: Image.Image) -> dict:
    parcalar = {ad: H.harfler(im, k) for ad, k in SATIR.items()}
    boylar = {ad: sorted(g.height for g in p)[len(p) // 2] - 2 for ad, p in parcalar.items()}
    lib = {c: (parcalar[ad][i], boylar[ad]) for c, (ad, i) in HARF.items()}
    # temiz bir M yok (MEGA'daki dilimli); aynı fırçanın W harfi 180 derece döndürülür
    m, boy = lib["W"]
    lib["M"] = (m.rotate(180), boy)
    return lib


def yazi(lib: dict, metin: str, en: int, boy: int) -> Image.Image:
    """en x boy kutuya ortalanmış maske (oran korunur, gerekirse yatay sıkıştırılır)."""
    m = H.diz(lib, metin, boy)
    w = min(en, max(1, round(m.width * boy / m.height)))
    out = Image.new("L", (en, boy))
    out.paste(m.resize((w, boy), Image.Resampling.LANCZOS), ((en - w) // 2, 0))
    return out


def ciz(im: Image.Image, knife: dict) -> tuple[Image.Image, Image.Image]:
    firca = firca_harfleri(im)
    yeni, maske = im.copy(), Image.new("L", im.size)

    def koy(kutu, m, renk=BEYAZ, zemin=(0, 0, 0, 0), kontur=False):
        x0, y0, x1, y1 = kutu
        bos = Image.new("RGBA", (x1 - x0, y1 - y0), zemin)
        if kontur:
            bos.paste(SIYAH, (0, 0), m.filter(H.ImageFilter.MaxFilter(3)))
        bos.paste(Image.new("RGBA", bos.size, renk), (0, 0), m)
        yeni.paste(bos, (x0, y0))
        maske.paste(255, kutu)

    for kutu, metin in FIRCA:
        bx = im.crop(kutu).getchannel("A").point(lambda v: 255 if v > 30 else 0).getbbox()
        k = (kutu[0] + bx[0], kutu[1] + bx[1], kutu[0] + bx[2], kutu[1] + bx[3])
        koy(k, yazi(firca, metin, k[2] - k[0], k[3] - k[1]))

    # "Evaluation-": siyah leke üstünde beyaz yazı
    koy((678, 496, 768, 514), yazi(firca, "DEĞERLENDİRME", 90, 18), zemin=SIYAH)

    # "RELOAD!": beyaz lekenin içinden oyulmuş harfler
    k = (546, 515, 640, 539)
    oy = yazi(firca, "DOLDUR!", 92, 22)
    blok = Image.new("RGBA", (k[2] - k[0], k[3] - k[1]), BEYAZ)
    blok.paste((255, 255, 255, 0), (1, 1), oy)
    yeni.paste(blok, k[:2])
    maske.paste(255, k)

    for kutu, metin in (((6, 435, 146, 453), "YÜKLENİYOR"), ((306, 660, 380, 675), "DOLDUR")):
        en, boy = kutu[2] - kutu[0], kutu[3] - kutu[1]
        m = Image.new("L", (en, boy))
        m.paste(yazi(knife, metin, en - 2, boy - 2), (1, 1))
        koy(kutu, m, kontur=True)
    return yeni, maske


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        d = G._cikar(ID6, [f"+/files/{DISK}", f"+/files/{A.DISK}"], Path(t))
        b = (d / DISK).read_bytes()
        core = (d / A.DISK).read_bytes()
    _, tab = struct.unpack_from(">II", core, A.TPL + 4)
    ozgun = {}
    for no in (1, 2):
        h, pl = struct.unpack_from(">II", core, A.TPL + tab + no * 8)
        _, _, fmt, off = struct.unpack_from(">HHII", core, A.TPL + h)
        ozgun[no] = G.ac(core[A.TPL + off:A.TPL + off + 1024 * 1024 // 2], 1024, 1024, fmt,
                         A.palet_coz(core, A.TPL + pl)).convert("RGBA")
    knife = H.kutuphane(ozgun)

    assert b[TPL:TPL + 4] == bytes.fromhex("0020af30")
    _, tab = struct.unpack_from(">II", b, TPL + 4)
    h, pl = struct.unpack_from(">II", b, TPL + tab)
    boy, en, fmt, off = struct.unpack_from(">HHII", b, TPL + h)
    assert (en, boy, fmt) == (1024, 1024, 9)
    A.TPL = TPL  # palet konumu bu TPL'ye göre
    pal = A.palet_coz(b, TPL + pl)
    bas = TPL + off
    assert bas % 4 == 0
    veri = b[bas:bas + en * boy]
    im = G.ac(veri, en, boy, fmt, pal).convert("RGBA")
    yeni, maske = ciz(im, knife)
    kod = bytes(G.kodla(yeni, veri, fmt, pal, maske))
    assert len(kod) == len(veri)

    yama = OYUN / "yama/riivolution"
    hedef = yama / ID6 / "files" / PARCA
    hedef.write_bytes(kod)
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    if PARCA not in s:
        i = s.rindex("\n", 0, s.index("</patch>")) + 1
        ek = f'    <file disc="/{DISK}" external="{ID6}/files/{PARCA}" offset="{bas:#x}" length="{len(kod):#x}" resize="false" />{nl}'
        xml.write_bytes((s[:i] + ek + s[i:]).encode())
    print(PARCA, hex(bas), len(kod), sum(x != y for x, y in zip(veri, kod)), "bayt değişti")
    if "--onizle" in sys.argv:
        s = Image.new("RGBA", (2048, 1024), (110, 0, 120, 255))
        s.alpha_composite(im, (0, 0))
        s.alpha_composite(G.ac(kod, en, boy, fmt, pal).convert("RGBA"), (1024, 0))
        s.save(sys.argv[sys.argv.index("--onizle") + 1])


if __name__ == "__main__":
    main()
