#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Super Paper Mario [R8PP01] Turkce yama ureticisi (US msg/*.txt + BFN font)."""
from __future__ import annotations
import csv, re, sys, os, tempfile
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml

ID6 = "R8PP01"
BASE = Path.home() / "AppData/Local/Temp/opencode/wii/R8PP01"
K = BASE / "kaynak/DATA/files"
UK = BASE / "kaynak_diller/files/msg/UK"
YAMA = OYUN / "yama"
CSV = OYUN / "ceviri" / "spm.csv"
UK_CSV = OYUN / "ceviri" / "uk_overrides.csv"
TRMAP = {"ğ": 0x80, "Ğ": 0x81, "ı": 0x83, "İ": 0x85, "ş": 0x86, "Ş": 0x87}
KAYNAK = {"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"}
KURBAN = "ßñÑ¿¡ÃãÕõÅåØø"  # Türkçe metinde geçmez; hücreleri Türkçe harfe verilebilir
FALLBACK = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", "\u00a0": " "}


def enc(s: str) -> bytes:
    out = bytearray()
    for ch in s:
        if ch in TRMAP:
            out.append(TRMAP[ch])
        else:
            ch = FALLBACK.get(ch, ch)
            try:
                out += ch.encode("latin1")
            except UnicodeEncodeError:
                raise ValueError(f"Desteklenmeyen karakter: {ch!r}")
    return bytes(out)


def chunks(b):
    o = 0x20; out = []
    while o + 8 <= len(b):
        tag = b[o:o + 4].decode("latin1"); sz = int.from_bytes(b[o + 4:o + 8], "big")
        out.append((tag, o, sz)); o += sz
    return out


def maps_oku(b):
    m = {}
    for tag, o, sz in chunks(b):
        if tag != "MAP1":
            continue
        typ, st, en, cnt = [int.from_bytes(b[o + 8 + 2 * i:o + 10 + 2 * i], "big") for i in range(4)]
        if typ == 2:
            for i in range(cnt):
                m.setdefault(st + i, int.from_bytes(b[o + 16 + 2 * i:o + 18 + 2 * i], "big"))
        else:
            for i in range(cnt):
                k = int.from_bytes(b[o + 16 + 4 * i:o + 18 + 4 * i], "big")
                m.setdefault(k, int.from_bytes(b[o + 18 + 4 * i:o + 20 + 4 * i], "big"))
    return m


def pix_al(tex, gid, cols=21):
    col, row = gid % cols, gid // cols
    m = []
    for yy in range(24):
        rr = []
        for xx in range(24):
            X, Y = col * 24 + xx, row * 24 + yy
            off = ((Y // 8) * 64 + (X // 8)) * 32 + (Y % 8) * 4 + (X % 8) // 2
            byte = tex[off]
            rr.append((byte & 15) if (X % 2) else (byte >> 4))
        m.append(rr)
    return m


def pix_yaz(tex, gid, m, cols=21):
    col, row = gid % cols, gid // cols
    for yy in range(24):
        for xx in range(24):
            X, Y = col * 24 + xx, row * 24 + yy
            off = ((Y // 8) * 64 + (X // 8)) * 32 + (Y % 8) * 4 + (X % 8) // 2
            v = m[yy][xx] & 15
            if X % 2:
                tex[off] = (tex[off] & 0xF0) | v
            else:
                tex[off] = (tex[off] & 0x0F) | (v << 4)


def bbox(m):
    ys = [y for y in range(24) if any(m[y])]
    xs = [x for y in range(24) for x in range(24) if m[y][x]]
    return min(xs), min(ys), max(xs), max(ys)


def dotless(m):
    out = [r[:] for r in m]
    rows = [y for y in range(24) if any(out[y])]
    if not rows:
        return out
    y = rows[0]
    while y < 24 and any(out[y]):
        y += 1
    while y < 24 and not any(out[y]):
        y += 1
    if y >= 24:
        return out
    for k in range(rows[0], y):
        out[k] = [0] * 24
    return out


def add_dot(base, dotm):
    out = [r[:] for r in base]
    rows = [y for y in range(24) if any(dotm[y])]
    dot = dotm[rows[0]:rows[0] + 3]
    ys = [y for y in range(len(dot)) if any(dot[y])]
    xs = [x for x in range(24) if any(dot[y][x] for y in range(len(dot)))]
    if not ys or not xs:
        return out
    x0, y0, x1, y1 = bbox(out)
    px = int(round((x0 + x1) / 2 - (xs[-1] - xs[0]) / 2))
    py = max(0, y0 - 1 - (ys[-1] + 1))
    for yy in range(len(dot)):
        for xx in range(xs[0], xs[-1] + 1):
            if dot[yy][xx] and 0 <= py + yy < 24 and 0 <= px + xx - xs[0] < 24:
                out[py + yy][px + xx - xs[0]] = max(out[py + yy][px + xx - xs[0]], dot[yy][xx])
    return out


def add_breve(base, w):
    out = [r[:] for r in base]
    x0, y0, x1, y1 = bbox(out)
    cx = (x0 + x1) / 2
    yb = y0 - 3
    if yb < 0:
        # glifi asagi kaydir
        shift = -yb
        out = [[0] * 24 for _ in range(shift)] + out[:24 - shift]
        yb = 0
    for i in range(w):
        t = (i - (w - 1) / 2) / max(0.5, (w - 1) / 2)
        yy = yb + round((1 - t * t) * 1.4)
        x = int(round(cx - (w - 1) / 2)) + i
        for k in range(2):
            if 0 <= yy + k < 24 and 0 <= x < 24:
                out[yy + k][x] = 15
    return out


def add_cedilla(base):
    out = [r[:] for r in base]
    x0, y0, x1, y1 = bbox(out)
    cx = (x0 + x1 + 1) // 2
    yb = y1 + 1
    for k in range(4):
        if yb + k < 24:
            out[yb + k][cx] = 15
            if cx + 1 < 24:
                out[yb + k][cx + 1] = 15
    if yb + 3 < 24 and cx >= 1:
        out[yb + 3][cx - 1] = 15
    return out



def font_isle(b: bytes) -> bytes:
    """Extend real BFN glyph ranges, widths and sorted sparse map; keep original cells."""
    assert b[:8] == b"FONTbfn1"
    mm = maps_oku(b)
    cl = chunks(b)
    wid = next((o, sz) for tag, o, sz in cl if tag == "WID1")
    mo, msz = next((o, sz) for tag, o, sz in cl if tag == "MAP1" and int.from_bytes(b[o + 8:o + 10], "big") == 3)
    gly, gsz = next((o, sz) for tag, o, sz in cl if tag == "GLY1")
    start = int.from_bytes(b[gly+8:gly+10],"big")
    end = int.from_bytes(b[gly+10:gly+12],"big")
    first = end+1
    assert start==0 and set(mm.values())==set(range(first))
    assert int.from_bytes(b[wid[0]+8:wid[0]+10],"big")==0
    assert int.from_bytes(b[wid[0]+10:wid[0]+12],"big")==end
    assert b[gly+12:gly+30] == bytes.fromhex("001800180001000000000015000802000100")
    tex = bytearray(b[gly+32:gly+gsz])
    assert len(tex)%65536==0
    base = {c: pix_al(tex, mm[ord(c)]) for c in "gGiIsS"}
    yeni = {"ı":dotless(base["i"]), "İ":add_dot(base["I"],base["i"]),
            "ğ":add_breve(base["g"],7), "Ğ":add_breve(base["G"],9),
            "ş":add_cedilla(base["s"]), "Ş":add_cedilla(base["S"])}
    kodlar = "ğĞıİşŞ"
    assert all(TRMAP[c] not in mm for c in kodlar)
    # Oyun yalnız ilk doku sayfasını çiziyor: ikinci sayfaya düşen harf ekranda boş kalır.
    # Sayfada yer kalmazsa Türkçe metinde geçmeyen harflerin hücreleri kullanılır.
    sayfa=len(tex)//65536
    yuvalar=list(range(first,min(first+6,sayfa*168)))
    for c in KURBAN:
        if len(yuvalar)<6 and ord(c) in mm: yuvalar.append(mm[ord(c)])
    assert len(set(yuvalar))==6
    for idx,c in enumerate(kodlar):
        gid=yuvalar[idx]
        assert bbox(yeni[c]) and yeni[c]!=base[KAYNAK[c]]
        sheet=gid//168; cell=gid%168
        tmp=bytearray(tex[sheet*65536:(sheet+1)*65536])
        pix_yaz(tmp,cell,yeni[c])
        tex[sheet*65536:(sheet+1)*65536]=tmp
    pieces=[]
    for tag,o,sz in cl:
        chunk=bytearray(b[o:o+sz])
        if o==mo:
            cnt=int.from_bytes(chunk[14:16],"big")
            pairs=[(int.from_bytes(chunk[16+4*i:18+4*i],"big"),int.from_bytes(chunk[18+4*i:20+4*i],"big")) for i in range(cnt)]
            pairs+= [(TRMAP[c],yuvalar[i]) for i,c in enumerate(kodlar)]
            pairs.sort()
            chunk=chunk[:16]+b"".join(k.to_bytes(2,"big")+v.to_bytes(2,"big") for k,v in pairs)
            chunk[14:16]=len(pairs).to_bytes(2,"big")
            chunk.extend(bytes((-len(chunk))%32))
        elif o==wid[0]:
            old=bytes(chunk)
            son=max(first-1,*yuvalar)
            chunk=chunk[:12+2*first]+bytes(2*(son-first+1))
            for gid,c in zip(yuvalar,kodlar):
                src_gid=mm[ord(KAYNAK[c])]
                chunk[12+2*gid:14+2*gid]=old[12+2*src_gid:14+2*src_gid]
            chunk[10:12]=son.to_bytes(2,"big")
            chunk.extend(bytes((-len(chunk))%32))
        elif o==gly:
            chunk=chunk[:32]+tex
            chunk[10:12]=max(first-1,*yuvalar).to_bytes(2,"big")
        chunk[4:8]=len(chunk).to_bytes(4,"big")
        pieces.append(chunk)
    res=bytearray(b[:0x20])+b"".join(pieces)
    res[8:12]=len(res).to_bytes(4,"big")
    patched=maps_oku(res)
    assert all(patched[k]==v for k,v in mm.items())
    assert all(patched[TRMAP[c]]==yuvalar[i] for i,c in enumerate(kodlar))
    return bytes(res)


# XML's disc /msg/... and /font/... are the real DATA FST paths, not WIT extraction prefixes.
CONTROL=re.compile(r"<[^<>]*>|%(?:\d+)?[sd]|[ØÞ®²³©]")
def tokens(s):
    return CONTROL.findall(s)

def source_records(folder):
    for path in sorted(folder.glob("*.txt")):
        raw=path.read_bytes()
        parts=raw.split(b"\0")
        assert raw.endswith(b"\0") and len(parts)%2==1
        for i in range(0,len(parts)-1,2):
            yield path.name,parts[i],parts[i+1]

def text_outputs(rows, locale, source, overrides):
    output={}
    cnt=0
    native=list(source_records(source))
    assert len(native)==len(rows)==8538
    for i,(r,(name,key,raw)) in enumerate(zip(rows,native)):
        k=Path(name).stem+"|"+key.decode("latin1")
        en=raw.decode("latin1")
        assert r["anahtar"]==k,(i,k,r["anahtar"])
        if locale=="US": assert r["EN"]==en,(i,k)
        t=r["TR"] if locale=="US" else overrides.get(i,r["TR"])
        if not t: t=en # untranslated/empty native rows never lose their control codes
        assert tokens(t)==tokens(en),(locale,i,k,tokens(en),tokens(t))
        assert "\0" not in t
        translated=enc(t)
        if translated!=raw: cnt+=1
        output.setdefault(name,bytearray()).extend(key+b"\0"+translated+b"\0")
    return {f"files/msg/{locale}/{k}":bytes(v) for k,v in output.items()},cnt

def write_atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=path.name+".",suffix=".tmp",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f: f.write(data)
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)

def main():
    rows=list(csv.DictReader(CSV.open(encoding="utf-8-sig",newline="")))
    native=list(source_records(UK))
    overrides={}
    for r in csv.DictReader(UK_CSV.open(encoding="utf-8-sig",newline="")):
        i=int(r["index"]); name,key,raw=native[i]
        assert i not in overrides
        assert r["anahtar"]==Path(name).stem+"|"+key.decode("latin1")
        assert r["EN_UK"]==raw.decode("latin1")
        overrides[i]=r["TR"]
    outputs={}
    for lang,folder in [("US",K/"msg/US"),("UK",UK)]:
        o,num=text_outputs(rows,lang,folder,overrides)
        outputs.update(o); print(lang,len(o),"dosya, degisen",num)
    for lang in ["US","EU"]:
        name="font/papermarioset_"+lang+".bfn"
        import font_assets
        source_font=(K/name).read_bytes()
        outputs["files/"+name]=font_assets.apply(lang,source_font,font_isle(source_font))
    # All resources are prevalidated before overwriting exactly these game-local files.
    hedef=YAMA/"riivolution"/ID6
    for name,data in outputs.items():
        write_atomic(hedef/name,data)
    xml=riivolution_xml.uret(ID6,YAMA,"Super Paper Mario Türkçe Yama","UK ve US native mesajlar + EU/US BFN font")
    print("dosyalar",len(outputs),"XML",xml)
    return 0

if __name__=="__main__":
    raise SystemExit(main())
