"""Independent checks of native safety-screen CMPR block boundaries and source hashes."""
import csv,hashlib
from collections import defaultdict

def verify_strap(root,base,patch,unpack,tex):
    rows=list(csv.DictReader((root/'ceviri/strap_labels.csv').open(encoding='utf-8-sig',newline='')))
    grouped=defaultdict(list)
    for r in rows:grouped[r['bank']].append(r)
    covered=0;changed=0
    for name,rs in grouped.items():
        src=unpack((base/name).read_bytes());dst=unpack((patch/name).read_bytes())
        assert len(src)==len(dst);entries=tex(src);assert entries==tex(dst)
        restored=bytearray(dst)
        for r in rs:
            w,h,fmt,o,n=entries[int(r['texture'])];assert fmt==14
            assert hashlib.sha256(src[o:o+n]).hexdigest()==r['source_sha256']
            assert r['EN'] and r['TR']
            x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
            assert all(v%4==0 for v in (x0,y0,x1,y1)) and x0<x1<=w and y0<y1<=h
            differences=0
            # In GX, each 8x8 tile consists of four 8-byte DXT1 blocks.
            for ty in range((h+7)//8):
                for tx in range((w+7)//8):
                    for sub in range(4):
                        x=tx*8+(sub%2)*4;y=ty*8+(sub//2)*4
                        if x0<=x and x+4<=x1 and y0<=y and y+4<=y1:
                            pos=o+(ty*((w+7)//8)+tx)*32+sub*8
                            differences+=src[pos:pos+8]!=dst[pos:pos+8]
                            restored[pos:pos+8]=src[pos:pos+8]
            assert differences>0
            changed+=differences;covered+=1
        assert bytes(restored)==src
    assert covered==8 and len(grouped)==2
    print('STRAP HATA 0',covered,'text rectangles',changed,'native blocks changed, all other bytes exact')
    return {'paths':{'/'+p for p in grouped},'rects':covered,'changed_blocks':changed}
