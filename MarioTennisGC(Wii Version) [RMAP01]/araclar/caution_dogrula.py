"""Independent byte-boundary check of RGB5A3 localized text pixels."""
import csv,hashlib
from collections import defaultdict,deque

def validate_gradient(a,b,copy,info,r):
    w,h,fmt,o,n=info
    x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
    d0,d1=map(int,(r['donor_y0'],r['donor_y1']))
    bw=(w+3)//4
    def index(x,y):return o+32*(y//4*bw+x//4)+2*(4*(y%4)+x%4)
    def pixel(d,x,y):
        i=index(x,y);return d[i:i+2]
    split=int(r.get('donor_split') or 0);d20=int(r.get('donor2_y0') or 0);d21=int(r.get('donor2_y1') or 0)
    lo=lambda x:d20 if split and x>=split else d0
    hi=lambda x:d21 if split and x>=split else d1
    donor={x:pixel(a,x,lo(x)) for x in range(x0,x1)}
    assert all(pixel(a,x,y)==donor[x] for x in donor for y in range(lo(x),hi(x)+1))
    assert all(int.from_bytes(v,'big')&0x8000 for v in donor.values())
    difference={(x,y) for x in donor for y in range(y0,y1) if pixel(a,x,y)!=donor[x]}
    # Flood from the rectangle boundary to identify artwork connected to its edges.
    edge={p for p in difference if p[0] in (x0,x1-1) or p[1] in (y0,y1-1)}
    queue=deque(edge)
    while queue:
        x,y=queue.popleft()
        for dx,dy in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
            q=(x+dx,y+dy)
            if q in difference and q not in edge:edge.add(q);queue.append(q)
    # Original source pixels can have equivalent Opaque RGB5A3 encodings;
    # verify the expected text-only connected area was identified exactly.
    assert len(difference-edge)==int(r['mask_pixels']),(r['texture'],len(difference-edge),r['mask_pixels'])
    count=0
    for x in donor:
        for y in range(y0,y1):
            p=index(x,y)
            if (x,y) in edge:assert a[p:p+2]==b[p:p+2]
            if a[p:p+2]!=b[p:p+2]:
                copy[p:p+2]=a[p:p+2];count+=1
    assert count>0
    return count

def validate_row_gradient(a,b,copy,info,r):
    w,h,fmt,o,n=info;x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
    bw=(w+3)//4
    def index(x,y):return o+32*(y//4*bw+x//4)+2*(4*(y%4)+x%4)
    def pixel(d,x,y):
        i=index(x,y);return d[i:i+2]
    donor={}
    for y in range(y0,y1):
        alt=bool(int(r.get('donor_split') or 0)) and y>=int(r['donor_split'])
        lo,hi=map(int,(r['donor2_y0'],r['donor2_y1']) if alt else (r['donor_y0'],r['donor_y1']))
        lo2,hi2=map(int,(r['other2_x0'],r['other2_x1']) if alt else (r['other_x0'],r['other_x1']))
        v=pixel(a,lo,y);donor[y]=v
        assert all(pixel(a,x,y)==v for x in list(range(lo,hi+1))+list(range(lo2,hi2+1)))
        assert int.from_bytes(v,'big')&0x8000 or int.from_bytes(v,'big')>>12>=6
    diff={(x,y) for y,v in donor.items() for x in range(x0,x1) if pixel(a,x,y)!=v}
    protected={q for q in diff if q[0] in (x0,x1-1) or q[1] in (y0,y1-1)}
    todo=deque(protected)
    while todo:
        x,y=todo.popleft()
        for dx,dy in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
            q=x+dx,y+dy
            if q in diff and q not in protected:protected.add(q);todo.append(q)
    assert len(diff-protected)==int(r['mask_pixels'])
    count=0
    for y in donor:
        for x in range(x0,x1):
            i=index(x,y)
            if (x,y) in protected:assert a[i:i+2]==b[i:i+2]
            if a[i:i+2]!=b[i:i+2]:copy[i:i+2]=a[i:i+2];count+=1
    assert count>0
    return count


def verify_caution(root,base,patch,unpack,tex):
    groups=defaultdict(list)
    for r in csv.DictReader((root/'ceviri/caution_labels.csv').open(encoding='utf-8-sig',newline='')):groups[r['bank']].append(r)
    changed=0
    for name,rs in groups.items():
        a=unpack((base/name).read_bytes());b=unpack((patch/name).read_bytes());assert len(a)==len(b);info=tex(a);assert info==tex(b);copy=bytearray(b)
        for r in rs:
            w,h,fmt,o,n=info[int(r['texture'])];assert fmt==(6 if r['style'].startswith('atlas_') else 5) and hashlib.sha256(a[o:o+n]).hexdigest()==r['source_sha256']
            x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));assert 0<=x0<x1<=w and 0<=y0<y1<=h and r['TR'] and r['EN']
            if r['style']=='gradient_row':
                changed+=validate_row_gradient(a,b,copy,info[int(r['texture'])],r);continue
            if r['style']=='gradient':
                changed+=validate_gradient(a,b,copy,info[int(r['texture'])],r);continue
            if r['style'].startswith(('transparent_','atlas_')):
                ct=0;oldalpha=newalpha=0
                for y in range(y0,y1):
                    for x in range(x0,x1):
                        k=(y//4*((w+3)//4)+x//4)*(64 if fmt==6 else 32)+(4*(y%4)+x%4)*2+o
                        if fmt==6:
                            ranges=(k,k+32);oldalpha+=a[k]>0;newalpha+=b[k]>0
                        else:
                            ranges=(k,);u=int.from_bytes(a[k:k+2],'big');v=int.from_bytes(b[k:k+2],'big')
                            oldalpha+=bool(u&0xf000);newalpha+=bool(v&0xf000)
                        ct+=any(a[z:z+2]!=b[z:z+2] for z in ranges)
                        for z in ranges:copy[z:z+2]=a[z:z+2]
                assert ct>0 and oldalpha>0 and newalpha>0
                changed+=ct;continue
            ct=0
            for ty in range((h+3)//4):
                for tx in range((w+3)//4):
                    t=o+(ty*((w+3)//4)+tx)*32
                    for y in range(4):
                        for x in range(4):
                            if x0<=tx*4+x<x1 and y0<=ty*4+y<y1:
                                at=t+2*(y*4+x);ct+=a[at:at+2]!=b[at:at+2];copy[at:at+2]=a[at:at+2]
            assert ct>0;changed+=ct
        assert bytes(copy)==a
    assert len(groups)==5
    print('CAUTION HATA 0:',sum(map(len,groups.values())),'text rectangles',changed,'changed native RGB5A3/RGBA8 pixels; outside bytes and texture headers exact.')
    return {'paths':{'/'+p for p in groups},'changed_pixels':changed}
