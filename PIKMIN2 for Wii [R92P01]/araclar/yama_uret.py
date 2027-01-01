#!/usr/bin/env python3
"""Pikmin 2 [R92P01] Türkçe yama üreticisi.
Pikmin 2 hikâye BMG'si 8-bit (CP1252) olduğundan Türkçe'ye özel altı harf yamada
CP1252 simge yuvalarına (¦,¨,¡,¢,£,¥) kodlanır; ortak pik12message.bmg
UTF-16'dır ve R92P01'in özgün kaynaklarından yeniden üretilir."""
from __future__ import annotations
import csv, os, re, struct, subprocess, sys
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent; REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); sys.path.insert(0, str(REPO / "araclar" / "msbt")); import riivolution_xml, brfnt_tr
ID6 = "R92P01"; WBFS = Path(r"E:\wbfs\PIKMIN2 for Wii [R92P01]\R92P01.wbfs"); WIT = REPO / "araclar" / "wit" / "wit.exe"
KAYNAK = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6 / "kaynak"
if not KAYNAK.is_dir():
    KAYNAK = Path.home() / "AppData" / "Local" / "Temp" / "opencode" / "wii" / ID6 / "kaynak"
CEVIRI = OYUN / "ceviri" / "msbt"; YAMA = OYUN / "yama"
DILLER = {"EngEU": "engEU", "FreEU": "fraEU", "GerEU": "gerEU", "ItaEU": "itaEU", "SpaEU": "spaEU"}
ALIAS = {"ğ": "¦", "Ğ": "¨", "ı": "¡", "İ": "¢", "ş": "£", "Ş": "¥"}
FOLD = str.maketrans(ALIAS)

def yaz0_ac(b):
    n = struct.unpack_from(">I", b, 4)[0]; out = bytearray(); p = 0x10
    while len(out) < n:
        fl = b[p]; p += 1
        for i in range(8):
            if len(out) >= n: break
            if fl & (0x80 >> i): out.append(b[p]); p += 1
            else:
                a, bb = b[p], b[p + 1]; p += 2; d = ((a & 0xF) << 8) | bb; l = a >> 4
                if l == 0: l = b[p] + 0x12; p += 1
                else: l += 2
                for _ in range(l): out.append(out[-d - 1])
    return bytes(out)

def yaz0_sik(b):
    out = bytearray(b"Yaz0") + struct.pack(">I", len(b)) + b"\x00" * 8; p = 0
    while p < len(b):
        parca = b[p:p + 8]; p += len(parca); fl = 0
        for i in range(len(parca)): fl |= 0x80 >> i
        out.append(fl); out += parca
    return bytes(out)

def bmg_oku(b):
    inf = 0x20; infsz = struct.unpack_from(">I", b, inf + 4)[0]; count, entsz = struct.unpack_from(">HH", b, inf + 8)
    dat = inf + infsz; base = dat + 8; offs = [struct.unpack_from(">I", b, inf + 16 + i * entsz)[0] for i in range(count)]
    mes, esc = [], []
    for o in offs:
        p = base + o; parts, e, m = [], [], []
        while True:
            c = b[p]
            if c == 0x1A:
                if m: parts.append("".join(m)); m = []
                sz = b[p + 1]; e.append(b[p:p + sz]); parts.append(f"[[{len(e) - 1}]]"); p += sz
            elif c == 0: break
            else: m.append(bytes([c]).decode("cp1252")); p += 1
        if m: parts.append("".join(m))
        mes.append("".join(parts)); esc.append(e)
    return {"count": count, "entsz": entsz, "mesajlar": mes, "escapes": esc, "ham": b, "inf": inf, "infsz": infsz}

def kodla(tok, escapes):
    out = bytearray(); p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", tok):
        out += tok[p:m.start()].translate(FOLD).encode("cp1252", "strict"); out += escapes[int(m.group(1))]; p = m.end()
    out += tok[p:].translate(FOLD).encode("cp1252", "strict"); return bytes(out)

def bmg_yaz(v, toks):
    ham = v["ham"]; inf = bytearray(ham[v["inf"]:v["inf"] + v["infsz"]]); dat_p = v["inf"] + v["infsz"]; dat_sz = struct.unpack_from(">I", ham, dat_p + 4)[0]; mid = ham[dat_p + dat_sz:]
    payload = bytearray(b"\x00")
    for i, tok in enumerate(toks):
        struct.pack_into(">I", inf, 16 + i * v["entsz"], len(payload)); payload += kodla(tok, v["escapes"][i]) + b"\x00"
    payload += bytes((-(8 + len(payload))) % 32)
    dsz = 8 + len(payload); total = 0x20 + len(inf) + dsz + len(mid); hdr = bytearray(ham[:0x20]); struct.pack_into(">I", hdr, 8, total)
    return bytes(hdr) + bytes(inf) + b"DAT1" + struct.pack(">I", dsz) + bytes(payload) + mid

def rarc_yamala(rarc, yeni_bmg):
    d = bytearray(yaz0_ac(rarc)); info = 0x20; num_files = struct.unpack_from(">I", d, info + 8)[0]; fe_off = info + struct.unpack_from(">I", d, info + 0xc)[0]; st = info + struct.unpack_from(">I", d, info + 0x14)[0]
    idx = None; old_off = old_size = None
    for i in range(num_files):
        e = fe_off + i * 20; no = struct.unpack_from(">H", d, e + 6)[0]; son = d.find(b"\0", st + no); nm = bytes(d[st + no:son]).decode("latin1")
        if nm == "pikmin2.bmg":
            idx = e; old_off = struct.unpack_from(">I", d, e + 8)[0]; old_size = struct.unpack_from(">I", d, e + 12)[0]; break
    if idx is None: raise RuntimeError("pikmin2.bmg RARC içinde bulunamadı")
    # RARC headers specify MRAM/ARAM/DVD partitions. Both real leaves are
    # MRAM files; the target BMG is the last member, so replace it in place.
    data_base = 0x20 + struct.unpack_from(">I", d, 0x0c)[0]
    total_data, mram, aram, dvd = struct.unpack_from(">4I", d, 0x10)
    old_abs = data_base + old_off
    if total_data != mram or aram or dvd or old_abs + old_size != len(d):
        raise RuntimeError("Beklenmeyen RARC veri bölümü")
    if d[old_abs:old_abs+8] != b"MESGbmg1":
        raise RuntimeError("RARC BMG hedefi yanlış")
    assert struct.unpack_from(">H", d, idx+4)[0] == 0x1100
    d[old_abs:] = yeni_bmg
    d += bytes((-len(d)) % 32)
    struct.pack_into(">I", d, idx+12, len(yeni_bmg))
    struct.pack_into(">I", d, 4, len(d))
    struct.pack_into(">II", d, 0x10, len(d)-data_base, len(d)-data_base)
    return yaz0_sik(bytes(d))


def common_oku(b):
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

def common_kodla(tok, escapes):
    out = bytearray(); p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", tok):
        out += tok[p:m.start()].encode("utf-16-be"); out += escapes[int(m.group(1))]; p = m.end()
    return bytes(out) + tok[p:].encode("utf-16-be")

def common_yaz(v, toks):
    ham = v["ham"]; inf = bytearray(ham[v["inf"]:v["inf"] + v["infsz"]]); dat_p = v["inf"] + v["infsz"]; dat_sz = struct.unpack_from(">I", ham, dat_p + 4)[0]; mid = ham[dat_p + dat_sz:]
    payload = bytearray(b"\x00\x00")
    for i, tok in enumerate(toks):
        struct.pack_into(">I", inf, 16 + i * v["entsz"], len(payload)); payload += common_kodla(tok, v["escapes"][i]) + b"\x00\x00"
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


def unicode_font(raw,used):
    f=brfnt_tr.Font(raw)
    targets=[c for c in "ğĞıİşŞ" if ord(c) not in f.cmap]
    if not targets:return raw
    from font_varliklari import load
    protected=set(used)|{chr(code) for code in f.cmap}
    new,start=_extend_cells(f,len(targets))
    pairs={}
    for c,gid,metric,planes in load(raw,f,new,start,ALIAS):
        new.metrik_yaz(gid,metric)
        brfnt_tr.write_planes(new,gid,planes)
        pairs[ord(c)]=gid
    brfnt_tr.cmap_ekle(new,pairs,protected)
    new.f[new.ptr:new.ptr+len(new.tex)]=new.tex
    new.arc[new.off:new.off+new.font_boyutu]=new.f
    return bytes(new.arc)


def font_source():
    p=KAYNAK/"DATA/files/pikmin12/EngEU/font/pikmin12.brfnt"
    if not p.is_file():
        KAYNAK.mkdir(parents=True,exist_ok=True)
        subprocess.run([str(WIT),"extract",str(WBFS),"--files","+/files/pikmin12/EngEU/font/pikmin12.brfnt","--dest",str(KAYNAK),"--overwrite"],check=True)
    return p

def common_only():
    rows=list(csv.DictReader((CEVIRI/"R92P01_ortak.csv").open(encoding="utf-8-sig",newline="")))
    src=KAYNAK/"DATA/files/pikmin12"
    if not all((src/lang/"message/pik12message.bmg").is_file() for lang in DILLER):
        KAYNAK.mkdir(parents=True,exist_ok=True)
        subprocess.run([str(WIT),"extract",str(WBFS),"--files","+/files/pikmin12/*/message/pik12message.bmg","--dest",str(KAYNAK),"--overwrite"],check=True)
    en=common_oku((src/"EngEU/message/pik12message.bmg").read_bytes())
    assert len(rows)==en["count"]==139
    toks=[]
    for i,r in enumerate(rows):
        source=en["mesajlar"][i]
        assert (r["anahtar"],r["EN"])==(f"pik12message_{i}",source)
        t=r["TR"]
        assert re.findall(r"\[\[(\d+)\]\]",source)==re.findall(r"\[\[(\d+)\]\]",t)
        toks.append(t)
    for lang in DILLER:
        rel=f"{lang}/message/pik12message.bmg"
        v=common_oku((src/rel).read_bytes())
        assert v["count"]==139 and v["escapes"]==en["escapes"]
        out=YAMA/"riivolution"/ID6/"files/pikmin12"/rel
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(common_yaz(v,toks))
    print("5 ortak BMG: 139/139 özgün kayıt (yerel R92P01 kaynağı)")


def build_font(raw):
    f=brfnt_tr.Font(unicode_font(raw,set()))
    for tr,alias in ALIAS.items():
        sg=f.gid(tr);dg=f.gid(alias)
        if sg==dg or {cp for cp,gid in f.cmap.items() if gid==dg}!={ord(alias)}:
            raise RuntimeError(f"Yedek glif {alias!r} başka karakterle ortak")
        brfnt_tr.write_planes(f,dg,brfnt_tr.glyph_planes(f,sg))
        f.metrik_yaz(dg,f.metrik(sg))
    # Flush modified texture as well as metrics into the RFNT body.
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex
    f.arc[f.off:f.off+f.font_boyutu]=f.f
    return bytes(f.arc)


def font_only():
    from font_dogrula import verify
    csv_path=CEVIRI/"R92P01.csv";csv_raw=csv_path.read_bytes()
    with csv_path.open(encoding="utf-8-sig",newline="") as handle:
        if any(c in row["TR"] for row in csv.DictReader(handle) for c in ALIAS.values()):
            raise RuntimeError("CP1252 yedek karakter metinde literal kullanılmış")
    src=font_source();raw=src.read_bytes()
    targets={YAMA/"riivolution"/ID6/"files/pikmin12"/d/"font/pikmin12.brfnt":None for d in DILLER}
    previous={p:p.read_bytes() if p.exists() else None for p in targets}
    data=build_font(raw);verify(unicode_font(raw,set()),data)
    from font_varliklari import verify as verify_assets
    verify_assets(raw,data)
    if csv_path.read_bytes()!=csv_raw or src.read_bytes()!=raw or any((p.read_bytes() if p.exists() else None)!=b for p,b in previous.items()):
        raise RuntimeError("Font girdisi veya çıktısı değişti")
    for dst in targets:
        dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
    print("5 font üretildi")


def main():
    import argparse
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--font-only",action="store_true")
    ap.add_argument("--story-only",action="store_true",help="Yalnız beş hikâye arşivini üret")
    ap.add_argument("--common-only",action="store_true",help="Yalnız beş yerel ortak BMG üret")
    args=ap.parse_args()
    if args.common_only:
        common_only()
        return
    if args.font_only:
        font_only()
        return
    if not (KAYNAK / "DATA" / "files" / "pikmin2" / "message" / "mesRes_engEU.szs").is_file():
        KAYNAK.mkdir(parents=True, exist_ok=True); subprocess.run([str(WIT), "extract", str(WBFS), "--files", "+/files/pikmin2/message/*", "--dest", str(KAYNAK), "--overwrite"], check=False, capture_output=True)
    hedef = YAMA / "riivolution" / ID6
    rows = list(csv.DictReader(open(CEVIRI / "R92P01.csv", encoding="utf-8-sig", newline=""))); trmap = {r["anahtar"]: r for r in rows}
    assert len(rows)==len(trmap)==2047
    src = KAYNAK / "DATA" / "files" / "pikmin2" / "message"; r0 = yaz0_ac((src / "mesRes_engEU.szs").read_bytes()); abs0 = r0.find(b"MESGbmg1")
    # ilk bmg boyutu RARC girdisinden
    d0 = r0; nf = struct.unpack_from(">I", d0, 0x28)[0]; fe = 0x20 + struct.unpack_from(">I", d0, 0x2c)[0]; st = 0x20 + struct.unpack_from(">I", d0, 0x34)[0]; bsz = None
    for i in range(nf):
        e = fe + i * 20; no = struct.unpack_from(">H", d0, e + 6)[0]; son = d0.find(b"\0", st + no)
        if d0[st + no:son] == b"pikmin2.bmg": bsz = struct.unpack_from(">I", d0, e + 12)[0]
    v = bmg_oku(r0[abs0:abs0 + bsz]); toks = []; n = 0
    for i, en in enumerate(v["mesajlar"]):
        row = trmap[f"pikmin2_{i}"]
        assert row["EN"] == en, (i, row["EN"], en)
        tr = row["TR"]
        if tr.strip():
            if re.findall(r"\[\[(\d+)\]\]", en) != re.findall(r"\[\[(\d+)\]\]", tr): raise RuntimeError("token uyuşmazlığı")
            assert not any(c in tr for c in ALIAS.values()), (i, tr)
            toks.append(tr); n += 1
        else: toks.append(en)
    yeni_bmg = bmg_yaz(v, toks)
    if args.story_only:
        for kod in DILLER.values():
            name=f"mesRes_{kod}.szs"
            out=hedef/"files/pikmin2/message"/name
            out.parent.mkdir(parents=True,exist_ok=True)
            out.write_bytes(rarc_yamala((src/name).read_bytes(),yeni_bmg))
        print(f"pikmin2.bmg: {v['count']} mesaj, {n} çeviri; 5 hikâye RARC, ortak BMG/font/XML değişmedi.")
        return
    # Ortak font: R92P01 kaynağından Türkçe glifleri ve CP1252 yedeklerini üret
    font_bytes=build_font(font_source().read_bytes())
    print("ortak font: yedek CP1252 yuvaları Türkçe gliflerle değiştirildi", {k: v for k, v in ALIAS.items()})
    for dil, kod in DILLER.items():
        out = hedef / "files" / "pikmin2" / "message" / f"mesRes_{kod}.szs"; out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(rarc_yamala((src / f"mesRes_{kod}.szs").read_bytes(), yeni_bmg))
        hf = hedef / "files" / f"pikmin12/{dil}/font/pikmin12.brfnt"; hf.parent.mkdir(parents=True, exist_ok=True); hf.write_bytes(font_bytes)
    common_only()
    xml = riivolution_xml.uret(ID6, YAMA, "Pikmin 2 Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    print(f"pikmin2.bmg: {v['count']} mesaj, {n} çeviri; 5 dil RARC + yerel pikmin12 üretildi. XML: {xml}")

# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "R92P01")

if __name__ == "__main__":
    raise SystemExit(main())
