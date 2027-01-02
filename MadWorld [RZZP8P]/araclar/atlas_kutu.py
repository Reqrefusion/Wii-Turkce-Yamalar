#!/usr/bin/env python3
"""MadWorld: core_us.idd arayüz atlaslarındaki beyaz kutu yazılarını (soru ve menü) Türkçeleştirir.

    python -X utf8 atlas_kutu.py [--onizle dosya.png]

Yalnız kutu içindeki siyah yazı silinip yeniden çizilir; palet ve boyut aynı kalır.
Yazı tipi: varliklar/font/Electrolize.ttf (OFL), özgün köşeli yazıya çok benzer.
Eksik harfler (İ, Ş, Ğ) I, S, G üzerine işaret eklenerek çizilir.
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import baslik_harf  # noqa: E402

ID6 = "RZZP8P"
DISK = "etc/core_us.idd"
TPL = 0x1000
# atlas no: (yazıyı çevreleyen dikdörtgen, Türkçesi)
YAZILAR = {
    1: [((218, 565, 430, 584), "ZORLUK DÜZEYİNİ SEÇİN"),
        ((218, 589, 430, 608), "AYARLAR KAYDEDİLSİN Mİ?"),
        ((896, 598, 1012, 616), "YENİDEN OYNA?"),
        ((764, 628, 980, 645), "ESKİ KAYDIN ÜSTÜNE YAZILSIN MI?"),
        ((216, 794, 408, 811), "BU KAYIT SİLİNSİN Mİ?"),
        ((216, 817, 408, 835), "MEYDAN OKUMA KABUL MÜ?"),
        ((9, 826, 194, 843), "BU KAYIT KOPYALANSIN MI?"),
        ((3, 847, 176, 862), "BAŞLIK EKRANINA DÖN")],
    2: [((92, 549, 206, 567), "ŞAMPİYON"),
        ((832, 542, 952, 560), "ŞAMPİYON"),
        ((636, 779, 730, 797), "DEVAM MI?"),
        ((229, 854, 315, 871), "ALINSIN MI?"),
        ((324, 987, 374, 1004), "TAMAM?"),
        ((372, 835, 458, 852), "VERİ KOPYALA"),
        ((372, 853, 448, 870), "KONTROLLER"),
        ((317, 874, 386, 890), "YENİ OYUN"),
        ((532, 849, 610, 864), "JACK ÖLDÜ"),
        ((530, 867, 606, 883), "DİL"),
        ((824, 845, 912, 862), "VERİ SİL"),
        ((824, 863, 912, 880), "VİDEO"),
        ((930, 855, 1008, 870), "SES"),
        ((80, 835, 174, 851), "ÇOK OYUNCULU")],
}
EKSIK = {"İ": ("I", "nokta"), "Ş": ("S", "cengel"), "Ğ": ("G", "yay")}


def palet_coz(b: bytes, p: int) -> list:
    n, _, pf, pp = struct.unpack_from(">HHII", b, p)
    assert pf == 2, pf
    pal = []
    for v in struct.unpack_from(f">{n}H", b, TPL + pp):
        if v & 0x8000:
            pal.append(((v >> 10 & 31) * 255 // 31, (v >> 5 & 31) * 255 // 31, (v & 31) * 255 // 31, 255))
        else:
            pal.append(((v >> 8 & 15) * 17, (v >> 4 & 15) * 17, (v & 15) * 17, (v >> 12 & 7) * 255 // 7))
    return pal


def yaz(metin: str, boy: int) -> tuple[Image.Image, int]:
    """(maske, büyük harf tepesinin maske içindeki y'si); büyük harf yüksekliği boy piksel."""
    k = 8  # büyük çizip küçült
    f = ImageFont.truetype(str(OYUN / "varliklar/font/Electrolize.ttf"), 200)
    cap = -f.getbbox("H", anchor="ls")[1]
    pay = 70
    temel = pay + cap
    m = Image.new("L", (int(f.getlength(metin)) + 200, temel + 90))
    d = ImageDraw.Draw(m)
    x = 20
    kalin = 22
    noktalar = []
    for c in metin:
        harf, isaret = EKSIK.get(c, (c, None))
        d.text((x, temel), harf, font=f, fill=255, anchor="ls", stroke_width=3, stroke_fill=255)
        gen = f.getlength(harf)
        orta = x + gen / 2
        if isaret == "nokta":
            noktalar.append(orta)
        elif isaret == "cengel":
            d.line([(orta, temel), (orta + 12, temel + 28), (orta - 22, temel + 50)], fill=255, width=kalin)
        elif isaret == "yay":
            d.arc([orta - 45, temel - cap - 85, orta + 45, temel - cap - 18], 20, 160, fill=255, width=kalin)
        x += gen + 10
    kutu = m.getbbox()
    m = m.crop((kutu[0], 0, kutu[2], m.height))
    olcek = boy / cap
    m2 = m.resize((max(1, round(m.width * olcek)), max(1, round(m.height * olcek))), Image.Resampling.LANCZOS)
    tepe = round(pay * olcek)
    for orta in noktalar:  # küçük boyda kaybolmasın diye nokta küçültmeden sonra, tam 2 piksel
        px = round((orta - kutu[0]) * olcek) - 1
        ImageDraw.Draw(m2).rectangle([px, tepe - 3, px + 1, tepe - 2], fill=255)
    return m2, tepe


def main() -> None:
    with tempfile.TemporaryDirectory() as t:
        b = (G._cikar(ID6, [f"+/files/{DISK}"], Path(t)) / DISK).read_bytes()
    assert b[TPL:TPL + 4] == bytes.fromhex("0020af30")
    _, tab = struct.unpack_from(">II", b, TPL + 4)
    cikti = bytearray(b)
    onizle = []
    # başlık etiketleri oyunun kendi harfleriyle dizilir; harfler özgün iki atlastan alınır
    ozgun = {}
    for no in YAZILAR:
        h, pl = struct.unpack_from(">II", b, TPL + tab + no * 8)
        _, _, fmt, off = struct.unpack_from(">HHII", b, TPL + h)
        ozgun[no] = G.ac(b[TPL + off:TPL + off + 1024 * 1024 // 2], 1024, 1024, fmt,
                         palet_coz(b, TPL + pl)).convert("RGBA")
    lib = baslik_harf.kutuphane(ozgun)
    for no, liste in YAZILAR.items():
        h, pl = struct.unpack_from(">II", b, TPL + tab + no * 8)
        boy, en, fmt, off = struct.unpack_from(">HHII", b, TPL + h)
        assert (en, boy, fmt) == (1024, 1024, 8)
        veri = b[TPL + off:TPL + off + en * boy // 2]
        pal = palet_coz(b, TPL + pl)
        im = G.ac(veri, en, boy, fmt, pal).convert("RGBA")
        yeni = im.copy()
        maske = Image.new("L", im.size)
        for (x0, y0, x1, y1), metin in liste:
            parca = im.crop((x0, y0, x1, y1))
            koyu = Image.new("L", parca.size)
            koyu.putdata([255 if a > 100 and r < 140 else 0 for r, _, _, a in (parca.getpixel((i, j)) for j in range(parca.height) for i in range(parca.width))])
            ic = koyu.getbbox()
            assert ic, (metin, (x0, y0, x1, y1))
            sol, ust, sag, alt = x0 + ic[0], y0 + ic[1], x0 + ic[2], y0 + ic[3]
            cap = min(alt - ust, 12)
            m, tepe = yaz(metin, cap - 1)
            en_cok = x1 - x0 - 2
            if m.width > en_cok:
                m = m.resize((en_cok, m.height), Image.Resampling.LANCZOS)
            yeni.paste((255, 255, 255, 255), (sol - 2, ust - 1, sag + 2, alt + 1))
            px = min(max((sol + sag - m.width) // 2, x0 + 1), x1 - 1 - m.width)
            py = ust + (alt - ust - (cap - 1)) // 2 - tepe
            yeni.paste((0, 0, 0, 255), (px, py), m)
            maske.paste(255, (sol - 2, ust - 1, sag + 2, alt + 1))
            maske.paste(255, (px, py), m.point(lambda v: 255 if v > 20 else 0))
        baslik_harf.ciz(ozgun, no, yeni, maske, lib)
        kod = G.kodla(yeni, veri, fmt, pal, maske)
        cikti[TPL + off:TPL + off + len(kod)] = kod
        onizle.append((im, G.ac(kod, en, boy, fmt, pal).convert("RGBA")))

    yama = OYUN / "yama/riivolution"
    hedef = yama / ID6 / "files" / DISK
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(cikti)
    xml = yama / f"{ID6}.xml"
    s = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in s else "\n"
    if f'disc="/{DISK}"' not in s:
        i = s.rindex("\n", 0, s.index("</patch>")) + 1
        ek = f'    <file disc="/{DISK}" external="{ID6}/files/{DISK}" />{nl}'
        xml.write_bytes((s[:i] + ek + s[i:]).encode())
    print(DISK, len(b), "->", len(cikti), sum(x != y for x, y in zip(b, cikti)), "bayt değişti")
    if "--onizle" in sys.argv:
        s = Image.new("RGBA", (2048, 2048), (70, 0, 90, 255))
        for n, cift in enumerate(onizle):
            for k, resim in enumerate(cift):
                s.alpha_composite(resim, (k * 1024, n * 1024))
        s.save(sys.argv[sys.argv.index("--onizle") + 1])


if __name__ == "__main__":
    main()
