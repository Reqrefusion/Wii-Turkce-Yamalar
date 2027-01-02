"""Wii MotionPlus tanıtım videosu oynatıcısını (sys/mpls_movie) Türkçeleştirir.

İngilizce metin player.dol içindeki BMG bloğundadır; çeviri İngilizce cümle eşleşmesiyle
Virtua Tennis 4 çevirisinden alınır. Fontlar (en/us) Türkçe harflerle tamamlanır.

Kaynak: diskten yalnız sys/mpls_movie/player.dol ve font/ çıkarılır.

    python araclar/mpls.py <ID6> <mpls_movie kaynak klasörü>
"""
from __future__ import annotations

import csv
import re
import struct
import sys
from pathlib import Path

from PIL import Image

import aksan_onar
import brfnt_tr as BT
import font_arama_dogrula as F

REPO = Path(__file__).resolve().parents[1]
CEVIRI = REPO / "Virtua Tennis 4 [SV4E8P]" / "ceviri" / "motionplus.csv"
EK = Path(__file__).with_name("mpls_ek.csv")
TR = "çÇğĞıİöÖşŞüÜ"
BELIRTEC = re.compile(r"\[\[([0-9A-F]+)\]\]")


def bolumler(b):
    size, n = struct.unpack_from(">II", b, 8)
    q, out = 32, {}
    for _ in range(n):
        tag, sz = struct.unpack_from(">4sI", b, q)
        out[tag] = (q + 8, q + sz)
        q += sz
    return out


def mesajlar(b):
    s = bolumler(b)
    inf, dat = b[s[b"INF1"][0]:s[b"INF1"][1]], b[s[b"DAT1"][0]:s[b"DAT1"][1]]
    adet, adim = struct.unpack_from(">HH", inf)
    out = []
    for i in range(adet):
        p = struct.unpack_from(">I", inf, 8 + i * adim)[0]
        if not p:
            out.append(None)
            continue
        v = []
        while True:
            kod = struct.unpack_from(">H", dat, p)[0]
            if not kod:
                break
            if kod == 0x1A:
                n = dat[p + 2]
                v.append("[[" + dat[p:p + n].hex().upper() + "]]")
                p += n
            else:
                v.append(chr(kod))
                p += 2
        out.append("".join(v))
    return out


def kodla(t):
    a = bytearray()
    for i, v in enumerate(BELIRTEC.split(t)):
        a += bytes.fromhex(v) if i % 2 else v.encode("utf-16-be")
    return bytes(a) + b"\0\0"


def yalin(t: str) -> str:
    """Sürümler arasındaki büyük/küçük harf ve satır kırma farklarını yok sayar."""
    return " ".join(t.split()).casefold()


def dol_cevir(d: bytes):
    """(yeni dol, çevrilen, İngilizce kalanlar, kullanılan harfler)"""
    sozluk = {yalin(r["EN"]): r["TR"] for yol in (EK, CEVIRI)
              for r in csv.DictReader(yol.open(encoding="utf-8-sig", newline="")) if r["EN"]}
    adaylar = []
    for m in re.finditer(b"MESGbmg1", d):
        boy = struct.unpack_from(">I", d, m.start() + 8)[0]
        blok = d[m.start():m.start() + boy]
        ms = mesajlar(blok)
        adaylar.append((sum(yalin(x) in sozluk for x in ms if x), m.start(), blok, ms))
    puan, yer, blok, ms = max(adaylar)
    assert puan > 0, f"İngilizce blok bulunamadı ({puan})"
    s = bolumler(blok)
    inf, (dat, son) = s[b"INF1"][0], s[b"DAT1"]
    adim = struct.unpack_from(">H", blok, inf + 2)[0]
    out, havuz, yerler = bytearray(blok), bytearray(b"\0\0"), {}
    cevrilen, kalan, harfler = 0, [], set()
    for i, en in enumerate(ms):
        if en is None:
            continue
        tr = sozluk.get(yalin(en), en)
        if yalin(en) in sozluk:
            cevrilen += 1
        elif en.strip():
            kalan.append(en)
        harfler |= set(BELIRTEC.sub("", tr)) - {"\n", "\r"}
        if tr not in yerler:
            yerler[tr] = len(havuz)
            havuz += kodla(tr)
        struct.pack_into(">I", out, inf + 8 + i * adim, yerler[tr])
    assert len(havuz) <= son - dat, f"metin havuzu taşıyor: {len(havuz)} > {son - dat}"
    out[dat:son] = bytes(havuz) + bytes(son - dat - len(havuz))
    return d[:yer] + bytes(out) + d[yer + len(blok):], cevrilen, kalan, harfler


def font_cevir(eski: bytes, donorlar: list, harfler: set) -> bytes:
    asil = BT.Font(eski)
    f = BT.Font(eski)
    gereken = set("CcGgIiOoSsUu") | (harfler - set(TR))
    eksik = sorted(c for c in gereken if ord(c) not in f.cmap)
    if eksik:
        f, bas = BT._extend_cells(f, len(eksik))
        ciftler = {}
        for j, c in enumerate(eksik):
            uygun = [r for r in donorlar if ord(c) in r.cmap]
            if not uygun and c == "’":
                c2, uygun = "'", [r for r in donorlar if ord("'") in r.cmap]
            else:
                c2 = c
            assert uygun, f"hiçbir fontta yok: {c!r}"
            d = next((r for r in uygun if (r.cw, r.ch, r.baseline) == (f.cw, f.ch, f.baseline)), uygun[0])
            dg, gid = d.cmap[ord(c2)], bas + j
            planlar, olcu = BT.glyph_planes(d, dg), d.metrik(dg)
            if (d.cw, d.ch) != (f.cw, f.ch):
                yeni = []
                for p in planlar:
                    im = Image.new("L", (d.cw, d.ch))
                    im.putdata([v * 17 for satir in p for v in satir])
                    im = im.resize((f.cw, f.ch), Image.Resampling.LANCZOS)
                    yeni.append([[round(im.getpixel((x, y)) / 17) for x in range(f.cw)] for y in range(f.ch)])
                planlar, olcu = yeni, tuple(round(v * f.cw / d.cw) for v in olcu)
            BT.write_planes(f, gid, planlar)
            f.metrik_yaz(gid, olcu)
            ciftler[ord(c)] = gid
        BT.cmap_ekle(f, ciftler, {chr(k) for k in asil.cmap})
        f.f[f.ptr:f.ptr + len(f.tex)] = f.tex
        f = BT.Font(bytes(f.f))
    out, _ = BT.font_isle(bytes(f.f), {chr(k) for k in f.cmap})
    if F.golgede(out):
        out = F.onar(out)
    out = F.cizgi_onar(out)
    out, _ = aksan_onar.font_onar(out)
    z = list(F.bloklar(out))
    yok = [c for c in (set(TR) | harfler) if F.bul(out, z, ord(c)) is None]
    assert not yok, f"fontta bulunamayan: {yok}"
    return out


def main() -> None:
    gid, kaynak = sys.argv[1], Path(sys.argv[2])
    oyun = next(d for d in REPO.iterdir() if d.name.endswith(f"[{gid}]"))
    hedef = oyun / "yama" / "riivolution" / gid / "files" / "sys" / "mpls_movie"
    dol, cevrilen, kalan, harfler = dol_cevir((kaynak / "player.dol").read_bytes())
    ciktilar = {"player.dol": dol}
    donorlar = [BT.Font(p.read_bytes()) for p in sorted(kaynak.glob("font/*/*.brfnt")) if p.parent.name != "jp"]
    for p in sorted(kaynak.glob("font/*/*.brfnt")):
        if p.parent.name in ("en", "us"):
            ciktilar[p.relative_to(kaynak).as_posix()] = font_cevir(p.read_bytes(), donorlar, harfler)
    for ad, veri in ciktilar.items():
        (hedef / ad).parent.mkdir(parents=True, exist_ok=True)
        (hedef / ad).write_bytes(veri)
    xml = oyun / "yama" / "riivolution" / f"{gid}.xml"
    b = xml.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in b else "\n"
    ek = [f'    <file disc="/sys/mpls_movie/{ad}" external="{gid}/files/sys/mpls_movie/{ad}" />'
          for ad in ciktilar if f'disc="/sys/mpls_movie/{ad}"' not in b]
    if ek:
        i = b.index("</patch>", b.index("<patch id="))
        i = b.rfind(nl, 0, i) + len(nl)
        xml.write_bytes((b[:i] + nl.join(ek) + nl + b[i:]).encode("utf-8"))
    print(gid, "çevrilen:", cevrilen, "İngilizce kalan:", len(kalan), [k[:40] for k in kalan[:8]],
          "dosya:", len(ciktilar))


if __name__ == "__main__":
    main()
