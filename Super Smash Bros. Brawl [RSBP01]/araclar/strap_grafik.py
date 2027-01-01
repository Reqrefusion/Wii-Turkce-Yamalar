"""Source-native Brawl English strap safety / loading TEX0 overlays."""
from pathlib import Path
import csv,struct,re
from PIL import Image,ImageDraw,ImageFont
from native_arc import sha,leaves,dec,enc10,repack,prove
ROOT=Path(__file__).resolve().parent.parent
REL='menu2/sc_strap_en.pac'
def rows():
    return list(csv.DictReader((ROOT/'ceviri/strap_grafik.csv').open(encoding='utf-8',newline='')))
def textmask(row):
    w,h=map(int,(row['width'],row['height']));gap=int(row['gap'])
    lines=row['TR'].splitlines();assert len(lines)==len(row['EN'].splitlines())
    assert row['font'] in {'arial.ttf','arialbd.ttf','timesbd.ttf'}
    fp='C:/Windows/Fonts/'+row['font']
    for size in range(26,8,-1):
        f=ImageFont.truetype(fp,size)
        boxes=[f.getbbox(s) for s in lines];heights=[b[3]-b[1] for b in boxes]
        if max(b[2]-b[0] for b in boxes)<=w-4 and sum(heights)+gap*(len(lines)-1)<=h-2:break
    else:raise ValueError('text does not fit')
    p=Image.new('L',(w,h));d=ImageDraw.Draw(p);top=(h-sum(heights)-gap*(len(lines)-1))//2
    for line,bbox,z in zip(lines,boxes,heights):
        d.text((2-bbox[0],top-bbox[1]),line,font=f,fill=255);top+=z+gap
    assert p.getbbox() and p.getbbox()[0]>=1 and p.getbbox()[2]<=w-1
    return p
def texture(old,row):
    assert sha(old)==row['source_sha256'] and old[:4]==b'TEX0'
    z,ver=struct.unpack_from('>II',old,4);assert z==len(old) and ver==1
    w,h,fmt=map(int,(row['width'],row['height'],row['format']))
    assert struct.unpack_from('>HHI',old,28)==(w,h,fmt)
    assert struct.unpack_from('>I',old,16)[0]==64 and struct.unpack_from('>I',old,36)[0]==1
    from bitmap_assets import tex0
    px=tex0(old,row).load();out=bytearray()
    def val(x,y):return px[x,y] if x<w and y<h else 0
    for y in range(0,h,8):
        for x in range(0,w,8):
            if fmt==14:
                ink=int(row['ink565'],16);assert ink<65535
                for yy,xx in ((0,0),(0,4),(4,0),(4,4)):
                    bits=0
                    for j in range(16):
                        n=min(3,(val(x+xx+j%4,y+yy+j//4)*3+127)//255)
                        bits=(bits<<2)|[0,2,3,1][n]
                    out+=struct.pack('>HHI',65535,ink,bits)
            else:
                assert fmt==0
                for yy in range(8):
                    for xx in range(0,8,2):
                        out.append(((val(x+xx,y+yy)+8)//17)<<4|((val(x+xx+1,y+yy)+8)//17))
    assert len(out)==len(old)-64
    return old[:64]+out
def apply_graphics(payload):
    old=dec(payload);m=dict(leaves(old));changes={}
    rr=rows();assert len(rr)==4 and {r['name'] for r in rr}=={'MenBoot00_En','MenBoot01_En','MenBoot02_En','nowloading'}
    for member in (3,4):
        chunk=m[(member,)];new=bytearray(chunk)
        for r in rr:
            if int(r['member'])!=member:continue
            assert sha(chunk)==r['member_sha256']
            o=int(r['offset']);z=int.from_bytes(chunk[o+4:o+8],'big');name_offset=int.from_bytes(chunk[o+20:o+24],'big')
            assert chunk[o+name_offset:].split(b'\0',1)[0].decode()==r['name']
            new[o:o+z]=texture(chunk[o:o+z],r)
        changes[(member,)]=bytes(new)
    packed=repack(old,changes);prove(old,packed,changes)
    out=enc10(packed);assert dec(out)==packed
    return out
