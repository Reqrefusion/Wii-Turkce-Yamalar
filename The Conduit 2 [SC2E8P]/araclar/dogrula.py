"""Independent Conduit 2 validation: exact local script tables, relocation commands, native font maps."""
import collections,hashlib,json,struct,sys,xml.etree.ElementTree as ET
from pathlib import Path
import cikar,gfx_font as gf,yama_uret as y
def sha(b):return hashlib.sha256(b).hexdigest()

def verify_font(oldraw,newraw,ow,nw,oldgfx,newgfx):
    ahead,atags,atail=gf.tags(oldgfx);bhead,btags,btail=gf.tags(newgfx)
    assert ahead[:4]==bhead[:4] and ahead[8:]==bhead[8:] and atail==btail
    assert len(atags)==len(btags)
    fonts={};am={};bm={};new_count=0
    for (t,x,_),(u,z,_) in zip(atags,btags):
        assert t==u
        if t==75:
            f,oc,om,oa,ob,ok,_=gf.font_parse(x);nf,nc,nm,na,nb,nk,_=gf.font_parse(z)
            assert f==nf and oc==nc[:len(oc)] and om==nm and oa==na[:len(oa)] and ob==nb[:len(ob)] and ok==nk
            required={ord(ch) for ch in gf.TR};assert required<=set(nc)
            new_count+=len(nc)-len(oc);fonts[f]=(oc,nc)
        elif t==1002:
            a=gf.atlas_parse(oldraw,ow,x);b=gf.atlas_parse(newraw,nw,z)
            assert a["size"]==b["size"] and a["rects"]==b["rects"][:len(a["rects"])]
            for fid,m in a["maps"].items():assert m==b["maps"][fid][:len(m)]
            # The original glyph surfaces on each atlas remain exact.
            for rect in a["rects"]:assert a["tex"].crop(rect)==b["tex"].crop(rect)
            am[gf.u16(x,0)]=a;bm[gf.u16(z,0)]=b
        else:assert x==z
    for fid,(oc,nc) in fonts.items():
        for i,code in enumerate(nc[len(oc):],len(oc)):
            found=[]
            for a in bm.values():
                for gi,ri in a["maps"].get(fid,[]):
                    if gi==i:found.append((a,ri))
            assert len(found)==1 and chr(code) in gf.TR
            a,ri=found[0];crop=a["tex"].crop(a["rects"][ri]);assert any(v>30 for row in crop for v in row)
    return new_count

def independent_parse_prefix(prefix):
    assert prefix[:4]==b"BGIB"
    n,rn,c,rc=struct.unpack_from(">4I",prefix,0x84)
    old,z=cikar.decomp(prefix,0x200,n);rel,e=cikar.decomp(prefix,z,rn)
    assert z==0x200+c and e==z+rc
    sectors=struct.unpack_from(">I",prefix,0x1fc)[0]
    assert e<=sectors*2048<=len(prefix) and not any(prefix[e:])
    return old,rel,sectors

def run(root,target):
    rows,hashes=y.input_rows();m=json.loads((target.parent/"manifest.json").read_text(encoding="utf8"))
    assert m["csv"]==hashes and m["keys"]==len(rows)==3432
    refs=json.loads((cikar.GAME/"ceviri/source_refs.json").read_text(encoding="utf8"))
    assert m["source_refs"]==sha((cikar.GAME/"ceviri/source_refs.json").read_bytes())
    xml=ET.parse(target/"SC2E8P.xml").getroot();assert xml.find("id").attrib=={"game":"SC2E","developer":"8P","version":"0"}
    files=collections.defaultdict(list)
    for e in xml.findall("./patch/file"):files[e.get("disc").lstrip("/")].append(e)
    assert len(files)==len(m["archives"])
    info={a["name"]:a for a in m["archives"]};assert set(info)==set(files)
    total_refs=0;changed=0;glyphs=0;movies=0;seen_keys=set();stream_untouched=0
    names=sorted(set(refs)|set(info))
    missing=[name for name in names if not (root/name).is_file()]
    if missing:
        raise FileNotFoundError(f"{len(missing)} GCS kaynağı eksik. İlk dosya: {root/missing[0]}")
    for idx,name in enumerate(names,1):
        if idx%30==0:print("verify",idx,flush=True)
        src=root/name;hdr,old,orawrel=cikar.read(src);old_records,skipped=cikar.localization(old,orawrel)
        if name in refs:assert len(old_records)==refs[name]["count"] and sha(old)==refs[name]["raw_sha"] and sha(orawrel)==refs[name]["rel_sha"]
        if name not in info:
            for _,_,ss in old_records:
                r=rows[ss[0]];assert tuple(r[f] for f in cikar.FIELDS[:-1])==ss
                assert (r["TR"] or r["EN"])==ss[1]
                seen_keys.add(ss[0]);total_refs+=1
            continue
        a=info[name];es=files[name]
        if 'parts' in a:
            with src.open('rb') as f:b=bytearray(f.read(a['patch_length']))
            b+=b'\0'*(a['patch_length']-len(b));assert len(es)==len(a['parts']);end=0
            for e,part in zip(es,a['parts']):
                data=(target/e.get('external')).read_bytes();off=int(e.get('offset'),0);length=int(e.get('length'),0)
                assert e.get('external')==part['file'] and sha(data)==part['sha'] and len(data)==length==part['length'] and off==part['offset']>=end and off%4==0
                end=off+length;assert end<=len(b)
                assert part['resize']==(end>src.stat().st_size) and e.get('resize')==('true' if part['resize'] else 'false')
                b[off:end]=data
            b=bytes(b)
        else:
            assert len(es)==1;e=es[0];b=(target/e.get('external')).read_bytes()
            assert int(e.get('offset'),0)==0 and int(e.get('length'),0)==len(b)
            assert e.get('resize')==('true' if a['resize'] else 'false')
        assert sha(b)==a['patch']
        new,rawrel,sectors=independent_parse_prefix(b);assert sha(new)==a["raw"] and sha(rawrel)==a["rel"]
        assert sha(old)==a["source_raw"] and sha(orawrel)==a["source_rel"]
        oldhead=gf.be(hdr,0x1fc)*2048;assert oldhead==a["old_head"]
        if a["stream_bytes"]:
            assert sectors*2048==oldhead and len(b)==oldhead and not a["resize"]
            stream_untouched+=a["stream_bytes"]
        elif len(b)>src.stat().st_size:assert a["resize"]
        # Header fields unrelated to the modified compressed text/reloc lengths stay exact.
        assert b[:0x84]==hdr[:0x84] and b[0x94:0x1fc]==hdr[0x94:0x1fc]
        orels=list(x[0] for x in struct.iter_unpack(">I",orawrel));nrels=list(x[0] for x in struct.iter_unpack(">I",rawrel));assert len(orels)==len(nrels)
        of=y.font_movies(old,orels);nf=y.font_movies(new,nrels);assert len(of)==len(nf)
        insertions=[]
        for (ow,ov,on),(nw,nv,nn) in zip(of,nf):
            oldgfx=old[ov:ov+on];newgfx=new[nv:nv+nn]
            if oldgfx!=newgfx:
                assert nn>=on
                insertions.append((ov,ov+on,b"\0"*(on+y.align(nn-on,32))))
                n=verify_font(old,new,ow,nw,oldgfx,newgfx)
                from font_varliklari import plans,movie_key,verify_movie
                assert verify_movie(old,new,ow,nw,oldgfx,newgfx,plans()[movie_key(old,ow,oldgfx)])==n
                glyphs+=n;movies+=1
        trans=y.shift_map(sorted(insertions))
        for (ow,ov,on),(nw,nv,nn) in zip(of,nf):assert nw==trans(ow) and nv==trans(ov)
        new_records,_=cikar.localization(new,rawrel);assert len(old_records)==len(new_records)
        changed_here=0;en_positions=set()
        for (op,ov,os),(np,nv,ns) in zip(old_records,new_records):
            assert np==trans(op) and os[0]==ns[0] and os[2:]==ns[2:]
            row=rows[os[0]];assert tuple(row[k] for k in cikar.FIELDS[:-1])==os
            expect=row["TR"] or row["EN"];assert ns[1]==expect,(name,os[0],expect,ns[1])
            if expect!=os[1]:en_positions.add(op+8);changed_here+=1
            total_refs+=1;seen_keys.add(os[0])
        assert changed_here==a["changed"]
        changed+=changed_here
        cmd=None
        for oldp,newp in zip(orels,nrels):
            if cmd is not None:
                assert newp==(oldp if cmd==0x80000117 else trans(oldp));cmd=None;continue
            if oldp&0x80000000:assert oldp==newp;cmd=oldp;continue
            assert newp==trans(oldp)
            if oldp not in en_positions:
                v=gf.be(old,oldp);nv=gf.be(new,newp);assert nv==(trans(v) if v<len(old) else v)
    assert seen_keys==set(rows) and total_refs==sum(v["count"] for v in refs.values())
    assert movies==m["fonts"] and changed==m["modified_refs"]
    print("HATA 0",len(rows),"keys",total_refs,"runtime references",changed,"changed",movies,"native GFX movies",glyphs,"font glyph additions",stream_untouched,"stream bytes preserved",m["bytes"],"patch bytes")
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,default=cikar.SOURCE);ap.add_argument("--target",type=Path,default=cikar.GAME/"yama/riivolution");a=ap.parse_args()
    run(a.source,a.target)

