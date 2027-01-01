"""Native additive Unicode glyph pages for IA4, RGBA8 and source-identical ModelView P8 fonts."""
from pathlib import Path
import csv,struct,hashlib
ROOT=Path(__file__).resolve().parent.parent
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01'
FNC=TEMP/'kaynak/DATA/files/Data/font';BTF=TEMP/'font-audit/DATA/files/Data/font'
NAMES=('Chisel_CN_L','Debugging','ModelView/fonta','ModelView/tcktape')
HASHES={
 'Chisel_CN_L':('7e3e175bbe9047fd34ddb0e649e590c29e2662d95c32acd56e53225b406d182c','d3ae2bdca2dd750eb992fc7057e5dd1bc6591a82091a68fdfbc7fa6b81092b2d'),
 'Debugging':('d3fae1f68e1b3ef8b541fba61cd066e86884644060ff020906182f8d5fa37f76','4b7ac049cb214914df880bf5795175d5235670cc16946a9753e5d96c914eeae1'),
 'ModelView/fonta':('4e6cb03888bf36adf461f4db8b98b5e62fc37153b8ca1dcac2f2f2ed90fbe56b','7853e0f365b55e86c6fa6da4e2cb017c01a5bc0293ecf39107f56c45177d7517'),
 'ModelView/tcktape':('c265bb85d3a276e9c434178ef6033eff662e7feedbd512430e6aa9207f25cab3','b807c274948bcc1da40d6db591c8985d41f5aa1d6e3ef6a54a4ee2de560d7d5d')}
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(a,name):
    fmt='IA4' if name=='Chisel_CN_L' else 'RGBA8' if name=='Debugging' else 'P8'
    i=12;out=[]
    for _ in range(struct.unpack_from('<I',a,8)[0]):
        t=a[i:i+4];l=struct.unpack_from('<I',a,i+4)[0];c=a[i:i+l+8];i+=l+8
        nl=32 if fmt=='IA4' else 16;w,h=struct.unpack_from(('>' if nl==32 else '<')+'II',c,8+nl)
        q=128 if fmt=='IA4' else 100 if fmt=='RGBA8' else len(c)-w*h
        size=w*h*(4 if fmt=='RGBA8' else 1)
        assert c[q-8:q-4]==b' PIM' and struct.unpack_from('<I',c,q-4)[0] in (size,w*h)
        if fmt=='IA4':assert t==b'DXTG' and c[60:64].endswith(b'AI')
        elif fmt=='RGBA8':assert t==b'TXET' and c[40:48]==b'A8R8G8B8' and q+size==len(c)
        else:assert t==b'TXET' and c[40:44]==b'P8\0\0' and c[q-528:q-524]==b' LAP'
        pal=struct.unpack_from('>256H',c,q-520) if fmt=='P8' else None
        raw=c[q:q+size];im=[]
        for y in range(h):
            r=[]
            for x in range(w):
                if fmt=='RGBA8':
                    z=((y//4)*(w//4)+x//4)*64+((y%4)*4+x%4)*2;v=int.from_bytes(raw[z:z+2]+raw[z+32:z+34],'big')
                else:
                    z=((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8;v=raw[z] if pal is None else pal[raw[z]]
                r.append(v)
            im.append(r)
        out.append((c,w,h,q,nl,pal,im,fmt))
    assert i==len(a);return out
def paste(dst,src,x,y):
    for j,r in enumerate(src):dst[y+j][x:x+len(r)]=r
def make(name,rows):
    f=((BTF if '/' in name else FNC)/(name+'0.fnc')).read_bytes();a=(BTF/(name+'.btf')).read_bytes();assert (sha(f),sha(a))==HASHES[name]
    fmt='IA4' if name=='Chisel_CN_L' else 'RGBA8' if name=='Debugging' else 'P8'
    empty=0 if fmt=='IA4' else 0x77000000 if fmt=='RGBA8' else 0x0fff
    def blank(w,h):return [[empty]*w for _ in range(h)]
    def alpha(v):return 255 if v&0x8000 else ((v>>12)&7)*255//7
    n=struct.unpack_from('<H',f,6)[0];assert struct.unpack_from('<II',f,8)==(32,246)
    pg=decode(a,name);assert len(pg)==n or (name=='Chisel_CN_L' and n==6 and len(pg)==7)
    newpg=len(pg);template=1 if name=='Chisel_CN_L' else 0
    c,w,h,q,nl,pal,_,_=pg[template];assert len(c)==q+w*h*(4 if fmt=='RGBA8' else 1)
    lookup=struct.unpack('<256H',f[-512:])
    def glyph(ch):
        gid=lookup[ord(ch)];adv,l,k,off=struct.unpack_from('<IBBH',f,16+8*(gid-32));assert l==1
        p,x,y,bx,by,w,h=struct.unpack_from('<H6B',f,24+8*off);im=pg[p][6]
        return adv,bx,by,[r[x:x+w] for r in im[y:y+h]]
    def breve():
        if fmt=='IA4':
            return [[0xa1,0xfd,0x30,0,0x30,0xfd,0xa1],[0x30,0xfd,0xa1,0x30,0xa1,0xfd,0x30],[0,0xa1,0xfd,0xfd,0xfd,0xa1,0],[0,0x30,0xa1,0xa1,0xa1,0x30,0]]
        if fmt=='RGBA8':
            z=empty;e=0xff030303;w=0xffffffff
            return [[e,w,e,z,e,w,e],[e,w,e,z,e,w,e],[z,e,w,w,w,e,z],[z,z,e,e,e,z,z]]
        return [[0x3fff,empty,empty,empty,0x3fff],[0x6fff,0x1fff,empty,0x1fff,0x6fff],[empty,0x4fff,0x6fff,0x4fff,empty]]
    page=blank(w,h);occ=set();oldend=16+215*8;tail=len(f)-0x304;oldlayers=f[oldend:tail-8]
    assert len(oldlayers)%8==0 and f[tail-8:tail]==bytes(8)
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,newpg+1);struct.pack_into('<H',head,12,252)
    met=bytearray(f[16:oldend]);newmet=bytearray();layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+6)
    new_layerstart=oldend+48+len(oldlayers)
    for j,row in enumerate(rows):
        ch,base,mode,donor=row['TR'],row['base'],row['mode'],row['donor'];oy,trim,x,y=map(int,(row['overlay_y'],row['trim'],row['x'],row['y']))
        adv,bx,by,im=glyph(base);gw=len(im[0]);gh=len(im)
        if donor:
            if donor=='breve':mark=breve()
            elif row['rect'].startswith('alpha:'):
                mr=glyph(donor)[3][int(row['rect'][6:]):];coords=[(xx,yy) for yy,z in enumerate(mr) for xx,v in enumerate(z) if alpha(v)]
                X=min(xx for xx,yy in coords);Y=min(yy for xx,yy in coords);X2=max(xx for xx,yy in coords)+1;Y2=max(yy for xx,yy in coords)+1
                mark=[r[X:X2] for r in mr[Y:Y2]]
            else:
                X,Y,X2,Y2=map(int,row['rect'].split());mark=[r[X:X2] for r in glyph(donor)[3][Y:Y2]]
            mw,mh=len(mark[0]),len(mark);assert mw<=gw
        if mode=='overlay':
            assert all(v==empty for r in im[oy:oy+mh] for v in r);paste(im,mark,(gw-mw)//2,oy)
        elif mode=='erase':im[:trim]=blank(gw,trim)
        elif mode=='trim':im=im[trim:];by+=trim
        elif mode in ('above','below'):
            delta=mh+1 if mode=='above' else 0;dst=blank(gw,gh+mh+int(mode=='above'));paste(dst,im,0,delta);paste(dst,mark,(gw-mw)//2,0 if delta else gh);im=dst;by-=delta
        else:raise AssertionError(mode)
        from native_font_inputs import editable
        im=editable(name,row,f,a,fmt,newpg,x,y,adv,bx,by,im)
        assert x+gw<=w and y+len(im)<=h
        rect={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+len(im))};assert not occ&rect;occ|=rect;paste(page,im,x,y)
        off=(new_layerstart+len(layers)-24)//8;newmet+=struct.pack('<IBBH',adv,1,0,off);layers+=struct.pack('<H6B',newpg,x,y,bx,by&255,gw,len(im))
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104]);mapdata[5]=2
    second=[32]*256
    for j,row in enumerate(rows):second[ord(row['TR'])&255]=247+j
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    newc=bytearray(c[:q]);nm=c[8:8+nl].split(b'\0')[0]
    suffix=str(template).encode();assert nm.endswith(suffix);newc[8:8+nl]=(nm[:-len(suffix)]+str(newpg).encode()).ljust(nl,b'\0')
    if pal:
        colors=[empty]+sorted({v for r in page for v in r}-{empty});assert len(colors)<=256
        mp={v:k for k,v in enumerate(colors)};newc[q-520:q-8]=struct.pack('>256H',*(colors+[empty]*(256-len(colors))));page=[[mp[v] for v in r] for r in page]
    raw=bytearray(w*h*(4 if fmt=='RGBA8' else 1))
    for yy,r in enumerate(page):
        for xx,v in enumerate(r):
            if fmt=='RGBA8':
                z=((yy//4)*(w//4)+xx//4)*64+((yy%4)*4+xx%4)*2;b=v.to_bytes(4,'big');raw[z:z+2]=b[:2];raw[z+32:z+34]=b[2:]
            else:raw[((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8]=v
    newc+=raw
    anew=bytearray(a[:12])+b''.join(z[0] for z in pg)+newc;struct.pack_into('<II',anew,4,len(anew)-8,newpg+1)
    return fnew,bytes(anew)
def build():
    rows=list(csv.DictReader((ROOT/'ceviri/native_glifler_more.csv').open(encoding='utf8',newline='')));assert len(rows)==24
    out={}
    for name in NAMES:
        rr=[r for r in rows if r['font']==name];assert [r['TR'] for r in rr]==list('ĞğİıŞş')
        f,a=make(name,rr);out[name+'0.fnc']=f;out[name+'.btf']=a
    return out
