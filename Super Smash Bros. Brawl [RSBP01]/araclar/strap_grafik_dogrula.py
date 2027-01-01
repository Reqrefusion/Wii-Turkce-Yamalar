"""Independent TEX0 graphics audit: exact member data outside text texture payloads."""
from pathlib import Path
import csv,struct,hashlib
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
def sha(x):return hashlib.sha256(x).hexdigest()
def expected(row):
    width,height=int(row['width']),int(row['height']);lines=row['TR'].splitlines()
    assert len(lines)==len(row['EN'].splitlines());g=int(row['gap'])
    for size in range(26,8,-1):
        font=ImageFont.truetype('C:/Windows/Fonts/'+row['font'],size)
        extents=[font.getbbox(line) for line in lines]
        h=sum(y1-y0 for x0,y0,x1,y1 in extents)+g*(len(extents)-1)
        if h<=height-2 and max(x1-x0 for x0,y0,x1,y1 in extents)<=width-4:break
    else:raise AssertionError('fit')
    canvas=Image.new('L',(width,height));drawer=ImageDraw.Draw(canvas);y=(height-h)//2
    for line,(x0,y0,x1,y1) in zip(lines,extents):
        drawer.text((2-x0,y-y0),line,font=font,fill=255);y+=y1-y0+g
    return canvas
def verify_graphics(before,after):
    rr=list(csv.DictReader((ROOT/'ceviri/strap_grafik.csv').open(encoding='utf-8',newline='')))
    assert len(rr)==4 and [(int(r['member']),int(r['offset'])) for r in rr]==[(3,24224),(3,31392),(3,44512),(4,12224)]
    changed_blocks=0
    for k in (3,4):
        b=before[(k,)];q=after[(k,)];assert len(b)==len(q) and b[:4]==q[:4]==b'bres'
        exact=bytearray(q)
        for r in rr:
            if int(r['member'])!=k:continue
            o=int(r['offset']);z=int.from_bytes(b[o+4:o+8],'big');w,h,fmt=map(int,(r['width'],r['height'],r['format']))
            assert sha(b)==r['member_sha256'] and sha(b[o:o+z])==r['source_sha256']
            nameoff=int.from_bytes(b[o+20:o+24],'big');assert b[o+nameoff:b.index(0,o+nameoff)].decode()==r['name']
            assert b[o:o+64]==q[o:o+64] and struct.unpack_from('>HHI',q,o+28)==(w,h,fmt)
            payload=q[o+64:o+z];source=b[o+64:o+z];assert payload!=source
            mask=expected(r);m=mask.load();seen=0
            for y in range((h+7)//8*8):
                for x in range((w+7)//8*8):
                    a=m[x,y] if x<w and y<h else 0
                    block=((y//8)*((w+7)//8)+(x//8))*32
                    if fmt==14:
                        p=block+((y%8)//4*2+(x%8)//4)*8
                        c0,c1,word=struct.unpack_from('>HHI',payload,p)
                        assert c0==65535 and c1==int(r['ink565'],16)
                        sel=(word>>(30-2*((y%4)*4+x%4)))&3
                        n={0:0,2:1,3:2,1:3}[sel]
                        assert n==min(3,(a*3+127)//255)
                    else:
                        assert fmt==0
                        s=payload[block+(y%8)*4+(x%8)//2];n=s&15 if x%2 else s>>4
                        assert n==(a+8)//17
                    seen+=bool(n)
            assert seen>0
            step=8 if fmt==14 else 32
            changed_blocks+=sum(source[j:j+step]!=payload[j:j+step] for j in range(0,len(source),step))
            exact[o+64:o+z]=source
        assert bytes(exact)==b
    print('STRAP HATA 0 | 3 English native CMPR safety textures and 1 native I4 loading texture, changed blocks',changed_blocks)
    return {(3,):after[(3,)],(4,):after[(4,)]}
