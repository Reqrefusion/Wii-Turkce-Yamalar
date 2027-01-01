"""Independent CSV and native CMPR source proof; producer not invoked."""
import csv,collections,hashlib
from PIL import Image,ImageDraw,ImageFont
from edb_codec import ROOT
from strap_codec import BASE,SIZE,SEC,SEC_SIZE,SHA,LANG,TEX,load_source,level_map,blocks,decode,encode

REG={"A":((464,240,772,288),(232,376,792,452)),"B":((484,240,772,340),(232,376,792,452))}
SAFE={"A":((448,232,800,320),(224,376,800,464)),"B":((464,232,800,352),(224,376,800,464))}
BG=(247,244,255,255)

def verify(new):
    b=load_source();old=b[SEC:SEC+SEC_SIZE];assert len(new)==len(old)==SEC_SIZE
    with (ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    assert [r['screen'] for r in rows]==['A','B'] and [r['tiles'] for r in rows]==['0,1','2,3']
    expected=bytearray(old);counts=collections.Counter()
    for s,row in enumerate(rows):
        key=row['screen'];assert row['section']=='08030002'
        assert row['EN_gray']==('Allow adequate room around you\nduring game play.' if key=='A' else 'When using a controller\nconnected to the Wii Remote,\nput the wrist strap\nthrough the connector hook.')
        assert row['EN_blue']=='Put on and tighten the wrist strap.\nHold the Wii Remote securely and do not let go of it.\nUse the Wii Remote Jacket.'
        im=Image.new('RGBA',(1024,512));ts=TEX[s*2:s*2+2]
        for j,p in enumerate(ts):im.paste(decode(b[p:p+131072],512),(j*512,0))
        import os
        if os.environ.get("RIAP52_STRAP_MODE")!="generated":
            from strap_work import render
            im=render([im.crop((0,0,512,512)),im.crop((512,0,1024,512))],row)
        else:
            d=ImageDraw.Draw(im)
            for l,t,r,z in REG[key]:d.rectangle((l,t,r-1,z-1),fill=BG)
            f=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',20);lines=row['TR_gray'].splitlines();assert len(lines)==(2 if key=='A' else 3);x=465 if key=='A' else 488
            for j,line in enumerate(lines):
                assert line and d.textlength(line,font=f)<=REG[key][0][2]-x;d.text((x,238+j*25),line,font=f,fill=(90,90,96,255))
            f=ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf',23);lines=row['TR_blue'].splitlines();assert len(lines)==3
            for j,line in enumerate(lines):
                assert line and d.textlength(line,font=f)<=REG[key][1][2]-233;d.text((233,374+j*26),line,font=f,fill=(0,170,217,255))
        for tile,p in enumerate(ts):
            for lv,size,start,length in level_map(p):
                before=b[start:start+length];after=new[start-SEC:start-SEC+length]
                if lv>4:assert before==after;continue
                src=decode(before,size);target=im.resize((size*2,size),Image.Resampling.LANCZOS).crop((tile*size,0,(tile+1)*size,size));encoded=encode(target)
                for x,y,o in blocks(size):
                    sc=2**lv;foot=((tile*size+x)*sc,y*sc,(tile*size+x+4)*sc,(y+4)*sc);l,t,r,z=foot
                    hit=any(l<rr and ll<r and t<bb and tt<z for ll,tt,rr,bb in REG[key]);inside=any(ll<=l and r<=rr and tt<=t and z<=bb for ll,tt,rr,bb in (REG[key] if lv==0 else SAFE[key]))
                    rgba=[src.getpixel((xx,yy)) for yy in range(y,y+4) for xx in range(x,x+4)]
                    # Only neutral and cyan source text/background blocks, never colored artwork.
                    color=all(a==255 and ((abs(r-g)<25 and b>=r-12) or (b>=g and g>=r and g>=110)) for r,g,b,a in rgba)
                    block=before[o:o+8]
                    if hit and inside and color:
                        block=encoded[o:o+8]
                        if lv==0 and all(target.getpixel((xx,yy))==BG for yy in range(y,y+4) for xx in range(x,x+4)):
                            assert before[:8]==bytes.fromhex('f7bff79fffffffff');block=before[o:o+8] if all(px==BG for px in rgba) else before[:8]
                    assert after[o:o+8]==block,(key,tile,lv,x,y)
                    if block!=before[o:o+8]:expected[start-SEC+o:start-SEC+o+8]=block;counts[lv]+=1
    assert bytes(expected)==new and all(counts[i] for i in range(5))
    print('STRAP HATA 0; two screens / four native CMPR tiles; changed blocks by mip',dict(counts));return dict(counts)
