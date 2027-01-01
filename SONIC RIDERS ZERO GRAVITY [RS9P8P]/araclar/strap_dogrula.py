"""Independent native safety texture validator: compare every block and preserved byte."""
import csv,struct,hashlib
NAME='/STRAP_E.GVRS;1'
def rows(root):
    with (root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def pixel(c):
    return ((c>>11&31)*255//31,(c>>5&63)*255//63,(c&31)*255//31)
def colors(buf):
    a,b,v=struct.unpack('>HHI',buf);r=pixel(a);s=pixel(b)
    if a>b:cs=[r,s,tuple((2*x+y)//3 for x,y in zip(r,s)),tuple((x+2*y)//3 for x,y in zip(r,s))]
    else:cs=[r,s,tuple((x+y)//2 for x,y in zip(r,s)),None]
    return [cs[(v>>(2*(15-j)))&3] for j in range(16)]
def check(first,last,rr):
    assert len(first)==len(last)==1048736
    allowed=set();changed=0;regions=0
    for r in rr:
        tex=int(r['tex']);offset=int.from_bytes(first[4+tex*4:8+tex*4],'big')
        assert first[offset:offset+4]==b'GCIX'
        gvrt=offset+8+int.from_bytes(first[offset+4:offset+8],'little')
        assert first[gvrt:gvrt+4]==b'GVRT' and first[gvrt+11]==14
        w=int.from_bytes(first[gvrt+12:gvrt+14],'big');h=int.from_bytes(first[gvrt+14:gvrt+16],'big')
        start=gvrt+16;assert (w,h)==(1024,1024)
        assert hashlib.sha256(first[start:start+w*h//2]).hexdigest()==r['source_sha']
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
        assert all(x%4==0 for x in (x0,y0,x1,y1)) and 0<=x0<x1<=w and 0<=y0<y1<=h
        blue=r['kind']=='blue';hits=0;oldvisible=newvisible=0
        rowhits=set()
        for y in range(y0,y1,4):
            for x in range(x0,x1,4):
                a=start+32*((w//8)*(y//8)+x//8)+8*((y%8)//4*2+(x%8)//4)
                assert not any(k in allowed for k in range(a,a+8));allowed.update(range(a,a+8))
                before=colors(first[a:a+8]);after=colors(last[a:a+8])
                for j,(c,d) in enumerate(zip(before,after)):
                    assert c and d
                    for v in (c,d):
                        assert ((v[1]>=v[0]-12 and v[2]>=v[1]-12) if blue else max(v)-min(v)<=22)
                    oldvisible+=min(c)<200;newvisible+=min(d)<200
                    if min(d)<200:rowhits.add(y+j//4)
                hits+=first[a:a+8]!=last[a:a+8]
        assert hits>0 and oldvisible>0 and newvisible>0 and rowhits
        # Two separate line bands, leaving original whitespace between them.
        assert any(y0+15<=k<y0+23 for k in rowhits) and any(y0+30<=k<y0+46 for k in rowhits)
        regions+=1;changed+=hits
    diffs={i for i,(a,b) in enumerate(zip(first,last)) if a!=b}
    assert diffs and diffs<=allowed
    from strap_native import build,rows as source_rows
    from pathlib import Path
    assert build(first,source_rows(Path(__file__).resolve().parent.parent))[0]==last
    return regions,changed,len(diffs)
