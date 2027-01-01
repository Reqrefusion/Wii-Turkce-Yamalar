"""RMAP01 Camelot LZ + Nintendo TPL extraction/rebuild.

Source containers are read from the user-owned WIT extraction. No original disc writes.
Changed PNGs must keep the same dimensions; only CMPR (format 14) can be replaced.
Format references: gamemasterplc/camelotgcdatatool and Nintendo GX TPL.
"""
import argparse, csv, hashlib, io, struct, os
from pathlib import Path
from collections import defaultdict
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(os.environ['LOCALAPPDATA'])/'Temp/opencode/wii/RMAP01/kaynak/files'
WORK=Path(os.environ['LOCALAPPDATA'])/'Temp/opencode/wii/RMAP01/stpl'
PATCH=ROOT/'yama/riivolution/RMAP01/files'
BANKS=('grp_noeeng','textures_l10n/noeeng')
FORMAT={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),4:(4,4,32),5:(4,4,32),6:(4,4,64),14:(8,8,32)}

def decompress(data):
    if len(data)<5 or data[0]!=1: raise ValueError('not type 1 Camelot')
    target=int.from_bytes(data[1:4],'big'); pos=4; out=bytearray()
    while pos<len(data):
        flag=data[pos];pos+=1
        for bit in (128,64,32,16,8,4,2,1):
            if flag&bit:
                a,b=data[pos:pos+2];pos+=2
                distance=((a&0xf0)<<4)|b
                if distance==0:
                    if len(out)!=target or pos!=len(data): raise ValueError('bad termination')
                    return bytes(out)
                length=a&15
                if not length:length=16+data[pos];pos+=1
                if distance>len(out): raise ValueError('backreference out of bounds')
                for _ in range(length+1):out.append(out[-distance])
            else:out.append(data[pos]);pos+=1
            if len(out)>target:raise ValueError('output overflow')
    raise ValueError('missing terminator')

def compress(raw):
    if len(raw)>0xffffff:raise ValueError('too large')
    ans=bytearray(b'\x01'+len(raw).to_bytes(3,'big'))
    groups=[];flags=0;pos=0;index=defaultdict(list)
    def emit(data,reference=False):
        nonlocal flags
        if reference:flags|=128>>len(groups)
        groups.append(data)
        if len(groups)==8:flush()
    def flush():
        nonlocal flags
        if groups:
            ans.append(flags);ans.extend(b''.join(groups));groups.clear();flags=0
    while pos<len(raw):
        key=raw[pos:pos+3]
        best=0;dist=0
        if len(key)==3:
            for prev in reversed(index[key][-64:]):
                d=pos-prev
                if d>4095:break
                n=3
                while n<272 and pos+n<len(raw) and raw[prev+n]==raw[pos+n]: n+=1
                if n>best:best=n;dist=d
                if n==272:break
        if best>=3:
            if best<=16:emit(bytes((((dist>>8)<<4)|(best-1),dist&255)),True)
            else:emit(bytes(((dist>>8)<<4,dist&255,best-17)),True)
            n=best
        else:emit(raw[pos:pos+1]);n=1
        for i in range(pos,pos+n):
            if i+3<=len(raw):
                bucket=index[raw[i:i+3]]
                bucket.append(i)
                if len(bucket)>128:del bucket[:64]
        pos+=n
    emit(b'\x01\x00',True);flush()
    return bytes(ans)

def entries(data):
    if data[:4]!=bytes.fromhex('0020af30'):raise ValueError('TPL magic')
    count,table=struct.unpack_from('>II',data,4)
    if table+count*8>len(data):raise ValueError('TPL table')
    result=[]
    for i in range(count):
        head,pal=struct.unpack_from('>II',data,table+i*8)
        h,w,fmt,offset=struct.unpack_from('>HHII',data,head)
        if pal or fmt not in FORMAT or not w or not h:raise ValueError(('TPL format',i,pal,fmt))
        tw,th,bs=FORMAT[fmt];size=((w+tw-1)//tw)*((h+th-1)//th)*bs
        if offset+size>len(data):raise ValueError('TPL payload')
        result.append((i,w,h,fmt,offset,size))
    return result

def c565(v):
    r,g,b=v>>11,(v>>5)&63,v&31
    return (r*255//31,g*255//63,b*255//31,255)
def c5a3(v):
    if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
    return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)

def decode(data,info):
    _,w,h,fmt,off,size=info;tw,th,bs=FORMAT[fmt];img=Image.new('RGBA',(w,h));put=img.load()
    def pixel(x,y,c):
        if x<w and y<h:put[x,y]=c
    for y in range(0,h,th):
        for x in range(0,w,tw):
            raw=data[off:off+bs];off+=bs
            if fmt==14:
                for block in range(4):
                    c0,c1,idx=struct.unpack_from('>HHI',raw,block*8)
                    a,b=c565(c0),c565(c1)
                    blend=lambda p,q,n,d:tuple((p[i]*n+q[i]*(d-n))//d for i in range(4))
                    pal=[a,b,blend(a,b,2,3),blend(b,a,2,3)] if c0>c1 else [a,b,blend(a,b,1,2),(0,0,0,0)]
                    xx=x+(block%2)*4;yy=y+(block//2)*4
                    for j in range(16):pixel(xx+j%4,yy+j//4,pal[idx>>(30-j*2)&3])
            else:
                for j in range(tw*th):
                    if fmt==0:v=(raw[j//2]>>(4 if j%2==0 else 0)&15)*17;c=(v,v,v,255)
                    elif fmt==1:v=raw[j];c=(v,v,v,255)
                    elif fmt==2:v=(raw[j]&15)*17;c=(v,v,v,(raw[j]>>4)*17)
                    elif fmt==3:a,v=raw[j*2:j*2+2];c=(v,v,v,a)
                    elif fmt==4:c=c565(int.from_bytes(raw[j*2:j*2+2],'big'))
                    elif fmt==5:c=c5a3(int.from_bytes(raw[j*2:j*2+2],'big'))
                    else:a,r=raw[j*2:j*2+2];g,b=raw[32+j*2:34+j*2];c=(r,g,b,a)
                    pixel(x+j%tw,y+j//tw,c)
    return img

def cmpr_encode(image):
    w,h=image.size;ww=(w+7)&~7;hh=(h+7)&~7
    padded=Image.new('RGBA',(ww,hh));padded.paste(image.convert('RGBA'),(0,0))
    # Pillow's DDS stores DXT1 4x4 blocks in row-major order, little-endian.
    bio=io.BytesIO();padded.save(bio,format='DDS',pixel_format='DXT1')
    raw=bio.getvalue()
    if raw[84:88]!=b'DXT1' or len(raw)!=128+ww*hh//2:raise ValueError('DXT1 encoder')
    payload=raw[128:];out=bytearray();bw=ww//4
    for y in range(0,hh//4,2):
        for x in range(0,bw,2):
            for dy,dx in ((0,0),(0,1),(1,0),(1,1)):
                start=((y+dy)*bw+x+dx)*8
                a,b=struct.unpack_from('<HH',payload,start)
                ix=int.from_bytes(payload[start+4:start+8],'little')
                rev=sum(((ix>>(2*j))&3)<<(30-2*j) for j in range(16))
                out.extend(struct.pack('>HHI',a,b,rev))
    return bytes(out)

def locate():
    for bank in BANKS:
        yield from sorted((SOURCE/bank).rglob('*.stpl'))

def sha(b):return hashlib.sha256(b).hexdigest()

def extract():
    if not SOURCE.is_dir():raise ValueError('selected source absent: '+str(SOURCE))
    original=WORK/'original';original.mkdir(parents=True,exist_ok=True)
    table=[]
    for path in locate():
        name=path.relative_to(SOURCE).as_posix();data=decompress(path.read_bytes())
        for info in entries(data):
            i,w,h,fmt,off,size=info
            dest=original/name/f'{i:03}.png';dest.parent.mkdir(parents=True,exist_ok=True)
            decode(data,info).save(dest)
            table.append([name,i,w,h,fmt,off,size,sha(data[off:off+size]),dest.relative_to(WORK).as_posix()])
    with (WORK/'inventory.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['bank','texture','width','height','format','offset','size','original_sha256','png']);writer.writerows(table)
    print('extracted',len(table),'textures')

def produce():
    import raster_assets
    modified=raster_assets.MODIFIED
    manifest=raster_assets.load_manifest()
    expected={raster_assets.raster_png(r).resolve() for r in manifest.values()}
    assert {p.resolve() for p in modified.rglob('*.png')}==expected, 'persistent target PNG set differs from manifest'
    changed=[]
    for path in locate():
        name=path.relative_to(SOURCE).as_posix();folder=modified/name
        if not folder.is_dir():continue
        source=decompress(path.read_bytes());data=bytearray(source)
        texture_entries={i:(i,w,h,fmt,off,size) for i,w,h,fmt,off,size in entries(source)}
        for png in sorted(folder.glob('*.png')):
            i=int(png.stem);info=texture_entries[i];_,w,h,fmt,off,size=info
            proof=manifest[name,i];assert sha(png.read_bytes())==proof['png_sha256'] and sha(source[off:off+size])==proof['original_sha256']
            with Image.open(png) as img:
                if img.size!=(w,h) or fmt!=14:raise ValueError(('geometry/format',name,i))
                encoded=cmpr_encode(img)
            if len(encoded)!=size or sha(encoded)!=proof['native_sha256']:raise ValueError('size/native target hash mismatch')
            data[off:off+size]=encoded
        if data!=source:
            out=compress(bytes(data))
            assert decompress(out)==bytes(data)
            dest=PATCH/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(out);changed.append(name)
    print('changed banks',len(changed))
    return changed

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=['extract','produce'])
    args=parser.parse_args()
    (extract if args.command=='extract' else produce)()
