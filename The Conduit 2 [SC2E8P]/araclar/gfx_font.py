"""Native Scaleform GFX optimized font and split-GX-CMPR atlas handling."""
import struct,math,re,collections
import cikar
TR="ĞğİıŞş"
def u16(b,p):return struct.unpack_from("<H",b,p)[0]
def u32(b,p):return struct.unpack_from("<I",b,p)[0]
def be(b,p):return struct.unpack_from(">I",b,p)[0]

def tags(gfx):
    pos=8+(5+(gfx[8]>>3)*4+7)//8+4
    head=gfx[:pos];out=[]
    while pos+2<=len(gfx):
        start=pos;h=u16(gfx,pos);pos+=2;tag=h>>6;n=h&63
        if n==63:n=u32(gfx,pos);pos+=4
        if pos+n>len(gfx):raise ValueError("GFX tag overrun")
        out.append((tag,gfx[pos:pos+n],gfx[start:pos+n]));pos+=n
        if tag==0:break
    return head,out,gfx[pos:]
def tag_bytes(t,b):
    return struct.pack("<H",(t<<6)|len(b))+b if len(b)<63 else struct.pack("<HI",(t<<6)|63,len(b))+b

def font_parse(f):
    fid=u16(f,0);flags=f[2];nl=f[4];p=5+nl;ng=u16(f,p);p+=2
    if not flags&4 or not flags&0x80 or f[p:p+4]!=b"\0\0\4\0":raise ValueError("unexpected optimized font header")
    p+=4;codes=list(struct.unpack_from(f"<{ng}H",f,p));p+=ng*2;metrics=f[p:p+6];p+=6
    adv=list(struct.unpack_from(f"<{ng}h",f,p));p+=2*ng
    bounds=[]
    for _ in range(ng):
        nbits=f[p]>>3;ln=(5+4*nbits+7)//8
        bounds.append(f[p:p+ln]);p+=ln
    kern=f[p:]
    assert len(kern)==2+u16(kern,0)*6
    return fid,codes,metrics,adv,bounds,kern,5+nl

def font_extend(f):
    fid,codes,metrics,adv,bounds,kern,p=font_parse(f)
    missing=[ch for ch in TR if ord(ch) not in codes]
    if not missing:return f,{},codes
    idx={chr(x):i for i,x in enumerate(codes)}; donor={"Ğ":"G","ğ":"g","İ":"I","ı":"i","Ş":"S","ş":"s"}
    add={}
    for ch in missing:
        d=idx[donor[ch]];add[ch]=len(codes)
        codes.append(ord(ch));adv.append(adv[d]);bounds.append(bounds[d])
    result=f[:p]+struct.pack("<H",len(codes))+b"\0\0\4\0"+struct.pack(f"<{len(codes)}H",*codes)+metrics+struct.pack(f"<{len(adv)}h",*adv)+b"".join(bounds)+kern
    assert font_parse(result)[1]==codes
    return result,add,codes

class Cmpr:
    def __init__(self,raw,w,h):
        self.raw=bytearray(raw);self.w=w;self.h=h
        assert w%8==0 and h%8==0 and len(raw)==w*h//2
    def blockpos(self,bx,by):
        return ((by//2)*(self.w//8)+bx//2)*32+((by%2)*2+bx%2)*8
    def decode_block(self,bx,by):
        p=self.blockpos(bx,by);a,b=struct.unpack_from(">HH",self.raw,p)
        g0=((a>>5)&63)*255//63;g1=((b>>5)&63)*255//63
        pal=[g0,g1,(2*g0+g1)//3,(g0+2*g1)//3] if a>b else [g0,g1,(g0+g1)//2,0]
        return [[pal[(self.raw[p+4+y]>>(6-2*x))&3] for x in range(4)] for y in range(4)]
    def get(self,x,y):
        return self.decode_block(x//4,y//4)[y%4][x%4]
    def crop(self,r):
        x,y,x1,y1,*_=r
        a,b,c,d=round(x*self.w),round(y*self.h),round(x1*self.w),round(y1*self.h)
        return [[self.get(i,j) for i in range(a,c)] for j in range(b,d)]
    def paste(self,x,y,pixels):
        h=len(pixels);w=len(pixels[0]);assert x%4==0 and y%4==0
        for by in range((h+3)//4):
            for bx in range((w+3)//4):
                v=[[pixels[by*4+j][bx*4+i] if by*4+j<h and bx*4+i<w else 0 for i in range(4)] for j in range(4)]
                hi=(max(max(row) for row in v)*63+127)//255;lo=(min(min(row) for row in v)*63+127)//255
                a=hi<<5;b=lo<<5
                col=[hi*255//63,lo*255//63,(2*hi+lo)*255//189,(hi+2*lo)*255//189] if a>b else [hi*255//63,lo*255//63,(hi+lo)*255//126,0]
                p=self.blockpos(x//4+bx,y//4+by);out=bytearray(struct.pack(">HH",a,b))
                for row in v:
                    k=0
                    for val in row:k=(k<<2)|min(range(4),key=lambda j:abs(col[j]-val))
                    out.append(k)
                self.raw[p:p+8]=out

def atlas_parse(raw,wrapper,tag):
    tid=u16(tag,0);nl=tag[6];q=8+nl;w,h=struct.unpack_from("<HH",tag,q-1)
    size=u16(tag,q+4);k=u16(tag,q+6);base=q+8;end=base+k*24
    rects=list(struct.iter_unpack("<6f",tag[base:end]));ft=u16(tag,end);ptr=end+2
    maps={}
    for _ in range(ft):
        fid,cnt=struct.unpack_from("<HH",tag,ptr);ptr+=4
        maps[fid]=list(struct.iter_unpack("<HH",tag[ptr:ptr+cnt*4]));ptr+=cnt*4
    assert ptr==len(tag)
    count=be(raw,wrapper+0x10);ids=be(raw,wrapper+0x14);dptr=be(raw,wrapper+0x18)
    texids=list(struct.unpack_from(f">{count}I",raw,ids))
    j=texids.index(0x10000|tid)
    desc=be(raw,dptr+4*j);tw,th=struct.unpack_from(">II",raw,desc+4);assert (w,h)==(tw,th)
    alpha=be(raw,desc+0x88);off=be(raw,alpha);n=be(raw,alpha+4)
    assert n==w*h//2 and off+n<=len(raw)
    tex=Cmpr(raw[off:off+n],w,h)
    mask=[[False]*(w//4) for _ in range(h//4)]
    for x,y,u,v,*_ in rects:
        for by in range(max(0,math.floor(y*h/4)),min(h//4,math.ceil(v*h/4))):
            for bx in range(max(0,math.floor(x*w/4)),min(w//4,math.ceil(u*w/4))):mask[by][bx]=True
    return {"tag":tag,"q":q,"base":base,"rects":rects,"maps":maps,"tex":tex,"offset":off,"mask":mask,"size":size}

def place(a,pix):
    h=len(pix);w=len(pix[0]);mask=a["mask"];aw=(w+3)//4;ah=(h+3)//4
    for by in range(len(mask)-ah+1):
        for bx in range(len(mask[0])-aw+1):
            if all(not mask[y][x] for y in range(by,by+ah) for x in range(bx,bx+aw)):
                # Ensure unused blocks are visually empty, not just unmapped.
                if any(a["tex"].get(x,y)>12 for y in range(by*4,(by+ah)*4) for x in range(bx*4,(bx+aw)*4)):continue
                for y in range(by,by+ah):
                    for x in range(bx,bx+aw):mask[y][x]=True
                a["tex"].paste(bx*4,by*4,pix)
                return bx*4,by*4
    return None

def canvas(w,h):return [[0]*w for _ in range(h)]
def copy(out,pix,x,y):
    for j,row in enumerate(pix):
        for i,v in enumerate(row):
            if v>out[y+j][x+i]:out[y+j][x+i]=v
def art(ch,get):
    base={"Ğ":"G","ğ":"g","İ":"I","ı":"i","Ş":"S","ş":"s"}[ch]
    b,r,tex=get(base);w,h=len(b[0]),len(b)
    # Baseline origin in pixel coordinates, relative to the UV rectangle.
    ox=(r[4]-r[0])*tex.w;oy=(r[5]-r[1])*tex.h
    if ch in "Ğğ":
        top=max(3,h//5);ww=max(w,5);out=canvas(ww,h+top+1);shift=(ww-w)//2
        copy(out,b,shift,top+1);bw=max(5,min(ww-2,w//2+2))
        for i in range(bw):
            yy=round((top-2)*(1-abs(2*i/max(1,bw-1)-1)**2))
            for q in range(max(1,top//3)):out[min(top-1,yy+q)][(ww-bw)//2+i]=255
        return out,ox+shift,oy+top+1
    if ch=="İ":
        top=max(2,h//5);ww=max(w,3);shift=(ww-w)//2;out=canvas(ww,h+top+1);copy(out,b,shift,top+1)
        for y in range(top):
            for x in range(max(2,min(ww,top))):out[y][(ww-max(2,min(ww,top)))//2+x]=255
        return out,ox+shift,oy+top+1
    if ch=="ı":
        gap=0
        while gap<h and any(v>30 for v in b[gap]):gap+=1
        while gap<h and not any(v>30 for v in b[gap]):gap+=1
        if not 0<gap<h:
            # A small leading transparent border or connected dot: use
            # the native capital I stem, cropped to lowercase height.
            s,_,_=get("s");stem,_,_=get("I");hh=min(len(s),len(stem));gap=h-hh
            return stem[-hh:],ox,oy-gap
        return b[gap:],ox,oy-gap
    c,_,_=get("Ç" if ch=="Ş" else "ç");extra=max(2,len(c)-h);ww=max(w,len(c[0]));shift=(ww-w)//2
    out=canvas(ww,h+extra);copy(out,b,shift,0);copy(out,c[-extra:],(ww-len(c[0]))//2,h)
    return out,ox+shift,oy

def atlas_rebuild(a):
    f=a["tag"];q=a["q"];rs=a["rects"];maps=a["maps"]
    return f[:q+6]+struct.pack("<H",len(rs))+b"".join(struct.pack("<6f",*r) for r in rs)+struct.pack("<H",len(maps))+b"".join(struct.pack("<HH",fid,len(v))+b"".join(struct.pack("<HH",x,y) for x,y in v) for fid,v in maps.items())

def patch_movie(raw,wrapper,gfx,capture=None):
    head,records,tail=tags(gfx); fonts={};atlas=[]
    for idx,(t,b,_) in enumerate(records):
        if t==75:
            f,add,codes=font_extend(b)
            if add:fonts[u16(b,0)]=(idx,f,add,codes)
    if not fonts:return gfx,{}
    from font_varliklari import lookup,load_glyph,glyph_record,check_record
    saved=None if capture is not None else lookup(raw,wrapper,gfx)
    for idx,(t,b,_) in enumerate(records):
        if t==1002:atlas.append((idx,atlas_parse(raw,wrapper,b)))
    changes={};textures={}
    for fid,(idx,f,add,codes) in fonts.items():
        aa=[a for _,a in atlas if fid in a["maps"]]
        if not aa:raise ValueError("font has no texture atlas")
        glyphs={}
        for a in aa:
            for gi,ri in a["maps"][fid]:
                assert gi<len(codes) and ri<len(a["rects"]);glyphs[chr(codes[gi])]=(a,a["rects"][ri])
        def get(ch):
            a,r=glyphs[ch];return a["tex"].crop(r),r,a["tex"]
        for ch,gi in add.items():
            if saved is None:pix,ox,oy=art(ch,get)
            else:pix,ox,oy=load_glyph(saved,fid,ch,gi)
            wh=(len(pix[0]),len(pix));where=None
            for a in sorted(aa,key=lambda x:sum(not z for row in x["mask"] for z in row),reverse=True):
                where=place(a,pix)
                if where is not None:break
            if where is None:raise ValueError(f"texture atlas lacks room for {ch}")
            x,y=where;w,h=a["tex"].w,a["tex"].h
            r=(x/w,y/h,(x+wh[0])/w,(y+wh[1])/h,(x+ox)/w,(y+oy)/h)
            meta=glyph_record(raw,records[idx][1],f,fid,ch,gi,next(i for i,v in atlas if v is a),a,where,wh,ox,oy,r)
            if saved is not None:check_record(saved,meta)
            if capture is not None:capture(meta,pix)
            a["maps"][fid].append((gi,len(a["rects"])));a["rects"].append(r)
        changes[idx]=f
    for idx,a in atlas:
        new=atlas_rebuild(a)
        if new!=a["tag"]:
            changes[idx]=new;textures[a["offset"]]=bytes(a["tex"].raw)
    if not changes:return gfx,{}
    result=bytearray(head)+b"".join(tag_bytes(t,changes[i]) if i in changes else encoded for i,(t,b,encoded) in enumerate(records))+tail
    struct.pack_into("<I",result,4,len(result)-8)
    return bytes(result),textures

