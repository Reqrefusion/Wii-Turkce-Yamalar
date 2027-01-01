#!/usr/bin/env python3
"""Validate RFNT headers and finite complete FINF-linked CMAP record chains.

Direct tracked Wii patch fonts only; nested native archive fonts stay in their
game-specific validators. No source extraction or modification.
"""
from pathlib import Path
import argparse,struct,subprocess
ROOT=Path(__file__).resolve().parents[1]
def check(data):
    assert data[:4]==b'RFNT','RFNT signature'
    assert data[4:6] in (b'\xfe\xff',b'\xff\xfe'),'BOM'
    endian='>' if data[4:6]==b'\xfe\xff' else '<'
    u32=lambda i:struct.unpack_from(endian+'I',data,i)[0]
    total,header,count=struct.unpack_from(endian+'IHH',data,8)
    assert 16<=header<=total<=len(data),'RFNT geometry'
    blocks={};p=header
    while p<total:
        assert p+8<=total,'truncated block'
        n=u32(p+4);assert n>=8 and p+n<=total,'block extent'
        blocks[p+8]=(data[p:p+4],n,p);p+=n
    assert p==total,'end of physical blocks'
    assert len(blocks)==count,('declared/physical blocks',count,len(blocks))
    finf=[k for k,v in blocks.items() if v[0]==b'FINF']
    cmap={k:v for k,v in blocks.items() if v[0]==b'CMAP'}
    assert len(finf)==1 and blocks[finf[0]][1]>=28,'FINF'
    cur=u32(finf[0]+16);visited=set()
    while cur:
        assert cur in cmap,('unmapped CMAP pointer',hex(cur))
        assert cur not in visited,('cyclic CMAP pointer',hex(cur))
        assert cmap[cur][1]>=20,'truncated CMAP'
        visited.add(cur);cur=u32(cur+8)
    assert visited==set(cmap),('CMAP chain does not reach every block',len(visited),len(cmap))
    return count,len(cmap)
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('files',nargs='*',type=Path);args=parser.parse_args()
    paths=args.files or [ROOT/f for f in subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode().split('\0') if '/yama/riivolution/' in f and f.lower().endswith(('.brfnt','.rfnt'))]
    count=0;bad=[]
    for p in paths:
        try:
            b=p.read_bytes()
            if not args.files and b[:4]!=b'RFNT':continue
            check(b);count+=1
        except (OSError,AssertionError,struct.error) as e:bad.append((str(p),str(e)))
    for path,error in bad:print(path,error)
    print(f'RFNT HATA {len(bad)}: {count} direct valid font(s); nested archive fonts excluded')
    return bool(bad)
if __name__=='__main__':raise SystemExit(main())
