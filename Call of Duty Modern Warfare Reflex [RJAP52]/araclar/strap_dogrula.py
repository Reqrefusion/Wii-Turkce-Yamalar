"""Independent native IWI CMPR tile provenance validator."""
import hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify(name,old,new):
    from strap import SHA,patch
    assert hashlib.sha256(old).hexdigest()==SHA[name] and len(old)==len(new)==153628 and old[:28]==new[:28]
    assert old[:4]==b'IWi\x0a' and old[4]==11 and struct.unpack_from('<HH',old,6)==(640,480)
    assert struct.unpack_from('<4I',old,12)==(153628,)*4
    regs=[(272,224,608,272) if name.startswith('strapa') else (296,224,608,328),(40,360,608,440)];pos=28;counts=[0,0]
    for y in range(0,480,8):
        for x in range(0,640,8):
            j=next((i for i,(l,t,r,b) in enumerate(regs) if l<=x<r and t<=y<b),None)
            if j is None:assert old[pos:pos+32]==new[pos:pos+32],(name,x,y)
            else:counts[j]+=old[pos:pos+32]!=new[pos:pos+32]
            pos+=32
    assert pos==len(old) and all(c>20 for c in counts) and patch(name,old)==new
    print(name,'HATA 0:',sum(counts),'changed tiles; native header, illustrations and all outside tiles exact.')
    return sum(counts)
def verify_all(files,xml_nodes,fst):
    from strap import SOURCE,PREFIX,SHA
    expected={'/'+PREFIX+n for n in SHA};assert set(xml_nodes)-{'/images/zap_bh_english.iwi'}==expected  # zap: araclar/kayis_ciz.py
    assert expected<={r.strip().removeprefix('DATA/files') for r in fst if r.strip().startswith('DATA/files/')}
    count=0
    for n in sorted(SHA):
        p=PREFIX+n;assert xml_nodes['/'+p]=='RJAP52/files/'+p
        count+=verify(n,(SOURCE/n).read_bytes(),(files/p).read_bytes())
    return count
