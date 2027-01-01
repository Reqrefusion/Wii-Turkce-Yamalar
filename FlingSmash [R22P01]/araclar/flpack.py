import struct
def native(src,raw,codec):
    # Preserve original group names, all old CMAPs and unmodified compressed pages.
    assert src[16:20]==b'GLGR' and src[284:288]==b'FINF' and raw[48:52]==b'TGLP'
    assert struct.unpack_from('>HH',raw,64)==(7,2)
    pages=[];p=352
    for i in range(7):
        page=raw[80+i*32768:80+(i+1)*32768]
        if i<6:
            n=int.from_bytes(src[p:p+4],'big');v=src[p+4:p+4+n];p+=4+n
            if codec.dec_0x28(v,32768)==page:
                pages.append(v);continue
        # Huffman tree: 0 on the left, 16 four-bit intensity codes on the right.
        # Build an explicit breadth-first tree with paired children.
        tree=bytearray([17,128,0,0])
        for j in range(1,16):
            node=3 if j==1 else j+2
            first=4+(j-1)*2
            tree[node]=(first//2-node//2-1)|(192 if j>=8 else 0)
            if j<8:tree.extend([0,0])
            else:tree.extend([(j-8)*34,(j-8)*34+17])
        tree.extend(bytes(36-len(tree)))
        out=bytearray(b'\x28\x00\x80\x00'+tree)
        word=count=0
        for x in page:
            assert x%17==0
            k=1 if not x else 5
            word=(word<<k)|(0 if not x else 16+x//17);count+=k
            if count>=32:
                count-=32;out.extend((word>>count).to_bytes(4,'little'));word&=(1<<count)-1
        if count:out.extend((word<<(32-count)).to_bytes(4,'little'))
        assert codec.dec_0x28(out,32768)==page
        pages.append(bytes(out))
    payload=b''.join(struct.pack('>I',len(v))+v for v in pages)
    tail=bytearray(raw[80+7*32768:])
    cwd=384+len(payload);delta=cwd-(80+7*32768)
    sizes=[];j=0
    while j<len(tail):
        size=struct.unpack_from('>I',tail,j+4)[0];assert size>=16
        if j:
            nxt=struct.unpack_from('>I',tail,j+16)[0]
            if nxt:struct.pack_into('>I',tail,j+16,nxt+delta)
        sizes.append(size);j+=size
    assert len(sizes)==4
    hdr=bytearray(src[:56]);struct.pack_into('>I',hdr,8,cwd+len(tail))
    struct.pack_into('>H',hdr,14,7);struct.pack_into('>I',hdr,20,300)
    struct.pack_into('>HHH',hdr,32,7,1,3)
    for i in range(38,56,2):struct.pack_into('>H',hdr,i,struct.unpack_from('>H',hdr,i)[0]+8)
    hdr+=struct.pack('>11I',*[len(v) for v in pages],*sizes)
    hdr+=struct.pack('>27I',*([0xfe000000]*9+[0x80000000]*9+[0xe0000000]*9))
    hdr+=src[200:284]+bytes(24)+raw[16:48]+src[316:352]
    struct.pack_into('>III',hdr,332,356,cwd+8,cwd+sizes[0]+8)
    struct.pack_into('>I',hdr,352,36+len(payload));struct.pack_into('>H',hdr,364,7)
    struct.pack_into('>I',hdr,376,384)
    result=bytes(hdr+payload+tail)
    assert codec.rfna_to_rfnt(result)==raw
    return result

