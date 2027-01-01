"""R9IP01 source-only native BMG/BLO locale export and validation."""
from pathlib import Path
import argparse,collections,csv,hashlib,io,json,re,struct,subprocess,sys
from gameplay_inventory import records, LANG, ESC, archive, S
from dogrula import S as BMGROOT
G=Path(__file__).resolve().parents[1]
ROOT=S.parents[3]
WBFS=Path(r"E:\wbfs\PIKMIN1 for Wii [R9IP01]\R9IP01.wbfs")
LOCS={"EN":"EngEU","FR":"FreEU","DE":"GerEU","IT":"ItaEU","ES":"SpaEU"}
BLOLANG=dict(zip(LOCS,LANG))
MAN=G/"ceviri/dil_kaynaklari.json"
BMG_TABLE=G/"ceviri/dil_karsilastirma.csv"
BLO_TABLE=G/"ceviri/dil_karsilastirma_blo.csv"

def sha(b):return hashlib.sha256(b).hexdigest()
def u32(b,p):return struct.unpack_from(">I",b,p)[0]
def read_bmg(b):
    assert b[:8]==b"MESGbmg1" and u32(b,8)==len(b) and b[16]==2
    section={};p=32
    for _ in range(u32(b,12)):
        size=u32(b,p+4);assert size>=8 and size%32==0 and p+size<=len(b)
        tag=b[p:p+4];assert tag not in section
        section[tag]=(p,b[p:p+size]);p+=size
    assert p==len(b) and set(section)=={b"INF1",b"DAT1",b"MID1"}
    _,inf=section[b"INF1"];absolute,dat=section[b"DAT1"];_,mid=section[b"MID1"]
    n,w=struct.unpack_from(">HH",inf,8);assert n==137==struct.unpack_from(">H",mid,8)[0]
    ids=list(struct.unpack_from(">137I",mid,16));assert len(set(ids))==n
    out=[]
    for i in range(n):
        off=u32(inf,16+i*w);p=8+off;start=p;parts=[];commands=[];raw=bytearray()
        while p+2<=len(dat):
            unit=dat[p:p+2]
            if unit==bytes(2): break
            if unit==b"\0\x1a":
                length=dat[p+2];assert length>=4 and p+length<=len(dat)
                esc=dat[p:p+length];parts.append(f"[[{len(commands)}]]")
                commands.append([p-start,esc.hex()]);raw+=esc;p+=length
            else:
                text=unit.decode("utf-16-be");parts.append(text);raw+=text.encode("utf-16-be");p+=2
        else:raise ValueError("unterminated BMG")
        raw+=bytes(2);assert raw==dat[start:p+2]
        out.append((ids[i],"".join(parts),absolute+start,len(raw),json.dumps(commands,separators=(",",":")),inf[20+i*w:16+(i+1)*w].hex()))
    return out,sha(mid)

def safe_blo_text(raw):
    # Type 2 P2DFont uses 0x81..0x9F as double-byte lead and >=0xA0 as a single byte.
    # Latin1 fallback preserves unsupported pairs as visible byte escapes; raw_hex remains authoritative.
    out=[];i=0
    while i<len(raw):
        a=raw[i]
        if 0x81<=a<=0x9f and i+1<len(raw):
            pair=raw[i:i+2]
            try:out.append(pair.decode("cp932"))
            except UnicodeError:out.append(f"<{pair.hex()}>")
            i+=2
        else:
            out.append(chr(a));i+=1
    return "".join(out)

def block_rows(b):
    out=[]
    for ordinal,(p,font,raw) in enumerate(records(b)):
        q=p-36-len(font);assert b[q:q+2]==b"\x00\x13"
        assert b[p:p+2]==len(raw).to_bytes(2,"big") and b[p+2:p+2+len(raw)]==raw
        control=[[m.start(),m.group().encode("latin1").hex()] for m in ESC.finditer(raw.decode("latin1"))]
        x,y,w,h=struct.unpack_from(">hhHH",b,q+8)
        out.append({"ordinal":ordinal,"pane_id_hex":b[q+4:q+8].hex(),"pane_offset":q,"length_offset":p,"font":font,"geometry":f"{x},{y},{w},{h}","byte_length":len(raw),"source_hex":raw.hex(),"source_text":safe_blo_text(raw),"controls_hex":json.dumps(control,separators=(",",":"))})
    return out

def table(fields,rows):
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")

def create():
    man={"game":"R9IP01","missing":["NL","JP"],"files":{},"bmg_identity":"native MID1 unique message ID vector equal across five locale banks","blo_identity":"same loose basename + unique four-byte pane ID in both source and reference; duplicates remain uncertain; archive aliases byte-identical"}
    def add(p,b):
        rel="/"+p.relative_to(ROOT/"files").as_posix()
        man["files"][rel]={"sha256":sha(b),"size":len(b)}
        return rel
    canon=list(csv.DictReader((G/"ceviri/msbt/R9IP01.csv").open(encoding="utf-8-sig",newline="")))
    bank={}
    for lang,loc in LOCS.items():
        p=BMGROOT/loc/"message/pik12message.bmg";b=p.read_bytes();add(p,b)
        bank[lang]=read_bmg(b)
    assert len({v[1] for v in bank.values()})==1
    rows=[]
    for i,r in enumerate(canon):
        assert r["anahtar"]==f"pik12message_{i}" and r["EN"]==bank["EN"][0][i][1]
        row={"native_index":i,"MID1":f"{bank['EN'][0][i][0]:08x}","canonical_key":r["anahtar"],"TR":r["TR"],"JP_state":"missing_locale","NL_state":"missing_locale"}
        for lang,(arr,_) in bank.items():
            mid,value,off,length,ctrl,meta=arr[i]
            assert mid==bank["EN"][0][i][0]
            row.update({lang:value,lang+"_state":"active" if value else "active_empty",lang+"_offset":off,lang+"_length":length,lang+"_controls":ctrl,lang+"_INF1meta":meta})
        rows.append(row)
    bmg=table(list(rows[0]),rows)
    # Source native gameplay corpus overwhelmingly differs by locale; never infer a duplicate pane by its ordinal.
    data={}
    for lang,loc in BLOLANG.items():
        a=archive(loc);folder=S/"screen"/f"{loc}_blo"
        for ext in ("arc","dir"):
            p=S/f"archives/blo__{loc}.{ext}";add(p,p.read_bytes())
        files={}
        for p in sorted(folder.iterdir()):
            if not p.is_file():continue
            b=p.read_bytes();rel=add(p,b);rawrows=block_rows(b)
            path=f"{loc}_blo/{p.name}"
            arc=a.get(path)
            if arc:assert b==arc[1]
            files[p.name]=(rel,rawrows,arc[0] if arc else None)
        assert all(Path(name).name in files for name in a)
        data[lang]=files
    canonical={r["source_hex"]:(r["id"],r["TR"]) for r in csv.DictReader((G/"ceviri/gameplay_blo.csv").open(encoding="utf-8-sig",newline=""))}
    output=[];physical=0;states=collections.Counter()
    for lang,files in data.items():
        for name,(path,rs,arcbase) in files.items():
            english=data["EN"].get(name)
            ec=collections.Counter(r["pane_id_hex"] for r in english[1]) if english else {}
            lc=collections.Counter(r["pane_id_hex"] for r in rs)
            byid={r["pane_id_hex"]:r for r in english[1]} if english else {}
            for r in rs:
                k=r["pane_id_hex"]
                if lang=="EN":
                    state="source_EN";en=r
                elif not english:
                    state="missing_EN_file";en=None
                elif not ec.get(k):
                    state="missing_EN_pane";en=None
                elif ec[k]==lc[k]==1:
                    state="unique_native_pane";en=byid[k]
                else:
                    state="uncertain_duplicate_pane";en=None
                states[state]+=1
                row={"language":lang,"fst":path,"basename":name,**r,"archive_fst":f"/pikmin1/EU/dataDir/archives/blo__{BLOLANG[lang]}.arc" if arcbase is not None else "","archive_length_offset":arcbase+r["length_offset"] if arcbase is not None else "","match_state":state,"EN_source_hex":en["source_hex"] if en else "","EN_source_text":en["source_text"] if en else "","EN_length_offset":en["length_offset"] if en else "","canonical_id":"","TR":""}
                if en and en["source_hex"] in canonical:row["canonical_id"],row["TR"]=canonical[en["source_hex"]]
                output.append(row);physical+=1+(arcbase is not None)
    assert physical==23224
    from gameplay_ascii_dogrula import real_fst
    assert set(man["files"])<=real_fst()
    man["blo_counts"]={"physical":physical,"loose":len(output),"archive_aliases":physical-len(output),"matches":dict(states)}
    return bmg,table(list(output[0]),output),(json.dumps(man,ensure_ascii=False,indent=2)+"\n").encode("utf-8")

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe"
        paths=list(json.loads(MAN.read_text(encoding="utf-8"))["files"])
        # Chunk exact selections to stay within Windows command length.
        for i in range(0,len(paths),100):
            subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for p in paths[i:i+100] for v in ("--files","+/files"+p)]],check=True)
    if a.export or a.check:
        bmg,blo,man=create()
        files=((BMG_TABLE,bmg),(BLO_TABLE,blo),(MAN,man))
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==man,"source SHA mismatch"
            for p,b in files:p.write_bytes(b)
        if a.check:
            for p,b in files:assert p.read_bytes()==b
        print("DIL HATA0 | 137 native MID1 x5; BLO",json.loads(man)["blo_counts"])
if __name__=="__main__":main()