"""HOME SDK source files verified separately; exact native RIAP52 source bytes reused as a codec baseline."""
import csv,io,struct,hashlib
from pathlib import Path
from edb_codec import ROOT,S
BASE=S.parent.parent/'home/DATA/files/HomeButton2'
PREFIX='HomeButton2/'
NAMES={'home.csv':'670d37a7857c66f677580793bf561a6c42e1fe52c7577847a24d49e648d9a664','home_nosave.csv':'c1add6f75385a4464b272dda1314cc5e3ba8fa7c2a2ecb6f83eac975bd270bf5','homeBtn_ENG.arc':'9e792bc11935e79cb94a7d036e00225ac911e33f8c213409d2d2b02e624df6c2'}
def be(b,o):return struct.unpack_from('>I',b,o)[0]
def source(name):
    v=(BASE/name).read_bytes()
    assert hashlib.sha256(v).hexdigest()==NAMES[name]
    return v

def homecheck(path,old,new,hrs,labels):
    name=Path(path).name
    if name.endswith('.csv'):
        a=list(csv.reader(io.StringIO(old[2:].decode('utf-16be'),newline=''),delimiter='\t'))
        b=list(csv.reader(io.StringIO(new[2:].decode('utf-16be'),newline=''),delimiter='\t'))
        assert len(a)==len(b)==4
        for org,tr,row in zip(a,b,[x for x in hrs if x['dosya']==name]):
            assert org==[row[k] for k in ('JA','EN','DE','FR','ES','IT','NL','CHN','TW','KOR')]
            assert tr==org[:1]+[row['TR']]+org[2:]
    else:
        from home_work import verify_native,generated
        if not generated():verify_native(old,new,path)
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
        # Confirm every original metric and native glyph pixel survives unchanged.
        import home
        fa,fb=home.gfx.Font(a[font]),home.gfx.Font(b[font]);fa.cmap=aa;fb.cmap=bb
        assert all(fa.metrik(g)==fb.metrik(g) and fa.matris(g)==fb.matris(g) for g in set(aa.values()))
        assert all(any(map(any,fb.matris(bb[c]))) for c in set(bb)-set(aa))
        assert set(ord(c) for row in hrs for c in row['TR'] if c not in '\r\n')<=set(bb)
        for k in labels:assert a[k][:64]==b[k][:64] and len(a[k])==len(b[k])

def validate_home(patchroot,nodes):
    # Independently traverse the actual FST hierarchy and confirm each target size.
    fst=(S.parent/"sys/fst.bin").read_bytes();count=be(fst,8);pool=fst[count*12:];stack=[(count,"")];found={}
    for i in range(1,count):
        while i>=stack[-1][0]:stack.pop()
        a,b,c=struct.unpack_from(">III",fst,i*12);name=pool[a&0xffffff:].split(b"\0")[0].decode("ascii");path=stack[-1][1]+"/"+name
        if a>>24:stack.append((c,path))
        elif path in nodes:found[path]=c
    assert found=={"/"+PREFIX+n:len(source(n)) for n in NAMES}
    hrs=list(csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
    labels={r['dosya'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
    assert len(hrs)==8 and len(labels)==14
    assert set(nodes)=={'/'+PREFIX+n for n in NAMES}
    for name in NAMES:
        path=PREFIX+name
        assert nodes['/'+path]=='RIAP52/files/'+path
        old=source(name);new=(patchroot/nodes['/'+path]).read_bytes();assert old!=new
        homecheck(path,old,new,hrs,labels)
    print('HOME HATA 0: 8 English prompts,14 native labels, source RFNT mappings preserved; other locales and members exact.')

def build_home(patchroot):
    import home
    for name in NAMES:
        old=source(name)
        new=home.csv_patch(name,old) if name.endswith('.csv') else home.archive(old)
        dst=patchroot/'RIAP52/files'/PREFIX/name
        dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new)
    return sorted(PREFIX+n for n in NAMES)
