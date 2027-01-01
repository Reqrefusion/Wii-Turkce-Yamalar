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
def font_patch(data,needed):
    check(sha(data)==FONT_HASH,'Font SHA değişti')
    old,blocks=cmap_correct(data); f=gfx.Font(data);f.cmap=old.copy()
    additions=sorted(set(needed)-set(map(chr,old))-set('\r\n'))
    check(set(additions)<=set('öğış') and len(additions)<=4,'Font yeni glif sınırı')
    if not additions:return data
    c=next(o for t,o,n in blocks if t==b'CWDH'); end=struct.unpack_from('>H',data,c+10)[0]
    check(end==107 and max(old.values())==end and f.per*f.sheets==112,'Font glif sınırı')
    newpairs=[];newmetrics=bytearray()
    for i,ch in enumerate(additions):
        src={'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch]; gid=f.gid(src); mat=f.matris(gid)
        from native_varliklar import rfnt
        mat,r=rfnt(data,ch);assert r['donor_gid']==gid and r['metric']==list(f.metrik(gid))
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
def u8_patch(data,needed):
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
    i,p,n=fonts[0];new=font_patch(data[p:p+n],needed);growth=align(len(new))-align(n)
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
    from native_varliklar import label
    old=decode(tpl);w,h=old.size;mask,r=label(tpl,tr);x,y,X,Y=r['box'];assert mask.size==(X-x,Y-y)
    im=old.copy();im.paste(mask.point(lambda v:v*17),(x,y))
    px=im.load();off=struct.unpack_from('>I',tpl,28)[0];coded=bytearray(tpl[:off])
    for yy in range(0,h,8):
        for xx in range(0,w,8):
            for v in range(8):
                for u in range(0,8,2):
                    coded.append(((px[xx+u,yy+v]+8)//17<<4)|((px[xx+u+1,yy+v]+8)//17))
    assert len(coded)==len(tpl) and decode(coded).getbbox() and bytes(coded)!=tpl
    return bytes(coded)

SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SJTP41/kaynak/DATA/files'
HASHES={'HomeButton2/home.csv':'670d37a7857c66f677580793bf561a6c42e1fe52c7577847a24d49e648d9a664', 'HomeButton2/home_nosave.csv':'a444566ceac3d53622821c73d02e7f169047d1407c8f21650e9d254cd6bea482','HomeButton2/homeBtn_ENG.arc':'9e792bc11935e79cb94a7d036e00225ac911e33f8c213409d2d2b02e624df6c2','WiiFontEU.brfnt':'d3b73c2e8eec6b37da7fbac0716692708761624f5af122476b09d6826b37fc8a'}
def strings():
 with (ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def labels():
 with (ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(b):
 assert b[:2] in (b'\xfe\xff',b'\xff\xfe')
 return list(csv.reader(io.StringIO(b.decode('utf-16'),newline=''),delimiter='\t'))
def csv_update(path,b):
 rr=table(b);spec=[r for r in strings() if r['path']==path];text=b.decode('utf-16');assert len(rr)==len(spec)==4
 for i,(row,r) in enumerate(zip(rr,spec)):
  assert row[1]==r['EN'] and str(i)==r['idx'] and r['EN'].count('\r\n')==r['TR'].count('\r\n') and r['EN'].count('①')==r['TR'].count('①') and r['EN'].count('②')==r['TR'].count('②')
  needle='"'+r['EN']+'"';assert needle in text;text=text.replace(needle,'"'+r['TR']+'"',1);row[1]=r['TR']
 out=b[:2]+text.encode('utf-16-be' if b[:2]==b'\xfe\xff' else 'utf-16-le');assert table(out)==rr
 return out
def arc_update(b):
 spec={r['member']:r for r in labels()};assert len(spec)==14
 root=u32(b,4);cnt=u32(b,root+8);names=root+cnt*12;out=bytearray(b);found=set()
 for i in range(1,cnt):
  t,o,n=struct.unpack_from('>III',b,root+12*i)
  if t>>24:continue
  pos=names+(t&0xffffff);name=b[pos:b.index(0,pos)].decode('ascii')
  if name not in spec:continue
  r=spec[name];raw=b[o:o+n];assert sha(raw)==r['sha'] and u32(raw,24)==0;out[o:o+n]=render(raw,r['TR']);found.add(name)
 assert found==spec.keys()
 return u8_patch(bytes(out),''.join(r['TR'] for r in strings()))
def standalone(b):
    from native_varliklar import rfnt
    f=gfx.Font(b);used=set(map(chr,f.cmap));missing=[c for c in gfx.TAM_HEDEFLER if ord(c) not in f.cmap]
    assert len(missing)==6
    masks={c:rfnt(b,c) for c in missing};removed=set(masks[missing[0]][1]['removed_codes'])
    if removed:
        assert len(removed)==6
        used-=set(map(chr,removed));start=None
    else:f,start=gfx._extend_cells(f,len(missing))
    targets={}
    for i,c in enumerate(missing):
        mat,r=masks[c];dg=r['gid'];donor=f.gid(gfx.TAM_KAYNAK[c]);assert (start is None or dg==start+i) and r['donor_gid']==donor and r['metric']==list(f.metrik(donor))
        f.metrik_yaz(dg,tuple(r['metric']));gfx.write_planes(f,dg,[mat]);targets[ord(c)]=dg
    gfx.cmap_ekle(f,targets,used)
    assert set(map(ord,used))<=set(f.cmap)
    f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f
    return bytes(f.arc)
def build():
 result={}
 for path,digest in HASHES.items():
  b=(SOURCE/path).read_bytes();assert sha(b)==digest
  if path.endswith('.csv'):result[path]=csv_update(path,b)
  elif path.endswith('.arc'):result[path]=arc_update(b)
  else:
   result[path]=standalone(b)
 return result
