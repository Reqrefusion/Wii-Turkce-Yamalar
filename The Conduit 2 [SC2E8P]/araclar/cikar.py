"""Read local Conduit 2 BGIB compressed script data and exact pointer relocation table."""
from pathlib import Path
import struct,re,csv,hashlib,json,collections
GAME=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/"AppData/Local/Temp/opencode/wii/SC2E8P/allgcs/DATA/files"
PROBE=SOURCE.parents[2]/"probe/DATA/files"

def decomp(b,pos,n):
    out=bytearray()
    while len(out)<n:
        x=b[pos];pos+=1
        if x<0x40:
            size=x+1
            out+=b[pos:pos+size];pos+=size
        elif x<0x80:
            size=(x&0x3f)+2;out+=bytes([b[pos]])*size;pos+=1
        else:
            y=b[pos];pos+=1;v=(x<<8)|y;dist=0x1000-(v>>4)+1;size=(v&15)+2
            if dist>len(out):raise ValueError(f"invalid BGIB back-reference {pos:x}")
            if dist>=size:out+=out[-dist:][:size]
            else:
                run=out[-dist:];out+=(run*((size+dist-1)//dist))[:size]
    if len(out)!=n:raise ValueError(f"BGIB decompressed length {len(out)} != {n}")
    return bytes(out),pos

def read(path):
    with path.open("rb") as f:
        hdr=f.read(0x200)
        assert hdr[:4]==b"BGIB" and len(hdr)==0x200
        n,rn,c,rc=struct.unpack_from(">4I",hdr,0x84)
        a=f.read(c);r=f.read(rc)
    raw,z=decomp(a,0,n);rel,e=decomp(r,0,rn)
    if z!=c or e!=rc or rn%4:raise ValueError(f"{path.name}: compressed boundaries")
    return hdr,raw,rel

KEY=re.compile(r"[A-Za-z0-9_.:/ -]{2,120}-[0-9]+")
def string(raw,v):
    if v>=len(raw):return None
    end=raw.find(b"\0",v,min(v+50000,len(raw)))
    if end<0:return None
    try:s=raw[v:end].decode("utf8")
    except UnicodeDecodeError:return None
    return s if not any(ord(x)<32 and x not in "\r\n\t" for x in s) else None

def localization(raw,rel):
    registry=set(x[0] for x in struct.iter_unpack(">I",rel))
    rows=[];skipped=[]
    for p in sorted(registry):
        if p+4>len(raw):continue
        v=struct.unpack_from(">I",raw,p)[0];k=string(raw,v)
        if not k or not KEY.fullmatch(k) or k.count("-")<2:continue
        if all(p+8*j in registry for j in range(6)) and p+44<=len(raw):
            vals=[struct.unpack_from(">I",raw,p+8*j)[0] for j in range(6)]
            ss=[string(raw,v) for v in vals]
            if all(v is not None for v in ss):
                rows.append((p,tuple(vals),tuple(ss)));continue
        vals=[struct.unpack_from(">I",raw,p+8*j)[0] if p+8*j+4<=len(raw) else -1 for j in range(6)]
        skipped.append((p,k,vals))
    return rows,skipped

FIELDS=["KEY","EN","FR","DE","ES","IT","TR"]
def collect(root):
    rows={};refs={};skipped=[]
    for f in sorted(root.glob("*.gcs")):
        hdr,raw,rel=read(f);rs,skip=localization(raw,rel)
        for p,offsets,ss in rs:
            if ss[0] in rows and rows[ss[0]]!=ss:
                raise ValueError((f.name,ss[0],"conflicting language records"))
            rows[ss[0]]=ss
        if rs:refs[f.name]={"count":len(rs),"raw_sha":hashlib.sha256(raw).hexdigest(),"rel_sha":hashlib.sha256(rel).hexdigest()}
        skipped.extend((f.name,p,k,v) for p,k,v in skip)
    return sorted(rows.values(),key=lambda x:x[0].casefold()),refs,skipped
def write_csv(rows,folder="parcalar"):
    dest=GAME/"ceviri"/folder;dest.mkdir(parents=True,exist_ok=True)
    p=dest/"ana.csv"
    with p.open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f);w.writerow(FIELDS);w.writerows([*r,""] for r in rows)
    print(p.name,len(rows),hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,default=SOURCE);ap.add_argument("--write",action="store_true");a=ap.parse_args()
    rows,refs,skips=collect(a.source);print("unique",len(rows),"refs",sum(v["count"] for v in refs.values()),"archives",len(refs),"null/unused",len(skips))
    if a.write:
        write_csv(rows);(GAME/"ceviri/source_refs.json").write_text(json.dumps(refs,indent=2),encoding="utf8")

