"""Native CVMH/ROFS ISO9660 and OOCH LZ decoder for user-provided RS9P8P."""
import struct as s
from pathlib import Path
from collections import defaultdict
BASE=0x1800; SECTOR=2048
def u32(d,p):return s.unpack_from('<I',d,p)[0]
def walk(f):
    f.seek(BASE+16*SECTOR);pvd=f.read(SECTOR);assert pvd[:7]==b'\x01CD001\x01'
    root=pvd[156:190];rows=[]
    def visit(r,path=''):
        sec=u32(r,2);n=u32(r,10);a=BASE+sec*SECTOR
        assert s.unpack_from('>I',r,6)[0]==sec and s.unpack_from('>I',r,14)[0]==n
        f.seek(a);d=f.read(n);pos=0
        while pos<len(d):
            k=d[pos]
            if not k:pos=(pos//SECTOR+1)*SECTOR;continue
            q=d[pos:pos+k];name=q[33:33+q[32]].decode('ascii');entry=a+pos;pos+=k
            if name in ('\x00','\x01'):continue
            p=path+'/'+name
            if q[25]&2:visit(q,p)
            else:
                sec=u32(q,2);n=u32(q,10)
                assert s.unpack_from('>I',q,6)[0]==sec and s.unpack_from('>I',q,14)[0]==n
                rows.append((p,BASE+sec*SECTOR,n,entry))
    visit(root)
    return rows
def ooch(d):
    if not d.startswith(b'OOCH'):return d
    hdr=s.unpack_from('>H',d,6)[0] or 2048;size,n=s.unpack_from('>II',d,8);a,b=s.unpack_from('>HH',d,16)
    assert size+hdr==len(d) and d[20]==1 and s.unpack_from('>I',d,a)[0]==0
    info=s.unpack_from('>I',d,b)[0];distbits,lenbits=s.unpack_from('>II',d,info)
    assert 0<distbits<=16 and 0<lenbits<=16 and (distbits,lenbits)==(8,8)
    src=d[hdr:];out=bytearray();pool=0;remain=0;pos=0
    def bits(k):
        nonlocal pool,remain,pos
        while remain<k:
            assert pos<len(src),(len(out),n,pos)
            pool=pool<<8|src[pos];pos+=1;remain+=8
        remain-=k;v=pool>>remain;pool&=(1<<remain)-1;return v
    while len(out)<n:
        if not bits(1):out.append(bits(8));continue
        dist,ln=bits(distbits),bits(lenbits)
        if not dist:continue
        assert 0<dist<=len(out) and len(out)+ln<=n
        for _ in range(ln):out.append(out[-dist])
    return bytes(out)
def read(f,r):
    f.seek(r[1]);d=f.read(r[2]);assert len(d)==r[2]
    return ooch(d)


def story(d):
    assert d[:4]==b'pack' and s.unpack_from('>H',d,4)[0]==1 and d[8:10]==b'\x03\x02'
    a,g,b,end=s.unpack_from('>IIII',d,16)
    assert end==len(d) and d[a:a+8]==b'FONTDATF' and d[b:b+8]==b'FONTSTLB' and d[g+s.unpack_from('>I',d,g+4)[0]:g+s.unpack_from('>I',d,g+4)[0]+4]==b'GCIX'
    n=s.unpack_from('>I',d,a+16)[0];mp={}
    for i in range(n):
        ch,gid,x,w,r=s.unpack_from('>HHIII',d,a+0x44+i*16)
        assert gid not in mp
        mp[gid]=chr(ch)
    count=s.unpack_from('>I',d,b+16)[0];offs=s.unpack_from('>'+str(count)+'I',d,b+20)
    out=[]
    for i,o in enumerate(offs):
        p=b+o;v=[];control=[]
        while True:
            code=s.unpack_from('>I',d,p)[0];p+=4
            if code==0x1000000:break
            if code in mp:v.append(mp[code])
            elif code==0x1000002:v.append('\n')
            else:v.append(f'[{code:08X}]')
            if code not in mp:control.append(code)
        if i+1<count:assert p==b+offs[i+1]
        out.append((''.join(v),tuple(control)))
    return (a,g,b,end,mp,out)
def ooch_pack(raw,template):
    assert template[:4]==b'OOCH'
    hdr=bytearray(template[:2048]);assert s.unpack_from('>H',hdr,6)[0]==0
    out=bytearray();pool=0;nb=0
    def put(v,k):
        nonlocal pool,nb
        pool=(pool<<k)|v;nb+=k
        while nb>=8:nb-=8;out.append(pool>>nb);pool&=(1<<nb)-1
    cache=defaultdict(list);n=len(raw)
    def add(i):
        if i+3<=n:
            q=cache[raw[i:i+3]];q.append(i)
            while q and i-q[0]>255:q.pop(0)
    i=0
    while i<n:
        best=0;offset=0
        if i+3<=n:
            for j in reversed(cache.get(raw[i:i+3],())):
                if i-j>255:break
                hi=min(255,n-i);lo=3
                if best and (i+best>=n or raw[i+best]!=raw[j+best]):continue
                while lo<hi:
                    mid=(lo+hi+1)//2
                    if raw[i:i+mid]==raw[j:j+mid]:lo=mid
                    else:hi=mid-1
                if lo>best:best=lo;offset=i-j
                if best==min(255,n-i):break
        if best>=3:
            put(1,1);put(offset,8);put(best,8)
            for j in range(i,i+best):add(j)
            i+=best
        else:
            put(0,1);put(raw[i],8);add(i);i+=1
    if nb:put(0,8-nb)
    s.pack_into('>II',hdr,8,len(out),len(raw))
    packed=bytes(hdr)+bytes(out);assert ooch(packed)==raw
    return packed
