#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SNHE69 (NFS: Hot Pursuit) Turkce yama uretici.

- Data/Localisation/nfs_n2wii_hal.XLC (XGSL, 8 kolon = anahtar + 7 dil) -> 7 dil kolonu Turkce
- Data/FE/Fonts/*.FNT (XGSF) + *.twi (Exient TWI, 512x512, C4 4bpp paletli GX tiled):
  fontlarda zaten olan ÇçÖöÜü'ye ek olarak Ğ ğ İ ı Ş ş glifleri son atlas sayfasina eklenir,
  FNT'ye 6 yeni kayit yazilir.
"""
from __future__ import annotations
import csv, re, struct, sys
from pathlib import Path
import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); import riivolution_xml
ID6 = "SNHE69"
K = Path.home() / "AppData/Local/Temp/opencode/wii/SNHE69/kaynak/DATA/files/Data"
YAMA = OYUN / "yama"
HEDEF = YAMA / "riivolution" / ID6 / "files/Data"

# ---------------- XLC (XGSL) ----------------
def xlc_oku():
    b = (K / "Localisation/nfs_n2wii_hal.XLC").read_bytes()
    assert b[:4] == b"XGSL"
    cols = struct.unpack_from("<I", b, 0x0c)[0]; n = struct.unpack_from("<I", b, 0x10)[0]
    npairs = cols - 1; pool = 0x20 + 8 * npairs
    p = pool; ss = []
    while p < len(b):
        q = p
        while b[q:q+2] != b"\0\0": q += 2
        ss.append(b[p:q].decode("utf-16-le")); p = q + 2
    assert len(ss) == cols * n
    return b, n, cols, [ss[i*n:(i+1)*n] for i in range(cols)]

def xlc_yaz():
    b, n, cols, kolonlar = xlc_oku()
    keys = kolonlar[0]
    rows = list(csv.DictReader((OYUN / "ceviri/strings.csv").open(encoding="utf-8-sig", newline="")))
    assert len(rows) == n and [r["KEY"] for r in rows] == keys and [r["EN"] for r in rows] == kolonlar[1]
    # Preserve every original locale's music metadata and credit records.
    protected = ("ALBUM_", "ARTIST_", "SONG_", "CREDITS_")
    def signature(s):
        return re.findall(r"%(?:[diDsSfFuxX%])", s)
    cikti = []
    for c in range(1,cols):
        column = []
        for i,r in enumerate(rows):
            if r["KEY"].startswith(protected):
                column.append(kolonlar[c][i]);continue
            tr = (r["TR"] if r["TR"].strip() else r["EN"]).replace("\u200b", "")
            if signature(tr) != signature(kolonlar[c][i]) or "\0" in tr:
                raise ValueError(f"{r['KEY']}, column {c}: formatting control mismatch")
            if r["TR"].strip() and tr.count("\n") != r["EN"].count("\n"):
                raise ValueError(f"{r['KEY']}: line count mismatch")
            column.append(tr)
        cikti.append(column)
    def enc(lst):
        out = bytearray()
        for s in lst: out += s.encode("utf-16-le") + b"\0\0"
        return bytes(out)
    keyb = enc(keys); colb = [enc(column) for column in cikti]
    hdr = bytearray(b[:0x20 + 8 * (cols - 1)])
    struct.pack_into("<I", hdr, 0x18, len(keyb))
    for i in range(cols - 1):
        struct.pack_into("<I", hdr, 0x20 + 8 * i, len(colb[i]))
    out = bytearray(hdr) + keyb + b"".join(colb)
    struct.pack_into("<I", out, 0x14, len(out))
    out = bytes(out)
    p = HEDEF / "Localisation/nfs_n2wii_hal.XLC"; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(out)
    # dogrula
    b2 = out; npairs = cols - 1; pool = 0x20 + 8 * npairs
    q = pool; ss = []
    while q < len(b2):
        r = q
        while b2[r:r+2] != b"\0\0": r += 2
        ss.append(b2[q:r].decode("utf-16-le")); q = r + 2
    assert len(ss) == cols * n and ss[:n] == keys
    for c in range(1, cols): assert ss[c*n:(c+1)*n] == cikti[c-1]
    assert struct.unpack_from("<I", b2, 0x14)[0] == len(b2)
    cev = sum(1 for r in rows if r["TR"].strip())
    print("XLC", len(out), "bayt", n, "satir", cev, "ceviri, 7 dil kolonu")
    return len(out), cev

# ---------------- TWI (C4 paletli, GX 8x8 tile) ----------------
def twi_idx(path):
    b = path.read_bytes()
    assert b[:4] == b"TWI\0"
    w, h, mips, fmt = struct.unpack_from(">4I", b, 4)
    assert fmt == 4 and w == 512 and h == 512
    pal_n = struct.unpack_from(">I", b, 0x18)[0] // 2
    dsz = struct.unpack_from(">I", b, 0x1c)[0]
    d = b[0x20 + 2 * pal_n:0x20 + 2 * pal_n + dsz]
    t = np.frombuffer(d[:w * h // 2], dtype=np.uint8).reshape(h // 8, w // 8, 8, 4)
    pix = np.stack([t >> 4, t & 15], axis=-1).reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w).copy()
    return pix, bytearray(b), w, h, 0x20 + 2 * pal_n

def twi_yaz(pix, b, w, h, data_off):
    p = pix.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(h // 8, w // 8, 8, 8)
    byte = ((p[..., 0::2] << 4) | p[..., 1::2]).astype(np.uint8).reshape(h // 8, w // 8, 8, 4)
    raw = byte.tobytes()
    b[data_off:data_off + len(raw)] = raw
    # dogrula
    t = np.frombuffer(raw, dtype=np.uint8).reshape(h // 8, w // 8, 8, 4)
    back = np.stack([t >> 4, t & 15], axis=-1).reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)
    assert np.array_equal(back, pix)
    return bytes(b)

# ---------------- glif sentezi (alfa indeks 0..7) ----------------
TH = 0
def bbox(m):
    ys = np.where((m > TH).any(axis=1))[0]; xs = np.where((m > TH).any(axis=0))[0]
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

def dot_bul(cell):
    rm = (cell > TH).any(axis=1)
    y0 = next(y for y in range(len(rm)) if rm[y])
    g = y0
    while g < len(rm) and rm[g]: g += 1
    # nokta satirlari y0..g-1; bbox'a kirp
    dot = cell[y0:g].copy()
    d = bbox(dot)
    return dot[d[1]:d[3] + 1, d[0]:d[2] + 1].copy(), y0, g - 1

def yerlestir_ust(cell, mark, ink_top, h, cx=None):
    mh, mw = mark.shape
    out = cell.copy()
    bottom = min(ink_top - 2, h - 1)
    top = bottom - mh + 1
    if top < 0:
        # dikey sikistir
        idx = np.linspace(0, mh - 1, max(1, bottom + 1)).astype(int)
        mark = mark[idx]; mh = mark.shape[0]; top = bottom - mh + 1
    H, W = out.shape
    if cx is None:
        x0, y0, x1, y1 = bbox(cell); cx = (x0 + x1) / 2.0
    xs = int(round(cx - (mw - 1) / 2.0)); xs = max(0, min(W - mw, xs))
    reg = out[top:top + mh, xs:xs + mw]
    out[top:top + mh, xs:xs + mw] = np.maximum(reg, mark)
    return out

def diaeresis(cell, dot, dot_bottom):
    x0, y0, x1, y1 = bbox(cell); H, W = cell.shape
    dh, dw = dot.shape; gap = max(2, int(round(dw * 0.55)))
    tot = 2 * dw + gap
    if tot > W:
        gap = max(1, (W - 2 * dw)); tot = 2 * dw + gap
        if tot > W: dw2 = max(1, (W - gap) // 2); dot = dot[:, :dw2]; dh, dw = dot.shape; tot = 2 * dw + gap
    cx = (x0 + x1) / 2.0
    xs = int(round(cx - (tot - 1) / 2.0)); xs = max(0, min(W - tot, xs))
    out = cell.copy()
    bottom = min(y0 - 2, dot_bottom); top = bottom - dh + 1
    if top < 0:
        top = 0; bottom = dh - 1
    for dx in (0, dw + gap):
        reg = out[top:bottom + 1, xs + dx:xs + dx + dw]
        out[top:bottom + 1, xs + dx:xs + dx + dw] = np.maximum(reg, dot)
    return out

def breve(cell):
    H, W = cell.shape; x0, y0, x1, y1 = bbox(cell); cx = (x0 + x1) / 2.0
    bh = max(2, int(round(H * 0.12))); th = max(1, int(round(bh * 0.5)))
    if th >= bh: th = max(1, bh - 1)
    bottom = y0 - 2; top = bottom - bh + 1
    if top < 0:
        bh += top; top = 0; th = max(1, min(th, bh - 1))
    wb = max(5, int(round((x1 - x0 + 1) * 0.62)))
    if wb > W - 2: wb = W - 2
    out = cell.copy(); xs = max(0, min(W - wb, int(round(cx - (wb - 1) / 2.0))))
    for i in range(wb):
        t = (i - (wb - 1) / 2.0) / max(0.5, (wb - 1) / 2.0)
        yy = top + int(round(t * t * (bh - th)))
        out[yy:yy + th, xs + i] = 7
    return out

def cedilla(cell):
    H, W = cell.shape; x0, y0, x1, y1 = bbox(cell); cx = (x0 + x1) / 2.0
    ch = max(2, int(round(H * 0.14))); barw = max(2, int(round(H * 0.05)))
    start = y1 + 2
    if start + ch > H: start = max(y1 + 1, H - ch)
    if start + ch > H: ch = H - start
    if ch < 1: return cell.copy()
    out = cell.copy(); xs = int(round(cx - (barw - 1) / 2.0)); xs = max(1, min(W - barw - 1, xs))
    for r in range(ch):
        if r == ch - 1: out[start + r, xs - 1:xs - 1 + barw] = 7
        else: out[start + r, xs:xs + barw] = 7
    return out

def dot_ekle(Icell, dot):
    x0, y0, x1, y1 = bbox(Icell); H, W = Icell.shape; dh, dw = dot.shape
    out = Icell.copy(); cx = (x0 + x1) / 2.0
    # I cap-height ust bosluk
    avail = y0 - 1
    if dh > avail:
        idx = np.linspace(0, dh - 1, max(1, avail)).astype(int); dot2 = dot[idx]; dh, dw = dot2.shape
    else:
        dot2 = dot
    top = max(0, y0 - 1 - dh); xs = int(round(cx - (dw - 1) / 2.0)); xs = max(0, min(W - dw, xs))
    reg = out[top:top + dh, xs:xs + dw]
    out[top:top + dh, xs:xs + dw] = np.maximum(reg, dot2)
    return out

def dotless_i(icell, g):
    out = icell.copy(); rm = (out > TH).any(axis=1)
    y = g
    while y < len(rm) and not rm[y]: y += 1
    out[:y] = 0
    return out

FONTLAR = ["KarnivoreBlack", "ProLamina", "YanoneKaffeesatz-Small"]
HEDEF_KOD = [0x011E, 0x011F, 0x0130, 0x0131, 0x015E, 0x015F]  # Ğ ğ İ ı Ş ş
KAYNAK = {0x011E: "G", 0x011F: "g", 0x0130: "I", 0x0131: "i", 0x015E: "S", 0x015F: "s"}

def _font_reference(ad):
    fnt_b = (K / f"FE/Fonts/{ad}.FNT").read_bytes()
    n = struct.unpack_from("<I", fnt_b, 8)[0]; pages = struct.unpack_from("<I", fnt_b, 0x0c)[0]
    recs = [list(struct.unpack_from("<6H", fnt_b, 0x10 + 12 * i)) for i in range(n)]
    by = {r[1]: r for r in recs}
    assert all(c not in by for c in HEDEF_KOD) and all(ord(c) in by for c in "gGiIsS")
    p0, b0, w0, h0, off0 = twi_idx(K / f"FE/Fonts/{ad}_00.twi")
    lp = pages - 1
    if lp == 0: plp, blp, wlp, hlp, offlp = p0, b0, w0, h0, off0
    else: plp, blp, wlp, hlp, offlp = twi_idx(K / f"FE/Fonts/{ad}_{lp:02d}.twi")

    def cell_of(ch):
        pg, code, x, y, w, h = by[ord(ch)]
        assert pg == 0
        return p0[y:y + h, x:x + w].copy()
    cells = {ch: cell_of(ch) for ch in "gGiIsS"}
    i_cell = cells["i"]; I_cell = cells["I"]
    dot, dy0, dy1 = dot_bul(i_cell)
    dot_bottom = dy1
    yeni = {
        0x011E: breve(cells["G"]),
        0x011F: breve(cells["g"]),
        0x0130: dot_ekle(I_cell, dot),
        0x0131: dotless_i(i_cell, dy1 + 1),
        0x015E: cedilla(cells["S"]),
        0x015F: cedilla(cells["s"]),
    }
    # son sayfada bos alana yerlestir
    ymax = max(r[3] + r[5] for r in recs if r[0] == lp)
    x = 2; y = ymax + 6; shelf = 0
    yeni_rec = []
    for code in HEDEF_KOD:
        m = yeni[code]; hh, ww = m.shape
        if x + ww > wlp - 1:
            x = 2; y += shelf + 4; shelf = 0
        if y + hh > hlp: raise RuntimeError(f"{ad}: atlas bosluk yok {code}")
        # mevcut kayitlarla cakisma kontrolu (ayni sayfada)
        for r in recs:
            if r[0] == lp and not (x + ww <= r[2] or r[2] + r[4] <= x or y + hh <= r[3] or r[3] + r[5] <= y):
                raise RuntimeError(f"{ad}: cakisma {code}")
        plp[y:y + hh, x:x + ww] = m
        yeni_rec.append([lp, code, x, y, ww, hh])
        x += ww + 5
        shelf = max(shelf, hh)
    # FNT
    yeni_fnt = bytearray(fnt_b[:8]) + struct.pack("<I", n + len(yeni_rec)) + bytearray(fnt_b[0x0c:0x10])
    for r in recs + yeni_rec: yeni_fnt += struct.pack("<6H", *r)
    # TWI (son sayfa)
    yeni_twi = twi_yaz(plp, blp, wlp, hlp, offlp)
    return bytes(yeni_fnt), {f"{ad}_{lp:02d}.twi": yeni_twi}, yeni_rec

def font_isle(ad):
    from font_work import apply
    return apply(ad)

def main():
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument("--text-only",action="store_true",help="Yalnız XLC; font ve XML korunur")
    args=ap.parse_args()
    HEDEF.mkdir(parents=True, exist_ok=True)
    xlc_yaz()
    if args.text_only:return
    for ad in FONTLAR:
        fnt, twiler, recs = font_isle(ad)
        (HEDEF / "FE/Fonts").mkdir(parents=True, exist_ok=True)
        (HEDEF / f"FE/Fonts/{ad}.FNT").write_bytes(fnt)
        for fn, tb in twiler.items(): (HEDEF / "FE/Fonts" / fn).write_bytes(tb)
        print(ad, "FNT", len(fnt), "+", len(recs), "kayit", [(hex(r[1]), r[0], r[2], r[3]) for r in recs])
    # Gömülü font parçaları ID klasörünün dışında tutulur; eski <memory> satırları önce kaldırılır.
    eski = YAMA / "riivolution" / f"{ID6}.xml"
    if eski.exists():
        eski.write_text("".join(l for l in eski.read_text(encoding="utf-8").splitlines(True) if "<memory" not in l),
                        encoding="utf-8", newline="\n")
    xml = riivolution_xml.uret(ID6, YAMA, "Need for Speed: Hot Pursuit Türkçe Yama",
                               "XLC metin cevirisi + TWI/XGSF fontlara Turkce glifler")
    import dol_font
    parcalar = dol_font.dol_font_yamalari(K.parents[1] / "sys/main.dol", HEDEF / "FE/Fonts/ProLamina.FNT",
                                          HEDEF / "FE/Fonts/ProLamina_02.twi", YAMA / "riivolution" / f"{ID6}_font")
    dol_font.xml_ekle(Path(xml), parcalar, f"{ID6}_font")
    print("gömülü font", [(hex(a), len(v)) for a, _, v, _ in parcalar])
    nd = sum(1 for p in (YAMA / "riivolution" / ID6).rglob("*") if p.is_file())
    print("XML", xml, "dosya", nd)

if __name__ == "__main__":
    main()
