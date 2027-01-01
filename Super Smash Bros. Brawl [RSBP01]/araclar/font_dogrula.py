"""Independent RFNT block, native CMap, metric and I4 texture verification."""
import struct
from arc_dogrula import lz, sha, fpaths, CACHE
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SRC=CACHE/"files/system/font"
OUT=ROOT/"yama/riivolution/RSBP01/files/system/font"
BASE={0x11e:ord("G"),0x11f:ord("g"),0x130:ord("I"),0x131:ord("i"),0x15e:ord("S"),0x15f:ord("s")}
def u16(b,o):return int.from_bytes(b[o:o+2],"big")
def u32(b,o):return int.from_bytes(b[o:o+4],"big")
def parse(b):
    assert b[:4]==b"RFNT" and u32(b,8)==len(b)
    pos=u16(b,12);assert pos==16;blocks=[]
    while pos<len(b):
        size=u32(b,pos+4);assert size>=8 and pos+size<=len(b)
        blocks.append((b[pos:pos+4],pos,size));pos+=size
    assert pos==len(b) and len(blocks)==u16(b,14)
    assert [x[0] for x in blocks[:3]]==[b"FINF",b"TGLP",b"CWDH"]
    finf=blocks[0][1];t=blocks[1][1];cw=blocks[2][1]
    for i,(_,o,_) in enumerate(blocks[1:4]):assert u32(b,finf+16+4*i)==o+8
    cmap={}
    for i,(_,o,size) in enumerate(blocks[3:]):
        assert b[o:o+4]==b"CMAP"
        assert u32(b,o+16)==(blocks[i+4][1]+8 if i+4<len(blocks) else 0)
        lo,hi,method=struct.unpack_from(">HHH",b,o+8)
        if method==0:pairs=[(c,u16(b,o+20)+c-lo) for c in range(lo,hi+1)]
        elif method==1:pairs=[(c,u16(b,o+20+2*(c-lo))) for c in range(lo,hi+1)]
        else:
            assert method==2
            pairs=[struct.unpack_from(">HH",b,o+22+4*j) for j in range(u16(b,o+20))]
            assert pairs==sorted(pairs)
        for c,g in pairs:
            if g!=65535:
                assert c not in cmap
                cmap[c]=g
    cellw,cellh,baseline,maxcw=b[t+8:t+12]
    ss=u32(b,t+12);sheets,fmt,rows,cols,tw,th,ptr=struct.unpack_from(">HHHHHHI",b,t+16)
    assert fmt==0 and ss==tw*th//2 and ptr+ss*sheets<=cw and u16(b,cw+8)==0
    count=u16(b,cw+10)+1
    assert max(cmap.values())<count and cw+16+count*3<=cw+blocks[2][2]
    return blocks,cmap,(cellw,cellh,ss,sheets,rows,cols,tw,th,ptr),b[cw+16:cw+16+count*3]
def mask_slot(spec,gid):
    w,h,ss,sheets,rows,cols,tw,th,ptr=spec
    page,rem=divmod(gid,rows*cols);x0=1+(rem%rows)*(w+1);y0=1+(rem//rows)*(h+1)
    for y in range(y0,y0+h):
        for x in range(x0,x0+w):
            yield ptr+page*ss+((y//8)*(tw//8)+x//8)*32+(y%8)*4+(x%8)//2,(15 if x%2 else 240)
def main():
    paths=fpaths((CACHE/"sys/fst.bin").read_bytes());total=0;new=0;changed=0
    names={p.name for p in SRC.iterdir()};assert names=={p.name for p in OUT.iterdir()} and len(names)==5
    for name in sorted(names):
        p=SRC/name;q=OUT/name;sb=p.read_bytes();db=q.read_bytes()
        assert len(sb)==paths["/system/font/"+name]
        s=lz(sb) if name.endswith(".arc") else sb;d=lz(db) if name.endswith(".arc") else db
        bs,cs,ts,ms=parse(s);bd,cd,td,md=parse(d)
        from font_varliklari import verify as verify_assets
        assert verify_assets(s,d,name)==6
        assert ts==td and len(bs)==len(bd) and len(md)==len(ms)+18 and md[:len(ms)]==ms
        assert {c:g for c,g in cd.items() if c not in BASE}==cs and set(cd)-set(cs)==set(BASE)
        assert all(ord(c) in cd for c in "ÇçÖöÜüĞğİıŞş")
        mask={}
        for c,base in BASE.items():
            gid=cd[c];assert gid>=len(ms)//3 # editable target metrics verified against plan
            coords=list(mask_slot(ts,gid));assert not any(s[o]&m for o,m in coords)
            assert sum(bool(d[o]&m) for o,m in coords)>20
            for o,m in coords:mask[o]=mask.get(o,0)|m
        # Every non-target texture nibble must match, including gutters and unused cells.
        ptr=ts[-1];end=ptr+ts[2]*ts[3]
        for o in range(ptr,end):
            diff=s[o]^d[o];assert not diff&~mask.get(o,0)
            changed+=bool(diff&15)+bool(diff&240)
        # RFNT header, FINF, full texture block and CWDH metadata except sizes/last ID.
        assert s[:8]==d[:8] and s[12:16]==d[12:16]
        f=bs[0][1];assert s[16:f+24]==d[16:f+24] and s[f+28:ptr]==d[f+28:ptr]
        a=bs[2][1];b=bd[2][1];assert a==b and s[end:a]==d[end:b]
        assert s[a:a+4]==d[b:b+4] and s[a+8:a+10]==d[b+8:b+10] and s[a+12:a+16]==d[b+12:b+16]
        # Native CMAP old blocks unchanged apart from relocated next pointers.
        for (_,o,z),(_,O,Z) in zip(bs[3:-1],bd[3:-1]):
            assert z==Z and s[o:o+16]==d[O:O+16] and s[o+20:o+z]==d[O+20:O+Z]
        _,o,z=bs[-1];_,O,Z=bd[-1]
        assert Z==z+24 and s[o:o+4]==d[O:O+4] and s[o+8:o+20]==d[O+8:O+20]
        assert s[o+z-2:o+z]==d[O+Z-2:O+Z]==bytes(2)
        total+=len(cs);new+=6
        print(name,"RFNT blocks",len(bs),"->",len(bd),"CMAP",len(cs),"->",len(cd),"native bytes",len(sb),"->",len(db))
    print("FONT HATA 0; old mappings",total,"new",new,"changed texture pixels",changed)
if __name__=="__main__":main()
