"""Independent R2TP41 STRAP.PAC verify LZH8, U8 and block geometry/content."""
import csv,hashlib,struct,io
from PIL import Image,ImageFont,ImageDraw
PATHS=('menu/0/STRAP.PAC','menu/1/STRAP.PAC')
SHA='3d5b8b7af6d06904f5fc6bd411aa7368799baa92014fb2ec5f232c3819ac07b9'
def sha(d):return hashlib.sha256(d).hexdigest()
def bits(d,start=0):
    for v in d[start:]:
        for k in range(7,-1,-1):yield (v>>k)&1
def val(it,n):
    x=0
    for _ in range(n):x=x*2+next(it)
    return x
def table(d,o,w):
    n=2 if w==9 else 1;t=(int.from_bytes(d[o:o+n],'little')+1)*4;it=bits(d[o+n:o+t])
    a=[0]+[val(it,w) for _ in range(min((t-n)*8//w,(1<<(w+1))-1))]
    return a,o+t
def lzh(d):
    assert d[0]==64 and (n:=int.from_bytes(d[1:4],'little'))>0
    a,p=table(d,4,9);z,p=table(d,p,5);it=bits(d,p);out=bytearray()
    def sym(arr,w):
        i=1
        while True:
            c=next(it);v=arr[i];j=(i//2)*2+2*((v% (1<<(w-2)))+1)+c
            if (v>>(w-1-c))&1:return arr[j]
            i=j
    while len(out)<n:
        s=sym(a,9)
        if s<256:out.append(s)
        else:
            m=sym(z,5)
            dist=1 if m==0 else 1+(1<<(m-1))+val(it,m-1)
            assert 0<dist<=len(out) and len(out)+s-253<=n
            for _ in range(s-253):out.append(out[-dist])
    assert len(out)==n
    return bytes(out),p
def filesystem(d):
    assert d[:4]==bytes.fromhex('55aa382d')
    root,head,base=struct.unpack_from('>III',d,4)
    assert root==32 and base>=root+head
    count=struct.unpack_from('>I',d,root+8)[0];st=[(count,'')];names=root+count*12;out={}
    for i in range(1,count):
        while i>=st[-1][0]:st.pop()
        tag,off,size=struct.unpack_from('>III',d,root+i*12);k=names+(tag&0xffffff);name=d[k:d.index(0,k)].decode('ascii');path=st[-1][1]+'/'+name
        if tag>>24:st.append((size,path))
        else:
            assert off>=base and off+size<=len(d) and path not in out
            out[path]=(off,size)
    return out
def verify_strap(base,source,outputs,fst):
    ori=[(source/p).read_bytes() for p in PATHS]
    assert ori[0]==ori[1] and sha(ori[0])==SHA and outputs[PATHS[0]]==outputs[PATHS[1]]
    assert all('/'+p in fst for p in PATHS)
    raw,p=lzh(ori[0]);patch,p2=lzh(outputs[PATHS[0]])
    assert p==p2 and ori[0][:p]==outputs[PATHS[0]][:p2]
    assert len(raw)==len(patch)==381920 and filesystem(raw)==filesystem(patch)
    o,n=filesystem(raw)['/STRAP/STRAP.arc'];inner=raw[o:o+n];modified=patch[o:o+n];dir=filesystem(inner)
    assert dir==filesystem(modified)
    groups={}
    with (base/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):groups.setdefault(r['member'],[]).append(r)
    assert len(groups)==2 and all(len(x)==2 for x in groups.values()) and len(dir)==7
    allowed=set();count=0
    for name,rs in groups.items():
        pos,size=dir[name];b=inner[pos:pos+size];new=modified[pos:pos+size]
        assert len(b)==len(new)==189760 and b[:64]==new[:64]
        assert struct.unpack_from('>III',b)==(0x20af30,1,12) and struct.unpack_from('>HHII',b,20)==(456,832,14,64)
        for r in rs:
            assert r['source_sha']==sha(b)
            x,y,X,Y=map(int,r['roi'].split(','));assert not any(v%4 for v in (x,y,X,Y)) and 0<=x<X<=832 and 0<=y<Y<=456
            from native_work import image
            im,_=image('strap',dict(r));assert im.size==(X-x,Y-y)
            buf=io.BytesIO();im.save(buf,'DDS',pixel_format='DXT1');d=buf.getvalue()[128:];changed=0
            # Translate the linear DDS 4x4 block positions to native GX's 8x8 macro tiles.
            for j in range((Y-y)//4):
                for i in range((X-x)//4):
                    gx=x//4+i;gy=y//4+j
                    t=64+(gy//2*104+gx//2)*32+(gy%2*2+gx%2)*8
                    c,z,ix=struct.unpack_from('<HHI',d,(j*(im.width//4)+i)*8)
                    rev=0
                    for k in range(16):rev=(rev<<2)|(ix&3);ix>>=2
                    expected=struct.pack('>HHI',c,z,rev)
                    assert new[t:t+8]==expected
                    a=o+pos+t;assert a not in allowed;allowed.add(a)
                    if b[t:t+8]!=expected:changed+=1
            assert changed>0;count+=changed;print(name,r['roi'],'HATA 0',changed,'changed blocks')
    # Verify every decoded byte outside independently enumerated 4x4 block ranges,
    # including nested U8 directory headers, all layout/animation resources, and TPL header/art.
    starts=sorted(allowed);a=0
    for q in starts:
        assert a<=q and raw[a:q]==patch[a:q];a=q+8
    assert raw[a:]==patch[a:]
    print('STRAP HATA 0',count,'unique/',count*2,'physical changed CMPR blocks; original codebook and every nontext byte exact')
    return count

