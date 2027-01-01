"""English HOME prompt strings and bitmap labels; RFNT uses the repository's verified SDK-font codec."""
import csv,io,hashlib,struct,sys
from pathlib import Path
from PIL import Image
import grafik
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
    for i,ch in enumerate(additions):
        src={'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch]; gid=f.gid(src); mat=f.matris(gid)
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
    if not generated:
        from font_varliklari import rfnt_apply
        return rfnt_apply(data,bytes(out),"HOME")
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

def csv_patch(name,data):
    rowfile=ROOT/'ceviri/home.csv'
    rows=[x for x in csv.DictReader(rowfile.open(encoding='utf-8-sig',newline='')) if x['dosya']==name]
    assert data[:2]==b'\xfe\xff'
    text=data[2:].decode('utf-16be');source=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'))
    assert len(source)==len(rows)==4
    for row,org in zip(rows,source):
        assert [row[k] for k in ('JA','EN','DE','FR','ES','IT','NL','CHN','TW','KOR')]==org
        tr=row['TR'];en=row['EN']
        assert all(en.count(c)==tr.count(c) for c in ('\r','\n','①','②'))
        org[1]=tr
    # Original uses quoted tab-delimited fields, including embedded CRLF.
    buf=io.StringIO(newline='');w=csv.writer(buf,delimiter='\t',quoting=csv.QUOTE_ALL,lineterminator='\r\n');w.writerows(source)
    return b'\xfe\xff'+buf.getvalue().encode('utf-16be')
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
def render(tpl,tr,font,generated=False):
    if not generated:
        from font_varliklari import apply_home_label
        return apply_home_label(tpl,tr)
    old=decode(tpl);w,h=old.size;box=old.getbbox();assert box
    im=grafik.render(tr,font);ratio=min((w-2)/im.width,(box[3]-box[1]+2)/im.height)
    im=im.resize((max(1,round(im.width*ratio)),max(1,round(im.height*ratio))),Image.Resampling.LANCZOS)
    x=0 if box[0]<4 else (w-im.width)//2;y=max(0,(box[1]+box[3]-im.height)//2)
    canvas=Image.new('L',(w,h));canvas.paste(im,(x,y));px=canvas.load()
    off=struct.unpack_from('>I',tpl,28)[0];coded=bytearray(tpl[:off])
    for yy in range(0,h,8):
        for xx in range(0,w,8):
            for v in range(8):
                for u in range(0,8,2):
                    coded.append(((px[xx+u,yy+v]+8)//17<<4)|((px[xx+u+1,yy+v]+8)//17))
    assert len(coded)==len(tpl) and decode(coded).getbbox()
    return bytes(coded)
def graphics(data,font):
    labels={r['dosya']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    root=u32(data,4);cnt=u32(data,root+8);names=root+12*cnt;out=bytearray(data);found=set()
    for i in range(1,cnt):
        t,o,n=struct.unpack_from('>III',data,root+i*12)
        if t>>24:continue
        pos=names+(t&0xffffff);name=data[pos:data.index(0,pos)].decode('ascii')
        if name not in labels:continue
        assert name not in found;found.add(name)
        out[o:o+n]=render(data[o:o+n],labels[name],font)
    assert found==labels.keys()
    return bytes(out)
def archive(data,font):
    text=''.join(r['TR'] for r in csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
    return u8_patch(graphics(data,font),text)
