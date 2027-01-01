# Native 2-bit linear LSB-first font bitmaps and .inf metrics/maps.
from pathlib import Path
import re,collections
from PIL import Image,ImageDraw,ImageFont
from format import SOURCE
TURKISH='ÇĞİÖŞÜçğıöşü'
METRIC=re.compile(rb'index :[ \t]+(\d+)[ \t]+(\d+)[ \t]+(\d+)[ \t]+(\d+)[ \t]*\r?\n')
MAP=re.compile(rb'indexList : 0x([a-f0-9]+) 0x([a-f0-9]+)[ \t]*\r?\n',re.I)
def info(b):
    w,h=map(int,re.search(rb'bitmapSize : (\d+) (\d+)',b).groups())
    n=int(re.search(rb'letter : (\d+)',b)[1])
    mm=[tuple(map(int,x)) for x in METRIC.findall(b)]
    rr={int(y,16):int(x,16) for x,y in MAP.findall(b)}
    assert n==len(mm)==len(rr)+1 and w==1024 and h%24==0
    assert sorted(rr.values())==list(range(1,n))
    return w,h,mm,rr
def decode(b,w,h):
    assert len(b)*4==w*h
    return Image.frombytes('L',(w,h),bytes(((v>>k)&3)*85 for v in b for k in (0,2,4,6)))
def encode(im):
    px=im.tobytes()
    return bytes(sum(((px[i+j]+42)//85)<<(2*j) for j in range(4)) for i in range(0,len(px),4))
class Native:
    def __init__(self,asp):
        self.store={};self.images={};self.paths=[]
        root=SOURCE/asp
        # Resident contains a broad character inventory with same aspect/style.
        paths=[root/'ResidentEN.inf',root/'CheckerEN.inf']+sorted(root.glob('*.inf'))
        for p in paths:
            if not p.exists():continue
            w,h,m,r=info(p.read_bytes());self.paths.append(p)
            for c,gid in r.items():self.store.setdefault(c,(p,w,h,m[gid]))
        self.aspect=asp
    def get(self,ch):
        c=ord(ch)
        if c not in self.store:return None
        p,w,h,(l,r,x,y)=self.store[c]
        if p not in self.images:self.images[p]=decode(p.with_suffix('.bpp').read_bytes(),w,h)
        return self.images[p].crop((x-12,y-12,x+12,y+12)),(l,r)
    def create(self,ch):
        q=self.get(ch)
        if q:return q
        base={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}.get(ch)
        if base:
            im,metrics=self.get(base);im=im.copy();box=im.getbbox();assert box
            l,t,r,b=box
            if ch=='ı':
                blanks=[y for y in range(t+1,min(11,b)) if not im.crop((l,y,r,y+1)).getbbox()]
                assert blanks,(self.aspect,ch,box)
                y=max(blanks)+1;im.paste(0,(0,0,24,y))
            elif ch=='İ':
                # Use the native lowercase i dot, aligned to uppercase I.
                dot,_=self.get('i');db=dot.getbbox();assert db
                stop=next(y for y in range(db[1]+1,11) if not dot.crop((0,y,24,y+1)).getbbox())
                dot=dot.crop((0,db[1],24,stop))
                if t<dot.height+1:
                    im=im.transform((24,24),Image.Transform.AFFINE,(1,0,0,0,1,-(dot.height+1-t)))
                    t=dot.height+1
                im.paste(dot,(0,t-dot.height-1),dot)
            elif ch in 'Ğğ':
                w=max(5,r-l-2);x=(l+r-w)//2
                y=max(0,t-4);draw=ImageDraw.Draw(im)
                draw.line([(x,y),(x+1,y+1),(x+2,y+2),(x+w-3,y+2),(x+w-2,y+1),(x+w-1,y)],fill=255,width=1)
            elif ch in 'Şş':
                native,_=self.get('Ç' if ch=='Ş' else 'ç')
                tail=native.crop((0,20,24,24));bb=tail.getbbox();assert bb
                tail=tail.crop(bb);x=(l+r-tail.width)//2
                y=min(24-tail.height,b)
                im.paste(tail,(x,y),tail)
            assert im.getbbox();return im,metrics
        # New punctuation/Latin from translation, only when not provided in any native page.
        fontpath=Path.home().drive+'/Windows/Fonts/arial.ttf'
        ft=ImageFont.truetype(fontpath,19 if self.aspect=='16_9' else 21)
        bb=ft.getbbox(ch);w,h=bb[2]-bb[0],bb[3]-bb[1]
        assert 0<w<=23 and 0<h<=24,(ch,w,h)
        im=Image.new('L',(24,24));ImageDraw.Draw(im).text(((24-w)//2-bb[0],19-h-bb[1]),ch,font=ft,fill=255)
        if not im.getbbox():raise ValueError(('unsupported character',repr(ch)))
        l,t,r,b=im.getbbox();return im,(max(0,l-1),min(23,r))
def patch(inf,bpp,needed,library):
    w,h,mm,rr=info(inf);missing=sorted(set(map(ord,needed+TURKISH))-rr.keys()-{10,13})
    if not missing:return inf,bpp,0
    h2=max(h,((len(mm)-1+len(missing)+41)//42)*24)
    old=decode(bpp,w,h);out=Image.new('L',(w,h2));out.paste(old,(0,0))
    newmetrics=[];newmap={}
    for gid,code in enumerate(missing,len(mm)):
        x=((gid-1)%42)*24+12;y=((gid-1)//42)*24+12
        from font_home_work import native
        im,(l,r)=native(inf,bpp,library,gid,code);assert im.size==(24,24) and im.getbbox()
        assert not out.crop((x-12,y-12,x+12,y+12)).getbbox(),(gid,code,x,y)
        out.paste(im,(x-12,y-12))
        newmetrics.append((l,r,x,y));newmap[code]=gid
    q=re.sub(rb'letter : \d+',('letter : '+str(len(mm)+len(missing))).encode(),inf,count=1)
    q=re.sub(rb'bitmapSize : \d+ \d+',f'bitmapSize : {w} {h2}'.encode(),q,count=1)
    ms=list(METRIC.finditer(q));assert len(ms)==len(mm)
    at=ms[-1].end()
    q=q[:at]+b''.join(f'index : {l:2} {r:2} {x:4} {y:4}\r\n'.encode() for l,r,x,y in newmetrics)+q[at:]
    maps=list(MAP.finditer(q));assert len(maps)==len(rr)
    oldlines={int(m[2],16):m.group(0) for m in maps}
    lines=oldlines|{c:f'indexList : 0x{gid:04x} 0x{c:04x} \r\n'.encode() for c,gid in newmap.items()}
    q=q[:maps[0].start()]+b''.join(lines[c] for c in sorted(lines))+q[maps[-1].end():]
    actual=info(q);assert actual[2]==mm+newmetrics and actual[3]==rr|newmap
    result=encode(out);assert len(result)==w*h2//4
    return q,result,len(missing)
