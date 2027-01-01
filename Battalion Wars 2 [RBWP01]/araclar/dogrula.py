#!/usr/bin/env python3
"""Independent validation of Battalion Wars 2 STR files."""
from pathlib import Path
import csv,os,re,struct,sys,collections,xml.etree.ElementTree as ET
G=Path(__file__).resolve().parent.parent
S=Path(os.environ.get("TEMP",str(Path.home()/"AppData/Local/Temp")))/"opencode/wii/RBWP01/kaynak/DATA/files/Data/Strings"
if not S.is_dir(): S=Path.home()/"AppData/Local/Temp/opencode/wii/RBWP01/kaynak/DATA/files/Data/Strings"
D=G/"yama/riivolution/RBWP01/files/Data/Strings"
def str_parse(b):
    magic,n,size,z=struct.unpack_from("<4I",b);assert magic==0x5a177 and size==len(b)
    pool=16+56*n; assert pool<=len(b)
    records=[]
    for i in range(n):
        v=list(struct.unpack_from("<14I",b,16+i*56))
        for k in (1,2,3,7):
            o=v[k]
            if not o: v[k]=None;continue
            assert o>=pool and o%2==0 and o<len(b)
            q=o
            while q+1<len(b) and b[q:q+2]!=b"\x00\x00": q+=2
            assert q+1<len(b)
            v[k]=b[o:q].decode("utf-16-le")
        records.append(v)
    return n,z,records
def clean(s):
    repl={"\u2018":"'","\u2019":"'","\u201c":'"',"\u201d":'"',
          "\u2013":"-","\u2014":"-","\u2026":"...","\u0152":"OE","\u0153":"oe",
          "\x82":"'","\x84":'"',"\x85":"...","\x91":"'","\x92":"'","\x93":'"',"\x94":'"',
          "\x96":"-","\x97":"-","\x8c":"OE","\x9c":"oe","\u201a":"'","\u201e":'"'}
    for a,b in repl.items():s=s.replace(a,b)
    return s
def main():
    rows=list(csv.DictReader((G/"ceviri/strings.csv").open(encoding="utf-8-sig",newline="")))
    assert len(rows)==3275 and len({r["EN"] for r in rows})==len(rows)
    tokens=lambda s:collections.Counter(re.findall(r"\\c[A-Z0-9]{3}|%[1-9](?!\d)|\\n|\n|\r",s))
    for r in rows:assert r["TR"]!="" and tokens(r["EN"])==tokens(r["TR"])
    mp={r["EN"]:r["TR"] if r["TR"]==r["EN"] else clean(r["TR"]) for r in rows}
    files={p.name for p in S.glob("*English.str")}-{ "creditsEnglish.str" }
    assert len(files)==70 and files<={p.name for p in D.glob("*.str")}
    count=0;alltext=set()
    for name in files:
        n,z,old=str_parse((S/name).read_bytes());n2,z2,new=str_parse((D/name).read_bytes())
        assert n==n2 and z==z2
        for a,b in zip(old,new):
            count+=1
            if a[7] and a[7].strip(): alltext.add(a[7])
            a[7]=mp.get(a[7],a[7])
            assert a==b,name
    assert count==8633 and alltext==set(mp)
    root=ET.parse(G/"yama/riivolution/RBWP01.xml").getroot()
    from font_additive_dogrula import verify
    fontpaths,fontbytes=verify(root)
    from font_additive_more_dogrula import verify as verify_more
    paths_more,bytes_more=verify_more(root)
    from native_font_inputs import check as editable_font_check
    editable_font_check()
    assert not fontpaths & paths_more
    fontpaths|=paths_more; fontbytes+=bytes_more
    from home_dogrula import validate_home
    from font_additive_dogrula import fst
    runtime=fst()
    source_english={k.rsplit("/",1)[-1]:v for k,v in runtime.items() if k.startswith("/Data/Strings/") and k.endswith("English.str")}
    assert set(source_english)==files|{"creditsEnglish.str"} and all((S/name).stat().st_size==size for name,size in source_english.items())
    print("PAL English FST:",len(source_english),"actual source banks; 70 translated, credits unchanged.")
    homebytes=validate_home(root,runtime)
    homepaths={e.get("disc") for e in root.findall(".//file") if e.get("disc").startswith(("/Data/HomeButton2/","/Data/HomeButton3/"))}
    from strap_dogrula import verify as verify_strap
    strappaths,strapbytes=verify_strap(root,runtime)
    from locale_ek_dogrula import verify as verify_locale
    localepaths,localebytes=verify_locale(root,runtime,str_parse,clean)
    assert {p.name for p in D.glob("*.str")}==files|{p.rsplit("/",1)[-1] for p in localepaths}
    assert {e.get("disc") for e in root.findall(".//file")}=={"/Data/Strings/"+n for n in files}|fontpaths|homepaths|strappaths|localepaths
    assert len(root.findall(".//file"))==163
    print(f"KONTROL {len(files)} STR / {count} kayıt; 14 FONT FST / {fontbytes} B; HATA 0")
if __name__=="__main__":
    try:main()
    except Exception as e:print("HATA 1:",repr(e));sys.exit(1)
