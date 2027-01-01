"""Independent source/CSV/native DDS+TGA proof. No producer invocation."""
import csv,hashlib,io,struct
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import chunks,G

@lru_cache(None)
def manifest():
    with (G/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f: rr=list(csv.DictReader(f))
    expected={f'strap{a}_{d}_English{u}.bmp' for a in ('A','B') for d in ('640x480','16_9_853x480') for u in ('','_UK')}
    assert {r['texture'] for r in rr}==expected and len(rr)==8
    for row in rr:
        n=row['texture'];a=n.startswith('strapA');uk='_UK' in n
        en=('Be sure you have enough space\naround you during game play.' if uk else 'Allow adequate room around you\nduring game play.') if a else ('When using a controller\nconnected to the Wii Remote,\nput the wrist strap through\nthe Connector Hook.' if uk else 'When using a controller\nconnected to the Wii Remote,\nput the wrist strap\nthrough the connector hook.')
        assert row['EN_gray']==en and row['EN_blue']=='Put on and tighten the wrist strap.\nHold the Wii Remote securely and do not let go of it.\nUse the Wii Remote Jacket.' and row['codec']=='DDS DXT1 + TGA CI8'
        assert len(row['TR_gray'].splitlines())==(2 if a else 3) and len(row['TR_blue'].splitlines())==3
    return {r['texture']:r for r in rr}

def name(b,p,s):
    a=b[p+12:p+s];return a[1:1+a[0]].rstrip(b'\0').decode('ascii')

def tile(b,q,s,t):
    (i,p,z,l),=list(chunks(b,q+s,q+t));assert i==0x19002 and z==l and p+l==q+t
    data=b[p+16:p+z];assert len(data)==struct.unpack_from('<I',b,p+12)[0]
    return data

def verify(a,b,p,s,t,q,v,w):
    n=name(a,p,s); row=manifest()[n];assert n==name(b,q,v) and s==v and t==w and a[p+12:p+s]==b[q+12:q+v] and hashlib.sha256(a[p:p+t]).hexdigest()==row['source_sha256']
    aa=list(chunks(a,p+s,p+t));bb=list(chunks(b,q+v,q+w));assert len(aa)==len(bb)==(10 if '16_9' in n else 8)
    offs=[0,0];tiles=[]
    for (i,x,z,l),(j,y,zz,ll) in zip(aa,bb):
        assert i==j==0x19001 and z==zz and l==ll and a[x+12:x+z]==b[y+12:y+zz]
        old,new=tile(a,x,z,l),tile(b,y,zz,ll);assert len(old)==len(new)
        src,dst=Image.open(io.BytesIO(old)),Image.open(io.BytesIO(new));src.load();dst.load();assert src.size==dst.size and src.mode==dst.mode and src.height==256
        layer=0 if old.startswith(b'DDS ') else 1;tiles.append((old,new,src,dst,layer,offs[layer]));offs[layer]+=src.width
    wide='16_9' in n;off=106 if wide else 0;is_a=n.startswith('strapA');gx=(276 if is_a else 299)+off;bx=74+off
    # Independent geometry: original text, on the 32px-spaced lower row.
    left={(False,True):272,(False,False):292,(True,True):376,(True,False):400}[wide,is_a]
    right=716 if wide else 608
    areas=[[(left,224,right,256)],[(left+32,0,640+off,68),(72+off,108,637+off,184)]]
    # Reconstruct logical two-row layout independently for the CSV's expected raster.
    whole=Image.new('RGBA',(offs[1],512),'white')
    for old,new,src,dst,layer,x in tiles:whole.paste(ImageOps.flip(src) if layer==0 else src.convert('RGBA'),(x+(32 if layer==0 else 0),layer*256))
    d=ImageDraw.Draw(whole)
    for layer,rs in enumerate(areas):
        ox=32 if layer==0 else 0;oy=layer*256
        for l,t0,r,z in rs:d.rectangle((l+ox,t0+oy,r+ox-1,z+oy-1),fill=(255,255,255,255) if layer==0 else (254,254,254,255))
    font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',20)
    for i,line in enumerate(row['TR_gray'].splitlines()):
        assert line and d.textlength(line,font=font)<=640+off-gx-32;d.text((gx+32,221+25*i),line,font=font,fill=(104,104,104,255))
    font=ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf',22)
    for i,line in enumerate(row['TR_blue'].splitlines()):
        assert line and d.textlength(line,font=font)<=637+off-bx;d.text((bx,360+27*i),line,font=font,fill=(0,173,218,255))
    counts=[0,0]
    for old,new,src,dst,layer,x in tiles:
        width,height=src.size;ox=32 if layer==0 else 0;oy=layer*256
        cut=whole.crop((x+ox,oy,x+ox+width,oy+height));crop=[]
        for l,t0,r,z in areas[layer]:
            l=max(0,l-x);r=min(width,r-x)
            if l<r:crop.append((l,t0,r,z))
        if not crop:assert old==new;continue
        if layer==0:
            assert old[:128]==new[:128] and old[84:88]==b'DXT1';f=io.BytesIO();ImageOps.flip(cut).save(f,format='DDS',pixel_format='DXT1');proof=f.getvalue();assert len(proof)==len(new)
            for yy in range(0,height,4):
                for xx in range(0,width,4):
                    pos=128+(yy//4*(width//4)+xx//4)*8;changed=any(l<=xx<r and 256-z<=yy<256-t0 for l,t0,r,z in crop)
                    assert new[pos:pos+8]==(proof if changed else old)[pos:pos+8]
            counts[0]+=sum(v!=w for v,w in zip(src.getdata(),dst.getdata()))
        else:
            assert old[:1042]==new[:1042] and old[:8]==bytes.fromhex('0001010000000120') and old[16:18]==b'\x08\x20' and len(old)==1042+width*height
            assert old[1042:]==src.tobytes() and new[1042:]==dst.tobytes();pal=[(r,g,b,a) for b,g,r,a in struct.iter_unpack('4B',old[18:1042])];memo={};pixels=cut.load();ss=src.load();dd=dst.load()
            for yy in range(height):
                for xx in range(width):
                    before=ss[xx,yy];after=dd[xx,yy];allowed=any(l<=xx<r and t0<=yy<z for l,t0,r,z in crop)
                    if not allowed:assert before==after;continue
                    pixel=pixels[xx,yy]
                    if pal[before]==pixel:assert after==before
                    else:
                        if pixel not in memo:memo[pixel]=min(range(256),key=lambda i:sum((v-w)**2 for v,w in zip(pixel,pal[i])))
                        assert after==memo[pixel]
                    counts[1]+=before!=after
    assert all(v>100 for v in counts);print('STRAP HATA 0',n,counts);return sum(counts)
