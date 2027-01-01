"""HOME source files resolved only from this game; native codec is game-local."""
import csv,io,struct,hashlib
from pathlib import Path
from rcf_codec import G as ROOT
from home_source import NAMES,source
PREFIX='homebutton/'
def be(b,o):return struct.unpack_from('>I',b,o)[0]

def homecheck(path,old,new,hrs,labels):
    name=Path(path).name
    if name.endswith('.csv'):
        a=list(csv.reader(io.StringIO(old[2:].decode('utf-16be'),newline=''),delimiter='\t'))
        b=list(csv.reader(io.StringIO(new[2:].decode('utf-16be'),newline=''),delimiter='\t'))
        assert len(a)==len(b)==4
        for org,tr,row in zip(a,b,[x for x in hrs if x['dosya']==name]):
            assert org==[row[k] for k in ('JA','EN','DE','FR','ES','IT','NL')]
            assert tr==org[:1]+[row['TR']]+org[2:]
    else:
        def u8(b):
            assert b[:4]==bytes.fromhex('55aa382d');off=be(b,4);n=be(b,off+8);pool=off+n*12;out={}
            for i in range(1,n):
                t,o,l=struct.unpack_from('>III',b,off+12*i)
                if t>>24:continue
                at=pool+(t&0xffffff);out[b[at:b.index(0,at)].decode('ascii')]=b[o:o+l]
            return out
        def cmap(b):
            out={};at=16;n=struct.unpack_from('>H',b,14)[0]
            for i in range(n):
                size=be(b,at+4)
                if b[at:at+4]==b'CMAP':
                    lo,hi,mode,_=struct.unpack_from('>HHHH',b,at+8)
                    if mode==1:
                        for j in range(hi-lo+1):
                            gid=struct.unpack_from('>H',b,at+20+j*2)[0]
                            if gid!=65535:out[lo+j]=gid
                    elif mode==2:
                        count=struct.unpack_from('>H',b,at+20)[0]
                        for j in range(count):
                            code,gid=struct.unpack_from('>HH',b,at+22+j*4);out[code]=gid
                    else:raise AssertionError(mode)
                at+=size
            assert at==len(b);return out
        a,b=u8(old),u8(new);assert a.keys()==b.keys();font=next(k for k in a if a[k][:4]==b'RFNT')
        assert {k for k in a if a[k]!=b[k]}==labels|{font}
        aa,bb=cmap(a[font]),cmap(b[font]);assert all(bb[k]==v for k,v in aa.items())
        assert set(ord(c) for row in hrs for c in row['TR'] if c not in '\r\n')<=set(bb)
        for k in labels:assert a[k][:64]==b[k][:64] and len(a[k])==len(b[k])
        import home
        assert home.archive(old)==new
        import home as h
        fa,fb=h.gfx.Font(a[font]),h.gfx.Font(b[font]);fa.cmap=aa;fb.cmap=bb
        assert all(fa.metrik(g)==fb.metrik(g) and fa.matris(g)==fb.matris(g) for g in set(aa.values()))

def validate_home(patchroot,nodes):
    hrs=list(csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
    labels={r['dosya'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    assert len(hrs)==8 and len(labels)==14
    assert set(nodes)=={'/'+PREFIX+n for n in NAMES}
    for name in NAMES:
        path=PREFIX+name
        assert nodes['/'+path]=='RQJE7D/files/'+path
        old=source(name,allow_extract=False);new=(patchroot/nodes['/'+path]).read_bytes();assert old!=new
        homecheck(path,old,new,hrs,labels)
    print('HOME HATA 0: 8 English prompts,14 native labels, source RFNT mappings preserved; other locales and members exact.')

def build_home(patchroot):
    import home
    for name in NAMES:
        old=source(name)
        new=home.csv_patch(name,old) if name.endswith('.csv') else home.archive(old)
        dst=patchroot/'RQJE7D/files'/PREFIX/name
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists() or dst.read_bytes()!=new:dst.write_bytes(new)
    return sorted(PREFIX+n for n in NAMES)
