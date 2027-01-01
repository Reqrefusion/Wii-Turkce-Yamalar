"""Independent ST10 structure and editable full/fallback Turkish verification."""
import csv,struct
from pathlib import Path
from vc_st10 import SOURCE,CSV,GAME,ID6,GAMES,NAME,source_files

def native(b):
    assert b[:4]==b'ST10' and b[10:25]==b'Unicode (UTF-8)' and b[28:30]==b'us'
    n=int.from_bytes(b[8:10],'big');assert n==6;pos=32+16*n;records={}
    for i in range(n):
        q=32+16*i;key=int.from_bytes(b[q:q+4],'big');off=int.from_bytes(b[q+4:q+8],'big');duplicate=int.from_bytes(b[q+8:q+12],'big');size=int.from_bytes(b[q+12:q+14],'big');duplicate_size=int.from_bytes(b[q+14:q+16],'big')
        assert key not in records and off==duplicate==pos and size==duplicate_size and off%4==0
        end=off+size;assert b[end]==0;value=b[off:end].decode('utf-8');assert '\0' not in value
        pos=(end+4)//4*4;assert all(v==0xbb for v in b[end+1:pos]);records[key]=value
    assert pos==len(b)
    return b[:32],records

def verify(out=None):
    out=Path(out) if out is not None else GAME/'yama/riivolution'/ID6
    with CSV.open(encoding='utf-8-sig',newline='') as f:spec=list(csv.DictReader(f))
    assert len(spec)==12 and len({(r['game'],r['ID']) for r in spec})==12
    count=0;size=0;changed=0;fallbacks=0
    for game,raw in source_files().items():
        rel=Path('files/vc')/game/NAME;dst=(out/rel).read_bytes();a,original=native(raw);b,actual=native(dst);assert a==b and list(original)==list(actual)
        rows=[r for r in spec if r['game']==game];assert len(rows)==6
        for key,r in zip(original,rows):
            assert r['ID']==f'{key:08X}' and original[key]==r['EN']
            expected=r['TR'].translate(str.maketrans('ğĞİşŞ','gGIsS'))
            assert r['RENDER_TR']==actual[key]==expected and expected.count('\n')==original[key].count('\n') and max(map(len,expected.split('\n')))<=40
            assert all(c not in 'ğĞİşŞ' for c in actual[key]);fallbacks+=sum(x!=z for x,z in zip(expected,r['TR']));count+=1;changed+=original[key]!=actual[key]
        size+=len(dst)
    assert changed==count==12
    print(f'ST10 HATA 0: 2 files, 12 source and translated records, {fallbacks} fallback glyph occurrences, {size} bytes')
    return count,size
if __name__=='__main__':verify()
