"""Independent sparse overlay and native text/font verification for RNSE69."""
from pathlib import Path
import hashlib,struct,collections,xml.etree.ElementTree as ET,json,sys,re,csv
import cikar,parcalar,font,jdlz,arsiv_yama,yama_uret

def sha(b):return hashlib.sha256(b).hexdigest()
def read_disk(root,patches,offset,length):
    end=offset+length;size=arsiv_yama.ARCHIVE_SIZES[2]
    with (root/"ZZDATA2.BIN").open("rb") as f:
        f.seek(min(offset,size));b=bytearray(f.read(max(0,min(end,size)-offset)))
    b+=b"\0"*(length-len(b))
    for pos,data,resize in patches:
        a=max(pos,offset);z=min(pos+len(data),end)
        if a<z:b[a-offset:z-offset]=data[a-pos:z-pos]
    return bytes(b)
def parse_lang(raw):
    pos=0;result={};other=[]
    while pos<len(raw):
        tag,size=struct.unpack_from("<II",raw,pos);end=pos+8+size
        assert end<=len(raw)
        if tag==0x39000:
            n,table,pool=struct.unpack_from("<III",raw,pos+8)
            assert table==28 and pool==28+8*n
            name=raw[pos+20:pos+36].split(b"\0")[0].decode()
            strings=[]
            for i in range(n):
                h,off=struct.unpack_from("<II",raw,pos+8+table+8*i)
                s=pos+8+pool+off;assert s<end
                t=raw.index(0,s,end)
                strings.append((h,raw[s:t]))
            result[name]=strings
        else:other.append((tag,raw[pos:end]))
        pos=end
    assert pos==len(raw)
    return result,other
def fnt(raw,name):
    return next(b[b.index(b"FNTG"):] for t,b in cikar.chunks(raw) if t==0x30201 and name.encode() in b[:40])
def fnt_records(data):
    assert data[:4]==b"FNTG"
    n=int.from_bytes(data[10:12],"big")
    off,kern=struct.unpack_from(">II",data,20)
    assert off+16*n==kern and int.from_bytes(data[48:52],"big")+32==len(data)
    recs=list(struct.iter_unpack(">HBBHHbbbBHH",data[off:kern]))
    assert len({r[0] for r in recs})==n
    return off,kern,recs

def pixel_bytes(raw,w,x,y,fmt):
    tile=((y//4)*(w//4)+x//4)*(64 if fmt=="RGBA8" else 32)
    p=tile+2*((y%4)*4+x%4)
    return raw[p:p+2]+(raw[p+32:p+34] if fmt=="RGBA8" else b"")

def verify_bitmap(src,dst,w,h,fmt,allowed):
    assert len(src)==len(dst)==w*h*(4 if fmt=="RGBA8" else 2)
    for y in range(h):
        for x in range(w):
            a,b=pixel_bytes(src,w,x,y,fmt),pixel_bytes(dst,w,x,y,fmt)
            if (x,y) not in allowed:assert a==b,(w,x,y,"unrelated texture pixel")
    return sum(pixel_bytes(src,w,x,y,fmt)!=pixel_bytes(dst,w,x,y,fmt) for x,y in allowed)

def check_font(original,new,atlas,old_raw):
    o,ok,orec=fnt_records(original);n,nk,nrec=fnt_records(new)
    old={r[0]:r for r in orec};now={r[0]:r for r in nrec}
    assert old.items()<=now.items() and new[nk:]==original[ok:]
    need={ord(ch) for ch in "ĞğİıŞşÇçÖöÜü"}
    assert need<=now.keys()
    for code in need:
        r=now[code];assert r[1]>0 and r[2]>0 and any(v[0] for row in atlas.crop(r) for v in row)
    old_cells={(x,y) for r in orec for x in range(r[3],r[3]+r[1]) for y in range(r[4],r[4]+r[2])}
    added_cells={(x,y) for k,r in now.items() if k not in old for x in range(r[3],r[3]+r[1]) for y in range(r[4],r[4]+r[2])}
    allowed=added_cells-old_cells
    assert all(0<=x<atlas.w and 0<=y<atlas.h for x,y in allowed)
    changes=verify_bitmap(old_raw,bytes(atlas.raw),atlas.w,atlas.h,atlas.fmt,allowed)
    return len(now)-len(old),allowed,changes
def verify(root,target,complete=True):
    manifest=json.loads((target.parent/"manifest.json").read_text(encoding="utf-8"))
    assert manifest["source_zdir"]==sha((root/"ZDIR.BIN").read_bytes())
    assert manifest["csv"]==parcalar.csv_hashes()
    xml=ET.parse(target/"RNSE69.xml").getroot()
    assert xml.find("id").attrib=={"game":"RNSE","developer":"69"}
    files=xml.findall("./patch/file");assert files
    seen={};patches=[];d=None;resize_count=0
    for e in files:
        rel=e.get("external");p=target/rel;assert p.is_file()
        b=p.read_bytes();seen[rel]=sha(b)
        if e.get("disc")=="/NFS/ZDIR.BIN":
            assert d is None and "offset" not in e.attrib;d=b
        else:
            assert e.get("disc")=="/NFS/ZZDATA2.BIN"
            off=int(e.get("offset"),0);length=int(e.get("length"),0);assert len(b)==length
            resize=e.get("resize")=="true"
            if resize:resize_count+=1;assert off==arsiv_yama.ARCHIVE_SIZES[2] and e is files[-1]
            patches.append((off,b,resize))
    assert d is not None and seen==manifest["files"] and resize_count<=1
    spans=sorted((o,o+len(b)) for o,b,z in patches)
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    oldrows=list(struct.iter_unpack("<6I",(root/"ZDIR.BIN").read_bytes()));newrows=list(struct.iter_unpack("<6I",d))
    assert len(oldrows)==len(newrows)==1352
    changed_hashes=set(int(x,16) for x in manifest["updated"]);assets={}
    delta=sum(len(b)//2048 for o,b,z in patches if z)
    for old,new in zip(oldrows,newrows):
        h,i,s,t,n,crc=old;h2,i2,s2,t2,n2,crc2=new;assert (h,i)==(h2,i2)
        if i==3:assert new==(h,i,s,t+delta,n,crc)
        elif h not in changed_hashes:assert old==new
        if h in changed_hashes:
            assert i==2 and t2==sum(arsiv_yama.ARCHIVE_SIZES[:2])//2048+s2
            data=read_disk(root,patches,s2*2048,n2)
            assert sha(data)==manifest["updated"][f"{h:08x}"] and arsiv_yama.crc(data)==crc2
            if h in assets:assert assets[h]==data
            assets[h]=data
        elif i==2 and n:
            assert not any(a<s*2048+n and z>s*2048 for a,z in spans)
    # Full source CSV comparison to native EN, label, FR, DE, IT, ES tables.
    fields,master=parcalar.source()
    assert [dict(zip(fields,map(str,r))) for r in cikar.extract(root)]==master
    rr=parcalar.collect(require_complete=complete);by=collections.defaultdict(list)
    for r in rr:by[r["FILE"],r["SECTION"]].append(r)
    orig={k:cikar.entry(root,oldrows,f"LANGUAGES\\ENGLISH_{k}.BIN") for k in cikar.KINDS}
    cmap_raw=next(b for t,b in cikar.chunks(orig["GLOBAL"]) if t==0x39001)
    assert int.from_bytes(cmap_raw[8:12],"little")==256
    cmap=struct.unpack_from("<256H",cmap_raw,12);count=0
    tr_map={"ğ":0xB7,"Ğ":0xB8,"ı":0xB9,"İ":0xBB,"ş":0xBC,"Ş":0xBD}
    reverse={chr(v):i for i,v in enumerate(cmap) if v};reverse.update(tr_map)
    tok=re.compile(r"%\$d|%[ds%]|%1(?![0-9])|\^+")
    media_rows=0
    def enc(text,source):
        if text==source:return source.encode("latin-1")
        assert tok.findall(text)==tok.findall(source)
        assert text.count("\r")==source.count("\r") and text.count("\n")==source.count("\n")
        return bytes(reverse.get(c,ord(c)) for c in text)

    for kind,raw in orig.items():
        localized=assets[cikar.hash_name(f"LANGUAGES\\ENGLISH_{kind}.BIN")]
        a,ao=parse_lang(raw);b,bo=parse_lang(localized);assert list(a)==list(b) and len(ao)==len(bo)
        for name,src in a.items():
            dst=b[name];rows=by[kind,name];assert len(src)==len(dst)==len(rows)
            for (h,en),(hh,tr),r in zip(src,dst,rows):
                assert h==hh==int(r["HASH"],16) and en==r["EN"].encode("latin-1")
                assert tr==enc(r["TR"] or r["EN"],r["EN"])
                if re.search(r"SONG_INFO|DEMO_MUSIC_LEGAL|SONG_FILTER",r["KEY"],re.I):
                    assert tr==en
                    media_rows+=1
                count+=1
        for (t,x),(u,y) in zip(ao,bo):
            assert t==u
            if t==0x39001:
                expected=bytearray(x)
                for ch,slot in tr_map.items():
                    assert cmap[slot]==0
                    struct.pack_into("<H",expected,12+slot*2,ord(ch))
                assert y==expected
            elif t!=0x30201:assert x==y
    a_old=cikar.entry(root,oldrows,"GLOBAL\\GLOBALA.BUN")
    a=assets[arsiv_yama.GLOBAL_A];g=assets[arsiv_yama.GLOBAL_EN];tex=assets[arsiv_yama.TEX]
    decoded,blocks=font.unpack_blocks(tex,0x280,struct.unpack_from("<I",tex,0xf4)[0],0x555e4,jdlz.decode)
    atlas1=font.Atlas(a[0x680:0x40680],512,256,"RGB5A3")
    atlas2=font.Atlas(a[0x43180:0x63180],256,256,"RGB5A3")
    atlas3=font.Atlas(decoded[:0x40000],256,256,"RGBA8")
    tex_old=next(arsiv_yama.entry(root,row) for row in oldrows if row[0]==arsiv_yama.TEX)
    old_dec,_=font.unpack_blocks(tex_old,0x280,struct.unpack_from("<I",tex_old,0xf4)[0],0x555e4,jdlz.decode)
    f1=check_font(fnt(orig["GLOBAL"],"title"),fnt(g,"title"),atlas1,a_old[0x680:0x40680])
    f2=check_font(fnt(a_old,"body"),fnt(a,"body"),atlas2,a_old[0x43180:0x63180])
    f3=check_font(fnt(orig["GLOBAL"],"debug"),fnt(g,"debug"),atlas3,old_dec[:0x40000])
    fonts=[f1[0],f2[0],f3[0]]
    from font_work import verify_saved
    assert verify_saved(fnt(orig["GLOBAL"],"title"),fnt(g,"title"),font.Atlas(a_old[0x680:0x40680],512,256,"RGB5A3"),atlas1)==9
    assert verify_saved(fnt(a_old,"body"),fnt(a,"body"),font.Atlas(a_old[0x43180:0x63180],256,256,"RGB5A3"),atlas2)==6
    assert verify_saved(fnt(orig["GLOBAL"],"debug"),fnt(g,"debug"),font.Atlas(old_dec[:0x40000],256,256,"RGBA8"),atlas3)==6
    offsets=0x40000;allowed=f3[1];mip_changed=0;prev=atlas3
    for size in (128,64,32,16,8):
        allowed={(x//2,y//2) for x,y in allowed}
        end=offsets+size*size*4
        mip_changed+=verify_bitmap(bytes(old_dec[offsets:end]),bytes(decoded[offsets:end]),size,size,"RGBA8",allowed)
        current=font.Atlas(decoded[offsets:end],size,size,"RGBA8")
        for x,y in allowed:
            cells=[prev.get(2*x+i,2*y+j)for i in range(2)for j in range(2)]
            assert current.get(x,y)==tuple((sum(v[k]for v in cells)+2)//4 for k in range(4))
        prev=current
        offsets=end
    assert old_dec[offsets:]==decoded[offsets:]
    old_second,old_size=struct.unpack_from("<2I",tex_old,0x108)
    new_second,new_size=struct.unpack_from("<2I",tex,0x108)
    assert old_size==new_size and tex_old[old_second:old_second+old_size]==tex[new_second:new_second+new_size]
    # Global archive chunks not carrying font data are untouched.
    old_chunks=list(cikar.chunks(a_old));new_chunks=list(cikar.chunks(a))
    assert len(old_chunks)==len(new_chunks)
    for (t,x),(u,y) in zip(old_chunks,new_chunks):
        assert t==u
        if t==0xb3300000:
            assert x[:0x680]==y[:0x680] and x[0x40680:0x43180]==y[0x40680:0x43180] and x[0x63180:]==y[0x63180:]
        elif t==0x30201 and b"body" in x[:40]:pass
        else:assert x==y
    print("Font bitmap changes (new glyph rectangles only)",[f1[2],f2[2],f3[2]],"mip",mip_changed,"protected music metadata records",media_rows)
    cache=assets[arsiv_yama.MEMORY]
    cache_old=cikar.entry(root,oldrows,"GLOBAL\\GLOBALMEMORYFILE.BIN")
    assert len(cache)==len(cache_old)
    assert cache[0x394:0x2c35f0]==cache_old[0x394:0x2c35f0] and cache[0x2e9300:]==cache_old[0x2e9300:]
    for h,off,size,n,mem in struct.iter_unpack("<5I",cache[16:16+30*20]):
        if h in (arsiv_yama.TEX,arsiv_yama.GLOBAL_EN):
            assert size==len(assets[h]) and cache[off:off+n]==assets[h][:n]
    print("HATA 0",count,"records",sum(bool(r["TR"]) for r in rr),"translated",fonts,"new font records",sum(len(b) for _,b,_ in patches)+len(d),"bytes")
    return count

