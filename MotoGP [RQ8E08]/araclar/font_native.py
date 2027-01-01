"""MotoGP 08 native METRICS1 and GX RGBA8 Turkish glyph extension.

The seven fonts and their original numeric Unicode rows are named by main.dol
(ascii scanf format '%d %d %d %d %d #'). Companion BABE records have the
same 0xe8 field despite different counts (193..200); they are not glyph
counts and are left alone. New rectangles fit in the existing transparent
atlas without relocating a single original texel or changing dimensions.

Glyphs derive from native g/G/i/I/s/S; the cedilla uses the native C/c
cedilla and the dot uses the native i. The breve is drawn as a U-shaped
antialiased stroke sized to the available accent space.
"""
import re,struct,math
from pathlib import Path

FONT_IDS=(32,38,44,50,56,62,68)
NEW="ğĞıİşŞ"
EXISTING="çÇöÖüÜ"
BASE=dict(zip(NEW,"gGiIsS"))
HEADER=108
LINE=re.compile(rb"^(\d+) (\d+) (\d+) (\d+) (\d+) # ")

def metrics(d):
    lines=d.split(b'\r\n')
    assert lines[0]==b'METRICS1' and lines[-1]==b'' and lines[1].endswith(b'.PNG')
    rows={}
    for line in lines[3:-1]:
        m=LINE.match(line)
        assert m,repr(line)
        c,x,y,X,Y=map(int,m.groups())
        assert c not in rows and x<X and y<Y
        rows[c]=(x,y,X,Y)
    return rows

def dimensions(d):
    assert d[:4]==bytes.fromhex('babe6638')
    h,w,fmt=struct.unpack_from('>HHI',d,64)
    assert fmt==6 and w%4==0 and h%4==0 and len(d)==HEADER+w*h*4
    return w,h

def address(w,x,y):
    return HEADER+((y//4)*(w//4)+x//4)*64+((y%4)*4+x%4)*2

def rgba(d,w,x,y):
    i=address(w,x,y)
    return tuple(d[i:i+2]+d[i+32:i+34]) # native A,R,G,B

def setpixel(d,w,x,y,argb):
    i=address(w,x,y)
    d[i:i+2]=bytes(argb[:2])
    d[i+32:i+34]=bytes(argb[2:])

def glyph(d,w,b):
    x,y,X,Y=b
    return [[rgba(d,w,a,b) for a in range(x,X)] for b in range(y,Y)]

def bbox(g):
    points=[(x,y) for y,row in enumerate(g) for x,p in enumerate(row) if p[0]]
    assert points
    return min(x for x,y in points),min(y for x,y in points),max(x for x,y in points)+1,max(y for x,y in points)+1

def i_parts(g):
    strength=[max(p[0] for p in row) for row in g]
    a=next(y for y,v in enumerate(strength) if v)
    peak=next(y for y in range(a,len(g)) if strength[y]>=187)
    b=min(range(peak+1,min(peak+4,len(g)-1)),key=lambda y:strength[y])
    # The 16px face has a weak 68-alpha bridge at the dot/stem gap.
    c=b if strength[b] else next(y for y in range(b+1,len(g)) if strength[y])
    assert a<b<=c
    return a,b,c

def alpha_add(g,x,y,p):
    if 0<=y<len(g) and 0<=x<len(g[0]) and p[0]>g[y][x][0]:
        g[y][x]=p

def make_glyph(c,d,w,rows):
    get=lambda c:glyph(d,w,rows[ord(c)])
    g=get(BASE[c])
    W,H=len(g[0]),len(g)
    if c in 'ıİ':
        dot=get('i')
        a,b,body=i_parts(dot)
        if c=='ı':
            for y in range(body):
                g[y]=[(0,0,0,0)]*W
        else:
            x0,_,x1,_=bbox(dot[a:b]); _,top,_,_=bbox(g)
            dy=top-(b-a)-1
            assert dy>=0
            shift=(W-(x1-x0))//2-x0
            for y in range(a,b):
                for x,p in enumerate(dot[y]):
                    if p[0]:alpha_add(g,x+shift,dy+y-a,p)
    elif c in 'şŞ':
        ced=get('ç' if c=='ş' else 'Ç')
        cut=max(bbox(get('c' if c=='ş' else 'C'))[3],bbox(g)[3])-1
        x0,_,x1,_=bbox(ced[cut:])
        dx=(W-(x1-x0))//2-x0
        for y in range(cut,H):
            for x,p in enumerate(ced[y]):
                if p[0]:alpha_add(g,x+dx,y,p)
    else:
        # Use upper half of the free accent band for native-size breve.
        _,top,_,_=bbox(g)
        bh=max(2,min(4,top-1,round(H/8)))
        bw=max(4,round(W*.48))
        bx=(W-bw)//2
        by=top-bh-1
        assert by>=0
        # Smooth antialiasing from a sampled quadratic U-shaped centerline.
        count=8; radius=max(.48,H/48)
        for yy in range(bh):
            for xx in range(bw):
                ink=0
                for sy in range(count):
                    for sx in range(count):
                        px=xx+(sx+.5)/count; py=yy+(sy+.5)/count
                        u=2*(px-.5)/(bw-1)-1
                        curve=.55+(bh-1.0)*(1-u*u)
                        if abs(u)<=1.08 and abs(py-curve)<radius:ink+=1
                if ink:
                    a=round(255*ink/count**2)
                    alpha_add(g,bx+xx,by+yy,(a,255,255,255))
    assert bbox(g)
    return g

def overlaps(a,b):return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]

def patch_fonts(items,generated=False):
    patches={}
    for i in FONT_IDS:
        met,tex=items[i][2],items[i+2][2]
        rows=metrics(met);w,h=dimensions(tex)
        assert all(0<=x<X<=w and 0<=y<Y<=h for x,y,X,Y in rows.values())
        assert all(ord(c) in rows for c in EXISTING) and all(ord(c) not in rows for c in NEW)
        out=bytearray(tex);m=bytearray(met)
        occupied=list(rows.values())
        rowheight=rows[32][3]-rows[32][1]
        saved=None
        if not generated:
            from menu_font_assets import load_face
            saved=load_face(i,met,tex)
        for c in NEW:
            g=make_glyph(c,tex,w,rows) if saved is None else saved[c][0];W,H=len(g[0]),len(g)
            assert H==rowheight
            # Prefer unoccupied final-row cells, then entirely empty rows.
            candidates=[(x,y,x+W,y+H) for y in range(0,h-H+1,rowheight) for x in range(w-W+1)]
            box=next(b for b in candidates if not any(overlaps(b,r) for r in occupied)
                     and all(rgba(tex,w,x,y)[0]==0 for y in range(b[1],b[3]) for x in range(b[0],b[2])))
            if saved is not None:assert list(box)==saved[c][1]
            occupied.append(box)
            x,y,X,Y=box
            for yy,row in enumerate(g):
                for xx,p in enumerate(row):
                    setpixel(out,w,x+xx,y+yy,p)
            m.extend(f"{ord(c)} {x} {y} {X} {Y} # 'U+{ord(c):04X}'\r\n".encode('ascii'))
        patches[i]=bytes(m);patches[i+2]=bytes(out)
    return patches

def verify_fonts(items,new_items):
    """Validate numeric glyph map, exact original rects, original pixels,
    blank/nonoverlapping destination cells, dimensions and rendered native marks.
    Other entries may be localized independently by the caller.
    """
    checked=0
    for i in FONT_IDS:
        oldmet,oldtex=items[i][2],items[i+2][2]
        newmet,newtex=new_items[i][2],new_items[i+2][2]
        w,h=dimensions(oldtex)
        assert dimensions(newtex)==(w,h) and oldtex[:HEADER]==newtex[:HEADER]
        old=metrics(oldmet);new=metrics(newmet)
        assert newmet.startswith(oldmet)
        assert set(new)-set(old)==set(map(ord,NEW))
        assert all(new[c]==v for c,v in old.items())
        for c in EXISTING:
            o=ord(c);assert o in old and bbox(glyph(oldtex,w,old[o]))
            assert glyph(oldtex,w,old[o])==glyph(newtex,w,new[o])
            checked+=1
        dest=[new[ord(c)] for c in NEW]
        for j,c in enumerate(NEW):
            b=dest[j];x,y,X,Y=b
            assert 0<=x<X<=w and 0<=y<Y<=h
            assert not any(overlaps(b,r) for r in old.values())
            assert not any(overlaps(b,r) for r in dest[:j])
            assert X-x==old[ord(BASE[c])][2]-old[ord(BASE[c])][0]
            assert Y-y==old[ord(BASE[c])][3]-old[ord(BASE[c])][1]
            assert all(p[0]==0 for row in glyph(oldtex,w,b) for p in row)
            g=glyph(newtex,w,b);base=glyph(oldtex,w,old[ord(BASE[c])])
            assert bbox(g) and g!=base
            # Distinct accent or removed dot; all original body pixels intact.
            if c=='ı':
                a,b1,body=i_parts(base)
                assert all(not p[0] for row in g[:body] for p in row)
                assert g[body:]==base[body:]
            elif c in 'İğĞ':
                top=bbox(base)[1]
                assert any(p[0] for row in g[:top] for p in row)
                assert g[top:]==base[top:]
            else:
                bottom=bbox(base)[3]
                assert any(p[0] for row in g[bottom:] for p in row)
                assert g[:bottom-1]==base[:bottom-1]
            checked+=1
        # Independent image-region equality to editable input, native ARGB hidden RGB included.
        from menu_font_assets import verify_face_masks
        verify_face_masks(i,oldmet,oldtex,newmet,newtex)
        # Byte equality outside precisely the added glyph rectangles.
        for y in range(h):
            for x in range(w):
                if not any(a<=x<A and b<=y<B for a,b,A,B in dest):
                    assert rgba(oldtex,w,x,y)==rgba(newtex,w,x,y)
        # Other companion records should never be modified.
        for j in (i-2,i-1,i+1,i+3):
            assert items[j]==new_items[j]
    return checked

if __name__=='__main__':
    from format import S,archive
    items=archive((S/'files/MENU.MIX').read_bytes())
    patches=patch_fonts(items)
    new=[(n,m,patches.get(i,d)) for i,(n,m,d) in enumerate(items)]
    print('HATA 0:',verify_fonts(items,new),'glyphs,',len(patches),'native entries')

