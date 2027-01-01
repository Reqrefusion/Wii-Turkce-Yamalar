#!/usr/bin/env python3
"""BRFNT yazı tiplerine Türkçe glifler (ğ, Ğ, ı, İ, ş, Ş) ekler.

Yöntem: dosya boyutunu büyütmeden, oyunda kullanılmayan 6 glif yuvasını
yeniden kullanır; glif bitkilerini mevcut harflerden türetir
(i -> ı, I + nokta -> İ, g/G + breve -> ğ/Ğ, s/S + çengel -> ş/Ş), metrikleri
CWDH'ye yazar ve CMAP tarama (method 2) tablosundaki kullanılmayan 6 kaydı
Türkçe karakterlere yönlendirir. Böylece dosya boyutu değişmez.

Desteklenen doku biçimleri: TGLP fmt 0 (I4) ve fmt 2 (IA4).

Kullanım:
    python araclar/brfnt_tr.py --girdi text_box01.arc.lz --cikti text_box01_tr.arc.lz
    python araclar/brfnt_tr.py --girdi CommonEBOLP.brfnt --cikti CommonEBOLP_tr.brfnt --kullanilan-metin kullanilan.txt
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "msbt"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brfnt_kapsama as BK  # noqa: E402
import lz77  # noqa: E402

# Türkçe hedef harf -> kaynak harf (bitki türetme)
KAYNAK = {"\u011f": "g", "\u011e": "G", "\u0131": "i", "\u0130": "I", "\u015f": "s", "\u015e": "S"}
HEDEFLER = list(KAYNAK.keys())


class Font:
    def __init__(self, arc_veri: bytes):
        self.arc = bytearray(arc_veri)
        self.off = self.arc.find(b"RFNT")
        if self.off < 0:
            raise ValueError("RFNT bulunamadı")
        boyut = struct.unpack_from(">I", self.arc, self.off + 8)[0]
        self.font_boyutu = boyut
        self.f = bytearray(self.arc[self.off : self.off + boyut])
        self.bl = BK.bloklar(bytes(self.f))
        self.cmap = BK.cmap_oku(bytes(self.f), self.bl)
        self.tglp = next(o for t, o, b in self.bl if t == "TGLP")
        self.cwdh = next(o for t, o, b in self.bl if t == "CWDH")
        t = self.tglp
        self.cw, self.ch, self.baseline, self.maxcw = struct.unpack_from(">BBBB", self.f, t + 8)
        self.sheet_size = struct.unpack_from(">I", self.f, t + 12)[0]
        self.sheets, self.fmt, self.rows, self.cols, self.tw, self.th, self.ptr = struct.unpack_from(
            ">HHHHHHI", self.f, t + 16
        )
        if self.fmt not in (0, 1, 2, 3):
            raise ValueError(f"Yalnız I4 (0), I8 (1), IA4 (2) ve IA8 (3) destekleniyor, bulunan {self.fmt}")
        self.per = self.rows * self.cols
        self.tex = bytearray(self.f[self.ptr : self.ptr + self.sheet_size * self.sheets])
        self.cwdh_veri = self.cwdh + 16
        self.cmap_bloklari = [(o, b) for t, o, b in self.bl if t == "CMAP"]

    # --- GX dokusu (I4 / IA4) ---------------------------------------------------
    def _adres(self, x: int, y: int, sheet: int) -> tuple[int, int]:
        """(bayt adresi, I4 için hangi nibble: 0=üst, 1=alt) döndürür."""
        tx, ty = x // 8, y // 8
        fx, fy = x % 8, y % 8
        if self.fmt == 0:  # I4: 8x8 tile, 32 bayt, satır başına 4 bayt
            return sheet * self.sheet_size + (ty * (self.tw // 8) + tx) * 32 + fy * 4 + fx // 2, fx % 2
        if self.fmt == 1:  # I8: 8x4 tile, 32 bayt, piksel başına 1 bayt
            return sheet * self.sheet_size + ((y // 4) * (self.tw // 8) + x // 8) * 32 + (y % 4) * 8 + x % 8, 0
        if self.fmt == 3:  # IA8: 4x4 tile, 32 bayt, piksel başına 2 bayt (I, A)
            return sheet * self.sheet_size + ((y // 4) * (self.tw // 4) + x // 4) * 32 + (y % 4) * 8 + (x % 4) * 2, 0
        # IA4: 4 satırlık gruplar, her grupta 8 piksel genişliğinde bloklar; bayt başına 1 piksel
        y_step = (y // 4) * (self.tw // 8) + x // 8
        return sheet * self.sheet_size + (4 * y_step + (y % 4)) * 8 + fx, 0

    def _px(self, x: int, y: int, sheet: int) -> int:
        adres, alt = self._adres(x, y, sheet)
        b = self.tex[adres]
        if self.fmt == 0:
            return (b & 0x0F) if alt else (b >> 4)
        if self.fmt == 1:
            return b >> 4
        # IA4 ve IA8: üst nibble yoğunluk
        return b >> 4

    def _px_yaz(self, x: int, y: int, sheet: int, v: int) -> None:
        adres, alt = self._adres(x, y, sheet)
        v &= 0x0F
        if self.fmt == 2:  # IA4: hem alfa hem parlaklık nibble'ına yaz
            self.tex[adres] = (v << 4) | v
            return
        if self.fmt == 1:  # I8: 4 bit -> 8 bit ölçekle
            self.tex[adres] = v * 17
            return
        if self.fmt == 3:  # IA8: I ve A baytlarını birlikte yaz
            self.tex[adres] = v * 17
            self.tex[adres + 1] = v * 17
            return
        b = self.tex[adres]
        if alt:
            b = (b & 0xF0) | v
        else:
            b = (b & 0x0F) | (v << 4)
        self.tex[adres] = b

    def hucre(self, gid: int) -> tuple[int, int, int]:
        sheet, rem = divmod(gid, self.per)
        col, row = rem % self.rows, rem // self.rows
        return sheet, 1 + col * (self.cw + 1), 1 + row * (self.ch + 1)

    def matris(self, gid: int) -> list[list[int]]:
        sheet, x0, y0 = self.hucre(gid)
        return [[self._px(x0 + x, y0 + y, sheet) for x in range(self.cw)] for y in range(self.ch)]

    def matris_yaz(self, gid: int, mat: list[list[int]]) -> None:
        sheet, x0, y0 = self.hucre(gid)
        for y in range(self.ch):
            for x in range(self.cw):
                self._px_yaz(x0 + x, y0 + y, sheet, mat[y][x])

    def metrik(self, gid: int) -> tuple[int, int, int]:
        return struct.unpack_from(">bBB", self.f, self.cwdh_veri + gid * 3)

    def metrik_yaz(self, gid: int, m: tuple[int, int, int]) -> None:
        struct.pack_into(">bBB", self.f, self.cwdh_veri + gid * 3, *m)

    def gid(self, ch: str) -> int:
        g = self.cmap.get(ord(ch))
        if g is None:
            raise ValueError(f"Kaynak glif yok: {ch!r}")
        return g


# --- Matris yardımcıları -------------------------------------------------------

def bbox(mat: list[list[int]]) -> tuple[int, int, int, int]:
    ys = [y for y, row in enumerate(mat) if any(row)]
    xs = [x for row in mat for x, v in enumerate(row) if v]
    return min(xs), min(ys), max(xs), max(ys)


def kirp(mat: list[list[int]], kutu: tuple[int, int, int, int]) -> list[list[int]]:
    x0, y0, x1, y1 = kutu
    return [[mat[y][x] for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)]


def kaydir(mat: list[list[int]], dx: int, dy: int, w: int, h: int) -> list[list[int]]:
    yeni = [[0] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            v = mat[y][x]
            if v:
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w:
                    yeni[yy][xx] = max(yeni[yy][xx], v)
    return yeni


def yerlestir(dst: list[list[int]], parca: list[list[int]], sol: int, ust: int) -> None:
    for y, row in enumerate(parca):
        for x, v in enumerate(row):
            if not v:
                continue
            yy, xx = ust + y, sol + x
            if 0 <= yy < len(dst) and 0 <= xx < len(dst[0]):
                dst[yy][xx] = max(dst[yy][xx], v)


def breve(w: int, h: int) -> list[list[int]]:
    """Kase biçimli kısa (breve) işareti: uçlar yukarıda, orta aşağıda."""
    w = max(w, 5)
    h = max(h, 3)
    kalinlik = max(2, round(h * 0.55))
    mat = [[0] * w for _ in range(h)]
    yarim = (w - 1) / 2
    for x in range(w):
        t = ((x - yarim) / yarim) ** 2
        y0 = round((1 - t) * (h - kalinlik))
        for k in range(kalinlik):
            yy = y0 + k
            if 0 <= yy < h:
                mat[yy][x] = 14 if 0 < x < w - 1 else 11
    return mat


def glyph_planes(f, gid):
    """Read real intensity/alpha separately for IA4 or IA8 glyphs."""
    high=f.matris(gid)
    if f.fmt not in (2,3):
        return [high]
    sheet,x0,y0=f.hucre(gid)
    low=[]
    for y in range(f.ch):
        row=[]
        for x in range(f.cw):
            a=f._adres(x0+x,y0+y,sheet)[0]
            row.append((f.tex[a]&15) if f.fmt==2 else (f.tex[a+1]>>4))
        low.append(row)
    return [high,low]


def write_planes(f,gid,planes):
    f.matris_yaz(gid,planes[0])
    if f.fmt not in (2,3):return
    sheet,x0,y0=f.hucre(gid)
    for y in range(f.ch):
        for x in range(f.cw):
            a=f._adres(x0+x,y0+y,sheet)[0]
            if f.fmt==2:f.tex[a]=(planes[0][y][x]<<4)|planes[1][y][x]
            else:
                f.tex[a]=planes[0][y][x]*17
                f.tex[a+1]=planes[1][y][x]*17


def dot_split(f):
    planes=glyph_planes(f,f.gid("i"))
    core=planes[-1]
    bb=bbox(core)
    if bb is None:raise ValueError("i glyph is empty")
    # Determine x-height from 'o', then find the narrowest connector near
    # the expected dot-to-stem boundary. Fully separated glyphs naturally
    # choose the blank row; outlined styles may have a weak bridge.
    xheight=bbox(glyph_planes(f,f.gid("o"))[-1])[1]
    lo=max(bb[1]+1,xheight-round(f.ch*.10))
    hi=min(bb[3]-1,xheight+round(f.ch*.13))
    if lo>hi:
        lo,hi=bb[1]+1,bb[3]-1
    if lo>hi:raise ValueError("Cannot distinguish dot and stem")
    split=min(range(lo,hi+1),key=lambda y:(sum(core[y]),abs(y-xheight)))
    mark=[plane[:split] for plane in planes]
    united=[[max(plane[y][x] for plane in mark) for x in range(f.cw)] for y in range(split)]
    box=bbox(united)
    if box is None:raise ValueError("i dot is empty")
    mark=[kirp(plane,box) for plane in mark]
    stem=[[[0]*f.cw if y<split else row[:] for y,row in enumerate(plane)] for plane in planes]
    if not any(any(row) for row in stem[-1]):raise ValueError("i stem is empty")
    return mark,stem


def nokta_maskesi(f: Font) -> list[list[int]]:
    mat = f.matris(f.gid("i"))
    ust = next((y for y in range(f.ch) if any(mat[y])), None)
    if ust is None:
        raise ValueError("i glifi boş")
    alt = ust
    while alt < f.ch and any(mat[alt]):
        alt += 1
    parca = mat[ust:alt]
    return kirp(parca, bbox(parca))


def sentetik_cengel(f: Font) -> list[list[int]]:
    """ç glifi olmayan fontlarda küçük çengel (cedilla) kancası üretir."""
    w = max(4, round(f.cw * 0.34))
    h = max(4, round(f.ch * 0.15))
    mat = [[0] * w for _ in range(h)]
    for y in range(h):
        t = y / (h - 1) if h > 1 else 0
        x = round((w - 1) * (0.60 - 0.35 * t))
        x = max(0, min(w - 1, x))
        mat[y][x] = 14
        if y >= h - 2:
            if x - 1 >= 0:
                mat[y][x - 1] = 14
    return mat


def cengel_maskesi(f: Font) -> list[list[int]]:
    """'ç' glifinin 'c' gövdesinin altında kalan çengel (cedilla) kuyruğunu çıkarır."""
    if ord("c") not in f.cmap or ord("ç") not in f.cmap:
        return sentetik_cengel(f)
    c = f.matris(f.gid("c"))
    cc = f.matris(f.gid("ç"))
    alt = bbox(c)[3] + 1
    if alt < f.ch and any(any(row) for row in cc[alt:]):
        parca = cc[alt:]
        return kirp(parca, bbox(parca))
    # yedek: piksel farkı
    fark = [[(cc[y][x] if c[y][x] == 0 and cc[y][x] else 0) for x in range(f.cw)] for y in range(f.ch)]
    if not any(any(r) for r in fark):
        return sentetik_cengel(f)
    return kirp(fark, bbox(fark))


def noktasiz(mat: list[list[int]], f: Font) -> list[list[int]]:
    yeni = [row[:] for row in mat]
    ust = next(y for y in range(f.ch) if any(yeni[y]))
    alt = ust
    # önce noktanın zayıf başlangıcı, sonra güçlü çekirdeği, sonra ayırıcı boşluk,
    # ardından gövdenin güçlü satırları gelir; gövde başlangıcına kadar temizle
    while alt < f.ch and max(yeni[alt]) < 8:
        alt += 1
    while alt < f.ch and max(yeni[alt]) >= 8:
        alt += 1
    while alt < f.ch and max(yeni[alt]) < 8:
        alt += 1
    if alt >= f.ch:
        # nokta gövdeden ayrı değil (fontta zaten noktasız i) -> olduğu gibi bırak
        return yeni
    for k in range(ust, alt):
        yeni[k] = [0] * f.cw
    return yeni


def nokta_ekle(mat: list[list[int]], nokta: list[list[int]], f: Font) -> list[list[int]]:
    x0, y0, x1, y1 = bbox(mat)
    ret = [row[:] for row in mat]
    w, h = len(nokta[0]), len(nokta)
    merkez = (x0 + x1) // 2
    sol = merkez - w // 2 + (1 if (x1 - x0 + 1) % 2 == 0 else 0)
    ust = None
    for bosluk in (2, 1, 0):
        if y0 - bosluk - h >= 0:
            ust = y0 - bosluk - h
            break
    if ust is None:
        ust = y0 - h
        kay = -ust
        ret = kaydir(ret, 0, kay, f.cw, f.ch)
        ust += kay
    yerlestir(ret, nokta, sol, ust)
    return ret


def breve_ekle(mat: list[list[int]], brv: list[list[int]], f: Font) -> list[list[int]]:
    x0, y0, x1, y1 = bbox(mat)
    ret = [row[:] for row in mat]
    w, h = len(brv[0]), len(brv)
    merkez = (x0 + x1) // 2
    sol = merkez - w // 2 + (1 if (x1 - x0 + 1) % 2 == 0 else 0)
    ust = y0 - 1 - h
    if ust < 0:
        kay = -ust
        ret = kaydir(ret, 0, kay, f.cw, f.ch)
        ust += kay
    yerlestir(ret, brv, sol, ust)
    return ret


def cengel_ekle(mat: list[list[int]], cgl: list[list[int]], f: Font) -> list[list[int]]:
    x0, y0, x1, y1 = bbox(mat)
    ret = [row[:] for row in mat]
    w, h = len(cgl[0]), len(cgl)
    merkez = (x0 + x1 + 1) // 2
    sol = merkez - w // 2
    ust = y1 + 1  # gövdenin hemen altına yapıştır
    yerlestir(ret, cgl, sol, ust)
    return ret


def _attach_planes(f, base, mark, bottom=False):
    x0,y0,x1,y1=bbox(base[0])
    w,h=len(mark[0][0]),len(mark[0])
    left=max(0,min(f.cw-w,(x0+x1+1-w)//2))
    if bottom:
        top=y1+1;shift=min(0,f.ch-top-h)
    else:
        top=y0-h-1;shift=max(0,-top)
    new=[kaydir(plane,0,shift,f.cw,f.ch) for plane in base]
    for plane,part in zip(new,mark):yerlestir(plane,part,left,top+shift)
    return new


def _legacy_turkce_glifler(f: Font) -> dict[str, list[list[int]]]:
    nokta = nokta_maskesi(f)
    cengel = cengel_maskesi(f)
    g_mat = f.matris(f.gid("g"))
    G_mat = f.matris(f.gid("G"))
    s_mat = f.matris(f.gid("s"))
    S_mat = f.matris(f.gid("S"))

    def gen(mat):
        bb = bbox(mat)
        return bb[2] - bb[0] + 1

    brv_k = breve(max(5, round(gen(g_mat) * 0.50)), max(3, round(f.ch * 0.115)))
    brv_b = breve(max(5, round(gen(G_mat) * 0.45)), max(3, round(f.ch * 0.115)))
    return {
        "\u011f": breve_ekle(g_mat, brv_k, f),
        "\u011e": breve_ekle(G_mat, brv_b, f),
        "\u0131": noktasiz(f.matris(f.gid("i")), f),
        "\u0130": nokta_ekle(f.matris(f.gid("I")), nokta, f),
        "\u015f": cengel_ekle(s_mat, cengel, f),
        "\u015e": cengel_ekle(S_mat, cengel, f),
    }


def turkce_glif_planes(f):
    if f.fmt not in (2,3) and all(ord(c) in f.cmap for c in "gGiIsS"):
        old=_legacy_turkce_glifler(f)
        mask=nokta_maskesi(f)
        ib=bbox(f.matris(f.gid("i")))
        if len(mask)<=max(2,round((ib[3]-ib[1]+1)*.55)) and all(
                any(any(row) for row in old[c]) and old[c]!=f.matris(f.gid(KAYNAK[c])) for c in HEDEFLER):
            return {c:[mat] for c,mat in old.items()}
    dot,stem=dot_split(f)
    out={}
    for target,source in KAYNAK.items():
        if ord(source) not in f.cmap:
            continue  # büyük harfi olmayan font: karşılığı da gerekmez
        if target=="ı":
            out[target]=stem
            continue
        base=glyph_planes(f,f.gid(source))
        if target=="İ":mark=dot
        elif target in "ğĞ":
            box=bbox(base[0])
            mask=breve(max(5,round((box[2]-box[0]+1)*.48)),max(3,round(f.ch*.115)))
            mark=[mask for _ in base]
        else:
            mask=cengel_maskesi(f)
            mark=[mask for _ in base]
        out[target]=_attach_planes(f,base,mark,bottom=target in "şŞ")
    return out


def turkce_glifler(f: Font) -> dict[str, list[list[int]]]:
    return {c:planes[0] for c,planes in turkce_glif_planes(f).items()}


def _donor_sec(f: Font, kullanilan: set[str], kaynak_gidler: set[int], hedefler=None) -> dict[str, int]:
    """Prefer unused glyph cells; only reuse mapped cells with no needed aliases."""
    hedefler = list(HEDEFLER if hedefler is None else hedefler)
    used = {ord(k) if isinstance(k, str) else k for k in kullanilan}
    used.update(range(0x20, 0x7f))
    used.update(map(ord, "çÇğĞıİöÖşŞüÜ"))
    by_gid = {}
    for kod, gid in f.cmap.items():
        by_gid.setdefault(gid, []).append(kod)
    first, last = struct.unpack_from(">HH", f.f, f.cwdh + 8)
    last = min(last, f.per * f.sheets - 1)
    candidates = []
    for gid in range(first, last + 1):
        if gid in kaynak_gidler:
            continue
        codes = by_gid.get(gid, [])
        if any(k in used for k in codes):
            continue
        risk = -1 if not codes else min(0 if k >= 0x3000 else (1 if k >= 0x200 else 2) for k in codes)
        candidates.append((risk, gid))
    candidates.sort()
    if len(candidates) < len(hedefler):
        raise ValueError(f"Yeterli kullanılmayan donor glif yok ({len(candidates)})")
    return {tr: gid for tr, (_, gid) in zip(hedefler, candidates)}


def _scan_blok_bul(f: Font) -> tuple[int, int]:
    o = b = None
    for oo, bb in f.cmap_bloklari:
        _, _, yontem, _ = struct.unpack_from(">HHHH", f.f, oo + 8)
        if yontem == 2:
            o, b = oo, bb
    if o is None:
        raise ValueError("CMAP tarama (method 2) bloğu yok")
    return o, b


def _scan_records(f, off, size):
    count = struct.unpack_from(">H", f.f, off + 20)[0]
    if size < 22 or 22 + 4 * count > size:
        raise ValueError("Invalid CMAP scan table")
    return [struct.unpack_from(">HH", f.f, off + 22 + 4 * i) for i in range(count)]


def cmap_ekle(f: Font, pairs: dict[int, int], kullanilan: set[str]) -> list[dict]:
    """Add mappings without altering the count field or required old character mappings."""
    pairs = {k: v for k, v in pairs.items() if k not in f.cmap}
    if not pairs:
        return []
    used = {ord(k) if isinstance(k, str) else k for k in kullanilan}
    used.update(range(0x20, 0x7f))
    used.update(map(ord, "çÇğĞıİöÖşŞüÜ"))
    used.update(pairs)
    changes = []
    # Reuse only unneeded scan records; keep record count, size and search ordering.
    for off, size in reversed(f.cmap_bloklari):
        lo, hi, method, _ = struct.unpack_from(">4H", f.f, off + 8)
        if method != 2:
            continue
        records = _scan_records(f, off, size)
        valid = [(i, c, g) for i, (c,g) in enumerate(records)
                 if c not in used and c >= 0x80 and lo <= c <= hi]
        if len(valid) < len(pairs) or not all(lo <= c <= hi for c in pairs):
            continue
        # Drop only entries not used in the translated text; re-sort for scan lookup.
        valid.sort(key=lambda x: (x[1] < 0x3000, -x[1]))
        for (i, old_code, old_gid), (code, gid) in zip(valid, sorted(pairs.items())):
            records[i] = (code, gid)
            changes.append({"eski_glif":old_gid,"eski_kod":f"U+{old_code:04X}",
                            "yeni_kod":f"U+{code:04X}","yeni_glif":gid})
        records.sort()
        for i,(code,gid) in enumerate(records):
            struct.pack_into(">HH",f.f,off+22+4*i,code,gid)
        f.cmap=BK.cmap_oku(bytes(f.f),BK.bloklar(bytes(f.f)))
        if any(f.cmap.get(k)!=v for k,v in pairs.items()):
            raise ValueError("CMAP mapping failed")
        return changes
    # If the scan table cannot reuse records, append an isolated standards-compliant
    # block. Growing a font inside another archive needs its owning archive repacker.
    if f.off != 0 or f.font_boyutu != len(f.arc):
        raise ValueError("Embedded RFNT needs the owning archive repacker to add CMAP")
    end = next((off for off,size in f.cmap_bloklari
                if struct.unpack_from(">I",f.f,off+16)[0]==0),None)
    if end is None:
        raise ValueError("CMAP linked list has no terminal block")
    pos=len(f.f)
    block=bytearray(b"CMAP")+struct.pack(">IHHHHIH",22+4*len(pairs),min(pairs),max(pairs),2,0,0,len(pairs))
    for code,gid in sorted(pairs.items()):
        block+=struct.pack(">HH",code,gid)
        changes.append({"eski_glif":None,"eski_kod":None,"yeni_kod":f"U+{code:04X}","yeni_glif":gid})
    while len(block)%4: block.append(0)
    struct.pack_into(">I",block,4,len(block))
    struct.pack_into(">I",f.f,end+16,pos+8)
    f.f+=block
    struct.pack_into(">I",f.f,8,len(f.f))
    count=struct.unpack_from(">H",f.f,14)[0]
    struct.pack_into(">H",f.f,14,count+1)
    f.bl=BK.bloklar(bytes(f.f))
    f.cmap_bloklari=[(o,b) for tag,o,b in f.bl if tag=="CMAP"]
    f.cmap=BK.cmap_oku(bytes(f.f),f.bl)
    if any(f.cmap.get(k)!=v for k,v in pairs.items()):raise ValueError("New CMAP mapping failed")
    return changes


# Some games lack all 12 Turkish letters rather than only the usual six.
TAM_KAYNAK = {**KAYNAK, "ç":"c", "Ç":"C", "ö":"o", "Ö":"O", "ü":"u", "Ü":"U"}
TAM_HEDEFLER = list(TAM_KAYNAK)

def _tam_ek_glif(f, target):
    source = TAM_KAYNAK[target]
    base = glyph_planes(f, f.gid(source))
    if target in "çÇ":
        mask = cengel_maskesi(f)
        return _attach_planes(f, base, [mask for _ in base], bottom=True)
    dot, _ = dot_split(f)
    # Duplicate the actual outline/core dot independently instead of a synthetic
    # rectangle; preserve source font style and centre the pair above the glyph.
    width = len(dot[0][0])
    gap = max(1, round(width * .45))
    if 2 * width + gap > f.cw:
        width = max(1, (f.cw - gap) // 2)
        dot = [[[row[min(len(row)-1, x*len(row)//width)] for x in range(width)] for row in plane] for plane in dot]
    mark = [[row[:] + [0]*gap + row[:] for row in plane] for plane in dot]
    return _attach_planes(f, base, mark)

def _extend_cells(f, count):
    """Extend TGLP/CWDH, relocate linked blocks without consuming original glyphs."""
    if f.off or f.font_boyutu != len(f.arc):
        raise ValueError("Yalnız bağımsız RFNT genişletilir")
    first,last,next_width=struct.unpack_from(">HHI",f.f,f.cwdh+8)
    if first or next_width:
        raise ValueError("Beklenmeyen CWDH zinciri")
    start=last+1
    final=last+count
    sheets=max(f.sheets,final//f.per+1)
    extra=(sheets-f.sheets)*f.sheet_size
    blocks={}
    for tag,off,size in f.bl:
        b=bytearray(f.f[off:off+size])
        if tag=="TGLP":
            end=f.ptr-off+f.sheets*f.sheet_size
            if not 0<=end<=size:
                raise ValueError("TGLP doku aralığı geçersiz")
            b[end:end]=b"\x00"*extra
            struct.pack_into(">H",b,16,sheets)
        if tag=="CWDH":
            end=16+3*(last+1)
            if end>size:
                raise ValueError("CWDH aralığı geçersiz")
            b=b[:end]+b"\x00"*(count*3)
            while len(b)%4:b.append(0)
            struct.pack_into(">H",b,10,final)
        struct.pack_into(">I",b,4,len(b))
        blocks[off]=b
    positions={}
    pos=struct.unpack_from(">H",f.f,12)[0]
    for tag,off,size in f.bl:
        positions[off]=pos;pos+=len(blocks[off])
    def relocate(ptr):
        return positions[ptr-8]+8 if ptr else 0
    for tag,off,size in f.bl:
        b=blocks[off]
        if tag=="FINF":
            for field in (16,20,24):
                ptr=struct.unpack_from(">I",b,field)[0]
                struct.pack_into(">I",b,field,relocate(ptr))
        elif tag=="TGLP":
            struct.pack_into(">I",b,28,positions[off]+f.ptr-off)
        elif tag in ("CMAP","CWDH"):
            field=16 if tag=="CMAP" else 12
            ptr=struct.unpack_from(">I",b,field)[0]
            struct.pack_into(">I",b,field,relocate(ptr))
    out=bytearray(f.f[:struct.unpack_from(">H",f.f,12)[0]])
    for tag,off,size in f.bl:out+=blocks[off]
    struct.pack_into(">I",out,8,len(out))
    new=Font(bytes(out))
    assert new.cmap==f.cmap and new.sheets==sheets and new.tex[:len(f.tex)]==f.tex
    return new,start



def font_isle(veri: bytes, kullanilan: set[str] | None = None) -> tuple[bytes, dict]:
    """ARC veya RFNT içeren baytlara Türkçe glifleri ekler; yeni baytları döndürür."""
    f = Font(veri)
    kullanilan = kullanilan or set()
    missing = [tr for tr in TAM_HEDEFLER if ord(tr) not in f.cmap and ord(TAM_KAYNAK[tr]) in f.cmap]
    rapor: dict = {"glifler": {}, "cmap_degisen": []}
    if not missing:
        return veri, rapor
    matrisler = turkce_glif_planes(f)
    matrisler.update({tr:_tam_ek_glif(f,tr) for tr in missing if tr not in matrisler})
    kaynak_gidler = {f.gid(TAM_KAYNAK[tr]) for tr in missing}
    for ek in "iIçÇğĞıİöÖşŞüÜ":
        if ord(ek) in f.cmap:
            kaynak_gidler.add(f.gid(ek))
    try:
        donor_gid = _donor_sec(f, kullanilan, kaynak_gidler, missing)
    except ValueError as error:
        if not str(error).startswith("Yeterli kullan\u0131lmayan donor glif yok"):
            raise
        # Standalone text fonts with small alphabets have no safe donor cells.
        # Append native texture/metric cells and preserve every original mapping.
        kullanilan = set(kullanilan) | {chr(code) for code in f.cmap}
        f, start = _extend_cells(f, len(missing))
        donor_gid = {tr:start+i for i,tr in enumerate(missing)}
    for tr in missing:
        dg=donor_gid[tr]
        f.metrik_yaz(dg,f.metrik(f.gid(TAM_KAYNAK[tr])))
        write_planes(f,dg,matrisler[tr])
        rapor["glifler"][tr]=dg
    rapor["cmap_degisen"]=cmap_ekle(f,{ord(tr):gid for tr,gid in donor_gid.items()},kullanilan)
    f.f[f.ptr : f.ptr + len(f.tex)] = f.tex
    # Font büyümüş olabileceği için ARCFNT/RFNT baytlarını ofset koruyarak tazele.
    f.arc[f.off : f.off + f.font_boyutu] = f.f
    return bytes(f.arc), rapor


def main() -> int:
    ap = argparse.ArgumentParser(description="BRFNT yazı tipine Türkçe glifler ekler")
    ap.add_argument("--girdi", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--kullanilan-metin", help="Oyunda kullanılan tüm karakterleri içeren UTF-8 dosya")
    args = ap.parse_args()

    ham = Path(args.girdi).read_bytes()
    sik = 0
    coz = ham
    if ham[:1] in (b"\x10", b"\x11"):
        sik = ham[0]
        coz = lz77.ac(ham)
    kul = set()
    if args.kullanilan_metin:
        kul = set(Path(args.kullanilan_metin).read_text(encoding="utf-8"))
    yeni, rapor = font_isle(coz, kul)
    cikti = yeni
    if sik == 0x10:
        cikti = lz77.sikistir_lz10(yeni)
    elif sik == 0x11:
        cikti = lz77.sikistir_lz11(yeni)
    Path(args.cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(args.cikti).write_bytes(cikti)

    f2 = Font(yeni)
    for tr in HEDEFLER:
        if ord(tr) not in f2.cmap:
            raise RuntimeError(f"{tr} haritalanmadı")
    print(f"Yazıldı: {args.cikti} ({len(cikti)} bayt)")
    print("Glif kimlikleri:", rapor["glifler"])
    print("CMAP değişiklikleri:", rapor["cmap_degisen"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
