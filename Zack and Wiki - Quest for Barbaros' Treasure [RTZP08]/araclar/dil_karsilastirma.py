"""RTZP08 TRES source language table, native MessageId.H identity and source encodings."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/RTZP08/kaynak/DATA"
BANK=ROOT/"files/Message"
WBFS=Path(r"E:\wbfs\Zack and Wiki - Quest for Barbaros' Treasure [RTZP08]\RTZP08.wbfs")
LOCS=("ENG","BRI","FRN","GER","ITA","SPA","JPN")
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv"
TOKEN=re.compile(r"<[^<>]+>|\\n|[\x00-\x1f\x7f]")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def parse(data,codec):
    assert data[:4]==b"TRES" and len(data)%16==0
    base=struct.unpack_from(">I",data,8)[0]+16
    n=(base-32)//16;assert n==4617 and struct.unpack_from(">I",data,4)[0]==n+1 and base==32+n*16
    offsets=[struct.unpack_from(">I",data,32+16*i)[0] for i in range(n)]
    assert offsets==sorted(set(offsets)) and offsets[0]>=16
    prefix=data[base:base+offsets[0]]
    out=bytearray(data[:base])+prefix;records=[]
    for i,off in enumerate(offsets):
        a=base+off;q=data.index(0,a);r=data[a:q];last=base+offsets[i+1] if i+1<n else len(data)
        assert len(out)==a and last==(q+1+15)&~15 and not any(data[q+1:last])
        value=r.decode(codec);assert value.encode(codec)==r
        raw=r+bytes(1);out+=value.encode(codec)+bytes(1)+bytes(last-q-1)
        controls=[]
        for m in TOKEN.finditer(value):
            off2=len(value[:m.start()].encode(codec));encoded=m.group().encode(codec)
            assert r[off2:off2+len(encoded)]==encoded;controls.append([off2,encoded.hex()])
        records.append((value,off,a,len(raw),last-q-1,data[36+16*i:48+16*i].hex(),j(controls),r))
    assert bytes(out)==data
    return records,prefix,data[:32]

def create():
    m={"game":"RTZP08","format":"native TRES, UTF8 PAL/US, CP932 Japanese","identity":"same TRES header/metadata vector and source MessageId.H enum at ordinal +1; all Japanese raw text equals enum comment bytes; MSGID_DUMMY is source prefix outside ordinal table","missing":["NL","KO"],"files":{}}
    hdr=(BANK/"MessageId.H").read_bytes()
    comments=re.findall(rb"(?m)^\s*(MSGID_[A-Za-z0-9_]+)\s*,\s*//([^\r\n]*)",hdr)
    assert len(comments)==4618 and comments[0][0]==b"MSGID_DUMMY" and len(set(k for k,_ in comments))==4618
    m["files"]["/Message/MessageId.H"]={"sha256":sha(hdr),"bytes":len(hdr),"enum_ID_count":len(comments)}
    sources={}
    for loc in LOCS:
        p=BANK/f"msg{loc}.dat";data=p.read_bytes();codec="cp932" if loc=="JPN" else "utf-8";r,prefix,header=parse(data,codec)
        sources[loc]=(r,header)
        m["files"][f"/Message/{p.name}"]={"sha256":sha(data),"size":len(data),"codec":codec,"records":len(r),"prefix_hex":prefix.hex(),"header_hex":header.hex(),"nonempty":sum(bool(x[0]) for x in r)}
        if loc=="JPN":
            assert all(v.strip()==z[-1].strip() for (_,v),z in zip(comments[1:],r))
            assert comments[0][1].strip()==prefix.split(bytes(1),1)[0].strip()
    base=sources["ENG"]
    assert all(x[1]==base[1] and [r[5] for r in x[0]]==[r[5] for r in base[0]] for x in sources.values())
    canon=list(csv.DictReader((G/"ceviri/msbt/RTZP08.csv").open(encoding="utf-8-sig",newline="")))
    assert len(canon)==4617
    rows=[]
    for i,r in enumerate(canon):
        assert r["anahtar"]==f"msg_{i}" and r["EN"]==base[0][i][0]
        row={"native_index":i,"native_enum_value":i+1,"native_key":comments[i+1][0].decode("ascii"),"TRES_metadata_hex":base[0][i][5],"canonical_key":r["anahtar"],"EN":r["EN"],"TR":r["TR"],"NL_state":"missing_locale","KO_state":"missing_locale"}
        for loc,(src,_) in sources.items():
            value,rel,abs_off,length,pad,meta,ctrl,raw=src[i]
            row.update({loc:value,loc+"_state":"active" if value else "active_empty",loc+"_relative_offset":rel,loc+"_offset":abs_off,loc+"_length":length,loc+"_padding":pad,loc+"_controls":ctrl})
        rows.append(row)
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
    m["counts"]={"native_IDs":len(rows),"physical_source_records":len(rows)*len(sources),"source_nonempty":sum(v.get("nonempty",0) for v in m["files"].values()),"dummy_source_prefixes":len(sources)}
    # The on-disc OLE workbook is a development artifact, not a native runtime bank;
    # don't invent a second translation or copy it to the repository.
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
        print("DIL HATA0",json.loads(manifest)["counts"],"7 TRES byte-exact; 4617 MessageId.H JP comment exact")
if __name__=="__main__":main()