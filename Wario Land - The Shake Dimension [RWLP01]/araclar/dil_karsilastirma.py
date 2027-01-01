"""RWLP01 source-only BMG/GFAC locale comparison; conservative native ordinal correspondence."""
import argparse,collections,csv,hashlib,io,json,re,struct,subprocess
from pathlib import Path
from dogrula import gfac,bmg,be
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/RWLP01/locale_audit"
BANK=ROOT/"files/env/Message"
WBFS=Path(r"E:\wbfs\Wario Land - The Shake Dimension [RWLP01]\RWLP01.wbfs")
LOCS=("English_EUR","English_USA","French_EUR","French_USA","German_EUR","Italiano_EUR","Japanese","Korean","Spanish_EUR","Spanish_USA")
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";CORP=G/"ceviri/dil_karsilastirma_native.csv"
TOKEN=re.compile(r"<[^<>]+>|\[\[\d+\]\]|[\x00-\x1f\x7f]")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def csv_bytes(fields,rows):
    f=io.StringIO(newline="");w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return f.getvalue().encode("utf-8-sig")

def parse(data):
    values,escapes,meta=bmg(data)
    n,w=struct.unpack_from(">HH",data,40)
    assert n==len(values) and w==8
    dat=32+be(data,36);base=dat+8;out=bytearray(data[:base+2]);records=[]
    for i,(value,commands) in enumerate(zip(values,escapes)):
        p=base+be(data,48+i*w);assert p==len(out)
        q=0;raw=bytearray();controls=[]
        for m in re.finditer(r"\[\[(\d+)\]\]",value):
            raw+=value[q:m.start()].encode("utf-16-be");cmd=commands[int(m.group(1))]
            controls.append([len(raw),cmd.hex()]);raw+=cmd;q=m.end()
        raw+=value[q:].encode("utf-16-be")+bytes(2)
        assert data[p:p+len(raw)]==raw
        out+=raw
        # Exact raw text is authoritative; source textual controls are separately searchable.
        records.append({"native_index":i,"INF1_metadata":data[52+i*w:56+i*w].hex(),"offset":p,"length":len(raw),"source_text":value,"raw_utf16be_hex":raw.hex(),"escape_controls":j(controls),"textual_controls":j(TOKEN.findall(value)),"state":"active" if value else "active_empty"})
    out+=data[len(out):];assert bytes(out)==data
    return records

def create():
    m={"game":"RWLP01","format":"GFAC/GFCP BPE + BMG UTF16BE","missing_locales":["Dutch"],"identity":"bank kind + same count + full per-index INF1 metadata vector; BMG has no MID1, ordinal-only matching not asserted if vector differs","files":{}}
    banks={}
    for loc in LOCS:
        p=BANK/loc/"__PACK__.gfa";data=p.read_bytes();_,items=gfac(data)
        bank={}
        manifest=[]
        for name,h,nameoff,payload in items:
            kind=name.rsplit("_",1)[1].removesuffix(".bmg")
            rec=parse(payload);assert kind not in bank
            bank[kind]=rec
            manifest.append({"member":name,"name_hash":f"{h:08x}","archive_nameoff":nameoff,"SHA256":sha(payload),"bytes":len(payload),"records":len(rec)})
        assert set(bank)=={"area","demo","error","game","stage","treasure"}
        banks[loc]=bank
        m["files"][f"/env/Message/{loc}/__PACK__.gfa"]={"sha256":sha(data),"bytes":len(data),"members":manifest}
    base=banks["English_EUR"]
    proven={(loc,kind) for loc in LOCS for kind in base if [r["INF1_metadata"] for r in banks[loc][kind]]==[r["INF1_metadata"] for r in base[kind]]}
    canon=list(csv.DictReader((G/"ceviri/msbt/RWLP01.csv").open(encoding="utf-8-sig",newline="")))
    assert len(canon)==577
    rows=[]
    for r in canon:
        kind,i=r["anahtar"].rsplit("_",1);i=int(i);en=base[kind][i]
        assert en["source_text"]==r["EN"]
        row={"bank":kind,"native_index":i,"canonical_key":r["anahtar"],"EN":r["EN"],"TR":r["TR"],"Dutch_state":"missing_locale"}
        for loc in LOCS:
            x=banks[loc][kind]
            if (loc,kind) not in proven:
                row[loc+"_state"]="unmatched_count" if len(x)!=len(base[kind]) else "uncertain_INF1_metadata"
                continue
            a=x[i];row[loc]=a["source_text"];row[loc+"_state"]=a["state"]
            for field in ("offset","length","INF1_metadata","escape_controls"):
                row[loc+"_"+field]=a[field]
        rows.append(row)
    fields=["bank","native_index","canonical_key","EN","TR","Dutch_state"]
    for loc in LOCS:fields += [loc]+[loc+"_"+field for field in ("state","offset","length","INF1_metadata","escape_controls")]
    corpus=[]
    for loc,bank in banks.items():
        for kind,rr in bank.items():
            for r in rr:corpus.append({"locale":loc,"bank":kind,"match_state":"native_ordinal_INF1_vector" if (loc,kind) in proven else ("unmatched_count" if len(rr)!=len(base[kind]) else "uncertain_INF1_metadata"),**r})
    m["counts"]={"canonical_rows":len(rows),"physical_source_rows":len(corpus),"verified_ordinal_rows":sum(x["match_state"]=="native_ordinal_INF1_vector" for x in corpus),"source_only_unmatched_or_uncertain":sum(x["match_state"]!="native_ordinal_INF1_vector" for x in corpus),"nonempty":sum(x["state"]=="active" for x in corpus)}
    return csv_bytes(fields,rows),csv_bytes(list(corpus[0]),corpus),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe";paths=list(json.loads(MAN.read_text(encoding="utf-8"))["files"])
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for p in paths for v in ("--files","+/files"+p)]],check=True)
    if a.export or a.check:
        table,corp,manifest=create();files=((OUT,table),(CORP,corp),(MAN,manifest))
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
            for p,b in files:p.write_bytes(b)
        if a.check:
            for p,b in files:assert p.read_bytes()==b
        print("DIL HATA0",json.loads(manifest)["counts"],"10 GFAC, 60 native BMG source banks")
if __name__=="__main__":main()