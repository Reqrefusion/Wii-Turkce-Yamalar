#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RVVP78 (Big Beach Sports) Turkce yama uretici.

- ceviri/strings.csv -> stringTable.asset (513 (offset,id) + UTF-8 havuz + ekstra dize + kuyruk)
- fontimages.asset (XGST benzeri 'Images' paketi): 7 font atlasi (256x256, 16-bit big-endian,
  4x4 GX swizzle), glif metrik structlari (22 baytlik kayitlar) ve 128 x (codepoint, codepoint, kayit)
  ucuzluleri. Kullanilmayan 12 ASCII kaydi Turkce gliflerle degistirilir; yeni glifler atlasin alt
  bosluguna cizilir; Turkce kod noktalari bos ozel ucuzlulara yazilir.
- Yama tum locale klasorlerine ayni Turkce dosyalari koyar (oyun sistem diline gore secer).
"""
from __future__ import annotations
import csv, re, struct, sys, hashlib
from pathlib import Path
import numpy as np

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); import riivolution_xml
ID6 = "RVVP78"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RVVP78\kaynak\files\locale\en")
YAMA = OYUN / "yama"
LOCALELER = ["de", "en", "en-us", "es", "es-us", "fr", "fr-us", "it", "nl"]
TH = 1500

# Oyun ASCII disi harfleri karma tablosundan arar; eklenen kayitlar orada bulunamiyor.
# Bu yuzden metne, glifin cizildigi ASCII kaydinin kodu yazilir.
TURKCE = "ÇçÖöÜüĞğİıŞş"
ALIAS = str.maketrans(TURKCE, "#$&*<>@[\\]^_")
# Acilistaki telif ekrani yamalanamayan ayri bir font kullanir; o metin ASCII yazilir.
ASCII = str.maketrans(TURKCE, "CcOoUuGgIiSs")

def yaz(tr):
    return tr.translate(ASCII if "Lua.org" in tr else ALIAS)

# ---------------- stringTable.asset ----------------
def stringtable_oku():
    b = (K / "stringtable/stringTable.asset").read_bytes()
    n = 513
    ents = []
    for i in range(n):
        off, sid = struct.unpack_from(">II", b, 0x38 + 8 * i)
        p = 0x30 + off; q = b.index(0, p)
        ents.append((i, off, sid, b[p:q].decode("utf-8")))
    extra_off = struct.unpack_from(">I", b, 0x1040)[0]
    p = 0x30 + extra_off; q = b.index(0, p)
    extra = b[p:q].decode("utf-8")
    E = struct.unpack_from(">I", b, 0x14)[0]
    return b, ents, extra, E

def stringtable_yaz():
    b, ents, extra, E = stringtable_oku()
    rows = list(csv.DictReader((OYUN / "ceviri/strings.csv").open(encoding="utf-8-sig", newline="")))
    assert len(rows) == 514
    assert [(r["ID"],r["EN"]) for r in rows] == [(str(sid),en) for _,_,sid,en in ents] + [("EXTRA",extra)]
    tr_by_id = {}
    for r in rows:
        assert r["TR"] and "\0" not in r["TR"] and "\u200b" not in r["TR"]
        assert re.findall(r"%(?:\.\d+)?[a-zA-Z]|[+•\n]",r["EN"]) == re.findall(r"%(?:\.\d+)?[a-zA-Z]|[+•\n]",r["TR"]),r["ID"]
        assert re.match(r"^\s*",r["EN"]).group()==re.match(r"^\s*",r["TR"]).group(),r["ID"]
        assert re.search(r"\s*$",r["EN"]).group()==re.search(r"\s*$",r["TR"]).group(),r["ID"]
    for r in rows:
        if r["ID"] == "EXTRA": tr_extra = r["TR"]
        else: tr_by_id[int(r["ID"])] = (r["TR"]).replace("\u200b", "")
    # ayni eski ofseti paylasan kayitlar ayni dizeyi gosterir
    yeni_ofset = {}; pool = bytearray()
    for i, oldoff, sid, en in ents:
        if oldoff not in yeni_ofset:
            yeni_ofset[oldoff] = 0x1014 + len(pool)
            s = yaz(tr_by_id[sid])
            pool += s.encode("utf-8") + b"\0"
    extra_off = 0x1014 + len(pool)
    pool += tr_extra.translate(ALIAS).encode("utf-8") + b"\0"
    E_yeni = 0x1014 + len(pool)
    hdr = bytearray(b[:0x38])
    struct.pack_into(">I", hdr, 0x14, E_yeni)
    struct.pack_into(">I", hdr, 0x24, E_yeni)
    out = bytearray(hdr)
    for i, oldoff, sid, en in ents:
        out += struct.pack(">II", yeni_ofset[oldoff], sid)
    out += struct.pack(">I", extra_off)
    out += pool
    out += b[0x30 + E:]           # 514 x (8k,0) tablosu + 32 baytlik kuyruk aynen
    # dogrula
    nb = bytes(out)
    assert len(nb) == 0x30 + E_yeni + len(b) - (0x30 + E)
    for i, oldoff, sid, en in ents:
        off, sid2 = struct.unpack_from(">II", nb, 0x38 + 8 * i)
        assert sid2 == sid
        p = 0x30 + off; q = nb.index(0, p)
        assert nb[p:q].decode("utf-8") == yaz(tr_by_id[sid]), (sid, nb[p:q])
    eo = struct.unpack_from(">I", nb, 0x1040)[0]
    p = 0x30 + eo; q = nb.index(0, p)
    assert nb[p:q].decode("utf-8") == tr_extra.translate(ALIAS)
    return nb, tr_by_id, tr_extra

# ---------------- fontimages.asset ----------------
def deswizzle(blk):
    return np.frombuffer(blk, dtype=">u2").reshape(64, 64, 4, 4).transpose(0, 2, 1, 3).reshape(256, 256).copy()

def swizzle(a):
    return a.reshape(64, 4, 64, 4).transpose(0, 2, 1, 3).reshape(-1).astype(">u2").tobytes()

def ink_bbox(m):
    ys = np.where((m > TH).any(axis=1))[0]; xs = np.where((m > TH).any(axis=0))[0]
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

def diaeresis(cell, h1):
    hh, W = cell.shape; x0, y0, x1, y1 = ink_bbox(cell); cx = (x0 + x1) / 2.0
    dh = max(2, int(round(h1 * 0.10))); dw = max(2, int(round(h1 * 0.09)))
    sep = max(1, int(round(h1 * 0.10))); gap = max(1, int(round(h1 * 0.05)))
    extra = dh + gap
    out = np.zeros((hh + extra, W), dtype=np.uint16); out[extra:] = cell
    tot = 2 * dw + sep; xs = max(0, min(W - tot, int(round(cx - (tot - 1) / 2.0))))
    for dx in (0, dw + sep):
        out[0:dh, xs + dx:xs + dx + dw] = 65535
    return out, extra, 0

def breve(cell, h1):
    hh, W = cell.shape; x0, y0, x1, y1 = ink_bbox(cell); cx = (x0 + x1) / 2.0
    bh = max(2, int(round(h1 * 0.12))); gap = max(1, int(round(h1 * 0.05)))
    extra = bh + gap
    wb = max(5, int(round((x1 - x0 + 1) * 0.62)))
    if wb > W - 2: wb = W - 2
    th = max(1, int(round(bh * 0.5)))
    if th >= bh: th = max(1, bh - 1)
    out = np.zeros((hh + extra, W), dtype=np.uint16); out[extra:] = cell
    xs = max(0, min(W - wb, int(round(cx - (wb - 1) / 2.0))))
    for i in range(wb):
        t = (i - (wb - 1) / 2.0) / max(0.5, (wb - 1) / 2.0)
        yy = int(round(t * t * (bh - th)))
        out[yy:yy + th, xs + i] = 65535
    return out, extra, 0

def cedilla(cell, h1):
    hh, W = cell.shape; x0, y0, x1, y1 = ink_bbox(cell); cx = (x0 + x1) / 2.0
    ch = max(2, int(round(h1 * 0.14)))
    out = np.zeros((hh + ch, W), dtype=np.uint16); out[:hh] = cell
    barw = 2
    xs = int(round(cx - (barw - 1) / 2.0)); xs = max(1, min(W - barw - 1, xs))
    for r in range(ch):
        if r == ch - 1:
            out[hh + r, xs - 1:xs - 1 + barw] = 65535
        else:
            out[hh + r, xs:xs + barw] = 65535
    return out, 0, ch

def dot_ayir(cell):
    rm = cell.max(axis=1).astype(int)
    gap = None
    for y in range(len(rm)):
        if rm[y] < 3000 and y > 0:
            gap = y; break
    if gap is None: gap = max(1, len(rm) // 4)
    return cell[:gap].copy(), gap

def dot_ekle(cell, dotcell, h1):
    hh, W = cell.shape; x0, y0, x1, y1 = ink_bbox(cell); cx = (x0 + x1) / 2.0
    dx0, dy0, dx1, dy1 = ink_bbox(dotcell)
    dot = dotcell[dy0:dy1 + 1, dx0:dx1 + 1]
    dh, dw = dot.shape; gap = max(1, int(round(h1 * 0.05)))
    extra = dh + gap
    out = np.zeros((hh + extra, W), dtype=np.uint16); out[extra:] = cell
    xs = max(0, min(W - dw, int(round(cx - (dw - 1) / 2.0))))
    out[0:dh, xs:xs + dw] = np.maximum(out[0:dh, xs:xs + dw], dot)
    return out, extra, 0

def dotless(cell, gap):
    hh, W = cell.shape
    out = cell.copy(); out[:gap + 1] = 0
    return out, 0, 0

HEDEFLER = [  # (unicode, kaynak harf, islem)
    (0x00C7, "C", "cedilla"), (0x00E7, "c", "cedilla"),
    (0x00D6, "O", "diaeresis"), (0x00F6, "o", "diaeresis"),
    (0x00DC, "U", "diaeresis"), (0x00FC, "u", "diaeresis"),
    (0x011E, "G", "breve"), (0x011F, "g", "breve"),
    (0x0130, "I", "dot"), (0x0131, "i", "dotless"),
    (0x015E, "S", "cedilla"), (0x015F, "s", "cedilla"),
]
HIJACK = [ord(c) for c in "#$&*<>@[\\]^_"]   # ceviride kullanilmayan 12 ASCII
FONT_BLOCK = [2, 1, 0, 3, 6, 5, 4]            # font1..font7 -> atlas blok indeksi (0 tabanli)
assert len(HIJACK) == len(HEDEFLER) == 12

def fontimages_yaz(tr_by_id, tr_extra):
    b = bytearray((K / "fontimages/fontimages.asset").read_bytes())
    P = b.find(b"font1\0")
    pat = (P - 0x30).to_bytes(4, "big")
    recstart = b.rfind(pat, 0, P) - 4
    # ceviride kullanilan ASCII kumeleri; hijack edilen karakterler kullanilmamali
    kullanilan = set()
    for s in list(tr_by_id.values()) + [tr_extra]:
        kullanilan.update(s)
    for c in HIJACK:
        assert chr(c) not in kullanilan, f"hijack edilen {chr(c)!r} ceviride kullaniliyor"
    for fi in range(7):
        h, namep, blk = struct.unpack_from(">III", b, recstart + 12 * fi)
        name = bytes(b[0x30 + namep:b.index(0, 0x30 + namep)]).decode()
        blk_off = 0x30 + FONT_BLOCK[fi] * 0x20000
        # atlas bloklarinda hangi font hangi blok: FONT_BLOCK tablosu
        a = deswizzle(bytes(b[blk_off:blk_off + 0x20000]))
        assert swizzle(a) == bytes(b[blk_off:blk_off + 0x20000])
        sb = 0x30 + struct.unpack_from(">I", b, 0x30 + blk)[0]
        ptr3, ng, h1, h2, h3, h4 = struct.unpack_from(">IHHHHH", b, sb)
        recs = [list(struct.unpack_from(">11H", b, sb + 12 + 22 * i)) for i in range(ng)]
        # font -> dogru blok eslesmesini dogrula: kayit [4] x degerleri atlasla uyusmali
        # (FONT_BLOCK tablosu ile blok eslesmesi; kayit sayisi 96/95)
        srcidx = lambda ch: ord(ch) - 32
        def cell_of(rec):
            x0, y0, w, y1 = rec[4], rec[5], rec[6], rec[10]
            return a[y0:y1 + 1, x0:x0 + w].copy()
        base_cells = {ch: cell_of(recs[srcidx(ch)]) for ch in "CcoOuUgGiIsS"}
        i_cell = base_cells["i"]; dotcell, gap = dot_ayir(i_cell)
        yeni_huc = []
        for (code, src, kind), hcode in zip(HEDEFLER, HIJACK):
            src_rec = recs[srcidx(src)]
            cell = base_cells[src].copy()
            if kind == "cedilla": m, up, down = cedilla(cell, h1)
            elif kind == "diaeresis": m, up, down = diaeresis(cell, h1)
            elif kind == "breve": m, up, down = breve(cell, h1)
            elif kind == "dot": m, up, down = dot_ekle(cell, dotcell, h1)
            elif kind == "dotless": m, up, down = dotless(cell, gap)
            import os
            if os.environ.get("RVVP78_FONT_MODE")!="generated":
                from font_work import mask
                row,m=mask(fi,code,src_rec);up=row["up"];assert row["alias"]==hcode
            hh, ww = m.shape
            yeni_huc.append((code, hcode, m, src_rec, up, down))
        # atlas alt bosluk: mevcut tum kayitlarin altinda
        maxy = max(r[10] for r in recs)
        y_cur = ((maxy + 1 + 3) // 2) * 2
        if y_cur < 2: y_cur = 2
        x_cur = 1; shelf_h = 0
        for code, hcode, m, src_rec, up, down in sorted(yeni_huc, key=lambda t: -t[2].shape[0]):
            hh, ww = m.shape
            if x_cur + ww > 256:
                x_cur = 1; y_cur += shelf_h + 2; shelf_h = 0
            if y_cur + hh > 256:
                raise RuntimeError(f"{name}: atlas boslugu yetmedi ({code}) y={y_cur} h={hh}")
            a[y_cur:y_cur + hh, x_cur:x_cur + ww] = m
            # kayit guncelle
            r = list(src_rec)
            r[4] = x_cur; r[5] = y_cur; r[6] = ww; r[9] = x_cur + ww - 1; r[10] = y_cur + hh - 1
            r[2] = (r[2] - up) & 0xFFFF
            # kayit indeksi hedef kodun ASCII kaydi (hijack)
            tidx = hcode - 32
            struct.pack_into(">11H", b, sb + 12 + 22 * tidx, *r)
            recs[tidx] = r
            x_cur += ww + 1
            shelf_h = max(shelf_h, hh)
        # ptr3 ucuzlulari: 0..31 ozel kodlar (onceden sadece bullet vardi)
        p3abs = 0x30 + ptr3
        assert struct.unpack_from(">I", b, p3abs)[0] == 128
        triples = []
        for t in range(32): triples.append([0xFFFFFFFF, 0, 0])
        if ng > 95:  # font1-6: bullet kaydi 95 korunur
            triples[5] = [8226, 8226, 95]
        slot = 0
        for code, hcode, m, src_rec, up, down in yeni_huc:
            while slot == 5: slot += 1
            triples[slot] = [code, code, hcode - 32]
            slot += 1
        for t in range(32):
            struct.pack_into(">3I", b, p3abs + 4 + 12 * t, *triples[t])
        # atlas bloğunu geri yaz
        b[blk_off:blk_off + 0x20000] = swizzle(a)
    return bytes(b)

def dogrula_fontimages(yeni, tr_by_id, tr_extra):
    b = yeni
    P = b.find(b"font1\0"); pat = (P - 0x30).to_bytes(4, "big"); recstart = b.rfind(pat, 0, P) - 4
    used = set("".join(tr_by_id.values()) + tr_extra)
    for fi in range(7):
        h, namep, blk = struct.unpack_from(">III", b, recstart + 12 * fi)
        sb = 0x30 + struct.unpack_from(">I", b, 0x30 + blk)[0]
        ptr3, ng, h1, h2, h3, h4 = struct.unpack_from(">IHHHHH", b, sb)
        recs = [struct.unpack_from(">11H", b, sb + 12 + 22 * i) for i in range(ng)]
        p3abs = 0x30 + ptr3
        triples = [struct.unpack_from(">3I", b, p3abs + 4 + 12 * t) for t in range(32)]
        cmap = {c: r for c, c2, r in triples if c != 0xFFFFFFFF}
        # ASCII dogrudan
        for c in range(32, 127): cmap.setdefault(c, c - 32)
        for ch in used:
            cp = ord(ch)
            if cp < 128 or cp == 0x00A9: continue
            if cp == 0x2022 and fi == 6: continue
            assert cp in cmap, (fi, hex(cp))
            r = recs[cmap[cp]]
            assert r[6] >= 1 and r[10] < 256
        # The legacy glyphs do not consistently use inclusive X end coordinates.
        # Only the 12 newly generated cells have the proven inclusive target layout.
        blk_off = 0x30 + FONT_BLOCK[fi] * 0x20000
        atlas = deswizzle(b[blk_off:blk_off + 0x20000])
        allocated = set()
        for (cp, _, _), alias in zip(HEDEFLER, HIJACK):
            matches = [t for t in triples if t[0] == cp]
            assert matches == [(cp, cp, alias - 32)] and cmap[cp] == alias - 32
            r = recs[alias - 32]
            x, y, w, x1, y1 = r[4], r[5], r[6], r[9], r[10]
            assert 0 <= x <= x1 < 256 and w == x1 - x + 1
            assert 0 <= y <= y1 < 256 and (atlas[y:y1 + 1, x:x1 + 1] > TH).any()
            cell = {(xx, yy) for yy in range(y, y1 + 1) for xx in range(x, x1 + 1)}
            assert not allocated.intersection(cell)
            allocated.update(cell)
    return True

def main():
    hedef = YAMA / "riivolution" / ID6 / "files/locale"
    st, tr_by_id, tr_extra = stringtable_yaz()
    fi = fontimages_yaz(tr_by_id, tr_extra)
    dogrula_fontimages(fi, tr_by_id, tr_extra)
    assert hashlib.sha256(fi).hexdigest() == "9c2e93a6b105ed231d01f3b828f2fd17a26fe73750c47fe9d0198ed14dcc9ea5"
    for loc in LOCALELER:
        d = hedef / loc
        (d / "stringtable").mkdir(parents=True, exist_ok=True)
        (d / "fontimages").mkdir(parents=True, exist_ok=True)
        (d / "stringtable/stringTable.asset").write_bytes(st)
        (d / "fontimages/fontimages.asset").write_bytes(fi)
    xml = riivolution_xml.uret(ID6, YAMA, "Big Beach Sports Türkçe Yama",
                               "XGSL stringTable cevirisi + Images fontlarina Turkce glifler")
    n = sum(1 for p in (YAMA / "riivolution" / ID6).rglob("*") if p.is_file())
    print("stringTable", len(st), "fontimages", len(fi), "locale", len(LOCALELER), "dosya", n, "XML", xml)

if __name__ == "__main__":
    main()
