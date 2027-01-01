"""RODP01 native Stage MSG source comparison, exact source bytes preserved."""
from pathlib import Path
import argparse,collections,csv,hashlib,io,json,re,subprocess
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/RODP01/kaynak/DATA"
BANK=ROOT/"files/Stage/Msg"
WBFS=Path(r"E:\wbfs\WarioWare - Smooth Moves [RODP01]\RODP01.wbfs")
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv"
LOCS=("us","de","fr","it","es","jp","fe")
TAG=re.compile(r"<[^>]*>")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(v):return json.dumps(v,ensure_ascii=False,separators=(",",":"))

def parse(b):
    assert b.count(b"\r\n")==b.count(b"\n")==b.count(b"\r")
    assert b.rstrip(b"\r\n").endswith(b"<end>")
    try:t=b.decode("utf-8");enc="utf-8"
    except UnicodeError:t=b.decode("cp932");enc="cp932"
    assert t.encode(enc)==b
    tags=[[len(t[:m.start()].encode(enc)),m.group().encode(enc).hex()] for m in TAG.finditer(t)]
    # Escape/control tokens are kept intact even for the native malformed combined tag.
    for off,hexv in tags: assert b[off:off+len(bytes.fromhex(hexv))]==bytes.fromhex(hexv)
    return {"raw_text":t,"raw_hex":b.hex(),"codec_roundtrip":enc,"tokens":j(tags),"tags_count":len(tags),"CRLF":b.count(b"\r\n"),"final_CRLF":b.endswith(b"\r\n"),"native_malformed_brwait":b.count(b"<br<wait"),"display_no_tags":TAG.sub("",t)}

def create():
    m={"game":"RODP01","format":"native MSG CRLF scripts; UTF8/CP932 lossless fallback; no normalization","identity":"actual FST basename topic and locale suffix; source script preserved whole, no paragraph or line borrowing","missing_language":["nl"],"fe":"one distinct source variant Cho_fe; tagless whitespace-stripped display equals Cho_us, full bytes differ; no invented locale name","files":{}}
    banks=collections.defaultdict(dict);encs=collections.Counter();tags=0;malformed=0
    for p in sorted(BANK.glob("*.msg")):
        topic,loc=p.stem.rsplit("_",1);assert loc in LOCS
        b=p.read_bytes();r=parse(b);r["fst"]=f"/Stage/Msg/{p.name}"
        banks[topic][loc]=r
        m["files"][r["fst"]]={"sha256":sha(b),"bytes":len(b),"codec_roundtrip":r["codec_roundtrip"],"CRLF":r["CRLF"],"final_CRLF":r["final_CRLF"],"native_malformed_brwait":r["native_malformed_brwait"]}
        encs[r["codec_roundtrip"]]+=1;tags+=r["tags_count"];malformed+=r["native_malformed_brwait"]
    assert len(banks)==26 and len(m["files"])==150 and malformed==1
    assert re.sub(r"\s+","",banks["Cho"]["fe"]["display_no_tags"])==re.sub(r"\s+","",banks["Cho"]["us"]["display_no_tags"])
    assert banks["Cho"]["fe"]["raw_hex"]!=banks["Cho"]["us"]["raw_hex"]
    rows=[]
    for r in csv.DictReader((G/"ceviri/msg_tr.csv").open(encoding="utf-8-sig",newline="")):
        topic,base=Path(r["FILE"]).stem.rsplit("_",1)
        assert re.sub(r"\s+","",banks[topic][base]["display_no_tags"])==re.sub(r"\s+","",r["EN"])
        row={"topic":topic,"canonical_source":r["FILE"],"canonical_source_locale":base,"EN":r["EN"],"TR":r["TR"],"nl_state":"missing_locale"}
        for loc in LOCS:
            src=banks[topic].get(loc)
            if src is None:row[loc+"_state"]="missing_topic_locale"
            else:
                row[loc]=src["raw_text"];row[loc+"_state"]="source_variant_alias" if loc=="fe" else "active"
                for k in ("fst","raw_hex","codec_roundtrip","tokens","tags_count","CRLF","final_CRLF","native_malformed_brwait","display_no_tags"):
                    row[loc+"_"+k]=src[k]
        rows.append(row)
    assert len(rows)==26 and {r["topic"] for r in rows}==set(banks)
    fields=["topic","canonical_source","canonical_source_locale","EN","TR","nl_state"]
    for loc in LOCS:fields += [loc]+[loc+"_"+k for k in ("state","fst","raw_hex","codec_roundtrip","tokens","tags_count","CRLF","final_CRLF","native_malformed_brwait","display_no_tags")]
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    m["counts"]={"topics":len(rows),"physical_native_scripts":len(m["files"]),"tokens":tags,"codec_roundtrip":dict(encs),"malformed_source_tags":malformed}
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
        print("DIL HATA0",json.loads(manifest)["counts"],"native scripts byte-exact")
if __name__=="__main__":main()