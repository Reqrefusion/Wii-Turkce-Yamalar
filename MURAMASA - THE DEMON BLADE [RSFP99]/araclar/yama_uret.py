#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RSFP99 (Muramasa: The Demon Blade) Turkce yama uretici.

- msgsheet/*.nms: FCMP (LZSS) -> NMSB dize tablosu; 4 dosya ceviriyle yeniden paketlenir
  ve 7 dil klasorune (_UK,_US,_DE,_ES,_FR,_IT,_NL) yazilir.
- other/font{,2a,2b}.ftx: FCMP -> FTEX -> TPL (1024x1024 CI4, 16 renk RGB5A3, GX 8x8 tile).
  Glyph indeksi = bayt - 0x20; Turkce icin kullanilmayan 0x80,0x81,0x82,0x83,0x86,0x87
  baytlarina karsilik gelen 6 hucreye (satir 3) Ğ ğ ı İ ş Ş glifleri cizilir.
"""
from __future__ import annotations
import csv, re, struct, sys
from pathlib import Path
import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); import riivolution_xml
ID6 = "RSFP99"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RSFP99\kaynak\DATA\files")
YAMA = OYUN / "yama"
HEDEF = YAMA / "riivolution" / ID6
LOCALELER = ["_UK", "_US", "_DE", "_ES", "_FR", "_IT", "_NL"]
NMS_DOSYA = ["scemsg.nms", "sysmsg.nms", "_itemdata.nms", "scename_US.nms"]
FONT_DOSYA = ["font.ftx", "font2a.ftx", "font2b.ftx"]
# Turkce ozel harfler -> kullanilmayan bayt kodlari (hucre indeksi = bayt - 0x20)
OZEL = {"ğ": 0x80, "Ğ": 0x81, "ı": 0x82, "İ": 0x83, "ş": 0x86, "Ş": 0x87}

# ---------------- FCMP (LZSS) ----------------
def fcmp_ac(raw: bytes) -> bytes:
    assert raw[:4] == b"FCMP"
    dsz, res = struct.unpack_from("<II", raw, 4)
    assert res == 0x12340000
    ring = bytearray(4096); r = 4096 - 18
    out = bytearray(); p = 12; flags = 0
    while len(out) < dsz:
        flags >>= 1
        if not (flags & 0x100):
            flags = raw[p] | 0xFF00; p += 1
        if flags & 1:
            c = raw[p]; p += 1
            out.append(c); ring[r] = c; r = (r + 1) & 4095
        else:
            b0 = raw[p]; b1 = raw[p + 1]; p += 2
            off = b0 | ((b1 & 0xF0) << 4); ln = (b1 & 0x0F) + 3
            for k in range(ln):
                c = ring[(off + k) & 4095]
                out.append(c); ring[r] = c; r = (r + 1) & 4095
    return bytes(out)

def fcmp_yaz(payload: bytes) -> bytes:
    """Gecerli, sadece-literal FCMP akisi (her 8 bayt icin 0xFF kontrol + baytlar)."""
    out = bytearray(b"FCMP" + struct.pack("<II", len(payload), 0x12340000))
    for i in range(0, len(payload), 8):
        blk = payload[i:i + 8]
        out.append((1 << len(blk)) - 1); out += blk
    return bytes(out)

# ---------------- NMSB ----------------
def nms_strings(d: bytes):
    assert d[:4] == b"NMSB"
    size, hdr, z1, z2, n = struct.unpack_from("<IIIII", d, 4)
    assert hdr == 0x20
    p = 0x20 + 4 * n; out = []
    for i in range(n):
        q = d.index(0, p); out.append(d[p:q]); p = q + 1
    return out

def nms_yaz(ds: list[bytes]) -> bytes:
    n = len(ds)
    out = bytearray(b"NMSB" + struct.pack("<IIIIIII", 0, 0x20, 0, 0, n, 0, 0))
    out += b"\0" * (4 * n)
    for s in ds: out += s + b"\0"
    # Native NMSB footer: pad string region to 16-byte boundary and preserve FEOC.
    out += bytes((-len(out)) % 16)
    out += bytes.fromhex("46454f43000000001000000000000000")
    struct.pack_into("<I", out, 4, len(out) - 48)
    return bytes(out)

def tr_kodla(s: str) -> bytes:
    out = bytearray()
    for ch in s:
        if ch in OZEL: out.append(OZEL[ch]); continue
        try: out += ch.encode("cp1252")
        except UnicodeEncodeError:
            # bilinen yedekler
            alt = {"\u2018": b"'", "\u2019": b"'", "\u201c": b'"', "\u201d": b'"', "\u2013": b"-", "\u2014": b"-", "\u2026": b"...", "\u00a0": b" "}
            if ch in alt: out += alt[ch]
            else: out += b"?"
    return bytes(out)

def nms_uret():
    rows = list(csv.DictReader((OYUN / "ceviri/msgsheet.csv").open(encoding="utf-8-sig", newline="")))
    src = {}; tr = {}
    for fn in NMS_DOSYA:
        d = fcmp_ac((K / ("_US/msgsheet/" + fn)).read_bytes())
        src[fn] = nms_strings(d)
    token = re.compile(r'@(?:/?[a-zA-Z#])(?:\([^)]*\)|\d+)?|%(?:\d+)?[sdf]|%%')
    for r in rows:
        key = (r["FILE"], int(r["INDEX"]))
        assert key not in tr and src[key[0]][key[1]].decode("cp1252", errors="replace").replace("\r\n", "\n") == r["EN"]
        t = r["TR"].strip()
        if t: assert token.findall(r["EN"]) == token.findall(t), key
        tr[key] = t
    assert set(tr) == {(fn,i) for fn, ss in src.items() for i in range(len(ss))}
    cikti = {}
    for fn in NMS_DOSYA:
        ss = src[fn]
        ds = []
        for i, b in enumerate(ss):
            t = tr.get((fn, i), "")
            ds.append(tr_kodla(t) if t else b)
        raw = nms_yaz(ds)
        comp = fcmp_yaz(raw)
        cikti[fn] = (comp, raw)
    return cikti, tr

# ---------------- TPL / CI4 ----------------
def tpl_ci4_oku(tpl: bytes):
    magic, nimg, th = struct.unpack_from(">III", tpl, 0)
    assert magic == 0x0020AF30 and nimg == 1 and th == 0x0C
    img_off, pal_off = struct.unpack_from(">II", tpl, th)
    n_entry, u1, pform, pal_data_off = struct.unpack_from(">HHII", tpl, pal_off)
    h, w, iform, data_off = struct.unpack_from(">HHII", tpl, img_off)
    assert iform == 8 and w == 1024 and h == 1024, (w, h, iform)
    raw = tpl[data_off:data_off + w * h // 2]
    t = np.frombuffer(raw, dtype=np.uint8).reshape(h // 8, w // 8, 8, 4)
    idx = np.stack([t & 15, t >> 4], axis=-1).reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w).copy()
    return idx, data_off, w, h

def tpl_ci4_yaz(tpl: bytearray, idx: np.ndarray, data_off: int, w: int, h: int):
    p = idx.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3).reshape(h // 8, w // 8, 8, 8)
    byte = (p[..., 0::2] | (p[..., 1::2] << 4)).astype(np.uint8).reshape(h // 8, w // 8, 8, 4)
    raw = byte.tobytes()
    # roundtrip dogrula
    t = np.frombuffer(raw, dtype=np.uint8).reshape(h // 8, w // 8, 8, 4)
    back = np.stack([t & 15, t >> 4], axis=-1).reshape(h // 8, w // 8, 8, 8).transpose(0, 2, 1, 3).reshape(h, w)
    assert np.array_equal(back, idx)
    tpl[data_off:data_off + len(raw)] = raw

def ftex_coz(raw: bytes):
    d = bytearray(fcmp_ac(raw))
    assert d[:4] == b"FTEX"
    total, hdr, cnt = struct.unpack_from("<III", d, 4)
    chunks = []; pos = hdr
    for i in range(cnt):
        rec = bytes(d[0x20 + 0x30 * i:0x20 + 0x30 * (i + 1)])
        name = rec[:0x20].split(b"\0")[0].decode("latin-1")
        size = struct.unpack_from("<I", rec, 0x24)[0]
        assert d[pos:pos + 4] == b"FTX0", (i, hex(pos), d[pos:pos + 4])
        csize, dof, z = struct.unpack_from("<III", d, pos + 4)
        assert dof == 0x40
        chunks.append({"name": name, "size": size, "pos": pos, "dof": dof, "tpl_off": pos + dof})
        pos = (pos + dof + size + 0x3F) & ~0x3F
    return d, chunks

# ---------------- glif sentezi ----------------
def hucre(idx, bayt):
    ci = bayt - 0x20; r, c = divmod(ci, 32)
    return idx[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32].copy()

def hcre_yaz(idx, bayt, cell):
    ci = bayt - 0x20; r, c = divmod(ci, 32)
    idx[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32] = cell

def bbox(cell):
    ys = np.where((cell > 0).any(axis=1))[0]; xs = np.where((cell > 0).any(axis=0))[0]
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

def dot_al(i_cell):
    rm = i_cell.max(axis=1).astype(int)
    y0 = next(y for y in range(len(rm)) if rm[y] > 0)
    # nokta: y0'dan basla, govde (tepe degeri >=10) tekrar baslayana kadar
    y = y0 + 1
    # nokta satirlari: ilk tepe sonrasi deger 10'un altina dusup tekrar yukselene kadar
    # basit: y0'dan itibaren ilk kez rm<10 olan satirdan sonra rm>=10 olan ilk satir govde basi
    seen_low = False; stem = None
    for yy in range(y0 + 1, len(rm)):
        if rm[yy] < 10: seen_low = True
        elif seen_low and rm[yy] >= 10: stem = yy; break
    if stem is None: stem = y0 + max(1, (len(rm) - y0) // 3)
    dot = i_cell[y0:stem].copy()
    # govdeye ait alt satirlari at: nokta bolgesinin alt kismi dusuk olsa da kalabilir; ink bbox'a kirp
    ys = np.where((dot > 0).any(axis=1))[0]; xs = np.where((dot > 0).any(axis=0))[0]
    return dot[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy(), y0, stem

def dot_ekle(I_cell, dot):
    H, W = I_cell.shape; x0, y0, x1, y1 = bbox(I_cell)
    out = I_cell.copy(); dh, dw = dot.shape
    avail = y0 - 1                      # en az 1 satir bosluk
    if dh > avail:
        ridx = np.linspace(0, dh - 1, max(1, avail)).astype(int); dot = dot[ridx]; dh, dw = dot.shape
    bottom = y0 - 2; top = bottom - dh + 1
    if top < 0: top = 0; bottom = dh - 1
    cx = (x0 + x1) / 2.0; xs = int(round(cx - (dw - 1) / 2.0)); xs = max(0, min(W - dw, xs))
    out[top:top + dh, xs:xs + dw] = np.maximum(out[top:top + dh, xs:xs + dw], dot)
    return out

def noktasiz(i_cell, stem):
    out = i_cell.copy(); out[:stem] = 0
    return out

def breve(cell):
    H, W = cell.shape; x0, y0, x1, y1 = bbox(cell); cx = (x0 + x1) / 2.0
    bh = 3; th = 2
    if y0 - 1 < bh: bh = max(2, y0 - 1)
    if bh < 2: return cell.copy()
    if th >= bh: th = 1
    bottom = y0 - 2; top = bottom - bh + 1
    if top < 0: top = 0; bottom = bh - 1
    wb = max(5, int(round((x1 - x0 + 1) * 0.62)))
    if wb > W - 2: wb = W - 2
    out = cell.copy(); xs = max(0, min(W - wb, int(round(cx - (wb - 1) / 2.0))))
    for i in range(wb):
        t = (i - (wb - 1) / 2.0) / max(0.5, (wb - 1) / 2.0)
        yy = top + int(round(t * t * (bh - th)))
        out[yy:yy + th, xs + i] = 15
    return out

def cedilla(cell):
    H, W = cell.shape; x0, y0, x1, y1 = bbox(cell); cx = (x0 + x1) / 2.0
    start = y1 + 1; ch = 4
    if start + ch > H: start = H - ch
    out = cell.copy(); xs = int(round(cx - 0.5)); xs = max(2, min(W - 3, xs))
    barw = 3
    for r in range(ch):
        if r == ch - 1: out[start + r, xs - 2:xs - 2 + barw] = 15
        else: out[start + r, xs:xs + barw] = 15
    return out

def _font_reference(ad: str):
    raw = (K / "_US/other" / ad).read_bytes()
    d, chunks = ftex_coz(raw)
    p0 = chunks[0]
    assert p0["name"] in ("font00.tpl", "font2a00.tpl", "font2b00.tpl")
    toff = p0["tpl_off"]; tsize = p0["size"]
    tpl = bytearray(d[toff:toff + tsize])
    idx, data_off, w, h = tpl_ci4_oku(bytes(tpl))
    # kaynak hucreler
    G = hucre(idx, 0x47); g = hucre(idx, 0x67); I = hucre(idx, 0x49); i = hucre(idx, 0x69)
    S = hucre(idx, 0x53); s = hucre(idx, 0x73)
    dot, dy0, stem = dot_al(i)
    yeni = {
        0x81: breve(G),       # Ğ
        0x80: breve(g),       # ğ
        0x83: dot_ekle(I, dot),  # İ
        0x82: noktasiz(i, stem), # ı
        0x87: cedilla(S),     # Ş
        0x86: cedilla(s),     # ş
    }
    for bayt, cell in yeni.items():
        hcre_yaz(idx, bayt, cell)
    tpl_ci4_yaz(tpl, idx, data_off, w, h)
    d[toff:toff + tsize] = bytes(tpl)
    out = fcmp_yaz(bytes(d))
    return out

def font_uret(ad: str):
    from font_work import apply
    return apply(ad)

def main():
    HEDEF.mkdir(parents=True, exist_ok=True)
    nms, tr = nms_uret()
    # nms dosyalarini 7 dil klasorune yaz
    toplam_nms = 0
    for loc in LOCALELER:
        for fn in NMS_DOSYA:
            p = HEDEF / "files" / loc / "msgsheet" / fn
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(nms[fn][0]); toplam_nms += 1
    # fontlar: uretilen _US dosyalarini hem _US/other hem root other'e yaz
    toplam_font = 0
    for ad in FONT_DOSYA:
        fb = font_uret(ad)
        for sub in ("_US/other", "other"):
            p = HEDEF / "files" / sub / ad
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(fb); toplam_font += 1
    # dogrulama: nms geri oku
    ok = 0
    rows = list(csv.DictReader((OYUN / "ceviri/msgsheet.csv").open(encoding="utf-8-sig", newline="")))
    beklenen = {}
    for r in rows: beklenen[(r["FILE"], int(r["INDEX"]))] = r["TR"].strip()
    for fn in NMS_DOSYA:
        d = fcmp_ac(nms[fn][0]); ss = nms_strings(d)
        src = nms_strings(fcmp_ac((K / ("_US/msgsheet/" + fn)).read_bytes()))
        assert len(ss) == len(src)
        for i, (b, o) in enumerate(zip(ss, src)):
            t = beklenen.get((fn, i), "")
            if t: assert b == tr_kodla(t), (fn, i); ok += 1
            else: assert b == o
    # dogrulama: font hucreleri dolu mu
    for ad in FONT_DOSYA:
        for sub in ("_US/other", "other"):
            d, chunks = ftex_coz((HEDEF / "files" / sub / ad).read_bytes())
            p0 = chunks[0]; idx, _, _, _ = tpl_ci4_oku(bytes(d[p0["tpl_off"]:p0["tpl_off"] + p0["size"]]))
            for b, ch in [(0x81, "Ğ"), (0x80, "ğ"), (0x83, "İ"), (0x82, "ı"), (0x87, "Ş"), (0x86, "ş")]:
                assert (hucre(idx, b) > 0).sum() > 10, (ad, ch)
    xml = riivolution_xml.uret(ID6, YAMA, "Muramasa: The Demon Blade Türkçe Yama",
                               "NMSB msgsheet cevirisi + FTEX/TPL fontlara Turkce glifler")
    nd = sum(1 for p in HEDEF.rglob("*") if p.is_file())
    print("NMS", toplam_nms, "FONT", toplam_font, "toplam dosya", nd, "dogrulanan ceviri", ok, "XML", xml)

if __name__ == "__main__":
    main()
