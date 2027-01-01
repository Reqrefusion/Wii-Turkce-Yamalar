#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Just Dance Kids [SJZP41] Türkçe yama üreticisi.

Metin: DATA/files/message/*.bin (DBLE biçimi)
  Tek dil (version 2): 0x10 bayt başlık + 1 bayt marker + 3 bayt dolgu;
  0x14'ten itibaren `count` adet 4 baytlık kimlik dizisi; ardından `count`
  adet ofset (sonuncusu 2 bayt; diğerleri u16 BE + 2 bayt dolgu) ve
  NUL sonlu UTF-16BE (message_key*.bin: ASCII) dize havuzu.
  Çok dil (version = dil sayısı + 1): 0x10 bayt başlık + dil sayısı kadar
  0x53 baytı + dolgu; `total` adet 4 baytlık kimlik dizisi; `total` adet
  u32 BE ofset; diller anahtar sırasına göre ardışık UTF-16BE dizeler.
  Tüm dosyalar `ceviri/strings.csv` (EN->TR) ile çevrilir; her dil sütunu
  Türkçe olarak yazılır.

Font: DATA/files/system/SwfFont.arc (U8) içindeki SWFFont.swf (CWS/zlib)
  içinde DefineFont3 (tag 75) "Rockwell Std ExtraBold" (229 glif).
  Ç, ç, Ö, ö, Ü, ü ve ı zaten vardı. Eksik ğ, Ğ, İ, ş, Ş için kullanılmayan
  0x110, 0x141, 0x142, 0x152, 0x153 kodları bu harflere çevrildi; glifler
  taban gliflerden türetildi (ğ/Ğ: g/G + breve, İ: I + i'nin noktası,
  ş/Ş: s/S + Ç'nin çengeli). SWF yeniden sıkıştırılıp U8 arşivine yazılır.

Çıktı: yama/riivolution/SJZP41.xml + 8 ileti .bin + SwfFont.arc = 9 dosya.
"""
from __future__ import annotations

import argparse
import copy
import csv
import os
import re
import struct
import sys
import zlib
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "SJZP41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
MESAJ_SRC = KAYNAK / "message"
FONT_ARC = KAYNAK / "system" / "SwfFont.arc"
PROTECTED_KEY = re.compile(r"^MESS_(?:MUSIC_NAME|SONG_NAME|ARTIST_NAME|ALBUM_NAME|LYRIC|KARAOKE|CHOREO)(?:_|$)", re.I)
TOKEN = re.compile(r"\[[^\]]+\]|\{[^{}]+\}|%[0-9.]*[a-zA-Z]")


# ================================================================ DBLE
def dble_oku(b: bytes):
    magic = b[:4]
    ver, cnt, total = struct.unpack_from(">III", b, 4)
    if magic != b"DBLE":
        raise ValueError("DBLE değil")
    if ver == 2:
        marker = b[0x10]
        ident = 0x14
        if total != cnt:
            raise ValueError(("beklenmeyen sayı", cnt, total))
        table = ident + 4 * total
        offs = [struct.unpack_from(">H", b, table + 4 * i)[0] for i in range(total)]
        blob = table + 4 * total - 2
        enc = "ascii" if marker == 0x73 else "utf-16-be"
        out = []
        for i in range(total):
            st = blob + offs[i]
            en = blob + (offs[i + 1] if i + 1 < total else len(b) - blob)
            raw = b[st:en]
            if enc == "ascii":
                out.append(raw[:-1].decode("ascii"))
            else:
                out.append(raw[:-2].decode("utf-16-be"))
        return {"ver": ver, "total": total, "prefix": b[:table], "strings": out, "enc": enc, "multi": False}
    nlangs = ver - 1
    ident = 0x10 + nlangs + 3
    markers = b[0x10:0x10 + nlangs]
    table = ident + 4 * total - 2
    offs = list(struct.unpack_from(">%dI" % total, b, table))
    blob = table + 4 * total
    out = []
    for i in range(total):
        st = blob + offs[i]
        en = blob + (offs[i + 1] if i + 1 < total else len(b) - blob)
        out.append(b[st:en][:-2].decode("utf-16-be"))
    return {"ver": ver, "total": total, "prefix": b[:table], "strings": out, "enc": "utf-16-be",
            "multi": True, "nlangs": nlangs}


def dble_yaz(info, strings):
    if len(strings) != info["total"]:
        raise ValueError(("dize sayısı", len(strings), info["total"]))
    blob = bytearray()
    offs = []
    for s in strings:
        offs.append(len(blob))
        if info["enc"] == "ascii":
            blob += s.encode("ascii") + b"\x00"
        else:
            blob += s.encode("utf-16-be") + b"\x00\x00"
    out = bytearray(info["prefix"])
    if info["multi"]:
        for o in offs:
            out += struct.pack(">I", o)
    else:
        if len(blob) > 0xFFFF:
            raise ValueError("tek dilli havuz 64K sınırını aştı")
        for i, o in enumerate(offs):
            out += struct.pack(">H", o)
            if i + 1 < len(offs):
                out += b"\x00\x00"
    out += blob
    return bytes(out)


# ================================================================ SWF font
class BR:
    def __init__(self, data, pos=0, end=None):
        self.d = data
        self.p = pos
        self.bit = 0
        self.end = len(data) if end is None else end

    def align(self):
        if self.bit:
            self.p += 1
            self.bit = 0

    def u(self, n):
        v = 0
        for _ in range(n):
            if self.p >= self.end:
                raise ValueError("kayıt sonu aşıldı")
            v = (v << 1) | ((self.d[self.p] >> (7 - self.bit)) & 1)
            self.bit += 1
            if self.bit == 8:
                self.bit = 0
                self.p += 1
        return v

    def s(self, n):
        if n == 0:
            return 0
        v = self.u(n)
        if v & (1 << (n - 1)):
            v -= 1 << n
        return v


class BW:
    def __init__(self):
        self.buf = bytearray()
        self.cur = 0
        self.n = 0

    def u(self, val, n):
        val &= (1 << n) - 1
        for i in range(n - 1, -1, -1):
            self.cur = (self.cur << 1) | ((val >> i) & 1)
            self.n += 1
            if self.n == 8:
                self.buf.append(self.cur)
                self.cur = 0
                self.n = 0

    def s(self, val, n):
        self.u(val & ((1 << n) - 1), n)

    def bytes(self):
        if self.n:
            self.cur <<= (8 - self.n)
            self.buf.append(self.cur)
            self.cur = 0
            self.n = 0
        return bytes(self.buf)


def shape_oku(d, s, e):
    br = BR(d, s, e)
    nf = br.u(4)
    nl = br.u(4)
    x = y = 0
    fill0 = fill1 = 0
    contours = []
    cur = None

    def yeni():
        nonlocal cur
        cur = {"fill0": fill0, "fill1": fill1, "cmds": [("M", x, y)]}
        contours.append(cur)

    while True:
        edge = br.u(1)
        if not edge:
            fl = br.u(5)
            if fl == 0:
                break
            if fl & 1:
                nb = br.u(5)
                x += br.s(nb)
                y += br.s(nb)
            if fl & 2:
                fill0 = br.u(nf) if nf else 0
            if fl & 4:
                fill1 = br.u(nf) if nf else 0
            if fl & 8:
                br.u(nl) if nl else 0
            if fl & 16:
                raise ValueError("glif içinde NewStyles")
            if (fl & 1) or cur is None:
                yeni()
            else:
                yeni()
        else:
            if cur is None:
                yeni()
            if br.u(1):
                nb = br.u(4) + 2
                if br.u(1):
                    dx = br.s(nb)
                    dy = br.s(nb)
                elif br.u(1):
                    dx = 0
                    dy = br.s(nb)
                else:
                    dx = br.s(nb)
                    dy = 0
                x += dx
                y += dy
                cur["cmds"].append(("L", x, y))
            else:
                nb = br.u(4) + 2
                qx = x + br.s(nb)
                qy = y + br.s(nb)
                ax = qx + br.s(nb)
                ay = qy + br.s(nb)
                x, y = ax, ay
                cur["cmds"].append(("Q", qx, qy, x, y))
    br.align()
    return nf, nl, contours, br.p


def _sbits(vals):
    n = 2
    while True:
        lo = -(1 << (n - 1))
        hi = (1 << (n - 1)) - 1
        if all(lo <= v <= hi for v in vals):
            return n
        n += 1


def shape_yaz(contours, nf=1, nl=0):
    bw = BW()
    bw.u(nf, 4)
    bw.u(nl, 4)
    cx = cy = 0
    for c in contours:
        img = c["cmds"]
        x0, y0 = img[0][1], img[0][2]
        dx, dy = x0 - cx, y0 - cy
        nb = _sbits([dx, dy])
        flags = 0x01 | (0x02 if c["fill0"] else 0) | (0x04 if c["fill1"] else 0)
        bw.u(0, 1)
        bw.u(flags, 5)
        bw.u(nb, 5)
        bw.s(dx, nb)
        bw.s(dy, nb)
        if c["fill0"]:
            bw.u(c["fill0"], nf)
        if c["fill1"]:
            bw.u(c["fill1"], nf)
        cx, cy = x0, y0
        for cmd in img[1:]:
            if cmd[0] == "L":
                x, y = cmd[1], cmd[2]
                dx, dy = x - cx, y - cy
                nb = _sbits([dx, dy])
                bw.u(1, 1)
                bw.u(1, 1)
                bw.u(nb - 2, 4)
                bw.u(1, 1)
                bw.s(dx, nb)
                bw.s(dy, nb)
                cx, cy = x, y
            elif cmd[0] == "Q":
                _, qx, qy, x, y = cmd
                vals = [qx - cx, qy - cy, x - qx, y - qy]
                nb = _sbits(vals)
                bw.u(1, 1)
                bw.u(0, 1)
                bw.u(nb - 2, 4)
                for v in vals:
                    bw.s(v, nb)
                cx, cy = x, y
    bw.u(0, 1)
    bw.u(0, 5)
    return bw.bytes()


class SFont:
    def __init__(self, tag: bytes):
        self.tag = tag
        self.fid = struct.unpack_from("<H", tag, 0)[0]
        self.flags = tag[2]
        self.lang = tag[3]
        self.nlen = tag[4]
        self.name = tag[5:5 + self.nlen].split(b"\x00")[0].decode("latin1")
        p = 5 + self.nlen
        self.ng = struct.unpack_from("<H", tag, p)[0]
        p += 2
        self.wide_off = bool(self.flags & 8)
        self.wide_code = bool(self.flags & 4)
        self.has_layout = bool(self.flags & 0x80)
        osz = 4 if self.wide_off else 2
        fmt = "<I" if self.wide_off else "<H"
        self.tstart = p
        self.offs = [struct.unpack_from(fmt, tag, p + i * osz)[0] for i in range(self.ng)]
        p += self.ng * osz
        self.codeoff = struct.unpack_from(fmt, tag, p)[0]
        p += osz
        cpos = self.tstart + self.codeoff
        self.codes = list(struct.unpack_from("<%d%s" % (self.ng, "H" if self.wide_code else "B"), tag, cpos))
        cpos += self.ng * (2 if self.wide_code else 1)
        self.contours = []
        for i in range(self.ng):
            s = self.tstart + self.offs[i]
            e = self.tstart + (self.offs[i + 1] if i + 1 < self.ng else self.codeoff)
            self.contours.append(shape_oku(tag, s, e))
        if self.has_layout:
            p = cpos
            self.ascent, self.descent, self.leading = struct.unpack_from("<hhh", tag, p)
            p += 6
            self.adv = list(struct.unpack_from("<%dh" % self.ng, tag, p))
            p += 2 * self.ng
            br = BR(tag, p)
            for _ in range(self.ng):
                nb = br.u(5)
                for _ in range(4):
                    br.s(nb)
                br.align()
            self.kern_raw = tag[br.p:]
        else:
            raise ValueError("font layout yok")


def _ornek(cmds, steps=12):
    pts = []
    x = y = 0
    for cmd in cmds:
        if cmd[0] in ("M", "L"):
            x, y = cmd[1], cmd[2]
            pts.append((x, y))
        else:
            _, qx, qy, ax, ay = cmd
            x0, y0 = x, y
            for k in range(1, steps + 1):
                t = k / steps
                u = 1 - t
                pts.append((u * u * x0 + 2 * u * t * qx + t * t * ax, u * u * y0 + 2 * u * t * qy + t * t * ay))
            x, y = ax, ay
    return pts


def _alan(pts):
    a = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        a += x0 * y1 - x1 * y0
    return a / 2


def _ters(c):
    cmds = c["cmds"]
    pts = [(cmds[0][1], cmds[0][2])]
    for cmd in cmds[1:]:
        pts.append((cmd[-2], cmd[-1]))
    out = [("M", pts[-1][0], pts[-1][1])]
    for i in range(len(cmds) - 2, -1, -1):
        cmd = cmds[i + 1]
        a = pts[i]
        if cmd[0] == "L":
            out.append(("L", a[0], a[1]))
        else:
            out.append(("Q", cmd[1], cmd[2], a[0], a[1]))
    nc = dict(c)
    nc["cmds"] = out
    return nc


def _yon(c):
    if _alan(_ornek(c["cmds"])) > 0:
        return _ters(c)
    return c


def _yeni(cmds):
    return _yon({"fill0": 1, "fill1": 0, "cmds": list(cmds)})


def _bbox(cmds):
    pts = _ornek(cmds)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _donustur(c, sx, sy, dx, dy):
    out = []
    for cmd in c["cmds"]:
        if cmd[0] in ("M", "L"):
            out.append((cmd[0], int(round(cmd[1] * sx + dx)), int(round(cmd[2] * sy + dy))))
        else:
            out.append(("Q", int(round(cmd[1] * sx + dx)), int(round(cmd[2] * sy + dy)),
                        int(round(cmd[3] * sx + dx)), int(round(cmd[4] * sy + dy))))
    return {"fill0": c["fill0"], "fill1": c["fill1"], "cmds": out}


def _kirp_alt(pts, ythr):
    out = []
    n = len(pts)
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        ina = a[1] >= ythr
        inb = b[1] >= ythr
        if ina:
            out.append(a)
        if ina != inb:
            t = (ythr - a[1]) / (b[1] - a[1])
            out.append((a[0] + t * (b[0] - a[0]), ythr))
    return out


def _breve(cx, hw, top, th, outer_mid):
    yb = top + th
    inner_mid = outer_mid - th
    cy_in = 2 * inner_mid - top
    cy_out = 2 * outer_mid - yb
    return _yeni([("M", cx - hw, top), ("Q", cx, cy_in, cx + hw, top),
                  ("L", cx + hw, yb), ("Q", cx, cy_out, cx - hw, yb)])


def font_turkce(swf_bytes: bytes) -> bytes:
    if swf_bytes[:3] != b"CWS":
        raise ValueError("SWFFont.swf CWS değil")
    body = zlib.decompress(swf_bytes[8:])
    data = b"FWS" + swf_bytes[3:8] + body
    # tag 75'i bul
    pos = 8
    br = BR(data, pos)
    nb = br.u(5)
    for _ in range(4):
        br.u(nb)
    br.align()
    pos = br.p + 4
    while pos + 2 <= len(data):
        hdr = pos
        h = struct.unpack_from("<H", data, pos)[0]
        pos += 2
        code = h >> 6
        ln = h & 63
        if ln == 63:
            ln = struct.unpack_from("<I", data, pos)[0]
            pos += 4
        if code == 75:
            tag_st, tag_len = pos, ln
            break
        pos += ln
    else:
        raise ValueError("DefineFont3 bulunamadı")
    f = SFont(data[tag_st:tag_st + tag_len])
    idx = {c: i for i, c in enumerate(f.codes)}
    if not all(c in idx for c in (0x11F, 0x11E, 0x130, 0x15F, 0x15E)) and 0x131 not in idx:
        raise ValueError("font kapsamı beklenmedik")

    def cs(ch):
        return f.contours[idx[ord(ch)]][2]

    def kopya(cl):
        return [copy.deepcopy(c) for c in cl]

    # çengel: Ç'nin taban çizgisinin altındaki kısmı (y >= 400)
    ced = _kirp_alt(_ornek(cs("Ç")[0]["cmds"], 24), 400.0)
    if _alan(ced) > 0:
        ced = list(reversed(ced))
    cxs = [p[0] for p in ced]
    cys = [p[1] for p in ced]
    cbox = (min(cxs), min(cys), max(cxs), max(cys))

    def cengel(glyph_bbox, hedef_w, top_y):
        sx = hedef_w / (cbox[2] - cbox[0])
        gcx = (glyph_bbox[0] + glyph_bbox[2]) / 2.0
        ccx = (cbox[0] + cbox[2]) / 2.0
        dx = gcx - ccx * sx
        dy = top_y - cbox[1] * sx
        cmds = [("M", int(round(ced[0][0] * sx + dx)), int(round(ced[0][1] * sx + dy)))]
        for p in ced[1:]:
            cmds.append(("L", int(round(p[0] * sx + dx)), int(round(p[1] * sx + dy))))
        return _yeni(cmds)

    # İ noktası: i'nin nokta konturu
    i_nokta = copy.deepcopy(cs("i")[1])
    ib = _bbox(cs("i")[1]["cmds"])
    Ib = _bbox(cs("I")[0]["cmds"])
    dx = (Ib[0] + Ib[2]) / 2.0 - (ib[0] + ib[2]) / 2.0
    dy = (-13910 - 1150) - ib[3]
    i_nokta_I = _donustur(i_nokta, 1.0, 1.0, dx, dy)

    br_l = _breve(8255, 4200, -13550, 1450, -10850)
    br_u = _breve(8615, 3300, -18350, 1150, -15700)

    esle = {0x110: ("ğ", "g"), 0x141: ("Ğ", "G"), 0x142: ("İ", "I"), 0x152: ("ş", "s"), 0x153: ("Ş", "S")}
    yeni_kontur = {}
    yeni_adv = {}
    yeni_kod = {}
    for eski, (yeni_ch, taban_ch) in esle.items():
        gi = idx[eski]
        bi = idx[ord(taban_ch)]
        taban = kopya(f.contours[bi][2])
        if yeni_ch == "ğ":
            ncs = taban + [br_l]
        elif yeni_ch == "Ğ":
            ncs = taban + [br_u]
        elif yeni_ch == "İ":
            ncs = taban + [i_nokta_I]
        elif yeni_ch == "ş":
            gb = _bbox(taban[0]["cmds"])
            ncs = taban + [cengel(gb, 4300, 280)]
        else:
            gb = _bbox(taban[0]["cmds"])
            ncs = taban + [cengel(gb, 4500, 300)]
        yeni_kontur[gi] = ncs
        yeni_adv[gi] = f.adv[bi]
        yeni_kod[gi] = ord(yeni_ch)
        if os.environ.get("SJZP41_FONT_MODE")!="generated":
            from font_work import load
            yeni_kontur[gi],yeni_adv[gi],yeni_kod[gi]=load(f,gi)

    shapes = []
    for i in range(f.ng):
        if i in yeni_kontur:
            shapes.append(shape_yaz(yeni_kontur[i], 1, 0))
        else:
            start = f.tstart + f.offs[i]
            end = f.tstart + (f.offs[i+1] if i+1<f.ng else f.codeoff)
            shapes.append(f.tag[start:end])
    codes = list(f.codes)
    for gi, c in yeni_kod.items():
        codes[gi] = c
    adv = list(f.adv)
    for gi, a in yeni_adv.items():
        adv[gi] = a

    ng = f.ng
    wide_off = f.wide_off
    osz = 4 if wide_off else 2
    fmt = "<I" if wide_off else "<H"
    table_rel = (ng + 1) * osz
    offs = []
    cur = table_rel
    for s in shapes:
        offs.append(cur)
        cur += len(s)
    codeoff = cur
    if codeoff > (0xFFFFFFFF if wide_off else 0xFFFF):
        raise ValueError("SWF font tag 64K sınırını aştı")
    out = bytearray()
    out += struct.pack("<H", f.fid)
    out += bytes([f.flags, f.lang, f.nlen]) + f.name.encode("latin1") + b"\x00"
    out += struct.pack("<H", ng)
    for o in offs:
        out += struct.pack(fmt, o)
    out += struct.pack(fmt, codeoff)
    for s in shapes:
        out += s
    for c in codes:
        out += struct.pack("<H" if f.wide_code else "<B", c)
    out += struct.pack("<hhh", f.ascent, f.descent, f.leading)
    out += struct.pack("<%dh" % ng, *adv)
    out += b"\x08\x00" * ng
    out += f.kern_raw
    new_tag = bytes(out)

    new_hdr = struct.pack("<H", (75 << 6) | 0x3F) + struct.pack("<I", len(new_tag))
    yeni = bytearray(data[:hdr] + new_hdr + new_tag + data[tag_st + tag_len:])
    struct.pack_into("<I", yeni, 4, len(yeni))
    return b"CWS" + yeni[3:8] + zlib.compress(bytes(yeni[8:]), 9)


# ================================================================ U8
def u8_dosya_bul(b: bytes, isim: str):
    root = struct.unpack_from(">I", b, 4)[0]
    n = struct.unpack_from(">I", b, root + 8)[0]
    base = root + n * 12
    for i in range(1, n):
        o = root + i * 12
        tag_name, doff, size = struct.unpack_from(">III", b, o)
        typ = tag_name >> 24
        noff = tag_name & 0xFFFFFF
        e = b.index(b"\x00", base + noff)
        name = b[base + noff:e].decode("utf-8", "replace")
        if typ == 0 and name == isim:
            return o, doff, size
    raise ValueError(f"{isim} U8 içinde yok")


def u8_degistir(b: bytes, isim: str, yeni: bytes) -> bytes:
    node, doff, size = u8_dosya_bul(b, isim)
    root = struct.unpack_from(">I", b, 4)[0]
    n = struct.unpack_from(">I", b, root + 8)[0]
    # tek dosyalı arşiv: veri sonuna kadar bu dosya
    out = bytearray(b[:doff])
    struct.pack_into(">I", out, node + 8, len(yeni))
    out += yeni
    return bytes(out)


# ================================================================ Ana
def read_dble(path):
    raw = path.read_bytes()
    info = dble_oku(raw)
    if dble_yaz(info, info["strings"]) != raw:
        raise ValueError(f"Özgün DBLE geri yazımı eşleşmiyor: {path}")
    return info


def read_translations(path, expected):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    tr_map = {r["EN"]: r["TR"] for r in rows}
    if len(tr_map) != len(rows) or set(tr_map) != expected:
        raise ValueError("CSV kaynak metinleri eksik, fazla veya tekrarlı")
    if any(not v or "\x00" in v for v in tr_map.values()):
        raise ValueError("Boş veya NUL içeren çeviri")
    for en, tr in tr_map.items():
        if en.count("\n") != tr.count("\n") or TOKEN.findall(en) != TOKEN.findall(tr):
            raise ValueError(f"Satır biçimi değişti: {en[:40]}")
    return tr_map


def checked_dble(info, strings):
    payload = dble_yaz(info, strings)
    rebuilt = dble_oku(payload)
    if rebuilt["strings"] != strings or rebuilt["prefix"] != info["prefix"]:
        raise ValueError("DBLE doğrulaması başarısız")
    return payload


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-files", type=Path, help="Özgün DATA/files klasörü")
    parser.add_argument("--csv", type=Path, default=CSV)
    parser.add_argument("--output-dir", type=Path, default=YAMA)
    args = parser.parse_args(argv)
    fallback = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
    source = args.source_files or (KAYNAK if (KAYNAK / "message").is_dir() else fallback)
    mesaj_src = source / "message"
    font_arc = source / "system" / "SwfFont.arc"
    if not mesaj_src.is_dir() or not font_arc.is_file():
        raise SystemExit(f"Kaynak bulunamadı: {source}")

    eng = read_dble(mesaj_src / "message_eu_eng.bin")["strings"]
    eu_info = read_dble(mesaj_src / "message_eu_wii.bin")
    eng_wii = eu_info["strings"][0::eu_info["nlangs"]]
    keys = read_dble(mesaj_src / "message_key.bin")["strings"]
    keys_wii = read_dble(mesaj_src / "message_key_wii.bin")["strings"]
    assert len(keys) == len(eng) and len(keys_wii) == len(eng_wii)
    expected = (set(eng) | set(eng_wii)) - {""}
    tr_map = read_translations(args.csv, expected)
    print(f"CSV: {len(tr_map)} benzersiz metin doğrulandı")
    new = {}
    tekil = ["message_eu_eng.bin", "message_eu_dut.bin", "message_eu_fre.bin",
             "message_eu_ger.bin", "message_eu_ita.bin", "message_eu_spa.bin"]
    for fn in tekil:
        info = read_dble(mesaj_src / fn)
        if len(info["strings"]) != len(eng):
            raise ValueError((fn, "dize sayısı uyuşmuyor"))
        strings = [tr_map[e] if e and not PROTECTED_KEY.match(key) else cur for key,e,cur in zip(keys, eng, info["strings"])]
        new[f"message/{fn}"] = checked_dble(info, strings)
    for fn in ["message_eu_wii.bin", "message_us_wii.bin"]:
        info = read_dble(mesaj_src / fn)
        nl = info["nlangs"]
        if info["total"] != len(eng_wii) * nl:
            raise ValueError((fn, "anahtar/dil sayısı uyuşmuyor"))
        strings = [tr_map[e] if e and not PROTECTED_KEY.match(keys_wii[i]) else info["strings"][i * nl + j]
                   for i, e in enumerate(eng_wii) for j in range(nl)]
        new[f"message/{fn}"] = checked_dble(info, strings)

    arc = font_arc.read_bytes()
    node, doff, size = u8_dosya_bul(arc, "SWFFont.swf")
    swf = arc[doff:doff + size]
    yeni_swf = font_turkce(swf)
    yeni_arc = u8_degistir(arc, "SWFFont.swf", yeni_swf)
    node2, doff2, size2 = u8_dosya_bul(yeni_arc, "SWFFont.swf")
    if yeni_arc[doff2:doff2 + size2] != yeni_swf:
        raise ValueError("Font arşivi doğrulanamadı")
    new["system/SwfFont.arc"] = yeni_arc

    # Üretim ve doğrulama tamamlanmadan mevcut yamaya dokunma.
    target = args.output_dir / "riivolution" / ID6 / "files"
    if target.is_dir():
        extra = {f.relative_to(target).as_posix() for f in target.rglob("*") if f.is_file() and "strap_eu_eng.tpl" != f.name} - set(new)
        if extra:
            raise ValueError(f"Beklenmeyen çıktı dosyaları korunuyor: {extra}")
    snapshots = {rel: (target / rel).read_bytes() if (target / rel).exists() else None for rel in new}
    for rel, payload in new.items():
        f = target / rel
        if (f.read_bytes() if f.exists() else None) != snapshots[rel]:
            raise RuntimeError(f"Eşzamanlı dosya değişikliği: {f}")
        if snapshots[rel] != payload:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(payload)
        if f.read_bytes() != payload:
            raise RuntimeError(f"Yazma doğrulanamadı: {f}")
    riivolution_xml.uret(ID6, args.output_dir, "Just Dance Kids Türkçe Yama",
        "Türkçe ileti dosyaları (message/*.bin) + SwfFont.arc Türkçe glifleri (ğ, Ğ, İ, ş, Ş)")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("SJZP41")
    print(f"{len(new)} dosya doğrulandı -> {target}")


if __name__ == "__main__":
    main()
