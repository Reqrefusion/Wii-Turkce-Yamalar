#!/usr/bin/env python3
"""Pikmin 1 (New Play Control) [R9IP01] Türkçe yama üreticisi."""
from __future__ import annotations
import csv, os, re, shutil, struct, subprocess, sys
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent; REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt")); sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr, riivolution_xml
ID6 = "R9IP01"; WBFS = Path(r"E:\wbfs\PIKMIN1 for Wii [R9IP01]\R9IP01.wbfs"); WIT = REPO / "araclar" / "wit" / "wit.exe"
KAYNAK = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6 / "kaynak"
if not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak"
CEVIRI = OYUN / "ceviri" / "msbt"; YAMA = OYUN / "yama"
DILLER = {"EngEU": "EngEU", "FreEU": "FreEU", "GerEU": "GerEU", "ItaEU": "ItaEU", "SpaEU": "SpaEU"}

def bmg_oku(b):
    inf = 0x20; infsz = struct.unpack_from(">I", b, inf + 4)[0]; count, entsz = struct.unpack_from(">HH", b, inf + 8)
    dat = inf + infsz; base = dat + 8; offs = [struct.unpack_from(">I", b, inf + 16 + i * entsz)[0] for i in range(count)]
    mes, esc = [], []
    for o in offs:
        p = base + o; parts, e, m = [], [], []
        while True:
            if b[p:p + 2] == b"\x00\x1a":
                if m: parts.append("".join(m)); m = []
                sz = b[p + 2]; e.append(b[p:p + sz]); parts.append(f"[[{len(e) - 1}]]"); p += sz
            elif b[p:p + 2] == b"\x00\x00": break
            else: m.append(b[p:p + 2].decode("utf-16-be")); p += 2
        if m: parts.append("".join(m))
        mes.append("".join(parts)); esc.append(e)
    return {"count": count, "entsz": entsz, "mesajlar": mes, "escapes": esc, "ham": b, "inf": inf, "infsz": infsz}

def kodla(tok, escapes):
    out = bytearray(); p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", tok):
        out += tok[p:m.start()].encode("utf-16-be"); out += escapes[int(m.group(1))]; p = m.end()
    return bytes(out) + tok[p:].encode("utf-16-be")

def bmg_yaz(v, toks):
    ham = v["ham"]; inf = bytearray(ham[v["inf"]:v["inf"] + v["infsz"]]); dat_p = v["inf"] + v["infsz"]; dat_sz = struct.unpack_from(">I", ham, dat_p + 4)[0]; mid = ham[dat_p + dat_sz:]
    payload = bytearray(b"\x00\x00")
    for i, tok in enumerate(toks):
        struct.pack_into(">I", inf, 16 + i * v["entsz"], len(payload)); payload += kodla(tok, v["escapes"][i]) + b"\x00\x00"
    # DAT1 and following native sections are 32-byte aligned.
    payload += b"\x00" * (-(8 + len(payload)) % 32)
    dsz = 8 + len(payload); total = 0x20 + len(inf) + dsz + len(mid); hdr = bytearray(ham[:0x20]); struct.pack_into(">I", hdr, 8, total)
    return bytes(hdr) + bytes(inf) + b"DAT1" + struct.pack(">I", dsz) + bytes(payload) + mid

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


def build_font(raw,used):
    f=brfnt_tr.Font(raw)
    targets=[c for c in "ğĞıİşŞ" if ord(c) not in f.cmap]
    if not targets:return raw
    mats=brfnt_tr.turkce_glif_planes(f)
    protected=set(used)|{chr(code) for code in f.cmap}
    new,start=_extend_cells(f,len(targets))
    pairs={}
    for gid,c in enumerate(targets,start):
        new.metrik_yaz(gid,f.metrik(f.gid(brfnt_tr.KAYNAK[c])))
        brfnt_tr.write_planes(new,gid,mats[c])
        pairs[ord(c)]=gid
    brfnt_tr.cmap_ekle(new,pairs,protected)
    new.f[new.ptr:new.ptr+len(new.tex)]=new.tex
    new.arc[new.off:new.off+new.font_boyutu]=new.f
    out=bytes(new.arc)
    if os.environ.get("R9IP01_FONT_MODE")!="generated":
        from font_work import apply
        out=apply(raw,out)
    return out


def used_chars(rows):
    kul=set()
    for r in rows:
        if r["anahtar"]=="pik12message_5":continue
        if r["TR"].strip():kul.update(r["TR"])
    return kul-set("\n\r\t")


def font_only():
    from font_dogrula import verify
    csv_path=CEVIRI/"R9IP01.csv"
    csv_raw=csv_path.read_bytes()
    with csv_path.open(encoding="utf-8-sig",newline="") as handle:rows=list(csv.DictReader(handle))
    src=KAYNAK/"DATA/files/pikmin12/EngEU/font/pikmin12.brfnt"
    raw=src.read_bytes()
    targets={YAMA/"riivolution"/ID6/"files/pikmin12"/d/"font/pikmin12.brfnt":None for d in DILLER}
    previous={p:p.read_bytes() if p.exists() else None for p in targets}
    data=build_font(raw,used_chars(rows));verify(raw,data)
    if csv_path.read_bytes()!=csv_raw or src.read_bytes()!=raw or any((p.read_bytes() if p.exists() else None)!=b for p,b in previous.items()):
        raise RuntimeError("Font girdisi veya çıktısı işlem sırasında değişti")
    for dst in targets:
        dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
    print("5 font üretildi")


def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--font-only",action="store_true")
    args=ap.parse_args()
    if args.font_only:
        font_only()
        return
    if not (KAYNAK / "DATA" / "files" / "pikmin12" / "EngEU" / "message" / "pik12message.bmg").is_file():
        KAYNAK.mkdir(parents=True, exist_ok=True); subprocess.run([str(WIT), "extract", str(WBFS), "--files", "+/files/pikmin12/EngEU/*", "--dest", str(KAYNAK), "--overwrite"], check=True)
    hedef = YAMA / "riivolution" / ID6
    rows = list(csv.DictReader(open(CEVIRI / "R9IP01.csv", encoding="utf-8-sig"))); trmap = {r["anahtar"]: r["TR"] for r in rows}
    kul = set()
    for r in rows:
        if r["anahtar"] == "pik12message_5": continue  # karakter tablosu satiri, donor secimini bozmasin
        if r["TR"].strip(): kul.update(r["TR"])
    kul -= set("\n\r\t")
    src = KAYNAK / "DATA" / "files" / "pikmin12" / "EngEU"
    v = bmg_oku((src / "message" / "pik12message.bmg").read_bytes()); toks = []; n = 0
    if [r["anahtar"] for r in rows] != [f"pik12message_{i}" for i in range(v["count"])] or [r["EN"] for r in rows] != v["mesajlar"]:
        raise RuntimeError("CSV source mismatch")
    for i, en in enumerate(v["mesajlar"]):
        tr = trmap.get(f"pik12message_{i}", "")
        if tr.strip():
            if re.findall(r"\[\[\d+\]\]", en) != re.findall(r"\[\[\d+\]\]", tr): raise RuntimeError("token uyuşmazlığı")
            if tr.count("\n") != en.count("\n"): raise RuntimeError("line count mismatch")
            toks.append(tr); n += 1
        else: toks.append(en)
    bmg = bmg_yaz(v, toks); v2 = bmg_oku(bmg)
    if v2["mesajlar"] != [t if t not in (None, "") else e for t, e in zip(toks, v["mesajlar"])] or len(v2["mesajlar"]) != len(toks): raise RuntimeError("BMG doğrulama")
    f0 = (src / "font" / "pikmin12.brfnt").read_bytes(); f1 = build_font(f0, kul); ff = brfnt_tr.Font(f1)
    for tr in "ğĞıİşŞ":
        if ord(tr) not in ff.cmap: raise RuntimeError(f"{tr} eklenemedi")
    from gameplay_full import produce, make
    prepared = produce()
    for dil in DILLER:
        for rel, data in [(f"files/pikmin12/{dil}/message/pik12message.bmg", bmg), (f"files/pikmin12/{dil}/font/pikmin12.brfnt", f1)]:
            h = hedef / rel; h.parent.mkdir(parents=True, exist_ok=True); h.write_bytes(data)
    make(hedef, prepared)
    xml = riivolution_xml.uret(ID6, YAMA, "Pikmin 1 Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    print(f"BMG {v['count']} mesaj, {n} çeviri; font {len(f0)}->{len(f1)}; XML: {xml}")

# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "R9IP01")

if __name__ == "__main__":
    raise SystemExit(main())
