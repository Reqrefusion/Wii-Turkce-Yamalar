"""Add a native Unicode page; do not modify the existing font maps, metrics or atlas chunks."""
from pathlib import Path
import csv,struct,collections,hashlib
ROOT=Path(__file__).resolve().parent.parent
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/RBWP01'
FNC=TEMP/'kaynak/DATA/files/Data/font'
BTF=TEMP/'font-audit/DATA/files/Data/font'
TARGETS=('Chisel_CN','Chisel_CN_O','Techno_HB')
HASHES={
 'Chisel_CN':('e13f17ef9a8a5b4d46f7010ba151c9b9b42975641f03e1efd474a67362ef3298','f1ede5478cf55eca5a522e948cec2696b32c7531edfa5962a7e03824661b3902'),
 'Chisel_CN_O':('179ac22138c20b245baee472b7d5bb4772224d102f8b75851f228d9b4c847ed8','1080975f70c8964ae1ce863ecbfa23a769ec1c79851265fecfb6efe45f985e66'),
 'Techno_HB':('fb62d66d62b7d2ee8789697e7c601adceb746ba628e50d2d912c5a5e42faa9fc','769fbce52dd3de7ef5ca60fde96683c6489d1a598a56ebba6a74a3f1b009a0ce')}
def sha(b):return hashlib.sha256(b).hexdigest()
def decode(b):
    wide=b[:4]==b'FTBG';assert wide or b[:4]==b'FTBX'
    n=struct.unpack_from('<I',b,8)[0];i=12;out=[]
    for _ in range(n):
        t=b[i:i+4];l=struct.unpack_from('<I',b,i+4)[0];c=b[i:i+8+l];i+=l+8
        nl=32 if wide else 16;w,h=struct.unpack_from(('>' if wide else '<')+'II',c,8+nl);q=len(c)-w*h
        assert w%8==h%4==0 and c[q-8:q-4]==b' PIM' and struct.unpack_from('<I',c,q-4)[0]==w*h
        if wide:assert t==b'DXTG' and c[60:64].endswith(b'8I');pal=None
        else:assert t==b'TXET' and c[40:44]==b'P8\0\0' and c[q-528:q-524]==b' LAP';pal=struct.unpack_from('>256H',c,q-520)
        raw=c[q:];im=[[raw[((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8] for x in range(w)] for y in range(h)]
        if pal:im=[[pal[v] for v in r] for r in im]
        out.append((c,w,h,q,nl,pal,im))
    assert i==len(b);return out
def paste(dst,src,x,y):
    for j,r in enumerate(src):dst[y+j][x:x+len(r)]=r
def blank(w,h):return [[0]*w for _ in range(h)]
def make_pair(name,rows):
    f=(FNC/(name+'0.fnc')).read_bytes();a=(BTF/(name+'.btf')).read_bytes();assert (sha(f),sha(a))==HASHES[name]
    assert f[:4]==b'fnc0';n=struct.unpack_from('<H',f,6)[0];assert struct.unpack_from('<II',f,8)==(32,246)
    pg=decode(a);assert len(pg)==n
    lookup=struct.unpack('<256H',f[-512:]);assert all(lookup[c]==c for c in range(32,127))
    def glyph(ch):
        gid=lookup[ord(ch)];adv,l,k,off=struct.unpack_from('<IBBH',f,16+8*(gid-32));assert l==1
        p,x,y,bx,by,w,h=struct.unpack_from('<H6B',f,24+8*off);im=pg[p][6]
        return adv,bx,by,[r[x:x+w] for r in im[y:y+h]]
    def breve():
        if name=='Chisel_CN':
            return [[180,0,0,0,180],[255,100,0,100,255],[0,200,255,200,0]]
        edge=0x6333;outline=0x7666;ink=0xdef7 if name=='Chisel_CN_O' else 0xffff
        return [[edge,outline,0,0,0,outline,edge],[outline,ink,edge,0,edge,ink,outline],[edge,outline,ink,ink,ink,outline,edge],[0,edge,outline,outline,outline,edge,0]]
    w,h=pg[0][1:3];page=blank(w,h);occupied=set()
    oldend=16+215*8;tail=len(f)-0x304;oldlayers=f[oldend:tail-8];assert len(oldlayers)%8==0 and f[tail-8:tail]==bytes(8)
    head=bytearray(f[:16]);struct.pack_into('<H',head,6,n+1);struct.pack_into('<H',head,12,252)
    met=bytearray(f[16:oldend]);newmet=bytearray();layers=bytearray()
    for j in range(215):
        o=struct.unpack_from('<H',met,j*8+6)[0];struct.pack_into('<H',met,j*8+6,o+6)
    new_layerstart=oldend+48+len(oldlayers)
    for j,row in enumerate(rows):
        ch,base,mode,donor=row['TR'],row['base'],row['mode'],row['donor'];oy,trim,x,y=map(int,(row['overlay_y'],row['trim'],row['x'],row['y']))
        adv,bx,by,im=glyph(base);gw=len(im[0]);gh=len(im)
        if donor:
            if donor=='breve':mark=breve()
            else:
                X,Y,X2,Y2=map(int,row['rect'].split());mark=[r[X:X2] for r in glyph(donor)[3][Y:Y2]]
            assert mark and any(v for r in mark for v in r) and len(mark[0])<=gw
            mw,mh=len(mark[0]),len(mark)
        if mode=='overlay':
            assert all(not v for r in im[oy:oy+mh] for v in r);paste(im,mark,(gw-mw)//2,oy)
        elif mode=='erase':
            assert trim and not donor;im[:trim]=blank(gw,trim)
        elif mode=='identity':assert not trim and not donor
        elif mode=='trim':assert trim and not donor;im=im[trim:];by+=trim
        elif mode in ('above','below'):
            delta=mh+1 if mode=='above' else 0
            dst=blank(gw,gh+mh+int(mode=='above'));paste(dst,im,0,delta)
            paste(dst,mark,(gw-mw)//2,0 if delta else gh);im=dst;by-=delta
        else:raise AssertionError(mode)
        from native_font_inputs import editable
        im=editable(name,row,f,a,'I8' if name=='Chisel_CN' else 'P8',n,x,y,adv,bx,by,im)
        assert any(v for r in im for v in r);assert x+gw<=w and y+len(im)<=h
        rect={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+len(im))};assert not occupied&rect;occupied|=rect;paste(page,im,x,y)
        off=(new_layerstart+len(layers)-24)//8;newmet+=struct.pack('<IBBH',adv,1,0,off);layers+=struct.pack('<H6B',n,x,y,bx,by&255,gw,len(im))
    mapdata=bytearray(f[tail:]);assert struct.unpack_from('<I',mapdata)[0]==1 and not any(mapdata[4:0x104]);mapdata[5]=2
    second=[32]*256
    for j,row in enumerate(rows):second[ord(row['TR'])&255]=247+j
    fnew=bytes(head+met+newmet+oldlayers+layers+bytes(8)+mapdata+struct.pack('<256H',*second))
    c,w,h,q,nl,pal,_=pg[0];newc=bytearray(c[:q]);nm=c[8:8+nl].split(b'\0')[0];assert nm.endswith(b'0')
    newc[8:8+nl]=(nm[:-1]+str(n).encode()).ljust(nl,b'\0')
    if pal:
        colors=[0]+sorted({v for r in page for v in r}-{0});assert len(colors)<=256
        mapped={v:k for k,v in enumerate(colors)};newc[q-520:q-8]=struct.pack('>256H',*(colors+[0]*(256-len(colors))))
        page=[[mapped[v] for v in r] for r in page]
    raw=bytearray(w*h)
    for yy,row in enumerate(page):
        for xx,v in enumerate(row):raw[((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8]=v
    newc+=raw
    anew=bytearray(a[:12])+b''.join(z[0] for z in pg)+newc;struct.pack_into('<II',anew,4,len(anew)-8,n+1)
    return fnew,bytes(anew),page
def build():
    rows=list(csv.DictReader((ROOT/'ceviri/native_glifler.csv').open(encoding='utf8',newline='')));assert len(rows)==18
    out={}
    for name in TARGETS:
        rr=[r for r in rows if r['font']==name];assert [r['TR'] for r in rr]==list('ĞğİıŞş')
        f,a,_=make_pair(name,rr);out[name+'0.fnc']=f;out[name+'.btf']=a
    return out
