#!/usr/bin/env python3
"""New Super Mario Bros. Wii [SMNP01] Türkçe yama üreticisi."""
from __future__ import annotations
import csv, os, re, shutil, struct, sys, tempfile
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent; REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt")); sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr, riivolution_xml
ID6 = "SMNP01"
TEMP = Path.home() / "AppData/Local/Temp/opencode/wii/SMNP01"
K = TEMP / "kaynak/files/EU/EngEU"
LOCALE = TEMP / "redaksiyon-source/files/EU"
YAMA = OYUN / "yama"; CEVIRI = OYUN / "ceviri" / "msbt"
LANGS = ["EngEU", "FraEU", "GerEU", "ItaEU", "SpaEU"]

def u8_ac(b):
    root = struct.unpack_from(">I", b, 4)[0]; n = struct.unpack_from(">I", b, root + 8)[0]; base = root + n * 12; out = []
    for i in range(1, n):
        p = root + i * 12; no = int.from_bytes(b[p + 1:p + 4], "big"); do, sz = struct.unpack_from(">II", b, p + 4); son = b.find(b"\0", base + no); out.append((b[base + no:son].decode("latin1"), b[do:do + sz]))
    return out

def u8_kur(entries):
    n = len(entries) + 1; root = 0x20; base = root + n * 12; isim = bytearray(b"\x00"); noffs = []
    for nm, _ in entries: noffs.append(len(isim)); isim += nm.encode() + b"\x00"
    doff = (base + len(isim) + 0x1F) & ~0x1F; nodes = bytearray(bytes([1]) + b"\0\0\0" + struct.pack(">II", 0, n)); cur = doff; veri = bytearray()
    for (nm, d), no in zip(entries, noffs):
        nodes += bytes([0]) + no.to_bytes(3, "big") + struct.pack(">II", cur, len(d)); veri += d; cur += len(d); pad = (-cur) & 0x1F
        if pad: veri += b"\0" * pad; cur += pad
    hdr = b"U\xaa8-" + struct.pack(">III", root, base + len(isim) - root, doff) + b"\0" * 16; g = hdr + bytes(nodes) + bytes(isim); g += b"\0" * (doff - len(g)); return g + bytes(veri)

def bmg_oku(b):
    inf = 0x20; infsz = struct.unpack_from(">I", b, inf + 4)[0]; count, entsz = struct.unpack_from(">HH", b, inf + 8); dat = inf + infsz; base = dat + 8
    offs = [struct.unpack_from(">I", b, inf + 16 + i * entsz)[0] for i in range(count)]; mes, esc = [], []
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

def kodla(tok, esc):
    tags = [int(n) for n in re.findall(r"\[\[(\d+)\]\]", tok)]
    if sorted(tags) != list(range(len(esc))) or "\0" in tok or "\x1a" in tok: raise ValueError("BMG control signature")
    out = bytearray(); p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", tok):
        out += tok[p:m.start()].encode("utf-16-be"); out += esc[int(m.group(1))]; p = m.end()
    return bytes(out) + tok[p:].encode("utf-16-be")

def bmg_yaz(v, toks):
    ham = v["ham"]; inf = bytearray(ham[v["inf"]:v["inf"] + v["infsz"]]); dp = v["inf"] + v["infsz"]; dsz = struct.unpack_from(">I", ham, dp + 4)[0]; mid = ham[dp + dsz:]
    payload = bytearray(b"\x00\x00")
    for i, tok in enumerate(toks):
        pos = 16 + i * v["entsz"]; old = struct.unpack_from(">I", inf, pos)[0]
        if old == 0:
            if tok: raise ValueError("Empty source record must stay empty")
            continue
        struct.pack_into(">I", inf, pos, len(payload)); payload += kodla(tok, v["escapes"][i]) + b"\x00\x00"
    payload += b"\0" * (-(8 + len(payload)) % 32)
    nd = 8 + len(payload); total = 0x20 + len(inf) + nd + len(mid); hdr = bytearray(ham[:0x20]); struct.pack_into(">I", hdr, 8, total)
    return bytes(hdr) + bytes(inf) + b"DAT1" + struct.pack(">I", nd) + bytes(payload) + mid

def native_archive(raw, new_bmg):
    # Each original language archive has exactly one native member.
    entries=u8_ac(raw)
    if len(entries)!=1 or entries[0][0]!="wii_mj2d.bmg":raise ValueError("U8 member mismatch")
    root=struct.unpack_from(">I",raw,4)[0];offset,size=struct.unpack_from(">II",raw,root+16)
    assert raw[offset:offset+size]==entries[0][1]
    header=bytearray(raw[:offset]);struct.pack_into(">I",header,root+20,len(new_bmg))
    return bytes(header)+new_bmg+b"\x00"*(-len(new_bmg)%32)


def _uret():
    hedef = YAMA / "riivolution" / ID6
    with (CEVIRI/"SMNP01.csv").open(encoding="utf-8-sig",newline="") as f:rows=list(csv.DictReader(f))
    with (CEVIRI/"locale_overrides.csv").open(encoding="utf-8-sig",newline="") as f:overrides=list(csv.DictReader(f))
    override={(x["LANG"],x["anahtar"]):x for x in overrides}
    assert len(override)==len(overrides)
    en=bmg_oku(dict(u8_ac((K/"Message/Message.arc").read_bytes()))["wii_mj2d.bmg"])
    assert len(rows)==en["count"]
    for i,r in enumerate(rows):
        if r["anahtar"]!=f"mj2d_{i}" or r["EN"]!=en["mesajlar"][i] or r["EN"].count("\n")!=r["TR"].count("\n"):
            raise ValueError(f"CSV source/order/line mismatch {i}")
        if bool(r["EN"])!=bool(r["TR"]):raise ValueError(f"CSV empty mismatch {i}")
    used=set("".join(re.sub(r"\[\[\d+\]\]","",r["TR"]+r["EN"]) for r in rows))-set("\r\n\t")
    applied=set()
    for lang in LANGS:
        source=K if lang=="EngEU" else LOCALE/lang
        msg_raw=(source/"Message/Message.arc").read_bytes()
        members=dict(u8_ac(msg_raw));v=bmg_oku(members["wii_mj2d.bmg"])
        assert v["count"]==en["count"]
        toks=[]
        for i,row in enumerate(rows):
            source_col={"EngEU":"EN","FraEU":"FR","GerEU":"DE","ItaEU":"IT","SpaEU":"ES"}[lang]
            if row[source_col]!=v["mesajlar"][i]:raise ValueError(f"CSV native source mismatch {lang} {i}")
            key=(lang,row["anahtar"]);text=row["TR"]
            if v["escapes"][i]!=en["escapes"][i]:
                x=override[key]
                assert x["SOURCE"]==v["mesajlar"][i]
                text=x["TR"];applied.add(key)
            elif key in override:raise ValueError(f"Unneeded override {key}")
            kodla(text,v["escapes"][i])
            toks.append(text)
        msg_arc=native_archive(msg_raw,bmg_yaz(v,toks))
        out=hedef/"files/EU"/lang/"Message/Message.arc";out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(msg_arc)
        print(lang, "BMG",v["count"],"mesaj")
        for name in ("mj2d00_MessageFont_32_I4.brfnt","mj2d01_marioFont_64_IA4.brfnt"):
            f=source/"Font"/name;original=f.read_bytes();old=brfnt_tr.Font(original)
            # Keep all original glyph associations, not just the translated alphabet.
            y,rap=brfnt_tr.font_isle(original,used|{chr(c) for c in old.cmap})
            import font_assets
            y=font_assets.apply(lang,name,original,y)
            f2=brfnt_tr.Font(y)
            if not all(ord(c) in f2.cmap for c in brfnt_tr.TAM_HEDEFLER):raise ValueError("Eksik Turkce glif")
            o=hedef/"files/EU"/lang/"Font"/name;o.parent.mkdir(parents=True,exist_ok=True);o.write_bytes(y)
            print(lang,"FONT",name,len(y),len(rap["glifler"]),"yeni")
    assert applied==set(override)
    import ui_native
    ui_native.build(hedef/"files")
    from layout_native import build_layout
    build_layout(hedef/"files")
    xml=riivolution_xml.uret(ID6,YAMA,"New Super Mario Bros. Wii Türkçe Yama","araclar/yama_uret.py tarafından üretildi")
    print("XML:",xml)


def main():
    global YAMA
    final=YAMA
    with tempfile.TemporaryDirectory(prefix=ID6+"-build-") as tmp:
        YAMA=Path(tmp)
        try:
            sonuc=_uret()
            if sonuc not in (None,0):
                return sonuc
            staged=YAMA/"riivolution"
            for src in sorted((staged/ID6).rglob("*")):
                if src.is_file():
                    dst=final/"riivolution"/src.relative_to(staged)
                    dst.parent.mkdir(parents=True,exist_ok=True)
                    with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f:
                        f.write(src.read_bytes()); pending=Path(f.name)
                    try: os.replace(pending,dst)
                    finally:
                        if pending.exists(): pending.unlink()
            src=staged/(ID6+".xml")
            dst=final/"riivolution"/src.name
            with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as f:
                f.write(src.read_bytes()); pending=Path(f.name)
            try: os.replace(pending,dst)
            finally:
                if pending.exists(): pending.unlink()
        finally:
            YAMA=final
    print("Yama:", final/"riivolution")
    return 0

# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "SMNP01")

if __name__ == "__main__":
    raise SystemExit(main())
