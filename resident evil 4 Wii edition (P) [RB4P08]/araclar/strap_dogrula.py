"""Independent native RGB565 safety pixel boundaries; source hash and proof of exact untouched bytes."""
import csv,hashlib,struct
def verify(root,source,out):
    a=source.read_bytes();b=out.read_bytes()
    assert hashlib.sha256(a).hexdigest()=='9e3e28125f5433fb85ca8fb79a56183fecc52ed5c013dcbab34d767deea597ec'
    assert len(a)==len(b)==344128 and a[:64]==b[:64]
    magic,count,table=struct.unpack_from('>III',a);assert (magic,count,table)==(0x20af30,1,12)
    h,w,fmt,o=struct.unpack_from('>HHII',a,20);assert (h,w,fmt,o)==(336,512,4,64)
    expected={(90,20,425,65,'cyan'),(258,230,444,306,'gray_red')};restored=bytearray(b);changes=0
    for r in csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')):
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));expected.remove((x0,y0,x1,y1,r['style']))
        assert r['EN'] and r['TR'];changed=0;red=0
        for ty in range(h//4):
            for tx in range(w//4):
                off=o+32*(ty*(w//4)+tx)
                for k in range(16):
                    x,y=tx*4+k%4,ty*4+k//4
                    if x0<=x<x1 and y0<=y<y1:
                        q=off+2*k;changed+=a[q:q+2]!=b[q:q+2]
                        v=int.from_bytes(b[q:q+2],'big');red+=bool((v>>11)>24 and ((v>>5)&63)<32 and (v&31)<20)
                        restored[q:q+2]=a[q:q+2]
        assert changed>1000 and (red>0 if r['style']=='gray_red' else red==0)
        changes+=changed
    assert not expected and bytes(restored)==a
    print('STRAP HATA 0: 2 native RGB565 text rectangles;',changes,'changed pixels; all outside bytes/art exact')
    return changes
