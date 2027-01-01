"""Carbon GX RGB5A3 / RGBA8 text font glyph extension, from local game assets."""
from __future__ import annotations
import struct,collections
import cikar,huff

REC=">HBBHHbbbBHH"
def font_records(f):
    if f[:4]!=b"FNTG":raise ValueError("FNTG magic")
    n=struct.unpack_from(">H",f,10)[0];off,kern=struct.unpack_from(">II",f,0x14)
    assert off+n*16==kern and struct.unpack_from(">I",f,0x30)[0]+32==len(f)
    recs=list(struct.iter_unpack(REC,f[off:kern]))
    assert len(set(r[0] for r in recs))==n
    return off,kern,recs
def rgba5(v):
    if v&0x8000:return (255,)*1+tuple(((v>>k)&31)*255//31 for k in (10,5,0))
    return (((v>>12)&7)*255//7,)+tuple(((v>>k)&15)*17 for k in (8,4,0))
def rgb5(p):
    a,r,g,b=p
    if a==255:return 0x8000|((r*31+127)//255)<<10|((g*31+127)//255)<<5|((b*31+127)//255)
    return ((a*7+127)//255)<<12|((r+8)//17)<<8|((g+8)//17)<<4|((b+8)//17)
class Atlas:
    def __init__(self,raw,w,h,fmt):
        self.raw=bytearray(raw);self.w=w;self.h=h;self.fmt=fmt
        assert len(raw)==w*h*(4 if fmt=="RGBA8" else 2)
    def pos(self,x,y):
        assert 0<=x<self.w and 0<=y<self.h
        p=((y//4)*(self.w//4)+x//4)*(64 if self.fmt=="RGBA8" else 32)
        return p+(y%4*4+x%4)*2
    def get(self,x,y):
        p=self.pos(x,y);a=self.raw
        return rgba5(int.from_bytes(a[p:p+2],"big")) if self.fmt=="RGB5A3" else (a[p],a[p+1],a[p+32],a[p+33])
    def set(self,x,y,v):
        p=self.pos(x,y);a=self.raw
        if self.fmt=="RGB5A3":a[p:p+2]=rgb5(v).to_bytes(2,"big")
        else:a[p:p+2]=bytes(v[:2]);a[p+32:p+34]=bytes(v[2:])
    def crop(self,r):
        _,w,h,x,y,*_=r
        return [[self.get(x+i,y+j) for i in range(w)] for j in range(h)]
    def paste(self,x,y,b):
        for j,row in enumerate(b):
            for i,v in enumerate(row):self.set(x+i,y+j,v)
BG=(0,255,255,255)
def empty(w,h):return [[BG for _ in range(w)] for _ in range(h)]
def paste(canvas,b,x,y):
    for j,row in enumerate(b):
        for i,v in enumerate(row):
            if v[0]:canvas[y+j][x+i]=v
def _synthesize_glyphs(f, atlas):
    off,kern,recs=font_records(f);G={chr(r[0]):r for r in recs}
    title="g" not in G; y=max(r[4]+r[2] for r in recs)+8
    y=(y+3)&~3;x=4;added=[];rects=[]
    def base(ch):return G[ch if ch in G else ch.upper()]
    def art(ch):return atlas.crop(base(ch))
    def insert(ch,b,donor,adj=0,dx=0):
        nonlocal x
        w,h=len(b[0]),len(b)
        if x+w+4>atlas.w:raise ValueError("font new row width")
        if y+h+4>atlas.h:raise ValueError("font new row height")
        if any(atlas.get(i,j)[0] for j in range(y,y+h) for i in range(x,x+w)):raise ValueError("blank atlas region not blank")
        atlas.paste(x,y,b);r=list(donor);r[0],r[1],r[2],r[3],r[4]=ord(ch),w,h,x,y
        r[6]+=dx;r[7]+=adj;r[8]=r[9]=0
        added.append(tuple(r));rects.append((x,y,w,h));x+=w+4
        return tuple(r)
    def alias(ch,r):
        if ch in G:return
        r=list(r);r[0]=ord(ch);r[8]=r[9]=0;added.append(tuple(r))
    for ch in ("Ğ","ğ"):
        if ch=="ğ" and title:
            alias(ch,added[-1]);continue
        donor=base("G" if ch=="Ğ" else "g");b=atlas.crop(donor);w=len(b[0]);h=len(b)
        top=max(3,h//5); width=max(w,7);canvas=empty(width,h+top+1)
        paste(canvas,b,(width-w)//2,top+1)
        ink=max((v for row in b for v in row),key=lambda v:v[0])
        bw=min(width-2,max(5,w//2+2))
        for i in range(bw):
            # smooth upward-open breve: ends high, middle low.
            j=round((top-2)*(1-abs(2*i/max(1,bw-1)-1)**2))
            for thickness in range(max(1,top//3)):
                canvas[min(top-1,j+thickness)][(width-bw)//2+i]=ink
        insert(ch,canvas,donor,adj=-top-1,dx=-(width-w)//2)
    donor=base("I");b=atlas.crop(donor);w=len(b[0]);h=len(b);top=max(2,h//5)
    width=max(w,3);canvas=empty(width,h+top+1);paste(canvas,b,(width-w)//2,top+1)
    ink=max((v for row in b for v in row),key=lambda v:v[0])
    for j in range(top):
        for i in range(max(2,min(width,top+1))):
            if abs(i-(max(2,min(width,top+1))-1)/2)+abs(j-(top-1)/2)<=top:
                canvas[j][(width-max(2,min(width,top+1)))//2+i]=ink
    insert("İ",canvas,donor,adj=-top-1,dx=-(width-w)//2)
    if title:alias("ı",donor)
    else:
        donor=base("i");b=atlas.crop(donor)
        gap=0
        while gap<len(b) and any(v[0] for v in b[gap]):gap+=1
        while gap<len(b) and not any(v[0] for v in b[gap]):gap+=1
        if not 0<gap<len(b):
            # Debug font's antialiased i has no entirely clear separating row.
            # Use the same font's I stem, cropped to lowercase body height.
            stem=art("I");target=base("s")[2];gap=len(b)-target
            b=stem[-target:];insert("ı",b,donor,adj=gap)
        else:insert("ı",b[gap:],donor,adj=gap)
    for ch in ("Ş","ş"):
        if ch=="ş" and title:
            alias(ch,added[-1]);continue
        donor=base("S" if ch=="Ş" else "s");b=atlas.crop(donor);c=art("Ç" if ch=="Ş" else "ç")
        w,h=len(b[0]),len(b);cw,chh=len(c[0]),len(c);extra=chh-h
        if extra<=0:raise ValueError("cedilla dimensions")
        width=max(w,cw);canvas=empty(width,h+extra);paste(canvas,b,(width-w)//2,0)
        overlap=2 if atlas.fmt=="RGBA8" else 0
        paste(canvas,c[-extra-overlap:],(width-cw)//2,h-overlap)
        insert(ch,canvas,donor,dx=-(width-w)//2)
    if title:
        for ch in "çöü":alias(ch,base(ch))
    allrecs=sorted(recs+added,key=lambda r:r[0]);assert len(set(r[0] for r in allrecs))==len(allrecs)
    out=bytearray(f[:off])+b"".join(struct.pack(REC,*r) for r in allrecs)+f[kern:]
    struct.pack_into(">H",out,0x0A,len(allrecs));struct.pack_into(">I",out,0x18,kern+len(added)*16);struct.pack_into(">I",out,0x30,len(out)-32)
    return bytes(out),rects,added


def glyphs(f, atlas):
    from font_work import apply
    return apply(f,atlas)


def unpack_blocks(data, start, size, decoded_size, jdlz_decode):
    raw=bytearray(decoded_size);blocks=[];pos=start
    while pos<start+size:
        magic,n,length,dst,src,res=struct.unpack_from("<6I",data,pos)
        assert magic==0x55441122 and src==pos-start and dst+n<=decoded_size and length>=40
        record=data[pos:pos+length];compressed=record[24:]
        if compressed[:4]==b"HUFF":dec=huff.huff_decode(compressed)
        elif compressed[:4]==b"JDLZ":dec=jdlz_decode(compressed[:struct.unpack_from("<I",compressed,12)[0]])
        else:raise ValueError("unsupported compression block")
        assert len(dec)==n
        raw[dst:dst+n]=dec;blocks.append((dst,n,record,dec,res));pos+=length
    assert pos==start+size
    total=0
    for dst,n,*_ in sorted(blocks):
        assert dst==total;total+=n
    assert total==decoded_size
    return raw,blocks

def pack_blocks(raw,blocks,jdlz_encode,jdlz_decode):
    out=bytearray()
    for dst,n,record,old,res in blocks:
        new=bytes(raw[dst:dst+n])
        if new==old:
            b=bytearray(record);struct.pack_into("<I",b,16,len(out))
        else:
            comp=jdlz_encode(new)
            assert jdlz_decode(comp)==new
            payload=comp+b"\0"*(-len(comp)%4)
            b=struct.pack("<6I",0x55441122,n,len(payload)+24,dst,len(out),res)+payload
        out+=b
    return bytes(out)

def mipmaps(raw,atlas,rects):
    # Original debug atlas has 6 RGBA8 mip levels, down to 8x8.
    raw[:len(atlas.raw)]=atlas.raw
    changed=set((x+i,y+j) for x,y,w,h in rects for i in range(w) for j in range(h))
    offset=len(atlas.raw)
    prev=atlas
    for sz in (128,64,32,16,8):
        size=sz*sz*4;a=Atlas(raw[offset:offset+size],sz,sz,"RGBA8")
        changed={(x//2,y//2) for x,y in changed}
        for x,y in changed:
            colors=[prev.get(2*x+i,2*y+j) for i in range(2) for j in range(2)]
            v=tuple((sum(c[k] for c in colors)+2)//4 for k in range(4));a.set(x,y,v)
        raw[offset:offset+size]=a.raw;offset+=size;prev=a
    assert offset==0x55500
    return raw

def patch_tpk(tex,debug_fnt,jdlz_encode,jdlz_decode):
    assert len(tex)==0x1a340 and tex[0xec:0xf0]==struct.pack("<I",0x2ab5f1c2)
    first,packed,decoded=struct.unpack_from("<3I",tex,0xf0)
    second,packed2,decoded2=struct.unpack_from("<3I",tex,0x108)
    raw,blocks=unpack_blocks(tex,first,packed,decoded,jdlz_decode)
    from font_work import PLAN,sha
    import json
    assert sha(raw[0x40000:])==json.loads(PLAN.read_text(encoding="utf-8"))["debug_mip_source_sha256"]
    atlas=Atlas(raw[:0x40000],256,256,"RGBA8")
    fnt,rects,added=glyphs(debug_fnt,atlas)
    raw=mipmaps(raw,atlas,rects)
    new=pack_blocks(raw,blocks,jdlz_encode,jdlz_decode)
    newsecond=(first+len(new)+63)&~63
    out=bytearray(tex[:first])+new+b"\0"*(newsecond-first-len(new))+tex[second:second+packed2]
    out+=b"\0"*(-len(out)%64)
    struct.pack_into("<I",out,4,len(out)-8);struct.pack_into("<I",out,0x184,len(out)-0x188)
    struct.pack_into("<I",out,0x204,len(out)-0x208)
    struct.pack_into("<I",out,0xf4,len(new));struct.pack_into("<I",out,0x108,newsecond)
    verify,_=unpack_blocks(out,first,len(new),decoded,jdlz_decode);assert verify==raw
    assert out[newsecond:newsecond+packed2]==tex[second:second+packed2]
    return bytes(out),fnt,added

def replace_fntg(chunk,new):
    start=chunk.index(b"FNTG")
    assert start==520
    out=bytearray(chunk[:start])+new
    struct.pack_into("<I",out,4,len(out)-8)
    return bytes(out)

def patch_fonts(global_a,lang_global,language_tex,jdlz_encode,jdlz_decode):
    glob_parts=list(cikar.chunks(lang_global));a_parts=list(cikar.chunks(global_a))
    title=next(c[c.index(b"FNTG"):] for t,c in glob_parts if t==0x30201 and b"title" in c[:40])
    debug=next(c[c.index(b"FNTG"):] for t,c in glob_parts if t==0x30201 and b"debug" in c[:40])
    body=next(c[c.index(b"FNTG"):] for t,c in a_parts if t==0x30201 and b"body" in c[:40])
    # Verified original texture positions from 0x33310004 and GX storage base 0x680.
    t_at=Atlas(global_a[0x680:0x40680],512,256,"RGB5A3")
    b_at=Atlas(global_a[0x43180:0x63180],256,256,"RGB5A3")
    ft,_,gt=glyphs(title,t_at);fb,_,gb=glyphs(body,b_at);tex,fd,gd=patch_tpk(language_tex,debug,jdlz_encode,jdlz_decode)
    a_parts2=[]
    for t,c in a_parts:
        if t==0xb3300000:
            assert len(c)==0x65b80
            c=bytearray(c);c[0x680:0x40680]=t_at.raw;c[0x43180:0x63180]=b_at.raw
        elif t==0x30201 and b"body" in c[:40]:c=replace_fntg(c,fb)
        a_parts2.append(c)
    g_parts2=[]
    for t,c in glob_parts:
        if t==0x30201 and b"title" in c[:40]:c=replace_fntg(c,ft)
        elif t==0x30201 and b"debug" in c[:40]:c=replace_fntg(c,fd)
        g_parts2.append(c)
    return b"".join(a_parts2),b"".join(g_parts2),tex,{"title":gt,"body":gb,"debug":gd}

