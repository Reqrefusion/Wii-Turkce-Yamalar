"""Sumo PTEX/FONT codec: preserve original CMPR pages and append mapped Turkish glyphs."""
import struct,hashlib,collections
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from format import chunks
TEX=struct.Struct('>IIHHHHIIII')
FDEF=struct.Struct('>IHHIIIIII')
GLYPH=struct.Struct('>I10H')
TURKISH='ÇĞİÖŞÜçğıöşü'
def align(n,k=64):return (n+k-1)//k*k
def rgb565(x):return ((x>>11&31)*255//31,(x>>5&63)*255//63,(x&31)*255//31)
def q565(c):return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def palette(a,b):
    c,d=rgb565(a),rgb565(b)
    if a>b:return [(*c,255),(*d,255),(*( (2*x+y)//3 for x,y in zip(c,d)),255),(*( (x+2*y)//3 for x,y in zip(c,d)),255)]
    return [(*c,255),(*d,255),(*( (x+y)//2 for x,y in zip(c,d)),255),(0,0,0,0)]
def cmpr_decode(raw,w,h):
    assert len(raw)==w*h//2 and w%8==h%8==0
    im=Image.new('RGBA',(w,h));px=im.load();p=0
    for y in range(0,h,8):
        for x in range(0,w,8):
            for yy,xx in ((0,0),(0,4),(4,0),(4,4)):
                a,b,idx=struct.unpack_from('>HHI',raw,p);p+=8;pal=palette(a,b)
                for v in range(4):
                    for u in range(4):px[x+xx+u,y+yy+v]=pal[(idx>>(30-2*(v*4+u)))&3]
    return im
def cmpr_encode(im):
    w,h=im.size;assert w%8==h%8==0
    px=im.load();res=bytearray()
    for y in range(0,h,8):
        for x in range(0,w,8):
            for yy,xx in ((0,0),(0,4),(4,0),(4,4)):
                a=[px[x+xx+u,y+yy+v] for v in range(4) for u in range(4)]
                opaque=[c for c in a if c[3]>=128]
                if not opaque:res+=b'\0\0\0\0\xff\xff\xff\xff';continue
                low=min(opaque,key=lambda c:sum(c[:3]));high=max(opaque,key=lambda c:sum(c[:3]))
                c,d=sorted((q565(low),q565(high)))
                if len(opaque)==16 and c!=d:c,d=d,c
                pal=palette(c,d);idx=0
                for v in a:
                    j=3 if v[3]<128 else min(range(4 if c>d else 3),key=lambda j:sum((v[k]-pal[j][k])**2 for k in range(3)))
                    idx=(idx<<2)|j
                res+=struct.pack('>HHI',c,d,idx)
    return bytes(res)
def decode_i4(raw,w,h):
    assert len(raw)==w*h//2
    out=Image.new('L',(w,h));px=out.load();p=0
    for y in range(0,h,8):
        for x in range(0,w,8):
            for v in range(8):
                for u in range(0,8,2):
                    q=raw[p];p+=1;px[x+u,y+v]=(q>>4)*17;px[x+u+1,y+v]=(q&15)*17
    return out
def encode_i4(im):
    w,h=im.size;px=im.load();out=bytearray()
    for y in range(0,h,8):
        for x in range(0,w,8):
            for v in range(8):
                for u in range(0,8,2):
                    out.append(((px[x+u,y+v]+8)//17<<4)|((px[x+u+1,y+v]+8)//17))
    return bytes(out)
def decode_atlas(info,raw):
    assert info[1]==2 and len(raw)==2*info[9]
    im=cmpr_decode(raw[:info[9]],info[4],info[5])
    im.putalpha(decode_i4(raw[info[9]:],info[4],info[5]))
    return im
def encode_atlas(im):
    color=im.convert('RGB').convert('RGBA')
    return cmpr_encode(color)+encode_i4(im.getchannel('A'))
def parse_tex(d):
    n=struct.unpack_from('>I',d,24)[0];r={}
    rows=sorted((TEX.unpack_from(d,28+j*32) for j in range(n)),key=lambda x:x[6])
    end=struct.unpack_from('>I',d,8)[0]
    for j,x in enumerate(rows):
        h,fmt,w,height,sw,sh,off,fx,fy,size=x
        stop=rows[j+1][6] if j+1<len(rows) else end
        assert h not in r and 16+off<=16+stop<=len(d)
        raw=d[16+off:16+stop]
        if fmt==2:assert len(raw)==2*size
        r[h]=(x,raw)
    return r
def parse_font(d):
    n=struct.unpack_from('>I',d,24)[0];defs={}
    for j in range(n):
        x=FDEF.unpack_from(d,28+j*32);h,count,fl,ptr,end,_,_,_,_=x
        assert h not in defs
        records=[GLYPH.unpack_from(d,16+ptr+k*24) for k in range(count)]
        assert records[-1][1]==65535
        # Some style maps can repeat codepoints, preserve records exactly.
        defs[h]=(x,records)
    return defs
def texture_build(old,extra):
    maps=parse_tex(old);maps.update(extra)
    n=len(maps);out=bytearray(old[:28])+bytearray(32*n)
    out+=b'\0'*(align(len(out),32)-len(out));struct.pack_into('>I',out,24,n)
    for j,k in enumerate(sorted(maps)):
        info,data=maps[k];info=list(info);info[6]=len(out)-16
        TEX.pack_into(out,28+j*32,*info);out+=data
    struct.pack_into('>I',out,8,len(out)-16);out+=b'\0'*(align(len(out))-len(out));struct.pack_into('>I',out,4,len(out))
    return bytes(out)
def font_build(old,changes):
    defs=parse_font(old);out=bytearray(old[:28+32*len(defs)]);out+=b'\0'*(align(len(out),16)-len(out))
    positions={}
    for h,(info,oldrecords) in sorted(defs.items(),key=lambda kv:kv[1][0][3]):
        r=changes.get(h,oldrecords)
        # Retain original duplicate rows and sentinel; insert only new codepoints.
        positions[h]=(len(out)-16,len(r));out+=b''.join(GLYPH.pack(*x) for x in r)
    used=len(out);pad=align(used,16)
    for j,(h,(info,oldrecords)) in enumerate(defs.items()):
        x=list(info);x[1]=positions[h][1];x[3]=positions[h][0];x[4]=pad-16
        FDEF.pack_into(out,28+j*32,*x)
    struct.pack_into('>I',out,8,used-16);out+=b'\0'*(align(used)-used);struct.pack_into('>I',out,4,len(out))
    return bytes(out)
class Library:
    def __init__(self,b,rec):
        self.b=b;self.rec=rec;self.best={};self.glyphs={};self.pages={};self.provenance=None;self.proof_cache={}
        for h,(o,s,z,i) in rec.items():
            if b[o:o+4]!=b'PTEX':continue
            tex=None
            for m,pos,d in chunks(b[o:o+s]):
                if m==b'PTEX':tex=parse_tex(d)
                if m==b'FONT':
                    for font,(info,rows) in parse_font(d).items():
                        for g in rows:
                            code=g[1]
                            if not(32<=code<256 or code in (286,287,304,305,350,351) or 65<=code<=122):continue
                            if g[0] not in tex:continue
                            key=(font,code)
                            if key not in self.best:self.best[key]=(h,g)
    def crop(self,entry,g):
        th,code,x,y,w,h,*_=g
        if not w or not h:return Image.new('RGBA',(max(w,1),max(h,1)))
        key=(entry,th)
        if key not in self.pages:
            o,s,z,i=self.rec[entry]
            d=next(d for m,pos,d in chunks(self.b[o:o+s]) if m==b'PTEX')
            info,raw=parse_tex(d)[th]
            assert info[1]==2
            self.pages[key]=decode_atlas(info,raw)
        return self.pages[key].crop((x,y,x+w,y+h))
    def note(self,entry,font,g,im,role):
        if self.provenance is None:return
        key=(entry,g[0])
        if key not in self.proof_cache:
            o,s,*_=self.rec[entry];source=self.b[o:o+s]
            pt=next(d for m,pos,d in chunks(source) if m==b'PTEX')
            info,raw=parse_tex(pt)[g[0]]
            self.proof_cache[key]=(hashlib.sha256(source).hexdigest(),hashlib.sha256(raw).hexdigest(),list(info))
        es,ts,info=self.proof_cache[key]
        self.provenance.append({'role':role,'entry':f'{entry:08x}','font':f'{font:08x}','glyph':list(g),'source_entry_sha256':es,'source_atlas_sha256':ts,'atlas_info':info,'source_crop_sha256':hashlib.sha256(im.tobytes()).hexdigest()})
    def lookup(self,entry,font,rows,ch):
        c=ord(ch)
        matches=[g for g in rows if g[1]==c and g[4] and g[5]]
        if matches:
            im=self.crop(entry,matches[0]);self.note(entry,font,matches[0],im,"lookup");return im,matches[0]
        if (font,c) in self.best:
            e,g=self.best[font,c];im=self.crop(e,g);self.note(e,font,g,im,"lookup");return im,g
        return None
    def fallback(self,entry,font,rows,ch):
        # Some display fonts contain only a handful of Latin glyphs. Build a
        # real letter at the observed cap height with the source font's tint.
        ref=next(g for g in rows if (65<=g[1]<=90 or 97<=g[1]<=122) and g[4] and g[5])
        src=self.crop(entry,ref);self.note(entry,font,ref,src,"fallback style reference")
        color=collections.Counter((r,g,b) for r,g,b,a in src.getdata() if a>=128)
        fill=(*color.most_common(1)[0][0],255) if color else (255,255,255,255)
        size=max(7,round(ref[5]*1.24))
        ft=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/arialbd.ttf'),size)
        bb=ft.getbbox(ch);w=max(1,bb[2]-bb[0]+2);h=max(1,bb[3]-bb[1]+2)
        out=Image.new('RGBA',(w,h));ImageDraw.Draw(out).text((1-bb[0],1-bb[1]),ch,font=ft,fill=fill)
        advance=max(1,round(ft.getlength(ch)))
        # Vertical offset is distance from baseline to top, matching native metrics.
        g=(0,ord(ch),0,0,w,h,0,advance,max(1,h-2),ref[9],ref[10])
        return out,g
    def get(self,entry,font,rows,ch):
        direct=self.lookup(entry,font,rows,ch)
        if direct:return direct
        bases={'Ç':'C','Ğ':'G','İ':'I','Ö':'O','Ş':'S','Ü':'U','ç':'c','ğ':'g','ı':'i','ö':'o','ş':'s','ü':'u'}
        if ch not in bases:return self.fallback(entry,font,rows,ch)
        base=bases[ch];bg=self.lookup(entry,font,rows,base)
        if bg is None:return self.fallback(entry,font,rows,ch)
        im,g=bg;w,h=im.size;xb,adv,baseline,flag,unknown=g[6:]
        alpha=im.getchannel('A')
        if ch=='ı':
            blank=[y for y in range(1,h//2) if not alpha.crop((0,y,w,y+1)).getbbox()]
            if blank:
                y=max(blank)+1;im=im.crop((0,y,w,h));baseline=max(0,baseline-y)
            else:return self.fallback(entry,font,rows,ch)
        elif ch in 'ÇŞçş':
            # Reuse same-family native cedilla if present, otherwise synthesize in matching tint.
            ced=self.lookup(entry,font,rows,'Ç' if ch.isupper() else 'ç')
            if ced:
                ci,cg=ced;top=max(0,cg[8]+h-baseline);tail=ci.crop((0,top,ci.width,ci.height));box=tail.getchannel('A').getbbox()
                if box:tail=tail.crop(box)
                else:tail=None
            else:tail=None
            if tail is None:
                color=collections.Counter((r,g,b) for r,g,b,a in im.getdata() if a>=128);fill=(*color.most_common(1)[0][0],255) if color else (255,255,255,255)
                mw=max(3,w//3);mh=max(2,h//5);tail=Image.new('RGBA',(mw,mh));dr=ImageDraw.Draw(tail)
                dr.line([(mw//2,0),(mw//2,mh//2),(mw-1,mh//2),(mw//2,mh-1),(0,mh-1)],fill=fill,width=max(1,h//10))
            out=Image.new('RGBA',(max(w,tail.width),h+tail.height))
            out.paste(im,((out.width-w)//2,0));out.paste(tail,((out.width-tail.width)//2,h));im=out
        else:
            color=collections.Counter((r,g,b) for r,g,b,a in im.getdata() if a>=128);fill=(*color.most_common(1)[0][0],255) if color else (255,255,255,255)
            mw=max(3,w//2);mh=max(2,h//5)
            dot=Image.new('RGBA',(mw,mh));dr=ImageDraw.Draw(dot)
            thick=max(1,h//10)
            if ch in 'Ğğ':dr.arc((0,-mh,mw-1,mh-1),0,180,fill=fill,width=thick)
            elif ch=='İ':dr.rectangle((max(0,mw//2-thick//2),0,min(mw-1,mw//2+thick//2),min(mh-1,thick)),fill=fill)
            else:
                dr.rectangle((0,0,min(thick,mw-1),min(thick,mh-1)),fill=fill)
                dr.rectangle((max(0,mw-thick-1),0,mw-1,min(thick,mh-1)),fill=fill)
            box=dot.getchannel('A').getbbox()
            if box is None:return self.fallback(entry,font,rows,ch)
            dot=dot.crop(box);gap=max(1,h//12)
            out=Image.new('RGBA',(max(w,dot.width),h+dot.height+gap))
            out.paste(im,((out.width-w)//2,dot.height+gap));out.paste(dot,((out.width-dot.width)//2,0));im=out
            baseline+=dot.height+gap
        return im,(0,ord(ch),0,0,im.width,im.height,xb,adv,baseline,flag,unknown)
def patch(entry,ptex,fonts,lib,needed,capture=None):
    maps=parse_tex(ptex);defs=parse_font(fonts);changes={};extra={}
    need=set(ord(c) for c in needed if 32<=ord(c)<65535)
    for h,(info,rows) in defs.items():
        codes={g[1] for g in rows}
        family={k[1] for k in lib.best if k[0]==h}
        # Numeric/sign/icon-only fonts must remain exactly as provided.
        if sum(65<=x<=90 or 97<=x<=122 for x in family)<5 or not any((65<=g[1]<=90 or 97<=g[1]<=122) and g[4] and g[5] for g in rows):continue
        missing=sorted((need|set(map(ord,TURKISH)))-codes)
        # Only newly requested alphabetic characters; source symbols retained as-is.
        missing=[x for x in missing if chr(x).isalpha() and x<0x250]
        if not missing:continue
        from native_varliklari import glyph_input,glyph_check
        glyphs=[];proof={}
        for code in missing:
            if capture is None:im,g=glyph_input(entry,ptex,fonts,h,code)
            else:
                lib.provenance=[];im,g=lib.get(entry,h,rows,chr(code));proof[code]=lib.provenance;lib.provenance=None
            glyphs.append((code,im,g))
        w=512;x=y=1;rh=0;placed=[]
        for code,im,g in glyphs:
            if x+im.width+1>w:x=1;y+=rh+1;rh=0
            placed.append((code,im,g,x,y));x+=im.width+1;rh=max(rh,im.height)
        height=align(y+rh+1,8);page=Image.new('RGBA',(w,height))
        th=int.from_bytes(hashlib.sha256(struct.pack('>II',entry,h)+b'TR glyph atlas').digest()[:4],'big')
        assert th not in maps and th not in extra
        additions=[]
        for code,im,g,x,y in placed:
            assert im.getchannel('A').getbbox(),(entry,h,code)
            page.paste(im,(x,y))
            rec=(th,code,x,y,im.width,im.height,*g[6:])
            additions.append(rec)
            if capture is not None:capture(h,code,rec,im,g,proof[code])
            else:glyph_check(entry,ptex,fonts,h,code,rec)
        raw=encode_atlas(page);extra[th]=((th,2,w,height,w,height,0,0x3f800000,0x3f800000,len(raw)//2),raw)
        changes[h]=sorted(rows[:-1]+additions,key=lambda g:g[1])+[rows[-1]]
    if not changes:return ptex,fonts,0
    pt=texture_build(ptex,extra);fo=font_build(fonts,changes)
    return pt,fo,sum(len(changes[h])-len(defs[h][1]) for h in changes)
