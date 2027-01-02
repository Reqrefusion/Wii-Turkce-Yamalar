"""Build Conduit 2 sparse script-prefix patches, preserving original streamed data."""
from __future__ import annotations
import bisect,collections,csv,hashlib,json,os,re,struct,subprocess,tempfile,sys,shutil
from pathlib import Path
import cikar,gfx_font as gf

GAME=cikar.GAME
T=Path(tempfile.gettempdir())/"opencode/wii/SC2E8P/codec"
EXE=T/"bgib_codec.exe"
def sha(x):return hashlib.sha256(x).hexdigest()
def align(v,a=32):return (v+a-1)//a*a
def compiler():
    T.mkdir(parents=True,exist_ok=True)
    src=GAME/"araclar/bgib_codec.cpp";copied=T/"bgib_codec.cpp"
    if EXE.exists() and copied.is_file() and copied.read_bytes()==src.read_bytes():return
    cc=Path("C:/msys64/ucrt64/bin/g++.exe")
    if not cc.exists():cc=Path(shutil.which("g++") or "")
    if not cc.is_file():raise RuntimeError("C++ compiler (g++) required")
    env=dict(os.environ);env["PATH"]=str(cc.parent)+os.pathsep+env["PATH"]
    subprocess.run([str(cc),"-O3","-std=c++17","-static",str(src),"-o",str(EXE)],env=env,check=True)
    copied.write_bytes(src.read_bytes())
def compress(raw):
    compiler()
    with tempfile.TemporaryDirectory(dir=T,prefix="compress-") as td:
        p=Path(td);src=p/"raw.bin";out=p/"packed.bin";src.write_bytes(raw)
        subprocess.run([str(EXE),str(src),str(out)],check=True,stdout=subprocess.DEVNULL)
        b=out.read_bytes();assert cikar.decomp(b,0,len(raw))==(raw,len(b));return b

TOKEN=re.compile(r"<[^<>]+>|\r\n|\n|\r|[%][0-9$]*[sdif%]|[\ue000-\uf8ff]")
# Only reviewed prose in angle brackets may change. Commands stay literal.
PROSE=json.loads((GAME/"ceviri/yerel_etiketler.json").read_text(encoding="utf8"))
def tokens(x):return collections.Counter(TOKEN.findall(x))
def format_ok(key,source,target):
    expected=PROSE.get(key)
    if expected is None:return tokens(source)==tokens(target)
    if re.findall(r"<[^<>]*>",source)!=[expected]:return False
    pieces=re.findall(r"<[^<>]*>",target)
    if len(pieces)!=1 or not pieces[0][1:-1].strip() or pieces[0]==expected:return False
    if re.fullmatch(r"<(?:[A-Z0-9_/]+|br|\*\d+)>",pieces[0]):return False
    if any(ch in pieces[0][1:-1] for ch in "\r\n") or TOKEN.search(pieces[0][1:-1]):return False
    return tokens(source)==tokens(target.replace(pieces[0],expected))
def input_rows(complete=True):
    out={};hashes={}
    for p in sorted((GAME/"ceviri/parcalar").glob("*.csv")):
        hashes[p.name]=sha(p.read_bytes())
        with p.open(encoding="utf-8-sig",newline="") as f:
            rd=csv.DictReader(f);assert rd.fieldnames==cikar.FIELDS
            for r in rd:
                k=r["KEY"];assert k not in out
                if complete and r["EN"] and not r["TR"]:raise ValueError(f"untranslated {k}")
                if r["TR"] and not format_ok(k,r["EN"],r["TR"]):raise ValueError(f"changed format controls {k}: {tokens(r['EN'])} -> {tokens(r['TR'])}")
                out[k]=r
    assert len(out)==3432 and set(PROSE)<=set(out)
    return out,hashes

def pointer_entries(rel):
    command=False
    for p in rel:
        if command:command=False;continue
        if p&0x80000000:command=True;continue
        yield p

def font_movies(raw,rel):
    found=[]
    for p in pointer_entries(rel):
        if not 4<=p<len(raw)-7:continue
        v=gf.be(raw,p)
        if v+8>len(raw) or raw[v:v+3]!=b"GFX":continue
        n=gf.u32(raw,v+4)+8
        if v+n>len(raw) or gf.be(raw,p+4)!=n:continue
        found.append((p-4,v,n))
    return found

def font_updates(raw,rel):
    inserts=[];texture_changes={};length_fields={}
    for w,v,n in font_movies(raw,rel):
        gfx=raw[v:v+n];new,tex=gf.patch_movie(raw,w,gfx)
        if new==gfx:continue
        assert all(p<v or p>=v+n for p in pointer_entries(rel)),("reloc inside GFX",hex(v))
        # No other relocation may target the interior of the movie.
        assert all(not v<gf.be(raw,p)<v+n for p in pointer_entries(rel) if p+4<=len(raw)),("pointer inside GFX",hex(v))
        pad=(- (len(new)-n))%32
        inserts.append((v,v+n,new+b"\0"*pad))
        length_fields[w+8]=len(new)
        for off,b in tex.items():
            if off in texture_changes:assert texture_changes[off]==b
            texture_changes[off]=b
    inserts.sort()
    assert all(a[1]<=b[0] for a,b in zip(inserts,inserts[1:]))
    return inserts,texture_changes,length_fields

def shift_map(inserts):
    ends=[];deltas=[];total=0
    for a,b,c in inserts:
        total+=len(c)-(b-a);ends.append(b);deltas.append(total)
    def trans(x):
        i=bisect.bisect_right(ends,x)-1
        return x+(deltas[i] if i>=0 else 0)
    return trans
def rel_transform(raw,rel,inserts,length_fields,texture_changes):
    trans=shift_map(inserts);out=bytearray();last=0
    for a,b,c in inserts:
        out+=raw[last:a]+c;last=b
    out+=raw[last:]
    rr=[]
    command=None
    for p in rel:
        if command is not None:
            # 0x117 carries a memory-size argument (matches header 0x1a8).
            # Other high-bit commands carry object start offsets, not pointer fields.
            rr.append(p if command==0x80000117 else trans(p));command=None;continue
        if p&0x80000000:
            rr.append(p);command=p;continue
        assert 0<=p<=len(raw)-4
        old=gf.be(raw,p);q=trans(p)
        # Out-of-range relocation values encode external engine symbols.
        if old<len(raw):struct.pack_into(">I",out,q,trans(old))
        rr.append(q)
    for pos,n in length_fields.items():struct.pack_into(">I",out,trans(pos),n)
    for pos,b in texture_changes.items():
        assert all(not a<=pos<bnd for a,bnd,_ in inserts)
        out[trans(pos):trans(pos)+len(b)]=b
    return out,rr,trans
def patch_text(raw,rel,translated,rows):
    # A source English string is reclaimable only when *all* pointers
    # into its original NUL-terminated byte range are replaced EN refs.
    wanted=collections.defaultdict(list)
    oldrefs=collections.defaultdict(set)
    en_cells={}
    for p,vals,ss in rows:
        k=ss[0];r=translated[k]
        assert tuple(r[f] for f in cikar.FIELDS[:-1])==ss
        text=r["TR"] or r["EN"]
        if text==ss[1]:continue
        q=p+8;v=vals[1];want=text.encode("utf8")
        wanted[want].append(q);oldrefs[v].add(q);en_cells[v]=ss[1].encode("utf8")+b"\0"
    pointer_targets=collections.defaultdict(set)
    for p in pointer_entries(rel):
        if p+4<=len(raw):
            v=gf.be(raw,p)
            if v<len(raw):pointer_targets[v].add(p)
    sorted_targets=sorted(pointer_targets);free=[]
    for v,b in en_cells.items():
        lo=bisect.bisect_left(sorted_targets,v+1);hi=bisect.bisect_left(sorted_targets,v+len(b))
        if oldrefs[v]==pointer_targets[v] and lo==hi:
            free.append((len(b),v))
    # First reuse identical strings from the existing read-only pool.
    reuse={}
    for v in sorted_targets:
        if v in en_cells and any(v==x[1] for x in free):continue
        e=raw.find(0,v,min(v+50000,len(raw)))
        if e<0:continue
        b=bytes(raw[v:e])
        if b in wanted:reuse.setdefault(b,v)
    free.sort()
    for n,v in free:raw[v:v+n]=b"\0"*n
    for b,ps in sorted(wanted.items(),key=lambda x:-len(x[0])):
        if b in reuse:dst=reuse[b]
        else:
            n=len(b)+1
            match=next((i for i,(size,v) in enumerate(free) if size>=n),None)
            if match is None:
                dst=len(raw);raw+=b+b"\0"
            else:
                size,dst=free.pop(match);raw[dst:dst+n]=b+b"\0"
                if size>n:
                    bisect.insort(free,(size-n,dst+n))
        for q in ps:struct.pack_into(">I",raw,q,dst)
    raw+=b"\0"*(-len(raw)%32)
    return sum(len(x) for x in wanted.values()),len(wanted)

KAYIS_ONIZLE=None

def patch_one(path,translated,complete=True):
    hdr,raw,relbytes=cikar.read(path);rel=[x[0] for x in struct.iter_unpack(">I",relbytes)]
    rows,skipped=cikar.localization(raw,relbytes)
    inserts,tex,lengths=font_updates(raw,rel)
    if not rows and not inserts:return None
    new,rr,trans=rel_transform(raw,rel,inserts,lengths,tex)
    # Translate using shifted pointer locations and values, after movies.
    moved=[(trans(p),tuple(trans(v) for v in vals),ss) for p,vals,ss in rows]
    if path.name=="99_90.gcs":
        import kayis
        kayis.uygula(new,trans(kayis.LISTE),KAYIS_ONIZLE)
    changed,unique=patch_text(new,rr,translated,moved)
    if not changed and not inserts:return None
    newrel=struct.pack(f">{len(rr)}I",*rr)
    comp=compress(bytes(new));crel=compress(newrel)
    old_sectors=gf.be(hdr,0x1fc);old_head=old_sectors*2048
    new_end=0x200+len(comp)+len(crel)
    stream_size=sum(gf.be(hdr,x) for x in (0x7c,0x80,0x1f4,0x1f8))
    if new_end>old_head and stream_size:
        raise ValueError(f"{path.name}: compressed text prefix grows {new_end-old_head} bytes past original streamed-data boundary")
    sectors=max(old_sectors,align(new_end,2048)//2048)
    out=bytearray(hdr);struct.pack_into(">4I",out,0x84,len(new),len(newrel),len(comp),len(crel));struct.pack_into(">I",out,0x1fc,sectors)
    out+=comp+crel
    out+=b"\0"*(sectors*2048-len(out))
    # Actual stream remains at original byte/sector offset; no full GCS
    # file or any streamed asset is copied into the output package.
    return bytes(out),{"name":path.name,"records":len(rows),"changed":changed,"unique_changes":unique,"fonts":len(inserts),"source_raw":sha(raw),"source_rel":sha(relbytes),"raw":sha(new),"rel":sha(newrel),"patch":sha(out),"old_head":old_head,"head":len(out),"stream_bytes":stream_size}


def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.is_file() and path.read_bytes()==data:return
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".tmp-",delete=False) as f:f.write(data);q=Path(f.name)
    try:os.replace(q,path)
    finally:
        if q.exists():q.unlink()

def release(root,target,complete=True,compact=True):
    import xml.etree.ElementTree as ET
    from compact import build_prefix,spans
    rows,hashes=input_rows(complete)
    refs=json.loads((GAME/"ceviri/source_refs.json").read_text(encoding="utf8"))
    sys.path.insert(0,str(GAME.parent/"araclar"));import riivolution_xml
    env=riivolution_xml.disk_envanteri("SC2E8P")
    xml=ET.Element("wiidisc",{"version":"1","root":"/riivolution"});ET.SubElement(xml,"id",{"game":"SC2E","developer":"8P","version":"0"})
    op=ET.SubElement(ET.SubElement(ET.SubElement(xml,"options"),"section",{"name":"Conduit 2"}),"option",{"name":"Türkçe yama","id":"tr","default":"1"})
    ET.SubElement(ET.SubElement(op,"choice",{"name":"Açık"}),"patch",{"id":"tr_patch"});patch=ET.SubElement(xml,"patch",{"id":"tr_patch"})
    expected = {d[1:] for d in env.values() if d.lower().endswith(".gcs")}
    actual = {f.name for f in root.glob("*.gcs")}
    if not expected or actual != expected:
        raise ValueError(f"GCS kaynağı eksik veya farklı ({len(actual)}/{len(expected)})")
    inventory=[];errors=[];total=0
    for f in sorted(root.glob("*.gcs")):
        try:data=patch_one(f,rows,complete)
        except Exception as e:errors.append((f.name,repr(e))); print("ERROR",f.name,repr(e),flush=True);continue
        if data is None:continue
        b,info=data
        if f.name in refs:
            assert refs[f.name]["raw_sha"]==info["source_raw"] and refs[f.name]["rel_sha"]==info["source_rel"] and refs[f.name]["count"]==info["records"],f"source changed {f.name}"
        elif info["records"]:raise ValueError(f"missing inventory {f.name}")
        resize=len(b)>f.stat().st_size
        if resize:
            assert not info["stream_bytes"]
            b+=b"\0"*(-len(b)%0x8000)
            info["patch"]=sha(b)
        disc=riivolution_xml.disc_yolu("files/"+f.name,env)
        info.update(patch_length=len(b),resize=resize)
        if compact:
            b=build_prefix(f,b);info['patch']=sha(b);parts=[]
            for index,(off,data) in enumerate(spans(f,b)):
                rel=f"SC2E8P/files/{f.name}.part{index:03d}";grow=off+len(data)>f.stat().st_size
                atomic(target/rel,data);parts.append(dict(file=rel,offset=off,length=len(data),sha=sha(data),resize=grow));total+=len(data)
                ET.SubElement(patch,"file",dict(disc=disc,external=rel,offset=hex(off),length=hex(len(data)),resize="true" if grow else "false"))
            assert parts;info['parts']=parts
        else:
            rel=f"SC2E8P/files/{f.name}.prefix";atomic(target/rel,b);total+=len(b);info['file']=rel
            ET.SubElement(patch,"file",dict(disc=disc,external=rel,offset="0",length=hex(len(b)),resize="true" if resize else "false"))
        inventory.append(info)
        if len(inventory)%20==0:print("progress",len(inventory),"archives",total,"bytes",flush=True)
    assert hashes==input_rows(complete)[1],"translation tables changed during build"
    if errors:
        atomic(target.parent/"build_errors.json",json.dumps(errors,ensure_ascii=False,indent=2).encode("utf8"))
        raise ValueError(f"{len(errors)} archive build failures; no release XML published: {errors[:10]}")
    ET.indent(xml)
    atomic(target/"SC2E8P.xml",ET.tostring(xml,encoding="utf-8",xml_declaration=True))
    manifest={"csv":hashes,"keys":len(rows),"translated":sum(bool(r["TR"]) for r in rows.values()),"source_refs":sha((GAME/"ceviri/source_refs.json").read_bytes()),"records":sum(i["records"] for i in inventory),"modified_refs":sum(i["changed"] for i in inventory),"fonts":sum(i["fonts"] for i in inventory),"archives":inventory,"bytes":total}
    atomic(target.parent/"manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2).encode("utf8"))
    print("complete",len(inventory),"archives",manifest["records"],"refs",manifest["fonts"],"movies",total,"bytes")

if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,default=cikar.SOURCE);ap.add_argument("--target",type=Path,default=GAME/"yama/riivolution");ap.add_argument("--full-prefix",action="store_true");a=ap.parse_args()
    release(a.source,a.target,compact=not a.full_prefix)

