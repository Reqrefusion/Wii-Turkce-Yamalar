"""Native MAGMA font/atlas extension in RS2 ABE decoded entries.
The original font atlas is retained, all source glyph metrics are kept,
and six new Turkish glyphs occupy the added half of the native CMPR texture.
"""
from pathlib import Path
import struct as s,re,hashlib
from functools import lru_cache
from PIL import Image,ImageDraw
FONT_ENTRIES={6,2106,2107,2108,2109,2110,2111,1370,1371,1746,1747,1882,1884,2075,2079}
FONT_META={7,1370,1746,1882,2075}
FONT_DATA={8,1371,1747,1884,2079}
FONT_TABLES={6,2106,2107,2108,2109,2110,2111}
REG=0x293000f6;HD=0x29302a5b
TR='ÇçĞğİıÖöŞşÜü';ADD={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RD2X41/kaynak/DATA/files/RS2.bbf'
def read_original(i):
    import lzo
    with SRC.open('rb') as f:
        f.seek(5336+200*i+100);size,_,_,id,_,off,flags,ds=s.unpack('<8I',f.read(32));f.seek(off);d=f.read(size)
        n=s.unpack_from('<I',d,32)[0];lens=s.unpack_from('<'+str(n)+'I',d,36);a=36+n*4;out=b''
        for z in lens:out+=lzo.decompress(d[a:a+z],False,ds);a+=z
        assert len(out)==ds
        return out
def rgb565(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def pack565(c):return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def padded(v):return max(8,(v+7)//8*8)
def texsize(w,h):return padded(w)*padded(h)//2
def cmpr_decode(data,w,h):
    W,H=padded(w),padded(h);im=Image.new('RGB',(W,H));pos=0
    assert len(data)==texsize(w,h)
    for y in range(0,H,8):
        for x in range(0,W,8):
            for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
                a,b=s.unpack_from('>HH',data,pos);u,v=rgb565(a),rgb565(b)
                pal=[u,v,tuple((2*i+j)//3 for i,j in zip(u,v)),tuple((i+2*j)//3 for i,j in zip(u,v))] if a>b else [u,v,tuple((i+j)//2 for i,j in zip(u,v)),(0,0,0)]
                for yy in range(4):
                    b0=data[pos+4+yy]
                    for xx in range(4):im.putpixel((x+dx+xx,y+dy+yy),pal[(b0>>(6-2*xx))&3])
                pos+=8
    return im.crop((0,0,w,h))
def cmpr_encode(im,bg=(0,0,0)):
    w,h=im.size;W,H=padded(w),padded(h);big=Image.new('RGB',(W,H),bg);big.paste(im,(0,0));out=bytearray()
    for y in range(0,H,8):
        for x in range(0,W,8):
            for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
                vals=[big.getpixel((x+dx+xx,y+dy+yy)) for yy in range(4) for xx in range(4)]
                lo=min(vals,key=lambda c:c[1]+c[2]);hi=max(vals,key=lambda c:c[1]+c[2]);a,b=pack565(hi),pack565(lo)
                if a<b:a,b=b,a
                u,v=rgb565(a),rgb565(b);pal=[u,v,tuple((2*i+j)//3 for i,j in zip(u,v)),tuple((i+2*j)//3 for i,j in zip(u,v))] if a>b else [u,v,tuple((i+j)//2 for i,j in zip(u,v)),(0,0,0)]
                out+=s.pack('>HH',a,b)
                for i in range(0,16,4):
                    q=0
                    for c in vals[i:i+4]:q=(q<<2)|min(range(4),key=lambda z:sum((j-k)**2 for j,k in zip(c,pal[z])))
                    out.append(q)
    return bytes(out)
def fontinfo(d):
    # Resource header key/length/length2 + Magma Font; regular and HD have 740 entries.
    fonts=[]
    for m in re.finditer(b'Magma Font',d):
        start=m.start()-12;size,raw=s.unpack_from('<II',d,start+4);end=start+8+size
        assert end<=len(d)
        pix=d.index(b'PixmapFont',m.start(),end);n=s.unpack_from('>H',d,pix+10)[0];a=pix+12;b=a+30*n
        rows=[s.unpack_from('>H5h4fH',d,a+i*30) for i in range(n)]
        assert len({r[0] for r in rows})==n
        if n not in (740,746):continue
        maps={};q=b
        for high in range(256):
            flag=d[q];q+=1;assert flag in (0,1)
            if flag:maps[high]=q;q+=512
        assert all(s.unpack_from('>H',d,maps[row[0]>>8]+(row[0]&255)*2)[0]==i for i,row in enumerate(rows))
        fonts.append((start,end,pix,a,b,q,maps,rows))
    return fonts
def findtex(d,k):
    needle=s.pack('<II',k,k);matches=[m.start() for m in re.finditer(re.escape(needle),d)]
    matches=[o for o in matches if d[o+16:o+24] in (b'\x01\x00\x00\x00\x09\x01\x00\x00',b'\x01\x00\x00\x00\x09\x0a\x00\x00')]
    assert len(matches)==1,(hex(k),matches)
    return matches[0]
@lru_cache(maxsize=2)
def plan(k):
    from magma_assets import plan as saved_plan
    return saved_plan(k)

@lru_cache(maxsize=2)
def plan_procedural(k):
    # Fixed source atlas and source table create deterministic new glyph placements.
    d=read_original(8);o=findtex(d,k);w,h=s.unpack_from('<HH',d,o+24);assert (w,h)==(1024,512)
    im=cmpr_decode(d[o+28:o+28+texsize(w,h)],w,h)
    table=read_original(6 if k==HD else 2110);fi=fontinfo(table)[0];rows=fi[-1];by={chr(v[0]):v for v in rows}
    bg=(0,0,255) if k==HD else (0,0,0)
    def crop(c):
        r=by[c];x=int(r[6]*1024);y=512-int(r[9]*512)-1;w=r[1]+2;h=r[2]+2
        return im.crop((x,y,x+w,y+h)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    def green_mask(c):
        return c.getchannel('G').point(lambda a:255 if a>100 else 0)
    # Existing turquoise core and shader channels retained for base; accent synthesized with matching channels.
    new=Image.new('RGB',(1024,512),bg);mapping={};x=0
    for c,base in ADD.items():
        r=list(by[base]);src=crop(base);w,h0=src.size;rise=0;extra=0
        if c in 'Ğğİ':
            rise=max(4,round(h0*.22));canvas=Image.new('RGB',(w,h0+rise),bg);canvas.paste(src,(0,rise))
            m=Image.new('L',(w*4,rise*4));dr=ImageDraw.Draw(m);cx=w*2
            if c=='İ':
                rad=max(1,round(w*.14))*4;dr.ellipse((cx-rad,rise*2-rad,cx+rad,rise*2+rad),fill=255)
            else:
                rx=max(2,round(w*.3))*4;ry=max(2,rise-2)*4;dr.arc((cx-rx,-ry//2,cx+rx,ry+2),start=0,end=180,fill=255,width=max(4,round(h0*.075)*4))
            mask=m.resize((w,rise),Image.Resampling.LANCZOS)
            accent=Image.merge('RGB',(Image.new('L',mask.size,0),mask,Image.new('L',mask.size,255) if k==HD else mask));canvas.paste(accent,(0,0))
        elif c=='ı':
            canvas=src.copy();mask=green_mask(src);occupied=[any(mask.getpixel((xx,y)) for xx in range(w)) for y in range(h0)]
            runs=[];begin=None
            for i,on in enumerate(occupied+[False]):
                if on and begin is None:begin=i
                elif not on and begin is not None:runs.append((begin,i));begin=None
            if len(runs)>=2 and runs[0][1]-runs[0][0]<=max(2,h0//5):canvas.paste(bg,(0,0,w,runs[0][1]))
        else:
            donor='Ç' if c=='Ş' else 'ç';basic='C' if c=='Ş' else 'c'
            ced=crop(donor);extra=max(3,ced.height-crop(basic).height)
            # A small curved hook below the letter; use native shader colors.
            mask=Image.new('L',(w*4,extra*4));dr=ImageDraw.Draw(mask)
            cx=w*2;th=max(4,round(h0*.075)*4);rr=max(2,w//5)*4
            dr.line((cx,0,cx-rr//2,extra*2,cx+rr//2,extra*2,cx+rr//2,extra*3,cx-rr//2,extra*4-3),fill=255,width=th,joint='curve')
            mask=mask.resize((w,extra),Image.Resampling.LANCZOS)
            accent=Image.merge('RGB',(Image.new('L',mask.size,0),mask,Image.new('L',mask.size,255) if k==HD else mask))
            canvas=Image.new('RGB',(w,h0+extra),bg);canvas.paste(src,(0,0));canvas.paste(accent,(0,h0))
        # Place in lower half, preserve source glyph width and existing horizontal advance.
        assert x+w<1024;new.paste(canvas.transpose(Image.Transpose.FLIP_TOP_BOTTOM),(x,8));r[0]=ord(c);r[2]+=rise+extra;r[4]+=rise
        r[6]=(x+.5)/1024;r[7]=1-(512+8+r[2]+1+.5)/1024;r[8]=(x+r[1]+1+.5)/1024;r[9]=1-(512+8+.5)/1024
        mapping[c]=tuple(r);x=((x+w+7)//8)*8
    return new,mapping,bg
def patch_tables(i,d):
    for start,end,pix,a,b,q,maps,rows in reversed(fontinfo(d)):
        k=HD if i==6 else REG;_,mapping,_=plan(k)
        assert len(rows)==740 and s.unpack_from('>IIII',d,pix-27)==(1024,512,1024,512)
        head=bytearray(d[start:a]);s.pack_into('>I',head,pix-start-23,1024);s.pack_into('>I',head,pix-start-15,1024)
        s.pack_into('>H',head,pix-start+10,746)
        gl=bytearray()
        for z in rows:
            r=list(z);r[7]=.5+.5*r[7];r[9]=.5+.5*r[9];gl+=s.pack('>H5h4fH',*r)
        lookup=bytearray(d[b:q])
        for j,c in enumerate(ADD):
            gl+=s.pack('>H5h4fH',*mapping[c]);at=maps[ord(c)>>8]-b+2*(ord(c)&255);assert s.unpack_from('>H',lookup,at)[0]==0
            s.pack_into('>H',lookup,at,740+j)
        delta=6*30;size,raw=s.unpack_from('<II',head,4);s.pack_into('<II',head,4,size+delta,raw+delta)
        d=d[:start]+head+gl+lookup+d[q:]
    return bytes(d)
def patch_meta(i,d):
    out=bytearray(d)
    for k in (REG,HD) if i==7 else (REG,):
        key=s.pack('<I',k-1);positions=[]
        for m in re.finditer(re.escape(key),d):
            a=m.start()
            if d[a+12:a+16]==bytes.fromhex('dec0dec0') and s.unpack_from('<HH',d,a+24)==(1024,512):positions.append(a)
        assert len(positions)==1,(i,hex(k),positions)
        s.pack_into('<H',out,positions[0]+26,1024)
    return bytes(out)
def patch_data(i,d):
    # Replace larger resource blobs without touching surrounding graphics (or other assets).
    for k in (REG,HD) if i==8 else (REG,):
        o=findtex(d,k);size,raw=s.unpack_from('<II',d,o+8);w,h=s.unpack_from('<HH',d,o+24);assert (w,h)==(1024,512)
        levels=11 if k==HD else 1;oldlen=sum(texsize(max(1,w>>l),max(1,h>>l)) for l in range(levels))
        added,_,bg=plan(k);out=bytearray();p=o+28
        for l in range(levels):
            ww=max(1,w>>l);hh=max(1,h>>l);nh=max(1,1024>>l);z=texsize(ww,hh);orig=d[p:p+z];p+=z
            assert len(orig)==z
            from magma_assets import level
            out+=level(k,l,orig,ww,hh,nh,added,bg)
        assert p==o+28+oldlen
        delta=len(out)-oldlen;hdr=bytearray(d[o:o+28]);s.pack_into('<II',hdr,8,size+delta,raw+delta);s.pack_into('<H',hdr,26,1024)
        d=d[:o]+hdr+out+d[p:]
    return bytes(d)
def boot_font(d):
    out=bytearray(d)
    for start,end,pix,a,b,q,maps,rows in fontinfo(d):
        for letter,base in ADD.items():
            src=maps[0]+2*ord(base)
            dst=maps[ord(letter)>>8]+2*(ord(letter)&255)
            assert out[dst:dst+2]==bytes(2) and out[src:src+2]!=bytes(2)
            out[dst:dst+2]=out[src:src+2]
    return bytes(out)

def patch_font(index,uncompressed):
    # Açılış fontunun doku boyutu sabit. Yalnız eksik kodları mevcut temel gliflere bağla.
    if index==6:return boot_font(uncompressed)
    if index in FONT_TABLES:return patch_tables(index,uncompressed)
    if index in FONT_META:return patch_meta(index,uncompressed)
    if index in FONT_DATA:return patch_data(index,uncompressed)
    return uncompressed
def validate_font(index,original,new):
    """Compare original native resources vs patch. 2110 UI tail is checked separately by UI validator."""
    if index==6:
        assert len(original)==len(new) and new==boot_font(original)
        return
    if index in FONT_TABLES:
        fo=fontinfo(original);fn=fontinfo(new);assert len(fo)==len(fn)==1
        (a,z,pix,g,b,q,pg,rr),(a2,z2,pix2,g2,b2,q2,pg2,ss)=fo[0],fn[0]
        assert len(rr)==740 and len(ss)==746 and a==a2
        assert s.unpack_from('>IIII',new,pix2-27)==(1024,1024,1024,1024)
        assert s.unpack_from('<II',new,a+4)==tuple(v+180 for v in s.unpack_from('<II',original,a+4))
        assert original[q:z]==new[q2:z2]  # texture reference and nonfont tail within resource
        assert original[:a]==new[:a2]
        if index!=2110:assert original[z:]==new[z2:]
        for r,t in zip(rr,ss):
            assert r[:7]==t[:7] and r[8]==t[8] and r[10:]==t[10:]
            assert t[7]==.5+.5*r[7] and t[9]==.5+.5*r[9]
        by={r[0]:r for r in ss};assert all(ord(c) in by for c in TR)
        for c in ADD:
            r=by[ord(c)];assert 0<=r[7]<r[9]<.5 and r[1]>0 and r[2]>0
        return 6
    if index in FONT_META:
        diffs=[]
        for k in (REG,HD) if index==7 else (REG,):
            positions=[m.start() for m in re.finditer(re.escape(s.pack('<I',k-1)),original) if original[m.start()+12:m.start()+16]==bytes.fromhex('dec0dec0') and s.unpack_from('<HH',original,m.start()+24)==(1024,512)]
            assert len(positions)==1;off=positions[0]+26
            assert s.unpack_from('<HH',new,off-2)==(1024,1024);diffs.append(off)
        expected=bytearray(original)
        for off in diffs:expected[off:off+2]=new[off:off+2]
        assert expected==new
        return 0
    if index in FONT_DATA:
        source_regions=[];new_regions=[]
        for k in (REG,HD) if index==8 else (REG,):
            o=findtex(original,k);n=findtex(new,k)
            w,h=s.unpack_from('<HH',original,o+24);w2,h2=s.unpack_from('<HH',new,n+24);assert (w,h)==(1024,512) and (w2,h2)==(1024,1024)
            levels=11 if k==HD else 1;z1=sum(texsize(max(1,w>>l),max(1,h>>l)) for l in range(levels));z2=sum(texsize(max(1,w>>l),max(1,h2>>l)) for l in range(levels))
            assert s.unpack_from('<II',new,n+8)==tuple(v+z2-z1 for v in s.unpack_from('<II',original,o+8))
            source_regions.append((o,o+28+z1));new_regions.append((n,n+28+z2))
            p=o+28;q=n+28
            for l in range(levels):
                ww=max(1,w>>l);hh=max(1,h>>l);nh=max(1,h2>>l);sz=texsize(ww,hh);sz2=texsize(ww,nh)
                if hh%8==0 or hh==nh:assert original[p:p+sz]==new[q:q+sz]
                p+=sz;q+=sz2
            im=cmpr_decode(new[n+28:n+28+texsize(1024,1024)],1024,1024)
            _,mapping,bg=plan(k)
            for c,r in mapping.items():
                x=int(r[6]*1024);y=1024-int(r[9]*1024)-1
                crop=im.crop((x,y,x+r[1]+2,y+r[2]+2)).getchannel('G')
                assert crop.getbbox() and max(crop.getdata())>=128
            assert original[o:o+8]==new[n:n+8] and original[o+16:o+26]==new[n+16:n+26]
        def strip(d,rs):
            out=bytearray();pos=0
            for a,b in sorted(rs):out+=d[pos:a];pos=b
            out+=d[pos:];return out
        assert strip(original,source_regions)==strip(new,new_regions)
        return 0
    assert original==new
    return 0
