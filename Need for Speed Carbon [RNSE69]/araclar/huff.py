"""EA HUFF decoder derived from local RNSE69 decoder behavior; validated on all font atlas blocks."""
import struct
def huff_decode(raw):
    assert raw[:4]==b'HUFF' and raw[4]==1
    n,packed=struct.unpack_from('<II',raw,8)
    stream=raw[16:16+packed]; fmt=int.from_bytes(stream[:2],'big')
    assert fmt in (0x30fb,0x32fb,0x34fb,0xb0fb,0xb2fb,0xb4fb),hex(fmt)
    width=4 if fmt&0x8000 else 3
    assert int.from_bytes(stream[2:2+width],'big')==n
    sentinel=stream[2+width]
    data=stream[3+width:]
    pos=0
    def bits(k):
        nonlocal pos
        if pos+k>len(data)*8:raise ValueError('EOF')
        v=0
        while k:
            a=min(8-pos%8,k);v=(v<<a)|((data[pos//8]>>(8-pos%8-a))&((1<<a)-1));pos+=a;k-=a
        return v
    def uint():
        z=0
        while not bits(1):
            z+=1
            if z>24:raise ValueError('too many zero bits')
        k=z+2
        return (1<<k)+bits(k)-4
    lengths=[];total=0;code=0
    for k in range(1,17):
        c=uint();code*=2;total+=c
        if code+c>1<<k or total>256:raise ValueError(('bad counts',k,c,code,total))
        lengths.append(c);code+=c
        if c and code==1<<k:break
    else:raise ValueError('incomplete tree')
    syms=[];used=set();v=255
    for _ in range(total):
        jump=uint()+1
        if jump>256-len(used):raise ValueError(('bad jump',jump,len(used)))
        while jump:
            v=(v+1)&255
            if v not in used:jump-=1
        syms.append(v);used.add(v)
    table={};code=0;j=0
    for k,c in enumerate(lengths,1):
        code*=2
        for z in range(c):
            table[k,code+z]=syms[j];j+=1
        code+=c
    out=bytearray()
    while True:
        code=0
        for k in range(1,len(lengths)+1):
            code=code*2+bits(1)
            if (k,code) in table:
                v=table[k,code];break
        else:raise ValueError('no symbol')
        if v!=sentinel:out.append(v)
        else:
            count=uint()
            if count:
                if not out:raise ValueError('run without previous')
                out.extend(bytes([out[-1]])*count)
            elif not bits(1):out.append(bits(8))
            else:break
        if len(out)>n:raise ValueError(('out too long',len(out),n))
    if len(out)!=n:raise ValueError(('out length',len(out),n))
    if fmt in (0x32fb,0xb2fb,0x34fb,0xb4fb):
        acc=acc2=0
        for i,x in enumerate(out):
            acc=(acc+x)&255
            if fmt in (0x34fb,0xb4fb):
                acc2=(acc2+acc)&255;out[i]=acc2
            else:out[i]=acc
    return bytes(out)

