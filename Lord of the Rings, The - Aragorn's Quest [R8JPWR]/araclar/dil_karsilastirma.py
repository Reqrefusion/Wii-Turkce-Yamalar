"""Read-only native STR source comparison/export; no game patch changes."""
import argparse,csv,hashlib,io,json,re,struct,subprocess
from pathlib import Path
GAME=Path(__file__).resolve().parents[1]
TMP=Path.home()/"AppData/Local/Temp/opencode/wii/R8JPWR"
WBFS=Path(r"E:\wbfs\Lord of the Rings, The - Aragorn's Quest [R8JPWR]\R8JPWR.wbfs")
LOC={"NTSC_EN":("NTSC","English"),"NTSC_FR":("NTSC","French"),"NTSC_PT":("NTSC","Portuguese"),"NTSC_ES":("NTSC","Spanish"),"PAL_EN":("PAL","English"),"PAL_UK":("PAL","UKEnglish"),"PAL_FR":("PAL","French"),"PAL_DE":("PAL","German"),"PAL_IT":("PAL","Italian"),"PAL_ES":("PAL","Spanish"),"PAL_NL":("PAL","Dutch")}
ABSENT=("NTSC_DE","NTSC_IT","NTSC_NL","NTSC_JP","PAL_PT","PAL_JP")
PTR=(1,2,3,7)
NONPTR=tuple(j for j in range(15) if j not in PTR)
TOKEN=re.compile(r"\\c[A-Z]{3}|#[TCSNPW]|<[^>\r\n]+>|%[0-9.]*[a-zA-Z]|\\n|\n|\r|\[[AB]\]|[\x00-\x1f\x7f]")
OUT=GAME/"ceviri/dil_karsilastirma.csv"
MAN=GAME/"ceviri/dil_kaynaklari.json"

def sha(b):return hashlib.sha256(b).hexdigest()

def file_path(scope,language,name):
    if scope=="NTSC": root=TMP/"kaynak"
    elif language in ("English","UKEnglish"): root=TMP/"pal_audit"
    else: root=TMP/"locale_audit"
    return root/f"files/Data/Strings{scope}/{name}_{language}.str"

def parse(b):
    magic,n,size,z=struct.unpack_from("<4I",b)
    assert magic==0x5a177 and size==len(b) and z==0
    base=16+60*n
    recs=list(struct.iter_unpack("<15I",b[16:base]))
    assert len(recs)==n
    strings={};ends={}
    for row in recs:
        for j in PTR:
            off=row[j]; assert base<=off<len(b) and off%2==0
            if off in strings: continue
            q=off
            while q+2<=len(b) and b[q:q+2]!=b"\0\0": q+=2
            assert q+2<=len(b)
            s=b[off:q].decode("utf-16-le")
            assert s.encode("utf-16-le")+b"\0\0"==b[off:q+2]
            strings[off]=s; ends[off]=q+2
    order=sorted(strings);assert order[0]==base
    gaps={}
    for i,p in enumerate(order):
        stop=order[i+1] if i+1<len(order) else len(b)
        assert ends[p]<=stop and not any(b[ends[p]:stop])
        gaps[p]=stop-ends[p]
    assert b[:base]+b"".join(strings[p].encode("utf-16-le")+b"\0\0"+bytes(gaps[p]) for p in order)==b
    assert all(not strings[r[j]] for r in recs for j in (1,2,3))
    return recs,strings,ends,gaps

def canonical(filename):
    with (GAME/"ceviri"/filename).open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    m={r["EN"]:r["TR"] for r in rows}
    assert len(m)==len(rows)
    return m

def create():
    cet=canonical("strings.csv");pal=canonical("strings_pal.csv")
    assert len(cet)==5153 and len(pal)==102 and not set(cet)&set(pal)
    pal={**cet,**pal}
    names=sorted(p.stem.rsplit("_",1)[0] for p in (TMP/"kaynak/files/Data/StringsNTSC").glob("*_English.str"))
    assert len(names)==32
    out=io.StringIO(newline="")
    fields=["bank","record_index","native_nonpointer_u32_hex","TR_NTSC","TR_PAL"]
    for label in LOC:
        fields += [label, label+"_state",label+"_pointers",label+"_len_and_padding",label+"_controls_utf16le"]
    fields += [label+"_state" for label in ABSENT]
    writer=csv.DictWriter(out,fieldnames=fields,lineterminator="\n")
    writer.writeheader()
    manifest={"game":"R8JPWR","format":"STR/v0x5a177/UTF16LE","missing":ABSENT,"identity":"same bank + ordinal + exact 11 nonpointer u32 across 11 source locales; separate NTSC and PAL English/TR","files":{}}
    record_count=0
    for name in names:
        source={}
        for label,(scope,lang) in LOC.items():
            p=file_path(scope,lang,name); b=p.read_bytes()
            source[label]=parse(b)
            manifest["files"][f"/Data/Strings{scope}/{p.name}"]={"sha256":sha(b),"size":len(b),"records":len(source[label][0])}
        recs=source["NTSC_EN"][0]
        for label,current in source.items():
            assert len(current[0])==len(recs)
            assert all(tuple(r[j] for j in NONPTR)==tuple(s[j] for j in NONPTR) for r,s in zip(recs,current[0])),(name,label)
        for i,rec in enumerate(recs):
            row={"bank":name,"record_index":i,"native_nonpointer_u32_hex":struct.pack("<11I",*(rec[j] for j in NONPTR)).hex()}
            for label,(records,strings,ends,gaps) in source.items():
                r=records[i];off=r[7];value=strings[off]
                row[label]=value;row[label+"_state"]="active" if value else "active_empty"
                row[label+"_pointers"]=",".join(str(r[j]) for j in PTR)
                row[label+"_len_and_padding"]=",".join(f"{ends[r[j]]-r[j]}:{gaps[r[j]]}" for j in PTR)
                row[label+"_controls_utf16le"]=json.dumps([[len(value[:m.start()].encode("utf-16-le")),m.group().encode("utf-16-le").hex()] for m in TOKEN.finditer(value)],separators=(",",":"))
            row["TR_NTSC"]=cet.get(row["NTSC_EN"],row["NTSC_EN"])
            row["TR_PAL"]=pal.get(row["PAL_EN"],row["PAL_EN"])
            for label in ABSENT: row[label+"_state"]="missing_locale"
            writer.writerow(row)
            record_count+=1
    assert record_count==17195
    return out.getvalue().encode("utf-8-sig"), (json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");args=ap.parse_args()
    if not(args.extract or args.export or args.check):ap.error("--extract/--export/--check")
    if args.extract:
        wit=GAME.parent/"araclar/wit/wit.exe"
        # Only explicitly manifested source FST names, and no media.
        sources=json.loads(MAN.read_text(encoding="utf-8"))["files"]
        for root,scope,langs in ((TMP/"kaynak","NTSC",["English","French","Portuguese","Spanish"]),(TMP/"pal_audit","PAL",["English","UKEnglish"]),(TMP/"locale_audit","PAL",["French","German","Italian","Spanish","Dutch"])):
            paths=[p for p in sources if p.startswith(f"/Data/Strings{scope}/") and Path(p).stem.rsplit("_",1)[1] in langs]
            subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(root),"--overwrite","--psel","DATA",*[x for p in paths for x in ("--files","+/files"+p)]],check=True)
    if args.export or args.check:
        table,manifest=create()
        if args.export:
            if MAN.exists(): assert MAN.read_bytes()==manifest,"native source SHA mismatch"
            OUT.write_bytes(table);MAN.write_bytes(manifest)
        if args.check:
            assert OUT.read_bytes()==table and MAN.read_bytes()==manifest
        print("DIL HATA0: 352 native STR banks, 17195 matching record identities, 189145 physical locale records; UTF16LE/control/gap roundtrip; 6 missing regional locales explicitly marked")
if __name__=="__main__":main()