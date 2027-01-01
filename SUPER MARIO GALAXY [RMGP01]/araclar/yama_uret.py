#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Super Mario Galaxy [RMGP01] Türkçe yama üreticisi.

- Metin: files/Eu*/MessageData/Message.arc (RARC + Yaz0) içindeki message.bmg
  (SMG BMG: 2464 kayıt, INF1 12 baytlık girişlerde metin ofseti +8'de, DAT1
  UTF-16BE, 0x001A kaçışları). ceviri/message_tr.csv ile Türkçe BMG üretilir,
  6 dil arşivinin tamamına yazılır.
- Font: files/LayoutData/Font.arc (RARC + Yaz0) içindeki messagefont26,
  cinemafont26, menufont64 BRFNT dosyalarına Türkçe glifler eklenir.
- Çıktı: yama/riivolution/RMGP01/files/... + RMGP01.xml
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
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
import brfnt_tr  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "RMGP01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
if not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
CSV = OYUN / "ceviri" / "message_tr.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"


# ---------------------------------------------------------------- Yaz0
def yaz0_ac(b: bytes) -> bytes:
    n = struct.unpack_from(">I", b, 4)[0]
    out = bytearray()
    p = 0x10
    while len(out) < n:
        fl = b[p]
        p += 1
        for i in range(8):
            if len(out) >= n:
                break
            if fl & (0x80 >> i):
                out.append(b[p])
                p += 1
            else:
                a, bb = b[p], b[p + 1]
                p += 2
                d = ((a & 0xF) << 8) | bb
                ln = a >> 4
                if ln == 0:
                    ln = b[p] + 0x12
                    p += 1
                else:
                    ln += 2
                for _ in range(ln):
                    out.append(out[-d - 1])
    return bytes(out)


def yaz0_sik(b: bytes) -> bytes:
    out = bytearray(b"Yaz0") + struct.pack(">I", len(b)) + b"\x00" * 8
    p = 0
    while p < len(b):
        parca = b[p:p + 8]
        p += len(parca)
        fl = 0
        for i in range(len(parca)):
            fl |= 0x80 >> i
        out.append(fl)
        out += parca
    return bytes(out)


# ---------------------------------------------------------------- RARC
def rarc_ayir(d: bytes):
    if d[:4] != b"RARC":
        raise ValueError("RARC değil")
    data_off = 0x20 + struct.unpack_from(">I", d, 0x0C)[0]
    num_nodes, node_off, num_entries, entry_off, str_size, str_off = struct.unpack_from(">IIIIII", d, 0x20)
    entry_abs = 0x20 + entry_off
    str_abs = 0x20 + str_off

    def cstr(o):
        e = d.index(b"\x00", str_abs + o)
        return d[str_abs + o:e].decode("latin1")

    ents = []
    for i in range(num_entries):
        idx, h, fl, name_ofs, doff, size, unk = struct.unpack_from(">HHHHIII", d, entry_abs + i * 20)
        ents.append({"i": i, "idx": idx, "flags": fl, "name": cstr(name_ofs),
                     "doff": doff, "size": size, "data": d[data_off + doff:data_off + doff + size]})
    return data_off, entry_abs, ents


def rarc_yenile(d: bytes, repl: dict) -> bytes:
    data_off, entry_abs, ents = rarc_ayir(d)
    body = bytearray(d[:data_off])
    newdata = bytearray()
    cur = 0
    # dosyaları eski veri ofseti sırasına göre yeniden paketle
    files = sorted((e for e in ents if e["idx"] != 0xFFFF), key=lambda e: e["doff"])
    for e in files:
        pad = (-cur) & 0x1F
        if pad:
            newdata += b"\x00" * pad
            cur += pad
        veri = repl.get(e["name"], e["data"])
        struct.pack_into(">II", body, entry_abs + e["i"] * 20 + 8, cur, len(veri))
        newdata += veri
        cur += len(veri)
    pad = (-cur) & 0x1F
    if pad:
        newdata += b"\x00" * pad
    total = data_off + len(newdata)
    struct.pack_into(">I", body, 0x04, total)
    struct.pack_into(">I", body, 0x10, len(newdata))
    struct.pack_into(">I", body, 0x14, len(newdata))
    return bytes(body) + bytes(newdata)


# ---------------------------------------------------------------- BMG (SMG)
def bmg_ayir(b: bytes):
    if b[:8] != b"MESGbmg1" or b[0x20:0x24] != b"INF1":
        raise ValueError("SMG BMG / INF1 başlığı geçersiz")
    inf = 0x20
    inf_sz = struct.unpack_from(">I", b, inf + 4)[0]
    cnt, esz = struct.unpack_from(">HH", b, inf + 8)
    if esz != 12 or inf_sz < 32 + cnt * esz:
        raise ValueError("INF1 giriş boyutu geçersiz")
    # SMG uses a 32-byte INF1 header (not the generic BMG 16-byte header).
    start = inf + 32
    dat = inf + inf_sz
    if b[dat:dat + 4] != b"DAT1":
        raise ValueError("DAT1 bulunamadı")
    dsz = struct.unpack_from(">I", b, dat + 4)[0]
    payload = dat + 8
    plen = dsz - 8
    end = dat + dsz
    if dsz < 10 or end > len(b):
        raise ValueError("DAT1 boyutu geçersiz")
    msgs = []
    offsets = []
    for i in range(cnt):
        e = start + i * esz
        off = struct.unpack_from(">I", b, e + 8)[0]
        offsets.append(off)
        if off == 0:
            msgs.append(("", []))
            continue
        if off >= plen or off % 2:
            raise ValueError(f"DAT1 ofseti geçersiz: {i}, {off}")
        p = payload + off
        parts = []
        escs = []
        cur = bytearray()
        terminated = False
        while p + 1 < end:
            c = struct.unpack_from(">H", b, p)[0]
            if c == 0:
                terminated = True
                break
            if c == 0x1A:
                if cur:
                    parts.append(cur.decode("utf-16-be"))
                    cur.clear()
                if p + 2 >= end:
                    raise ValueError(f"Eksik kaçış: {i}")
                ln = b[p + 2]
                if ln < 4 or ln % 2 or p + ln > end:
                    raise ValueError(f"Kaçış boyutu geçersiz: {i}, {ln}")
                escs.append(b[p:p + ln])
                parts.append(f"[[{len(escs) - 1}]]")
                p += ln
            else:
                cur += b[p:p + 2]
                p += 2
        if not terminated:
            raise ValueError(f"Sonlandırılmamış mesaj: {i}")
        if cur:
            parts.append(cur.decode("utf-16-be"))
        msgs.append(("".join(parts), escs))
    total = struct.unpack_from(">I", b, 8)[0]
    if total != end:
        raise ValueError("SMG BMG boyut alanı DAT1 sonuyla eşleşmiyor")
    return {
        "b": b, "inf": inf, "inf_sz": inf_sz, "cnt": cnt, "esz": esz,
        "start": start, "dat": dat, "payload": payload, "plen": plen,
        "msgs": msgs, "offsets": offsets, "total": total,
    }


def bmg_kodla(text: str, escapes: list[bytes]) -> bytes:
    tags = [int(n) for n in re.findall(r"\[\[(\d+)\]\]", text)]
    if sorted(tags) != list(range(len(escapes))):
        raise ValueError(f"Kaçışlar eksik, yinelenmiş veya tanımsız: {tags}")
    if "\x00" in text or "\x1a" in text:
        raise ValueError("Metinde ham kontrol karakteri var")
    # Permit reordering a complete control token for grammar; never drop or
    # duplicate one. Independent round-trip validation uses raw token bytes.
    out = bytearray()
    p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", text):
        out += text[p:m.start()].encode("utf-16-be")
        out += escapes[int(m.group(1))]
        p = m.end()
    out += text[p:].encode("utf-16-be")
    return bytes(out)


def bmg_yaz(v, tr_list):
    b = v["b"]
    inf = v["inf"]
    inf_sz = v["inf_sz"]
    cnt = v["cnt"]
    esz = v["esz"]
    start = v["start"]
    if len(tr_list) != cnt:
        raise ValueError(f"Mesaj sayısı eşleşmiyor: {len(tr_list)}, {cnt}")
    inf_b = bytearray(b[inf:inf + inf_sz])
    local_entry = start - inf
    payload = bytearray(b"\x00\x00")
    cache = {}
    for i, tr in enumerate(tr_list):
        if v["offsets"][i] == 0:
            if tr:
                raise ValueError(f"Yok olan mesaj için metin verilmiş: {i}")
            off = 0
        else:
            enc = bmg_kodla(tr, v["msgs"][i][1])
            if enc in cache:
                off = cache[enc]
            else:
                off = len(payload)
                cache[enc] = off
                payload += enc + b"\x00\x00"
        struct.pack_into(">I", inf_b, local_entry + i * esz + 8, off)
    # Original DAT1 and subsequent FLW1 / FLI1 sections start on 32-byte boundaries.
    payload += b"\x00" * (-(8 + len(payload)) % 32)
    dat1 = b"DAT1" + struct.pack(">I", 8 + len(payload)) + bytes(payload)
    header = bytearray(b[:0x20])
    new_total = 0x20 + len(inf_b) + len(dat1)
    struct.pack_into(">I", header, 8, new_total)
    # SMG's declared length ends at DAT1; preserve trailing flow/label bytes exactly.
    trailing = b[v["total"]:]
    return bytes(header) + bytes(inf_b) + dat1 + trailing


# ---------------------------------------------------------------- BRFNT ek
def _glyph_planes(f, gid):
    high = f.matris(gid)
    if f.fmt != 2:
        return [high]
    sheet, x0, y0 = f.hucre(gid)
    low = [[f.tex[f._adres(x0+x, y0+y, sheet)[0]] & 15
            for x in range(f.cw)] for y in range(f.ch)]
    return [high, low]


def _write_planes(f, gid, planes):
    f.matris_yaz(gid, planes[0])
    if f.fmt == 2:
        sheet, x0, y0 = f.hucre(gid)
        for y in range(f.ch):
            for x in range(f.cw):
                addr = f._adres(x0+x, y0+y, sheet)[0]
                f.tex[addr] = (planes[0][y][x] << 4) | planes[1][y][x]


def _dot_masks(f):
    """SMG cinema/menu dots touch their stems in the outline channel."""
    source = _glyph_planes(f, f.gid("i"))
    core = source[-1]
    bb = brfnt_tr.bbox(core)
    xheight = brfnt_tr.bbox(_glyph_planes(f, f.gid("o"))[-1])[1]
    # Look for the narrow connector at the actual dot/stem boundary.
    lo = max(bb[1]+2, xheight-round(f.ch*.10))
    hi = min(bb[3]-2, xheight+round(f.ch*.13))
    if lo > hi:
        raise ValueError("i glifinin ayrım noktası bulunamadı")
    split = min(range(lo,hi+1), key=lambda y:(sum(core[y]), abs(y-xheight)))
    dot = [plane[:split] for plane in source]
    box = brfnt_tr.bbox(dot[0])
    dot = [brfnt_tr.kirp(plane,box) for plane in dot]
    stem = [[[0]*f.cw if y<split else row[:] for y,row in enumerate(plane)] for plane in source]
    return dot, stem


def _attach_mark(f, base, mark, bottom=False):
    """Use one placement/shift for both IA4 channels, retaining source outlines."""
    x0,y0,x1,y1 = brfnt_tr.bbox(base[0])
    w,h = len(mark[0][0]),len(mark[0])
    left = max(0,min(f.cw-w,(x0+x1+1-w)//2))
    if bottom:
        top=y1+1
        shift=min(0,f.ch-top-h)
    else:
        top=y0-h-1
        shift=max(0,-top)
    result=[brfnt_tr.kaydir(plane,0,shift,f.cw,f.ch) for plane in base]
    for plane,part in zip(result,mark):
        brfnt_tr.yerlestir(plane,part,left,top+shift)
    return result


def _turkish_planes(f, hedef, dot, stem):
    base = {"ğ":"g","Ğ":"G","ı":"i","İ":"I","ş":"s","Ş":"S",
            "ç":"c","Ç":"C","ö":"o","Ö":"O","ü":"u","Ü":"U"}[hedef]
    if hedef=="ı":
        return base,stem
    planes=_glyph_planes(f,f.gid(base))
    if hedef=="İ":
        return base,_attach_mark(f,planes,dot)
    if hedef in "öÖüÜ":
        # Two actual dot masks; same spacing in every channel.
        mark=[]
        for part in dot:
            gap=max(1,len(part[0])//2)
            mark.append([row+[0]*gap+row for row in part])
        return base,_attach_mark(f,planes,mark)
    if hedef in "ğĞ":
        box=brfnt_tr.bbox(planes[0])
        mask=brfnt_tr.breve(max(5,round((box[2]-box[0]+1)*.48)),max(3,round(f.ch*.115)))
    else:
        mask=brfnt_tr.cengel_maskesi(f)
    marks=[mask for _ in planes]
    return base,_attach_mark(f,planes,marks,bottom=hedef in "çÇşŞ")


def font_duzelt(veri: bytes, ad: str, kullanilan: set[str]) -> bytes:
    if ad == "messagefont26.brfnt":
        return brfnt_tr.font_isle(veri,kullanilan)[0]
    f=brfnt_tr.Font(veri)
    hedefler=[c for c in "çÇğĞıİöÖşŞüÜ" if ord(c) not in f.cmap]
    if not hedefler:
        return veri
    dot,stem=_dot_masks(f)
    kaynak={f.gid(c) for c in "cCgGiIoOsSuUçÇğĞıİöÖşŞüÜ" if ord(c) in f.cmap}
    donors=brfnt_tr._donor_sec(f,kullanilan,kaynak,hedefler)
    for hedef,dg in donors.items():
        base,planes=_turkish_planes(f,hedef,dot,stem)
        f.metrik_yaz(dg,f.metrik(f.gid(base)))
        _write_planes(f,dg,planes)
    brfnt_tr.cmap_ekle(f,{ord(c):gid for c,gid in donors.items()},kullanilan)
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex
    f.arc[f.off:f.off+f.font_boyutu]=f.f
    return bytes(f.arc)


def build_font_archive(raw: bytes, kullanilan: set[str]) -> bytes:
    font_d = yaz0_ac(raw)
    _doff, _eoff, fents = rarc_ayir(font_d)
    repl = {}
    for e in fents:
        if e["name"] in ("messagefont26.brfnt", "cinemafont26.brfnt", "menufont64.brfnt"):
            yeni = font_duzelt(e["data"], e["name"], kullanilan)
            from font_varliklari import apply
            yeni = apply(e["data"], yeni, e["name"], kullanilan)
            fobj = brfnt_tr.Font(yeni)
            gerekli = set("çÇöÖüÜğĞıİşŞ")
            if e["name"] == "messagefont26.brfnt":
                gerekli |= kullanilan
            eksik = sorted(c for c in gerekli if ord(c) not in fobj.cmap)
            if eksik:
                raise RuntimeError(f"{e['name']} eksik karakter: {eksik}")
            repl[e["name"]] = yeni
            print(f"  font {e['name']}: {len(e['data'])} -> {len(yeni)} bayt")
    if len(repl) != 3:
        raise ValueError("Tam üç Türkçe font bekleniyor")
    return yaz0_sik(rarc_yenile(font_d, repl))


# ---------------------------------------------------------------- Ana
def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, default=KAYNAK)
    ap.add_argument("--csv", type=Path, default=CSV)
    ap.add_argument("--output-dir", type=Path, default=RI_KLASOR)
    ap.add_argument("--text-only", action="store_true", help="Font ve XML dosyalarına dokunma")
    ap.add_argument("--font-only", action="store_true", help="Yalnız Font.arc güncelle; metin ve XML değişmez")
    args = ap.parse_args()
    if args.font_only and args.text_only:
        ap.error("--font-only ve --text-only birlikte kullanılamaz")
    source, output = args.source, args.output_dir
    files = output / "files"
    if args.font_only:
        # Prepare the entire replacement and recheck input/output snapshots.
        csv_raw = args.csv.read_bytes()
        font_arc = source / "LayoutData" / "Font.arc"
        font_raw = font_arc.read_bytes()
        target = files / "LayoutData" / "Font.arc"
        old = target.read_bytes() if target.exists() else None
        rows = list(csv.DictReader(csv_raw.decode("utf-8-sig").splitlines(keepends=True)))
        used = set().union(*(set(re.sub(r"\[\[(\d+)\]\]", "", row["TR"])) for row in rows))
        used.difference_update("\n\r")
        packed_font = build_font_archive(font_raw, used)
        if args.csv.read_bytes() != csv_raw or font_arc.read_bytes() != font_raw or (target.read_bytes() if target.exists() else None) != old:
            raise RuntimeError("Font girdisi/çıktısı işlem sırasında değişti; yeniden deneyin")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(packed_font)
        print(f"Font.arc: {len(packed_font)} bayt -> {target}")
        return
    eng_arc = source / "EuEnglish" / "MessageData" / "Message.arc"
    if not eng_arc.is_file():
        raise SystemExit(f"Kaynak bulunamadı: {eng_arc}")
    eng_d = yaz0_ac(eng_arc.read_bytes())
    _doff, _eoff, ents = rarc_ayir(eng_d)
    eng_e = next(e for e in ents if e["name"] == "message.bmg")
    v = bmg_ayir(eng_e["data"])
    with args.csv.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != v["cnt"]:
        raise ValueError(f"Mesaj sayısı eşleşmiyor: {len(rows)} / {v['cnt']}")
    for i, row in enumerate(rows):
        if row["ID"] != str(i) or row["EN"] != v["msgs"][i][0]:
            raise ValueError(f"CSV kaynak veya sıra uyuşmazlığı: {i}")
    tr_list = [r["TR"] for r in rows]
    kullanilan = set()
    for t in tr_list:
        kullanilan.update(re.sub(r"\[\[(\d+)\]\]", "", t))
    kullanilan.discard("\n")
    kullanilan.discard("\r")
    yeni_bmg = bmg_yaz(v, tr_list)
    v2 = bmg_ayir(yeni_bmg)
    if v2["total"] % 32 or [x == 0 for x in v["offsets"]] != [x == 0 for x in v2["offsets"]]:
        raise RuntimeError("DAT1 hizalama veya boş mesaj ofseti değişti")
    if v["b"][v["total"]:] != v2["b"][v2["total"]:]:
        raise RuntimeError("FLW1/FLI1 değişti")
    for i, tr in enumerate(tr_list):
        dec, dec_escs = v2["msgs"][i]
        if bmg_kodla(dec, dec_escs) != bmg_kodla(tr, v["msgs"][i][1]):
            raise RuntimeError(f"BMG doğrulama hatası mesaj {i}")
    print(f"message.bmg: {len(eng_e['data'])} -> {len(yeni_bmg)} bayt, {v['cnt']} kayıt")
    packed = {}
    dil_arc = sorted(source.glob("Eu*/MessageData/Message.arc"))
    if len(dil_arc) != 6:
        raise ValueError("Tam 6 kaynak dil arşivi bekleniyor")
    for arc in dil_arc:
        dil = arc.parent.parent.name
        raw = arc.read_bytes()
        d = yaz0_ac(raw)
        _, _, original = rarc_ayir(d)
        original_bmg = next(e["data"] for e in original if e["name"] == "message.bmg")
        loc = bmg_ayir(original_bmg)
        def metadata(bmg):
            return b"".join(bmg["b"][bmg["start"]+i*bmg["esz"]:bmg["start"]+i*bmg["esz"]+8] for i in range(bmg["cnt"]))
        if loc["cnt"] != v["cnt"] or metadata(loc) != metadata(v) or loc["b"][loc["total"]:] != v["b"][v["total"]:]:
            raise ValueError(f"{dil}: İngilizceyle uyumsuz akış/mesaj meta verisi")
        yeni_d = rarc_yenile(d, {"message.bmg": yeni_bmg})
        _, _, actual = rarc_ayir(yeni_d)
        before = {e["name"]: e["data"] for e in original if e["idx"] != 0xffff and e["name"] != "message.bmg"}
        after = {e["name"]: e["data"] for e in actual if e["idx"] != 0xffff and e["name"] != "message.bmg"}
        if before != after or next(e["data"] for e in actual if e["name"] == "message.bmg") != yeni_bmg:
            raise RuntimeError(f"{dil}: RARC doğrulama hatası")
        hedef = files / dil / "MessageData" / "Message.arc"
        packed[hedef] = yaz0_sik(yeni_d)
        print(f"  {dil}: {len(raw)} -> {len(packed[hedef])}")
    if not args.text_only:
        packed[files / "LayoutData" / "Font.arc"] = build_font_archive(
            (source / "LayoutData" / "Font.arc").read_bytes(), kullanilan)
    # Generate all inputs and validate them before touching only our output files.
    for target, data in packed.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if not args.text_only and output.resolve() == RI_KLASOR.resolve():
        riivolution_xml.uret(
            ID6, YAMA, "Super Mario Galaxy Türkçe Yama",
            "Türkçe Message.bmg + Font.arc Türkçe glifleri",
        )
    print(f"{len(packed)} dosya -> {output}")


# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "RMGP01")

if __name__ == "__main__":
    main()
