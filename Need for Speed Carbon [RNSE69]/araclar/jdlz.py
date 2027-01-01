"""Game-local EA JDLZ codec with validated longest-match compression."""
import struct,collections
def decode(data):
    if data[:4]!=b'JDLZ' or data[4]!=2:raise ValueError("JDLZ header")
    n,size=struct.unpack_from("<II",data,8);assert size==len(data)
    pos=16; out=bytearray();f1=f2=1
    while len(out)<n:
        if f1==1:f1=data[pos]|0x100;pos+=1
        if f2==1:f2=data[pos]|0x100;pos+=1
        if f1&1:
            a,b=data[pos:pos+2];pos+=2
            if f2&1:l=((a&0xf0)<<4|b)+3;dist=(a&15)+1
            else:l=(a&31)+3;dist=((a&0xe0)<<3|b)+17
            assert dist<=len(out) and len(out)+l<=n
            if dist>=l:out+=out[-dist:-dist+l] if dist>l else out[-dist:]
            else:
                run=out[-dist:];out+=(run*((l+dist-1)//dist))[:l]
            f2>>=1
        else:out.append(data[pos]);pos+=1
        f1>>=1
    return bytes(out)
def encode(data):
    n=len(data)
    if n==0:raise ValueError("empty JDLZ input")
    out=bytearray(16);out[:4]=b'JDLZ';out[4:6]=bytes([2,16]);struct.pack_into("<I",out,8,n)
    f1pos=len(out);out.append(0);f2pos=len(out);out.append(0);f1=f2=0;bit1=bit2=1
    hist=collections.defaultdict(collections.deque)
    def add(k):
        if k+3<=n:
            q=hist[data[k:k+3]];q.append(k)
            while q and k-q[0]>2064:q.popleft()
    pos=0
    while pos<n:
        best=2;distance=0
        if pos+3<=n:
            q=hist[data[pos:pos+3]]
            while q and pos-q[0]>2064:q.popleft()
            for prev in reversed(q):
                d=pos-prev;limit=min(n-pos,4098 if d<=16 else 34)
                if limit<=best:continue
                if data[prev+best:prev+best+1]!=data[pos+best:pos+best+1]:continue
                # Binary search prefix length using fast bytes slice compares.
                lo=best+1;hi=limit
                while lo<hi:
                    mid=(lo+hi+1)//2
                    if data[prev:prev+mid]==data[pos:pos+mid]:lo=mid
                    else:hi=mid-1
                if data[prev:prev+lo]==data[pos:pos+lo] and lo>best:
                    best=lo;distance=d
                    if best==limit and (d<=16 or limit>=34):break
        if best>=3:
            f1|=bit1;la=best-3
            if distance<=16:
                f2|=bit2;out.extend([((la>>4)&0xf0)|(distance-1),la&255])
            else:
                da=distance-17;out.extend([((da>>3)&0xe0)|la,da&255])
            length=best;bit2<<=1
        else:
            out.append(data[pos]);length=1
        for k in range(pos,pos+length):add(k)
        pos+=length;bit1<<=1
        if bit1==256:
            out[f1pos]=f1;f1=0;f1pos=len(out);out.append(0);bit1=1
        if bit2==256:
            out[f2pos]=f2;f2=0;f2pos=len(out);out.append(0);bit2=1
    out[f1pos]=f1;out[f2pos]=f2
    struct.pack_into("<I",out,12,len(out))
    assert decode(out)==data
    return bytes(out)

