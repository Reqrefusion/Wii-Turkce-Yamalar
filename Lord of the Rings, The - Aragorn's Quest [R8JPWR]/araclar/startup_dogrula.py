"""Independent native startup strap CMPR validation and legal atlas inventory."""
import csv,struct,gzip,hashlib,re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from dogrula import ROOT,SRC,FST_SHA,sha
BASE=SRC.parent/'startup_audit'
FOLDER=BASE/'files/Data/Startup'
HASH={'strap_16_9_English.btf.gz':'97f5d7c6a2850be9ccb5ae09e2fbf5634d83c172e7670ad556ddeeb35167a404','strap_English.btf.gz':'ed6c4d688a93424bf9c947a4c254ed382e162931318ec7c5b20f1bb055d148ca'}
def rgb(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def block_decode(d):
    a,b,bits=struct.unpack('>HHI',d);p0,p1=rgb(a),rgb(b)
    pal=(p0,p1,tuple((2*x+y)//3 for x,y in zip(p0,p1)),tuple((x+2*y)//3 for x,y in zip(p0,p1))) if a>b else (p0,p1,tuple((x+y)//2 for x,y in zip(p0,p1)),(0,0,0))
    if a<=b:assert all((bits>>(30-2*j))&3!=3 for j in range(16))
    return tuple(pal[(bits>>(30-2*j))&3] for j in range(16))
def unpack(raw):
    assert raw[:4]==b'FTBG' and struct.unpack_from('<II',raw,4)==(len(raw)-8,2);i=12;out=[]
    for j in range(2):
        length=struct.unpack_from('<I',raw,i+4)[0];chunk=raw[i:i+length+8];i+=length+8
        assert chunk[:4]==b'DXTG' and chunk[60:64]==b'1TXD';w,h=struct.unpack_from('>II',chunk,40)
        pw=(w+7)//8*8;assert h==480 and w in (640,853) and len(chunk)==152+pw*h//2
        q=152;blocks={}
        for y in range(0,h,8):
            for x in range(0,pw,8):
                for yy in (0,4):
                    for xx in (0,4):blocks[x+xx,y+yy]=chunk[q:q+8];q+=8
        assert q==len(chunk);out.append((chunk[:152],w,h,blocks))
    assert i==len(raw);return out
def raster(key,tr,rect):
    from home_raster_work import startup
    x0,y0,x1,y1=rect;return startup("strap",key,tr,x1-x0,y1-y0)

def validate_startup(xml,fpaths,preview=False):
    assert sha((BASE/'sys/fst.bin').read_bytes())==FST_SHA
    dol=(SRC.parent/'pal_audit/sys/main.dol').read_bytes();assert sha(dol)=='02afc045f267273cbbe06ce76409f351d6403af0d555c5147ab5f70acede305b'
    assert not re.search(rb'(?i)(?<![a-z])legal(?:0\.fnc|\.btf)?\x00',dol)
    legal=[k for k in fpaths if 'legal' in k.lower()];assert legal==['/Data/font/legal0.fnc']
    assert b'%s0.fnc\x00%s.btf\x00' in dol
    print('LEGAL SOURCE AUDIT HATA 0 | legal0.fnc only, no dedicated legal atlas or standalone DOL literal; runtime route unresolved')
    rows={r['key']:r for r in csv.DictReader((ROOT/'ceviri/startup_strap.csv').open(encoding='utf-8',newline=''))};assert set(rows)=={'common','A','B'}
    size=changed=regions=0;preview_images=[]
    for filename,hsh in HASH.items():
        disc='/Data/Startup/'+filename;original=(FOLDER/filename).read_bytes();assert len(original)==fpaths[disc] and sha(original)==hsh
        nodes=[n for n in xml.findall('.//file') if n.attrib['disc']==disc];assert len(nodes)==1 and nodes[0].attrib['external']=='R8JPWR/files'+disc
        patched=(ROOT/'yama/riivolution'/nodes[0].attrib['external']).read_bytes();size+=len(patched)
        a,b=unpack(gzip.decompress(original)),unpack(gzip.decompress(patched))
        for j,((head,w,h,old),(head1,w1,h1,new)) in enumerate(zip(a,b)):
            assert head==head1 and (w,h)==(w1,h1) and set(old)==set(new)
            key='A' if j==0 else 'B'
            rects={'common':(144,360,704,436) if w==853 else (40,360,600,436),
                   key:(376 if j==0 else 400,224,684,272 if j==0 else 324) if w==853 else (272 if j==0 else 296,224,576,272 if j==0 else 324)}
            # Entire gray text ink, including the leftmost original letters, must be contained.
            gx0,gy0,gx1,gy1=rects[key]
            for (xx,yy),bb in old.items():
                if (368 if w==853 else 260)<=xx<gx1 and gy0<=yy<gy1 and xx<gx0:
                    assert all(min(v)>190 for v in block_decode(bb)), (filename,j,xx,yy)
            selected=set()
            for typ,rect in rects.items():
                x0,y0,x1,y1=rect;mask=raster(typ,rows[typ]['TR'],rect);ink=rgb(0x0d7b if typ=='common' else 0x632c)
                white=(255,255,255);pal=(white,ink,tuple((2*a+b)//3 for a,b in zip(white,ink)),tuple((a+2*b)//3 for a,b in zip(white,ink)))
                assert mask.getbbox() and mask.getbbox()[0]>=2 and mask.getbbox()[1]>=2
                changed_here=0
                for y in range(y0,y1,4):
                    for x in range(x0,x1,4):
                        p=(x,y);assert p not in selected;selected.add(p);before=block_decode(old[p]);actual=block_decode(new[p])
                        if typ=='common':assert all(r<=g+15 and g<=b+15 for r,g,b in before)
                        else:assert all(max(v)-min(v)<=15 for v in before)
                        al=[mask.getpixel((x-x0+xx,y-y0+yy)) for yy in range(4) for xx in range(4)]
                        expected=tuple(pal[0 if v<43 else 2 if v<128 else 3 if v<213 else 1] for v in al)
                        assert actual==expected,(filename,j,typ,p)
                        if all(v==white for v in before) and not any(al):assert new[p]==old[p]
                        changed_here+=new[p]!=old[p]
                assert changed_here>0;changed+=changed_here;regions+=1
            assert all(old[k]==new[k] for k in old if k not in selected)
            if preview:
                im=Image.new('RGB',((w+7)//8*8,h))
                for (x,y),d in new.items():
                    for k,v in enumerate(block_decode(d)):im.putpixel((x+k%4,y+k//4),v)
                preview_images.append(im.crop((0,0,w,h)))
    assert regions==8
    if preview:
        sh=Image.new('RGB',(2*560,2*400),(224,224,224))
        for j,im in enumerate(preview_images):im.thumbnail((560,400));sh.paste(im,((j%2)*560,(j//2)*400))
        sh.save(BASE/'strap_patched_preview.png')
    print('STARTUP STRAP HATA 0 | 3 unique EN text regions,',regions,'physical;',changed,'changed CMPR blocks, every other block/native header exact;',size,'B')
    return size
