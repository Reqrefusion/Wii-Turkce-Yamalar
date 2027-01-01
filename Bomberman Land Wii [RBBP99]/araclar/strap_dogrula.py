"""Independent CMPR texture and untouched illustration verifier."""
from pathlib import Path
import csv,hashlib,struct
import atlas_incele as atlas
ROOT=Path(__file__).resolve().parents[1]
def verify_strap(old,new):
    assert len(old)==len(new)==307456
    assert hashlib.sha256(old).hexdigest()=='cc3379ed6723db8b810e3a48ea7eba14e2f574e4a53628f323fcd80c49a085ac'
    a=list(atlas.tpl(old));b=list(atlas.tpl(new));assert len(a)==len(b)==2
    rows=list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')));assert len(rows)==4
    allowed=set();changed=0
    for i,(src,dst) in enumerate(zip(a,b)):
        assert src[:6]==dst[:6] and src[7:]==dst[7:] and src[:5]==(128,i,640,480,14)
        _,_,w,h,_,off,payload,*_=src
        mask=set();new_image=atlas.decode(dst).convert('RGB')
        old_image=atlas.decode(src).convert('RGB')
        for r in (v for v in rows if int(v['texture'])==i):
            x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));assert not any(n%8 for n in (x0,y0,x1,y1));assert r['EN'] and r['TR'] and r['EN']!=r['TR']
            assert new_image.crop((x0,y0,x1,y1)).tobytes()!=old_image.crop((x0,y0,x1,y1)).tobytes()
            c=[(x,y) for y in range(y0,y1) for x in range(x0,x1) if min(new_image.getpixel((x,y)))<180];assert len(c)>100
            for y in range(y0,y1,8):
                for x in range(x0,x1,8):
                    pos=off+((y//8)*(w//8)+x//8)*32;mask.update(range(pos,pos+32));changed+=old[pos:pos+32]!=new[pos:pos+32]
        assert not (allowed&mask);allowed|=mask
    assert all(x==y for j,(x,y) in enumerate(zip(old,new)) if j not in allowed)
    from strap import patch_strap
    assert patch_strap(old)==new
    print('STRAP HATA 0: 2 native CMPR textures; 4 text regions,',changed,'changed tiles; all non-text tiles and headers exact.')
    return changed
