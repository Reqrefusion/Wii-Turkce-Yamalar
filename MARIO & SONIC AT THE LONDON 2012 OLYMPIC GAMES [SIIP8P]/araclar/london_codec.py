"""CRI CPK/CRILAYLA and Nintendo U8 reader for local Sonic Colours data."""
import struct as s
from pathlib import Path
from collections import defaultdict
def utf(d, base=0):
    assert d[:4]==b'@UTF'
    sz,ro,so,do,name,nc,w,n=s.unpack_from('>IIIIIHHI',d,4); ro+=8;so+=8;do+=8
    assert sz+8<=len(d)
    def st(i):return d[so+i:d.index(b'\0',so+i)].decode('utf-8')
    types={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'Q',7:'q',8:'f',10:'I',11:'II'}
    def value(pos,t):
        fmt='>'+types[t];v=s.unpack_from(fmt,d,pos)
        return (st(v[0]) if t==10 else v[0] if len(v)==1 else v),s.calcsize(fmt)
    pos=32; cols=[]
    for _ in range(nc):
        flag,key=s.unpack_from('>BI',d,pos);pos+=5;storage,t=flag>>4,flag&15
        v=None
        if storage==3:v,l=value(pos,t);pos+=l
        cols.append((st(key),storage,t,v))
    rows=[]
    for j in range(n):
        cur=ro+j*w;r={};offs={}
        for k,a,t,v in cols:
            if a==5:offs[k]=(base+cur,t);v,l=value(cur,t);cur+=l
            r[k]=v
        assert cur==ro+(j+1)*w
        r['_offsets']=offs;rows.append(r)
    return rows
def chunk(f,off):
    f.seek(off); h=f.read(16);size=s.unpack_from('<Q',h,8)[0];d=bytearray(f.read(size))
    if not d.startswith(b'@UTF'):
        key=0x655f
        for i in range(len(d)):d[i]^=key&255;key=(key*0x4115)&0xffffffff
    return utf(d,off+16)
def cpk(f):
    h=chunk(f,0)[0];rows=chunk(f,h['TocOffset'])
    base=min(h['TocOffset'],h['ContentOffset'])
    for i,r in enumerate(rows):
        r['index']=i;r['offset']=base+r['FileOffset']
    return h,rows
def layla(d):
    if not d.startswith(b'CRILAYLA'):return d
    n,off=s.unpack_from('<II',d,8); assert off+272<=len(d)
    out=bytearray(n+256);out[:256]=d[16+off:16+off+256]
    ptr=15+off;remain=0;pool=0;pos=len(out)-1
    def bits(k):
        nonlocal ptr,remain,pool
        while remain<k:
            assert ptr>=16
            pool=pool<<8|d[ptr];ptr-=1;remain+=8
        remain-=k;v=pool>>remain;pool&=(1<<remain)-1;return v
    while pos>=256:
        if not bits(1):out[pos]=bits(8);pos-=1;continue
        src=pos+bits(13)+3;length=3
        for k in (2,3,5,8):
            v=bits(k);length+=v
            if v!=(1<<k)-1:break
        else:
            while True:
                v=bits(8);length+=v
                if v!=255:break
        assert src<len(out) and pos-length>=255
        for _ in range(length):out[pos]=out[src];pos-=1;src-=1
    return bytes(out)
def read(f,r):
    f.seek(r['offset']);d=f.read(r['FileSize']);assert len(d)==r['FileSize']
    v=layla(d);assert len(v)==r['ExtractSize'],r['FileName'];return v
def u8(d):
    assert d[:4]==bytes.fromhex('55aa382d')
    root,hs,data=s.unpack_from('>III',d,4);n=s.unpack_from('>I',d,root+8)[0];st=root+12*n
    stack=[('',n)];ret=[]
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        tag,a,b=s.unpack_from('>III',d,root+12*i);name=d[st+(tag&0xffffff):d.index(b'\0',st+(tag&0xffffff))].decode()
        path=stack[-1][0]+'/'+name
        if tag>>24:stack.append((path,b))
        else:assert a+b<=len(d);ret.append((path,a,b,root+12*i))
    return ret
def xtb(d):
    assert d[:10]==b'\xff'*8+b'\x02\x00'
    ns=s.unpack_from('<H',d,10)[0];pos=18
    def name():
        nonlocal pos
        n=d[pos];pos+=1;x=d[pos:pos+n].decode('ascii');pos+=n;return x
    styles={}
    for _ in range(ns):
        k=name();styles[k]=d[pos:pos+10];pos+=10
    ng,z=s.unpack_from('<II',d,pos);pos+=8;assert not z
    rows=[]
    for _ in range(ng):
        g=name();n=s.unpack_from('<I',d,pos)[0];pos+=4
        for i in range(n):
            key=name();style=name();assert style in styles
            at=pos;bs,cs=s.unpack_from('<II',d,pos);pos+=8;assert bs==cs*2
            val=d[pos:pos+bs].decode('utf-16le');pos+=bs
            rows.append((g,i,key,style,val,at,pos))
    assert pos==len(d),(pos,len(d))
    return rows
def layla_pack(raw,depth=64):
    assert len(raw)>=256
    from collections import deque
    # The LZ stream is decoded in reverse. First 256 native bytes are raw.
    d=raw[256:][::-1];N=len(d);cache=defaultdict(deque);bits=bytearray();b=0;nb=0
    def put(v,k):
        nonlocal b,nb
        b=(b<<k)|v;nb+=k
        while nb>=8:
            nb-=8;bits.append(b>>nb);b&=(1<<nb)-1
    def add(i):
        if i+3>N:return
        q=cache[d[i:i+3]]
        while q and i-q[0]>8194:q.popleft()
        q.append(i)
        if len(q)>depth:q.popleft()
    i=0
    while i<N:
        best=0;dist=0
        if i+3<=N:
            q=cache.get(d[i:i+3],())
            for j in reversed(q):
                delta=i-j
                if delta<3:continue
                if delta>8194:break
                if best and (i+best>=N or d[i+best]!=d[j+best]):continue
                # Search match length using C bytes slice equality.
                lo=max(3,best);hi=min(N-i,8192)
                if d[i:i+lo]!=d[j:j+lo]:continue
                while lo<hi:
                    mid=(lo+hi+1)//2
                    if d[i:i+mid]==d[j:j+mid]:lo=mid
                    else:hi=mid-1
                if lo>best:best=lo;dist=delta
                if best>=min(N-i,8192):break
        if best>=3:
            put(1,1);put(dist-3,13);left=best-3
            for k in (2,3,5,8):
                v=min(left,(1<<k)-1);put(v,k);left-=v
                if v!=(1<<k)-1:break
            else:
                while left>=255:put(255,8);left-=255
                put(left,8)
            for j in range(i,i+best):add(j)
            i+=best
        else:
            put(0,1);put(d[i],8);add(i);i+=1
    if nb:put(0,8-nb)
    packed=bytes(bits)[::-1]
    # Align compressed payload without changing the bit reading start.
    packed=b'\x00'*((-len(packed))%4)+packed
    out=b'CRILAYLA'+s.pack('<II',len(raw)-256,len(packed))+packed+raw[:256]
    assert layla(out)==raw
    return out
