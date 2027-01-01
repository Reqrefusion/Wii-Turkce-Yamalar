import csv,struct,hashlib
from collections import defaultdict
from colours_codec import u8
def rows(root):
    result=defaultdict(list)
    for r in csv.DictReader((root/'ceviri'/'ui_labels.csv').open(encoding='utf-8-sig')):
        result[r['archive']].append(r)
    return result
def check(first,second,name,labels):
    assert len(first)==len(second)
    m={a:(o,l) for a,o,l,_ in u8(first)};assert u8(first)==u8(second)
    allowed=set();used=0
    for r in labels[name]:
        o,l=m[r['member']];count=struct.unpack_from('>I',first,o+4)[0];table=struct.unpack_from('>I',first,o+8)[0]
        idx,x,y,w,h=map(int,(r['index'],r['x'],r['y'],r['w'],r['h']));assert idx<count
        hdr=struct.unpack_from('>I',first,o+table+idx*8)[0]
        H,W,F,data=struct.unpack_from('>HHII',first,o+hdr);assert F in (2,5)
        assert x+w<=W and y+h<=H and x>=0 and y>=0
        tilew=8 if F==2 else 4;stride=(W+tilew-1)//tilew;start=o+data
        assert hashlib.sha256(first[start:start+stride*((H+3)//4)*32]).hexdigest()==r['source_sha']
        hits=0;oldalpha=newalpha=0;colorhits=0
        for yy in range(y,y+h):
            for xx in range(x,x+w):
                if F==2:
                    k=start+32*(stride*(yy//4)+xx//8)+8*(yy%4)+xx%8
                    assert k not in allowed;allowed.add(k);hits+=first[k]!=second[k]
                    oldalpha+=first[k]>>4!=0;newalpha+=second[k]>>4!=0
                else:
                    assert r['style'] in ('hud','hud_white','hud_red','record','clear_banner') or r['style'].startswith('rating_')
                    k=start+32*(stride*(yy//4)+xx//4)+2*(4*(yy%4)+xx%4)
                    assert k not in allowed and k+1 not in allowed;allowed.update((k,k+1))
                    ov=int.from_bytes(first[k:k+2],'big');nv=int.from_bytes(second[k:k+2],'big')
                    hits+=ov!=nv;oldalpha+=bool(ov&0xf000);newalpha+=bool(nv&0xf000)
                    if r['style']=='clear_banner':
                        assert (ov>>12)==(nv>>12)==6
                        assert (nv>>8)&15==15 and (nv>>4)&15==nv&15
                        colorhits+=bool(nv&15==15)
                    elif nv&0x8000:
                        red,green,blue=(nv>>10)&31,(nv>>5)&31,nv&31
                        colorhits+=({'hud': red<=4 and green>=20 and blue>=20,'hud_white':min(red,green,blue)>=20,'hud_red':red>=20 and green<=4 and blue<=4,'record':red>=15 and green>=15 and blue<=10,'rating_gold':red>=20 and green>=12 and blue<=3,'rating_pink':red>=20 and blue>=12 and red>green,'rating_blue':blue>=20 and green>=12 and blue>red,'rating_red':red>=20 and red>green+5 and red>blue+5,'rating_green':green>=18 and red<14 and blue<14,'rating_slam':red>=20 and blue<12 and red>green}[r['style']])
        assert oldalpha and newalpha,(name,r)
        assert (hits==0 if r['EN']==r['TR'] else hits>0),(name,r)
        if F==5:assert colorhits>0,(name,r)
        used+=1
    changed={i for i,(a,b) in enumerate(zip(first,second)) if a!=b}
    assert changed and changed<=allowed
    return used
