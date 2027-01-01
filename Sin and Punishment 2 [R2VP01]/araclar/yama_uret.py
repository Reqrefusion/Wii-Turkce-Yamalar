#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sin and Punishment: Successor of the Skies [R2VP01] Türkçe yama üreticisi.

Metin: DATA/sys/main.dol içindeki İngilizce dize havuzu (dosya ofseti
  0x2e6b08..0x2e9bd0; arada 0x2e8f04..0x2e8f4c UTF-16BE slogan bloğu korunur).
  İngilizce dizeler NUL sonlu tek baytlık metinlerdir; isaretçi tabloları
  (hizalı big-endian u32 VA'ları) bu havuzdaki 231 benzersiz dizeyi gösterir.
  Dizeler ceviri/strings.csv (ID = eski DOL ofseti, EN, TR) ile Türkçe'ye
  çevrilir. Metin motoru 0x80-0x9F arası baytları Shift-JIS benzeri iki baytlık
  kod olarak tüketir; fontun CMAP'i 0x8440..0x8491 aralığında aksanlı Latin
  glifleri taşır (Ç=0x8447, ç=0x8477, Ö=0x8456, ö=0x8487, Ü=0x845C, ü=0x848D).
  Eksik 6 harf (ğ, Ğ, ı, İ, ş, Ş) için yeni 2 baytlık kodlar 0x8540..0x8545
  kullanılır. Çevrilen benzersiz dizeler önce İngilizce havuzun iki parçasına
  (0x2e6b08-0x2e8f04 ve 0x2e8f4c-0x2e9bd0; toplam 12416 bayt) içine
  yerleştirilir; Japonca havuzu ve diğer diller korunur. Sığmazsa üretim
  mevcut yamaya dokunmadan durur. Tüm işaretçiler yeni ofsetlere göre
  güncellenir. DOL dosya boyutu ve bölüm başlıkları değişmez.

Font: DATA/files/MsgFont_eu.brfnt (RFNT; FINF/TGLP/CWDH/CMAP×3; TGLP fmt 2
  IA4, 32x32 hücreli 165 sayfa). Ç, ç, Ö, ö, Ü, ü zaten vardır (2 baytlık
  kodlarla). Eksik 6 glif için 6 yeni sayfa (6×1024 bayt), 6 metrik ve sona
  yeni CMAP (method 1, 0x8540-0x8545) bloğu eklenir; FINF içerik işaretçileri,
  TGLP/CWDH boyutları, CMAP zinciri ve RFNT boyutu güncellenir.

Çıktı: yama/riivolution/R2VP01.xml + files/sys/main.dol +
  files/files/MsgFont_eu.brfnt = 3 dosya.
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
import brfnt_tr  # noqa: E402
import brfnt_kapsama as BK  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "R2VP01"
def kaynak_bul() -> Path:
    """Ortam TEMP'i sandbox'a ait olsa bile kullanicinin yerel kaynaklarini bul."""
    explicit = os.environ.get("R2VP01_SOURCE")
    if explicit:
        return Path(explicit)
    roots = [Path(os.environ.get("TEMP", str(Path.home() / "AppData" / "Local" / "Temp"))),
             Path.home() / "AppData" / "Local" / "Temp"]
    candidates = [root / "opencode" / "wii" / ID6 / "kaynak" / "DATA" for root in roots]
    return next((p for p in candidates if (p / "sys" / "main.dol").is_file()
                 and (p / "files" / "MsgFont_eu.brfnt").is_file()), candidates[0])

KAYNAK = kaynak_bul()
DOL = KAYNAK / "sys" / "main.dol"
FONT = KAYNAK / "files" / "MsgFont_eu.brfnt"
CSV = OYUN / "ceviri" / "strings.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
DOL_HEDEF = RI_KLASOR / "sys" / "main.dol"
FONT_HEDEF = RI_KLASOR / "files" / "MsgFont_eu.brfnt"

EN_START, EN_END = 0x2e6b08, 0x2e9bd0
SPECIAL = (0x2e8f04, 0x2e8f54)  # UTF-16BE slogan / korunacak blok (0x2e8f4c'ye kadar null dolgulu)
# 0x2e8f4c'de "Europe /\nAmericas" baslar; slogan blogu [0x2e8f04, 0x2e8f4c)
PRESERVE = (0x2e8f04, 0x2e8f4c)
WIDE_IDS = {0x2e8f04, 0x2e8f20}
HACIMLER = [(0x2e6b08, 0x2e8f04), (0x2e8f4c, 0x2e9bd0)]
IMZA = re.compile(r"⟦[0-9A-F]+⟧|%[sd%]")

# Türkçe harf -> metin motorunun iki baytlık kodu (font CMAP kodu)
KODLAR = {
    "Ç": b"\x84\x47", "ç": b"\x84\x77", "Ö": b"\x84\x56", "ö": b"\x84\x87",
    "Ü": b"\x84\x5c", "ü": b"\x84\x8d",
    "ğ": b"\x85\x40", "Ğ": b"\x85\x41", "ı": b"\x85\x42",
    "İ": b"\x85\x43", "ş": b"\x85\x44", "Ş": b"\x85\x45",
}
YENI_KODLAR = [(ord(k), KODLAR[k]) for k in ("ğ", "Ğ", "ı", "İ", "ş", "Ş")]
YENI_CMAP_KODLARI = [0x8540, 0x8541, 0x8542, 0x8543, 0x8544, 0x8545]
TOKRE = re.compile(rb"[\x20-\x7e]+|[\x00-\x09\x0b-\x1f\x7f-\xff]+|\n")


# ---------------------------------------------------------------- DOL
def bolumler(b: bytes):
    to = struct.unpack_from(">7I", b, 0)
    do = struct.unpack_from(">11I", b, 0x1C)
    ta = struct.unpack_from(">7I", b, 0x48)
    da = struct.unpack_from(">11I", b, 0x64)
    ts = struct.unpack_from(">7I", b, 0x90)
    ds = struct.unpack_from(">11I", b, 0xAC)
    secs = []
    for o, a, s in list(zip(to, ta, ts)) + list(zip(do, da, ds)):
        if s:
            secs.append((o, a, s))
    return secs


def ofset_to_va(secs, off):
    for fo, a, sz in secs:
        if fo <= off < fo + sz:
            return a + (off - fo)
    raise ValueError(("dosya ofseti hiçbir bölümde değil", hex(off)))


def va_to_ofset(secs, va):
    for fo, a, sz in secs:
        if a <= va < a + sz:
            return fo + va - a
    return None


def dol_isle(b: bytes, rows: list[dict]) -> tuple[bytes, dict]:
    secs = bolumler(b)
    ptrs = []
    wide_ptrs = []
    for o in range(0, len(b) - 3, 4):
        v = struct.unpack_from(">I", b, o)[0]
        fo = va_to_ofset(secs, v)
        if fo is not None and EN_START <= fo < EN_END:
            if PRESERVE[0] <= fo < PRESERVE[1]:
                if fo not in WIDE_IDS:raise ValueError(("unexpected wide pointer", hex(fo)))
                wide_ptrs.append((o, fo, v))
            else:ptrs.append((o, fo, v))
    eski = {}
    for o, fo, v in ptrs:
        if fo not in eski:
            e = b.find(b"\x00", fo, EN_END)
            if e < 0:
                raise ValueError(("NUL yok", hex(fo)))
            eski[fo] = b[fo:e]

    def disp(raw: bytes) -> str:
        out = []
        for m in TOKRE.finditer(raw):
            c = m.group()
            if c == b"\n":
                out.append("\n")
            elif all(32 <= x < 127 for x in c):
                out.append(c.decode("ascii"))
            else:
                out.append("⟦" + c.hex().upper() + "⟧")
        return "".join(out)

    def enc(s: str) -> bytes:
        out = bytearray()
        i = 0
        while i < len(s):
            c = s[i]
            if c == "⟦":
                j = s.index("⟧", i)
                hx = s[i + 1:j]
                if len(hx) % 2 or not re.fullmatch(r"[0-9A-F]+", hx):
                    raise ValueError(("geçersiz token", hx))
                out += bytes.fromhex(hx)
                i = j + 1
                continue
            if c in KODLAR:
                out += KODLAR[c]
            elif ord(c) < 128:
                out += c.encode("ascii")
            else:
                raise ValueError(("desteklenmeyen karakter", c, hex(ord(c)), s))
            i += 1
        return bytes(out)

    tr_by_off = {}
    wide_seen = set()
    for r in rows:
        off = int(r["ID"], 16)
        if off in WIDE_IDS:
            if off not in {f for _,f,_ in wide_ptrs} or off in wide_seen or off % 2:raise ValueError(("wide native source identity", r["ID"]))
            e=off
            while e+2 <= PRESERVE[1] and b[e:e+2] != bytes(2):e+=2
            if e+2>PRESERVE[1]:raise ValueError(("wide source terminator", r["ID"]))
            source_text=b[off:e].decode("utf-16-be",errors="strict")
            if r["EN"] != source_text or r["TR"] != source_text:raise ValueError(("wide source preserved exactly",r["ID"]))
            wide_seen.add(off)
            continue
        if off not in eski:
            raise ValueError(("CSV ID DOL isaretçilerinde yok", r["ID"]))
        if disp(eski[off]) != r["EN"]:
            raise ValueError(("CSV EN uyuşmuyor", r["ID"]))
        if IMZA.findall(r["EN"]) != IMZA.findall(r["TR"]):
            raise ValueError(("CSV kontrol baytı/yer tutucu sırası değişmiş", r["ID"]))
        if r["EN"].count("\n") != r["TR"].count("\n"):
            raise ValueError(("CSV satır sonu sayısı değişmiş", r["ID"]))
        tr_by_off[off] = enc(r["TR"])
    if wide_seen != {f for _,f,_ in wide_ptrs}:raise ValueError("wide native source rows missing")
    eksik = sorted(set(eski) - set(tr_by_off))
    if eksik:
        raise ValueError(("CSV'de eşlenmeyen isaretçi hedefleri", [hex(x) for x in eksik]))

    # benzersiz içerikler; büyükten küçüğe ilk-uyar yerleştirme
    icerikler = sorted(set(tr_by_off.values()), key=lambda x: (-len(x), x))
    serbest = [[lo, hi] for lo, hi in HACIMLER]
    yer = {}
    for ic in icerikler:
        gereken = len(ic) + 1
        for p in serbest:
            if p[1] - p[0] >= gereken:
                yer[ic] = p[0]
                p[0] += gereken
                break
        else:
            raise ValueError(("DOL havuzlarında yer kalmadı", len(ic), ic[:40]))
    toplam_tr = sum(len(x) + 1 for x in icerikler)
    kapasite = sum(hi - lo for lo, hi in HACIMLER)

    d = bytearray(b)
    for lo, hi in HACIMLER:
        d[lo:hi] = b"\x00" * (hi - lo)
    # korunacak UTF-16BE slogan bloğu zaten kopyada duruyor; HACIMLER onu atlar
    for ic, off in yer.items():
        d[off:off + len(ic)] = ic

    for ptr_off, old_fo, old_va in ptrs:
        ic = tr_by_off[old_fo]
        new_off = yer[ic]
        new_va = ofset_to_va(secs, new_off)
        struct.pack_into(">I", d, ptr_off, new_va)
    rapor = {"ptr": len(ptrs), "wide_ptr": len(wide_ptrs), "benzersiz": len(icerikler), "tr_bayt": toplam_tr,
             "kapasite": kapasite, "hacim_kullanimi": [(lo, hi) for lo, hi in HACIMLER],
             "serbest": [(lo, hi) for lo, hi in serbest]}
    return bytes(d), rapor


# ---------------------------------------------------------------- Font (RFNT)
def _cedilla(f: brfnt_tr.Font, base_ch: str, kod: int):
    base = f.matris(f.gid(base_ch))
    acc = f.matris(f.cmap[kod])
    alt = brfnt_tr.bbox(base)[3] + 1
    parca = acc[alt:]
    bx = brfnt_tr.bbox(parca)
    return brfnt_tr.kirp(parca, bx)


def _sayfa(m: list[list[int]], f: brfnt_tr.Font) -> bytes:
    if f.fmt != 2 or f.tw != 32 or f.th != 32 or f.cw != 30 or f.ch != 29 or f.rows * f.cols != 1:
        raise ValueError("Bu font düzeni için beklenen dışı TGLP")
    buf = bytearray(1024)
    for y in range(f.ch):
        for x in range(f.cw):
            v = m[y][x] & 0x0F
            if not v:
                continue
            px, py = x + 1, y + 1
            y_step = (py // 4) * (f.tw // 8) + px // 8
            addr = (4 * y_step + (py % 4)) * 8 + (px % 8)
            buf[addr] = (v << 4) | v
    return bytes(buf)


def font_isle(b: bytes) -> tuple[bytes, dict]:
    f = brfnt_tr.Font(b)
    bl = BK.bloklar(b)
    tglp = next(o for t, o, s in bl if t == "TGLP")
    cwdh = next(o for t, o, s in bl if t == "CWDH")
    cmaps = [(o, s) for t, o, s in bl if t == "CMAP"]
    finf = next(o for t, o, s in bl if t == "FINF")
    if f.cmap.get(0x8447) is None:
        raise ValueError("0x8447 Ç kodu yok")
    for ch, kod in [("Ç", 0x8447), ("ç", 0x8477), ("Ö", 0x8456), ("ö", 0x8487), ("Ü", 0x845c), ("ü", 0x848d)]:
        if f.cmap.get(kod) != f.cmap.get(ord(ch)) or kod not in f.cmap:
            pass
    # yeni glif matrisleri
    cgl_k = _cedilla(f, "c", 0x8477)
    cgl_b = _cedilla(f, "C", 0x8447)
    g_mat = f.matris(f.gid("g"))
    G_mat = f.matris(f.gid("G"))
    s_mat = f.matris(f.gid("s"))
    S_mat = f.matris(f.gid("S"))
    I_mat = f.matris(f.gid("I"))
    i_mat = f.matris(f.gid("i"))
    def gen(mat):
        bb = brfnt_tr.bbox(mat)
        return bb[2] - bb[0] + 1
    brv_k = brfnt_tr.breve(max(5, round(gen(g_mat) * 0.50)), max(3, round(f.ch * 0.115)))
    brv_b = brfnt_tr.breve(max(5, round(gen(G_mat) * 0.45)), max(3, round(f.ch * 0.115)))
    # fontun 'i' glifi noktasızdır (stilize); düzgün 'i' ve 'İ' için sentetik yuvarlak nokta
    nokta = [[0, 14, 14, 14, 0], [14, 14, 14, 14, 14], [14, 14, 14, 14, 14], [0, 14, 14, 14, 0]]
    def nokta_koy(mat, fnt):
        ret = [row[:] for row in mat]
        x0, y0, x1, y1 = brfnt_tr.bbox(ret)
        sol = (x0 + x1 + 1) // 2 - len(nokta[0]) // 2
        ust = max(0, y0 - 1 - len(nokta))
        brfnt_tr.yerlestir(ret, nokta, sol, ust)
        return ret
    i_noktali = nokta_koy(i_mat, f)
    I_noktali = nokta_koy(I_mat, f)
    matrisler = [
        brfnt_tr.breve_ekle(g_mat, brv_k, f),            # ğ
        brfnt_tr.breve_ekle(G_mat, brv_b, f),            # Ğ
        [row[:] for row in i_mat],                       # ı (taban i zaten noktasız)
        I_noktali,                                       # İ
        brfnt_tr.cengel_ekle(s_mat, cgl_k, f),           # ş
        brfnt_tr.cengel_ekle(S_mat, cgl_b, f),           # Ş
    ]
    metrikler = [f.metrik(f.gid(x)) for x in ("g", "G", "i", "I", "s", "S")]
    import native_editable as E
    if E.use_saved():
        matrisler, i_noktali = E.glyphs(b,f,matrisler,i_noktali,metrikler)
    # ASCII 'i' glifine de nokta ekle (Türkçe 'ı' ile ayrışsın)
    f.matris_yaz(f.gid("i"), i_noktali)

    eski_sayfa = f.sheets
    yeni_sayfa = eski_sayfa + len(matrisler)
    if f.per != 1:
        raise ValueError("Sayfa başına birden fazla glif beklenmiyordu")
    # TGLP
    tg_hdr = bytearray(b[tglp:tglp + 0x30])
    tex_start = tglp + 0x30
    tex_boy = eski_sayfa * f.sheet_size
    if tex_start + tex_boy != cwdh:
        raise ValueError(("TGLP sonu CWDH başlangıcı değil", hex(tex_start + tex_boy), hex(cwdh)))
    struct.pack_into(">I", tg_hdr, 4, 0x30 + yeni_sayfa * f.sheet_size)
    struct.pack_into(">H", tg_hdr, 16, yeni_sayfa)
    yeni_tex = bytes(f.tex) + b"".join(_sayfa(m, f) for m in matrisler)
    yeni_tglp = bytes(tg_hdr) + yeni_tex
    delta_tglp = len(yeni_tglp) - (cwdh - tglp)  # = 6*1024
    # CWDH
    cw_hdr = bytearray(b[cwdh:cwdh + 16])
    eski_cw_size = struct.unpack_from(">I", b, cwdh + 4)[0]
    eski_metrik = b[cwdh + 16: cwdh + 16 + eski_sayfa * 3]
    yeni_metrik = eski_metrik + b"".join(struct.pack(">bBB", *m) for m in metrikler)
    cw_payload = yeni_metrik + b"\x00" * ((4 - len(yeni_metrik) % 4) % 4)
    yeni_cw_size = 16 + len(cw_payload)
    struct.pack_into(">I", cw_hdr, 4, yeni_cw_size)
    struct.pack_into(">I", cw_hdr, 8, yeni_sayfa - 1)  # son glif kimliği
    yeni_cwdh = bytes(cw_hdr) + cw_payload
    delta_cwdh = len(yeni_cwdh) - (cmaps[0][0] - cwdh)
    # CMAP zinciri
    cmap1_start = cmaps[0][0]
    cmap_toplam = cmaps[-1][0] + cmaps[-1][1] - cmap1_start
    eski_cmap = bytearray(b[cmap1_start:cmap1_start + cmap_toplam])
    delta_cmap = delta_tglp + delta_cwdh
    yeni_cmap_start = cmap1_start + delta_cmap
    # yeni blok konumu
    yeni_blok_off = yeni_cmap_start + len(eski_cmap)
    hedef_gid = dict(zip(YENI_CMAP_KODLARI, range(eski_sayfa, yeni_sayfa)))
    first, last = YENI_CMAP_KODLARI[0], YENI_CMAP_KODLARI[-1]
    blok = bytearray(b"CMAP")
    blok += struct.pack(">I", 20 + 2 * (last - first + 1))
    # Appended CMAP is the final node, not a self-referential node.
    blok += struct.pack(">HHHHI", first, last, 1, 0, 0)
    for c in range(first, last + 1):
        blok += struct.pack(">H", hedef_gid.get(c, 0xFFFF))
    for i, (o, s) in enumerate(cmaps):
        rel = o - cmap1_start
        alan = yeni_cmap_start + rel + 16
        if i + 1 < len(cmaps):
            yeni_next = yeni_cmap_start + (cmaps[i + 1][0] - cmap1_start) + 8
        else:
            yeni_next = yeni_blok_off + 8
        struct.pack_into(">I", eski_cmap, rel + 16, yeni_next)
    # önek (RFNT başlığı + FINF)
    onek = bytearray(b[:tglp])
    yeni_tglp_off = tglp
    yeni_cwdh_off = yeni_tglp_off + len(yeni_tglp)
    struct.pack_into(">I", onek, finf + 0x10, yeni_tglp_off + 8)
    struct.pack_into(">I", onek, finf + 0x14, yeni_cwdh_off + 8)
    struct.pack_into(">I", onek, finf + 0x18, yeni_cmap_start + 8)
    yeni = bytes(onek) + yeni_tglp + yeni_cwdh + bytes(eski_cmap) + bytes(blok)
    struct.pack_into(">I", bytearray(yeni), 8, 0)  # check placeholder (not written)
    yeni = bytearray(yeni)
    struct.pack_into(">I", yeni, 8, len(yeni))
    assert struct.unpack_from(">H", b, 14)[0] == len(bl)
    struct.pack_into(">H", yeni, 14, len(bl) + 1)
    yeni = bytes(yeni)
    rapor = {"eski_sayfa": eski_sayfa, "yeni_sayfa": yeni_sayfa, "boyut": (len(b), len(yeni)),
             "glifler": dict(zip(("ğ", "Ğ", "ı", "İ", "ş", "Ş"), range(eski_sayfa, yeni_sayfa))),
             "cmap_kodlari": [hex(x) for x in YENI_CMAP_KODLARI]}
    return yeni, rapor


# ---------------------------------------------------------------- Ana
def main():
    if not DOL.is_file() or not FONT.is_file():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")
    if not CSV.is_file():
        raise SystemExit(f"CSV yok: {CSV}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")

    # Her iki çıktı da doğrulanabilir durumda olmadan mevcut yamaya dokunma.
    # Yama klasöründe kullanıcıya ait başka dosyalar varsa silinmez.
    dol_b = DOL.read_bytes()
    yeni_dol, dr = dol_isle(dol_b, rows)
    fb = FONT.read_bytes()
    yeni_fb, fr = font_isle(fb)
    import opening_subtitles as subtitles
    opening_parts, opening_count = subtitles.build(KAYNAK)
    import stage_subtitles as stages
    stage_parts, stage_count = stages.build(KAYNAK)
    import ui_safety as ui
    ui_parts, ui_count = ui.build(KAYNAK)
    import ui_labels as labels
    label_parts,label_count=labels.build(KAYNAK)
    (RI_KLASOR / "sys").mkdir(parents=True, exist_ok=True)
    (RI_KLASOR / "files").mkdir(parents=True, exist_ok=True)
    if not DOL_HEDEF.is_file() or DOL_HEDEF.read_bytes() != yeni_dol:
        DOL_HEDEF.write_bytes(yeni_dol)
    print(f"  main.dol: {len(dol_b)} bayt; {dr['ptr']} isaretçi, {dr['benzersiz']} benzersiz dize, "
          f"TR {dr['tr_bayt']}/{dr['kapasite']} bayt, serbest {dr['serbest']}")

    if not FONT_HEDEF.is_file() or FONT_HEDEF.read_bytes() != yeni_fb:
        FONT_HEDEF.write_bytes(yeni_fb)
    print(f"  MsgFont_eu.brfnt: {fr['boyut'][0]} -> {fr['boyut'][1]} bayt, "
          f"sayfa {fr['eski_sayfa']} -> {fr['yeni_sayfa']}, glifler {fr['glifler']}")

    for name,off,data in opening_parts:
        dst=RI_KLASOR/"files"/subtitles.filename(name)
        if not dst.is_file() or dst.read_bytes()!=data:dst.write_bytes(data)
    for name,off,data in stage_parts:
        dst=RI_KLASOR/"files"/stages.filename(name)
        if not dst.is_file() or dst.read_bytes()!=data:dst.write_bytes(data)
    for name,off,data in ui_parts:
        dst=RI_KLASOR/"files"/ui.filename(name)
        if not dst.is_file() or dst.read_bytes()!=data:dst.write_bytes(data)
    for name,off,data in label_parts:
        dst=RI_KLASOR/"files"/labels.filename(name)
        if not dst.is_file() or dst.read_bytes()!=data:dst.write_bytes(data)
    # Sparse archive regions are not standalone FST files.  Build explicit targets.
    from xml.etree import ElementTree as ET
    xml=YAMA/"riivolution"/(ID6+".xml")
    tree=ET.Element("wiidisc",version="1",root="/riivolution")
    ET.SubElement(tree,"id",game="R2VP",developer="01")
    section=ET.SubElement(ET.SubElement(tree,"options"),"section",name="Sin and Punishment 2")
    option=ET.SubElement(section,"option",name="Turkish text and subtitles",id="tr_yama",default="1")
    ET.SubElement(ET.SubElement(option,"choice",name="Enabled"),"patch",id="tr_patch")
    patch=ET.SubElement(tree,"patch",id="tr_patch")
    ET.SubElement(patch,"file",disc="main.dol",external=ID6+"/sys/main.dol")
    ET.SubElement(patch,"file",disc="/MsgFont_eu.brfnt",external=ID6+"/files/MsgFont_eu.brfnt")
    for name,off,data in opening_parts:
        ET.SubElement(patch,"file",disc="/texture_eu.arc",external=ID6+"/files/"+subtitles.filename(name),offset=hex(off),length=hex(len(data)),resize="false")
    for name,off,data in stage_parts:
        ET.SubElement(patch,"file",disc="/texture_eu.arc",external=ID6+"/files/"+stages.filename(name),offset=hex(off),length=hex(len(data)),resize="false")
    for name,off,data in ui_parts:
        ET.SubElement(patch,"file",disc="/texture_eu.arc",external=ID6+"/files/"+ui.filename(name),offset=hex(off),length=hex(len(data)),resize="false")
    for name,off,data in label_parts:
        ET.SubElement(patch,"file",disc="/texture_eu.arc",external=ID6+"/files/"+labels.filename(name),offset=hex(off),length=hex(len(data)),resize="false")
    ET.indent(tree);ET.ElementTree(tree).write(xml,encoding="utf-8",xml_declaration=True)
    print(f"  opening subtitle frames: {opening_count}, {len(opening_parts)} native sparse regions")
    print(f"  stage subtitle frames: {stage_count}, {len(stage_parts)} native sparse regions")
    print(f"  UI and strap text regions: {ui_count}, {len(ui_parts)} native sparse ranges")
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs) / 1024 / 1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
