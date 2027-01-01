"""Independent native RGB5A3 safety-screen validation; padded columns and source artwork remain exact."""
import struct,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify(name,old,new):
    from strap import SHA,patch
    assert hashlib.sha256(old).hexdigest()==SHA[name] and len(old)==len(new) and old[:64]==new[:64]
    h,w,fmt,off=struct.unpack_from('>HHII',old,20);pw=(w+3)//4*4;assert h==480 and fmt==5 and off==64 and len(old)==off+pw*h*2
    dx=(w-640)//2;rr=[(264+dx,220,584+dx,280),(32+dx,358 if '_MP_' in name else 363,608+dx,440)]
    i=off;counts=[0,0];ink=[0,0]
    for y in range(0,h,4):
        for x in range(0,pw,4):
            for yy in range(y,y+4):
                for xx in range(x,x+4):
                    a,b=struct.unpack_from('>H',old,i)[0],struct.unpack_from('>H',new,i)[0];found=[j for j,(l,t,r,v) in enumerate(rr) if l<=xx<r and t<=yy<v]
                    if not found:assert a==b,(name,xx,yy)
                    else:
                        j=found[0];counts[j]+=a!=b;assert b&0x8000
                        if min((b>>10)&31,(b>>5)&31,b&31)<22:ink[j]+=1
                    i+=2
    assert i==len(old) and all(n>100 for n in counts+ink) and patch(name,old)==new
    print(name,'HATA 0:',sum(counts),'changed words; all headers, artwork, outside words and padded columns exact.')
    return sum(counts)
def verify_all(files):
    from strap import SOURCE,PREFIX,NAMES
    return sum(verify(n,(SOURCE/n).read_bytes(),(files/PREFIX/n).read_bytes()) for n in NAMES)
