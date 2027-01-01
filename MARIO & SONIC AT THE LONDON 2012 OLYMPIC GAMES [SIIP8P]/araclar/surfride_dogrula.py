"""Independent byte-range integrity and reference checks for translated SurfRide CI8 assets."""
import numpy as np
from london_codec import u8
from swtd_native import textures,pal,sha
from surfride_ci8 import roi,render,quantize
def untile(b,o,w,h):
    W=((w+7)//8)*8;H=((h+3)//4)*4
    out=np.empty((H,W),dtype=np.uint8);p=o
    for y in range(0,H,4):
        for x in range(0,W,8):
            out[y:y+4,x:x+8]=np.frombuffer(b[p:p+32],dtype=np.uint8).reshape(4,8);p+=32
    return out
def verify(old,new,members):
    assert len(old)==len(new)
    aa=u8(old);bb=u8(new);assert aa==bb
    # Build allowed byte positions independently from source atlas coordinates.
    allowed=np.zeros(len(old),dtype=bool);seen=set();physical=changed=0
    for path,member_at,n,_ in aa:
        if path not in members:continue
        seen.add(path);original=old[member_at:member_at+n];edited=new[member_at:member_at+n]
        assert all(r['sha256']==sha(original) for r in members[path])
        ts=textures(original);assert ts==textures(edited)
        for row in members[path]:
            _,w,h,fmt,o,sz,p=ts[int(row['texture'])]
            assert fmt==9 and original[p:p+512]==edited[p:p+512]
            a=untile(original,o,w,h);b=untile(edited,o,w,h)
            x1,y1,x2,y2=roi(row);assert 0<=x1<x2<=w and 0<=y1<y2<=h
            P=pal(original,p);v=a[y1:y2,x1:x2];q=b[y1:y2,x1:x2]
            # Compare each changed native pixel to the declared TR rendering.
            expect=quantize(render(row,x2-x1,y2-y1),P)
            bothclear=(P[v][:,:,3]==0)&(P[expect][:,:,3]==0)
            expect[bothclear]=v[bothclear]
            assert np.array_equal(q,expect)
            assert (q!=v).any() and P[q][:,:,3].any()
            changed+=int((q!=v).sum());physical+=1
            blocks=(w+7)//8
            for y in range(y1,y2):
                for x in range(x1,x2):
                    k=member_at+o+((y//4)*blocks+x//8)*32+(y%4)*8+(x%8)
                    assert not allowed[k];allowed[k]=True
    assert seen==set(members)
    a=np.frombuffer(old,dtype=np.uint8);b=np.frombuffer(new,dtype=np.uint8)
    assert np.array_equal(a[~allowed],b[~allowed])
    assert int((a!=b).sum())==changed
    return physical,changed
