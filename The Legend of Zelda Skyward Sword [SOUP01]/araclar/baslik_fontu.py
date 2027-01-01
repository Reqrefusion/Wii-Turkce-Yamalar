import struct
def birlestir(data):
    # NW4R stops at the first matching CMAP range, including 0000-FFFF.
    a=data.index(b'CMAP\x00\x00\x00\x24\x00\x00\xff\xff\x00\x02')
    b=a+36
    assert data[b:b+4]==b'CMAP' and b+struct.unpack_from('>I',data,b+4)[0]==len(data)
    assert struct.unpack_from('>I',data,a+16)[0]==b+8
    pairs=[]
    for p in (a,b):
        assert struct.unpack_from('>H',data,p+12)[0]==2
        for j in range(struct.unpack_from('>H',data,p+20)[0]):
            pairs.append(struct.unpack_from('>HH',data,p+22+4*j))
    assert len(dict(pairs))==len(pairs)
    out=bytearray(data[:a+22])
    for code,gid in sorted(pairs):out.extend(struct.pack('>HH',code,gid))
    out.extend(bytes((-len(out))%4))
    struct.pack_into('>I',out,8,len(out))
    struct.pack_into('>H',out,14,struct.unpack_from('>H',data,14)[0]-1)
    struct.pack_into('>I',out,a+4,len(out)-a)
    struct.pack_into('>IH',out,a+16,0,len(pairs))
    return bytes(out)
