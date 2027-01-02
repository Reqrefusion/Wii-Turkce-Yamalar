"""ı noktalı ya da İ noktasız çizilen fontları bulur ve onarır.

    python araclar/nokta_onar.py            # yamadaki tüm fontları denetler
    python araclar/nokta_onar.py --yaz      # bilinen iki oyunu onarıp yeniden denetler

Bilinen kusurlar: Wii Sports Resort küçük fontu (ı = i, İ = I) ve Smash Bros. Brawl
font_hira (İ'nin noktası gövdeye yapışık). Dosya boyları değişmez.
"""
from __future__ import annotations

import collections
import sys
from pathlib import Path

ARAC = Path(__file__).resolve().parent
sys.path.insert(0, str(ARAC))
import brfnt_tr as BT  # noqa: E402
import font_arama_dogrula as F  # noqa: E402
import strap_ortak as SO  # noqa: E402

REPO = ARAC.parent


def parcalar(f, c):
    """Harfin dolgu mürekkebinde boş satırla ayrılan dikey parça sayısı."""
    d = BT.glyph_planes(f, f.cmap[ord(c)])
    satir = [any(a > 11 and b > 11 for a, b in zip(d[0][y], d[-1][y])) for y in range(f.ch)]
    return sum(1 for y, v in enumerate(satir) if v and (not y or not satir[y - 1]))


def kusur(veri: bytes) -> str:
    f = BT.Font(veri)
    f.cmap = F.birlesik(veri)
    k = ""
    if all(ord(c) in f.cmap for c in "iı") and f.cmap[ord("ı")] != f.cmap[ord("i")]:
        if parcalar(f, "i") >= 2 and parcalar(f, "ı") >= 2:
            k += "ı"
    if all(ord(c) in f.cmap for c in "Iİ") and f.cmap[ord("I")] != f.cmap[ord("İ")]:
        if parcalar(f, "I") == 1 and parcalar(f, "İ") < 2:
            k += "İ"
    return k


def denetle() -> int:
    say = collections.defaultdict(list)
    for gid, _, p in F.yama_dosyalari():
        b = p.read_bytes()
        if not F.icinde_font_olabilir(b):
            continue
        for font in F.fontlar(b):
            try:
                k = kusur(font)
            except (ValueError, TypeError, IndexError, KeyError):
                continue
            if k:
                say[gid].append((p.name, k))
    for gid, v in say.items():
        print(gid, sorted(set(v)))
    print("noktası kusurlu font:", sum(map(len, say.values())))
    return len(say)


def _yaz(font: bytes, ciz) -> bytes:
    f = BT.Font(font)
    f.cmap = F.birlesik(font)
    for c, plan in ciz(f).items():
        BT.write_planes(f, f.cmap[ord(c)], plan)
    f.f[f.ptr:f.ptr + len(f.tex)] = f.tex
    return bytes(f.f[:len(font)])


def _wsr(f):
    """Yarı tonlu dış çizgili font: i = nokta + gövde; ı'nın üst ucu alt ucun aynasıdır."""
    i = BT.glyph_planes(f, f.cmap[ord("i")])[0]
    buyuk = BT.glyph_planes(f, f.cmap[ord("I")])[0]
    bos = [0] * f.cw
    dolu = [y for y in range(f.ch) if any(i[y])]
    assert (dolu[0], dolu[-1]) == (5, 26), (dolu[0], dolu[-1])
    kucuk = [bos[:] for _ in range(f.ch)]
    for y in range(12, 27):
        kucuk[y] = i[y][:]
    kucuk[9], kucuk[10], kucuk[11] = i[26][:], i[25][:], i[24][:]
    noktali = [bos[:] for _ in range(f.ch)]
    for y, kaynak in zip(range(1, 8), (5, 6, 7, 8, 9, 25, 26)):
        noktali[y] = i[kaynak][:]
    govde = [buyuk[5], buyuk[6], buyuk[7]] + [buyuk[y] for y in range(11, 27)]
    for y, satir in zip(range(27 - len(govde), 27), govde):
        noktali[y] = [max(a, b) for a, b in zip(noktali[y], satir)]
    return {"ı": [kucuk], "İ": [noktali]}


def _smash(f):
    """Nokta i'den alınıp en üste konur; I gövdesi üstten kısaltılır."""
    cikti = []
    for pi, pb in zip(BT.glyph_planes(f, f.cmap[ord("i")]), BT.glyph_planes(f, f.cmap[ord("I")])):
        dolu = [any(v > 7 for v in r) for r in pi]
        ust = dolu.index(True)
        bosluk = dolu.index(False, ust)
        govde = dolu.index(True, bosluk)
        alt = max(y for y in range(f.ch) if any(v > 7 for v in pb[y]))
        assert bosluk - ust >= 2 and govde - bosluk >= 2, (ust, bosluk, govde)
        plan = [[0] * f.cw for _ in range(f.ch)]
        for n in range(bosluk - ust):
            plan[n] = pi[ust + n][:]
        for y in range(govde - ust, alt + 1):
            plan[y] = pb[y][:]
        cikti.append(plan)
    return {"İ": cikti}


def _onar_wsr() -> None:
    for p in sorted(REPO.glob("WSP2*/yama/riivolution/RZTP01/files/*/Font/font.carc")):
        duz, paketle = SO.coz(p.read_bytes())
        i, boy = next(iter(F.konumlar(duz)))
        if not kusur(duz[i:i + boy]):
            continue
        yeni = _yaz(duz[i:i + boy], _wsr)
        assert len(yeni) == boy
        p.write_bytes(paketle(duz[:i] + yeni + duz[i + boy:]))


def _onar_smash() -> None:
    sys.path.insert(0, str(REPO / "Super Smash Bros. Brawl [RSBP01]" / "araclar"))
    import native_arc as N

    kok = REPO / "Super Smash Bros. Brawl [RSBP01]/yama/riivolution/RSBP01/files/system"
    p = kok / "font/font_hira.brfnt"
    ham = p.read_bytes()
    duz = N.dec(ham) if ham[:1] == b"\x10" else ham
    if not kusur(duz):
        return
    yeni = _yaz(duz, _smash)
    p.write_bytes(N.enc10(yeni) if ham[:1] == b"\x10" else yeni)
    pac = kok / "common2.pac"
    ac = N.dec(pac.read_bytes())
    degisen = {}
    for yol, v in N.leaves(ac):
        if (N.dec(v) if v[:1] == b"\x10" else v) == duz:
            degisen[yol] = N.enc10(yeni) if v[:1] == b"\x10" else yeni
    assert len(degisen) == 1, "common2.pac içinde aynı font bulunamadı"
    yeni_pac = N.repack(ac, degisen)
    N.prove(ac, yeni_pac, degisen)
    pac.write_bytes(N.enc10(yeni_pac))


ONARIM = {"RZTP01": _onar_wsr, "RSBP01": _onar_smash}


def oyun(gid: str) -> None:
    """Üretici betikler yamayı yazdıktan sonra çağırır."""
    if gid in ONARIM:
        ONARIM[gid]()


def main() -> int:
    if "--yaz" in sys.argv:
        for gid in ONARIM:
            oyun(gid)
    return 1 if denetle() else 0


if __name__ == "__main__":
    raise SystemExit(main())
