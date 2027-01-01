"""RFPP01 Wii Fit Plus source-only BMG language comparison (not Pikmin 2)."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess
from dogrula import text_archive,bmg,encode,fst,TEMP,u32
G=Path(__file__).resolve().parents[1]
WBFS=Path(r"E:\wbfs\WiiFitPlus(EU -P) [RFPP01]\RFPP01.wbfs")
LOCAL={"EN":"EN","FR":"FR","DE":"GE","IT":"IT","ES":"SP"}
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv"
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def source(local):
    root=TEMP/("kaynak/DATA" if local=="EN" else "redaksiyon-source/DATA")
    return root/f"files/{local}/Message/message.carc"

def parse(data):
    meta,tail,rows=bmg(data)
    assert tail[:4]==b"MID1" and struct.unpack_from(">H",tail,8)[0]==6089
    ids=struct.unpack_from(">6089I",tail,16);assert len(set(ids))==len(rows)==6089
    dat=32+u32(data,36);base=dat+8;end=dat+u32(data,dat+4);pool=data[base:end]
    out=[];uniq={}
    for i,(off,s,esc,raw) in enumerate(rows):
        assert encode(s,esc)==raw and raw==pool[off:off+len(raw)]
        assert off not in uniq or uniq[off]==raw
        uniq[off]=raw
        controls=[];q=0;buf=bytearray()
        for m in re.finditer(r"\[\[(\d+)\]\]",s):
            buf+=s[q:m.start()].encode("utf-16-be");e=esc[int(m.group(1))]
            controls.append([len(buf),e.hex()]);buf+=e;q=m.end()
        buf+=s[q:].encode("utf-16-be")+bytes(2);assert buf==raw
        out.append((s,off,base+off,len(raw),data[52+12*i:60+12*i].hex(),j(controls),off==0))
    cursor=0;rebuild=bytearray()
    for off,v in sorted(uniq.items()):
        assert off==cursor;rebuild+=v;cursor+=len(v)
    padding=pool[cursor:];assert len(padding)<32 and not any(padding)
    rebuild+=padding
    assert data[:base]+rebuild+tail==data
    return ids,out,sha(meta),sha(tail),len(padding)

def create():
    m={"game":"RFPP01","title":"Wii Fit Plus (PAL)","format":"Yaz0 U8 health_message.bmg / UTF16BE INF1 MID1 DAT1","identity":"byte-identical native MID1 section and unique u32 MID1 IDs at identical physical index; controls and INF1 attributes remain locale-specific","missing":["NL","JP"],"files":{}}
    corpus={}
    fs=fst((TEMP/"redaksiyon-source/DATA/sys/fst.bin").read_bytes())
    for lang,local in LOCAL.items():
        p=source(local);raw=p.read_bytes();u,b=text_archive(raw);ids,rows,meta,mid,pad=parse(b)
        fstpath=f"/{local}/Message/message.carc";assert fstpath in fs
        corpus[lang]=(ids,rows,mid)
        m["files"][fstpath]={"sha256":sha(raw),"bytes":len(raw),"U8_header_SHA256":sha(u),"BMG_SHA256":sha(b),"BMG_bytes":len(b),"INF1_normalized_SHA256":meta,"MID1_SHA256":mid,"DAT1_zero_padding":pad,"records":len(rows),"nonempty":sum(bool(r[0]) for r in rows),"zero_offset_aliases":sum(r[6] for r in rows)}
    base=corpus["EN"]
    assert all(v[0]==base[0] and v[2]==base[2] for v in corpus.values())
    canon=list(csv.DictReader((G/"ceviri/msbt/RFPP01.csv").open(encoding="utf-8-sig",newline="")))
    assert len(canon)==6089
    rows=[]
    for i,r in enumerate(canon):
        assert r["anahtar"]==f"health_{i}" and r["EN"]==base[1][i][0]
        row={"native_index":i,"native_MID1":f"{base[0][i]:08x}","canonical_key":r["anahtar"],"EN":r["EN"],"TR":r["TR"],"NL_state":"missing_locale","JP_state":"missing_locale"}
        for lang,(_,vs,_) in corpus.items():
            v,rel,off,length,meta,ctrl,zero=vs[i]
            row.update({lang:v,lang+"_state":"active" if v else "active_empty",lang+"_DAT_relative_offset":rel,lang+"_offset":off,lang+"_length":length,lang+"_INF1_attributes_hex":meta,lang+"_controls_utf16be":ctrl,lang+"_zero_offset_alias":zero})
        rows.append(row)
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    m["counts"]={"native_IDs":len(rows),"physical":len(rows)*len(corpus),"nonempty":sum(v["nonempty"] for v in m["files"].values()),"zero_offset_aliases":sum(v["zero_offset_aliases"] for v in m["files"].values())}
    return out.getvalue().encode("utf-8-sig"),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe";paths=list(json.loads(MAN.read_text(encoding="utf-8"))["files"])
        for root,p in ((TEMP/"kaynak/DATA",[x for x in paths if x.startswith("/EN/")]),(TEMP/"redaksiyon-source/DATA",[x for x in paths if not x.startswith("/EN/")])):
            subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(root),"--overwrite","--psel","DATA",*[v for x in p for v in ("--files","+/files"+x)]],check=True)
    if a.export or a.check:
        table,manifest=create()
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
            OUT.write_bytes(table);MAN.write_bytes(manifest)
        if a.check:assert OUT.read_bytes()==table and MAN.read_bytes()==manifest
        print("DIL HATA0",json.loads(manifest)["counts"],"5 native source BMG whole-file exact")
if __name__=="__main__":main()