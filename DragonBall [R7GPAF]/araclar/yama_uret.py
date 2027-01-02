#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Dragon Ball: Revenge of King Piccolo [R7GPAF] Türkçe yama üreticisi.

Metin: DATA/files/B_ENG/EVNT/Resident.bin + SubResident.bin. Biçim:
  u32 LE string_table_offset (hdr), u32 0, ardından (hdr-8)/4 adet u32 LE
  dize ofseti (hdr'e göre bayt); hdr'den itibaren 2 baytlık sıfır önek ve
  NUL (UTF-16BE 0000) sonlu UTF-16BE dizeler. ceviri/strings.csv
  (Dosya, Sira, EN, TR) ile dizeler çevrilir, tablo+havuz yeniden kurulur.

Font: DATA/files/B_ENG/Font/Resident.brfna (RFNA; GLGR/FINF/TGLP/CWDH/CMAP×3).
  GLGR sonrası FINF standart; TGLP RFNA varyantı: 0x24 başlık, sheetCount u16
  +0x10, bilinmeyen u8 +0x12, format u8 +0x13 (2=IA4), rows/cols +0x14/+0x16,
  w/h +0x18/+0x1a, sheetPtr u32 +0x1c. Sayfalar 8192 bayt IA4 ve Wii Huffman
  ile sıkıştırılmış (her sayfa: u32 sıkıştırılmış boyut + akış). Eksik 6 Türkçe
  glif (ğ, Ğ, ı, İ, ş, Ş) için taban gliflerden türetilmiş bitmap içeren 1 yeni
  sayfa, 2 sembollü (0x00/0xFF) basit Huffman ağacıyla sıkıştırılıp TGLP sonuna
  eklenir; CWDH metrikleri uzatılır, CMAP'e method 1 (0x011E–0x015F) bloğu
  eklenir, FINF işaretçileri/CMAP zinciri/TGLP boyutu/RFNA boyutu güncellenir.

Çıktı: yama/riivolution/R7GPAF.xml + Resident.bin + SubResident.bin +
  Resident.brfna = 3 dosya.
"""
from __future__ import annotations

import csv
import os
import re
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_kapsama as BK  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "R7GPAF"
def kaynak_bul() -> Path:
    explicit = os.environ.get("R7GPAF_SOURCE")
    if explicit:
        return Path(explicit)
    default_temp = Path.home() / "AppData" / "Local" / "Temp"
    roots = [Path(os.environ.get("TEMP", str(default_temp))), default_temp]
    candidates = [root / "opencode" / "wii" / ID6 / "kaynak" / "files" / "B_ENG" for root in roots]
    return next((p for p in candidates if (p / "EVNT" / "Resident.bin").is_file()
                 and (p / "EVNT" / "SubResident.bin").is_file()
                 and (p / "Font" / "Resident.brfna").is_file()), candidates[0])

KAYNAK = kaynak_bul()
EVNT = KAYNAK / "EVNT"
FONT = KAYNAK / "Font" / "Resident.brfna"
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
TR_SIRA = ["ğ", "Ğ", "ı", "İ", "ş", "Ş"]
TR_KOD = {"ğ": 0x011F, "Ğ": 0x011E, "ı": 0x0131, "İ": 0x0130, "ş": 0x015F, "Ş": 0x015E}


# ---------------------------------------------------------------- MSG
KONTROL = re.compile(r"[\x0e\x10][0-9]{2}")
DIGER_IMZA = re.compile(r"%[sd%]")
MESAJ_DOSYALARI = ("Resident.bin", "SubResident.bin")


def kontrol_dizisi(s: str) -> tuple:
    # 0x000E/0x0010 ve sonraki iki rakam tek bir oyun komutudur.
    rest = KONTROL.sub("", s)
    if any(ord(c) < 32 and c != "\n" for c in rest):
        raise ValueError("Eksik veya geçersiz metin kontrol kodu")
    return tuple(KONTROL.findall(s)), tuple(DIGER_IMZA.findall(s)), s.count("\n")


def msg_oku(b: bytes) -> list[bytes]:
    if len(b) < 14:
        raise ValueError("mesaj dosyası eksik")
    hdr, zero = struct.unpack_from("<II", b, 0)
    if zero != 0 or hdr < 12 or (hdr - 8) % 4 or hdr + 2 > len(b):
        raise ValueError("mesaj başlığı")
    n = (hdr - 8) // 4
    offs = list(struct.unpack_from("<%dI" % n, b, 8))
    if b[hdr:hdr + 2] != b"\x00\x00":
        raise ValueError("mesaj öneki")
    if offs != sorted(offs) or offs[0] != 2 or any(o % 2 or hdr + o + 2 > len(b) for o in offs):
        raise ValueError("mesaj ofsetleri")
    out = []
    for o in offs:
        p = hdr + o
        e = p
        while e + 2 <= len(b) and b[e:e + 2] != b"\x00\x00":
            e += 2
        if e + 2 > len(b):
            raise ValueError("Mesaj sonlandırıcısı eksik")
        out.append(b[p:e])
    return out


def msg_yaz(strings: list[bytes]) -> bytes:
    if not strings:
        raise ValueError("mesaj tablosu boş")
    data = bytearray(b"\x00\x00")
    offs = []
    for s in strings:
        if len(s) % 2 or any(s[i:i+2] == b"\x00\x00" for i in range(0, len(s), 2)):
            raise ValueError("Geçersiz UTF-16BE mesaj")
        s.decode("utf-16-be", "strict")
        offs.append(len(data))
        data += s + b"\x00\x00"
    hdr = 8 + 4 * len(strings)
    return struct.pack("<II", hdr, 0) + struct.pack("<%dI" % len(strings), *offs) + bytes(data)


def metin_paketle(sources: dict[str, bytes], rows: list[dict]) -> dict[str, bytes]:
    by_file = {}
    for row in rows:
        fn, i = row["Dosya"], int(row["Sira"])
        if fn not in MESAJ_DOSYALARI or i in by_file.setdefault(fn, {}):
            raise ValueError(("Bilinmeyen dosya veya yinelenen CSV satırı", fn, i))
        by_file[fn][i] = row
    if set(sources) != set(MESAJ_DOSYALARI) or set(by_file) != set(MESAJ_DOSYALARI):
        raise ValueError("CSV veya kaynak dosya kümesi")
    result = {}
    for fn in MESAJ_DOSYALARI:
        ss = msg_oku(sources[fn])
        rs = by_file[fn]
        if set(rs) != set(range(len(ss))):
            raise ValueError((fn, "CSV satır kümesi"))
        yeni = []
        for i, raw in enumerate(ss):
            en = raw.decode("utf-16-be")
            tr = rs[i]["TR"]
            if en != rs[i]["EN"]:
                raise ValueError((fn, i, "CSV EN kaynakla uyuşmuyor"))
            if bool(en) != bool(tr) or kontrol_dizisi(en) != kontrol_dizisi(tr):
                raise ValueError((fn, i, "Boşluk, kontrol kodu, biçim veya satır sonu uyuşmazlığı"))
            yeni.append(tr.encode("utf-16-be"))
        nb = msg_yaz(yeni)
        if msg_oku(nb) != yeni:
            raise ValueError((fn, "Yeniden okuma doğrulaması"))
        result[fn] = nb
    return result


# ---------------------------------------------------------------- Huffman (RFNA)
def _tree_oku(data: bytes, pos: int, maxpos: int):
    b = data[pos]; off = b & 0x3F
    end0 = b & 0x80; end1 = b & 0x40
    base = (pos & ~1) + off * 2 + 2
    node = {}
    for bit, endflag, cp in ((0, end0, base), (1, end1, base + 1)):
        if cp < maxpos:
            if endflag:
                node[bit] = ("d", data[cp])
            else:
                node[bit] = ("n", _tree_oku(data, cp, maxpos))
    return node


def huff_ac(comp: bytes, out_size: int) -> bytes:
    if comp[0] & 0xF0 != 0x20 or comp[0] & 0x0F != 8:
        raise ValueError(("huffman başlığı", hex(comp[0])))
    tree_size = comp[4]
    maxpos = 4 + (tree_size + 1) * 2
    root = _tree_oku(comp, 5, maxpos)
    stream = comp[maxpos:]
    # 4 baytlık gruplar ters sırada okunur (uint32 LE -> MSB bit akışı)
    bits = []
    for w in range(0, len(stream) - 3, 4):
        for by in stream[w:w + 4][::-1]:
            for k in range(7, -1, -1):
                bits.append((by >> k) & 1)
    out = bytearray(); node = root
    for bit in bits:
        if bit not in node:
            continue
        kind, val = node[bit]
        if kind == "d":
            out.append(val); node = root
            if len(out) >= out_size:
                break
        else:
            node = val
    if len(out) != out_size:
        raise ValueError(("huffman çıktı boyu", len(out), out_size))
    return bytes(out)


SEVIYE = (0, 5, 10, 15)  # alfa ve dolgu için dörder düzey: 16 simge


def ia4_hucre(maske: bytes, w: int) -> bytes:
    """Dolgu maskesinden (0/85/170/255) IA4 hücre: alfa = dolgunun 3x3 genişletilmişi (dış hat)."""
    h = len(maske) // w
    dolgu = [v // 17 for v in maske]
    return bytes(
        max(dolgu[yy * w + xx] for yy in range(max(0, y - 1), min(h, y + 2))
            for xx in range(max(0, x - 1), min(w, x + 2))) << 4 | dolgu[y * w + x]
        for y in range(h) for x in range(w))


def huff_sik(pixels: bytes) -> bytes:
    """16 simgeli dengeli ağaçla (simge başına 4 bit) sayfayı sıkıştırır."""
    simgeler = [a << 4 | i for a in SEVIYE for i in SEVIYE]
    kod = {v: k for k, v in enumerate(simgeler)}
    if any(x not in kod for x in pixels):
        raise ValueError("beklenmeyen piksel düzeyi")
    # genişlik öncelikli ağaç: 15 iç düğüm (son 8'inin iki çocuğu da yaprak), 16 yaprak
    agac = bytes([15]) + bytes((0xC0 if k >= 7 else 0) | k // 2 for k in range(15)) + bytes(simgeler)
    n = len(pixels)
    assert n % 2 == 0
    outb = bytearray(kod[pixels[i]] << 4 | kod[pixels[i + 1]] for i in range(0, n, 2))
    outb += bytes(-len(outb) % 4)
    rev = b"".join(outb[i:i + 4][::-1] for i in range(0, len(outb), 4))
    return bytes([0x28, n & 0xFF, (n >> 8) & 0xFF, (n >> 16) & 0xFF]) + agac + rev


# ---------------------------------------------------------------- RFNA font
class RFNA:
    def __init__(self, b: bytes):
        self.b = b
        self.bl = BK.bloklar(b)
        self.finf = next(o for t, o, s in self.bl if t == "FINF")
        self.tglp = next(o for t, o, s in self.bl if t == "TGLP")
        self.cwdh = next(o for t, o, s in self.bl if t == "CWDH")
        self.cmaps = [(o, s) for t, o, s in self.bl if t == "CMAP"]
        self.t_size = struct.unpack_from(">I", b, self.tglp + 4)[0]
        self.cw, self.ch = b[self.tglp + 8], b[self.tglp + 9]
        self.sheet_size = struct.unpack_from(">I", b, self.tglp + 12)[0]
        self.sheets = struct.unpack_from(">H", b, self.tglp + 16)[0]
        self.fmt = b[self.tglp + 19]
        self.rows, self.cols, self.w, self.h = struct.unpack_from(">4H", b, self.tglp + 20)
        self.ptr = struct.unpack_from(">I", b, self.tglp + 28)[0]
        self.hdr_len = self.ptr - self.tglp
        if self.fmt != 2 or self.hdr_len < 0x24:
            raise ValueError(("RFNA TGLP", self.fmt, hex(self.ptr)))
        pos = self.ptr
        self.raw = []  # sıkıştırılmış sayfalar
        for i in range(self.sheets):
            csz = struct.unpack_from(">I", b, pos)[0]
            self.raw.append(b[pos:pos + 4 + csz])
            pos += 4 + csz
        if pos != self.tglp + self.t_size:
            raise ValueError(("TGLP sayfa sonu", hex(pos), hex(self.tglp + self.t_size)))
        self.per = self.rows * self.cols

    def sheet_ac(self, idx: int) -> bytes:
        c = self.raw[idx]
        return huff_ac(c[4:], self.sheet_size)

    def px(self, sheet_bytes: bytes, x: int, y: int) -> int:
        addr = ((y // 4) * (self.w // 8) + x // 8) * 32 + (y % 4) * 8 + (x % 8)
        return sheet_bytes[addr]

    def matris(self, sheet_bytes: bytes, gid: int):
        sheet, rem = divmod(gid, self.per)
        col, row = rem % self.rows, rem // self.rows
        x0, y0 = 1 + col * (self.cw + 1), 1 + row * (self.ch + 1)
        return [[self.px(sheet_bytes, x0 + x, y0 + y) for x in range(self.cw)] for y in range(self.ch)]

    def hucre_yaz(self, buf: bytearray, gid: int, mat):
        sheet, rem = divmod(gid, self.per)
        if sheet != 0:
            raise ValueError("yeni sayfa dışı")
        col, row = rem % self.rows, rem // self.rows
        x0, y0 = 1 + col * (self.cw + 1), 1 + row * (self.ch + 1)
        for y in range(self.ch):
            for x in range(self.cw):
                addr = (((y0 + y) // 4) * (self.w // 8) + (x0 + x) // 8) * 32 + ((y0 + y) % 4) * 8 + ((x0 + x) % 8)
                buf[addr] = mat[y][x]


def _cov(m):
    return [[v >> 4 for v in row] for row in m]


def _bbox(c):
    ys = [y for y, r in enumerate(c) if max(r) > 1]
    xs = [x for x in range(len(c[0])) if any(r[x] > 1 for r in c)]
    return min(xs), min(ys), max(xs), max(ys)


def _breve(w, h):
    w = max(w, 5); h = max(h, 3); kal = max(1, round(h * 0.55))
    mat = [[0] * w for _ in range(h)]
    yarim = (w - 1) / 2
    for x in range(w):
        t = ((x - yarim) / yarim) ** 2
        y0 = round((1 - t) * (h - kal))
        for k in range(kal):
            yy = y0 + k
            if 0 <= yy < h:
                mat[yy][x] = 14 if 0 < x < w - 1 else 11
    return mat


def fix_glgr(data):
    b=bytearray(data)
    assert b[16:20]==b'GLGR' and struct.unpack_from('>H',b,32)[0]==7
    find=b.index
    t=find(b'TGLP');c=find(b'CWDH');m=find(b'CMAP')
    assert struct.unpack_from('>H',b,t+16)[0]==8
    struct.pack_into('>H',b,32,8)
    page=struct.unpack_from('>I',b,t+28)[0]+28+sum(struct.unpack_from('>7I',b,56))
    n=struct.unpack_from('>I',b,page)[0]
    assert page+4+n==c and struct.unpack_from('>I',b,92)[0]==408
    struct.pack_into('>II',b,84,n,m-c)
    struct.pack_into('>I',b,92,struct.unpack_from('>I',b,m+4)[0])
    for k in range(9):
        b[100+4*k]|=1
    # Yeni sayfa boyutu dört bayt ekler. TGLP adres hizalaması için 28 bayt dolgu gerekir.
    for k in range(9):
        off=38+2*k
        struct.pack_into('>H',b,off,struct.unpack_from('>H',b,off)[0]+4)
    fin=find(b'FINF')
    for off in [fin+16,fin+20,fin+24,t+28,m+16,m+struct.unpack_from('>I',b,m+4)[0]+16,8,20]:
        struct.pack_into('>I',b,off,struct.unpack_from('>I',b,off)[0]+32)
    return bytes(b[:96]+struct.pack('>I',408)+b[96:fin]+bytes(28)+b[fin:])


def rfna_isle(b: bytes) -> tuple[bytes, dict]:
    f = RFNA(b)
    cm = BK.cmap_oku(b, f.bl)
    sheets_cache = {}
    def sheet_dec(gid):
        si = gid // f.per
        if si not in sheets_cache:
            sheets_cache[si] = f.sheet_ac(si)
        return sheets_cache[si]
    def mat_ch(ch):
        g = cm[ord(ch)]
        sh = g // f.per; rem = g % f.per
        col, row = rem % f.rows, rem // f.rows
        x0, y0 = 1 + col * (f.cw + 1), 1 + row * (f.ch + 1)
        sb = sheet_dec(g)
        return [[f.px(sb, x0 + x, y0 + y) & 15 for x in range(f.cw)] for y in range(f.ch)]
    def bbox(c):
        ys = [y for y, r in enumerate(c) if max(r) > 1]
        xs = [x for x in range(len(c[0])) if any(r[x] > 1 for r in c)]
        return min(xs), min(ys), max(xs), max(ys)
    def crop(c, box):
        x0, y0, x1, y1 = box
        return [row[x0:x1 + 1] for row in c[y0:y1 + 1]]
    def paste(dst, src, ox, oy, extra=0):
        for y, row in enumerate(src):
            for x, v in enumerate(row):
                if v > 1:
                    yy, xx = oy + y, ox + x
                    if 0 <= yy < len(dst) and 0 <= xx < len(dst[0]):
                        dst[yy][xx] = min(15, max(dst[yy][xx], v + extra))
    def breve(w, h):
        w = max(w, 5); h = max(h, 3); kal = max(1, round(h * 0.55))
        m = [[0] * w for _ in range(h)]
        yarim = (w - 1) / 2
        for x in range(w):
            t = ((x - yarim) / yarim) ** 2
            y0 = round((1 - t) * (h - kal))
            for k in range(kal):
                yy = y0 + k
                if 0 <= yy < h:
                    m[yy][x] = 14 if 0 < x < w - 1 else 11
        return m
    # i'nin noktası var mı?
    i_c = mat_ch("i")
    prof = [any(v > 7 for v in r) for r in i_c]  # kenar yumuşatma pikselleri boşluğu doldurur
    ys = [y for y, q in enumerate(prof) if q]
    y0 = ys[0]; k = y0
    while k < len(prof) and prof[k]:
        k += 1
    j = k
    while j < len(prof) and not prof[j]:
        j += 1
    dot_rng = (y0, k - 1) if j < len(prof) else None
    assert dot_rng, "i noktası ayrılamadı"
    if dot_rng:
        dot_src = [i_c[yy][:] for yy in range(dot_rng[0], dot_rng[1] + 1)]
        dot_m = crop(dot_src, bbox(dot_src))
        i_dotless = [row[:] for row in i_c]
        for yy in range(j):  # noktanın üstündeki yumuşatma satırı da silinir
            i_dotless[yy] = [0] * len(i_c[0])
        i_dotted = [row[:] for row in i_c]
    else:
        wd = max(3, round(f.cw * 0.30)); hd = max(2, round(f.ch * 0.16))
        dot_m = [[14 if (0 < x < wd - 1 or 0 < y < hd - 1) else 8 for x in range(wd)] for y in range(hd)]
        i_dotless = [row[:] for row in i_c]
        i_dotted = [row[:] for row in i_c]
        ib = bbox(i_c)
        paste(i_dotted, dot_m, (ib[0] + ib[2] + 1) // 2 - len(dot_m[0]) // 2, max(0, ib[1] - len(dot_m) - 1))
    I_c = [row[:] for row in mat_ch("I")]
    ib = bbox(I_c)
    paste(I_c, dot_m, (ib[0] + ib[2] + 1) // 2 - len(dot_m[0]) // 2, max(0, ib[1] - len(dot_m) - 1))
    def cedilla(base_ch, acc_ch):
        bc = mat_ch(base_ch); ac = mat_ch(acc_ch); bb = bbox(bc)
        rows = []
        for y in range(bb[3] + 1, f.ch):
            row = [ac[y][x] if (ac[y][x] > 1 and bc[y][x] <= 1) else 0 for x in range(f.cw)]
            if any(v > 1 for v in row):
                rows.append(row)
        if not rows:
            w = max(3, round(f.cw * 0.2)); h = max(3, round(f.ch * 0.18))
            m = [[0] * w for _ in range(h)]
            for y in range(h):
                m[y][round((w - 1) * (0.65 - 0.35 * y / max(1, h - 1)))] = 14
            return m
        return crop(rows, bbox(rows))
    def cengel_ekle(base_ch, cgl):
        m = [row[:] for row in mat_ch(base_ch)]; bb = bbox(m)
        paste(m, cgl, (bb[0] + bb[2] + 1) // 2 - len(cgl[0]) // 2, bb[3] + 1)
        return m
    def breve_ekle(base_ch):
        m = [row[:] for row in mat_ch(base_ch)]; bb = bbox(m)
        gen = bb[2] - bb[0] + 1
        w = max(5, round(gen * 0.55)); h = max(3, round(f.ch * 0.18))
        brv = breve(w, h)
        paste(m, brv, (bb[0] + bb[2] + 1) // 2 - w // 2, max(0, bb[1] - h - 1))
        return m
    cgl_k = cedilla("c", "ç"); cgl_b = cedilla("C", "Ç")
    hedefler = [("ğ", breve_ekle("g")), ("Ğ", breve_ekle("G")), ("ı", i_dotless),
                ("İ", I_c), ("ş", cengel_ekle("s", cgl_k)), ("Ş", cengel_ekle("S", cgl_b)),
                ("i", i_dotted)]
    # yeni sayfa: 7 glif (6 Türkçe + noktalı i)
    yeni_gid0 = f.sheets * f.per
    hedef_gid = {tr: yeni_gid0 + i for i, (tr, _) in enumerate(hedefler)}
    tmp = bytearray(f.sheet_size)
    from native_font_inputs import editable
    for li, (tr, mat) in enumerate(hedefler):
        generated=bytes((v + 2) // 5 * 85 for line in mat for v in line)
        hucre=ia4_hucre(editable(f,cm,tr,hedef_gid[tr],generated), f.cw)
        col, row = li % f.rows, li // f.rows
        x0, y0 = 1 + col * (f.cw + 1), 1 + row * (f.ch + 1)
        for y in range(f.ch):
            for x in range(f.cw):
                addr = (((y0 + y) // 4) * (f.w // 8) + (x0 + x) // 8) * 32 + ((y0 + y) % 4) * 8 + ((x0 + x) % 8)
                tmp[addr] = hucre[y*f.cw+x]
    comp = huff_sik(bytes(tmp))
    if huff_ac(comp, f.sheet_size) != bytes(tmp):
        raise ValueError("yeni sayfa Huffman turu basarisiz")
    tglp_hdr = bytearray(b[f.tglp:f.ptr])
    yeni_sheets = f.sheets + 1
    struct.pack_into(">I", tglp_hdr, 4, f.t_size + 4 + len(comp))
    struct.pack_into(">H", tglp_hdr, 16, yeni_sheets)
    yeni_tglp = bytes(tglp_hdr) + b"".join(f.raw) + struct.pack(">I", len(comp)) + comp
    delta_tglp = len(yeni_tglp) - f.t_size
    cwdh = f.cwdh
    cw_size = struct.unpack_from(">I", b, cwdh + 4)[0]
    eski_max = struct.unpack_from(">I", b, cwdh + 8)[0]
    eski_met = b[cwdh + 16:cwdh + 16 + (eski_max + 1) * 3]
    yeni_max = max(yeni_gid0 + len(hedefler) - 1, eski_max)
    metr = bytearray(eski_met)
    bos_gid = cm.get(32, 0)
    bos_m = eski_met[bos_gid * 3:bos_gid * 3 + 3]
    while len(metr) < (yeni_max + 1) * 3:
        metr += bos_m
    taban = {"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S", "i": "i"}
    for tr, _ in hedefler:
        g = hedef_gid[tr]; bg = cm[ord(taban[tr])]
        metr[g * 3:g * 3 + 3] = eski_met[bg * 3:bg * 3 + 3]
    pad = (4 - len(metr) % 4) % 4
    yeni_payload = bytes(metr) + b"\x00" * pad
    yeni_cw_size = 16 + len(yeni_payload)
    cw_hdr = bytearray(b[cwdh:cwdh + 16])
    struct.pack_into(">I", cw_hdr, 4, yeni_cw_size)
    struct.pack_into(">I", cw_hdr, 8, yeni_max)
    yeni_cwdh = bytes(cw_hdr) + yeni_payload
    delta_cwdh = yeni_cw_size - cw_size
    # RFNA kaynağındaki üç CMAP zincirini koru. ASCII doğrudan eşlemeyi
    # tabloya çevirerek yalnız i kodunu değiştir; altı Türkçe kod için ikinci
    # tablonun mevcut 0xffff boş hücrelerini doldur. Çakışan ek CMAP yoktur.
    delta_once = delta_tglp + delta_cwdh
    cmap_start = f.cmaps[0][0] + delta_once
    blocks = []
    for i, (o, sz) in enumerate(f.cmaps):
        block = bytearray(b[o:o+sz])
        first, last, method = struct.unpack_from(">HHH", block, 8)
        if i == 0:
            assert method == 0 and first <= 0x69 <= last
            start = struct.unpack_from(">H", block, 20)[0]
            table = [start + code - first for code in range(first, last+1)]
            table[0x69-first] = hedef_gid["i"]
            block = block[:20] + struct.pack(">%dH" % len(table), *table)
            block += b"\x00" * ((-len(block)) % 4)
            struct.pack_into(">H", block, 12, 1)
            struct.pack_into(">I", block, 4, len(block))
        elif i == 1:
            assert method == 1
            for tr in TR_SIRA:
                code = TR_KOD[tr]
                assert first <= code <= last
                at = 20 + 2*(code-first)
                assert struct.unpack_from(">H", block, at)[0] == 0xffff
                struct.pack_into(">H", block, at, hedef_gid[tr])
        blocks.append(block)
    pos = cmap_start
    for i, block in enumerate(blocks):
        pos += len(block)
        struct.pack_into(">I", block, 16, pos + 8 if i+1 < len(blocks) else 0)
    yeni_cmaps = b"".join(blocks)
    onek = bytearray(b[:f.tglp])
    yeni_cwdh_off = f.tglp + len(yeni_tglp)
    struct.pack_into(">I", onek, f.finf + 0x10, f.tglp + 8)
    struct.pack_into(">I", onek, f.finf + 0x14, yeni_cwdh_off + 8)
    struct.pack_into(">I", onek, f.finf + 0x18, cmap_start + 8)
    out = bytearray(bytes(onek) + yeni_tglp + yeni_cwdh + yeni_cmaps)
    struct.pack_into(">I", out, 8, len(out))
    out = fix_glgr(out)
    rapor = {"sheets": (f.sheets, yeni_sheets), "gids": hedef_gid, "boyut": (len(b), len(out)),
             "comp": len(comp), "cwdh": (cw_size, yeni_cw_size), "i_noktalandi": True}
    return bytes(out), rapor


# ---------------------------------------------------------------- Ana
def main():
    if not FONT.is_file() or not EVNT.is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")
    # Önce her kaynak ve tüm çeviriler doğrulanır; eski yama silinmez.
    sources = {fn: (EVNT / fn).read_bytes() for fn in MESAJ_DOSYALARI}
    packed = metin_paketle(sources, rows)
    fb = FONT.read_bytes()
    yfb, fr = rfna_isle(fb)
    evnt_out = RI_KLASOR / "files" / "B_ENG" / "EVNT"
    font_out = RI_KLASOR / "files" / "B_ENG" / "Font"
    evnt_out.mkdir(parents=True, exist_ok=True)
    font_out.mkdir(parents=True, exist_ok=True)
    for fn, nb in packed.items():
        path = evnt_out / fn
        if not path.is_file() or path.read_bytes() != nb:
            path.write_bytes(nb)
        print(f"  {fn}: {len(sources[fn])} -> {len(nb)} bayt, {len(msg_oku(nb))} dize")
    font_path = font_out / FONT.name
    if not font_path.is_file() or font_path.read_bytes() != yfb:
        font_path.write_bytes(yfb)
    print(f"  {FONT.name}: {fr['boyut'][0]} -> {fr['boyut'][1]} bayt, sayfa {fr['sheets']}, gids {fr['gids']}, CWDH {fr['cwdh']}")
    riivolution_xml.uret(ID6, YAMA, "Dragon Ball: Revenge of King Piccolo Türkçe Yama",
                         "Türkçe yerelleştirme (Resident/SubResident.bin) + Resident.brfna Türkçe glifleri")
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs)/1024/1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
