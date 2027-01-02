#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import csv, importlib.util, re, shutil, struct, subprocess, sys
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); import riivolution_xml, gfn_yerinde
ID6 = "RM2E69"
WBFS = Path(r"E:\wbfs\Medal of Honor Heroes 2 [RM2E69]\RM2E69.wbfs")
WIT = REPO / "araclar/wit/wit.exe"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RM2E69\kaynak2\DATA\files")
YAMA = OYUN / "yama"
CSV = OYUN / "ceviri/loc.csv"
from gfn_native import make_target, ESLEME

def main():
    if not (K / "locale/eng_us.loc").is_file() or not list(K.glob("fonts/**/*.gfn")):
        subprocess.run([str(WIT), "extract", str(WBFS), "--dest", r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RM2E69\kaynak2", "--overwrite", "--files", "+/files/locale/*", "--files", "+/files/netcore/locale/*", "--files", "+/files/fonts/*", "--files", "+/files/netcore/fonts/*"], check=False, capture_output=True)
    rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
    # ñ yuvası ğ için kullanılır; tek geçtiği yer jenerikteki bir isim
    trm = {r["EN"]: r["TR"].replace("ñ", "n") for r in rows if r["TR"].strip()}
    hedef = YAMA / "riivolution" / ID6
    hedef.mkdir(parents=True, exist_ok=True)
    dolu = set("".join(trm.values()))
    for p in sorted(K.rglob("*.gfn")):
        o = hedef / "files" / p.relative_to(K); o.parent.mkdir(parents=True, exist_ok=True)
        yeni, _ = gfn_yerinde.font_yamala(p.read_bytes(), dolu, make_target, ESLEME)  # boyut değişmez
        o.write_bytes(yeni)
    say = cev = 0
    for p in sorted(K.rglob("eng_us.loc")):
        b = p.read_bytes(); n = int.from_bytes(b[0x20:0x24], "little")
        offs = [int.from_bytes(b[0x24+4*i:0x28+4*i], "little") for i in range(n)]
        strs = []
        for o in offs:
            q = 0x14 + o; e = q
            while b[e:e+2] != b"\0\0": e += 2
            strs.append(b[q:e].decode("utf-16-le"))
        pool = bytearray(); new_offs = []; table_end = 0x10 + 4 * n
        for s in strs:
            tr = trm.get(s)
            if tr: s = gfn_yerinde.kodla(tr, ESLEME); cev += 1
            say += 1
            new_offs.append(len(pool) + table_end)
            enc = s.encode("utf-16-le") + b"\0\0"
            pool += enc
            while len(pool) % 4: pool += b"\0"
        tail = b"LOCL" + struct.pack("<I", table_end + len(pool)) + b"\0" * 4 + struct.pack("<I", n) + b"".join(struct.pack("<I", o) for o in new_offs) + pool
        out = b[:0x14] + tail
        o = hedef / "files" / p.relative_to(K); o.parent.mkdir(parents=True, exist_ok=True); o.write_bytes(out)
    eski = YAMA / "riivolution" / f"{ID6}.xml"
    kayis = []  # kayis_ciz.py satırları korunur
    if eski.exists():  # gömülü font parça satırları aşağıda yeniden eklenir
        kayis = [l for l in eski.read_text(encoding="utf-8").splitlines(True) if f"{ID6}_strap/" in l]
        eski.write_text("".join(l for l in eski.read_text(encoding="utf-8").splitlines(True) if " offset=" not in l), encoding="utf-8", newline="\n")
    shutil.rmtree(hedef / "font", ignore_errors=True)  # uret yalnız tam dosyaları tanır
    xml = riivolution_xml.uret(ID6, YAMA, "Medal of Honor Heroes 2 Türkçe Yama", "LOCL cevirisi + GFN Turkce glifler")
    # arşivlere gömülü font kopyaları (bölüm ve ağ dosyaları)
    gomulu = K.parents[2] / "gomulu"
    if not gomulu.is_dir():
        subprocess.run([str(WIT), "extract", str(WBFS), "--psel", "data", "--pmode", "none", "--dest", str(gomulu), "--files", "+**.str", "--files", "+**.viv"], check=True)
    x = YAMA / "riivolution" / f"{ID6}.xml"
    m = x.read_text(encoding="utf-8"); i = m.rindex("  </patch>")
    x.write_text(m[:i] + "".join(kayis) + m[i:], encoding="utf-8", newline="\n")
    fontlar, satir = gfn_yerinde.xml_ekle(gomulu / "files", YAMA / "riivolution" / f"{ID6}.xml", YAMA / "riivolution" / ID6 / "font", dolu, make_target, f"{ID6}/font", disk_on="", esleme=ESLEME)
    for ozet, (ad, eklenen) in sorted(fontlar.items()):
        print("gomulu font", ozet, ad, eklenen or "-")
    print("gomulu parca yamasi", satir)
    print("string", say, "cev", cev, "gfn", len(list(hedef.rglob("*.gfn"))), "loc", len(list(hedef.rglob("eng_us.loc"))), "dosya", sum(1 for q in hedef.rglob("*") if q.is_file()))
if __name__ == "__main__": main()
