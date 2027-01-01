import struct
from PIL import Image

def rgb565(x):return ((x>>11&31)*255//31,(x>>5&63)*255//63,(x&31)*255//31)
def q565(c):return (round(c[0]*31/255)<<11)|(round(c[1]*63/255)<<5)|round(c[2]*31/255)
def palette(a,b):
    c,d=rgb565(a),rgb565(b)
    if a>b:return [(*c,255),(*d,255),(*( (2*x+y)//3 for x,y in zip(c,d)),255),(*( (x+2*y)//3 for x,y in zip(c,d)),255)]
    return [(*c,255),(*d,255),(*( (x+y)//2 for x,y in zip(c,d)),255),(0,0,0,0)]
def cmpr_decode(raw,w,h):
    assert len(raw)==w*h//2 and w%8==h%8==0
    im=Image.new('RGBA',(w,h));px=im.load();p=0
    for y in range(0,h,8):
        for x in range(0,w,8):
            for yy,xx in ((0,0),(0,4),(4,0),(4,4)):
                a,b,idx=struct.unpack_from('>HHI',raw,p);p+=8;pal=palette(a,b)
                for v in range(4):
                    for u in range(4):px[x+xx+u,y+yy+v]=pal[(idx>>(30-2*(v*4+u)))&3]
    return im
def cmpr_encode(im):
    w,h=im.size;assert w%8==h%8==0
    px=im.load();res=bytearray()
    for y in range(0,h,8):
        for x in range(0,w,8):
            for yy,xx in ((0,0),(0,4),(4,0),(4,4)):
                a=[px[x+xx+u,y+yy+v] for v in range(4) for u in range(4)]
                opaque=[c for c in a if c[3]>=128]
                if not opaque:res+=b'\0\0\0\0\xff\xff\xff\xff';continue
                low=min(opaque,key=lambda c:sum(c[:3]));high=max(opaque,key=lambda c:sum(c[:3]))
                c,d=sorted((q565(low),q565(high)))
                if len(opaque)==16 and c!=d:c,d=d,c
                pal=palette(c,d);idx=0
                for v in a:
                    j=3 if v[3]<128 else min(range(4 if c>d else 3),key=lambda j:sum((v[k]-pal[j][k])**2 for k in range(3)))
                    idx=(idx<<2)|j
                res+=struct.pack('>HHI',c,d,idx)
    return bytes(res)
