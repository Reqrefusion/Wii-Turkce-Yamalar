#!/usr/bin/env python3
"""Independent native STR and FNC map audit. No producer import."""
import csv,hashlib,re,struct,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SRC=Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\R8JPWR\kaynak")
OUT=ROOT/"yama/riivolution"; REL="Data/StringsNTSC"; PAL=SRC.parent/"pal_audit"; FST_SHA="f3cc749dc080b466a7891325f54f011615050abbd70943f1a8206ea11c9a2f4c"
MARK=re.compile(r"\\c[A-Z]{3}|#[TCSNPW]|<[^>\r\n]+>|%[0-9.]*[a-zA-Z]|\\n|\n|\r|\[[AB]\]")
PTR=(1,2,3,7)
def sha(b):return hashlib.sha256(b).hexdigest()
def read_str(b):
    h=struct.unpack_from("<4I",b); assert h[0]==0x5a177 and h[2]==len(b) and h[3]==0
    n=h[1];start=16+60*n; recs=list(struct.iter_unpack("<15I",b[16:start])); assert len(recs)==n
    strings={}; ends={}
    for r in recs:
        for j in PTR:
            off=r[j];assert start<=off<len(b) and off%2==0
            if off not in strings:
                q=off
                while q+2<=len(b) and b[q:q+2]!=bytes(2):q+=2
                assert q+2<=len(b);strings[off]=b[off:q].decode("utf-16-le");ends[off]=q+2
    order=sorted(strings);assert order[0]==start
    gaps={}
    for i,o in enumerate(order):
        stop=order[i+1] if i+1<len(order) else len(b); assert ends[o]<=stop;gaps[o]=b[ends[o]:stop]; assert not any(gaps[o])
    return recs,strings,gaps

def paths(b):
    n=int.from_bytes(b[8:12],"big");names=12*n;stack=[("",n)];result={}
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        t,o,z=struct.unpack_from(">III",b,12*i);p=names+(t&0xffffff);name=b[p:b.index(0,p)].decode("latin1");path=stack[-1][0]+"/"+name
        if t>>24:stack.append((path,z))
        else:result[path]=z
    return result

def fonts():
    # Version 1 lookup is the terminal 256x16-bit index array. Prove ASCII identity,
    # consecutive Western European mapping, and common exact table across source fonts.
    base=SRC/"files/Data/font"; examples=[]; hud=[]; common=None
    for p in sorted(base.glob("*.fnc")):
        b=p.read_bytes();assert b[:4]==b"fnc0";version=int.from_bytes(b[4:6],"little")
        if version!=1:hud.append(p.name);continue
        m=struct.unpack("<256H",b[-512:]);assert all(m[c]==c for c in range(32,127));assert max(m)==246
        if common is None:common=m
        assert common==m;assert all(m[ord(c)] for c in "ÇçÖöÜü")
        examples.append(p.name)
    assert len(examples)==24 and len(hud)==1
    print("FONT BLOCKER:",len(examples),"native text FNC with verified 256-entry Latin1 lookup. Latin1 mappings exist (nottke2 source placeholder bitmaps are repaired separately); ĞğİıŞş beyond lookup. HUD version 2 not treated as text font. Twenty-five physical fonts patched separately with real Unicode page; other native fonts unresolved.")

def main():
    rows=list(csv.DictReader((ROOT/"ceviri/strings.csv").open(encoding="utf-8-sig",newline="")));tr={r["EN"]:r["TR"] for r in rows};assert len(rows)==len(tr)==5153
    fst=(SRC/"sys/fst.bin").read_bytes();assert sha(fst)==FST_SHA;fpaths=paths(fst)
    assert sha((PAL/"sys/fst.bin").read_bytes())==FST_SHA
    dol=(PAL/"sys/main.dol").read_bytes();assert sha(dol)=="02afc045f267273cbbe06ce76409f351d6403af0d555c5147ab5f70acede305b"
    assert dol.count(b"data/StringsPAL")==2 and b"StringsNTSC" not in dol
    pal_rows=list(csv.DictReader((ROOT/"ceviri/strings_pal.csv").open(encoding="utf-8-sig",newline="")))
    pal_override={r["EN"]:r for r in pal_rows};assert len(pal_rows)==len(pal_override)==102 and not set(pal_override)&set(tr)
    pfiles=PAL/"files/Data/StringsPAL";assert len(list(pfiles.glob("*.str")))==64
    pal_seen=set()
    for f in sorted(pfiles.glob("*_English.str")):
        assert f.read_bytes()==(pfiles/f.name.replace("_English.str","_UKEnglish.str")).read_bytes()
        a,sa,_=read_str((SRC/"files"/REL/f.name).read_bytes());b,sb,_=read_str(f.read_bytes());assert len(a)==len(b)
        for x,y in zip(a,b):
            assert all(x[j]==y[j] for j in range(15) if j not in PTR)
            s=sb[y[7]]
            if s in pal_override:
                row=pal_override[s];assert row["NTSC_EN"]==sa[x[7]] and row["NTSC_EN"] in tr
                assert MARK.findall(s)==MARK.findall(row["TR"]);pal_seen.add(s)
    assert pal_seen==set(pal_override)
    xml=ET.parse(OUT/"R8JPWR.xml"); all_nodes=xml.findall(".//file");assert len(all_nodes)==159;nodes=[n for n in all_nodes if n.attrib["disc"].endswith(".str")];assert len(nodes)==96
    expected={f"/{REL}/{p.name}" for p in (SRC/"files"/REL).glob("*_English.str")};assert len(expected)==32
    expected|={f"/Data/StringsPAL/{p.name}" for p in pfiles.glob("*.str")}
    assert len(expected)==96 and {n.attrib["disc"] for n in nodes}==expected and expected<=fpaths.keys()
    assert all(n.attrib["external"]=="R8JPWR/files"+n.attrib["disc"] for n in nodes)
    native_other={p.name for p in (SRC/"files"/REL).glob("*.str") if not p.name.endswith("_English.str")};assert len(native_other)==96
    seen=set();notes=set();pal_notes=set();total=0;nonempty=0;changed=0;size=0;gaps_size=0;font_needed=0;nontext=0;dupe=0
    stats={}
    pal_tr={**tr,**{k:r["TR"] for k,r in pal_override.items()}}
    for n in nodes:
        name=Path(n.attrib["disc"]).name;is_pal="/StringsPAL/" in n.attrib["disc"]
        orig=((pfiles if is_pal else SRC/"files"/REL)/name).read_bytes();assert len(orig)==fpaths[n.attrib["disc"]]
        new=(OUT/n.attrib["external"]).read_bytes();size+=len(new)
        active=pal_tr if is_pal else tr;scope=("PAL UKEnglish" if name.endswith("_UKEnglish.str") else "PAL English") if is_pal else "NTSC English"
        scope_stats=stats.setdefault(scope,[0,0,0,0,0]);scope_stats[0]+=1;scope_stats[4]+=len(new)
        a,sa,ga=read_str(orig);b,sb,gb=read_str(new);assert len(a)==len(b)
        mapping={};reverse={}
        for ra,rb in zip(a,b):
            assert all(ra[j]==rb[j] for j in range(15) if j not in PTR)
            for j in PTR:
                x,y=ra[j],rb[j];assert x not in mapping or mapping[x]==y;assert y not in reverse or reverse[y]==x
                mapping[x]=y;reverse[y]=x
                assert ga[x]==gb[y]
                if j!=7:assert sa[x]==sb[y]=="";nontext+=1
            src,dst=sa[ra[7]],sb[rb[7]];expected=active.get(src,src);assert dst==expected and MARK.findall(src)==MARK.findall(dst) and bool(src)==bool(dst),(name,total)
            if src in active:seen.add(src)
            elif src:assert src.startswith("<<<");(pal_notes if is_pal else notes).add(src)
            total+=1;nonempty+=bool(src);changed+=src!=dst;font_needed+=bool(set(dst)&set("ĞğİıŞş"))
            scope_stats[1]+=1;scope_stats[2]+=bool(src);scope_stats[3]+=src!=dst
        assert {mapping[x] for x in ga}==set(gb) and sorted(mapping)==[reverse[y] for y in sorted(reverse)]
        gaps_size+=sum(map(len,ga.values()));dupe+=4*len(a)-len(mapping)
    assert seen==set(pal_tr) and len(notes)==308 and len(pal_notes)==307
    assert {str(p.relative_to(OUT)).replace("\\","/") for p in (OUT/"R8JPWR").rglob("*") if p.is_file()}=={n.attrib["external"] for n in all_nodes}
    from home_dogrula import validate_home
    home_size=validate_home(xml,fpaths)
    from csans_dogrula import validate_csans
    csans_size=validate_csans(xml,fpaths)
    from rgba8_dogrula import validate_rgba8
    rgba8_size=validate_rgba8(xml,fpaths)
    from p8_dogrula import validate_p8
    p8_size=validate_p8(xml,fpaths)
    from i8_dogrula import validate_i8
    i8_size=validate_i8(xml,fpaths)
    from cmpr_dogrula import validate_cmpr
    cmpr_size=validate_cmpr(xml,fpaths)
    from nottke2_dogrula import validate_nottke2
    nottke2_size=validate_nottke2(xml,fpaths)
    from startup_dogrula import validate_startup
    startup_size=validate_startup(xml,fpaths)
    from startup_warning_dogrula import validate_warning
    warning_size=validate_warning(xml,fpaths)
    from font_work import verify_assets
    verify_assets()
    fonts()
    print("PAL source runtime",stats)
    print(f"TEXT HATA 0 | {total} records, {nonempty} nonempty, {changed} changed | {len(seen)} CSV keys, {len(notes)} NTSC / {len(pal_notes)} PAL original developer notes | {gaps_size} original gap bytes, {dupe} shared pointers, {nontext} native empty metadata | 96 STR FST, {size} B | HOME 8 FST, {home_size} B; 25 native font pairs 50 FST, {csans_size+rgba8_size+p8_size+i8_size+cmpr_size+nottke2_size} B; STARTUP 5 FST, {startup_size+warning_size} B; toplam 159 FST, {size+home_size+csans_size+rgba8_size+p8_size+i8_size+cmpr_size+nottke2_size+startup_size+warning_size} B | {font_needed} physical messages need six Turkish glyphs; native font coverage 25 physical font pairs proven")
if __name__=="__main__":main()
