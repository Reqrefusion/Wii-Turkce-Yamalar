"""Independent native RGB5A3 word validator for the wrist strap warning."""
import hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify(old,new):
    assert hashlib.sha256(old).hexdigest()=='51c2fd7b15fa48a0459453740ab2b21aedafd102afc1f664c31380b9bd802895'
    assert old[:64]==new[:64] and len(old)==len(new)==786496
    h,w,fmt,off=struct.unpack_from('>HHII',old,20);assert (h,w,fmt,off)==(512,768,5,64)
    regs=((112,84,656,144),(384,368,696,472));pos=off;changed=[0,0];ink=[0,0];red=0
    for y in range(0,h,4):
        for x in range(0,w,4):
            for yy in range(y,y+4):
                for xx in range(x,x+4):
                    before,after=struct.unpack_from('>H',old,pos)[0],struct.unpack_from('>H',new,pos)[0];j=next((i for i,(l,t,r,b) in enumerate(regs) if l<=xx<r and t<=yy<b),None)
                    if j is None:assert before==after,(xx,yy)
                    else:
                        changed[j]+=before!=after;assert after&0x8000;R,G,B=(after>>10)&31,(after>>5)&31,after&31
                        if min(R,G,B)<22:ink[j]+=1
                        if j==1 and R>22 and G<10 and B<14:red+=1
                    pos+=2
    assert pos==len(old) and all(v>100 for v in changed+ink) and red>100
    from strap import patch
    assert patch(old)==new
    print('STRAP HATA 0:',sum(changed),'changed words; both text regions, red emphasis, native header and all non-text pixels verified.')
    return sum(changed)
def verify_file(files):
    from strap import SOURCE,PATH
    return verify(SOURCE.read_bytes(),(files/PATH).read_bytes())
