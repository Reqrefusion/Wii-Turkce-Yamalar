#!/usr/bin/env python3
"""Rhythm Heaven Fever [SOME01] Türkçe yama üreticisi (EN içerik)."""
from __future__ import annotations
import argparse, csv, os, re, struct, subprocess, sys, tempfile
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt")); sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr, riivolution_xml
ID6 = "SOME01"
WBFS = Path(r"E:\wbfs\RHYTHM HEAVEN FEVER [SOME01]\SOME01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
if not KAYNAK.exists(): KAYNAK = Path.home()/"AppData/Local/Temp/opencode/wii"/ID6/"kaynak"
CEVIRI = OYUN / "ceviri" / "msbt"; YAMA = OYUN / "yama"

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
    import struct
    from collections import deque,defaultdict
    out=bytearray(b'Yaz0'+struct.pack('>I',len(b))+bytes(8))
    index=defaultdict(lambda:deque(maxlen=64))
    p=0
    while p<len(b):
        ctrl=len(out);out.append(0)
        for bit in range(7,-1,-1):
            if p>=len(b):break
            n=1;limit=min(273,len(b)-p)
            if limit>=3:
                for q in reversed(index[b[p:p+3]]):
                    if p-q>4096:break
                    if b[q+n]!=b[p+n]:continue
                    k=3
                    while k<limit and b[q+k]==b[p+k]:k+=1
                    if k>n:
                        n=k;dist=p-q-1
                        if n==limit:break
            if n==1:
                out[ctrl]|=1<<bit;out.append(b[p])
            elif n<18:out.extend(((n-2)<<4|dist>>8,dist&255))
            else:out.extend((dist>>8,dist&255,n-18))
            for q in range(p,p+n):index[b[q:q+3]].append(q)
            p+=n
    return bytes(out)

def u8_oku(b):
    root = struct.unpack_from(">I", b, 4)[0]; n = struct.unpack_from(">I", b, root + 8)[0]; base = root + n * 12; out = []
    for i in range(1, n):
        p = root + i * 12; typ = b[p]; no = int.from_bytes(b[p + 1:p + 4], "big"); do, sz = struct.unpack_from(">II", b, p + 4); son = b.find(b"\0", base + no)
        out.append([typ, b[base + no:son].decode("latin1"), do, sz])
    return out

def u8_kur(files):
    # kök + "." dizini + dosyalar (SOME01 riq_E.szs yapısı)
    n = 2 + len(files)
    root_off = 0x20; base = root_off + n * 12
    isimler = bytearray(b"\x00.\x00"); offs = []
    for nm, _ in files:
        offs.append(len(isimler)); isimler += nm.encode("latin1") + b"\x00"
    data_off = (base + len(isimler) + 0x1F) & ~0x1F
    nd = bytearray(bytes([1]) + b"\x00\x00\x00" + struct.pack(">II", 0, n))
    nd += bytes([1]) + (1).to_bytes(3, "big") + struct.pack(">II", 0, n)
    cur = data_off; veri = bytearray()
    for (nm, d), no in zip(files, offs):
        nd += bytes([0]) + no.to_bytes(3, "big") + struct.pack(">II", cur, len(d))
        veri += d; cur += len(d); pad = (-cur) & 0x1F
        if pad: veri += b"\x00" * pad; cur += pad
    hdr = b"U\xaa8-" + struct.pack(">III", root_off, base + len(isimler) - root_off, data_off) + b"\x00" * 16
    g = hdr + bytes(nd) + bytes(isimler); g += b"\x00" * (data_off - len(g))
    return g + bytes(veri)

def bmg_oku(b):
    inf = 0x20; infsz = struct.unpack_from(">I", b, inf + 4)[0]; count, entsz = struct.unpack_from(">HH", b, inf + 8)
    dat = inf + infsz; base = dat + 8; offs = [struct.unpack_from(">I", b, inf + 16 + i * entsz)[0] for i in range(count)]
    mes, esc, hams = [], [], []
    for o in offs:
        s = base + o; p = s; parts, e, m = [], [], []
        while True:
            if b[p:p + 2] == b"\x00\x1a":
                if m: parts.append("".join(m)); m = []
                sz = b[p + 2]; e.append(b[p:p + sz]); parts.append(f"[[{len(e) - 1}]]"); p += sz
            elif b[p:p + 2] == b"\x00\x00": break
            else: m.append(b[p:p + 2].decode("utf-16-be")); p += 2
        if m: parts.append("".join(m))
        mes.append("".join(parts)); esc.append(e); hams.append(b[s:p + 2])
    return {"count": count, "entsz": entsz, "mesajlar": mes, "escapes": esc, "hams": hams, "ham": b, "inf": inf, "infsz": infsz}

def kodla(tok, escapes):
    out = bytearray(); p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", tok):
        out += tok[p:m.start()].encode("utf-16-be"); out += escapes[int(m.group(1))]; p = m.end()
    out += tok[p:].encode("utf-16-be"); return bytes(out)

def bmg_yaz(v, toks):
    ham = v["ham"]; inf = bytearray(ham[v["inf"]:v["inf"] + v["infsz"]]); dat_p = v["inf"] + v["infsz"]; dat_sz = struct.unpack_from(">I", ham, dat_p + 4)[0]; mid = ham[dat_p + dat_sz:]
    payload = bytearray(b"\x00\x00")
    for i, tok in enumerate(toks):
        struct.pack_into(">I", inf, 16 + i * v["entsz"], len(payload)); payload += kodla(tok, v["escapes"][i]) + b"\x00\x00"
    payload += b"\x00" * ((-8-len(payload)) & 0x1f)
    dsz = 8 + len(payload); total = 0x20 + len(inf) + dsz + len(mid); hdr = bytearray(ham[:0x20]); struct.pack_into(">I", hdr, 8, total)
    return bytes(hdr) + bytes(inf) + b"DAT1" + struct.pack(">I", dsz) + bytes(payload) + mid

def kaynak_cikar():
    if (KAYNAK / "DATA" / "files" / "EN" / "content2" / "message" / "riq_E.szs").is_file(): return
    KAYNAK.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(WIT), "extract", str(WBFS), "--files", "+/files/EN/content2/*", "--dest", str(KAYNAK), "--overwrite"], check=False, capture_output=True)

def font_uret(base,kul):
    # fontlar: layout szs içindeki BRFNT'leri yerinde değiştir
    artifacts={}
    # Son arşiv layout klasörünün dışındadır; başlık ekranı yazıları onunla çizilir.
    for lname in ["layout/layout_common.szs", "layout/layout_grading2P.szs", "layout/layout_receive.szs",
                  "Riq_I4_28_RodinNTLGProDB.szs"]:
        b = (base / lname).read_bytes(); d2 = bytearray(yaz0_ac(b))
        if d2[:4] == b"RFNT":  # arşivsiz, yalnız Yaz0 sıkıştırılmış font
            artifacts[Path("files/EN/content2")/lname] = yaz0_sik(brfnt_tr.font_isle(bytes(d2), kul)[0])
            continue
        ns = u8_oku(bytes(d2))
        for idx, (typ, nm, do, sz) in enumerate(ns, start=1):
            if typ == 0 and nm.lower().endswith(".brfnt"):
                raw_font=bytes(d2[do:do + sz]);f0=brfnt_tr.Font(raw_font);y,rap=brfnt_tr.font_isle(raw_font,kul)
                if os.environ.get("SOME01_FONT_MODE")!="generated" and lname.startswith("layout/"):
                    from font_work import apply
                    y=apply(lname.split("/")[-1],nm,raw_font,y)
                f2=brfnt_tr.Font(y)
                for tr in brfnt_tr.TAM_HEDEFLER:
                    if ord(tr) not in f2.cmap: raise RuntimeError(f"{lname}/{nm}: {tr} yok")
                for ch in kul:
                    if ord(ch) in f0.cmap:
                        i,j=f0.gid(ch),f2.gid(ch)
                        assert i==j and f0.metrik(i)==f2.metrik(j) and brfnt_tr.glyph_planes(f0,i)==brfnt_tr.glyph_planes(f2,j),(lname,nm,ch)
                # fontu arşivin sonuna ekle, düğüm offset/boyutunu güncelle (U8 ağacı korunur)
                yeni_off = (len(d2) + 0x1F) & ~0x1F
                d2 += b"\x00" * (yeni_off - len(d2)) + y
                root_off = struct.unpack_from(">I", d2, 4)[0]
                struct.pack_into(">II", d2, root_off + idx * 12 + 4, yeni_off, len(y))
                print(f"FONT {lname}: {nm} ({sz}->{len(y)}) arşiv sonuna eklendi @ {yeni_off:#x}")
        artifacts[Path("files/EN/content2")/lname]=yaz0_sik(bytes(d2))
    return artifacts


def metin_uret(base,trmap,enmap):
    seen=set()
    # metinler hazir
    d = yaz0_ac((base / "message" / "riq_E.szs").read_bytes()); nodes = u8_oku(d); yeni_files = []; toplam = 0
    for typ, nm, do, sz in nodes:
        data = d[do:do + sz]
        if typ == 0 and nm.endswith(".bmg"):
            ad = nm[:-4]; v = bmg_oku(data); toks = []
            for i, en in enumerate(v["mesajlar"]):
                key=f"{ad}_{i}"; seen.add(key)
                if key not in trmap or enmap[key]!=en: raise RuntimeError(f"{key}: source/CSV")
                tr=trmap[key]; toks.append(tr if tr.strip() else en)
                if tr.strip():
                    toplam += 1
                    if re.findall(r"\[\[\d+\]\]", en) != re.findall(r"\[\[\d+\]\]", tr) or en.count("\n") != tr.count("\n"): raise RuntimeError(f"{ad}_{i}: token")
            y = bmg_yaz(v, toks); v2 = bmg_oku(y); bek = [kodla(toks[i], v["escapes"][i]) + b"\x00\x00" for i in range(len(toks))]
            if v2["hams"] != bek: raise RuntimeError(f"{nm}: BMG doğrulama")
            print(f"BMG {nm}: {v['count']} mesaj doğrulandı"); data = y
        yeni_files.append((typ, nm, data))
    if seen!=set(trmap): raise RuntimeError("CSV key set")
    # orijinal düğüm sırasını koruyarak U8 kur (dosya içerikleri yeni_files'ta)
    yeni_d = u8_kur([(nm, data) for typ, nm, data in yeni_files if typ == 0])
    return {Path("files/EN/content2/message/riq_E.szs"):yaz0_sik(yeni_d)}


def main():
    ap=argparse.ArgumentParser(); mode=ap.add_mutually_exclusive_group(); mode.add_argument("--font-only",action="store_true"); mode.add_argument("--message-only",action="store_true"); args=ap.parse_args()
    kaynak_cikar(); hedef = YAMA / "riivolution" / ID6
    rows = list(csv.DictReader(open(CEVIRI / "SOME01.csv", encoding="utf-8-sig"))); trmap = {r["anahtar"]: r["TR"] for r in rows}; enmap={r["anahtar"]:r["EN"] for r in rows}
    if len(trmap)!=len(rows): raise RuntimeError("duplicate CSV key")
    kul = set()
    for r in rows:
        if r["TR"].strip(): kul.update(r["TR"])
    for r in rows:
        for k,v in r.items():
            if k!="anahtar" and v: kul.update(v)
    kul |= set(map(chr,range(32,127))) | set(brfnt_tr.TAM_HEDEFLER)
    kul -= set("\n\r\t")
    base = KAYNAK / "DATA" / "files" / "EN" / "content2"
    if args.font_only:
        artifacts={}
    else:
        artifacts=metin_uret(base,trmap,enmap)
        toplam=len(trmap)
    if not args.message_only: artifacts.update(font_uret(base,kul))
    for rel,data in artifacts.items():
        dst=hedef/rel; dst.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dst.parent,delete=False) as out:
            out.write(data); pending=Path(out.name)
        try:os.replace(pending,dst)
        finally:
            if pending.exists():pending.unlink()
    if args.font_only:
        print("FONT ONLY");return 0
    if args.message_only:
        print("MESSAGE ONLY"); return 0
    xml = riivolution_xml.uret(ID6, YAMA, "Rhythm Heaven Fever Türkçe Yama", "araclar/yama_uret.py tarafından üretildi")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("SOME01")
    print(f"{toplam} çeviri mesajı, 3 font, XML: {xml}")

def u8_kur_icin(files):
    # u8_kur beklediği gibi (typ, nm, data) listesini (nm, bytes) yap
    return [(nm, data) for typ, nm, data in files if typ == 0]

# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "SOME01")

if __name__ == "__main__":
    raise SystemExit(main())
