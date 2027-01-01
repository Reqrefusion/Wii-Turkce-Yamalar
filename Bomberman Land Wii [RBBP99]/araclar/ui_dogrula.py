"""Independent native RGBA8 payload comparison; never invokes item producer."""
import collections
import atlas_incele as atlas
import ui_raster as ui

def verify_item(old,new,rows):
    assert len(old)==len(new);groups=collections.defaultdict(list)
    for r in rows:groups[ui.tex_key(r)].append(r)
    oldtex={t[:2]:t for t in atlas.tpl(old)};newtex={t[:2]:t for t in atlas.tpl(new)};assert oldtex.keys()==newtex.keys()
    expected=bytearray(old);pixels=0;labels=0
    for key,rr in groups.items():
        t=oldtex[key];nt=newtex[key];assert t[:6]==nt[:6] and t[7:]==nt[7:] and t[4]==6
        assert all(atlas.identity(t)==r['sha'] and (t[2],t[3],t[4])==(int(r['width']),int(r['height']),int(r['format'])) for r in rr)
        src,dst=atlas.decode(t),atlas.decode(nt);n=src.copy();rects=[];w=t[2];off=t[5]
        for r in rr:
            box=ui.bounds(r);assert not any(box[0]<z[2] and z[0]<box[2] and box[1]<z[3] and z[1]<box[3] for z in rects);rects.append(box)
            # Re-render only the bounded label; generic typography is shared, item packing is not.
            n=ui.raster(n,r);labels+=1
        assert n.tobytes()==dst.tobytes(),key
        for l,t0,r,b in rects:
            for y in range(t0,b):
                for x in range(l,r):
                    before=src.getpixel((x,y));after=dst.getpixel((x,y));pixels+=before!=after
                    if before==after:continue
                    # Independent tiled address derivation; preserve exact AR/GB bytes outside the selected pixels.
                    a=off+(y//4*(w//4)+x//4)*64+((y%4)*4+x%4)*2
                    R,G,B,A=after;expected[a:a+2]=bytes((A,R));expected[a+32:a+34]=bytes((G,B))
    assert bytes(expected)==new and pixels>0
    return {'labels':labels,'textures':len(groups),'pixels':pixels}
