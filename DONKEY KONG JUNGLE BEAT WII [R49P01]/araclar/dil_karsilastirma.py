"""R49P01 native BCSV/BMG source locale comparison; no existing output writes."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess
from dogrula import rarc,bmg,u32
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/R49P01/kaynak/DATA"
WBFS=Path(r"E:\wbfs\DONKEY KONG JUNGLE BEAT WII [R49P01]\R49P01.wbfs")
LOC={"EN":"EuEnglish","FR":"EuFrench","DE":"EuGerman","IT":"EuItalian","ES":"EuSpanish","NL":"EuDutch"}
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv"
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def ids(data):
    n,fields,start,stride=struct.unpack_from(">4I",data)
    assert (n,fields,start,stride)==(269,2,40,8)
    assert [struct.unpack_from(">IIHBB",data,16+i*12) for i in range(fields)]==[(0x219d4362,0xffffffff,4,0,6),(0x043838b2,0xffffffff,0,0,0)]
    pool=start+n*stride;out=[]
    for i in range(n):
        index,off=struct.unpack_from(">II",data,start+i*stride)
        assert index==i and pool+off<len(data)
        p=pool+off;q=data.index(0,p);key=data[p:q].decode("ascii");assert key.encode("ascii")+bytes(1)==data[p:q+1]
        out.append((index,key,off))
    assert len({r[1] for r in out})==269
    return out

def native(b):
    meta,rows=bmg(b)
    dat=32+u32(b,36);base=dat+8;result=[];out=bytearray(b[:base+2])
    for i,(s,esc) in enumerate(rows):
        offset=base+u32(b,48+i*4);assert offset==len(out)
        raw=bytearray();commands=[];q=0
        for m in re.finditer(r"\[\[(\d+)\]\]",s):
            raw+=s[q:m.start()].encode("utf-16-be")
            e=esc[int(m.group(1))];commands.append([len(raw),e.hex()]);raw+=e;q=m.end()
        raw+=s[q:].encode("utf-16-be")+bytes(2)
        assert b[offset:offset+len(raw)]==raw
        out+=raw
        result.append((s,offset,len(raw),j(commands),";".join(e.hex() for e in esc)))
    out+=b[len(out):];assert bytes(out)==b
    return result,sha(meta)

def create():
    sources={};manifest={"game":"R49P01","format":"Yaz0 RARC / native BCSV messageid.tbl + UTF16BE BMG","identity":"same full byte-exact BCSV messageid.tbl and struct.tbl; native numeric index and unique ASCII key","missing":["JP"],"files":{}}
    for lang,loc in LOC.items():
        p=ROOT/f"files/{loc}/MessageData/Message.arc";raw=p.read_bytes();md,files=rarc(raw)
        assert set(files)=={"messageid.tbl","struct.tbl","message.bmg"}
        key=ids(files["messageid.tbl"]);values,meta=native(files["message.bmg"])
        sources[lang]=(key,values,files)
        manifest["files"][f"/{loc}/MessageData/Message.arc"]={"sha256":sha(raw),"bytes":len(raw),"RARC_header_SHA256":sha(md),"members":{k:{"sha256":sha(v),"bytes":len(v)} for k,v in files.items()},"BMG_metadata_SHA256":meta}
    base=sources["EN"]
    assert all(s[0]==base[0] and s[2]["messageid.tbl"]==base[2]["messageid.tbl"] and s[2]["struct.tbl"]==base[2]["struct.tbl"] for s in sources.values())
    assert sources["NL"][2]["message.bmg"]==base[2]["message.bmg"]
    canon=sorted(csv.DictReader((G/"ceviri/message_tr.csv").open(encoding="utf-8-sig",newline="")),key=lambda r:int(r["ID"]))
    assert len(canon)==269
    rows=[]
    for i,r in enumerate(canon):
        idx,key,keyoff=base[0][i];en=base[1][i]
        assert int(r["ID"])==idx==i and r["EN"]==en[0] and r["ESCS"]==en[4]
        row={"native_index":idx,"native_key":key,"native_key_pool_offset":keyoff,"EN":r["EN"],"TR":r["TR"],"JP_state":"missing_locale"}
        for lang,(_,vs,_) in sources.items():
            v,off,length,esc,raw=vs[i]
            row.update({lang:v,lang+"_state":"active" if v else "active_empty",lang+"_offset":off,lang+"_length":length,lang+"_escapes_utf16be":esc})
        rows.append(row)
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    manifest["counts"]={"native_keys":269,"physical":269*6,"nonempty":sum(bool(r[0]) for s in sources.values() for r in s[1]),"NL_alias":"EN byte-identical source BMG"}
    return out.getvalue().encode("utf-8-sig"),(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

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
        print("DIL HATA0",json.loads(manifest)["counts"],"6 native source BMG whole-file exact")
if __name__=="__main__":main()