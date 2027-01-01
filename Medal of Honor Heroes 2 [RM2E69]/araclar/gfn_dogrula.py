"""Independent native GFN verification: table, source glyph records, kerning, image and palette."""
import struct
from pathlib import Path
from collections import Counter

TARGETS=set(map(ord,'ğĞıİşŞ'));DONOR=dict(zip(map(ord,'ğĞıİşŞ'),map(ord,'gGiIsS')))
def read(b):
    assert b[:4]==b'FntG' and int.from_bytes(b[4:8],'little')==len(b)
    n=int.from_bytes(b[10:12],'big');g=int.from_bytes(b[20:24],'big')
    k=int.from_bytes(b[24:28],'big');i=int.from_bytes(b[48:52],'big')
    assert g==128 and int.from_bytes(b[28:32],'big')==i+32
    stride=16 if k else 12
    assert (k==g+n*stride if k else g+n*stride<=i)
    records=[b[g+stride*j:g+stride*(j+1)] for j in range(n)]
    ids=[int.from_bytes(r[:2],'big') for r in records];assert ids==sorted(set(ids))
    records=dict(zip(ids,records))
    if k:
        kc=int.from_bytes(b[k:k+4],'big')
        assert k+4+4*kc<=i
        for ch,r in records.items():
            count=r[11];idx=int.from_bytes(r[12:14],'big')
            assert count==0 or (idx+count<=kc and all(b[k+4+j*4+3]==ch%256 for j in range(idx,idx+count)))
    w,h=struct.unpack_from('>II',b,i+24);sz=w*h//2
    assert w%8==0 and h%8==0
    assert b[0x40:0x44]==struct.pack('>f',1/w) and b[0x44:0x48]==struct.pack('>f',1/h)
    head=struct.unpack_from('>12I',b,i)
    assert head[1]==sz+64 and head[2]==48 and head[3]==sz and head[6:8]==(w,h)
    assert head[8]&0xffffff==sz+64 and head[9]==((w<<16)|h)
    atlas=b[i+48:i+48+sz];tail=b[i+48+sz:]
    assert len(atlas)==sz and tail[:16]==bytes(16) and int.from_bytes(tail[20:24],'big')==0x50
    return n,g,k,i,w,h,stride,records,atlas,tail

def rect(r):
    return struct.unpack_from('>BBHH',r,2)

def px(a,w,x,y):
    index=((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2
    return ((a[index]>>4) if x%2==0 else a[index])&15
def matrix(a,w,h,r):
    gw,gh,x,y=rect(r);assert x+gw<=w and y+gh<=h
    return tuple(tuple(px(a,w,xx,yy) for xx in range(x,x+gw)) for yy in range(y,y+gh))

def verify_pair(a,b):
    n,g,k,i,w,h,st,R,A,T=read(a)
    N,G,K,I,W,H,ST,Q,B,U=read(b)
    assert g==G and st==ST and w==W
    if st==12:
        assert a==b and list(R)==list(range(ord('A'),ord('O')+1))
        return 'icon',0,len(R),0
    missing=TARGETS-set(R)
    assert set(Q)==set(R)|TARGETS and N==n+len(missing)
    assert all(Q[c]==r for c,r in R.items())
    assert TARGETS<=set(Q) and all(any(v for row in matrix(B,W,H,Q[c]) for v in row) for c in TARGETS)
    if not missing:
        assert a==b
        return 'text',0,len(R),len(TARGETS)
    # Every source header byte except the independently understood size/count/pointer/UV fields is exact.
    header=bytearray(a[:g])
    struct.pack_into('<I',header,4,len(b));struct.pack_into('>H',header,10,N)
    struct.pack_into('>I',header,24,K);struct.pack_into('>I',header,28,I+32);struct.pack_into('>I',header,48,I)
    struct.pack_into('>f',header,0x44,1/H)
    assert bytes(header)==b[:G]
    assert K==k+16*len(missing)
    pad=(-16*len(missing))%32
    assert I==i+16*len(missing)+pad
    assert b[K:I]==a[k:i]+bytes(pad) # original kerning records/footer all preserved
    assert H>h and (H-h)%8==0
    # Exact source CI4/I4 pixel data, native palette and trailing chunks.
    assert B[:len(A)]==A and U==T
    img=bytearray(a[i:i+48]);oldsize=len(A);size=len(B)
    struct.pack_into('>I',img,4,size+64);struct.pack_into('>I',img,12,size);struct.pack_into('>I',img,28,H)
    original_tag=struct.unpack_from('>I',img,32)[0]&0xff000000
    struct.pack_into('>I',img,32,original_tag|(size+64));struct.pack_into('>I',img,36,(W<<16)|H)
    assert bytes(img)==b[I:I+48]
    used=set()
    for c in missing:
        r=Q[c];gw,gh,x,y=rect(r);assert y>=h and x+gw<=W and y+gh<=H
        points={(xx,yy) for xx in range(x,x+gw) for yy in range(y,y+gh)}
        assert not used&points;used|=points
        donor=R[DONOR[c]]
        d=matrix(A,w,h,donor);m=matrix(B,W,H,r)
        assert r[8:10]==donor[8:10] and r[14:16]==donor[14:16] and r[11:14]==bytes(3)
        old_y=struct.unpack('b',donor[10:11])[0];new_y=struct.unpack('b',r[10:11])[0]
        if chr(c) in 'ğĞİ':
            delta=len(m)-len(d);assert delta>0 and m[delta:]==d and new_y==old_y-delta and any(v for row in m[:delta] for v in row)
        elif chr(c) in 'şŞ':
            delta=len(m)-len(d);assert delta>0 and m[:len(d)]==d and new_y==old_y and any(v for row in m[len(d):] for v in row)
        else:
            delta=len(d)-len(m);assert delta>=0 and m==d[delta:] and new_y==old_y+delta
    assert all(px(B,W,x,y)==0 for y in range(h,H) for x in range(W) if (x,y) not in used)
    assert len(b)==len(a)+16*len(missing)+pad+len(B)-len(A)
    return 'text',len(missing),len(R),len(TARGETS)-len(missing)

def verify_all(source,out):
    from gfn_plan import load
    plan=load()
    assert {p.relative_to(source).as_posix() for p in source.rglob("*.gfn")}==set(plan.by_path)
    assert {p.relative_to(out).as_posix() for p in out.rglob("*.gfn")}==set(plan.by_path)
    ct=Counter()
    for p in sorted(out.rglob('*.gfn')):
        rel=p.relative_to(out)
        a=(source/rel).read_bytes(); b=p.read_bytes()
        kind,new,old,pre=verify_pair(a,b)
        assert plan.rebuild(rel,a)==b,(rel,"editable strip plan and output mismatch")
        ct[kind]+=1;ct['new_glyphs']+=new;ct['original_records']+=old;ct['original_TR']+=pre
    assert ct['icon']==2 and ct['text']==42 and ct['new_glyphs']==221 and ct['original_TR']==31
    print('GFN HATA 0:',dict(ct),'all 42 text fonts 6/6 declared Turkish targets; two icon fonts source-exact')
    return ct
