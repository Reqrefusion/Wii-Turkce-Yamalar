"""RE4 oyun kılavuzu sayfaları (SS/eng/f0*.tpl) ve bölüm kartları (f5*.tpl) Türkçe çizimi.

Her yazı için kutu, renk ve Türkçe metin tablodadır: eski yazının pikselleri çevreden
doldurulur, yeni yazı aynı yere çizilir. Yalnız değişen CMPR blokları yeniden kodlanır.
Kılavuz yazısı Cutive (OFL, varliklar/font), el yazısı notları Ink Free, bölüm kartları
Garamond'dur (Windows).

python resim_el.py [--onizle onek]
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ARAC = Path(__file__).resolve().parent
OYUN = ARAC.parent
sys.path.insert(0, str(OYUN.parent / "araclar"))
import gorsel_metin as G  # noqa: E402

ID6 = "RB4P08"
YAMA = OYUN / "yama/riivolution"
CUTIVE = str(OYUN / "varliklar/font/Cutive-Regular.ttf")
EL, GARAMOND = "C:/Windows/Fonts/Inkfree.ttf", "C:/Windows/Fonts/GARA.TTF"
MUREKKEP, KIRMIZI, ACIK = (28, 24, 22), (112, 28, 26), (214, 210, 205)


def y(kutu, metin, boy, renk=MUREKKEP, **kw):
    return dict(kutu=kutu, metin=metin, boy=boy, renk=renk, **kw)


def baslik(no, ad, ad_kutu):
    """Sayfa üstündeki ortak KONU / BAŞLIK / KUMANDA / AÇIKLAMA etiketleri."""
    return [
        y((27, 10, 58, 18), "KONU", 8, hiza="sol"), y((66, 11, 254, 28), f"OYUN KILAVUZU {no}", 14),
        y((26, 29, 64, 37), "BAŞLIK", 8, hiza="sol"), y(ad_kutu, ad, 10, hiza="sol"),
        y((27, 49, 82, 57), "KUMANDA", 8, hiza="sol"), y((28, 268, 64, 276), "AÇIKLAMA", 7, ACIK, hiza="sol"),
    ]


def kapak(no):
    return [y((214, 160, 430, 179), f"OYUN KILAVUZU {no}", 17, ACIK)]


def bolum(no, ust, alt_ad, alt):
    return [y(ust, f"- {no}. BÖLÜM -", 34, ACIK, font=GARAMOND, golge=True),
            y(alt, f"- {alt_ad} -", 34, ACIK, font=GARAMOND, golge=True)]


SAYFALAR = {
    "f01a": kapak("①"),
    "f01b": baslik("①", "ATEŞ ETME", (88, 30, 240, 43)) + [
        y((82, 52, 232, 69), "SİLAHI HAZIRLA", 15), y((150, 77, 214, 93), "NİŞAN AL", 14),
        y((466, 20, 578, 72), "lazeri Kontrol\nÇubuğu ile\nyönlendir", 14, KIRMIZI, font=EL, aci=8),
    ],
    "f01c": baslik("①", "SAVAŞ BIÇAĞI", (66, 28, 240, 41)) + [
        y((104, 49, 243, 67), "“HIZLI BIÇAK”", 15), y((38, 179, 116, 197), "“BIÇAK”", 14),
        y((208, 196, 250, 213), "NİŞAN", 14), y((44, 246, 104, 262), "BIÇAK", 14),
        y((278, 141, 520, 158), "“HIZLI BIÇAK”", 13, ACIK, hiza="sol"),
        y((280, 158, 612, 193), "Wii Kumandasını sallaman yeterli; en\nyakındaki düşmana bıçak savurursun.",
          13, ACIK, hiza="sol"),
        y((278, 203, 520, 219), "“BIÇAK”", 13, ACIK, hiza="sol"),
        y((280, 219, 612, 263), "Hedefi kendin seçip bıçakla saldır.\nBu yöntem Hızlı Bıçak'tan daha\ngüçlüdür.",
          13, ACIK, hiza="sol"),
        y((372, 99, 500, 116), "silah değiştirmek kolay", 13, KIRMIZI, font=EL, aci=-3),
    ],
    "f01d": baslik("①", "EYLEM DÜĞMESİ", (96, 33, 250, 47)) + [
        y((34, 242, 182, 259), "EYLEM DÜĞMESİ", 15),
        y((428, 187, 502, 209), "İÇERİ ATLA", 13, ACIK, aci=10),
    ],
    "f01e": baslik("①", "KAMERA", (70, 31, 240, 44)) + [
        y((74, 61, 216, 78), "KAMERAYI OYNAT", 15),
        y((350, 190, 504, 217), "kamera açısını değiştir", 14, KIRMIZI, font=EL, aci=-6),
    ],
    "f03a": kapak("②"),
    "f03b": baslik("②", "DOLDURMA", (108, 30, 240, 43)) + [
        y((100, 52, 180, 69), "DOLDUR", 15),
        y((402, 31, 506, 49), "silahını doldur", 14, KIRMIZI, font=EL, aci=-3),
    ],
    "f03c": baslik("②", "TEKME", (122, 30, 240, 43)) + [y((78, 242, 140, 259), "TEKME", 15)],
    "f03d": baslik("②", "ENVANTER EKRANLARI", (60, 33, 256, 46)) + [
        y((50, 67, 236, 84), "EKRAN DEĞİŞTİR", 15),
        y((478, 62, 632, 96), "silah ve iyileştirme\nekranı", 13, KIRMIZI, font=EL, aci=-3),
        y((264, 168, 392, 207), "anahtar ve\nhazine ekranı", 13, KIRMIZI, font=EL, aci=6),
    ],
    "f09a": [y((228, 159, 431, 180), "OYUN KILAVUZU ③", 17, ACIK)],
    "f09b": baslik("③", "KOMUTLAR", (82, 30, 240, 43)) + [
        y((66, 240, 224, 257), "KOMUT VER", 15),
        y((534, 60, 592, 78), "takip et", 14, KIRMIZI, font=EL), y((274, 177, 314, 194), "bekle", 14, KIRMIZI, font=EL),
    ],
    "f09c": baslik("③", "ASHLEY VE EYLEM DÜĞMESİ", (30, 31, 258, 46)) + [
        y((68, 241, 218, 258), "EYLEM DÜĞMESİ", 15),
        y((348, 214, 388, 230), "YAKALA", 10, ACIK, hiza="sol"),
    ],
    "f09d": baslik("③", "ASHLEY'NİN SAĞLIĞI", (98, 31, 260, 44)),
    "f09e": baslik("③", "ASHLEY DÜŞMANIN ELİNDEYSE", (100, 29, 400, 43)) + [
        y((80, 90, 186, 108), "düşmanı vur", 13, KIRMIZI, font=EL, aci=-4),
        y((366, 130, 600, 162), "işareti, Ashley'nin kaçırıldığını\ngösterir.", 13, KIRMIZI, font=CUTIVE),
    ],
    "f51a": bolum(1, (60, 55, 278, 91), "Kilise Çanını Çal", (126, 292, 522, 329)),
    "f52a": bolum(2, (56, 82, 272, 118), "Luis'i Kurtar", (188, 292, 438, 329)),
    "f53a": bolum(3, (62, 74, 280, 110), "Örneği Geri Al", (132, 293, 518, 330)),
    "f54a": bolum(4, (62, 73, 282, 109), "Leon Suikastını Durdur", (84, 292, 550, 329)),
    "f55a": bolum(5, (252, 72, 474, 108), "Örneği Ele Geçir", (140, 292, 502, 329)),
}


def maske_bul(a: np.ndarray, kutu, renk, golge) -> np.ndarray:
    """Kutu içinde silinecek eski yazı pikselleri."""
    x0, y0, x1, y1 = kutu
    p = a[y0:y1, x0:x1].astype(float)
    isik = p.mean(axis=2)
    zemin = np.median(isik)
    if renk == ACIK:
        m = isik > max(zemin + 16, 80)
    elif renk == KIRMIZI:
        m = (p[..., 0] - p[..., 1] > 28)
    else:
        m = isik < zemin - 22
    im = Image.fromarray((m * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MaxFilter(7 if golge else 5 if renk == ACIK else 3))
    if golge:  # gölge sağ alta düşer
        g = Image.new("L", im.size)
        g.paste(im, (3, 3))
        im = Image.fromarray(np.maximum(np.array(im), np.array(g)))
        im = im.filter(ImageFilter.MaxFilter(3))
    tam = np.zeros(a.shape[:2], bool)
    tam[y0:y1, x0:x1] = np.array(im) > 0
    return tam


def doldur(a: np.ndarray, m: np.ndarray) -> np.ndarray:
    """Maskeli pikselleri komşularından yayarak doldur."""
    ys, xs = np.nonzero(m)
    if not len(ys):
        return a
    y0, y1 = max(ys.min() - 2, 0), min(ys.max() + 3, a.shape[0])
    x0, x1 = max(xs.min() - 2, 0), min(xs.max() + 3, a.shape[1])
    p = a[y0:y1, x0:x1].astype(float)
    k = m[y0:y1, x0:x1]
    p[k] = np.median(p[~k], axis=0) if (~k).any() else p[k]
    for _ in range(400):
        q = np.pad(p, ((1, 1), (1, 1), (0, 0)), mode="edge")
        ort = (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4
        p[k] = ort[k]
    out = a.copy()
    out[y0:y1, x0:x1] = p.round().astype(np.uint8)
    return out


def yazi_maskesi(metin: str, yol: str, boy: int) -> Image.Image:
    """Satırları ortalanmış (ya da sola dayalı sonradan kırpılan) yazı maskesi."""
    f = ImageFont.truetype(yol, round(boy * 4 * (1.15 if yol == CUTIVE else 1.25 if yol == EL else 1.0)))
    satirlar = metin.split("\n")
    adim = round(sum(f.getmetrics()) * (0.86 if yol == EL else 0.9))
    en = round(max(f.getlength(s.replace("①", "OO").replace("②", "OO").replace("③", "OO")) for s in satirlar)) + 16
    im = Image.new("L", (en, adim * len(satirlar) + sum(f.getmetrics()) // 2))
    d = ImageDraw.Draw(im)
    for i, s in enumerate(satirlar):
        x, taban = 4.0, i * adim + f.getmetrics()[0]
        for parca in s.replace("①", "\0001").replace("②", "\0002").replace("③", "\0003").split("\0"):
            if parca[:1] in "123" and parca[:1] and s[-1] in "①②③" and len(parca) == 1:
                r = -f.getbbox("H", anchor="ls")[1] * 0.62  # daireli rakam
                cx, cy = x + r, taban - r * 0.95
                d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=255, width=max(3, int(r / 7)))
                k = ImageFont.truetype(yol, int(r * 1.5))
                d.text((cx, cy), parca, font=k, anchor="mm", fill=255)
                x += 2 * r
            else:
                d.text((x, taban), parca, font=f, anchor="ls", fill=255, stroke_width=1 if yol != GARAMOND else 2,
                       stroke_fill=255)
                x += f.getlength(parca)
    im = im.crop(im.getbbox())
    return im.resize((max(1, im.width // 4), max(1, im.height // 4)), Image.Resampling.LANCZOS)


def ciz(im: Image.Image, isler: list) -> tuple[Image.Image, Image.Image]:
    a = np.array(im.convert("RGB"))
    maske = np.zeros(a.shape[:2], bool)
    for i in isler:
        maske |= maske_bul(a, i["kutu"], i["renk"], i.get("golge", False))
    yeni = Image.fromarray(doldur(a, maske)).convert("RGBA")
    m_tum = Image.fromarray((maske * 255).astype(np.uint8))
    for i in isler:
        x0, y0, x1, y1 = i["kutu"]
        m = yazi_maskesi(i["metin"], i.get("font", CUTIVE), i["boy"])
        if i.get("aci"):
            m = m.rotate(i["aci"], Image.Resampling.BICUBIC, expand=True)
        en_cok = x1 - x0 + (6 if i.get("hiza") != "sol" else 40)
        if m.width > en_cok:
            m = m.resize((en_cok, m.height), Image.Resampling.LANCZOS)
        px = x0 if i.get("hiza") == "sol" else (x0 + x1 - m.width) // 2
        py = (y0 + y1 - m.height) // 2
        if i.get("golge"):
            golge = m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
            yeni.paste((10, 6, 8, 255), (px + 3, py + 3), golge)
            m_tum.paste(255, (px + 3, py + 3), golge.point(lambda v: 255 if v > 20 else 0))
        yeni.paste(i["renk"] + (255,), (px, py), m)
        m_tum.paste(255, (px, py), m.point(lambda v: 255 if v > 20 else 0))
    return yeni, m_tum


def main() -> None:
    onizle = sys.argv[sys.argv.index("--onizle") + 1] if "--onizle" in sys.argv else None
    xml = YAMA / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    with tempfile.TemporaryDirectory() as t:
        kok = G._cikar(ID6, [f"+/files/SS/eng/{a}.tpl" for a in SAYFALAR], Path(t))
        for ad, isler in SAYFALAR.items():
            b = (kok / f"SS/eng/{ad}.tpl").read_bytes()
            tablo = struct.unpack_from(">I", b, 8)[0]
            bas = struct.unpack_from(">I", b, tablo)[0]
            boy, en, fmt, off = struct.unpack_from(">HHII", b, bas)
            assert (en, boy, fmt) == (640, 360, 14), (ad, en, boy, fmt)
            eski = b[off:off + en * boy // 2]
            im = G.ac(eski, en, boy, fmt, None).convert("RGBA")
            yeni, maske = ciz(im, isler)
            kod = bytes(G.kodla(yeni, eski, fmt, None, maske))
            assert len(kod) == len(eski)
            hedef = YAMA / ID6 / "files/DATA/files/SS/eng" / f"{ad}.tpl"
            hedef.parent.mkdir(parents=True, exist_ok=True)
            hedef.write_bytes(b[:off] + kod + b[off + len(kod):])
            disk = f"/SS/eng/{ad}.tpl"
            if f'disc="{disk}"' not in s:
                i = s.rindex(nl, 0, s.index("</patch>")) + len(nl)
                s = s[:i] + f'    <file disc="{disk}" external="{ID6}/files/DATA/files{disk}" />' + nl + s[i:]
            if onizle:
                G.ac(kod, en, boy, fmt, None).convert("RGB").save(f"{onizle}{ad}.png")
    xml.write_bytes(s.encode("utf-8"))
    print("sayfa:", len(SAYFALAR))


if __name__ == "__main__":
    main()
