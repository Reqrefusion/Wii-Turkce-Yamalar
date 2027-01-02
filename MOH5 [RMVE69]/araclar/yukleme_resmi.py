#!/usr/bin/env python3
"""Medal of Honor Vanguard: yükleme ekranındaki "LOADING" resmini "YÜKLENİYOR" yapar.

    python -X utf8 yukleme_resmi.py [--onizle dosya.png]

data/loading/start_us.gsh: 512x256 RGBA8, 48 baytlık başlık (bazı sürümlerde RefPack sıkışık).
Yazı tipi: varliklar/font/Jost.ttf (OFL), Futura'nın açık benzeri.
"""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OYUN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(OYUN.parent / "araclar"))
import gorsel_metin as G  # noqa: E402
import refpack  # noqa: E402

ID6 = "RMVE69"
DISK = "data/loading/start_us.gsh"


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        ham = (G._cikar(ID6, [f"+/files/{DISK}"], Path(t)) / DISK).read_bytes()
    sikisik = ham[:2] == b"\x10\xfb"
    d = refpack.ac(ham) if sikisik else ham
    bas = struct.unpack_from(">I", d, 20)[0]
    w, h = struct.unpack_from(">HH", d, bas + 4)
    assert (w, h) == (512, 256), (w, h)
    veri = d[bas + 16:bas + 16 + w * h * 4]
    im = G.ac(veri, w, h, 6, None).convert("RGBA")
    parlak = im.convert("L").point(lambda v: 255 if v > 100 else 0)
    x0, y0, x1, y1 = parlak.getbbox()
    zemin = im.getpixel((2, 2))

    f = ImageFont.truetype(str(OYUN / "varliklar/font/Jost.ttf"), 120)
    f.set_variation_by_axes([850])
    metin = "YÜKLENİYOR"
    # büyük harf yüksekliği özgün yazıyla aynı; İ ve Ü işaretleri yukarı taşar
    L, T, R, B = f.getbbox(metin, anchor="ls")
    kucult = (y1 - y0) / -f.getbbox("LOADING", anchor="ls")[1]
    m = Image.new("L", (R - L, B - T))
    ImageDraw.Draw(m).text((-L, -T), metin, font=f, fill=255, anchor="ls")
    m = m.resize((round(m.width * kucult), round(m.height * kucult)), Image.Resampling.LANCZOS)
    sol, tepe = (x0 + x1 - m.width) // 2, round(y1 + T * kucult)
    yeni = im.copy()
    yeni.paste(zemin, (x0 - 3, y0 - 3, x1 + 3, y1 + 3))
    yeni.paste((255, 255, 255, 255), (sol, tepe), m)

    maske = Image.new("L", im.size)
    maske.paste(255, (min(sol, x0) - 4, min(tepe, y0) - 4, max(sol + m.width, x1) + 4, y1 + 8))
    kod = G.kodla(yeni, veri, 6, None, maske)
    duz = d[:bas + 16] + kod + d[bas + 16 + len(kod):]
    cikti = refpack.sikistir(duz) if sikisik else duz

    yama = OYUN / "yama/riivolution"
    hedef = yama / ID6 / "files" / DISK
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(cikti)
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    if f'disc="/{DISK}"' not in s:
        i = s.rindex("\n", 0, s.index("</patch>")) + 1
        ek = f'    <file disc="/{DISK}" external="{ID6}/files/{DISK}" resize="true" />{nl}'
        xml.write_bytes((s[:i] + ek + s[i:]).encode())
    print(DISK, len(ham), "->", len(cikti))
    if "--onizle" in sys.argv:
        s = Image.new("RGBA", (w, h * 2))
        s.paste(im, (0, 0))
        s.paste(G.ac(kod, w, h, 6, None).convert("RGBA"), (0, h))
        s.save(sys.argv[sys.argv.index("--onizle") + 1])


if __name__ == "__main__":
    main()
