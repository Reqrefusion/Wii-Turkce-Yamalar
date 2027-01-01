"""RBBP99 PAL HOME kontrol metni: yalnız doğrulanmış DIG grubu 16.
Ana oyunun sprite tabanlı metinleri bu kısmi yamanın kapsamında değildir.
"""
from pathlib import Path
import argparse,csv,hashlib,io,os,struct,sys,tempfile
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as gfx

HASHES={
'cddata.dig':'eb7f046589f68151a623c773f5155595545da493dc1c645ae060f3d307bc4d74',
'cddata3.dig':'bdb6976eb5c401d6b7d29350ee0d9e86c2720a7335779580155b9295468221ba',
'cddata6.dig':'da48c3662eb7978836be49f3f5a3613b3eee0f90933c2c3db11ff08ae4255aa8',
'cddata9.dig':'769079804113a94293db2fbd62dda505a0a1d6b36927ca0d0aeec4d1daa11245',
'cddata12.dig':'2721fe8d630f3ee40080ceaefd04f959bda6b3176b47e73931460eae878289be',
}
FONT_HASH='fe2e0d0e83b588f01a682dea0fa880934642712ec78823c98f49d07037ece6cb'
TEXT_HASH='8a0bc17e6dd252a623b9ba5d89ab32e56c795d6f49fea29e2da65f2fd6b0af9c'
DEFAULT_SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RBBP99/digscan/DATA/files'

def sha(data): return hashlib.sha256(data).hexdigest()
def check(cond,msg):
    if not cond: raise ValueError(msg)
def u32(data,o): return struct.unpack_from('>I',data,o)[0]
def align(x,n=32): return (x+n-1)//n*n
def rows_of(data):
    check(data[:2]==b'\xfe\xff','UTF16BE BOM yok')
    return [r for r in csv.reader(io.StringIO(data[2:].decode('utf-16be'),newline=''),delimiter='\t') if r]
def source_rows():
    with (ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    check(len(rows)==4 and [r['anahtar'] for r in rows]==list(map(str,range(4))),'CSV anahtar farkı')
    return rows
def text_patch(data,rows):
    check(sha(data)==TEXT_HASH,'Metin SHA değişti')
    orig=rows_of(data)
    s=data[2:].decode('utf-16be')
    for r,org in zip(rows,orig):
        check([r[k] for k in ('JA','EN','DE','FR','ES','IT','NL')]==org,'CSV kaynak sütunları değişti')
        en,tr=r['EN'],r['TR']
        check(en and tr and all(tr.count(c)==en.count(c) for c in ('\r','\n','①','②')) and not any(c in tr for c in ('\x00','"','\t')),'Kontrol kodu farkı')
        needle='"'+en+'"'
        check(s.count(needle)==1,'Kaynak tekil değil')
        s=s.replace(needle,'"'+tr+'"',1)
    out=b'\xfe\xff'+s.encode('utf-16be')
    check(rows_of(out)==[[r[k] for k in ('JA','TR','DE','FR','ES','IT','NL')] for r in rows],'Çıktı metni doğrulanamadı')
    return out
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
        ng=end+1+i
        from sdk_assets import glyph
        mat=glyph(data,f,ch,gid,ng)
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
def archive_patch(data,rows,graphics=False):
    group,size,count,zero=struct.unpack_from('>4I',data,16*16)
    start,end=group*2048,(group+size)*2048
    check(count==9 and zero==0 and end<=len(data),'DIG grup sınırı')
    src=data[start:end]; head=bytearray(src[:align(16*count)])
    items=[]
    base=u32(src,0)
    check(base in (0,12288,24576,36864,49152),'DIG dil grubu kimliği')
    for j in range(count):
        typ,n,o,z=struct.unpack_from('>4I',src,j*16)
        check(typ==base+j and z==0 and o+n<=len(src),'DIG iç girdi sınırı')
        items.append((o,n,src[o:o+n]))
    trs=''.join(r['TR'] for r in rows)
    out=bytearray(head)
    prev=align(16*count)
    for j,(off,n,b) in enumerate(items):
        check(off>=prev and not any(src[prev:off]),'DIG padding/çakışma')
        if j in (0,8):
            if graphics:
                import grafik_yama
                b=grafik_yama.patch_u8(b)
            b=u8_patch(b,trs)
        if j==3:b=text_patch(b,rows)
        if j==5 and graphics:
            import strap
            b=strap.patch_strap(b)
        newoff=align(len(out));out+=b'\0'*(newoff-len(out))+b
        struct.pack_into('>II',out,j*16+4,len(b),newoff)
        prev=off+n
    check(not any(src[prev:]),'DIG son padding dolu')
    check(len(out)<=len(src),'DIG sektör kapasitesi aşıldı')
    out+=b'\0'*(len(src)-len(out))
    return data[:start]+bytes(out)+data[end:]
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='tmp-',suffix='.tmp',delete=False) as f:
        f.write(data);tmp=Path(f.name)
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--kaynak',type=Path,default=DEFAULT_SRC)
    ap.add_argument('--hedef',type=Path,default=ROOT/'yama/riivolution')
    ap.add_argument('--tam',action='store_true',help='Tam arşiv yaması (yaklaşık 900 MB); varsayılan sektör yaması')
    args=ap.parse_args();rows=source_rows();patches=[]
    # Tüm kaynakları önceden doğrula. Başka mevcut dosyaları silme.
    for name,expected in HASHES.items():
        data=(args.kaynak/name).read_bytes()
        check(sha(data)==expected,'DIG SHA değişti: '+name)
        archive_patch(data,rows)
    for name,expected in HASHES.items():
        data=(args.kaynak/name).read_bytes();check(sha(data)==expected,'DIG ikinci SHA farkı')
        out=archive_patch(data,rows)
        check(len(out)==len(data),'DIG toplam boyut farkı')
        if args.tam:
            target=args.hedef/'RBBP99/files'/name
            atomic(target,out)
            patches.append(f'    <file disc="/{escape(name)}" external="RBBP99/files/{escape(name)}" />')
        else:
            sector,count=struct.unpack_from('>2I',data,16*16)
            start,length=sector*2048,count*2048
            check(data[:start]==out[:start] and data[start+length:]==out[start+length:],'DIG grup dışı fark')
            target=args.hedef/'RBBP99/files'/(name+'.group16')
            atomic(target,out[start:start+length])
            patches.append(f'    <file disc="/{escape(name)}" external="RBBP99/files/{escape(name)}.group16" offset="0x{start:x}" length="0x{length:x}" resize="false" />')
        print(name,len(out),sha(out),'patch',target.stat().st_size)
    xml="""<?xml version="1.0" encoding="UTF-8"?>
<wiidisc version="1" root="/riivolution">
  <id game="RBBP" developer="99" />
  <options><section name="Bomberman Land Wii"><option name="Türkçe HOME menüsü (kısmi)" id="home_tr" default="1"><choice name="Açık"><patch id="home_patch" /></choice></option></section></options>
  <patch id="home_patch">
""" + '\n'.join(patches)+'\n</patch>\n</wiidisc>\n'
    atomic(args.hedef/'RBBP99.xml',xml.encode('utf-8'))
if __name__=='__main__':main()
