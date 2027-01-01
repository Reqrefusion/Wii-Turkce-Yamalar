"""RK5P01 source-only native GFMC locale comparison, full binary roundtrip."""
from pathlib import Path
import argparse,collections,csv,hashlib,io,json,re,struct,subprocess,unicodedata
import gfmc
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/RK5P01/locale_audit"
WBFS=Path(r"E:\wbfs\Kirby's Epic Yarn [RK5P01]\RK5P01.wbfs")
LOC=("EnglishEU","EnglishUS","FrenchEU","FrenchUS","GermanEU","ItalianEU","Japanese","Korean","SpanishEU","SpanishUS")
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv"
PATCH=G/"yama/riivolution/RK5P01/files/message/EnglishEU"
TOK=re.compile(r"<[^<>]+>|\+|\*")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def parse(data):
    x=gfmc.coz(data)
    assert gfmc.kur(x["sec1_ham"],x["sec2_ham"],x["offsets"],x["sira"],x["recs"])==data
    ids=list(struct.iter_unpack(">III",x["sec2_ham"]))
    assert len(ids)==len(x["offsets"]) and len({i[0] for i in ids})==len(ids)
    base=struct.unpack_from(">I",data,24)[0]
    records={}
    for idx,(native,flag,ref) in enumerate(ids):
        assert ref%4==0 and 0<=ref//4<len(x["offsets"])
        off=x["offsets"][ref//4]
        texts=x["recs"][off]
        p=base+off+4;blocks=[];controls=[]
        for value in texts:
            raw=value.encode("utf-16-be");assert data[p:p+4]==gfmc.TX and struct.unpack_from(">I",data,p+4)[0]*2==len(raw) and data[p+8:p+8+len(raw)]==raw
            # Capture all nonprinting/private codepoints as well as the game's textual placeholders.
            tokens={(m.start(),m.end()) for m in TOK.finditer(value)}
            tokens|={(i,i+1) for i,c in enumerate(value) if unicodedata.category(c) in ("Cc","Co","Cf")}
            controls.append([[len(value[:a].encode("utf-16-be")),value[a:z].encode("utf-16-be").hex()] for a,z in sorted(tokens)])
            blocks.append([p+8,len(raw)]);p+=8+len(raw)
        assert data[p:p+4]==gfmc.PG_KAP
        records[native]={"index":idx,"flag":flag,"ref":ref,"PG_offset":base+off,"TX":texts,"TX_offsets_lengths":blocks,"controls":controls}
    assert len(set(x["offsets"]))==len(records)
    return records,sha(x["sec1_ham"]),sha(x["sec2_ham"])

def create():
    m={"game":"RK5P01","format":"GFMC PG/TX native UTF16BE","identity":"same bank + unique GFMC sec2 u32 native message hash; per-locale PG/TX offsets and block boundaries; no guessed TX split alignment","missing_languages":["Dutch"],"files":{}}
    banks=collections.defaultdict(dict)
    for loc in LOC:
        for p in sorted((ROOT/"files/message"/loc).glob("*.bin")):
            data=p.read_bytes();r,s1,s2=parse(data)
            banks[p.name][loc]=r
            m["files"][f"/message/{loc}/{p.name}"]={"sha256":sha(data),"size":len(data),"section1_sha256":s1,"section2_sha256":s2,"PG":len(r),"TX":sum(len(v["TX"]) for v in r.values())}
    assert len(m["files"])==140 and len(banks)==15
    rows=[];counts=collections.Counter()
    for name,locales in sorted(banks.items()):
        base=locales.get("EnglishEU")
        if base:
            assert all(list(r)==list(base) for r in locales.values()),name
        else:
            assert set(locales)=={"Japanese"} and name=="DemoMessage_EventDemo.bin"
        codes=sorted(set().union(*(r.keys() for r in locales.values())))
        patch=(PATCH/name)
        tr=parse(patch.read_bytes())[0] if patch.exists() else None
        if tr is not None: assert base is not None and list(tr)==list(base)
        for code in codes:
            target=tr.get(code) if tr else None
            row={"bank":name,"native_ID":f"{code:08x}","TR":j(target["TX"]) if target is not None else "","TR_state":"existing_patch" if target is not None else "source_only","Dutch_state":"missing_locale"}
            for loc in LOC:
                corpus=locales.get(loc);rec=corpus.get(code) if corpus is not None else None
                if rec is None:
                    row[loc+"_state"]="missing_bank" if corpus is None else "missing_ID"
                else:
                    row[loc]=j(rec["TX"]);row[loc+"_state"]="active" if rec["TX"] else "active_empty_PG"
                    for key in ("index","flag","ref","PG_offset"):row[loc+"_"+key]=rec[key]
                    for key in ("TX_offsets_lengths","controls"):row[loc+"_"+key]=j(rec[key])
                    counts["PG"]+=1;counts["TX"]+=len(rec["TX"])
            rows.append(row)
    fields=["bank","native_ID","TR","TR_state","Dutch_state"]
    for loc in LOC:fields += [loc]+[loc+"_"+k for k in ("state","index","flag","ref","PG_offset","TX_offsets_lengths","controls")]
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    m["counts"]={"native_ID_union":len(rows),"physical_PG":counts["PG"],"physical_TX":counts["TX"]}
    return out.getvalue().encode("utf-8-sig"),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe";paths=list(json.loads(MAN.read_text(encoding="utf-8"))["files"])
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for p in paths for v in ("--files","+/files"+p)]],check=True)
    if a.export or a.check:
        table,manifest=create()
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
            OUT.write_bytes(table);MAN.write_bytes(manifest)
        if a.check:assert OUT.read_bytes()==table and MAN.read_bytes()==manifest
        print("DIL HATA0:",json.loads(manifest)["counts"],"140 source GFMC byte-exact whole-file roundtrips; 10 locale banks")
if __name__=="__main__":main()