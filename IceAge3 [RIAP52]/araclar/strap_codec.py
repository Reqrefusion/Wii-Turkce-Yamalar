"""GEOM native CMPR layout for exact source Wii safety textures."""
import struct,io,re,hashlib
from PIL import Image
from edb_codec import sections,source,u32
BASE=512247808
SIZE=4212448
SHA='18c0065bdc9b55f394ef9d2841d44517f9526d09bfe5a9163cf13e9aaabf8ba4'
LANG=0x08030002
SEC=6112
SEC_SIZE=701056
PAD_START=SEC//2048*2048
PAD_END=(SEC+SEC_SIZE+2047)//2048*2048
PAD_SIZE=PAD_END-PAD_START
SEC_SHA='faadd5bcd5ebabc82e141106407294cc6fe56c45286a224868f7ca655314f64c'
TEX=(7392,182368,357344,532320)
SIG=bytes.fromhex('0020af30000000010000000c0000001400000000')
def load_source():
    b=source(BASE,SIZE);assert hashlib.sha256(b).hexdigest()==SHA
    a=sections(b)[1];assert a[1]==(LANG,SEC,SEC+SEC_SIZE,0) and hashlib.sha256(b[SEC:SEC+SEC_SIZE]).hexdigest()==SEC_SHA
    assert tuple(p.start()+64 for p in re.finditer(SIG,b[SEC:SEC+SEC_SIZE]))==tuple(t-SEC for t in TEX)
    return b

def level_map(p):
    for level in range(10):
        size=512>>level;sz=max(8,size)**2//2;yield level,size,p,sz;p+=sz

def blocks(size):
    w=max(8,size)
    for y in range(0,w,8):
        for x in range(0,w,8):
            a=(y//8*(w//8)+x//8)*32
            for s in range(4):yield x+4*(s%2),y+4*(s//2),a+s*8

def reverse(x):return ((x&3)<<6)|((x&12)<<2)|((x&48)>>2)|(x>>6)
def native_block(d):return d[:2][::-1]+d[2:4][::-1]+bytes(map(reverse,d[4:]))
def decode(raw,size):
    w=max(8,size);out=bytearray(w*w//2)
    for x,y,a in blocks(size):
        o=(y//4*(w//4)+x//4)*8;out[o:o+8]=native_block(raw[a:a+8])
    hdr=bytearray(128);hdr[:4]=b'DDS ';struct.pack_into('<7I',hdr,4,124,0x81007,w,w,len(out),0,0);struct.pack_into('<II4s',hdr,76,32,4,b'DXT1');struct.pack_into('<I',hdr,108,0x1000)
    return Image.open(io.BytesIO(hdr+out)).convert('RGBA').crop((0,0,size,size))

def encode(im):
    w=im.width;assert w==im.height and w>=8;f=io.BytesIO();im.save(f,format='DDS',pixel_format='DXT1');raw=f.getvalue();assert raw[84:88]==b'DXT1' and len(raw)==128+w*w//2
    out=bytearray(w*w//2)
    for x,y,a in blocks(w):
        o=128+(y//4*(w//4)+x//4)*8;out[a:a+8]=native_block(raw[o:o+8])
    return bytes(out)
