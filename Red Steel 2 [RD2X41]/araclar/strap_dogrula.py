"""Independent RGB5A3 safety pixels, aliases, source SHA and FST target proof."""
import csv,hashlib,struct,collections,xml.etree.ElementTree as ET
from motionplus import ROOT,TEMP
PREFIX='logos/strap/'
SOURCE=TEMP/'strap/DATA/files'
def verify_strap(patchroot,nodes):
    grouped=collections.defaultdict(list)
    for r in csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')):grouped[r['file']].append(r)
    found={};expected={};unique=physical=0;protected=0;hashes=set()
    for name,rs in grouped.items():
        p=PREFIX+'noa/'+name;q=PREFIX+'noe/'+name
        a=(SOURCE/p).read_bytes();b=(patchroot/'RD2X41/files'/p).read_bytes()
        assert a==(SOURCE/q).read_bytes() and b==(patchroot/'RD2X41/files'/q).read_bytes()
        h=hashlib.sha256(a).hexdigest();assert h not in hashes;hashes.add(h)
        assert len(a)==len(b) and a[:64]==b[:64]
        width=struct.unpack_from('>H',a,22)[0];assert width in (640,854)
        assert struct.unpack_from('>HHII',a,20)==(480,width,5,64)
        expected['/'+p]=expected['/'+q]=len(a)
        assert nodes['/'+p]=='RD2X41/files/'+p and nodes['/'+q]=='RD2X41/files/'+q
        restored=bytearray(b);count=0;styles=set()
        for r in rs:
            assert h==r['sha'] and r['style'] not in styles;styles.add(r['style'])
            x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
            wide='169' in name;mp='_MP_' in name;idx=int(name[-5]);off=107 if wide else 0
            box=((272+off,224,600+off,276) if idx==0 else (312+off if mp else 294+off,224,600+off,343 if mp else 324)) if r['style']=='gray' else (40+off,356 if mp else 360,610+off,438)
            assert (x0,y0,x1,y1)==box and r['EN'] and r['TR']
            changed=0
            for ty in range(120):
                for tx in range((width+3)//4):
                    tile=64+32*(ty*((width+3)//4)+tx)
                    for k in range(16):
                        x,y=tx*4+k%4,ty*4+k//4
                        if not(x0<=x<x1 and y0<=y<y1):continue
                        offp=tile+2*k;v=int.from_bytes(a[offp:offp+2],'big')
                        if v&0x8000:red,bl=(v>>10)&31,v&31
                        else:red,bl=(v>>8)&15,v&15
                        if r['style']=='cyan' and red>bl:
                            assert a[offp:offp+2]==b[offp:offp+2];protected+=1
                        changed+=a[offp:offp+2]!=b[offp:offp+2]
                        restored[offp:offp+2]=a[offp:offp+2]
            assert changed>1000;count+=changed
        assert styles=={'cyan','gray'} and bytes(restored)==a
        unique+=count;physical+=count*2
    assert len(grouped)==8 and len(nodes)==len(expected)==16 and set(nodes)==set(expected)
    # Actual local FST from the separately selected native executable source.
    fst=(TEMP/'motionplus/DATA/sys/fst.bin').read_bytes();n=struct.unpack_from('>I',fst,8)[0];pool=fst[n*12:];stack=[(n,'')]
    for i in range(1,n):
        while i>=stack[-1][0]:stack.pop()
        a,b,c=struct.unpack_from('>III',fst,i*12);path=stack[-1][1]+'/'+pool[a&0xffffff:].split(b'\0')[0].decode('ascii')
        if a>>24:stack.append((c,path))
        elif path in expected:found[path]=c
    assert found==expected
    print('STRAP HATA 0: 8 unique/16 physical TPL, 16 unique/32 physical text rectangles;',unique,'unique/',physical,'physical changed pixels;',protected,'warm source pixels exact; native FST exact')
    return unique,physical
