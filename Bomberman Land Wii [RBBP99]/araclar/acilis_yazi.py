"""Bomberman açılış dokuları: A düğmesine bas, atla, yükleniyor, iptal, karakterler.

Dokular cddata.dig içindeki RGBA8 TPL'lerdir. Metin yaması arşiv girdilerini taşıyabildiği için
konum, XML'deki parçalar uygulanmış dosyadan hesaplanır. Değişen doku blokları, orayı zaten
kaplayan bir parça dosyası varsa onun içine yazılır (metin yaması yeniden üretilirse bu araç
yeniden çalıştırılır); yoksa `resize="false"` parçası olarak XML'e eklenir. Yazı tipi Bahnschrift (Windows) ile
çizilir; renk geçişi ve kenar rengi özgün dokudan alınır.

python acilis_yazi.py [--onizle onek]
"""
from __future__ import annotations

import math
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ARAC = Path(__file__).resolve().parent
OYUN = ARAC.parent
sys.path.insert(0, str(ARAC))
sys.path.insert(0, str(OYUN.parent / "araclar"))
import atlas_incele as atlas  # noqa: E402
import gorsel_metin as G  # noqa: E402

ID6 = "RBBP99"
YAMA = OYUN / "yama/riivolution"
ONEK = "cddata.dig.acilis"
# ad -> (grup, girdi) listesi, doku sırası
HEDEFLER = {
    "bas": ([(637, 1), (685, 5), (690, 6)], 2),
    "atla": ([(637, 1), (685, 5), (690, 6)], 6),
    "yukleniyor": ([(16, 7), (18, 1)], 0),
    "iptal": ([(689, 1)], 0),
}


def yazi_tipi(boy, ad="Bold SemiCondensed", dosya="C:/Windows/Fonts/bahnschrift.ttf"):
    f = ImageFont.truetype(dosya, boy)
    if ad:
        f.set_variation_by_name(ad)
    return f


def boyla(cap, **kw):
    for boy in range(8, 90):
        f = yazi_tipi(boy, **kw)
        b = f.getbbox("H", anchor="ls")
        if -b[1] >= cap:
            return f
    return f


def renkler(bolge):
    """(satır başına dolgu rengi, kenar rengi) — özgün yazıdan."""
    px = bolge.load()
    dolgu, kenar = [], []
    for y in range(bolge.height):
        acik = []
        for x in range(bolge.width):
            r, g, b, a = px[x, y]
            if a > 240:
                (acik if r + g + b > 300 else kenar).append((r, g, b))
        dolgu.append(sorted(acik, key=sum)[len(acik) // 2] if len(acik) > 3 else None)
    dolu = [d for d in dolgu if d]
    ilk = next(i for i, d in enumerate(dolgu) if d)
    for i, d in enumerate(dolgu):
        if not d:
            dolgu[i] = dolu[0] if i < ilk else dolu[-1]
    return dolgu, sorted(kenar, key=sum)[len(kenar) // 2]


def boya(maske, kalin, dolgu, kenar):
    """Maskeli yazıyı dikey renk geçişi ve kenarla boya."""
    gecis = Image.new("RGBA", maske.size)
    d = ImageDraw.Draw(gecis)
    for y in range(maske.height):
        d.line((0, y, maske.width, y), fill=dolgu[min(y, len(dolgu) - 1)] + (255,))
    out = Image.new("RGBA", maske.size, kenar + (0,))
    out.paste(Image.new("RGBA", maske.size, kenar + (255,)), (0, 0), kalin)
    out.paste(gecis, (0, 0), maske)
    return out


def satir(metin, en, yuk, cap, taban, dolgu, kenar, kalinlik=2, **kw):
    f = boyla(cap, **kw)
    m, k = Image.new("L", (en * 4, yuk)), Image.new("L", (en * 4, yuk))
    w = f.getlength(metin)
    for im, s in ((m, 0), (k, kalinlik)):
        ImageDraw.Draw(im).text((en * 2 - w / 2, taban), metin, font=f, anchor="ls", fill=255,
                                stroke_width=s, stroke_fill=255)
    x0, _, x1, _ = k.getbbox()
    if x1 - x0 > en:  # sığmıyorsa yatayda sıkıştır
        m, k = (im.crop((x0, 0, x1, yuk)).resize((en, yuk), Image.Resampling.LANCZOS) for im in (m, k))
    else:
        sol = en * 2 - en // 2
        m, k = m.crop((sol, 0, sol + en, yuk)), k.crop((sol, 0, sol + en, yuk))
    return boya(m, k, dolgu, kenar)


def bantlar(im):
    a = im.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    dolu = [a.crop((0, y, im.width, y + 1)).getbbox() is not None for y in range(im.height)]
    out, y = [], 0
    while y < im.height:
        if dolu[y]:
            b = y
            while y < im.height and dolu[y]:
                y += 1
            out.append((b, y))
        y += 1
    return out


def ciz_bas(im):
    """İki cümle üç satıra bölünmüş: satır1 + satır2 başı; satır3 + satır2 devamı."""
    b1, b2, b3 = [b for b in bantlar(im) if b[1] - b[0] > 10][:3]
    bol = 107  # ikinci satırda ilk cümlenin bittiği sütun
    a2 = im.crop((0, b2[0], 256, b2[1])).getchannel("A").getbbox()
    son = a2[2] + 1
    yeni = im.copy()
    for (y0, y1), metin, ek in ((b1, "A DÜĞMESİNE BAS", (0, bol)), (b3, "ATLAMAK İÇİN A'YA BAS", (bol, son))):
        h = y1 - y0
        dolgu, kenar = renkler(im.crop((0, y0, 256, y1)))
        toplam = 256 + ek[1] - ek[0]
        # Türkçe noktalar büyük harfin üstüne taşar: büyük harf boyu biraz küçük tutulur
        s = satir(metin, toplam, h, h - 9, h - 3, dolgu, kenar)
        yeni.paste((0, 0, 0, 0), (0, y0, 256, y1))
        yeni.paste((0, 0, 0, 0), (ek[0], b2[0], ek[1], b2[1]))
        yeni.paste(s.crop((0, 0, 256, h)), (0, y0))
        parca = s.crop((256, 0, toplam, h))
        yeni.paste(parca, (ek[0], b2[0]), parca)
    return yeni


def ciz_atla(im):
    kutu = (428, 70, 512, 104)  # A simgesinin altındaki SKIP
    bolge = im.crop(kutu)
    bb = bolge.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
    dolgu, kenar = renkler(bolge.crop(bb))
    h = bb[3] - bb[1]
    s = satir("ATLA", bolge.width, h + 1, h - 4, h - 2, dolgu, kenar, ad=None,
              dosya="C:/Windows/Fonts/arialbi.ttf")
    yeni = im.copy()
    yeni.paste((0, 0, 0, 0), (kutu[0], kutu[1] + bb[1], kutu[2], kutu[1] + bb[3]))
    yeni.paste(s, (kutu[0], kutu[1] + bb[1]))
    return yeni


def ciz_yukleniyor(im):
    """Yay üzerindeki NOW LOADING yerine aynı yayda YÜKLENİYOR."""
    kat = 4
    bolge = (104, 0, 256, 74)
    a = im.crop(bolge).getchannel("A").point(lambda v: 255 if v > 128 else 0)
    x0, y0, x1, y1 = a.getbbox()
    x0, x1, y0, y1 = x0 + bolge[0], x1 + bolge[0], y0, y1
    yari = (x1 - x0) / 2
    cx, cy = (x0 + x1) / 2, y0 + yari
    dolgu, kenar = renkler(im.crop((int(cx) - 8, y0, int(cx) + 8, y0 + 20)))
    yazi_boyu = 17
    orta = yari - yazi_boyu / 2 - 3  # harf orta yarıçapı
    f = boyla(yazi_boyu * kat)
    metin = "YÜKLENİYOR"
    harfler = sum(f.getlength(c) for c in metin)
    ara = max(0.5 * kat, (2.6 * orta * kat - harfler) / (len(metin) - 1))  # yayın açısı 150 derece
    toplam = harfler + ara * (len(metin) - 1)
    aci = -(toplam / (orta * kat)) / 2  # tepe = 0 rad
    maske = Image.new("L", (im.width * kat, im.height * kat))
    kalin = maske.copy()
    for c in metin:
        w = f.getlength(c)
        th = aci + (w / 2) / (orta * kat)
        aci += (w + ara) / (orta * kat)
        for hedef, s in ((maske, 0), (kalin, 2 * kat)):
            g = Image.new("L", (yazi_boyu * kat * 4,) * 2)
            o = g.width / 2
            ImageDraw.Draw(g).text((o, o + yazi_boyu * kat / 2), c, font=f, anchor="ms", fill=255,
                                   stroke_width=s, stroke_fill=255)
            g = g.rotate(-math.degrees(th), Image.Resampling.BICUBIC, center=(o, o))
            mx = (cx + orta * math.sin(th)) * kat
            my = (cy - orta * math.cos(th)) * kat
            katman = Image.new("L", hedef.size)
            katman.paste(g, (round(mx - o), round(my - o)))
            hedef.paste(255, (0, 0), katman)
    maske = maske.resize(im.size, Image.Resampling.LANCZOS)
    kalin = kalin.resize(im.size, Image.Resampling.LANCZOS)
    parlak = sorted(dolgu, key=sum)[len(dolgu) // 2]
    yazi = boya(maske, kalin, [parlak] * im.height, kenar)
    yeni = im.copy()
    # yalnız eski yazının yayı silinir
    d = ImageDraw.Draw(yeni)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if math.hypot(x - cx, y - cy) > yari - 22:
                d.point((x, y), fill=(0, 0, 0, 0))
    yeni.alpha_composite(yazi)
    return yeni


def ciz_iptal(im):
    yeni = im.copy()
    for kutu, metin in (((100, 36, 186, 57), "İptal"), ((0, 61, 136, 84), "Karakterler")):
        bolge = im.crop(kutu)
        bb = bolge.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox()
        ic = bolge.crop(bb)
        dolgu, kenar = renkler(ic)
        h = bb[3] - bb[1]
        s = satir(metin, bb[2] - bb[0], h + 2, h - 6, h - 2, dolgu, kenar, ad=None,
                  dosya="C:/Windows/Fonts/verdanab.ttf")
        yeni.paste((0, 0, 0, 0), kutu)
        yeni.paste(s, (kutu[0] + bb[0], kutu[1] + bb[1] - 1))
    return yeni


CIZ = {"bas": ciz_bas, "atla": ciz_atla, "yukleniyor": ciz_yukleniyor, "iptal": ciz_iptal}


def rgba8(im):
    px, out = im.load(), bytearray()
    for by in range(0, im.height, 4):
        for bx in range(0, im.width, 4):
            ar, gb = bytearray(), bytearray()
            for y in range(by, by + 4):
                for x in range(bx, bx + 4):
                    r, g, b, a = px[x, y]
                    ar += bytes((a, r))
                    gb += bytes((g, b))
            out += ar + gb
    return bytes(out)


def yamali_dosya(ozgun: bytes) -> bytearray:
    d = bytearray(ozgun)
    for n in ET.parse(YAMA / f"{ID6}.xml").getroot().iter("file"):
        if n.get("disc") != "/cddata.dig" or ONEK in n.get("external"):
            continue
        v = (YAMA / n.get("external")).read_bytes()
        o = int(n.get("offset", "0"), 0)
        son = o + int(n.get("length", "0"), 0)
        v = v[:son - o].ljust(son - o, b"\0")
        if len(d) < son:
            d.extend(bytes(son - len(d)))
        d[o:son] = v
    return d


def parcalar():
    """cddata.dig'e uygulanan parça dosyaları: (konum, boy, yol)."""
    return [(int(n.get("offset", "0"), 0), int(n.get("length", "0"), 0), YAMA / n.get("external"))
            for n in ET.parse(YAMA / f"{ID6}.xml").getroot().iter("file")
            if n.get("disc") == "/cddata.dig" and ONEK not in n.get("external")]


def konumlar(d: bytes):
    """(grup, girdi) -> girdinin dosyadaki başlangıcı ve boyu."""
    out = {}
    for i in range(struct.unpack_from(">I", d)[0] * 128):
        a, s, c, _ = struct.unpack_from(">4I", d, i * 16)
        if a:
            for j in range(c):
                _, boy, o, _ = struct.unpack_from(">4I", d, a * 2048 + j * 16)
                out[i, j] = (a * 2048 + o, boy)
    return out


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        d = G._cikar(ID6, ["+/files/cddata.dig"], Path(t))
        ozgun = (d / "cddata.dig").read_bytes()
    veri = yamali_dosya(ozgun)
    yerler, ozgun_yerler = konumlar(veri), konumlar(ozgun)
    isler: dict[int, tuple] = {}  # doku konumu -> (ad, en, boy, özgün doku)
    for ad, (girdiler, sira) in HEDEFLER.items():
        for g in girdiler:
            bas, boy = yerler[g]
            tex = list(atlas.tpl(bytes(veri[bas:bas + boy])))[sira]
            _, _, w, h, fmt, off, data, _, _ = tex
            assert fmt == 6 and len(data) == w * h * 4, (ad, g, w, h, fmt)
            obas, oboy = ozgun_yerler[g]
            isler[bas + off] = (ad, w, h, list(atlas.tpl(ozgun[obas:obas + oboy]))[sira][6])
    xml = YAMA / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    s = nl.join(x for x in s.split(nl) if ONEK not in x)
    uretilen: dict[tuple, Image.Image] = {}
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    mevcut = parcalar()
    for n, (konum, (ad, w, h, eski)) in enumerate(sorted(isler.items())):
        im = atlas.decode((0, 0, w, h, 6, 0, eski, b"", 0))
        yeni = uretilen.setdefault((ad, eski), CIZ[ad](im))
        kod = bytearray(rgba8(yeni))
        # yazısı değişmeyen bloklar özgün baytlarıyla kalır
        eski_kod = rgba8(im)
        for i in range(0, len(kod), 64):
            if kod[i:i + 64] == eski_kod[i:i + 64]:
                kod[i:i + 64] = eski[i:i + 64]
        fark = [i for i in range(0, len(kod), 64) if kod[i:i + 64] != eski[i:i + 64]]
        ilk, son = fark[0], fark[-1] + 64
        su_an = veri[konum:konum + len(kod)]
        assert all(su_an[i:i + 64] in (eski[i:i + 64], kod[i:i + 64]) for i in range(0, len(kod), 64)), ad
        kaplayan = [x for x in mevcut if x[0] <= konum + ilk and konum + son <= x[0] + x[1]]
        if kaplayan:
            o, boy, yol = kaplayan[-1]
            icerik = bytearray(yol.read_bytes()[:boy].ljust(boy, b"\0"))
            icerik[konum + ilk - o:konum + son - o] = kod[ilk:son]
            yol.write_bytes(icerik)
            print(ad, hex(konum + ilk), hex(son - ilk), "->", yol.name)
        parca = f"{ONEK}_{n:02}_{ad}"
        if kaplayan:
            (YAMA / ID6 / "files" / parca).unlink(missing_ok=True)
        else:
            (YAMA / ID6 / "files" / parca).write_bytes(kod[ilk:son])
        satir_ = (f'<file disc="/cddata.dig" external="{ID6}/files/{parca}" '
                  f'offset="{konum + ilk:#x}" length="{son - ilk:#x}" resize="false" />')
        if not kaplayan:
            i = s.rindex(nl, 0, s.index("</patch>")) + len(nl)
            s = s[:i] + "    " + satir_ + nl + s[i:]
            print(parca, hex(konum + ilk), hex(son - ilk))
        if onizle:
            bg = Image.new("RGBA", yeni.size, (110, 0, 120, 255))
            bg.alpha_composite(yeni)
            bg.resize((w * 2, h * 2), 0).save(f"{onizle}{n:02}_{ad}.png")
    xml.write_bytes(s.encode("utf-8"))


if __name__ == "__main__":
    main()
