"""Compact Riivolution patches for RNSE69 ZDIR / ZZDATA2, no full game archives written."""
from __future__ import annotations
import hashlib,struct,collections,xml.etree.ElementTree as ET,json,os,tempfile,sys
from pathlib import Path
import cikar,parcalar,font,jdlz,yama_uret

GAME=cikar.GAME
SOURCE_ZDIR_SHA="58e4c9ade8ac84896e5937bbbeb9b43ce974804a28378a0337c48ef3302ca36a"
ARCHIVE_SIZES=(873340928,828610560,836628480,965294080)
TEX=cikar.hash_name("LANGUAGES\\LANGUAGETEXTURES.BIN")
GLOBAL_A=cikar.hash_name("GLOBAL\\GLOBALA.BUN")
MEMORY=cikar.hash_name("GLOBAL\\GLOBALMEMORYFILE.BIN")
GLOBAL_EN=cikar.hash_name("LANGUAGES\\ENGLISH_GLOBAL.BIN")
def sha(b):return hashlib.sha256(b).hexdigest()
def table():
    t=[]
    for i in range(256):
        v=i<<24
        for _ in range(8):v=((v<<1)^(0x04C11DB7 if v&0x80000000 else 0))&0xffffffff
        t.append(v)
    return t
CRC_TABLE=table()
def crc(data):
    # bCRC32: the game also folds the byte length into the CRC, LSB first.
    if not data:return 0xffffffff
    v=0xffffffff
    for x in data:v=((v<<8)&0xffffffff)^CRC_TABLE[(v>>24)^x]
    n=len(data)
    while n:v=((v<<8)&0xffffffff)^CRC_TABLE[(v>>24)^(n&255)];n>>=8
    return v^0xffffffff
def entry(root,r):
    h,i,s,t,n,c=r
    with (root/f"ZZDATA{i}.BIN").open("rb") as f:f.seek(s*2048);b=f.read(n)
    assert len(b)==n and crc(b)==c,("source checksum",hex(h))
    return b
def patch_memory(raw,old_g,g,old_tex,tex):
    assert raw[:12]==b"\0"*8+b"\x99\x99\x21\x53"
    n=struct.unpack_from("<I",raw,12)[0];assert n==30
    rows=list(struct.iter_unpack("<5I",raw[16:16+n*20]))
    out=bytearray(raw)
    # Cache's fifth field stores a fixed memory slot, independent of its
    # local payload offset. Do not grow beyond the next reserved slot.
    for target,new,old in [(TEX,tex,old_tex),(GLOBAL_EN,g,old_g)]:
        ids=[i for i,r in enumerate(rows) if r[0]==target];assert len(ids)==1;i=ids[0]
        h,off,ext,stored,mem=rows[i]
        assert ext==len(old) and raw[off:off+stored]==old[:stored]
        next_mem=min(x[4] for x in rows if x[4]>mem)
        assert len(new)<=next_mem-mem,("startup memory slot overflow",hex(h),len(new),next_mem-mem)
        if target==TEX:
            assert stored==0x124
            out[off:off+stored]=new[:stored];newstored=stored
        else:
            assert stored==len(old)
            next_off=min(x[1] for x in rows if x[1]>off)
            assert len(new)<=next_off-off,("startup cached text region overflow",len(new),next_off-off)
            out[off:next_off]=new+b"\0"*(next_off-off-len(new));newstored=len(new)
        struct.pack_into("<II",out,16+i*20+8,len(new),newstored)
    assert len(out)==len(raw)
    return bytes(out)
def source_spec(root,complete):
    d=(root/"ZDIR.BIN").read_bytes()
    assert sha(d)==SOURCE_ZDIR_SHA and cikar.ARCHIVE_SIZES==ARCHIVE_SIZES
    rows=cikar.directory(root)
    langs_old,langs,newrows,cm=yama_uret.build(root,complete)
    tex_orig=[entry(root,r) for r in rows if r[0]==TEX]
    assert len(tex_orig)==4 and all(t==tex_orig[0] for t in tex_orig)
    a=entry(root,next(r for r in rows if r[0]==GLOBAL_A))
    m=entry(root,next(r for r in rows if r[0]==MEMORY))
    aa,gg,tt,glyphs=font.patch_fonts(a,langs["GLOBAL"],tex_orig[0],jdlz.encode,jdlz.decode)
    cache=patch_memory(m,langs_old["GLOBAL"],gg,tex_orig[0],tt)
    langs["GLOBAL"]=gg
    updates={GLOBAL_A:aa,MEMORY:cache,TEX:tt}
    updates.update({cikar.hash_name(f"LANGUAGES\\ENGLISH_{k}.BIN"):v for k,v in langs.items()})
    return d,rows,updates,newrows,glyphs
def generate(root,complete):
    d,rows,updates,translations,glyphs=source_spec(root,complete)
    directory=bytearray(d)
    sectors=ARCHIVE_SIZES[2]//2048;append=bytearray();patches=[];mem_before=None
    prefix=sum(ARCHIVE_SIZES[:2])//2048
    physical=sorted(set(r[2] for r in rows if r[1]==2))
    for idx,r in enumerate(rows):
        h,i,s,t,n,c=r
        if h not in updates:continue
        assert i==2
        orig=entry(root,r);new=updates[h]
        # If a modified member fits, preserve its exact original local sector.
        next_s=next((k for k in physical if k>s),sectors)
        capacity=(next_s-s)*2048
        if len(new)<=capacity:
            dst=s
            if h==MEMORY:
                # Cached language header and text changed; only transmit
                # those intervals, not the unrelated 3.1MB resource cache.
                assert len(orig)==len(new)
                spans=[(0,0x394),(0x2c35f0,0x2e9300)]
                check=bytearray(orig)
                for a,b in spans:
                    if orig[a:b]!=new[a:b]:patches.append((s*2048+a,new[a:b],False,f"cache_{a:x}"));check[a:b]=new[a:b]
                assert check==new
            else:
                patches.append((s*2048,new,False,f"entry_{h:08x}_{s:x}"))
        else:
            dst=sectors+len(append)//2048;append+=new+b"\0"*(-len(new)%2048)
        struct.pack_into("<6I",directory,idx*24,h,i,dst,prefix+dst,len(new),crc(new))
    growth=len(append)//2048
    for idx,r in enumerate(rows):
        if r[1]==3:struct.pack_into("<I",directory,idx*24+12,r[3]+growth)
    if append:patches.append((ARCHIVE_SIZES[2],bytes(append),True,"append"))
    return bytes(directory),patches,updates,translations,glyphs
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_file() and p.read_bytes()==data:return
    with tempfile.NamedTemporaryFile(dir=p.parent,prefix=".tmp-",delete=False) as f:f.write(data);q=Path(f.name)
    try:os.replace(q,p)
    finally:
        if q.exists():q.unlink()
def release(root,complete=True,target=None):
    target=target or GAME/"yama/riivolution"
    shards=parcalar.csv_hashes()
    d,patches,updates,rows,glyphs=generate(root,complete)
    assert shards==parcalar.csv_hashes(),"translation table changed during generation"
    sys.path.insert(0,str(GAME.parent/"araclar"));import riivolution_xml
    env=riivolution_xml.disk_envanteri("RNSE69")
    xml=ET.Element("wiidisc",{"version":"1","root":"/riivolution"})
    ET.SubElement(xml,"id",{"game":"RNSE","developer":"69"})
    op=ET.SubElement(ET.SubElement(ET.SubElement(xml,"options"),"section",{"name":"Need for Speed Carbon"}),"option",{"name":"Türkçe yama" if complete else "Türkçe yama (geliştirme)","id":"tr","default":"1"})
    ET.SubElement(ET.SubElement(op,"choice",{"name":"Açık"}),"patch",{"id":"tr_patch"})
    patch=ET.SubElement(xml,"patch",{"id":"tr_patch"})
    outputs=[]
    rel="RNSE69/files/NFS/ZDIR.BIN"
    outputs.append((rel,d))
    ET.SubElement(patch,"file",{"disc":riivolution_xml.disc_yolu("files/NFS/ZDIR.BIN",env),"external":rel})
    for off,b,resize,label in patches:
        rel=f"RNSE69/files/NFS/ZZDATA2.BIN.{label}"
        outputs.append((rel,b));ET.SubElement(patch,"file",{"disc":riivolution_xml.disc_yolu("files/NFS/ZZDATA2.BIN",env),"external":rel,"offset":hex(off),"length":hex(len(b)),"resize":"true" if resize else "false"})
    ET.indent(xml)
    for rel,b in outputs:atomic(target/rel,b)
    atomic(target/"RNSE69.xml",ET.tostring(xml,encoding="utf-8",xml_declaration=True))
    manifest={"source_zdir":SOURCE_ZDIR_SHA,"archive_sizes":ARCHIVE_SIZES,"csv":shards,"records":len(rows),"translated":sum(bool(r["TR"]) for r in rows),"changed":sum(bool(r["TR"]) and r["TR"]!=r["EN"] for r in rows),"font_glyphs":{k:[chr(x[0]) for x in v] for k,v in glyphs.items()},"files":{rel:sha(b) for rel,b in outputs},"updated":{f"{h:08x}":sha(b) for h,b in updates.items()}}
    atomic(target.parent/"manifest.json",json.dumps(manifest,ensure_ascii=False,indent=2).encode("utf-8"))
    print("patch",sum(len(b) for _,b in outputs),"bytes",manifest["records"],"records",manifest["translated"],"translated")
    return manifest

