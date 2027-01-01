"""Independent source/target GX texture bounds and exact untouched raw bytes."""
import csv,hashlib,struct
PATH='StrapReminder/en.tpl'
def verify(game,source,out):
    a=(source/PATH).read_bytes();b=(out/PATH).read_bytes()
    assert hashlib.sha256(a).hexdigest()=='bd950a4e0bfaaa5e39745af53dfd3f61e793877ce1be7e5bbdcb6c6d5f131aa2'
    assert len(a)==len(b)==2457728 and a[:128]==b[:128]
    rows=list(csv.DictReader((game/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')))
    expected={(0,272,223,600,275,'gray'),(0,40,360,610,438,'cyan'),(1,294,223,600,324,'gray'),(1,40,360,610,438,'cyan')}
    replaced=bytearray(b);ct=0
    assert len(rows)==4
    for r in rows:
        n,x0,y0,x1,y1=map(int,(r['texture'],r['x0'],r['y0'],r['x1'],r['y1']))
        expected.remove((n,x0,y0,x1,y1,r['style']))
        assert r['EN'] and r['TR']
        ptr=struct.unpack_from('>I',a,12+8*n)[0];h,w,fmt,offset=struct.unpack_from('>HHII',a,ptr)
        assert (w,h,fmt)==(640,480,6)
        changed=nonwhite=0
        for by in range(0,h,4):
            for bx in range(0,w,4):
                pos=offset+64*((by//4)*160+bx//4)
                for k in range(16):
                    x,y=bx+k%4,by+k//4
                    if not (x0<=x<x1 and y0<=y<y1):continue
                    ar=pos+2*k;gb=ar+32
                    oa,orr=a[ar:ar+2];og,ob=a[gb:gb+2];na,nr=b[ar:ar+2];ng,nb=b[gb:gb+2]
                    assert oa==na==255
                    if r['style']=='gray':assert orr==og==ob and nr==ng==nb
                    else:assert orr<=og+8<=ob+16 and nr<=ng<=nb
                    changed+=((orr,og,ob)!=(nr,ng,nb))
                    nonwhite+=(nr,ng,nb)!=(255,255,255)
                    replaced[ar:ar+2]=a[ar:ar+2];replaced[gb:gb+2]=a[gb:gb+2]
        assert changed>1000 and nonwhite>1000
        ct+=changed
    assert not expected and bytes(replaced)==a
    print('STRAP HATA 0: 4 text rectangles, 2 RGBA8 textures,',ct,'changed pixels; exact bytes outside text.')
    return ct
