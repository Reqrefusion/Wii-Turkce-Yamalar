"""Independent verifier for source-native Warning/WarningUk/ESRB CMPR text."""
import csv, gzip, struct
from PIL import Image,ImageDraw,ImageFont
from dogrula import ROOT,SRC,FST_SHA,sha
from startup_dogrula import block_decode,rgb
BASE=SRC.parent/'startup_audit'
HASH={'Warning.btf':'eee94a48a20a3f39f5870b1ee0f257646bbd96f4ef9e32a88c36b6db00aa0f46','WarningUk.btf':'aa85b85aa6c1e86c0c588047b3ad7ec0f62ee0f2398adf9aad56cd4840824abf','ESRBWarning.btf.gz':'b396d5a80a79a2b644bb5d5fd5248dd73ec6cc6f78abb354139449e0458d3db3'}
# Independent, explicit source region inventory. Warning icons and URLs are excluded.
AREAS={
 ('Warning.btf',0): [('title',(84,52,576,88),{(84,76),(84,80),(84,84),(88,80),(88,84)}),('body_us',(40,108,568,248),set()),('extra_us',(32,280,576,304),set())],
 ('WarningUk.btf',0): [('title',(72,52,576,88),{(72,76),(72,80),(72,84),(76,80),(76,84)}),('body_uk',(40,108,568,248),set()),('extra_uk',(32,268,576,316),set())],
 ('Warning.btf',1): [('prompt',(0,8,608,40),set())],
 ('WarningUk.btf',1): [('prompt',(0,8,608,40),set())],
 ('ESRBWarning.btf.gz',0): [('esrb',(4,16,412,104),set())]}
STYLE={'title':('arialbd.ttf',28,0),'body_us':('arial.ttf',21,35),'body_uk':('arial.ttf',21,35),'extra_us':('arialbd.ttf',16,0),'extra_uk':('arialbd.ttf',16,25),'prompt':('arialbd.ttf',24,0),'esrb':('arialbd.ttf',23,26)}
def decode_file(name,b):
    zipped=name.endswith('.gz');raw=gzip.decompress(b) if zipped else b
    n=1 if zipped else 2;assert raw[:4]==(b'FTBG' if zipped else b'FTBX') and struct.unpack_from('<II',raw,4)==(len(raw)-8,n)
    pos=12;result=[]
    for j in range(n):
        length=struct.unpack_from('<I',raw,pos+4)[0]+8;chunk=raw[pos:pos+length];pos+=length
        assert len(chunk)==length and chunk[:4]==(b'DXTG' if zipped else b'TXET')
        w,h=struct.unpack_from('>II' if zipped else '<II',chunk,40 if zipped else 24)
        assert (w,h)==((418,128) if zipped else (608,448 if j==0 else 48))
        assert chunk[60:64]==b'1TXD' if zipped else chunk[40:44]==b'DXT1'
        pw=(w+7)//8*8;ph=(h+7)//8*8;head=128 if zipped else 100
        assert len(chunk)==head+pw*ph//2
        blocks={};q=head
        for y in range(0,ph,8):
            for x in range(0,pw,8):
                for yy,xx in ((0,0),(0,4),(4,0),(4,4)):
                    blocks[(x+xx,y+yy)]=chunk[q:q+8];q+=8
        assert q==length;result.append((chunk[:head],blocks))
    assert pos==len(raw);return raw[:12],result

def raster(key,tr,rect):
    from home_raster_work import startup
    x0,y0,x1,y1=rect;return startup("warning",key,tr,x1-x0,y1-y0)

def validate_warning(xml,fpaths):
    assert sha((BASE/'sys/fst.bin').read_bytes())==FST_SHA
    rows={r['key']:r for r in csv.DictReader((ROOT/'ceviri/startup_warning.csv').open(encoding='utf-8',newline=''))};assert set(rows)==set(STYLE) and all(r['TR'] and r['EN']!=r['TR'] for r in rows.values())
    seen=set();size=changed=regions=0
    for name,expected_hash in HASH.items():
        disc='/Data/Startup/'+name;source=(BASE/'files/Data/Startup'/name).read_bytes();assert len(source)==fpaths[disc] and sha(source)==expected_hash
        nodes=[n for n in xml.findall('.//file') if n.attrib['disc']==disc];assert len(nodes)==1 and nodes[0].attrib['external']=='R8JPWR/files'+disc
        patched=(ROOT/'yama/riivolution'/nodes[0].attrib['external']).read_bytes();size+=len(patched)
        ah,a=decode_file(name,source);bh,b=decode_file(name,patched);assert ah==bh and len(a)==len(b)
        for j,((old_head,old),(new_head,new)) in enumerate(zip(a,b)):
            assert old_head==new_head and set(old)==set(new);covered=set()
            for key,(x0,y0,x1,y1),exceptions in AREAS[(name,j)]:
                mask=raster(key,rows[key]['TR'],(x0,y0,x1,y1));cyan=key=='esrb';white=(255,255,255);black=(0,0,0);ink=rgb(0x0d7b) if cyan else white;bg=white if cyan else black
                palette=(white,ink if cyan else black,tuple((2*a+b)//3 for a,b in zip(white,ink if cyan else black)),tuple((a+2*b)//3 for a,b in zip(white,ink if cyan else black)))
                count=0
                for y in range(y0,y1,4):
                    for x in range(x0,x1,4):
                        xy=(x,y);assert xy not in covered;alpha=[mask.getpixel((x-x0+xx,y-y0+yy)) for yy in range(4) for xx in range(4)]
                        if xy in exceptions:assert not any(alpha) and old[xy]==new[xy];continue
                        covered.add(xy);before=block_decode(old[xy]);after=block_decode(new[xy]);assert all(r<=g+15 and g<=b+15 for r,g,b in before) if cyan else all(max(c)-min(c)<=15 for c in before)
                        idx=(lambda u: 0 if u<43 else 2 if u<128 else 3 if u<213 else 1) if cyan else (lambda u: 1 if u<43 else 3 if u<128 else 2 if u<213 else 0)
                        assert after==tuple(palette[idx(u)] for u in alpha),(name,j,key,xy)
                        if not any(alpha) and all(c==bg for c in before):assert old[xy]==new[xy]
                        count+=old[xy]!=new[xy]
                assert count;changed+=count;regions+=1;seen.add(key)
            assert all(old[xy]==new[xy] for xy in old.keys()-covered)
    assert seen==set(STYLE) and regions==9
    print('STARTUP WARNING HATA 0 |',len(seen),'unique text regions,',regions,'physical;',changed,'changed CMPR blocks; all icons, URLs, nontext blocks and headers exact;',size,'B')
    return size
