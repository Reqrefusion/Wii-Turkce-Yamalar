#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""The Legend of Zelda: Twilight Princess [RZDP01] Türkçe yama üreticisi.

- Metin: res/Msguk/bmgres*.arc (Yaz0+RARC) içindeki zel_*.bmg dosyaları
  (MESGbmg1; INF1 20 baytlık girişler, metin ofseti girişin +0'ında, DAT1
  1 baytlık kod sayfası, 0x1A kaçışları). ceviri/messages.csv ile metinler
  yeniden yazılır; FLW1/FLI1 ve INF1 öznitelik alanları korunur.
- Font: res/Fonteu/fontres.arc (rodan_b_24_22.bfn) ve rubyres.arc
  (reishotai_24_22.bfn): BFN (FONTbfn1) GLY1 I4 128x128 5x5 hücre (24x24).
  Ç, ç, Ö, ö, Ü, ü Latin-1 kodlarında zaten var. Eksik 6 harf için 6 boş
  kod (A1, A2, A3, A5, A6, A7) Türkçe harflere ayrıldı: ğ, Ğ, ı, İ, ş, Ş
  glifleri g/G/i/I/s/S tabanlarından türetilip GLY1 hücrelerine yazıldı,
  WID1 genişlikleri taban harften kopyalandı.
- Çıktı: yama/riivolution/RZDP01.xml + 10 Msguk .arc + 2 Font .arc = 12 dosya.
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
import riivolution_xml  # noqa: E402

ID6 = "RZDP01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = Path(os.environ.get("RZDP01_SOURCE", str(TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "res")))
if "RZDP01_SOURCE" not in os.environ and not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "res"
CSV = OYUN / "ceviri" / "messages.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
TOK_DISP = re.compile(r"⟦([0-9A-F]+)⟧")
TRMAP = {"ğ": 0xA1, "Ğ": 0xA2, "ı": 0xA3, "İ": 0xA5, "ş": 0xA6, "Ş": 0xA7}
REVMAP = {v: k for k, v in TRMAP.items()}


# ---------------------------------------------------------------- Yaz0 / RARC
def yaz0_ac(b: bytes) -> bytes:
    n = struct.unpack_from(">I", b, 4)[0]
    out = bytearray(); p = 0x10
    while len(out) < n:
        fl = b[p]; p += 1
        for i in range(8):
            if len(out) >= n: break
            if fl & (0x80 >> i):
                out.append(b[p]); p += 1
            else:
                a, bb = b[p], b[p + 1]; p += 2
                d = ((a & 0xF) << 8) | bb; ln = a >> 4
                if ln == 0: ln = b[p] + 0x12; p += 1
                else: ln += 2
                for _ in range(ln): out.append(out[-d - 1])
    return bytes(out)


def yaz0_sik(b: bytes) -> bytes:
    out = bytearray(b"Yaz0") + struct.pack(">I", len(b)) + b"\x00" * 8
    p = 0
    while p < len(b):
        parca = b[p:p + 8]; p += len(parca)
        fl = 0
        for i in range(len(parca)): fl |= 0x80 >> i
        out.append(fl); out += parca
    return bytes(out)


def rarc_ayir(d: bytes):
    data_off = 0x20 + struct.unpack_from(">I", d, 0x0C)[0]
    num_nodes, node_off, num_entries, entry_off, str_size, str_off = struct.unpack_from(">IIIIII", d, 0x20)
    entry_abs = 0x20 + entry_off; str_abs = 0x20 + str_off
    def cstr(o):
        e = d.index(b"\x00", str_abs + o); return d[str_abs + o:e].decode("latin1")
    ents = []
    for i in range(num_entries):
        idx, h, fl, nofs, doff, size, unk = struct.unpack_from(">HHHHIII", d, entry_abs + i * 20)
        ents.append({"i": i, "idx": idx, "name": cstr(nofs), "doff": doff, "size": size,
                     "data": d[data_off + doff:data_off + doff + size]})
    return data_off, entry_abs, ents


def rarc_yenile(d: bytes, repl: dict) -> bytes:
    data_off, entry_abs, ents = rarc_ayir(d)
    body = bytearray(d[:data_off]); newdata = bytearray(); cur = 0
    for e in sorted((e for e in ents if e["idx"] != 0xFFFF), key=lambda e: e["doff"]):
        pad = (-cur) & 0x1F
        if pad: newdata += b"\x00" * pad; cur += pad
        veri = repl.get(e["name"], e["data"])
        struct.pack_into(">II", body, entry_abs + e["i"] * 20 + 8, cur, len(veri))
        newdata += veri; cur += len(veri)
    pad = (-cur) & 0x1F
    if pad: newdata += b"\x00" * pad
    struct.pack_into(">I", body, 0x04, data_off + len(newdata))
    struct.pack_into(">I", body, 0x10, len(newdata))
    struct.pack_into(">I", body, 0x14, len(newdata))
    return bytes(body) + bytes(newdata)


# ---------------------------------------------------------------- CSV <-> bayt
def disp_to_bytes(s: str, tr: bool) -> bytes:
    out = bytearray()
    def text(part):
        for ch in part:
            if ch == '\n':
                out.append(0x0A)
            elif tr and ch in TRMAP:
                out.append(TRMAP[ch])
            elif ord(ch) <= 0xFF and ch not in ('⟦', '⟧'):
                out.append(ord(ch))
            else:
                raise ValueError(f"desteklenmeyen glif: {ch!r}")
    i = 0
    for m in TOK_DISP.finditer(s):
        text(s[i:m.start()])
        out += bytes.fromhex(m.group(1))
        i = m.end()
    text(s[i:])
    return bytes(out)


def command_end(raw, off):
    """TP escape: 1A, total byte length, payload (which may include NUL/LF)."""
    if off + 2 > len(raw) or raw[off] != 0x1A:
        raise ValueError("eksik BMG komut başlığı")
    length = raw[off + 1]
    if length < 3 or off + length > len(raw):
        raise ValueError("BMG komut uzunluğu geçersiz")
    return off + length


def read_message(payload, off):
    if not 0 <= off < len(payload):
        raise ValueError("DAT1 ofseti sınır dışında")
    i = off
    while i < len(payload):
        if payload[i] == 0:
            return payload[off:i]
        i = command_end(payload, i) if payload[i] == 0x1A else i + 1
    raise ValueError("DAT1 dizesi sonlandırılmamış")


def control_sequence(raw):
    out = []
    i = 0
    while i < len(raw):
        if raw[i] == 0x1A:
            j = command_end(raw, i)
            out.append(raw[i:j])
            i = j
        elif raw[i] == 0:
            raise ValueError("komut dışında gömülü NUL")
        else:
            i += 1
    return out


def bytes_to_disp(raw: bytes, tr=False) -> str:
    out = []; i = 0
    while i < len(raw):
        c = raw[i]
        if c == 0x1A:
            j = command_end(raw, i)
            out.append("⟦" + raw[i:j].hex().upper() + "⟧")
            i = j
            continue
        if c == 0x0A or 32 <= c < 127:
            out.append(chr(c))
        elif tr and c in REVMAP:
            out.append(REVMAP[c])
        elif tr and chr(c) in "çÇöÖüÜ":
            out.append(chr(c))
        else:
            out.append("⟦" + f"{c:02X}" + "⟧")
        i += 1
    return "".join(out)


def bmg_layout(bm):
    if len(bm) < 0x30 or bm[:8] != b"MESGbmg1" or bm[0x20:0x24] != b"INF1":
        raise ValueError("BMG başlığı geçersiz")
    inf = 0x20
    inf_sz = struct.unpack_from(">I", bm, inf + 4)[0]
    cnt, esz = struct.unpack_from(">HH", bm, inf + 8)
    dat = inf + inf_sz
    if esz not in (8, 20) or 16 + cnt * esz > inf_sz or dat + 8 > len(bm) or bm[dat:dat + 4] != b"DAT1":
        raise ValueError("BMG INF1/DAT1 geçersiz")
    dsz = struct.unpack_from(">I", bm, dat + 4)[0]
    if dsz < 8 or dat + dsz > len(bm):
        raise ValueError("DAT1 boyutu geçersiz")
    return inf, inf_sz, cnt, esz, dat, dsz


def source_messages(bm):
    inf, inf_sz, cnt, esz, dat, dsz = bmg_layout(bm)
    if esz != 20:
        return
    payload = bm[dat + 8:dat + dsz]
    for i in range(cnt):
        off = struct.unpack_from(">I", bm, inf + 16 + i * esz)[0]
        yield off, read_message(payload, off)


def validate_translation(en, tr):
    if bool(en) != bool(tr) or control_sequence(en) != control_sequence(tr):
        raise ValueError("BMG kontrol komutları veya boş kayıt değişmiş")
    # printf placeholders (if any); do not inspect control parameter bytes.
    def mask(x):
        i = 0; out = bytearray()
        while i < len(x):
            if x[i] == 0x1A:
                i = command_end(x, i)
            else:
                out.append(x[i]); i += 1
        return bytes(out)
    if re.findall(rb"%[sd]", mask(en)) != re.findall(rb"%[sd]", mask(tr)):
        raise ValueError("yer tutucu değişmiş")


def source_data():
    msgs = {}
    arcs = sorted((KAYNAK / "Msguk").glob("*.arc"))
    if not arcs:
        raise FileNotFoundError(KAYNAK / "Msguk")
    for arc in arcs:
        raw = arc.read_bytes()
        d = yaz0_ac(raw) if raw[:4] == b"Yaz0" else raw
        for e in rarc_ayir(d)[2]:
            if e["idx"] == 0xFFFF or not e["name"].lower().endswith(".bmg"):
                continue
            for off, msg in source_messages(e["data"]):
                if off and msg:
                    msgs.setdefault(msg, None)
    return msgs


# ---------------------------------------------------------------- BMG
def bmg_yaz(bm: bytes, tr_map: dict[bytes, bytes]) -> bytes:
    inf = 0x20
    assert bm[inf:inf + 4] == b"INF1" and bm[:8] == b"MESGbmg1"
    inf_sz = struct.unpack_from(">I", bm, inf + 4)[0]
    cnt, esz = struct.unpack_from(">HH", bm, inf + 8)
    dat = inf + inf_sz
    assert bm[dat:dat + 4] == b"DAT1"
    dsz = struct.unpack_from(">I", bm, dat + 4)[0]
    if esz == 8:
        # zel_unit.bmg: DAT1 (24 sıfır) + STR1 (NUL sonlu ad havuzu); giriş 4×u16,
        # son iki alan tekil/çoğul STR1 ofsetleri (STR1+8'e göreli)
        UNIT_TR = {"arrow": "ok", "arrows": "ok", "Rupee": "Rupi", "Rupees": "Rupi",
                   "bug": "böcek", "bugs": "böcek", "hour": "saat", "hours": "saat",
                   "minute": "dakika", "minutes": "dakika", "second": "saniye", "seconds": "saniye",
                   "goat": "keçi", "goats": "keçi", "bomb": "bomba", "bombs": "bomba",
                   "point": "puan", "points": "puan", "inch": "inç", "inches": "inç",
                   "letter": "mektup", "letters": "mektup", "ghost": "hayalet", "ghosts": "hayalet",
                   "fish": "balık"}
        str1 = dat + dsz
        assert bm[str1:str1 + 4] == b"STR1"
        ssz = struct.unpack_from(">I", bm, str1 + 4)[0]
        base = str1 + 8
        raw = bm[base:str1 + ssz]
        # eski offset -> yeni offset
        yeni_str = bytearray(); harita = {}; parca = bytearray(); o = 0
        for b in raw:
            if b == 0:
                s = parca.decode("latin1"); tr = UNIT_TR.get(s, s)
                harita[o] = len(yeni_str)
                yeni_str += disp_to_bytes(tr, True) + b"\x00"
                o += len(parca) + 1; parca = bytearray()
            else:
                parca.append(b)
        inf_b = bytearray(bm[inf:inf + inf_sz])
        for i in range(cnt):
            s = 0x10 + i * esz
            for fi in (2, 3):
                oo = struct.unpack_from(">H", inf_b, s + fi * 2)[0]
                if oo in harita:
                    struct.pack_into(">H", inf_b, s + fi * 2, harita[oo])
        yeni_str += b"\x00" * (-(8 + len(yeni_str)) & 31)
        str1_yeni = b"STR1" + struct.pack(">I", 8 + len(yeni_str)) + bytes(yeni_str)
        header = bytearray(bm[:0x20])
        core = bytes(header) + bytes(inf_b) + bm[dat:dat + dsz] + str1_yeni
        struct.pack_into(">I", header, 8, len(core))
        return bytes(header) + bytes(inf_b) + bm[dat:dat + dsz] + str1_yeni + bm[str1 + ssz:]
    assert esz == 20
    payload = bm[dat + 8:dat + dsz]
    core_eski = struct.unpack_from(">I", bm, 8)[0]
    if not dat + dsz <= core_eski <= len(bm):
        raise ValueError("BMG ana bölüm boyutu geçersiz")
    mid = bm[dat + dsz:core_eski]
    if mid and (mid[:4] != b"MID1" or struct.unpack_from(">I", mid, 4)[0] != len(mid)):
        raise ValueError("BMG MID1 bölümü geçersiz")
    trailing = bm[core_eski:]
    inf_b = bytearray(bm[inf:inf + inf_sz])
    yeni_pay = bytearray(b"\x00")   # offset 0 is reserved for an empty message
    offsets = {0: 0}
    for i in range(cnt):
        pos = 0x10 + i * esz
        off = struct.unpack_from(">I", inf_b, pos)[0]
        if off not in offsets:
            orig = read_message(payload, off)
            tr = tr_map.get(orig, orig)
            validate_translation(orig, tr)
            offsets[off] = len(yeni_pay)
            yeni_pay += tr + b"\x00"
        struct.pack_into(">I", inf_b, pos, offsets[off])
    yeni_pay += b"\x00" * (-(8 + len(yeni_pay)) & 31)
    dat1 = b"DAT1" + struct.pack(">I", 8 + len(yeni_pay)) + bytes(yeni_pay)
    header = bytearray(bm[:0x20])
    yeni_core = 0x20 + len(inf_b) + len(dat1) + len(mid)
    struct.pack_into(">I", header, 8, yeni_core)
    return bytes(header) + bytes(inf_b) + dat1 + mid + trailing


# ---------------------------------------------------------------- BFN font
class BFN:
    def __init__(self, b: bytes):
        self.b = bytearray(b)
        assert self.b[:8] == b"FONTbfn1"
        self.gly = self.b.find(b"GLY1")
        self.wid = self.b.find(b"WID1")
        assert self.gly > 0 and self.wid > 0
        g = self.gly
        (self.start, self.end, self.cw, self.ch, self.tsz, self.fmt,
         self.ncols, self.nrows, self.tw, self.th, self.pad) = struct.unpack_from(">HHHHIHHHHHH", self.b, g + 8)
        self.tex = g + 0x20
        self.wmin, self.wmax = struct.unpack_from(">HH", self.b, self.wid + 8)

    def _adr(self, gidx, x, y):
        sheet, rem = divmod(gidx, self.ncols * self.nrows)
        col, row = rem % self.ncols, rem // self.ncols
        x0, y0 = col * self.cw + x, row * self.ch + y
        tx, ty = x0 // 8, y0 // 8
        return self.tex + sheet * self.tsz + (ty * (self.tw // 8) + tx) * 32 + (y0 % 8) * 4 + (x0 % 8) // 2, x0 % 2

    def oku(self, gidx):
        m = [[0] * self.cw for _ in range(self.ch)]
        for y in range(self.ch):
            for x in range(self.cw):
                adr, alt = self._adr(gidx, x, y)
                byte = self.b[adr]
                m[y][x] = (byte & 0x0F) if alt else (byte >> 4)
        return m

    def yaz(self, gidx, m):
        for y in range(self.ch):
            for x in range(self.cw):
                adr, alt = self._adr(gidx, x, y)
                v = max(0, min(15, m[y][x]))
                byte = self.b[adr]
                self.b[adr] = ((byte & 0xF0) | v) if alt else ((byte & 0x0F) | (v << 4))

    def genislik_kopyala(self, hedef_gidx, kaynak_gidx):
        o = self.wid + 12 + 2 * hedef_gidx
        k = self.wid + 12 + 2 * kaynak_gidx
        self.b[o:o + 2] = self.b[k:k + 2]


def matris_bos(cw, ch):
    return [[0] * cw for _ in range(ch)]


def yapistir(dst, src, sol, ust, kirp=True):
    for y, row in enumerate(src):
        for x, v in enumerate(row):
            if not v: continue
            yy, xx = ust + y, sol + x
            if 0 <= yy < len(dst) and 0 <= xx < len(dst[0]):
                dst[yy][xx] = max(dst[yy][xx], v)


def bfn_turkce(bfn_bytes: bytes) -> bytes:
    f = BFN(bfn_bytes)
    cw, ch = f.cw, f.ch
    g = lambda chc: ord(chc) - 0x20
    base = {c: f.oku(g(c)) for c in "cCgGiIsS"}
    # nokta: i'nin gövdesinden üstteki nokta (satır 4..7, sütun 9..12)
    m_i = base["i"]
    nokta = [row[9:13] for row in m_i[4:8]]
    # ı: i'nin noktasızı
    mat_i_dotless = [row[:] for row in m_i]
    for y in range(0, 9):
        mat_i_dotless[y] = [0] * cw
    # İ: I gövdesi 1 satır aşağı + nokta en üstte
    mat_I_dot = matris_bos(cw, ch)
    yapistir(mat_I_dot, base["I"], 0, 1)
    yapistir(mat_I_dot, nokta, 10, 0)
    # breve (ğ/Ğ için)
    breve = [
        [10, 12, 0, 0, 0, 0, 12, 10],
        [10, 12, 10, 10, 10, 10, 12, 10],
        [8, 6, 10, 12, 12, 10, 6, 8],
    ]
    mat_g_breve = [row[:] for row in base["g"]]
    yapistir(mat_g_breve, breve, 8, 3)
    mat_G_breve = matris_bos(cw, ch)
    yapistir(mat_G_breve, base["G"], 0, 2)
    yapistir(mat_G_breve, breve, 7, 1)
    # çengel (ş/Ş için) - sentetik küçük kuyruk
    ced = [
        [0, 8, 12, 12, 10, 0],
        [0, 0, 9, 12, 10, 6],
    ]
    mat_s_ced = [row[:] for row in base["s"]]
    yapistir(mat_s_ced, ced, 8, 22)
    mat_S_ced = [row[:] for row in base["S"]]
    yapistir(mat_S_ced, ced, 8, 22)
    hedefler = [
        (0xA1, mat_g_breve, g("g")),
        (0xA2, mat_G_breve, g("G")),
        (0xA3, mat_i_dotless, g("i")),
        (0xA5, mat_I_dot, g("I")),
        (0xA6, mat_s_ced, g("s")),
        (0xA7, mat_S_ced, g("S")),
    ]
    for kod, mat, kaynak in hedefler:
        gidx = kod - 0x20
        f.yaz(gidx, mat)
        f.genislik_kopyala(gidx, kaynak)
    # reishotai'de özgün ç genişliği bozuk (23 piksel): c'ninkiyle değiştir
    f.genislik_kopyala(0xE7 - 0x20, g("c"))
    return bytes(f.b)


# ---------------------------------------------------------------- Ana
def main():
    csv_snapshot = CSV.read_bytes()
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    tr_map = {}
    for r in rows:
        en = disp_to_bytes(r["EN"], False)
        tr = disp_to_bytes(r["TR"], True)
        if en in tr_map:
            raise ValueError("CSV tekrar eden kaynak metin")
        validate_translation(en, tr)
        tr_map[en] = tr
    if set(tr_map) != set(source_data()):
        raise ValueError("CSV eksik veya fazla kaynak metin içeriyor")
    print(f"CSV: {len(rows)} satır, {len(tr_map)} benzersiz metin")
    tr_kontrol = {b for b in tr_map.values() if b.strip() and b != b""}
    kullanilan = set()
    for tr in tr_map.values():
        kullanilan.update(c for c in tr if c != 0x0A and 0x20 <= c < 0x7F)
    print("TR ASCII kullanılan özel: Türkçe kod baytları:", sorted(hex(TRMAP[c]) for c in TRMAP))

    # Capture existing outputs before building; do not delete or overwrite concurrent edits.
    existing = {x: x.read_bytes() for x in RI_KLASOR.rglob("*") if x.is_file()}
    outputs = {}

    # --- 10 Msguk arşivi
    msg_arcs = sorted((KAYNAK / "Msguk").glob("*.arc"))
    for arc in msg_arcs:
        raw = arc.read_bytes(); sik = raw[:4] == b"Yaz0"
        d = yaz0_ac(raw) if sik else raw
        _doff, _eabs, ents = rarc_ayir(d)
        repl = {}
        for e in ents:
            if e["idx"] == 0xFFFF or not e["name"].lower().endswith(".bmg"):
                continue
            yeni = bmg_yaz(e["data"], tr_map)
            repl[e["name"]] = yeni
        yeni_d = rarc_yenile(d, repl)
        out = yaz0_sik(yeni_d) if sik else yeni_d
        outputs[FILES / "res" / "Msguk" / arc.name] = out
        print(f"  Msguk/{arc.name}: {len(raw)} -> {len(out)} bayt ({len(repl)} bmg)")

    # --- Font arşivleri
    for arc_name, bfn_name in [("fontres.arc", "rodan_b_24_22.bfn"), ("rubyres.arc", "reishotai_24_22.bfn")]:
        arc = KAYNAK / "Fonteu" / arc_name
        raw = arc.read_bytes(); sik = raw[:4] == b"Yaz0"
        d = yaz0_ac(raw) if sik else raw
        _doff, _eabs, ents = rarc_ayir(d)
        e = next(x for x in ents if x["name"] == bfn_name)
        from font_assets import apply as apply_font_assets
        yeni_bfn = apply_font_assets(arc_name, e["data"], bfn_turkce(e["data"]))
        assert len(yeni_bfn) == len(e["data"])
        yeni_d = rarc_yenile(d, {bfn_name: yeni_bfn})
        out = yaz0_sik(yeni_d) if sik else yeni_d
        outputs[FILES / "res" / "Fonteu" / arc_name] = out
        print(f"  Fonteu/{arc_name}: {len(raw)} -> {len(out)} bayt ({bfn_name} güncellendi)")

    if any(x not in outputs for x in existing):
        raise ValueError("yama ağacında beklenmeyen dosya")
    if CSV.read_bytes() != csv_snapshot:
        raise RuntimeError("CSV üretim sırasında başka işlem tarafından değiştirildi")
    if {x: x.read_bytes() for x in RI_KLASOR.rglob("*") if x.is_file()} != existing:
        raise RuntimeError("yama üretim sırasında başka işlem tarafından değiştirildi")
    for dest, out in outputs.items():
        dest.parent.mkdir(parents=True, exist_ok=True)
        if existing.get(dest) != out:
            dest.write_bytes(out)

    riivolution_xml.uret(
        ID6, YAMA, "The Legend of Zelda: Twilight Princess Türkçe Yama",
        "Türkçe mesajlar (Msguk bmgres*.arc) + BFN fontlarında Türkçe glifler (ğ, Ğ, ı, İ, ş, Ş)",
    )
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs) / 1024 / 1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
