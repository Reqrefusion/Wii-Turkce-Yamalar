"""Independent native IWI CMPR tile provenance validator."""
import hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def verify(name,old,new):
    from strap import SHA,rows
    from native_work import image
    assert hashlib.sha256(old).hexdigest()==SHA[name] and len(old)==len(new)==153632 and old[:32]==new[:32]
    assert old[:4]==b'IWi\x0b' and old[4]==11 and struct.unpack_from('<HH',old,6)==(640,480)
    assert struct.unpack_from('<4I',old,16)==(153632,)*4
    regs=[(272,224,608,272) if name.startswith('strapa') else (296,224,608,328),(40,360,608,440)];pos=32;counts=[0,0]
    masks={}
    for r in rows():
        if r['file']!=name:continue
        proof={k:v for k,v in r.items() if k!='file'};im,_=image('strap',proof)
        rect=tuple(int(r[k]) for k in ('x0','y0','x1','y1'));assert rect in regs and im.size==(rect[2]-rect[0],rect[3]-rect[1])
        foreground=(90,90,90) if r['kind']=='grey' else (0,167,215)
        endpoint=round(foreground[0]*31/255)<<11|round(foreground[1]*63/255)<<5|round(foreground[2]*31/255)
        v=(endpoint>>11,endpoint>>5&63,endpoint&31);fg=(v[0]*255//31,v[1]*255//63,v[2]*255//31)
        palette=[(255,255,255),fg,tuple((510+t)//3 for t in fg),tuple((255+2*t)//3 for t in fg)]
        masks[regs.index(rect)]=(rect,im,endpoint,palette)
    assert set(masks)=={0,1}
    for y in range(0,480,8):
        for x in range(0,640,8):
            j=next((i for i,(l,t,r,b) in enumerate(regs) if l<=x<r and t<=y<b),None)
            if j is None:assert old[pos:pos+32]==new[pos:pos+32],(name,x,y)
            else:
                counts[j]+=old[pos:pos+32]!=new[pos:pos+32]
                rect,im,endpoint,pal=masks[j];want=bytearray()
                for sy,sx in ((0,0),(0,4),(4,0),(4,4)):
                    want+=struct.pack('>HH',65535,endpoint)
                    for yy in range(4):
                        byte=0
                        for xx in range(4):
                            pixel=im.getpixel((x-rect[0]+sx+xx,y-rect[1]+sy+yy))
                            byte=(byte<<2)+min(range(4),key=lambda k:sum((u-v)**2 for u,v in zip(pixel,pal[k])))
                        want.append(byte)
                assert new[pos:pos+32]==want
            pos+=32
    assert pos==len(old) and all(c>20 for c in counts)
    print(name,'HATA 0:',sum(counts),'changed tiles; native header, illustrations and all outside tiles exact.')
    return sum(counts)
def verify_all(files,xml_nodes,fst):
    from strap import SOURCE,PREFIX,SHA
    expected={'/'+PREFIX+n for n in SHA};assert set(xml_nodes)-{'/images/zap_bh_english.iwi'}==expected  # zap: araclar/kayis_ciz.py
    assert expected<={r.strip().removeprefix('DATA/files') for r in fst if r.strip().startswith('DATA/files/')}
    count=0
    for n in sorted(SHA):
        p=PREFIX+n;assert xml_nodes['/'+p]=='SC7E52/files/'+p
        count+=verify(n,(SOURCE/n).read_bytes(),(files/p).read_bytes())
    return count
