"""Independent native CI8 index-region validation for two safety warnings."""
import csv,hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HASH='c1fb97d2c0f551899232b4d0ccba28b566d03539aa7b440fbd4d07d0c6d47da8'
def verify(old,new):
    assert hashlib.sha256(old).hexdigest()==HASH and len(old)==len(new)==615584
    assert old[:1184]==new[:1184] # every descriptor, original palette, padding exact
    regions={0:[(264,220,584,280),(32,363,608,440)],1:[(288,220,576,328),(32,363,608,440)]}
    rr=list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
    assert len(rr)==4 and all(r['EN'] and r['TR'] and r['EN']!=r['TR'] for r in rr)
    changed=0
    for i in range(2):
        tex,pl=struct.unpack_from('>II',old,12+8*i);H,W,fmt,start=struct.unpack_from('>HHII',old,tex);assert (H,W,fmt)==(480,640,9)
        count,_,_,pf,poff=struct.unpack_from('>HBBII',old,pl);assert (count,pf)==(256,1) and old[poff:poff+512]==new[poff:poff+512]
        palette=[v for v, in struct.iter_unpack('>H',old[poff:poff+512])]
        rc=[0,0];ink=[0,0]
        pos=start
        for y in range(0,H,4):
            for x in range(0,W,8):
                for yy in range(y,y+4):
                    for xx in range(x,x+8):
                        matches=[j for j,(l,t,r,b) in enumerate(regions[i]) if l<=xx<r and t<=yy<b]
                        if not matches:assert old[pos]==new[pos],(i,xx,yy)
                        else:
                            j=matches[0];rc[j]+=old[pos]!=new[pos];color=palette[new[pos]]
                            if min((color>>11)*255//31,((color>>5)&63)*255//63,(color&31)*255//31)<180:ink[j]+=1
                        pos+=1
        assert pos==start+W*H and all(v>100 for v in rc+ink);changed+=sum(rc)
    # Text rendering must reproduce exactly from the immutable source and edit table.
    from strap import patch
    assert patch(old)==new
    print('STRAP HATA 0: 2 CI8 textures, 4 text regions,',changed,'changed indices; all palettes, artwork and outside pixel indices exact.')
    return changed
