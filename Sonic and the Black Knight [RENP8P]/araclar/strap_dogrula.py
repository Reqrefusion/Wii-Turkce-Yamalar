"""Independent RENP8P strap verifier: PRS, archive paths and every native CI8 index."""
import csv,hashlib,struct
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=('adv_strap_eng.one','adv_strap_us_eng.one')
SHA='d18b7f8ba21aadd3c7fb567dc150d76f2e55965fca76809194155ff2a1b4511b'
def sh(d):return hashlib.sha256(d).hexdigest()
def rgb(v):return (255*(v//2048)//31,255*((v//32)%64)//63,255*(v%32)//31)
def verify_strap(base,source,outputs,one,prs):
    with (base/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    assert len(rows)==4 and len({(r['member'],r['roi']) for r in rows})==4
    src=[(source/p).read_bytes() for p in P]
    assert src[0]==src[1] and sh(src[0])==SHA and outputs[P[0]]==outputs[P[1]]
    disk=(base.parent/'raporlar/dosya-listeleri/RENP8P.txt').read_text(encoding='utf8').splitlines()
    assert all('DATA/files/'+p in disk for p in P)
    old,order=one(src[0]);new,order2=one(outputs[P[0]])
    assert order==order2==['STRAPA.GVR','STRAPB.GVR']
    # The complete archive is a contiguous header and two native compressed members:
    d=outputs[P[0]]
    off=16+48*len(order)
    for i,n in enumerate(order):
        k,s,c,u=struct.unpack_from('>4I',d,16+48*i+32)
        assert (k,s,c,u)==(i,off,len(new[n][0]),new[n][1]);off+=c
    assert off==len(d)
    count=0
    for n in order:
        b=prs(*old[n]);p=prs(*new[n],strict=True)
        assert len(b)==len(p)==524832 and b[:544]==p[:544]
        assert b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[24:28]==bytes.fromhex('00001809')
        w,h=struct.unpack_from('>HH',b,28);assert (w,h)==(1024,512)
        pal=list(map(rgb,struct.unpack_from('>256H',b,32)))
        off=lambda x,y:544+(y//4*(w//8)+x//8)*32+(y%4)*8+x%8
        allowed=set()
        for r in [r for r in rows if r['member']==n]:
            assert sh(b)==r['source_sha']
            x,y,X,Y=map(int,r['roi'].split(','))
            assert 0<=x<X<=w and 0<=y<Y<=h
            loc=[off(i,j) for j in range(y,Y) for i in range(x,X)]
            assert not allowed.intersection(loc);allowed.update(loc)
            used=sorted({b[q] for q in loc})
            assert 255 in used and len(used)>20
            f=ImageFont.truetype(str(Path('C:/Windows/Fonts')/('arialbd.ttf' if r['font']=='bold' else 'arial.ttf')),int(r['size']))
            mask=Image.new('L',(X-x,Y-y));draw=ImageDraw.Draw(mask)
            for i,line in enumerate(r['TR'].split('|')):
                t=(2,2+i*int(r['spacing']))
                assert draw.textbbox(t,line,font=f,anchor='lt')[2]<=mask.width
                assert draw.textbbox(t,line,font=f,anchor='lt')[3]<=mask.height
                draw.text(t,line,font=f,anchor='lt',fill=255)
            fg=rgb(int(r['rgb565'],16));bg=pal[255]
            lookup=[255]
            for a in range(1,256):
                v=tuple((a*fg[k]+(255-a)*bg[k]+127)//255 for k in range(3))
                lookup.append(min(used,key=lambda q:sum((v[k]-pal[q][k])**2 for k in range(3))))
            expect=bytes(lookup[a] for a in mask.tobytes())
            got=bytes(p[q] for q in loc)
            assert expect==got and len(set(got))>20 and got!=bytes(b[q] for q in loc)
        changed=sum(x!=y for x,y in zip(b,p));assert changed and all(b[q]==p[q] for q in range(544,len(b)) if q not in allowed)
        count+=changed;print(n,'HATA 0',changed,'changed pixel indices; palette/header/artwork exact')
    print('STRAP HATA 0:',count,'unique/',count*2,'physical changed pixel indices; two FST targets SHA256',sh(d))
    return count

