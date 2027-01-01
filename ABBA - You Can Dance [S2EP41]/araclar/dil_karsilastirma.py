"""S2EP41 ordinary source UI only. Excluded lyrics/credits/training/story pools are never decoded."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct
from dogrula import abe_veri,abe_kayitlar,blok_oku
G=Path(__file__).resolve().parents[1]
ROOT=Path.home()/"AppData/Local/Temp/opencode/wii/S2EP41/cozumlenen"
PATCH=G/"yama/riivolution/S2EP41/files/EXP2.bf"
MAN=G/"ceviri/dil_kaynaklari.json";OUT=G/"ceviri/dil_karsilastirma.csv";PHYS=G/"ceviri/dil_karsilastirma_fiziksel.csv"
LOCS=("FR","EN","DA","DE","IT","ES","SV","NO","RO")
GROUPS={"system":(0x47,67,0xc4800320),"main_ui":(0x62,184,0x09319ba3),"training_ui_copy":(0x6b,184,0x09319ba3),"menu_ui_copy":(0x74,184,0x09319ba3)}
TARGETS={"16304c48","16304c63","16304c6c","16304c75"}
TOKEN=re.compile(r"\[[^\]]*\]|\{[^}]*\}|%[0-9.]*[sdif]|/S\d+/|/C[0-9A-Fa-f]{6}/|/Fw[0-9.]+/|//?l\d+/|_[12]|[\x00-\x1f\x7f]")
def sha(b):return hashlib.sha256(b).hexdigest()
def j(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"))
def csv_bytes(fields,rows):
    out=io.StringIO(newline="");w=csv.DictWriter(out,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
    return out.getvalue().encode("utf-8-sig")

def selected(data,count,first_id):
    # Traverse only object headers, record IDs and sizes until the single pre-identified ordinary UI object.
    # Never decode other object string pools.
    p=0;first=True;oi=0;result=None
    while p<len(data):
        if first:
            assert struct.unpack_from("<I",data,p+4)[0]==0xDEAFBEEF
            obj,_,_,_,n=struct.unpack_from("<5I",data,p+8);h=28;first=False
        else:
            assert struct.unpack_from("<I",data,p)[0]==0xDEAFBEEF
            obj,v=struct.unpack_from("<2I",data,p+4)
            if v==0:p+=12;oi+=1;continue
            sz,_,_,n=struct.unpack_from("<4I",data,p+8);h=24
        ent=p+h;units=struct.unpack_from("<I",data,ent+28*n)[0];base=ent+28*n+4;end=base+2*units
        assert end<=len(data)
        if h==24:assert sz==end-p-12
        if n==count and struct.unpack_from("<I",data,ent)[0]==first_id:
            assert result is None
            entries=[struct.unpack_from("<II",data,ent+28*i) for i in range(n)]
            assert len({x[0] for x in entries})==n
            raw_offsets=sorted(set(off for _,off in entries))
            assert raw_offsets[0]==0
            pool={}
            out=bytearray(data[p:base])
            for a,z in zip(raw_offsets,raw_offsets[1:]+[units]):
                value=data[base+2*a:base+2*z];assert value.endswith(bytes(2))
                text=value[:-2].decode("utf-16-le");assert text.encode("utf-16-le")+bytes(2)==value
                pool[a]=(text,value);out+=text.encode("utf-16-le")+bytes(2)
            assert bytes(out)==data[p:end]
            rows={}
            for i,(key,off) in enumerate(entries):
                text,raw=pool[off]
                ctrl=j([[len(text[:m.start()].encode("utf-16-le")),m.group().encode("utf-16-le").hex()] for m in TOKEN.finditer(text)])
                rows[key]={"object_index":oi,"object_key":f"{obj:08x}","ordinal":i,"native_key":f"{key:08x}","metadata_hex":data[ent+28*i+8:ent+28*i+28].hex(),"offset_units":off,
                           "absolute_offset":base+2*off,"byte_length":len(raw),"state":"active" if text else "active_empty","text":text,"controls_utf16le":ctrl}
            result=(rows,{"object_index":oi,"object_key":f"{obj:08x}","object_offset":p,"object_bytes":end-p,"object_sha256":sha(data[p:end]),"header_hex":data[p:p+h].hex(),"record_count":n})
        p=end;oi+=1
    assert p==len(data) and result is not None
    return result

def create():
    m={"game":"S2EP41","scope":"ordinary UI only; no other object string pools, lyric/credits/training/story/song content excluded","identity":"same group + unique native u32 key, own locale object key and record metadata","missing":["NL","JP"],"source_archive":"/EXP2.bf","source_note":"Previously decoded original named source members; for non-targets validate complete selected member byte-exact against unchanged current BF member, target source UI original preserved separately.","members":{}}
    rows=[];phys=[]
    with PATCH.open("rb") as pf:
        index={v["ad"]:v for v in abe_kayitlar(blok_oku(pf,0,0x36fec))}
        for group,(start,count,first_id) in GROUPS.items():
            by={}
            for i,lang in enumerate(LOCS):
                name=f"16304c{start+i:02x}";p=list(ROOT.glob("*_"+name+".bin"));assert len(p)==1
                data=p[0].read_bytes()
                # Read only the one known locale member in the local patch to prove unchanged originals;
                # no audio/video archives are opened or unpacked.
                patch_data=abe_veri(pf,index[name+".bin"])
                unchanged=name not in TARGETS
                if unchanged:assert patch_data==data
                source,meta=selected(data,count,first_id)
                by[lang]=source
                m["members"][name]={"language":lang,"group":group,"source_decoded_name":p[0].name,"source_member_sha256":sha(data),"source_member_bytes":len(data),"unchanged_patch_member_exact":unchanged,"source_object":meta}
                phys += [{"group":group,"locale":lang,"member":name+".bin",**r} for r in source.values()]
                if lang=="EN":
                    tr,_=selected(patch_data,count,first_id);assert set(tr)==set(source)
            assert all(set(r)==set(by["EN"]) for r in by.values())
            for key,en in by["EN"].items():
                row={"group":group,"native_key":f"{key:08x}","canonical_file":f"16304c{start+1:02x}","canonical_object_index":en["object_index"],"canonical_ordinal":en["ordinal"],"EN":en["text"],"TR_EXISTING_PATCH":tr[key]["text"],"NL_state":"missing_locale","JP_state":"missing_locale"}
                for lang,bank in by.items():
                    rec=bank[key];row[lang]=rec["text"]
                    for a in ("object_index","object_key","ordinal","metadata_hex","offset_units","absolute_offset","byte_length","state","controls_utf16le"):row[lang+"_"+a]=rec[a]
                rows.append(row)
    assert len(rows)==619 and len(phys)==5571 and len(m["members"])==36
    m["counts"]={"ordinary_ui_keys_across_groups":len(rows),"physical_ordinary_ui":len(phys),"locale_members":36,"unchanged_source_members_proven":sum(v["unchanged_patch_member_exact"] for v in m["members"].values())}
    return csv_bytes(list(rows[0]),rows),csv_bytes(list(phys[0]),phys),(json.dumps(m,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--export",action="store_true");ap.add_argument("--check",action="store_true");a=ap.parse_args()
    if not(a.export or a.check):ap.error("--export/--check")
    table,physical,manifest=create();files=((OUT,table),(PHYS,physical),(MAN,manifest))
    if a.export:
        if MAN.exists():assert MAN.read_bytes()==manifest,"source SHA mismatch"
        for p,b in files:p.write_bytes(b)
    if a.check:
        for p,b in files:assert p.read_bytes()==b
    print("DIL HATA0",json.loads(manifest)["counts"],"ordinary selected objects only; no excluded string pools decoded")
if __name__=="__main__":main()