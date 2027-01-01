"""Independent pixel/byte-scope validation for clubhouse text textures."""
import hashlib,struct
import numpy as np
from painted_dogrula import resources,decode
from clubhouse_graphics import rows,roi,SOLD_BOXES,sold_patch,sound_patch
def sha(b):return hashlib.sha256(b).hexdigest()
def directory(raw):
    p=resources(raw)[b'clubhouse']
    assert tuple(q[0] for q in p)==(0x41033,0x201034,0x201035,0x40002)
    meta=p[0][2];pal=p[1][2];base=struct.unpack_from('<I',meta,8)[0]
    count=struct.unpack_from('>H',meta,4)[0];names=meta[24:base].split(b'\0')[:count]
    data_at=p[2][1];data=p[2][2];out={}
    for j,name in enumerate(names):
        off=base+j*92;w,h=struct.unpack_from('>HH',meta,off+52)
        fmt=struct.unpack_from('>H',meta,off+64)[0]
        start,paloff=struct.unpack_from('>II',meta,off+72)
        end=struct.unpack_from('>I',meta,off+92+72)[0] if j+1<count else len(data)
        assert 0<=start<end<=len(data)
        out[name.decode()]=(w,h,fmt,data_at+start,end-start,paloff)
    return out,meta,pal
def native_ci4(d,w,h):
    assert len(d)==w*h//2
    a=np.empty((h,w),dtype=np.uint8)
    for y in range(h):
        for x in range(w):
            v=d[((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2]
            a[y,x]=v&15 if x%2 else v>>4
    return a
def verify_clubhouse(root,original,patched):
    a,ma,pa=directory(original);b,mb,pb=directory(patched)
    assert ma==mb and pa==pb and a.keys()==b.keys()
    restored=bytearray(patched);ts=rows(root)
    names={r['texture'] for r in ts};assert names=={'CH_CostumeBookPageSOLD','CH_SoundOptionLabels_d'}
    blocks=pixels=0
    for name in names:
        w,h,fmt,o,n,p=a[name];W,H,F,O,N,P=b[name]
        assert (w,h,fmt,n,p)==(W,H,F,N,P)
        old=original[o:o+n];new=patched[O:O+N]
        rr=[r for r in ts if r['texture']==name];assert all(sha(old)==r['source_sha256'] for r in rr)
        if fmt==8:
            pal=pa[p:p+32];assert sha(pal)==rr[0]['palette_sha256']
            assert new==sold_patch(old,pal,rr[0])
            start=0
            for lv,(x,y,X,Y) in enumerate(SOLD_BOXES):
                W,H=w>>lv,h>>lv;L=W*H//2;u=native_ci4(old[start:start+L],W,H);v=native_ci4(new[start:start+L],W,H)
                mask=np.zeros((H,W),bool);mask[y:Y,x:X]=True
                assert np.array_equal(u[~mask],v[~mask])
                assert (u[mask]!=v[mask]).any()
                pixels+=int((u!=v).sum());start+=L
            assert start==n
        else:
            assert fmt==14 and len(rr)==6 and new==sound_patch(old,rr)
            start=0
            for lv in range(5):
                W,H=w>>lv,h>>lv;L=W*H//2
                aa=old[start:start+L];bb=new[start:start+L];u=decode(aa,W,H);v=decode(bb,W,H)
                assert (v[:,:,3]==255).all()
                if lv==0:
                    mask=np.zeros((H,W),bool)
                    for r in rr:
                        x,y,X,Y=roi(r);assert not mask[y:Y,x:X].any();mask[y:Y,x:X]=True
                        assert (v[y:Y,x:X,:3].max(2)>160).any() and not np.array_equal(u[y:Y,x:X],v[y:Y,x:X])
                    assert np.array_equal(u[~mask],v[~mask])
                count=sum(aa[i:i+8]!=bb[i:i+8] for i in range(0,L,8));assert count>0
                blocks+=count;start+=L
            assert start==n
        # Restore exactly the authorized texture(s) in a memory-only view; the existing
        # independent font/text validator then proves every other resource unchanged.
        restored[O:O+N]=old
    print('CLUBHOUSE HATA 0: 7 labels; 5 CMPR / 4 CI4 mip levels;',blocks,'CMPR blocks;',pixels,'CI4 indices; original palette/border and non-target assets preserved.')
    return bytes(restored)
