"""SJZP41 native DBLE source locale comparison; separate key banks, no audio/media."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct,subprocess
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/SJZP41/kaynak/DATA"
BANK=ROOT/"files/message"
WBFS=Path(r"E:\wbfs\Just Dance Kids [SJZP41]\SJZP41.wbfs")
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";PHYS=G/"ceviri/dil_karsilastirma_fiziksel.csv"
SINGLE={"EN":"eng","NL":"dut","FR":"fre","DE":"ger","IT":"ita","ES":"spa"}
MULTI={"message_eu_wii.bin":("EU_EN","EU_ES","EU_FR","EU_DE","EU_IT"),"message_us_wii.bin":("US_EN","US_ES","US_FR")}
TOKEN=re.compile(r"\[[^\]]+\]|\{[^{}]+\}|%[0-9.]*[a-zA-Z]|[\x00-\x1f\x7f]")
MEDIA=re.compile(r"LYRIC|KARAOKE|CHOREO",re.I)
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def csv_bytes(fields,rows):
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")
def parse(b):
    assert b[:4]==b"DBLE";ver,n,total=struct.unpack_from(">III",b,4);nl=ver-1
    if nl==1:
        assert n==total;table=20+4*total;base=table+4*total-2
        offsets=[struct.unpack_from(">H",b,table+4*i)[0] for i in range(total)]
        ident=20;enc="ascii" if b[16]==0x73 else "utf-16-be";terminator=bytes(1 if enc=="ascii" else 2)
        packed=b"".join(struct.pack(">H",o)+(bytes(2) if i+1<total else b"") for i,o in enumerate(offsets))
        ids=[struct.unpack_from(">HH",b,ident+4*i) for i in range(total)]
        assert ids==[(i,0) for i in range(total)]
    else:
        assert n*nl==total and b[16:16+nl]==b"S"*nl;table=16+nl+3+4*total-2;base=table+4*total
        offsets=list(struct.unpack_from(">"+str(total)+"I",b,table));ident=table-4*total;enc="utf-16-be";terminator=bytes(2)
        packed=struct.pack(">"+str(total)+"I",*offsets)
        ids=[struct.unpack_from(">I",b,ident+4*i)[0] for i in range(total)]
        assert ids==list(range(total))
    assert offsets==sorted(set(offsets)) and offsets[0]==0 and packed==b[table:base]
    rebuilt=bytearray(b[:table])+packed;rows=[]
    for i,o in enumerate(offsets):
        a=base+o;z=base+offsets[i+1] if i+1<total else len(b)
        raw=b[a:z];assert raw.endswith(terminator);value=raw[:-len(terminator)].decode(enc)
        assert "\0" not in value and value.encode(enc)+terminator==raw
        rebuilt+=value.encode(enc)+terminator
        ctrl=j([[len(value[:m.start()].encode(enc)),m.group().encode(enc).hex()] for m in TOKEN.finditer(value)])
        rows.append({"physical_index":i,"native_ID_hex":b[ident+4*i:ident+4*i+4].hex(),"offset":a,"relative_offset":o,"byte_length":len(raw),"source_text":value,"state":"active" if value else "active_empty","controls_hex":ctrl})
    assert bytes(rebuilt)==b
    return rows,nl,n,enc,sha(b[:table]),base

def create():
    manifest={"game":"SJZP41","format":"DBLE native ASCII key tables, UTF16BE source values","identity":"separate key banks (legacy380 and Wii1053), native sequential ID and multi interleaved ordinal; actual locale position confirmed with ordinary UI keys","missing":["JP"],"files":{}}
    def read(name):
        b=(BANK/name).read_bytes();r,nl,n,enc,meta,base=parse(b)
        manifest["files"]["/message/"+name]={"sha256":sha(b),"bytes":len(b),"physical":len(r),"languages":nl,"keys":n,"codec":enc,"prefix_sha256":meta,"pool_base":base}
        return r,nl,n,enc
    a,_,_,_=read("message_key.bin");w,_,_,_=read("message_key_wii.bin")
    keys=[x["source_text"] for x in a];wiikeys=[x["source_text"] for x in w]
    assert len(keys)==len(set(keys))==380 and len(wiikeys)==len(set(wiikeys))==1053
    # No lyric/karaoke/choreography source bank or key is read/exported; song names/artists are metadata.
    assert not any(MEDIA.search(k) for k in keys+wiikeys)
    banks={};physical=[]
    for lang,suffix in SINGLE.items():
        name="message_eu_"+suffix+".bin";rr,nl,n,enc=read(name)
        assert nl==1 and n==380 and enc=="utf-16-be"
        banks[lang]=rr
        physical += [{"bank":"legacy380","locale":lang,"fst":"/message/"+name,"native_key":key,**x} for key,x in zip(keys,rr)]
    multi={}
    for name,langs in MULTI.items():
        rr,nl,n,enc=read(name);assert nl==len(langs) and n==1053
        for i,lang in enumerate(langs):
            r=rr[i::nl];multi[lang]=r
            physical += [{"bank":"Wii1053","locale":lang,"fst":"/message/"+name,"native_key":key,**x} for key,x in zip(wiikeys,r)]
    assert [multi[l][0]["source_text"] for l in MULTI["message_eu_wii.bin"]]==["Back","Volver","Retour","Zurück","Indietro"]
    assert [multi[l][0]["source_text"] for l in MULTI["message_us_wii.bin"]]==["Back","Volver","Retour"]
    canon={r["EN"]:r["TR"] for r in csv.DictReader((G/"ceviri/strings.csv").open(encoding="utf-8-sig",newline=""))}
    assert len(canon)==758 and set(canon)==({v["source_text"] for v in banks["EN"]}|{v["source_text"] for v in multi["EU_EN"]})-{""}
    out=[]
    for bank,source,kk,base in (("legacy380",banks,keys,"EN"),("Wii1053",multi,wiikeys,"EU_EN")):
        for i,key in enumerate(kk):
            en=source[base][i]["source_text"]
            row={"bank":bank,"native_key":key,"native_key_index":i,"canonical_EN":en,"TR":canon.get(en,""),"canonical_state":"canonical" if en in canon else "source_empty"}
            for lang in (*SINGLE,*multi):
                if lang not in source:row[lang+"_state"]="missing_in_key_bank";continue
                x=source[lang][i];row[lang]=x["source_text"]
                for a in ("state","native_ID_hex","offset","byte_length","controls_hex"):row[lang+"_"+a]=x[a]
            out.append(row)
    fields=["bank","native_key","native_key_index","canonical_EN","TR","canonical_state"]
    for lang in (*SINGLE,*multi):fields += [lang]+[lang+"_"+a for a in ("state","native_ID_hex","offset","byte_length","controls_hex")]
    assert len(fields)==len(set(fields)), "duplicate CSV columns"
    assert all(r["canonical_EN"]==r.get("EN" if r["bank"]=="legacy380" else "EU_EN") for r in out)
    assert all("EN" not in r for r in out if r["bank"]=="Wii1053")
    assert len(physical)==10704 and len(out)==1433
    manifest["counts"]={"native_key_rows":1433,"physical_source_records":10704,"canonical_unique_EN":758,"locale_variants":14}
    return csv_bytes(fields,out),csv_bytes(list(physical[0]),physical),(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--extract",action="store_true");ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.extract or a.export or a.check):ap.error("--extract/--export/--check")
    if a.extract:
        wit=G.parent/"araclar/wit/wit.exe";paths=list(json.loads(MAN.read_text(encoding="utf-8"))["files"])
        subprocess.run([str(wit),"extract",str(WBFS),"--dest",str(ROOT),"--overwrite","--psel","DATA",*[v for p in paths for v in ("--files","+/files"+p)]],check=True)
    if a.export or a.check:
        table,physical,manifest=create();files=((OUT,table),(PHYS,physical),(MAN,manifest))
        if a.export:
            if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
            for p,b in files:p.write_bytes(b)
        if a.check:
            for p,b in files:assert p.read_bytes()==b
        print("DIL HATA0",json.loads(manifest)["counts"],"all 10 DBLE files byte-exact")
if __name__=="__main__":main()