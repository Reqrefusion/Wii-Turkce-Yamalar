"""Independent LZH8 tree walker and strict backreference decoder (source format hcs public-domain description)."""
def unpack_lzh8(stream):
    assert stream[0]==0x40
    decoded_size=int.from_bytes(stream[1:4],'little')
    assert decoded_size>0
    p=4;trees=[]
    for bits,header in ((9,2),(5,1)):
        width=(int.from_bytes(stream[p:p+header],'little')+1)*4
        assert p+width<=len(stream)
        area=stream[p+header:p+width]
        buffer=0;used=0;tree=[0]
        for byte in area:
            buffer=buffer*256+byte;used+=8
            while used>=bits:
                used-=bits;tree.append(buffer>>used);buffer&=(1<<used)-1
        trees.append((tree,bits));p+=width
    tables=stream[4:p]
    index=p*8
    def getbit():
        nonlocal index
        result=(stream[index//8]>>(7-index%8))&1;index+=1;return result
    def walk(tree_and_width):
        tree,width=tree_and_width
        index=1
        for _ in range(64):
            bit=getbit();flags=tree[index]
            child=((index//2)+(flags%(1<<(width-2)))+1)*2+bit
            if flags & (1<<(width-1-bit)):return tree[child]
            index=child
        raise AssertionError('tree depth')
    output=bytearray()
    while len(output)<decoded_size:
        symbol=walk(trees[0])
        if symbol<256:output.append(symbol);continue
        count=symbol-253; n=walk(trees[1]);distance=0
        if n:
            distance=1
            for _ in range(n-1):distance=distance*2+getbit()
        distance+=1
        assert 0<distance<=len(output)
        for _ in range(min(count,decoded_size-len(output))):output.append(output[-distance])
    assert len(output)==decoded_size and (index+7)//8<=len(stream)
    return bytes(output),tables
