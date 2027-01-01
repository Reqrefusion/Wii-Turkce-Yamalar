#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S7DP52 (Angry Birds Star Wars) Turkce yama uretici.

- ceviri/text_game.csv, ceviri/text_embedded.csv -> XGSL .xlc (9 kolon: anahtar + 8 dil)
- font_*.fnt (XGSF) + font_*_NN.xgt (XGST, 16-bit big-endian gri, 4x4 swirl) -> 6 Turkce glif
- yama/riivolution/S7DP52.xml
"""
from __future__ import annotations
import csv, math, re, struct, sys
from pathlib import Path
import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); import riivolution_xml
ID6 = "S7DP52"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\S7DP52\kaynak\files\Data\localization")
YAMA = OYUN / "yama"
HEDEF = YAMA / "riivolution" / ID6 / "files/Data/localization"
XGT_DOSYA = ["font_small_00.xgt", "font_medium_00.xgt", "font_large_00.xgt",
             "font_headline_00.xgt", "font_headline_01.xgt", "font_credits_00.xgt"]
FNT_DOSYA = ["font_small.fnt", "font_medium.fnt", "font_large.fnt", "font_headline.fnt", "font_credits.fnt"]
TR_KOD = {"ğ": 0x11F, "Ğ": 0x11E, "ı": 0x131, "İ": 0x130, "ş": 0x15F, "Ş": 0x15E}
KAYNAK = {"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"}
TH = 512

# ---------------- XGSL ----------------
def xgsl_oku(b: bytes):
    assert b[:4] == b"XGSL", "XGSL degil"
    assert struct.unpack_from("<I", b, 0x0c)[0] == 9
    n = struct.unpack_from("<I", b, 0x10)[0]
    p = 0x60; ss = []
    while p < len(b):
        q = p
        while b[q:q+2] != b"\0\0": q += 2
        ss.append(b[p:q].decode("utf-16-le")); p = q + 2
    assert len(ss) == 9 * n, (len(ss), n)
    return n, ss[:n], [ss[c*n:(c+1)*n] for c in range(1, 9)]

def xgsl_yaz(b: bytes, keys, diller):
    """keys: n adet anahtar; diller: 8 adet n'lik dize listesi."""
    n = len(keys)
    hdr = bytearray(b[:0x60])
    def enc(lst):
        out = bytearray()
        for s in lst: out += s.encode("utf-16-le") + b"\0\0"
        return bytes(out)
    blobs = [enc(keys)] + [enc(d) for d in diller]
    struct.pack_into("<I", hdr, 0x18, len(blobs[0]))
    for i in range(8):
        struct.pack_into("<I", hdr, 0x20 + 8*i, len(blobs[i+1]))
    out = bytes(hdr) + b"".join(blobs)
    out = bytearray(out)
    struct.pack_into("<I", out, 0x14, len(out))
    return bytes(out), [len(x) for x in blobs]

def xlc_uret(fn_csv, fn_xlc):
    rows = list(csv.DictReader((OYUN / "ceviri" / fn_csv).open(encoding="utf-8-sig", newline="")))
    assert len(rows) == 505 if fn_csv == "text_game.csv" else len(rows) == 30
    b = (K / fn_xlc).read_bytes()
    n, keys, diller = xgsl_oku(b)
    assert [r["KEY"] for r in rows] == keys, "CSV anahtarlari kaynakla uyusmuyor"
    # Ingilizce kolon CSV'deki EN ile ayni olmali (kaynak dogrulama)
    en_kaynak = diller[0]
    assert [r["EN"] for r in rows] == en_kaynak, "CSV EN kaynakla uyusmuyor"
    signature = re.compile(r"\{[^{}]+\}|%[0-9]*[a-zA-Z]|<[^<>]+>|\[[^\]]+\]")
    for r in rows:
        if r["TR"].strip() and signature.findall(r["EN"]) != signature.findall(r["TR"]):
            raise ValueError(f"Control token mismatch: {r['KEY']}")
    # Preserve each original language's untouched credit/placeholder/debug data.
    cikti = [[r["TR"] if r["TR"].strip() and not r["KEY"].startswith("TEXT_CREDITS")
             and r["KEY"] != "REQUIRED_GLYPHS" else source[i] for i,r in enumerate(rows)]
             for source in diller]
    out, boylar = xgsl_yaz(b, keys, cikti)
    HEDEF.mkdir(parents=True, exist_ok=True)
    (HEDEF / fn_xlc).write_bytes(out)
    # dogrula
    n2, keys2, dil2 = xgsl_oku(out)
    assert n2 == n and keys2 == keys
    for c in range(8): assert dil2[c] == cikti[c], (fn_xlc, c)
    cev = sum(1 for r in rows if r["TR"].strip())
    print(f"{fn_xlc}: {len(out)} bayt, {n} satir, {cev} ceviri, 8 dil kolonu")
    return len(out), n, cev

# ---------------- XGSF / XGST ----------------
def fnt_oku(b):
    magic, v, n, pages, _ = struct.unpack_from("<4sIIII", b, 0)
    assert magic == b"XGSF"
    recs = [struct.unpack_from("<6H", b, 0x14 + 12*i) for i in range(n)]
    return v, n, pages, recs

def fnt_yaz(b, recs):
    v, n, pages, _ = fnt_oku(b)
    recs = sorted(recs, key=lambda r: r[1])
    out = bytearray(b[:0x14])
    struct.pack_into("<I", out, 0x08, len(recs))
    for r in recs: out += struct.pack("<6H", *r)
    # Preserve native trailing button/icon metadata after the XGSF glyph table.
    out += b[0x14 + 12*n:]
    return bytes(out)

def xgt_oku(b):
    assert b[:4] == b"XGST"
    w, h = struct.unpack_from("<HH", b, 0x10)
    assert len(b) == 0x20 + w*h*2, (len(b), w, h)
    a = np.frombuffer(b[0x20:], dtype=">u2").reshape(h//4, w//4, 4, 4).transpose(0, 2, 1, 3).reshape(h, w).copy()
    return a, b[:0x20]

def xgt_yaz(a, hdr):
    h, w = a.shape
    sw = a.reshape(h//4, 4, w//4, 4).transpose(0, 2, 1, 3).reshape(-1).astype(">u2").tobytes()
    return hdr + sw

def bbox(m):
    ys = np.where((m > TH).any(axis=1))[0]; xs = np.where((m > TH).any(axis=0))[0]
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

def dot_ayir(m):
    rm = m.max(axis=1).astype(int)
    r0 = next(y for y in range(len(rm)) if rm[y] > TH)
    peak = r0 + int(np.argmax(rm[r0:]))
    y = peak + 1; mn = peak + 1
    while y < len(rm):
        if rm[y] > TH * 4 and rm[y] >= 0.75 * rm[mn]: break
        if rm[y] < rm[mn]: mn = y
        y += 1
    dot = m[r0:mn].copy(); out = np.zeros_like(m); out[mn:] = m[mn:]
    return dot, out

def breve_ekle(m, alt=False):
    out = m.copy(); H, W = out.shape
    x0, y0, x1, y1 = bbox(out)
    cx = (x0 + x1) / 2.0; bw = x1 - x0 + 1
    wb = max(5, int(round(bw * 0.62)))
    if wb > W - 2: wb = W - 2
    bh = max(3, int(round(H * 0.16)))
    yb_bottom = y0 - 2 if alt else y0 - 1
    if not alt: bh = min(bh, yb_bottom + 1)
    yb_top = yb_bottom - bh + 1
    if yb_top < 0:
        bh += yb_top; yb_top = 0
    xs = max(0, min(W - wb, int(round(cx - (wb - 1) / 2.0))))
    for i in range(wb):
        t = (i - (wb - 1) / 2.0) / max(0.5, (wb - 1) / 2.0)
        yy = yb_top + int(round((1 - t*t) * (bh - 1)))
        for k in range(2):
            y = yy + k
            if 0 <= y < H: out[y, xs + i] = 65535
    return out

def dot_ekle(m, dot):
    out = m.copy(); H, W = out.shape
    ys = np.where((dot > TH).any(axis=1))[0]; xs = np.where((dot > TH).any(axis=0))[0]
    dot = dot[ys.min():ys.max()+1, xs.min():xs.max()+1]
    dh, dw = dot.shape
    x0, y0, x1, y1 = bbox(out)
    px = max(0, min(W - dw, int(round((x0 + x1) / 2.0 - (dw - 1) / 2.0))))
    py = max(0, y0 - 1 - dh)
    for yy in range(dh):
        for xx in range(dw):
            Y, X = py + yy, px + xx
            if 0 <= Y < H and 0 <= X < W: out[Y, X] = max(out[Y, X], dot[yy, xx])
    return out

def cedilla_ekle(m):
    out = m.copy(); H, W = out.shape
    x0, y0, x1, y1 = bbox(out)
    cx = int(round((x0 + x1) / 2.0)) + 1
    ch = min(H - 1 - y1, max(3, int(round(H * 0.19))))
    if ch < 2: return out
    xs = max(0, min(W - 3, cx - 1))
    for r in range(ch):
        if r == ch - 1:
            out[y1 + 1 + r, xs] = 65535; out[y1 + 1 + r, xs + 1] = 65535
        else:
            out[y1 + 1 + r, xs + 1] = 65535; out[y1 + 1 + r, xs + 2] = 65535
    return out

def _font_payloads_reference(fn):
    b = (K / (fn + ".fnt")).read_bytes()
    v, n, pages, recs = fnt_oku(b)
    assert n == 182 and all(TR_KOD[c] not in {r[1] for r in recs} for c in TR_KOD)
    by = {r[1]: r for r in recs}
    h = recs[0][5]
    # sayfalari yukle
    atl = {}
    for pg in sorted(set(r[0] for r in recs) | {0}):
        name = f"{fn}_{pg:02d}.xgt"
        if (K / name).exists():
            atl[pg] = list(xgt_oku((K / name).read_bytes()))
    def cell(c):
        pg, code, x, y, w, hh = by[ord(c)]
        return atl[pg][0][y:y+hh, x:x+w].copy(), pg
    (gi, pgi), (gI, _), (gg, _), (gG, _), (gs, _), (gS, _) = [cell(c) for c in "iIgGsS"]
    dot, i_stem = dot_ayir(gi)
    ham = {"ğ": breve_ekle(gg, True), "Ğ": breve_ekle(gG, False), "ı": i_stem,
           "İ": dot_ekle(gI, dot), "ş": cedilla_ekle(gs), "Ş": cedilla_ekle(gS)}
    occ = {}
    for pg in atl:
        occ[pg] = np.zeros(atl[pg][0].shape, dtype=bool)
        for r in recs:
            if r[0] == pg:
                occ[pg][max(0, r[3]-1):r[3]+r[5]+1, max(0, r[2]-1):r[2]+r[4]+1] = True
    yeni = []
    for ch in ["ğ", "Ğ", "ı", "İ", "ş", "Ş"]:
        m = ham[ch]; hh, w = m.shape; yer = None
        for pg in sorted(atl):
            occp = occ[pg]; AH, AW = occp.shape
            for y in range(1, AH - hh + 1):
                cols = ~occp[y:y+hh, :].any(axis=0); run = 0
                for x in range(AW):
                    run = run + 1 if cols[x] else 0
                    if run >= w + 2:
                        xs = x - w
                        if xs >= 1 and xs + w < AW:
                            yer = (pg, xs, y); break
                if yer: break
            if yer: break
        if not yer: raise RuntimeError(f"{fn}: {ch} icin atlas bosluğu yok")
        pg, x, y = yer
        atl[pg][0][y:y+hh, x:x+w] = m
        occ[pg][max(0, y-1):y+hh+1, max(0, x-1):x+w+1] = True
        yeni.append((pg, TR_KOD[ch], x, y, w, hh))
    out = {fn + ".fnt": fnt_yaz(b, recs + yeni)}
    for pg, (a, hdr) in atl.items():
        out[f"{fn}_{pg:02d}.xgt"] = xgt_yaz(a, hdr)
    return out, yeni


def font_isle(fn):
    from font_work import apply
    out, yeni = apply(fn)
    HEDEF.mkdir(parents=True, exist_ok=True)
    for name, data in out.items():
        p = HEDEF / name
        if not p.is_file() or p.read_bytes() != data:
            p.write_bytes(data)
    return yeni

def dogrula_font(fn, eklenen):
    rc = {r[1]: r for r in fnt_oku((HEDEF / (fn + ".fnt")).read_bytes())[3]}
    for pg, code, x, y, w, h in eklenen:
        assert rc[code] == (pg, code, x, y, w, h)
    # atlas glifte dolu mu ve cevresinde tasma yok mu?
    for pg in sorted(set(r[0] for r in rc.values())):
        p = HEDEF / f"{fn}_{pg:02d}.xgt"
        if not p.exists(): continue
        a, _ = xgt_oku(p.read_bytes())
        for pg2, code, x, y, w, h in eklenen:
            if pg2 != pg: continue
            assert (a[y:y+h, x:x+w] > TH).any(), (fn, code)
    return len(rc)

def main():
    HEDEF.mkdir(parents=True, exist_ok=True)
    xlc_uret("text_game.csv", "text_game.xlc")
    xlc_uret("text_embedded.csv", "text_embedded.xlc")
    toplam = 0
    for fn in ["font_small", "font_medium", "font_large", "font_headline", "font_credits"]:
        yeni = font_isle(fn)
        n = dogrula_font(fn, yeni)
        print(fn, "glif", n, "+", len(yeni), [(hex(c), p, x, y) for p, c, x, y, w, h in yeni])
        toplam += len(yeni)
    import eula_uret  # kullanım sözleşmesi
    (HEDEF / "eula_wii_en.txt").write_bytes(eula_uret.uret())
    xml = riivolution_xml.uret(ID6, YAMA, "Angry Birds Star Wars Türkçe Yama",
                               "XGSL metin cevirisi + XGSF/XGST Turkce glifler")
    n_dosya = sum(1 for p in (YAMA / "riivolution" / ID6).rglob("*") if p.is_file())
    print("XML", xml, "dosya", n_dosya)

if __name__ == "__main__":
    main()
