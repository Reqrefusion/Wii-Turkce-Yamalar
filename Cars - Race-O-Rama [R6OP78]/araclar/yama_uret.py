# -*- coding: utf-8 -*-
"""R6OP78 — Cars Race-O-Rama Türkçe yama üreticisi.

Kaynak: %TEMP%/opencode/wii/R6OP78/kaynak/DATA/files/E.arc (wit extract ile çıkarılır).
E.arc içindeki:
  * Loc/E_L_*.bin  -> ceviri/metinler.csv tablosundan Türkçe metinlerle yeniden yazılır
  * Font/18_BodegaSans-Medium.gct + .cel (ve aynı içerikli FE_GarageGothicBlack / _3D / _popup / _trc)
    -> 6 Türkçe glif (ğ, Ğ, ı, İ, ş, Ş) eklenir.
Çıktı: yama/riivolution/R6OP78/files/E.arc ve yama/riivolution/R6OP78.xml
"""
from __future__ import annotations

import csv
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np

OYUN = Path(__file__).resolve().parent.parent
KOK = OYUN.parent
ARACLAR = KOK / "araclar"
KAYNAK_ARC = Path(tempfile.gettempdir()) / "opencode" / "wii" / "R6OP78" / "kaynak" / "DATA" / "files" / "E.arc"
CSV = OYUN / "ceviri" / "metinler.csv"
RI = OYUN / "yama" / "riivolution"
RI_KLASOR = RI / "R6OP78"

sys.path.insert(0, str(ARACLAR))

TR_KODLAR = (0x011E, 0x011F, 0x0130, 0x0131, 0x015E, 0x015F)


# ---------------------------------------------------------------------------
# U8 arşivi
# ---------------------------------------------------------------------------
class U8:
    def __init__(self, ham: bytes):
        self.ham = ham
        self.root, self.hs, self.do = struct.unpack_from(">III", ham, 4)
        _, _, self.n = struct.unpack_from(">III", ham, self.root)
        self.strtab = ham[self.root + self.n * 12:self.root + self.hs]
        self.nodes = []   # (tip, ad, off, size)
        for i in range(self.n):
            tn, off, size = struct.unpack_from(">III", ham, self.root + i * 12)
            typ = tn >> 24
            noff = tn & 0xFFFFFF
            e = self.strtab.find(b"\0", noff)
            ad = self.strtab[noff:e].decode("utf-8", "replace")
            self.nodes.append((typ, ad, off, size, noff))
        self.veriler = {}
        for i, (typ, ad, off, size, noff) in enumerate(self.nodes):
            if typ == 0:
                self.veriler[i] = ham[off:off + size]
        self.yollar = self._yollar()

    def _yollar(self):
        yollar = {}
        def yur(u, onek, son):
            typ, ad, off, size, _noff = self.nodes[u]
            yol = onek + "/" + ad
            if typ == 1:
                alt = size if u < size <= son else son
                j = u + 1
                while j < alt:
                    j = yur(j, yol, alt)
                return j if j > u else u + 1
            yollar[u] = yol
            return u + 1
        j = 1
        while j < self.n:
            typ, ad, off, size, _noff = self.nodes[j]
            son = size if (typ == 1 and j < size <= self.n) else j + 1
            j = yur(j, "", son)
        return yollar

    def yeniden_kur(self) -> bytes:
        hs = self.hs
        do = self.do
        # veri bloklarını sırayla 32 bayta hizala
        parcalar = []
        yerlesim = {}
        pos = do
        for i in range(self.n):
            if self.nodes[i][0] != 0:
                continue
            veri = self.veriler[i]
            off = ((pos + 0x1F) // 0x20) * 0x20
            yerlesim[i] = (off, len(veri))
            parcalar.append((off, veri))
            pos = off + len(veri)
        son = ((pos + 0x1F) // 0x20) * 0x20
        out = bytearray(son)
        # başlık
        out[:do] = self.ham[:do]
        # düğümler
        for i, (typ, ad, off, size, noff) in enumerate(self.nodes):
            tn = (typ << 24) | (noff & 0xFFFFFF)
            if typ == 0:
                o, s = yerlesim[i]
            else:
                o, s = off, size
            struct.pack_into(">III", out, self.root + i * 12, tn, o, s)
        out[self.root + self.n * 12:self.root + self.n * 12 + len(self.strtab)] = self.strtab
        for off, veri in parcalar:
            out[off:off + len(veri)] = veri
        return bytes(out)


# ---------------------------------------------------------------------------
# BIN + LOC (metin)
# ---------------------------------------------------------------------------
def loc_bin_coz(ham: bytes):
    bin_size = struct.unpack_from("<I", ham, 0)[0]
    if ham[4:6] != b"\xff\xfe":
        raise ValueError("BOM yok")
    pos = 6
    limit = bin_size + 4
    strings = []
    while pos < limit:
        e = pos
        while pos < limit and ham[pos:pos + 2] != b"\x00\x00":
            pos += 2
        raw = ham[e:pos]
        pos += 2
        if raw and all(x == 0x58 for x in raw):
            s = "X" * len(raw)
        else:
            s = raw.decode("utf-16-le")
        strings.append(s)
    p = limit
    entries = []
    si = 0
    while p < len(ham):
        isdyn = ham[p]; p += 1
        n = ham[p]; p += 1
        apps, apos = [], []
        if n:
            apps = list(struct.unpack_from("<%dI" % n, ham, p)); p += 4 * n
            apos = list(struct.unpack_from("<%dH" % n, ham, p)); p += 2 * n
            kopya = strings[si + 1]
        else:
            kopya = None
        m = ham[p]; p += 1
        appto = []
        if m:
            appto = list(struct.unpack_from("<%dI" % m, ham, p)); p += 4 * m
        entries.append({"Value": strings[si], "IsDynamic": isdyn, "Appends": apps,
                        "AtPositions": apos, "CopiedToEnd": kopya, "IsAppendedTo": appto})
        si += 1 + (1 if n else 0)
    if si != len(strings):
        raise ValueError(f"dize sayısı uyuşmuyor: {si} != {len(strings)}")
    return entries


def loc_bin_yaz(entries) -> bytes:
    degerler = []
    for e in entries:
        degerler.append(e["Value"])
        if e.get("CopiedToEnd") is not None:
            degerler.append(e["CopiedToEnd"])
    parcalar = []
    for v in degerler:
        if v and set(v) == {"X"}:
            parcalar.append(v.encode("ascii"))
        else:
            parcalar.append(v.encode("utf-16-le"))
    tablo = b"\x00\x00".join(parcalar) + b"\x00\x00"
    out = bytearray(struct.pack("<I", len(tablo) + 2) + b"\xff\xfe" + tablo)
    for e in entries:
        out.append(e["IsDynamic"] & 0xFF)
        apps = e.get("Appends", [])
        out.append(len(apps))
        for a in apps:
            out += struct.pack("<I", a)
        for a in e.get("AtPositions", []):
            out += struct.pack("<H", a)
        at = e.get("IsAppendedTo", [])
        out.append(len(at))
        for a in at:
            out += struct.pack("<I", a)
    return bytes(out)


def csv_oku():
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    by = {}
    for r in rows:
        by.setdefault(r["Dosya"], {})[int(r["Sira"])] = r
    return by


# ---------------------------------------------------------------------------
# GCT (CI8) + CEL font
# ---------------------------------------------------------------------------
def gct_ci8_coz(ham: bytes):
    if struct.unpack_from(">I", ham, 4)[0] != 0x3A:
        raise ValueError("CI8 GCT değil")
    ncol = struct.unpack_from(">I", ham, 8)[0]
    w, h = struct.unpack_from(">II", ham, 0x210)
    boyut = struct.unpack_from(">I", ham, 0x220)[0]
    if w * h != boyut or len(ham) < 0x224 + boyut:
        raise ValueError("GCT boyutları tutarsız")
    veri = ham[0x224:0x224 + boyut]
    idx = np.zeros((h, w), dtype=np.uint8)
    wb = w // 8
    for y in range(h):
        for x in range(w):
            idx[y, x] = veri[((y >> 2) * wb + (x >> 3)) * 32 + ((y & 3) * 8 + (x & 7))]
    return idx, w, h, ncol


def gct_ci8_yaz(ham: bytes, idx: np.ndarray) -> bytes:
    h, w = idx.shape
    out = bytearray(ham)
    wb = w // 8
    for y in range(h):
        for x in range(w):
            out[0x224 + ((y >> 2) * wb + (x >> 3)) * 32 + ((y & 3) * 8 + (x & 7))] = int(idx[y, x])
    return bytes(out)


def cel_coz(ham: bytes):
    if struct.unpack_from("<f", ham, 0)[0] < 2.0:
        raise ValueError("CEL değil")
    n = struct.unpack_from("<I", ham, 8)[0]
    pos = 46
    recs = []
    for _ in range(n):
        code = struct.unpack_from("<H", ham, pos)[0]
        fl = struct.unpack_from("<4f", ham, pos + 4)
        f = struct.unpack_from("<5H", ham, pos + 24)
        recs.append((pos, code, fl, f))
        pos += 34 + 4 * f[4]
    return recs, pos


def sed_coz(v):
    if v & 0x8000:
        return ((v >> 10) & 31) * 255 // 31, ((v >> 5) & 31) * 255 // 31, (v & 31) * 255 // 31
    return ((v >> 8) & 15) * 17, ((v >> 4) & 15) * 17, (v & 15) * 17


def font_yamala(gct_ham: bytes, cel_ham: bytes):
    """BodegaSans/GarageGothic CI8 atlasına 6 Türkçe glif ekler.

    Glifler boşta kalan 6 aksanlı Latin kod noktasının (191,193,204,161,223,245)
    yerleşim kutusuna çizilir ve CEL kayıtlarının kod noktaları Türkçe kodlarla
    değiştirilir. Dosya boyutları ve kayıt sayısı değişmez.
    """
    import os
    if os.environ.get("R6OP78_FONT_MODE")!="generated":
        from font_work import apply
        return apply(gct_ham,cel_ham)
    idx, W, H, ncol = gct_ci8_coz(gct_ham)
    cel = bytearray(cel_ham)
    recs, son = cel_coz(cel_ham)
    by = {r[1]: r for r in recs}
    gerekli = {103, 71, 73, 105, 115, 83, 71, 231, 199}
    if not gerekli <= set(by):
        raise ValueError("CEL beklenen BodegaSans gliflerini içermiyor")

    pal = []
    for i in range(256):
        v = int.from_bytes(gct_ham[0x0C + i * 2:0x0E + i * 2], "big")
        pal.append(sed_coz(v))
    pal = np.array(pal, dtype=np.uint8)
    used = np.bincount(idx.ravel(), minlength=256)
    WHITE = max((used[i], i) for i in range(1, 256) if pal[i].mean() > 200)[1]
    GRAY = max((used[i], i) for i in range(1, 256) if 80 < pal[i].mean() < 200)[1]

    def al(code):
        _, _, (x0, y0, x1, y1), _ = by[code]
        x0, y0, x1, y1 = (int(round(v * 256)) for v in (x0, y0, x1, y1))
        return idx[y0:y1, x0:x1].copy()

    def breve(a, row0, w):
        h, ww = a.shape
        x0 = (ww - w) // 2
        for dx in range(w):
            t = (dx - (w - 1) / 2) / ((w - 1) / 2)
            d = int(round(2 * (1 - t * t)))
            for k in range(2):
                yy = row0 + d + k
                if 0 <= yy < h:
                    a[yy, x0 + dx] = WHITE if k == 0 else GRAY
        return a

    gl = {}
    # ı: noktasız i (mevcut i'nin nokta satırlarını gövde ile doldur)
    iarr = al(105)
    dotless = iarr.copy()
    for yy in range(4, 11):
        dotless[yy, :] = iarr[11, :]
    gl[0x0131] = dotless
    # İ: I gövdesi + i'nin noktası
    I = al(73)
    capI = np.zeros((27, 6), dtype=np.uint8)
    capI[7:26, :] = I[4:23, :]
    dot = iarr[4:11, :]
    for yy in range(7):
        for xx in range(6):
            capI[yy, xx] = dot[yy, min(6, xx)]
    gl[0x0130] = capI
    # ğ: g + breve
    gl[0x011F] = breve(al(103), 1, 8)
    # Ğ: G (3 px aşağı) + breve
    G = al(71)
    G2 = np.zeros((27, 10), dtype=np.uint8)
    G2[6:25, :] = G[3:22, :]
    gl[0x011E] = breve(G2, 1, 8)
    # ş: s + ç'nin çengeli
    ced = al(231)[-5:].copy()
    s = al(115)
    s[22:27, 1:10] = ced
    gl[0x015F] = s
    # Ş: S + Ç'nin çengeli
    ced2 = al(199)[-5:].copy()
    S = al(83)
    S[22:27, :10] = ced2[:, :10]
    gl[0x015E] = S

    donors = {191: 0x011F, 193: 0x011E, 204: 0x0131, 161: 0x0130, 223: 0x015F, 245: 0x015E}
    advs = {0x011F: 11, 0x011E: 10, 0x0131: 7, 0x0130: 6, 0x015F: 11, 0x015E: 11}
    for old, new in donors.items():
        if old not in by:
            raise ValueError(f"bağış glif {old} yok")
        pos, _, fl, f = by[old]
        x0, y0, x1, y1 = (int(round(v * 256)) for v in fl)
        g = gl[new]
        gh, gw = g.shape
        idx[y0:y1, x0:x1] = 0
        offx = max(0, (x1 - x0 - gw) // 2)
        ww = min(gw, x1 - x0 - offx)
        hh = min(gh, y1 - y0)
        idx[y0:y0 + hh, x0 + offx:x0 + offx + ww] = g[:hh, :ww]
        struct.pack_into("<H", cel, pos, new)
        yeni_f = (advs[new], 0, 1 if new in (0x011F, 0x0131) else 0, 25, f[4])
        struct.pack_into("<5H", cel, pos + 24, *yeni_f)
    return gct_ci8_yaz(gct_ham, idx), bytes(cel)


# ---------------------------------------------------------------------------
# Ana üretim
# ---------------------------------------------------------------------------
def uret():
    if not KAYNAK_ARC.exists():
        raise SystemExit(f"Kaynak E.arc bulunamadı: {KAYNAK_ARC}")
    by = csv_oku()
    ham = KAYNAK_ARC.read_bytes()
    arc = U8(ham)
    degisen = {}

    # 1) Metinler
    for i, (typ, ad, off, size, noff) in enumerate(arc.nodes):
        if typ != 0 or not (ad.startswith("E_L_") and ad.endswith(".bin")):
            continue
        base = ad[4:-4]
        if base not in by:
            raise SystemExit(f"CSV'de {base} yok")
        entries = loc_bin_coz(arc.veriler[i])
        rows = by[base]
        if len(rows) != len(entries):
            raise SystemExit(f"{base}: CSV {len(rows)} != BIN {len(entries)}")
        for si, e in enumerate(entries):
            r = rows[si]
            if r["EN"] != e["Value"]:
                raise SystemExit(f"{base}[{si}] EN uyuşmuyor")
            ek = e.get("CopiedToEnd") or ""
            if r["EkEN"] != ek:
                raise SystemExit(f"{base}[{si}] EkEN uyuşmuyor")
            if e["Value"] and set(e["Value"]) == {"X"} and not e["Appends"] and r["TR"] != e["Value"]:
                raise ValueError(f"{base}[{si}] dinamik tampon değiştirilmiş")
            e["Value"] = r["TR"]
            if e.get("CopiedToEnd") is not None:
                e["CopiedToEnd"] = r["EkTR"]
                positions = [int(x) for x in r["EkTRKonum"].split(";") if x]
                if len(positions) != len(e["Appends"]) or positions != sorted(positions) or any(x < 0 or x > len(e["CopiedToEnd"].encode("utf-16-le")) // 2 for x in positions):
                    raise ValueError(f"{base}[{si}] dinamik ekleme konumu geçersiz")
                e["AtPositions"] = positions
                # Her kaynak EN ve FR şablonunda tampon = UTF16 metin baytları
                # + dinamik referans tampon baytları. ASCII X verisi, UTF16 değil.
                expected_x = len(e["CopiedToEnd"].encode("utf-16-le")) + sum(len(rows[a]["TR"]) for a in e["Appends"])
                if e["Value"] != "X" * expected_x:
                    raise ValueError(f"{base}[{si}] dinamik tampon uzunluğu: {expected_x}")
        yeni = loc_bin_yaz(entries)
        degisen[i] = yeni
        print(f"  metin {ad}: {len(entries)} giriş, {size} -> {len(yeni)} bayt")

    # 2) Fontlar (aynı içerikli kopyalar tek seferde yamalanır)
    onbellek = {}
    # CEL'leri bul, eşleşen GCT'leri yamala
    cel_esle = {
        "18_BodegaSans-Medium.cel": "18_BodegaSans-Medium.gct",
        "18_BodegaSans-Medium_3D.cel": "18_BodegaSans-Medium.gct",
        "18_BodegaSans-Medium_popup.cel": "18_BodegaSans-Medium.gct",
        "18_BodegaSans-Medium_trc.cel": "18_BodegaSans-Medium.gct",
        "FE_GarageGothicBlack.cel": "FE_GarageGothicBlack.gct",
        "FE_GarageGothicBlack_3D.cel": "FE_GarageGothicBlack.gct",
    }
    isimden = {}
    for i, (typ, ad, off, size, noff) in enumerate(arc.nodes):
        if typ == 0:
            isimden.setdefault(ad, []).append(i)
    for cel_ad, gct_ad in cel_esle.items():
        if cel_ad not in isimden or gct_ad not in isimden:
            raise SystemExit(f"font dosyası eksik: {cel_ad} / {gct_ad}")
        ci = isimden[cel_ad][0]
        gi = isimden[gct_ad][0]
        cel_ham = arc.veriler[ci]
        gct_ham = arc.veriler[gi]
        anahtar = (gct_ham, cel_ham)
        if anahtar not in onbellek:
            onbellek[anahtar] = font_yamala(gct_ham, cel_ham)
        yeni_gct, yeni_cel = onbellek[anahtar]
        degisen[gi] = yeni_gct
        degisen[ci] = yeni_cel
        print(f"  font {gct_ad} + {cel_ad}: 6 Türkçe glif eklendi")

    for i, veri in degisen.items():
        arc.veriler[i] = veri

    yeni_arc = arc.yeniden_kur()
    hedef_dosya = RI_KLASOR / "files" / "E.arc"
    hedef_dosya.parent.mkdir(parents=True, exist_ok=True)
    hedef_dosya.write_bytes(yeni_arc)
    print(f"  yazıldı: {hedef_dosya} ({len(yeni_arc)} bayt)")

    import riivolution_xml
    xml = riivolution_xml.uret("R6OP78", OYUN / "yama", "Cars Race-O-Rama Türkçe Yama",
                               "E.arc: Türkçe metinler (Loc/E_L_*.bin) ve BodegaSans/GarageGothic Türkçe glifleri")
    print(f"  XML: {xml}")


if __name__ == "__main__":
    uret()

