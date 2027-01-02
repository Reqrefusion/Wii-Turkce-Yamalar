"""English HOME prompt strings and bitmap labels; RFNT uses the repository's verified SDK-font codec."""
import csv,io,hashlib,struct,sys
from pathlib import Path
from PIL import Image
from PIL import ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx
FONT_HASH='fe2e0d0e83b588f01a682dea0fa880934642712ec78823c98f49d07037ece6cb'
def sha(data):return hashlib.sha256(data).hexdigest()
def check(cond,msg):
    if not cond:raise ValueError(msg)
def u32(data,o):return struct.unpack_from('>I',data,o)[0]
def align(x,n=32):return (x+n-1)//n*n
def cmap_correct(data):
    # Nintendo CMAP scan: count u16, ardından (Unicode, glyph) çiftleri.
    out={}; blocks=[]; pos=16
    for _ in range(struct.unpack_from('>H',data,14)[0]):
        typ=data[pos:pos+4]; size=u32(data,pos+4);check(size>=8 and pos+size<=len(data),'RFNT blok sınırı')
        blocks.append((typ,pos,size))
        if typ==b'CMAP':
            lo,hi,method,_=struct.unpack_from('>HHHH',data,pos+8)
            if method==1:
                for i in range(hi-lo+1):
                    gid=struct.unpack_from('>H',data,pos+20+i*2)[0]
                    if gid!=65535:out[lo+i]=gid
            elif method==2:
                count=struct.unpack_from('>H',data,pos+20)[0]
                check(22+4*count<=size,'RFNT scan sınırı')
                for i in range(count):
                    code,gid=struct.unpack_from('>HH',data,pos+22+i*4)
                    check(code not in out,'RFNT çapraz tekrar')
                    out[code]=gid
            else:raise ValueError('Beklenmeyen CMAP yöntemi')
        pos+=size
    check(pos==len(data),'RFNT son sınır')
    return out,blocks
def font_patch(data,needed,generated=False):
    check(sha(data)==FONT_HASH,'Font SHA değişti')
    old,blocks=cmap_correct(data); f=gfx.Font(data);f.cmap=old.copy()
    additions=sorted(set(needed)-set(map(chr,old))-set('\r\n'))
    check(set(additions)<=set('öğış') and len(additions)<=4,'Font yeni glif sınırı')
    if not additions:return data
    c=next(o for t,o,n in blocks if t==b'CWDH'); end=struct.unpack_from('>H',data,c+10)[0]
    check(end==107 and max(old.values())==end and f.per*f.sheets==112,'Font glif sınırı')
    newpairs=[];newmetrics=bytearray()
    saved=None
    if not generated:
        from home_assets import rfnt_masks
        saved=rfnt_masks(data,additions)
    for i,ch in enumerate(additions):
        src={'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch]; gid=f.gid(src); mat=f.matris(gid)
        if saved is not None:mat=saved[ch]
        else:
            if ch=='ö':
                # Aynı fontun ü harfinde bulunan çift noktayı o gövdesine aktar.
                ub=f.matris(f.gid('u')); uu=f.matris(f.gid('ü'))
                top=gfx.bbox(ub)[1]
                dots=[[v if y<top else 0 for v in row] for y,row in enumerate(uu)]
                dots=gfx.kirp(dots,gfx.bbox(dots))
                mat=gfx.nokta_ekle(mat,dots,f)
            elif ch=='ğ':
                bb=gfx.bbox(mat);mat=gfx.breve_ekle(mat,gfx.breve(max(5,round((bb[2]-bb[0]+1)*.5)),max(3,round(f.ch*.115))),f)
            elif ch=='ı':mat=gfx.noktasiz(mat,f)
            else:mat=gfx.cengel_ekle(mat,gfx.sentetik_cengel(f),f)
        ng=end+1+i
        check(any(map(any,mat)),f'Boş glif: {ch}')
        f.matris_yaz(ng,mat);newmetrics+=struct.pack('>bBB',*f.metrik(gid));newpairs.append((ord(ch),ng))
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex
    # Yeni metrikler ve scan kayıtları eklenirken eski eşlemeler ve glifler korunur.
    cwdh=next((o,n) for t,o,n in blocks if t==b'CWDH')
    maps=[(o,n) for t,o,n in blocks if t==b'CMAP']
    co,cn=cwdh; mo,mn=maps[0]; so,sn=maps[1]
    check(co+cn==mo and mo+mn==so and so+sn==len(data),'Beklenmeyen RFNT yerleşimi')
    cb=bytearray(f.f[co:co+cn])+newmetrics
    cb+=b'\0'*(align(len(cb),4)-len(cb))
    struct.pack_into('>I',cb,4,len(cb));struct.pack_into('>H',cb,10,end+len(newpairs))
    mb=bytearray(data[mo:mo+mn])
    sb=bytearray(data[so:so+sn]); count=struct.unpack_from('>H',sb,20)[0]
    pairs=[struct.unpack_from('>HH',sb,22+i*4) for i in range(count)]
    sb=sb[:20]+struct.pack('>H',count+len(newpairs))+b''.join(struct.pack('>HH',*x) for x in sorted(pairs+newpairs))
    sb+=b'\0'*(align(len(sb),4)-len(sb));struct.pack_into('>I',sb,4,len(sb))
    head=bytearray(f.f[:co]);struct.pack_into('>I',head,40,co+len(cb)+8)
    struct.pack_into('>I',mb,16,co+len(cb)+len(mb)+8)
    out=head+cb+mb+sb;struct.pack_into('>I',out,8,len(out))
    actual,_=cmap_correct(out)
    check(all(actual[k]==v for k,v in old.items()) and set(needed)<=set(map(chr,actual))|set('\r\n'),'Font kapsama veya eski glif kaybı')
    return bytes(out)
def u8_patch(data,needed,generated=False):
    check(data[:4]==b'\x55\xaa\x38\x2d','U8 magic')
    root=u32(data,4); count=u32(data,root+8); names=root+count*12
    entries=[]
    for i in range(count):
        o=root+i*12;t,p,n=struct.unpack_from('>III',data,o)
        if not t>>24:
            check(p+n<=len(data),'U8 kayıt sınırı')
            entries.append((i,p,n))
    fonts=[(i,p,n) for i,p,n in entries if data[p:p+4]==b'RFNT']
    check(len(fonts)==1,'U8 font adedi')
    i,p,n=fonts[0];new=font_patch(data[p:p+n],needed,generated=generated);growth=align(len(new))-align(n)
    check(growth>=0,'U8 boyut küçüldü')
    end=p+align(n);check(not any(data[p+n:end]),'U8 padding sıfır değil')
    out=bytearray(data[:p]+new+b'\0'*(align(len(new))-len(new))+data[end:])
    for j,off,ln in entries:
        if j==i:struct.pack_into('>I',out,root+j*12+8,len(new))
        elif off>=end:struct.pack_into('>I',out,root+j*12+4,off+growth)
        else:check(off+ln<=p,'U8 çakışan kayıt')
    return bytes(out)

def decode(tpl):
    h,w,fmt,off=struct.unpack_from('>HHII',tpl,20)
    assert fmt==0 and len(tpl)==off+w*h//2
    out=Image.new('L',(w,h));px=out.load();p=off
    for y in range(0,h,8):
        for x in range(0,w,8):
            for yy in range(8):
                for xx in range(0,8,2):
                    q=tpl[p];p+=1;px[x+xx,y+yy]=(q>>4)*17;px[x+xx+1,y+yy]=(q&15)*17
    return out
def render(tpl,tr):
    old=decode(tpl);w,h=old.size;box=old.getbbox();assert box
    x0,y0,x1,y1=box;maxw=w-2;maxh=min(h,y1-y0+2);font=None
    for size in range(maxh+10,7,-1):
        ft=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/segoeui.ttf'),size);bb=ft.getbbox(tr)
        if bb[2]-bb[0]<=maxw and bb[3]-bb[1]<=maxh:font=ft;break
    assert font
    bb=font.getbbox(tr);tw,th=bb[2]-bb[0],bb[3]-bb[1]
    x=x0 if x0<4 else (w-tw)//2;y=max(0,min(h-th,(y0+y1-th)//2))
    im=Image.new('L',(w,h));ImageDraw.Draw(im).text((x-bb[0],y-bb[1]),tr,font=font,fill=255)
    px=im.load();off=struct.unpack_from('>I',tpl,28)[0];coded=bytearray(tpl[:off])
    for yy in range(0,h,8):
        for xx in range(0,w,8):
            for v in range(8):
                for u in range(0,8,2):
                    coded.append(((px[xx+u,yy+v]+8)//17<<4)|((px[xx+u+1,yy+v]+8)//17))
    assert len(coded)==len(tpl) and decode(coded).getbbox() and bytes(coded)!=tpl
    return bytes(coded)

import json
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RQ8E08/home/files'
def inventory():
 return json.loads((ROOT/'ceviri/home_sources.json').read_text(encoding='utf-8'))
def strings():
 return list(csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
def labels():
 return list(csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig')))
def rows(data):
 assert data[:2]==b'\xfe\xff'
 return list(csv.reader(io.StringIO(data[2:].decode('utf-16be'),newline=''),delimiter='\t'))
def csv_update(path,b):
 rr=rows(b);text=b[2:].decode('utf-16be');spec=[r for r in strings() if r['path']==path]
 assert len(spec)==len(rr)
 for r,row in zip(spec,rr):
  assert row[1]==r['EN'];en,tr=r['EN'],r['TR'];assert en.count('\r\n')==tr.count('\r\n')
  needle='"'+en+'"';assert needle in text;text=text.replace(needle,'"'+tr+'"',1);row[1]=tr
 out=b'\xfe\xff'+text.encode('utf-16be');assert rows(out)==rr
 return out
def decode8(tpl):
 h,w,fmt,off=struct.unpack_from('>HHII',tpl,20);assert fmt==1
 im=Image.new('L',(w,h));px=im.load();pos=off
 for y in range(0,h,4):
  for x in range(0,w,8):
   for dy in range(4):
    for dx in range(8):
     v=tpl[pos];pos+=1
     if x+dx<w and y+dy<h:px[x+dx,y+dy]=v
 assert pos==len(tpl)
 return im
def render8(tpl,tr):
 orig=decode8(tpl);w,h=orig.size;x0,y0,x1,y1=orig.getbbox()
 for size in range(y1-y0+12,7,-1):
  font=ImageFont.truetype(str(Path.home().drive+'/Windows/Fonts/segoeui.ttf'),size);bb=font.getbbox(tr)
  if bb[2]-bb[0]<=w-4 and bb[3]-bb[1]<=y1-y0+2:break
 else:raise ValueError('I8 text overflow')
 im=Image.new('L',(w,h));tw,th=bb[2]-bb[0],bb[3]-bb[1]
 x=x0 if x0<6 else (w-tw)//2;y=max(0,min(h-th,(y0+y1-th)//2));ImageDraw.Draw(im).text((x-bb[0],y-bb[1]),tr,font=font,fill=255)
 px=im.load();pos=u32(tpl,28);out=bytearray(tpl)
 for yy in range(0,h,4):
  for xx in range(0,w,8):
   for dy in range(4):
    for dx in range(8):
     if xx+dx<w and yy+dy<h:out[pos]=px[xx+dx,yy+dy]
     pos+=1
 assert len(out)==len(tpl) and decode8(out).getbbox() and out!=tpl
 return bytes(out)
def arc_update(path,b,generated=False):
 spec={r['member']:r for r in labels() if r['path']==path};root=u32(b,4);cnt=u32(b,root+8);names=root+cnt*12;out=bytearray(b);found=set()
 for i in range(1,cnt):
  t,o,n=struct.unpack_from('>III',b,root+12*i)
  if t>>24:continue
  pos=names+(t&0xffffff);name=b[pos:b.index(0,pos)].decode('ascii')
  if name not in spec:continue
  r=spec[name];raw=b[o:o+n];assert sha(raw)==r['sha'];fmt=u32(raw,24)
  if generated:out[o:o+n]=(render if fmt==0 else render8)(raw,r['TR'])
  else:
   from home_assets import build_label
   out[o:o+n]=build_label(raw,r)
  found.add(name)
 assert found==spec.keys()
 if path.endswith('homeBtn_ENG.arc'):
  # arşiv büyürse oyun açılışta kararıyor: harfler boş kalan aksanlı hücrelere konur
  import home_harf
  out=home_harf.arsiv_koy(bytes(out),set(''.join(r['TR'] for r in strings())))[0];assert len(out)==len(b)
 return bytes(out)
def build_home(check=False):
 for path,digest in inventory().items():
  b=(SOURCE/path).read_bytes();assert sha(b)==digest
  out=csv_update(path,b) if path.endswith('.csv') else arc_update(path,b)
  dst=ROOT/'yama/riivolution/RQ8E08/files'/path
  if check:assert dst.read_bytes()==out,path
  else:dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(out)
