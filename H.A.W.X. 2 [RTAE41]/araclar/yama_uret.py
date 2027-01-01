#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""H.A.W.X. 2 [RTAE41] Türkçe yama üreticisi.

Metin: DATA/files/data/ini/english.ccd (derlenmiş dize veritabanı).
  Biçim: 0x1C bayt başlık (root adı işaretçisi, kayıt sayısı, tablo ofseti vb.),
  1375 adet kayıt işaretçisi (u32 BE), 0x1598'den başlayan 1375×44 baytlık
  kayıtlar ve 0x101ec'den başlayan NUL sonlu cp1252 dize havuzu. Her kayıtta
  "string"/"id"/"value" sabitleri ve id/değer dize işaretçileri bulunur.
  ceviri/strings.csv (Sira, ID, EN, TR) ile değer dizeleri Türkçe'ye çevrilir;
  havuz yeniden kurulur, tüm dize işaretçileri yeni ofsetlere güncellenir.

Fontlar: DATA/files/data/textures/fonts/ altındaki Tango_Charlie_360 ve
  Tango_Charlie_Menu48px (.off metrik + .tpl atlas). .off: 12 bayt başlık +
  glif başına 17 bayt (u8 karakter kodu, u32 x,y,w,h). TPL: 64 bayt başlık
  (0x14'te u16 h, u16 w), format 2=IA4 (Tango_360) / 5=RGB5A3 (Menu48),
  GX döşemeli atlas. Altı Türkçe harf (ğ, Ğ, ı, İ, ş, Ş) cp1252'de tanımsız
  0x81,0x8D,0x8F,0x90,0x9D,0x9E bayt kodlarına atanır; glifler taban
  harflerden türetilip atlasın altına eklenen yeni döşeme satırlarına yazılır,
  TPL yüksekliği ve .off kayıtları güncellenir. Digital_Hawx fontları yalnız
  rakam/° içerdiğinden dokunulmaz.

Çıktı: yama/riivolution/RTAE41.xml + english.ccd + iki TPL + iki OFF.
"""
from __future__ import annotations

import csv
import os
import shutil
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "RTAE41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "data"
INI = KAYNAK / "ini" / "english.ccd"
FONTDIR = KAYNAK / "textures" / "fonts"
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6

TR_KOD = {"ğ": 0x81, "Ğ": 0x8D, "ı": 0x8F, "İ": 0x90, "ş": 0x9D, "Ş": 0x9E}
TR_SIRA = ["ğ", "Ğ", "ı", "İ", "ş", "Ş"]


def tr_enc(s: str) -> bytes:
    out = bytearray()
    for ch in s:
        if ch in TR_KOD:
            out.append(TR_KOD[ch])
        else:
            try:
                out += ch.encode("cp1252")
            except UnicodeEncodeError:
                raise ValueError(("cp1252 dışı karakter", ch, hex(ord(ch)), s[:80]))
    return bytes(out)


# ---------------------------------------------------------------- CCD
def ccd_isle(b: bytes, rows: list[dict]) -> tuple[bytes, dict]:
    n = struct.unpack_from(">I", b, 4)[0]
    recs_start = struct.unpack_from(">I", b, 0x1C)[0]
    pool = recs_start + n * 44
    if n != len(rows):
        raise ValueError(("ccd kayıt sayısı CSV ile uyuşmuyor", n, len(rows)))
    # eski havuzdaki tüm dizeleri ofset -> bayt olarak çıkar
    old = {}
    p = pool
    while p < len(b):
        e = b.find(b"\x00", p)
        if e < 0:
            raise ValueError("ccd havuzu NUL ile bitmiyor")
        old[p] = b[p:e]
        p = e + 1
    # kayıtlar
    val_by_off = {}
    for i, r in enumerate(rows):
        o = recs_start + i * 44
        u = struct.unpack_from(">11I", b, o)
        idb = old[u[8]].decode("ascii")
        if idb != r["ID"]:
            raise ValueError(("ccd ID uyuşmuyor", i, idb, r["ID"]))
        en = old[u[10]].decode("cp1252")
        if en != r["EN"]:
            raise ValueError(("ccd EN uyuşmuyor", i, repr(en[:60]), repr(r["EN"][:60])))
        v = tr_enc(r["TR"])
        if u[10] in val_by_off and val_by_off[u[10]] != v:
            raise ValueError(("paylaşılan değer farklı çevrilmiş", i))
        val_by_off[u[10]] = v
    # Only real string pointer fields are relocated. Other 32-bit fields may
    # coincidentally equal a pool offset (e.g. final record's next offset).
    if recs_start != 0x1C + n * 4 or pool > len(b):
        raise ValueError("Invalid CCD record table")
    slots = [0]
    for i in range(n):
        o = recs_start + i * 44
        if struct.unpack_from(">I", b, 0x1C + i * 4)[0] != o:
            raise ValueError(("Invalid CCD record pointer", i))
        slots.extend(o + k * 4 for k in (0, 7, 8, 9, 10))
    pointers = {o: struct.unpack_from(">I", b, o)[0] for o in slots}
    if any(v not in old for v in pointers.values()):
        raise ValueError("Invalid CCD string pointer")
    used = set(pointers.values())
    # yeni havuz (içerik tekilleştirmeli)
    new_off = {}
    content_to_new = {}
    new_pool = bytearray()
    for off in sorted(used):
        data = val_by_off.get(off, old[off])
        if data in content_to_new:
            new_off[off] = content_to_new[data]
        else:
            no = pool + len(new_pool)
            content_to_new[data] = no
            new_off[off] = no
            new_pool += data + b"\x00"
    # öneki kopyala, işaretçileri güncelle
    out = bytearray(b[:pool])
    for o, v in pointers.items():
        struct.pack_into(">I", out, o, new_off[v])
    out += new_pool
    return bytes(out), {"kayit": n, "eski_havuz": len(b) - pool, "yeni_havuz": len(new_pool),
                        "eski_boyut": len(b), "yeni_boyut": len(out)}


# ---------------------------------------------------------------- TPL atlas
class TPL:
    def __init__(self, b: bytes):
        self.b = bytearray(b)
        if struct.unpack_from(">I", b, 0)[0] != 0x20AF30:
            raise ValueError("TPL değil")
        self.h, self.w = struct.unpack_from(">HH", b, 0x14)
        self.fmt, self.dataoff = struct.unpack_from(">II", b, 0x18)
        if self.w % 8 or self.h % 4:
            raise ValueError(("TPL boyutları döşeme hizalı değil", self.w, self.h))
        self.tile_h = 4
        self.tile_w = 8 if self.fmt == 2 else 4
        self.bpp = 1 if self.fmt == 2 else 2

    def _addr(self, x: int, y: int) -> int:
        if self.fmt == 2:
            tile = (y // 4) * (self.w // 8) + (x // 8)
            return self.dataoff + tile * 32 + (y % 4) * 8 + (x % 8)
        if self.fmt == 5:
            tile = (y // 4) * (self.w // 4) + (x // 4)
            return self.dataoff + tile * 32 + (y % 4) * 8 + (x % 4) * 2
        raise ValueError(self.fmt)

    def px(self, x: int, y: int):
        if self.fmt == 2:
            return self.b[self._addr(x, y)]
        return struct.unpack_from(">H", self.b, self._addr(x, y))[0]

    def setpx(self, x: int, y: int, v) -> None:
        if self.fmt == 2:
            self.b[self._addr(x, y)] = v & 0xFF
        else:
            struct.pack_into(">H", self.b, self._addr(x, y), v & 0xFFFF)

    @staticmethod
    def bos() -> int:
        return 0x0F  # IA4: parlaklık 0, alfa 15 (boş)

    def bos_val(self):
        return 0x0F if self.fmt == 2 else 0x0000

    @staticmethod
    def cov(v, fmt: int) -> int:
        if fmt == 2:
            return v >> 4
        if v & 0x8000:
            return 15
        return ((v >> 12) & 7) * 15 // 7

    @staticmethod
    def piksel(cov: int, fmt: int):
        if fmt == 2:
            return (max(0, min(15, cov)) << 4) | 0x0F
        if cov <= 0:
            return 0x0000
        return 0xFFFF  # beyaz, opak

    def hucre(self, x0: int, y0: int, w: int, h: int):
        return [[self.px(x0 + x, y0 + y) for x in range(w)] for y in range(h)]

    def genislet(self, ek_h: int):
        self.ek_baslangic = self.h
        yeni_h = self.h + ek_h
        if yeni_h % 4:
            yeni_h += 4 - yeni_h % 4
        ek_satir = yeni_h - self.h
        eski_boy = self.dataoff + (self.h // 4) * (self.w // self.tile_w) * 32
        ek_boy = (ek_satir // 4) * (self.w // self.tile_w) * 32
        if len(self.b) < eski_boy:
            raise ValueError("TPL veri kısa")
        self.b = self.b[:eski_boy] + bytearray(ek_boy)
        self.h = yeni_h
        struct.pack_into(">H", self.b, 0x14, self.h)

    def glif_yaz(self, mat, x0: int, y0: int):
        for y, row in enumerate(mat):
            for x, v in enumerate(row):
                self.setpx(x0 + x, y0 + y, v)


def _maske_kutb(mat, thr=2):
    ys = [y for y, r in enumerate(mat) if max(r) > thr]
    return min(ys), max(ys)


def _birey_kutb(mat, thr=2):
    """Satırlardaki mürekkep aralıklarını (basit) bulur."""
    prof = [max(r) > thr for r in mat]
    return prof


def _nokta_ve_govde(mat, thr=2):
    """i glifinde üst nokta satır aralığı ile gövde başlangıcını bulur."""
    prof = [any(v > 0 for v in r) for r in mat]
    ys = [y for y, p in enumerate(prof) if p]
    y0 = ys[0]
    i = y0
    while i < len(prof) and prof[i]:
        i += 1
    # ilk mürekkep kümesi (nokta) bitti; boşluk sonrası gövde
    if i >= len(prof):
        return None, y0
    j = i
    while j < len(prof) and not prof[j]:
        j += 1
    return (y0, i - 1), j


def _kopya_parca(dst, src, dy: int, dx: int):
    for y, row in enumerate(src):
        for x, v in enumerate(row):
            yy, xx = y + dy, x + dx
            if 0 <= yy < len(dst) and 0 <= xx < len(dst[0]):
                dst[yy][xx] = v


def _breve_mask(w: int, h: int, fmt: int):
    w = max(w, 5)
    h = max(h, 3)
    kal = max(1, round(h * 0.55))
    mat = [[TPL.piksel(0, fmt)] * w for _ in range(h)]
    yarim = (w - 1) / 2
    for x in range(w):
        t = ((x - yarim) / yarim) ** 2
        y0 = round((1 - t) * (h - kal))
        for k in range(kal):
            yy = y0 + k
            if 0 <= yy < h:
                mat[yy][x] = TPL.piksel(14 if 0 < x < w - 1 else 11, fmt)
    return mat


def font_isle_procedural(ad: str, off_b: bytes, tpl_b: bytes) -> tuple[bytes, bytes, dict]:
    t = TPL(tpl_b)
    fmt = t.fmt
    cnt = struct.unpack_from("<I", off_b, 0)[0]
    if len(off_b) < 12 + cnt * 17:
        raise ValueError("off kısa")
    recs = []
    for i in range(cnt):
        o = 12 + i * 17
        ch = off_b[o]
        x, y, w, h = struct.unpack_from("<4I", off_b, o + 1)
        if y + h > t.h or x + w > t.w:
            raise ValueError(("off dikdörtgeni atlas dışında", ad, i))
        recs.append([ch, x, y, w, h])
    chmap = {r[0]: r for r in recs}
    # taban glifler
    def mat_of(code):
        r = chmap[ord(code)]
        return t.hucre(r[1], r[2], r[3], r[4])
    def covmat(m):
        return [[TPL.cov(v, fmt) for v in row] for row in m]
    # hedef glifler: mevcut kodlar kullanılmasın
    for k in TR_SIRA:
        if ord("ğ") == 0:
            pass
    used = set(chmap)
    hedef_kodlar = [TR_KOD[x] for x in TR_SIRA]
    if any(k in used for k in hedef_kodlar):
        raise ValueError("hedef kodlardan biri fontta zaten var")
    # hücre yüksekliği / genişliği
    g_r, G_r, i_r, I_r, s_r, S_r = [chmap[ord(c)] for c in "gGiIsS"]
    c_r, C_r = chmap[ord("c")], chmap[ord("C")]
    cc_r, CC_r = chmap[ord("ç")], chmap[ord("Ç")]
    h_cell = max(r[4] for r in recs)
    # yardımcı: hücreyi (h_cell, genişlik) matrise yerleştir
    def cell_zero(w):
        return [[t.bos_val()] * w for _ in range(h_cell)]
    def place(src, dst, ox=0, oy=0):
        # src'nin mürekkep bbox'ını dst'ye (ox,oy) kadar kaydırarak kopyala
        for y, row in enumerate(src):
            for x, v in enumerate(row):
                if v != t.bos_val() and TPL.cov(v, fmt) > 0:
                    yy, xx = y + oy, x + ox
                    if 0 <= yy < len(dst) and 0 <= xx < len(dst[0]):
                        if TPL.cov(v, fmt) > TPL.cov(dst[yy][xx], fmt):
                            dst[yy][xx] = v
    def dikdortgen_crop(mat):
        cov = covmat(mat)
        ys = [y for y, r in enumerate(cov) if max(r) > 0]
        xs = [x for x in range(len(cov[0])) if any(r[x] > 0 for r in cov)]
        return [[mat[y][x] for x in range(min(xs), max(xs) + 1)] for y in range(min(ys), max(ys) + 1)]
    # 1) Fontun 'i' glifi noktasızdır (stilize). Düzgün i ve İ için sentetik nokta üret.
    i_m = [row[:] for row in mat_of("i")]
    i_dotless = [row[:] for row in i_m]
    def nokta_maske(gen, yuk):
        gen = max(gen, 3); yuk = max(yuk, 2)
        m = [[t.bos_val()] * gen for _ in range(yuk)]
        for y in range(yuk):
            for x in range(gen):
                kenar = (x in (0, gen - 1)) or (y in (0, yuk - 1))
                m[y][x] = TPL.piksel(10 if kenar else 15, fmt)
        return m
    # 2) i ve İ için nokta
    def nokta_ekle(mat, gen, yuk):
        ret = [row[:] for row in mat]
        cov = covmat(ret)
        ys = [y for y, r in enumerate(cov) if max(r) > 2]
        xs = [x for x in range(len(cov[0])) if any(r[x] > 2 for r in cov)]
        if not ys:
            return ret
        dot = nokta_maske(gen, yuk)
        ust = max(0, min(ys) - len(dot) - 2)
        # gövde üstüne çakışmasın
        sol = (min(xs) + max(xs) + 1) // 2 - len(dot[0]) // 2
        for y, row in enumerate(dot):
            for x, v in enumerate(row):
                yy, xx = ust + y, sol + x
                if 0 <= yy < h_cell and 0 <= xx < len(ret[0]) and TPL.cov(v, fmt) > 0:
                    if yy < min(ys) or ret[yy][xx] == t.bos_val():
                        ret[yy][xx] = v
        return ret
    if h_cell > 40:
        i_dotted = nokta_ekle(i_m, 6, 4)
        I_m = nokta_ekle(mat_of("I"), 6, 4)
    else:
        i_dotted = nokta_ekle(i_m, 3, 2)
        I_m = nokta_ekle(mat_of("I"), 3, 2)
    # temel 'i' glifini noktalı hale getir
    t.glif_yaz(i_dotted, chmap[ord("i")][1], chmap[ord("i")][2])
    # 3) çengel maskeleri: c -> ç farkı; C -> Ç farkı
    def cedilla(base_c, acc_c):
        bm = covmat(mat_of(base_c)); am = covmat(mat_of(acc_c))
        alt = max(y for y, r in enumerate(bm) if max(r) > 2)
        # acc içinde base'in altındaki satırlarda base ile örtüşmeyen pikseller
        raw = mat_of(acc_c)
        parca = []
        for y in range(alt + 1, h_cell):
            row = []
            for x in range(len(am[0])):
                if am[y][x] > 0 and (y >= len(bm) or bm[y][x] == 0):
                    row.append(raw[y][x])
                else:
                    row.append(t.bos_val())
            if any(v != t.bos_val() and TPL.cov(v, fmt) > 0 for v in row):
                parca.append(row)
        # bbox crop
        if not parca:
            # sentetik
            w = max(4, round(len(raw[0]) * 0.22)); h = max(3, round(h_cell * 0.14))
            m = [[t.bos_val()] * w for _ in range(h)]
            for y in range(h):
                xx = round((w - 1) * (0.6 - 0.35 * y / max(1, h - 1)))
                m[y][xx] = TPL.piksel(15, fmt)
            return m
        xs = [x for x in range(len(parca[0])) if any(r[x] != t.bos_val() and TPL.cov(r[x], fmt) > 0 for r in parca)]
        return [[r[x] for x in range(min(xs), max(xs) + 1)] for r in parca]
    cgl_k = cedilla("c", "ç")
    cgl_b = cedilla("C", "Ç")
    def cengel_ekle(base_code, cgl):
        m = [row[:] for row in mat_of(base_code)]
        cov = covmat(m)
        ys = [y for y, r in enumerate(cov) if max(r) > 2]
        xs = [x for x in range(len(cov[0])) if any(r[x] > 2 for r in cov)]
        alt = max(ys)
        sol = (min(xs) + max(xs) + 1) // 2 - len(cgl[0]) // 2
        for y, row in enumerate(cgl):
            for x, v in enumerate(row):
                if TPL.cov(v, fmt) > 0:
                    yy, xx = alt + 1 + y, sol + x
                    if 0 <= yy < h_cell and 0 <= xx < len(m[0]):
                        m[yy][xx] = v
        return m
    def breve_ekle(base_code, h_cell):
        m = [row[:] for row in mat_of(base_code)]
        cov = covmat(m)
        ys = [y for y, r in enumerate(cov) if max(r) > 2]
        xs = [x for x in range(len(cov[0])) if any(r[x] > 2 for r in cov)]
        ust = min(ys)
        gen = max(xs) - min(xs) + 1
        if h_cell > 40:
            w = max(8, round(gen * 0.55)); h = 6
        else:
            w = max(4, round(gen * 0.55)); h = 3
        brv = _breve_mask(w, h, fmt)
        y0 = max(0, ust - h - 3)
        sol = (min(xs) + max(xs) + 1) // 2 - w // 2
        for y, row in enumerate(brv):
            for x, v in enumerate(row):
                yy, xx = y0 + y, sol + x
                if 0 <= yy < h_cell and 0 <= xx < len(m[0]) and TPL.cov(v, fmt) > 0:
                    m[yy][xx] = v
        return m
    # hedef matrisler
    hedefler = [
        ("ğ", breve_ekle("g", h_cell), g_r[3]),
        ("Ğ", breve_ekle("G", h_cell), G_r[3]),
        ("ı", i_dotless, i_r[3]),
        ("İ", I_m, I_r[3]),
        ("ş", cengel_ekle("s", cgl_k), s_r[3]),
        ("Ş", cengel_ekle("S", cgl_b), S_r[3]),
    ]
    # atlası büyüt: yeni glifler için alt bant
    bant_h = max(len(m) for _, m, _ in hedefler)
    t.genislet(bant_h)
    y_bant = t.ek_baslangic
    x_cur = 2
    yeni_kayitlar = []
    for (tr, m, bw), code in zip(hedefler, [TR_KOD[x] for x in TR_SIRA]):
        w = len(m[0]); h = len(m)
        if x_cur + w + 2 > t.w:
            raise ValueError("atlas genişliği yetmedi")
        t.glif_yaz(m, x_cur, y_bant)
        yeni_kayitlar.append((code, x_cur, y_bant, w, h))
        x_cur += w + 4
    # .off güncelle
    yeni_off = bytearray(off_b)
    struct.pack_into('<I', yeni_off, 0, cnt + len(yeni_kayitlar))
    for code, x, y, w, h in yeni_kayitlar:
        yeni_off += bytes([code]) + struct.pack('<4I', x, y, w, h)
    rapor = {'ad': ad, 'fmt': fmt, 'boyut': (len(tpl_b), len(t.b)), 'h': (t.ek_baslangic, t.h),
             'glyphs': len(yeni_kayitlar), 'kodlar': [hex(TR_KOD[x]) for x in TR_SIRA]}
    return bytes(yeni_off), bytes(t.b), rapor


def font_isle(ad: str, off_b: bytes, tpl_b: bytes):
    from font_assets import build
    return build(ad, off_b, tpl_b)


def main():
    if not INI.is_file() or not FONTDIR.is_dir():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")
    ccd_b = INI.read_bytes()
    yeni_ccd, cr = ccd_isle(ccd_b, rows)
    if RI_KLASOR.exists():
        shutil.rmtree(RI_KLASOR)
    ini_dir = RI_KLASOR / "files" / "data" / "ini"
    font_dir = RI_KLASOR / "files" / "data" / "textures" / "fonts"
    ini_dir.mkdir(parents=True, exist_ok=True)
    font_dir.mkdir(parents=True, exist_ok=True)
    (ini_dir / "english.ccd").write_bytes(yeni_ccd)
    print(f"  english.ccd: {cr['eski_boyut']} -> {cr['yeni_boyut']} bayt, havuz {cr['eski_havuz']} -> {cr['yeni_havuz']}")
    for ad in ("Tango_Charlie_360", "Tango_Charlie_Menu48px"):
        off_p = FONTDIR / (ad + ".off")
        tpl_cands = list(FONTDIR.glob(ad.lower() + ".tpl")) + list(FONTDIR.glob(ad + ".tpl"))
        off_cands = list(FONTDIR.glob(ad + ".off")) + list(FONTDIR.glob(ad.lower() + ".off"))
        if not tpl_cands or not off_cands:
            raise FileNotFoundError(ad)
        off_p = off_cands[0]; tpl_p = tpl_cands[0]
        yoff, ytpl, fr = font_isle(ad, off_p.read_bytes(), tpl_p.read_bytes())
        (font_dir / off_p.name).write_bytes(yoff)
        (font_dir / tpl_p.name).write_bytes(ytpl)
        print(f"  {ad}: TPL {fr['boyut'][0]} -> {fr['boyut'][1]} bayt, h {fr['h'][0]} -> {fr['h'][1]}, +{fr['glyphs']} glif {fr['kodlar']}")
    riivolution_xml.uret(ID6, YAMA, "H.A.W.X. 2 Türkçe Yama",
                         "Türkçe yerelleştirme (english.ccd) + Tango fontları Türkçe glifleri")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("RTAE41")
    import rtae41_altyazi, rtae41_telsiz  # video altyazıları ve telsiz konuşmaları (araclar/)
    rtae41_altyazi.main()
    rtae41_telsiz.main()
    fs =sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    boy = sum(x.stat().st_size for x in fs) / 1024 / 1024
    print(f"{len(fs)} dosya, {boy:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
