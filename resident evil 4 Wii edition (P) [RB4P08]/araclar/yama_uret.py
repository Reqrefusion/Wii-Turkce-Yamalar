#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Resident Evil 4: Wii Edition [RB4P08] Türkçe yama üreticisi.

Kapsam (RB4P08 PAL, SS/eng):
  - DATA/files/SS/eng/ss_cmmn.dat (67 dize; mağaza/ortak arayüz)
  - DATA/files/SS/eng/ss_file.dat (R6..R29 kaynaklarındaki 131 telsiz mesajı)
  - DATA/files/Font/*_p.fnt (12 font): 6 Türkçe glif (ğ Ğ ı İ ş Ş) eklendi.

Biçim notları:
  - SS .dat arşivi: BE u32 adet, 12 sıfır bayt, adet×u32 kaynak ofseti,
    adet×4 fourcc (FNT0/FNT\\0, MDT\\0 ...), 0x20 hizalanmış kaynak gövdeleri.
  - MDT kaynağı (tek dil): u32 sihir, u32 dize sayısı, u32 ofset[adet],
    ardından u16 BE belirteç dizileri. Dize 0x0000 ile başlar, 0x0001 ile biter.
    Karakter kodları: A-Z=0xA7..0xC0, a-z=0xC1..0xDA, 0-9=0x83..0x8C,
    boşluk=0x80, noktalama 0x8D..0x9F, ’=0x0123; ç/Ç=0x10F/0x110,
    ö/Ö=0xFE/0x104, ü/Ü=0xFF/0x105. Yeni Türkçe glif kodları:
    ğ=0x113, Ğ=0x114, ı=0x115, İ=0x116, ş=0x117, Ş=0x118.
  - FNT: 8×BE u32 başlık (0x20, aralık tablosu ofseti, ...), TPL (0x20'de,
    CI4 1024×H, palet TPL+0x20, pikseller TPL+0x60, 8×8 GX döşemeleri),
    aralık tablosu (kod 0x80'den itibaren 2 bayt: sol boşluk, sağ sınır).
    Yeni glifler esc/yeni kod hücrelerine mevcut Türkçe olmayan gliflerin
    (þ Þ š Š ß ð) üzerine yazılır ve tablo değerleri temel harften kopyalanır.

Çıktı: yama/riivolution/RB4P08/files/... + yama/riivolution/RB4P08.xml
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
import strap
import home_menu
import wpad
import ss_raster
import ss_inventory
import extra_native
import evd_native
import das_native

ID6 = "RB4P08"
KAYNAK_DIZIN = os.environ.get("RB4P08_SOURCE")
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6 / "kaynak"
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama" / "riivolution" / ID6
HEDEF_FILES = YAMA / "files" / "DATA" / "files"

# ---------------------------------------------------------------- karakter tablosu
CM = {0x80: ' ', 0x81: '▶', 0x82: '▼', 0x8d: ':', 0x8e: '%', 0x8f: '&', 0x90: '+', 0x91: '-',
      0x92: '/', 0x93: '=', 0x94: ',', 0x95: '.', 0x96: '•', 0x97: '…', 0x98: '(', 0x99: ')',
      0x9a: '!', 0x9b: '?', 0x9c: '“', 0x9d: '”', 0x9e: '~', 0x9f: '★',
      0x123: '’', 0x10f: 'ç', 0x110: 'Ç', 0x104: 'Ö', 0x105: 'Ü', 0xfe: 'ö', 0xff: 'ü',
      0x113: 'ğ', 0x114: 'Ğ', 0x115: 'ı', 0x116: 'İ', 0x117: 'ş', 0x118: 'Ş'}
for _i, _c in enumerate('0123456789'):
    CM[0x83 + _i] = _c
for _i in range(26):
    CM[0xa7 + _i] = chr(65 + _i)
    CM[0xc1 + _i] = chr(97 + _i)
CM.update({0xdb: 'â', 0xdc: 'ê', 0xdd: 'î', 0xde: 'ô', 0xdf: 'û', 0xe0: 'Ä', 0xe1: 'Ë', 0xe2: 'Î',
           0xe3: 'Ô', 0xe4: 'Ü', 0xe5: 'à', 0xe6: 'è', 0xe7: 'ì', 0xe8: 'ò', 0xe9: 'ù',
           0xea: 'Â', 0xeb: 'Ê', 0xec: 'Î', 0xed: 'Ô', 0xee: 'Û',
           0xf0: 'é', 0xf1: 'í', 0xf2: 'ó', 0xf3: 'ú', 0xf4: 'ý', 0xf5: 'Á', 0xf6: 'É',
           0xf7: 'Í', 0xf8: 'Ó', 0xf9: 'Ú', 0xfa: 'Ý', 0xfb: 'ä', 0xfc: 'ë', 0xfd: 'ï',
           0xfe: 'ö', 0xff: 'ü'})
KOD = {v: k for k, v in CM.items()}
KOD.update({"ö": 0xfe, "ü": 0xff, "Ö": 0x104, "Ü": 0x105, "ç": 0x10f, "Ç": 0x110})
KOD["'"] = 0x123
CTRL = {2, 5, 6, 9, 11, 12, 13, 15, 17, 18}
TOKRE = re.compile(r'\{([0-9a-fA-F]{1,4})(?::([0-9a-fA-F]{1,4}))?\}')


def kaynak_bul() -> Path:
    if KAYNAK_DIZIN:
        p = Path(KAYNAK_DIZIN)
        return p / "DATA" if (p / "DATA").is_dir() else p
    adaylar = [GECICI / "DATA", Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak" / "DATA"]
    for p in adaylar:
        if (p / "files" / "SS" / "eng" / "ss_file.dat").is_file():
            return p
    raise SystemExit("HATA: RB4P08 kaynak dizini bulunamadı (RB4P08_SOURCE veya %%TEMP%%\\opencode\\wii\\RB4P08\\kaynak)")


def metin_coz(d: bytes, o: int, c: int) -> list[str]:
    so = struct.unpack_from(">%dI" % c, d, o + 8)
    out = []
    for si in range(c):
        s = o + so[si]
        e = min(o + (so[si + 1] if si + 1 < c else len(d)), len(d))
        vals = struct.unpack_from(">%dH" % ((e - s) // 2), d, s)
        t = []
        j = 0
        while j < len(vals):
            v = vals[j]
            if v == 0:
                j += 1
                continue
            if v == 1:
                break
            if v in CTRL and j + 1 < len(vals):
                t.append("{%02x:%02x}" % (v, vals[j + 1]))
                j += 2
                continue
            if v < 0x20:
                t.append("{%02x}" % v)
            elif v in CM:
                t.append(CM[v])
            else:
                t.append("<U+%04X>" % v)
            j += 1
        out.append("".join(t))
    return out


def metin_kodla(s: str) -> bytes:
    """CSV'deki TR/EN gösterimini MDT u16 BE dizisine çevirir."""
    out = bytearray()
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == '{':
            m = TOKRE.match(s, i)
            if not m:
                raise ValueError("geçersiz belirteç: %r" % s[i:i + 12])
            out += struct.pack(">H", int(m.group(1), 16))
            if m.group(2) is not None:
                out += struct.pack(">H", int(m.group(2), 16))
            i = m.end()
            continue
        if ch not in KOD:
            raise ValueError("kodlanamayan karakter %r (U+%04X) konum %d" % (ch, ord(ch), i))
        out += struct.pack(">H", KOD[ch])
        i += 1
    return bytes(out)


def mdt_uret(magic: int, dizeler: list[str]) -> bytes:
    c = len(dizeler)
    govde = bytearray()
    ofsetler = []
    ilk = 8 + 4 * c
    for s in dizeler:
        ofsetler.append(ilk + len(govde))
        govde += struct.pack(">H", 0)
        govde += metin_kodla(s)
        govde += struct.pack(">H", 1)
    return struct.pack(">II", magic, c) + struct.pack(">%dI" % c, *ofsetler) + bytes(govde)


# ---------------------------------------------------------------- .dat arşivi
def dat_coz(b: bytes):
    (n,) = struct.unpack_from(">I", b, 0)
    offs = struct.unpack_from(">%dI" % n, b, 0x10)
    fcc = [b[0x10 + 4 * n + 4 * i:0x10 + 4 * n + 4 * (i + 1)] for i in range(n)]
    res = [b[offs[i]: (offs[i + 1] if i + 1 < n else len(b))] for i in range(n)]
    return n, fcc, res


def dat_yaz(fcc, res) -> bytes:
    n = len(fcc)
    hdr = bytearray(struct.pack(">I", n) + b"\0" * 12)
    poz = (0x10 + 8 * n + 0x1F) & ~0x1F
    offs = []
    for r in res:
        offs.append(poz)
        poz = (poz + len(r) + 0x1F) & ~0x1F
    hdr += struct.pack(">%dI" % n, *offs)
    hdr += b"".join(fcc)
    out = bytearray(hdr)
    for i, r in enumerate(res):
        if len(out) < offs[i]:
            out += b"\0" * (offs[i] - len(out))
        out += r
        if i + 1 < n:
            out += b"\0" * (offs[i + 1] - len(out))
    return bytes(out)


# ---------------------------------------------------------------- FNT / TPL
YENI_KODLAR = [(0x113, "ğ", 0xc7, "g"), (0x114, "Ğ", 0xad, "G"), (0x115, "ı", 0xc9, "i"),
               (0x116, "İ", 0xaf, "I"), (0x117, "ş", 0xd3, "s"), (0x118, "Ş", 0xb9, "S")]


class Font:
    def __init__(self, b: bytes):
        self.b = bytearray(b)
        h = struct.unpack_from(">8I", self.b, 0)
        self.hdr = h
        self.taboff = h[1]
        self.t = 0x20
        assert struct.unpack_from(">I", self.b, self.t)[0] == 0x20AF30, "TPL sihri yok"
        ih = struct.unpack_from(">I", self.b, self.t + 0x0c)[0]
        self.H, self.W = struct.unpack_from(">HH", self.b, self.t + ih)
        self.pix = self.t + 0x60
        self.ntx = self.W // 8
        self.enty = (len(self.b) - self.taboff) // 2

    def _adr(self, x, y):
        tx, ty = x // 8, y // 8
        return self.pix + (ty * self.ntx + tx) * 32 + (y % 8) * 4 + (x % 8) // 2

    def cell(self, code):
        idx = code - 0x80
        gx, gy = (idx % 32) * 32, (idx // 32) * 32
        g = [[0] * 32 for _ in range(32)]
        for y in range(32):
            for x in range(32):
                v = self.b[self._adr(gx + x, gy + y)]
                g[y][x] = (v >> 4) if (x & 1) == 0 else (v & 15)
        return g

    def set_cell(self, code, g):
        idx = code - 0x80
        gx, gy = (idx % 32) * 32, (idx // 32) * 32
        for y in range(32):
            for x in range(32):
                a = self._adr(gx + x, gy + y)
                cur = self.b[a]
                nib = g[y][x] & 15
                self.b[a] = ((nib << 4) | (cur & 15)) if (x & 1) == 0 else ((cur & 0xF0) | nib)

    def spacing(self, code):
        return struct.unpack_from(">BB", self.b, self.taboff + 2 * (code - 0x80))

    def set_spacing(self, code, pair):
        struct.pack_into(">BB", self.b, self.taboff + 2 * (code - 0x80), *pair)


def temizle(g):
    for y in range(32):
        for x in list(range(4)) + list(range(28, 32)):
            g[y][x] = 0
    return g


def kaydir(g, dy):
    out = [[0] * 32 for _ in range(32)]
    for y in range(32):
        for x in range(32):
            yy = y + dy
            if 0 <= yy < 32:
                out[yy][x] = g[y][x]
    return out


def nokta(g, x, y, v=12):
    if 0 <= x < 32 and 0 <= y < 32:
        g[y][x] = max(g[y][x], v)


def breve(g, cy, cx=19, yari=5):
    """˘: uçları yukarı, ortası aşağı kavis."""
    for i in range(-yari, yari + 1):
        x = cx + i
        dy = int(round((1.0 - (i / float(yari)) ** 2) * 2.0))
        for k in range(-1, 2):
            if 0 <= x + 0 < 32 and 0 <= x + k < 32 and 0 <= cy + dy + k < 32:
                g[cy + dy + k][x] = max(g[cy + dy + k][x], 12 if k == 0 else 6)


def cedilla(g, kaynak_g, src_rows, dst_shift):
    """kaynak_g'nin verilen satır aralığını hedef glife kopyalar (x aynı)."""
    for y in range(src_rows[0], min(src_rows[1] + 1, 32)):
        for x in range(32):
            if kaynak_g[y][x]:
                yy = y + dst_shift
                if 0 <= yy < 32:
                    g[yy][x] = max(g[yy][x], kaynak_g[y][x])


def font_yamala(b: bytes) -> bytes:
    from native_assets import font_apply
    return font_apply(b)

def font_yamala_procedural(b: bytes) -> bytes:
    f = Font(b)
    for code, _ch, base, _bn in YENI_KODLAR:
        assert code - 0x80 < f.enty, "kod aralık dışı %04x" % code
        g = temizle(f.cell(base))
        if code == 0x113:  # ğ = g + breve
            g = kaydir(g, 1)
            breve(g, 2, 19, 5)
        elif code == 0x114:  # Ğ = G (2 px yukarı) + breve
            g = kaydir(g, -2)
            breve(g, 1, 19, 6)
        elif code == 0x115:  # ı = i'nin noktası silinmiş hâli
            for y in range(0, 13):
                for x in range(32):
                    g[y][x] = 0
            g = kaydir(g, 1)
        elif code == 0x116:  # İ = I + nokta
            for y in range(1, 5):
                for x in range(19, 23):
                    g[y][x] = 12 if (y in (2, 3) and x in (20, 21)) else 6
        elif code == 0x117:  # ş = s + çengel (ç'den)
            cg = f.cell(0x10f)
            cedilla(g, cg, (25, 30), 2)
        elif code == 0x118:  # Ş = S (4 px yukarı) + çengel (Ç'den)
            g = kaydir(g, -4)
            cg = f.cell(0x110)
            cedilla(g, cg, (23, 30), 0)
        f.set_cell(code, g)
        f.set_spacing(code, f.spacing(base))
    return bytes(f.b)


def uret():
    kay = kaynak_bul()
    ss = kay / "files" / "SS" / "eng"
    satirlar = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
    gruplar = {}
    for r in satirlar:
        gruplar.setdefault((r["Dosya"], int(r["Kaynak"])), {})[int(r["Sira"])] = r
    gruplar = {k: [v[i] for i in sorted(v)] for k, v in gruplar.items()}

    # ---- SS/eng .dat dosyaları
    dosyalar = sorted(set(k[0] for k in gruplar))
    for ad in dosyalar:
        src = ss / ad
        n, fcc, res = dat_coz(src.read_bytes())
        for (dosya, ri), rows in sorted(gruplar.items()):
            if dosya != ad:
                continue
            if fcc[ri] != b"MDT\0":
                raise ValueError("%s[%d] MDT değil" % (ad, ri))
            rb = res[ri]
            magic, c = struct.unpack_from(">II", rb, 0)
            if c != len(rows):
                raise ValueError("%s[%d] dize sayısı uyuşmuyor: %d != %d" % (ad, ri, c, len(rows)))
            eski = metin_coz(rb, 0, c)
            for j, r in enumerate(rows):
                if eski[j] != r["EN"]:
                    raise ValueError("%s[%d][%d] EN uyuşmuyor: %r != %r" % (ad, ri, j, eski[j], r["EN"]))
            tr = [r["TR"].rstrip() for r in rows]
            yeni = mdt_uret(magic, tr)
            res[ri] = yeni
            print("  %s[%d]: %d dize, MDT %d -> %d bayt" % (ad, ri, c, len(rb), len(yeni)))
        out = HEDEF_FILES / "SS" / "eng" / ad
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(dat_yaz(fcc, res))
        print("Yazıldı: %s (%d bayt)" % (out, out.stat().st_size))

    extra_native.build_extra(sys.modules[__name__], kay, OYUN)
    ss_inventory.build(sys.modules[__name__],kay,OYUN)

    # ---- _p fontları
    font_dir = kay / "files" / "Font"
    for p in sorted(font_dir.glob("*_p.fnt")):
        yeni = font_yamala(p.read_bytes())
        out = HEDEF_FILES / "Font" / p.name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(yeni)
        print("Font: %s (%d bayt)" % (p.name, len(yeni)))

    out=HEDEF_FILES/strap.PATH
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(strap.build(OYUN,kay/"files"/strap.PATH))
    evd_native.build(sys.modules[__name__], kay, OYUN)
    das_native.build(sys.modules[__name__], kay, OYUN)
    home_menu.build_home(OYUN)
    (HEDEF_FILES/wpad.PATH).write_bytes(wpad.build((home_menu.source_dir()/"wpad_eng.tpl").read_bytes()))
    ss_raster.build(sys.modules[__name__],kay,OYUN)
    xml = evd_native.emit_xml(sys.modules[__name__])
    print("XML:", xml)


def check_exact():
    from unittest.mock import patch
    seen={}
    original=Path.read_bytes
    def read_file(self):return seen[self] if self in seen else original(self)
    def save_file(self,data):seen[self]=bytes(data);return len(data)
    with patch.object(Path,'read_bytes',read_file),patch.object(Path,'write_bytes',save_file),patch.object(Path,'mkdir',lambda *a,**kw:None):uret()
    expected=set(p for p in YAMA.rglob('*') if p.is_file())|{YAMA.parent/(ID6+'.xml')}
    assert set(seen)==expected,(set(seen)-expected,expected-set(seen))
    for p,b in seen.items():
        old=original(p)
        if p.suffix=='.xml' and b'\r\n' in old:b=b.replace(b'\n',b'\r\n')
        assert old==b,p
    print('URETIM HATA 0',len(seen)-1,'payloads and XML byte-exact')
if __name__ == "__main__":
    if '--check' in sys.argv:check_exact()
    else:uret()
