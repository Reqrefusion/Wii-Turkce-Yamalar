#!/usr/bin/env python3
"""Wii Sports [RSPP01] Türkçe yama üreticisi.

EN SportsStatic/local.carc (Yaz0 + U8) içindeki common_message.bmg, sports_message.bmg ve
5 BRFNT fontu yamalanır; diğer arşiv girdileri korunur; sonuç 5 dil klasörüne yazılır.
"""

from __future__ import annotations

import csv
import hashlib
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr  # noqa: E402
import font_yama
import riivolution_xml  # noqa: E402

ID6 = "RSPP01"
WBFS = Path(r"E:\wbfs\SPORTS PACK for REVOLUTION [RSPP01]\RSPP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp")) / "opencode" / "wii" / ID6
KAYNAK = GECICI / "kaynak"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DILLER = ["EN", "FR", "GE", "IT", "SP"]
ARSIV_REL = "SportsStatic/local.carc"


def yaz0_ac(b: bytes) -> bytes:
    n = struct.unpack_from(">I", b, 4)[0]
    out = bytearray(); p = 0x10
    while len(out) < n:
        fl = b[p]; p += 1
        for i in range(8):
            if len(out) >= n:
                break
            if fl & (0x80 >> i):
                out.append(b[p]); p += 1
            else:
                a, bb = b[p], b[p + 1]; p += 2
                d = ((a & 0xF) << 8) | bb; l = a >> 4
                if l == 0:
                    l = b[p] + 0x12; p += 1
                else:
                    l += 2
                for _ in range(l):
                    out.append(out[-d - 1])
    return bytes(out)


def yaz0_literal_sik(b: bytes) -> bytes:
    out = bytearray(b"Yaz0") + struct.pack(">I", len(b)) + b"\x00" * 8
    p = 0
    while p < len(b):
        parca = b[p:p + 8]; p += len(parca)
        fl = 0
        for i in range(len(parca)):
            fl |= 0x80 >> i
        out.append(fl); out += parca
    return bytes(out)


def u8_ac(b: bytes):
    if b[:4] != b"U\xaa8-":
        raise ValueError("U8 değil")
    root_off, hdr_size, data_off = struct.unpack_from(">III", b, 4)
    n = struct.unpack_from(">I", b, root_off + 8)[0]
    base = root_off + n * 12
    entries = []
    for i in range(1, n):
        p = root_off + i * 12
        no = int.from_bytes(b[p + 1:p + 4], "big")
        do, sz = struct.unpack_from(">II", b, p + 4)
        son = b.find(b"\x00", base + no)
        entries.append((b[base + no:son].decode("latin1"), b[do:do + sz]))
    return entries


def u8_kur(entries) -> bytes:
    n = len(entries) + 1
    root_off = 0x20
    base = root_off + n * 12
    isimler = bytearray(b"\x00"); nameoffs = []
    for name, _ in entries:
        nameoffs.append(len(isimler)); isimler += name.encode("latin1") + b"\x00"
    data_off = (base + len(isimler) + 0x1F) & ~0x1F
    nodes = bytearray(bytes([1]) + b"\x00\x00\x00" + struct.pack(">II", 0, n))
    cur = data_off; veriler = bytearray()
    for (name, data), no in zip(entries, nameoffs):
        nodes += bytes([0]) + no.to_bytes(3, "big") + struct.pack(">II", cur, len(data))
        veriler += data; cur += len(data)
        pad = (-cur) & 0x1F
        if pad:
            veriler += b"\x00" * pad; cur += pad
    hdr = b"U\xaa8-" + struct.pack(">III", root_off, base + len(isimler), data_off) + b"\x00" * 16
    govde = hdr + bytes(nodes) + bytes(isimler)
    govde += b"\x00" * (data_off - len(govde))
    return govde + bytes(veriler)


def bmg_oku(b: bytes):
    total = struct.unpack_from(">I", b, 8)[0]
    inf_p = 0x20; inf_sz = struct.unpack_from(">I", b, inf_p + 4)[0]
    count = struct.unpack_from(">H", b, inf_p + 8)[0]
    dat_p = inf_p + inf_sz; base = dat_p + 8
    offsets = [struct.unpack_from(">I", b, inf_p + 16 + i * 12)[0] for i in range(count)]
    mesajlar, escapes, hams = [], [], []
    for off in offsets:
        start = base + off
        p = start; parts, esc, metin = [], [], []
        while True:
            if b[p:p + 2] == b"\x00\x1a":
                if metin:
                    parts.append("".join(metin)); metin = []
                size = b[p + 2]; esc.append(b[p:p + size]); parts.append(f"[[{len(esc) - 1}]]"); p += size
            elif b[p:p + 2] == b"\x00\x00":
                break
            else:
                metin.append(b[p:p + 2].decode("utf-16-be")); p += 2
        if metin:
            parts.append("".join(metin))
        mesajlar.append("".join(parts)); escapes.append(esc)
        hams.append(b[start:p + 2])
    return {"count": count, "mesajlar": mesajlar, "escapes": escapes, "hams": hams,
            "ham": b, "inf_p": inf_p, "inf_sz": inf_sz}


def bmg_kodla(tokens, escapes):
    out = bytearray(); p = 0
    for m in re.finditer(r"\[\[(\d+)\]\]", tokens):
        out += tokens[p:m.start()].encode("utf-16-be"); out += escapes[int(m.group(1))]; p = m.end()
    out += tokens[p:].encode("utf-16-be")
    return bytes(out)


def bmg_yaz(veri, tr_tokens):
    ham = veri["ham"]; inf_p, inf_sz = veri["inf_p"], veri["inf_sz"]
    inf = bytearray(ham[inf_p:inf_p + inf_sz])
    dat_p = inf_p + inf_sz; dat_sz = struct.unpack_from(">I", ham, dat_p + 4)[0]
    mid = ham[dat_p + dat_sz:]
    payload = bytearray(b"\x00\x00")
    shared={}
    for i, tok in enumerate(tr_tokens):
        code=bmg_kodla(tok, veri["escapes"][i]) + b"\x00\x00"
        oldoff=struct.unpack_from(">I",inf,16+i*12)[0]
        if code==b"\x00\x00":off=0
        elif (oldoff,code) in shared:off=shared[oldoff,code]
        else:
            off=len(payload); shared[oldoff,code]=off; payload+=code
        struct.pack_into(">I",inf,16+i*12,off)
    payload+=b"\x00"*((-(8+len(payload)))&31)
    dat_sz_yeni = 8 + len(payload); total = 0x20 + len(inf) + dat_sz_yeni + len(mid)
    header = bytearray(ham[:0x20]); struct.pack_into(">I", header, 8, total)
    return bytes(header) + bytes(inf) + b"DAT1" + struct.pack(">I", dat_sz_yeni) + bytes(payload) + mid


def kaynak_cikar(yenile=False):
    if all((KAYNAK / "files" / d / ARSIV_REL).is_file() for d in DILLER) and not yenile:
        return
    KAYNAK.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(WIT), "extract", str(WBFS), "--files", "+*SportsStatic/local.carc",
                    "--dest", str(KAYNAK), "--overwrite", "--psel", "DATA"], check=True, capture_output=True)

SOURCE_SHA={"EN":"36733e35a8e44ce9f665b02fda7c257f883f909b1f97d224be8b453c04755051","FR":"9de0dc8176ebe0b3c93292643a812dbae6ca492e162e3724e3d2f2081f1fdddb","GE":"9dd5bda0c9a495ad1c9c04296a8d37a1606c338d0912d527e39d18e3367183d3","IT":"eab0b920be3697169190775cde63550c4a6482b237bbf6b33173cd36bbc39198","SP":"1093d4516b9db55a738a850e15767a59fb56971ab9ef6a14fae2a5d23f92658f"}
FONT_SHA={"pac_nRodDb_32_I4.brfnt":"0623f01710e158924874a3b8de4bcb7ddd51c8d96718cff54a026d9152f58a5b","pac_nRodDb_32_IA4.brfnt":"1d46da2dd776c778558a85607bf553fd33a50ffed37347252365e9719c9a472e","pac_nRodDb_62_IA4.brfnt":"633e303e223cb93efa47416d30684177ae0e415b788c2c9bbd1983245388d99c","pac_nRodEb_32_I4.brfnt":"1d2b6782e0e56fff002609bd75f474c39a13760d1802de99070ca022300a354f","pac_nRodEb_70_IA4.brfnt":"70114a0126fc86233a9ace515a9cf5f9b731d4a1e3f0cf373bb9c53a49daa7cc"}
MARK=re.compile(r"\[\[\d+\]\]|[\ue000-\uf8ff㌍㍗㌦㌣㌃㌶㍑+⇒×]")

def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--source-en",type=Path,help="Original EN source folder; all five locale siblings required")
    parser.add_argument("--font-only",action="store_true",help="Rebuild only native fonts in existing locale-specific archives")
    args=parser.parse_args()
    if args.source_en is None: kaynak_cikar()
    base=args.source_en.parent if args.source_en is not None else KAYNAK / "files"
    hedef_kok=YAMA / "riivolution" / ID6
    rows=list(csv.DictReader((CEVIRI/"RSPP01.csv").open(encoding="utf-8-sig",newline="")))
    tr_map={r["anahtar"]:r for r in rows}; assert len(rows)==len(tr_map)==1333
    variants=list(csv.DictReader((CEVIRI/"locale_overrides.csv").open(encoding="utf-8-sig",newline="")))
    by_locale={(r["locale"],r["anahtar"]):r for r in variants}; assert len(by_locale)==len(variants)
    used=set("".join(r["TR"] for r in rows+variants))-set("\n\r\t")
    source={}
    for dil in DILLER:
        raw=(base/dil/ARSIV_REL).read_bytes(); assert hashlib.sha256(raw).hexdigest()==SOURCE_SHA[dil]
        source[dil]=yaz0_ac(raw)
    canon=font_yama.members(source["EN"])
    enmsgs={name:bmg_oku(canon[name]) for name in ("common_message.bmg","sports_message.bmg")}
    # Existing 5 patched fonts were produced from EN source. Regenerate them reproducibly;
    # their previous hashes protect glyph mapping, metrics and pixels exactly.
    fonts={}
    for name,sha in FONT_SHA.items():
        fonts[name],_=brfnt_tr.font_isle(canon[name],used)
        if os.environ.get("RSPP01_FONT_MODE")=="generated":assert hashlib.sha256(fonts[name]).hexdigest()==sha,(name,"old font changed")
        else:
            from font_work import apply
            fonts[name]=apply(name,canon[name],fonts[name])
    if args.font_only:
        for dil in DILLER:
            hedef=hedef_kok/"files"/dil/ARSIV_REL
            raw=yaz0_ac(hedef.read_bytes()); old=font_yama.members(raw)
            assert old.keys()==font_yama.members(source[dil]).keys(),"Run full rebuild first"
            result=font_yama.u8_repack(raw,fonts); new=font_yama.members(result)
            assert all(old[k]==new[k] for k in old if k not in fonts)
            assert all(new[k]==fonts[k] for k in fonts)
            if raw!=result:hedef.write_bytes(yaz0_literal_sik(result))
        print("5 language archives, only fonts verified")
        return 0
    outputs={}; matched=set()
    for dil in DILLER:
        raw=source[dil]; m=font_yama.members(raw); replacements=dict(fonts)
        for name,en in enmsgs.items():
            v=bmg_oku(m[name]); ad=name.split("_")[0]; assert v["count"]==en["count"]
            tr_tokens=[]
            for i,txt in enumerate(v["mesajlar"]):
                key=f"{ad}_{i}"; r=tr_map[key]; assert r["EN"]==en["mesajlar"][i]
                change=(dil,key); sigdiff=v["escapes"][i]!=en["escapes"][i] or MARK.findall(txt)!=MARK.findall(r["EN"]) or bool(txt)!=bool(r["EN"])
                if sigdiff:
                    vr=by_locale[change]; assert vr["SRC"]==txt; tr=vr["TR"];matched.add(change)
                else: tr=r["TR"]
                assert MARK.findall(txt)==MARK.findall(tr) and bool(txt)==bool(tr),(dil,key)
                if dil=="EN":assert txt.count("\n")==tr.count("\n"),(dil,key)
                tr_tokens.append(tr)
            new=bmg_yaz(v,tr_tokens); verify=bmg_oku(new)
            assert verify["mesajlar"]==tr_tokens and verify["escapes"]==v["escapes"]
            replacements[name]=new
        result=font_yama.u8_repack(raw,replacements)
        result_m=font_yama.members(result)
        assert result_m.keys()==m.keys()
        assert all(result_m[k]==m[k] for k in m if k not in replacements)
        outputs[dil]=yaz0_literal_sik(result)
    assert matched==set(by_locale)
    for dil,arc in outputs.items():
        hedef=hedef_kok/"files"/dil/ARSIV_REL; hedef.parent.mkdir(parents=True,exist_ok=True); hedef.write_bytes(arc)
    xml=riivolution_xml.uret(ID6,YAMA,"Wii Sports Türkçe Yama","araclar/yama_uret.py tarafından üretildi")
    print(len(rows),"canonical rows,",len(variants),"locale overrides, 5 native locale archives",xml)

# Üretimden sonra fontları onar: CMAP araması ve dış çizgi (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "RSPP01")

if __name__ == "__main__":
    raise SystemExit(main())
