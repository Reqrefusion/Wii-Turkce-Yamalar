#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Donkey Kong: Jungle Beat [R49P01] Türkçe yama üreticisi.

- Metin: Eu*/MessageData/Message.arc (Yaz0 + RARC) içindeki message.bmg
  (MESGbmg1; INF1 4 baytlık metin ofseti girişleri tablo başı = INF1+0x10,
  DAT1 UTF-16BE, 0x001A kaçışları). ceviri/message_tr.csv ile Türkçe BMG
  üretilir ve 6 dil arşivine de yazılır.
- Font: Eu*/LayoutData/Font.arc (Yaz0 + RARC, 5 RFNT):
  - messagefont28 (IA4): 6 harf brfnt_tr + eksik ç, Ç, ü, Ü sentetik eklenir
  - messagefontsimple28 (I4): 6 harf brfnt_tr ile eklenir
  - menufont48 (IA4): 3 yeni doku sayfası eklenip 12 Türkçe glif yazılır
  - miifont28 / picturefont değiştirilmez.
- Çıktı: yama/riivolution/R49P01.xml + 6 Message.arc + 6 Font.arc (12 dosya).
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

ID6 = "R49P01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
if not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
CSV = OYUN / "ceviri" / "message_tr.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"
DILLER = ["EuEnglish", "EuFrench", "EuGerman", "EuItalian", "EuSpanish", "EuDutch"]
TOKEN = re.compile(r"\[\[(\d+)\]\]")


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


# ---------------------------------------------------------------- BMG (R49P01)
def bmg_ayir(b: bytes):
    inf = 0x20
    assert b[inf:inf + 4] == b"INF1"
    inf_sz = struct.unpack_from(">I", b, inf + 4)[0]
    cnt, esz = struct.unpack_from(">HH", b, inf + 8)
    assert esz == 4
    dat = inf + inf_sz
    assert b[dat:dat + 4] == b"DAT1"
    dsz = struct.unpack_from(">I", b, dat + 4)[0]
    payload = dat + 8
    end = dat + dsz
    offs = list(struct.unpack_from(">%dI" % cnt, b, inf + 0x10))
    msgs = []
    for o in offs:
        p = payload + o
        parts = []
        escs = []
        cur = []
        while p + 1 < end:
            c = struct.unpack_from(">H", b, p)[0]
            if c == 0:
                break
            if c == 0x1A:
                if cur:
                    parts.append("".join(cur))
                    cur = []
                ln = b[p + 2]
                escs.append(b[p:p + ln])
                parts.append(f"[[{len(escs) - 1}]]")
                p += ln
            else:
                cur.append(chr(c))
                p += 2
        if cur:
            parts.append("".join(cur))
        msgs.append(("".join(parts), escs))
    return {"cnt": cnt, "esz": esz, "inf": inf, "inf_sz": inf_sz, "dat": dat, "dsz": dsz,
            "payload": payload, "offs": offs, "msgs": msgs, "b": b}


def bmg_yaz(v, tr_list):
    """İngilizce şablonun kaçış baytlarını kullanarak Türkçe BMG üretir."""
    b = v["b"]
    assert len(tr_list) == v["cnt"]
    # Preserve DAT1's native reserved empty string and trailing 32-byte alignment.
    payload = bytearray(b[v["payload"]:v["payload"] + v["offs"][0]])
    offs = []
    for i in range(v["cnt"]):
        tr = tr_list[i]
        offs.append(len(payload))
        pos = 0
        for m in TOKEN.finditer(tr):
            payload += tr[pos:m.start()].encode("utf-16-be")
            n = int(m.group(1))
            escs = v["msgs"][i][1]
            if n >= len(escs):
                raise ValueError(f"mesaj {i}: kaçış indeksi {n} yok ({len(escs)})")
            payload += escs[n]
            pos = m.end()
        payload += tr[pos:].encode("utf-16-be")
        payload += b"\x00\x00"
    payload += b"\x00" * (-(8 + len(payload)) % 32)
    dat = b"DAT1" + struct.pack(">I", 8 + len(payload)) + bytes(payload)
    inf_b = bytearray(b[v["inf"]:v["inf"] + v["inf_sz"]])
    struct.pack_into(">%dI" % v["cnt"], inf_b, 0x10, *offs)
    header = bytearray(b[:0x20])
    total = 0x20 + len(inf_b) + len(dat)
    struct.pack_into(">I", header, 8, total)
    out = bytes(header) + bytes(inf_b) + dat
    return out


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


TR12 = "çÇğĞıİöÖşŞüÜ"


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
    new=brfnt_tr.Font(bytes(out))
    assert new.cmap==f.cmap and new.sheets==sheets and new.tex[:len(f.tex)]==f.tex
    return new,start


def harf_ekle(veri: bytes, kullanilan: set[str]) -> bytes:
    f=brfnt_tr.Font(veri)
    hedefler=[c for c in TR12 if ord(c) not in f.cmap]
    if not hedefler:return veri
    dot,stem=_dot_masks(f)
    data={c:_turkish_planes(f,c,dot,stem) for c in hedefler}
    protected=set(kullanilan)|{chr(code) for code in f.cmap}
    new,start=_extend_cells(f,len(hedefler))
    pairs={}
    for gid,c in enumerate(hedefler,start):
        base,planes=data[c]
        new.metrik_yaz(gid,f.metrik(f.gid(base)))
        _write_planes(new,gid,planes)
        pairs[ord(c)]=gid
    brfnt_tr.cmap_ekle(new,pairs,protected)
    new.f[new.ptr:new.ptr+len(new.tex)]=new.tex
    new.arc[new.off:new.off+new.font_boyutu]=new.f
    return bytes(new.arc)


def build_font_archive(raw,kullanilan):
    d=yaz0_ac(raw) if raw[:4]==b"Yaz0" else raw
    _,_,ents=rarc_ayir(d)
    repl={}
    for e in ents:
        if e["name"] not in {"messagefont28.brfnt","messagefontsimple28.brfnt","menufont48.brfnt"}:continue
        n=harf_ekle(e["data"],kullanilan)
        from font_varliklari import apply
        n=apply(e["data"],n,e["name"])
        f=brfnt_tr.Font(n)
        if not all(ord(c) in f.cmap for c in TR12):raise ValueError("Eksik Türkçe karakter")
        repl[e["name"]]=n
        print(e["name"],len(e["data"]),"->",len(n),len(f.cmap))
    if len(repl)!=3:raise ValueError("Üç font bekleniyor")
    return yaz0_sik(rarc_yenile(d,repl))


# ---------------------------------------------------------------- Ana
def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--font-only",action="store_true")
    args=ap.parse_args()
    csv_raw=CSV.read_bytes()
    if args.font_only:
        with CSV.open(encoding="utf-8-sig",newline="") as handle:
            rows=list(csv.DictReader(handle))
        used=set(c for r in rows for c in TOKEN.sub("",r["TR"]) if c not in "\r\n")
        inputs={KAYNAK/d/"LayoutData/Font.arc":(KAYNAK/d/"LayoutData/Font.arc").read_bytes() for d in DILLER}
        outputs={FILES/d/"LayoutData/Font.arc":(FILES/d/"LayoutData/Font.arc").read_bytes() if (FILES/d/"LayoutData/Font.arc").exists() else None for d in DILLER}
        prepared={dst:build_font_archive(inputs[src],used) for src,dst in zip(inputs,outputs)}
        if CSV.read_bytes()!=csv_raw or any(k.read_bytes()!=v for k,v in inputs.items()) or any((k.read_bytes() if k.exists() else None)!=v for k,v in outputs.items()):
            raise RuntimeError("Font girdisi veya çıktısı değişti")
        for k,data in prepared.items():
            k.parent.mkdir(parents=True,exist_ok=True);k.write_bytes(data)
        return
    if not (KAYNAK / "EuEnglish" / "MessageData" / "Message.arc").is_file():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")

    with CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 269:
        raise ValueError(f"Beklenen 269 satır, bulunan {len(rows)}")
    rows.sort(key=lambda r: int(r["ID"]))
    if [int(r["ID"]) for r in rows] != list(range(269)):
        raise ValueError("CSV ID order/duplicates invalid")
    tr_list = [r["TR"] for r in rows]
    kullanilan: set[str] = set()
    for r in rows:
        kullanilan.update(c for c in TOKEN.sub("", r["TR"]) if c not in "\r\n")
    print(f"CSV: {len(rows)} mesaj, TR'de {len(kullanilan)} tekil karakter")

    # İngilizce BMG şablonu
    raw = (KAYNAK / "EuEnglish" / "MessageData" / "Message.arc").read_bytes()
    d = yaz0_ac(raw)
    _doff, _eabs, ents = rarc_ayir(d)
    eng_e = next(e for e in ents if e["name"] == "message.bmg")
    eng = bmg_ayir(eng_e["data"])
    for i, r in enumerate(rows):
        if (r["EN"] != eng["msgs"][i][0] or r["ESCS"] != ";".join(x.hex() for x in eng["msgs"][i][1])
                or TOKEN.findall(r["TR"]) != TOKEN.findall(r["EN"])):
            raise ValueError(f"CSV EN kaynakla uyuşmuyor (ID {i})")
    yeni_bmg = bmg_yaz(eng, tr_list)
    # doğrulama: geri oku, token ve kaçış sırası
    v2 = bmg_ayir(yeni_bmg)
    if v2["cnt"] != 269:
        raise RuntimeError("BMG kayıt sayısı değişti")
    def _sirali(tr):
        say = [0]
        def _r(m):
            s = f"[[{say[0]}]]"
            say[0] += 1
            return s
        return TOKEN.sub(_r, tr)
    for i, r in enumerate(rows):
        dec, escs = v2["msgs"][i]
        bek_escs = [eng["msgs"][i][1][int(m.group(1))] for m in TOKEN.finditer(r["TR"])]
        # bmg_ayir kaçışları görünüş sırasına göre numaralandırır; TR'de sıra değişmiş olabilir
        if dec != _sirali(r["TR"]) or escs != bek_escs:
            raise RuntimeError(f"BMG doğrulama hatası mesaj {i}: {dec[:50]!r}")
    print(f"message.bmg: {len(eng_e['data'])} -> {len(yeni_bmg)} bayt, 269 mesaj")

    FILES.mkdir(parents=True, exist_ok=True)

    # --- 6 dil Message.arc
    for dil in DILLER:
        arc = KAYNAK / dil / "MessageData" / "Message.arc"
        raw = arc.read_bytes()
        d = yaz0_ac(raw) if raw[:4] == b"Yaz0" else raw
        yeni_d = rarc_yenile(d, {"message.bmg": yeni_bmg})
        hedef = FILES / dil / "MessageData" / "Message.arc"
        hedef.parent.mkdir(parents=True, exist_ok=True)
        hedef.write_bytes(yaz0_sik(yeni_d))
        print(f"  {dil}/Message.arc: {len(raw)} -> {hedef.stat().st_size} bayt")

    # --- 6 dil Font.arc
    for dil in DILLER:
        raw=(KAYNAK/dil/"LayoutData/Font.arc").read_bytes()
        hedef=FILES/dil/"LayoutData/Font.arc"
        packed=build_font_archive(raw,kullanilan)
        hedef.parent.mkdir(parents=True,exist_ok=True)
        hedef.write_bytes(packed)

    riivolution_xml.uret(
        ID6, YAMA, "Donkey Kong: Jungle Beat Türkçe Yama",
        "Türkçe message.bmg + MessageFont28/Simple28/MenuFont48 Türkçe glifleri",
    )
    dosyalar = sorted(p for p in RI_KLASOR.rglob("*") if p.is_file())
    toplam = sum(p.stat().st_size for p in dosyalar)
    print(f"{len(dosyalar)} dosya, {toplam / 1024 / 1024:.2f} MB -> {RI_KLASOR}")


# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "R49P01")

if __name__ == "__main__":
    main()
