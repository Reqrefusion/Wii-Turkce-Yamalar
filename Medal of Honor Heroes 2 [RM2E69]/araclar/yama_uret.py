#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import csv, importlib.util, re, shutil, struct, subprocess, sys
from pathlib import Path
OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); import riivolution_xml
ID6 = "RM2E69"
WBFS = Path(r"E:\wbfs\Medal of Honor Heroes 2 [RM2E69]\RM2E69.wbfs")
WIT = REPO / "araclar/wit/wit.exe"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RM2E69\kaynak2\DATA\files")
YAMA = OYUN / "yama"
CSV = OYUN / "ceviri/loc.csv"
from gfn_plan import load as load_font_plan

def main():
    if not (K / "locale/eng_us.loc").is_file() or not list(K.glob("fonts/**/*.gfn")):
        subprocess.run([str(WIT), "extract", str(WBFS), "--dest", r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RM2E69\kaynak2", "--overwrite", "--files", "+/files/locale/*", "--files", "+/files/netcore/locale/*", "--files", "+/files/fonts/*", "--files", "+/files/netcore/fonts/*"], check=False, capture_output=True)
    rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
    trm = {r["EN"]: r["TR"] for r in rows if r["TR"].strip()}
    hedef = YAMA / "riivolution" / ID6
    hedef.mkdir(parents=True, exist_ok=True)
    plan = load_font_plan()
    assert {p.relative_to(K).as_posix() for p in K.rglob("*.gfn")} == set(plan.by_path)
    for p in sorted(K.rglob("*.gfn")):
        rel = p.relative_to(K)
        o = hedef / "files" / rel; o.parent.mkdir(parents=True, exist_ok=True)
        o.write_bytes(plan.rebuild(rel, p.read_bytes()))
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
            if tr: s = tr; cev += 1
            say += 1
            new_offs.append(len(pool) + table_end)
            enc = s.encode("utf-16-le") + b"\0\0"
            pool += enc
            while len(pool) % 4: pool += b"\0"
        tail = b"LOCL" + struct.pack("<I", table_end + len(pool)) + b"\0" * 4 + struct.pack("<I", n) + b"".join(struct.pack("<I", o) for o in new_offs) + pool
        out = b[:0x14] + tail
        o = hedef / "files" / p.relative_to(K); o.parent.mkdir(parents=True, exist_ok=True); o.write_bytes(out)
    xml = riivolution_xml.uret(ID6, YAMA, "Medal of Honor Heroes 2 Türkçe Yama", "LOCL cevirisi + GFN Turkce glifler")
    print("string", say, "cev", cev, "gfn", len(list(hedef.rglob("*.gfn"))), "loc", len(list(hedef.rglob("eng_us.loc"))), "dosya", sum(1 for q in hedef.rglob("*") if q.is_file()))
if __name__ == "__main__": main()
