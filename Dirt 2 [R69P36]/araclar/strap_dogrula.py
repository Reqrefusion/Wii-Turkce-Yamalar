"""Independent source raw block, metadata and outside-byte check for safety screens."""
import csv,struct,hashlib
from dirt_codec import ROOT,SOURCE,chunks
TARGET='UI/wiistrap_EN.dat'
def validate_strap(root,external):
    assert external=='R69P36/files/'+TARGET
    a=(SOURCE/'wiistrap_EN.dat').read_bytes();b=(root/external).read_bytes();assert len(a)==len(b)
    s=chunks(a)[0][1];t=chunks(b)[0][1];assert chunks(a)[0][0]==chunks(b)[0][0]==b'PTEX'
    mask=bytearray(b);count=0;seen=set()
    for r in csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf8',newline='')):
        i=int(r['texture']);rec=struct.unpack_from('>II4H4I',s,12+i*32);assert rec==struct.unpack_from('>II4H4I',t,12+i*32)
        key,fmt,w,h,pw,ph,o,fx,fy,z=rec;assert fmt==0 and f'{key:08x}'==r['hash'] and hashlib.sha256(s[o:o+w*h//2]).hexdigest()==r['sha256']
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));assert 0<=x0<x1<=w and 0<=y0<y1<=h and all(v%8==0 for v in (x0,y0,x1,y1)) and r['EN'] and r['TR']
        changed=0
        for y in range(y0,y1,8):
            for x in range(x0,x1,8):
                k=16+o+32*((y//8)*(w//8)+x//8);assert k not in seen;seen.add(k)
                assert k+32<=len(a)
                if a[k:k+32]!=b[k:k+32]:changed+=1
                mask[k:k+32]=a[k:k+32]
        assert changed>0;count+=changed
    assert bytes(mask)==a
    print('STRAP HATA 0: 4 text regions,',count,'changed CMPR blocks, all other bytes exact.')
