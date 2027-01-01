"""Independent native whole-file proof for the legal text rectangles."""
import csv,struct,hashlib
from dirt_codec import ROOT,SOURCE,chunks
TARGET='UI/licence_EN.dat'
SHA='229b5c5d7a455673b79083ec6141b0a495732a624a943966cee62ea6ac0cdf9b'
def grayscale(block):
    for j in range(0,32,8):
        for a in struct.unpack_from('>HH',block,j):
            v=((a>>11)*255//31,((a>>5)&63)*255//63,(a&31)*255//31)
            if max(v)-min(v)>12:return False
    return True
def validate_licence(root,external):
    assert external=='R69P36/files/'+TARGET
    a=(SOURCE/'licence_EN.dat').read_bytes();b=(root/external).read_bytes();assert len(a)==len(b) and hashlib.sha256(a).hexdigest()==SHA
    ac=chunks(a);bc=chunks(b);assert len(ac)==len(bc)==1 and ac[0][0]==bc[0][0]==b'PTEX';s=ac[0][1];t=bc[0][1];mask=bytearray(b);counts=[];seen=set()
    with (ROOT/'ceviri/licence.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert len(rows)==2
    for row in rows:
        i=int(row['texture']);r=struct.unpack_from('>II4H4I',s,12+i*32);assert r==struct.unpack_from('>II4H4I',t,12+i*32)
        key,fmt,w,h,pw,ph,o,fx,fy,z=r;assert fmt==0 and (w,h)==(pw,ph)==(640,480) and f'{key:08x}'==row['hash'] and hashlib.sha256(s[o:o+w*h//2]).hexdigest()==row['sha256']
        x0,y0,x1,y1=(int(row[k]) for k in ('x0','y0','x1','y1'));assert (x0,y0,x1,y1)==((0,24,640,352) if i==0 else (0,56,640,304)) and row['EN']!=row['TR'] and len(row['EN'].splitlines())==len(row['TR'].splitlines())
        n=0
        for y in range(y0,y1,8):
            for x in range(x0,x1,8):
                k=16+o+((y//8)*80+x//8)*32;assert k not in seen;seen.add(k)
                if a[k:k+32]!=b[k:k+32]:
                    assert grayscale(a[k:k+32]) and grayscale(b[k:k+32]);mask[k:k+32]=a[k:k+32];n+=1
        assert n;counts.append(n)
    assert bytes(mask)==a
    print('LICENCE HATA 0: 2 legal text regions, changed CMPR blocks',counts,'; all logos and outside bytes exact')
    return sum(counts)
