# LZH8 format reverse-engineered by hcs: https://github.com/hcs64/vgm_ripping/blob/master/decompression/lzh8_cmpdec/lzh8_dec.c (public domain)
from pathlib import Path
from collections import defaultdict
import struct
def bitvals(data):
    for b in data:
        for j in range(7,-1,-1):yield b>>j&1
def read(bits,w):
    x=0
    for _ in range(w):x=(x<<1)|next(bits)
    return x
def tables(raw):
    assert raw[0]==0x40
    size=int.from_bytes(raw[1:4],'little');p=4
    if size==0:size=int.from_bytes(raw[4:8],'little');p=8
    start=p; trees=[]
    for w,head in ((9,2),(5,1)):
        total=(int.from_bytes(raw[p:p+head],'little')+1)*4
        body=raw[p+head:p+total];bits=bitvals(body)
        vals=[0]+[read(bits,w) for _ in range(len(body)*8//w)]
        code={}; lookup={}
        def visit(idx,prefix,depth):
            assert depth<64 and idx<len(vals)
            v=vals[idx]
            first=(idx&~1)+((v&((1<<(w-2))-1))+1)*2
            for bit in (0,1):
                k=first+bit;assert k<len(vals)
                b=prefix*2+bit
                if v & (1<<(w-1-bit)):
                    sym=vals[k]; assert sym not in code
                    code[sym]=(b,depth+1);lookup[depth+1,b]=sym
                else:visit(k,b,depth+1)
        visit(1,0,0);trees.append((code,lookup))
        p+=total
    return size,start,p,trees
def decode(raw):
    size,start,p,trees=tables(raw)
    bits=bitvals(raw[p:]);out=bytearray()
    def symbol(t):
        v=0
        for n in range(1,65):
            v=v*2+next(bits)
            if (n,v) in t:return t[n,v]
        raise ValueError('no code')
    while len(out)<size:
        s=symbol(trees[0][1])
        if s<256:out.append(s);continue
        n=s-256+3;w=symbol(trees[1][1]);d=(1<<(w-1))+read(bits,w-1) if w else 0
        d+=1; assert d<=len(out)
        n=min(n,size-len(out))
        chunk=bytes(out[-d:]);out.extend((chunk*((n+d-1)//d))[:n])
    return bytes(out)
def encode(data,original):
    _,start,p,trees=tables(original)
    lit,dist=trees[0][0],trees[1][0]; maxd=1<<max(dist)
    assert start==4 and len(data)<1<<24 and set(data)<=set(lit)
    out=bytearray(b'\x40'+len(data).to_bytes(3,'little')+original[start:p]);acc=0;nb=0
    def put(code,n):
        nonlocal acc,nb
        acc=(acc<<n)|code;nb+=n
        while nb>=8:
            nb-=8;out.append(acc>>nb);acc&=(1<<nb)-1
    lengths=sorted((x-253 for x in lit if x>=256),reverse=True)
    cache=defaultdict(list);i=0
    while i<len(data):
        best=(0,0);k=data[i:i+3];near=cache[k];maxlen=min(258,len(data)-i)
        # Prefer a close candidate unless another gives substantially more progress.
        for pos in reversed(near[-32:]):
            d=i-pos
            if d>maxd:break
            w=(d-1).bit_length()
            if w not in dist:continue
            l=3
            if data[i:i+maxlen]==data[pos:pos+maxlen]:l=maxlen
            else:
                lo,hi=3,maxlen
                while lo<hi:
                    mid=(lo+hi+1)//2
                    if data[i:i+mid]==data[pos:pos+mid]:lo=mid
                    else:hi=mid-1
                l=lo
            if l>best[0]:best=(l,d)
            if l==maxlen:break
        n,d=best
        n=next((v for v in lengths if v<=n),0)
        if n>=3:
            w=(d-1).bit_length();bc=lit[n+253][1]+dist[w][1]+max(0,w-1)
            if bc>=sum(lit[b][1] for b in data[i:i+n]):n=0
        if n>=3:
            put(*lit[n+253]);put(*dist[w])
            if w>1:put((d-1)&((1<<(w-1))-1),w-1)
        else:
            n=1;put(*lit[data[i]])
        for j in range(i,i+n):
            if j+3<=len(data):
                a=cache[data[j:j+3]];a.append(j)
                if len(a)>64:del a[:-32]
        i+=n
    if nb:put(0,8-nb)
    out+=bytes((-len(out))%4)
    return bytes(out)
