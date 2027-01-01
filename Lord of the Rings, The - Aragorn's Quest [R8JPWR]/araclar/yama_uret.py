#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""R8JPWR (LOTR: Aragorn's Quest) Turkce yama uretici.

- files/Data/StringsNTSC/*.str (32 dosya): 0x10 baslik + n x 60 bayt kayit + UTF-16LE dize havuzu.
  Kayitlarda 4 dize isaretcisi vardir (alan 1,2,3 ve 7); metinler alan 7'dedir.
  Ceviri CSV'sindeki (EN->TR) metinlerle havuz yeniden kurulur, isaretciler guncellenir.
- Fontlar: 24 kaynak FNC metin lookup tablosu 256 girdili, Latin1. Altı Türkçe genişletilmiş kodun desteği doğrulanmadı; font dosyaları bu metin üreticisinde değiştirilmez.
"""
from __future__ import annotations
import csv, hashlib, re, struct, sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar")); import riivolution_xml
ID6 = "R8JPWR"
K = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\R8JPWR\kaynak\files\Data\StringsNTSC")
YAMA = OYUN / "yama"
PAL=K.parents[3]/"pal_audit/files/Data/StringsPAL"
HEDEF = YAMA / "riivolution" / ID6 / "files/Data"

MARK=re.compile(r"\\c[A-Z]{3}|#[TCSNPW]|<[^>\r\n]+>|%[0-9.]*[a-zA-Z]|\\n|\n|\r|\[[AB]\]")

def oku_str(b, off):
    assert off%2==0 and 0<=off<len(b)
    q=off
    while q+2<=len(b) and b[q:q+2]!=b"\0\0":q+=2
    assert q+2<=len(b)
    return b[off:q].decode("utf-16-le")

def isle(b, cev):
    magic,n,size,z=struct.unpack_from("<IIII",b,0);assert magic==0x5a177 and size==len(b) and z==0
    start=16+60*n; recs=[list(struct.unpack_from("<15I",b,16+60*i)) for i in range(n)]
    original={}; changes={}
    for r in recs:
        for j in (1,2,3,7):
            o=r[j];assert o>=start; original[o]=oku_str(b,o)
        for j in (1,2,3):assert original[r[j]]==""
        o=r[7];text=original[o]; new=cev.get(text,text)
        assert not text or text in cev or text.startswith("<<<"),repr(text)
        assert MARK.findall(text)==MARK.findall(new),repr(text)
        assert bool(text)==bool(new)
        assert o not in changes or changes[o]==new
        changes[o]=new
    order=sorted(original);assert order[0]==start
    mapping={}; pool=bytearray()
    # Source has per-string extra zero units, including the final terminator. Preserve
    # every unreferenced gap exactly rather than dropping bytes and compacting the pool.
    for i,o in enumerate(order):
        end=o+len(original[o].encode("utf-16-le"))+2; nxt=order[i+1] if i+1<len(order) else len(b)
        assert end<=nxt and not any(b[end:nxt]),(o,end,nxt)
        mapping[o]=start+len(pool); pool+=changes.get(o,original[o]).encode("utf-16-le")+b"\0\0"+b[end:nxt]
    out=bytearray(b[:16]);struct.pack_into("<I",out,8,start+len(pool))
    for r in recs:
        for j in (1,2,3,7):r[j]=mapping[r[j]]
        out+=struct.pack("<15I",*r)
    out+=pool
    return bytes(out),n,original

def main():
    rows=list(csv.DictReader((OYUN/"ceviri/strings.csv").open(encoding="utf-8-sig",newline="")))
    cev={r["EN"]:r["TR"] for r in rows};assert len(rows)==len(cev)==5153
    files=sorted(K.glob("*_English.str"));assert len(files)==32
    outputs={};seen=set();total=0
    for p in files:
        b=p.read_bytes(); out,n,original=isle(b,cev); total+=n
        for i in range(n):
            orig=oku_str(b,struct.unpack_from("<I",b,16+60*i+28)[0]); actual=oku_str(out,struct.unpack_from("<I",out,16+60*i+28)[0]); assert actual==cev.get(orig,orig)
            if orig in cev:seen.add(orig)
        outputs[p.name]=out
    assert seen==set(cev)
    pal_rows=list(csv.DictReader((OYUN/"ceviri/strings_pal.csv").open(encoding="utf-8-sig",newline="")))
    pal_map={r["EN"]:r["TR"] for r in pal_rows};assert len(pal_rows)==len(pal_map)==102 and not set(pal_map)&set(cev)
    assert all(r["NTSC_EN"] in cev and MARK.findall(r["EN"])==MARK.findall(r["TR"]) for r in pal_rows)
    pal_translation={**cev,**pal_map};pal_outputs={};pal_seen=set();pal_total=0
    for locale in ("English","UKEnglish"):
        pf=sorted(PAL.glob(f"*_{locale}.str"));assert len(pf)==32
        for p in pf:
            b=p.read_bytes();out,n,original=isle(b,pal_translation);pal_total+=n
            for i in range(n):
                s=oku_str(b,struct.unpack_from("<I",b,16+60*i+28)[0])
                if s in pal_map:pal_seen.add(s)
            pal_outputs[p.name]=out
    assert pal_seen==set(pal_map)
    for folder,group in (("StringsNTSC",outputs),("StringsPAL",pal_outputs)):
        dest=HEDEF/folder;dest.mkdir(parents=True,exist_ok=True)
        for name,out in group.items():(dest/name).write_bytes(out)
    import home
    home.build_home()
    from csans_font import build
    build()
    from rgba8_font import build as build_rgba8
    build_rgba8()
    from p8_font import build as build_p8
    build_p8()
    from i8_font import build as build_i8
    build_i8()
    from cmpr_font import build as build_cmpr
    build_cmpr()
    from nottke2_font import build as build_nottke2
    build_nottke2()
    from startup_strap import build as build_startup
    build_startup()
    from startup_warning import build as build_warning
    build_warning()
    xml=riivolution_xml.uret(ID6,YAMA,"The Lord of the Rings: Aragorn's Quest Türkçe Yama","StringsPAL/NTSC, HOME ve 25 native Unicode font ve başlangıç uyarıları Türkçe glifleri")
    print(len(outputs)+len(pal_outputs),"English native files",total+pal_total,"records",len(seen)+len(pal_seen),"exact CSV keys",xml)

if __name__ == "__main__":
    main()
