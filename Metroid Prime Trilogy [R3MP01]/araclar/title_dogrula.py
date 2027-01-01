"""Independently verify native CMPR texels and invariant source blocks."""
import struct,hashlib,collections
from pak_codec import ROOT,S,package,extract_member
from title_native import rows,mask

def verify_item(before,after,row):
    assert len(before)==4108 and len(after)>=4108 and all(x==255 for x in after[4108:])
    after=after[:4108];assert before[:12]==after[:12] and hashlib.sha256(before).hexdigest()==row['source_sha256']
    expected=mask(row);changed=0;pixels=0
    for k in range(128*4):
        # Four BC1 blocks per 8x8 macroblock, 32 macroblocks per row.
        o=12+8*k;M,s=divmod(k,4);my,mx=divmod(M,32);x=mx*8+s%2*4;y=my*8+s//2*4
        a,b=before[o:o+8],after[o:o+8]
        if x<48 or x>=208:assert a==b;continue
        changed+=a!=b
        p,q=struct.unpack_from('>HH',b)
        if p==0xffff and q==0:vals=(255,0,170,85)
        else:
            assert b==a and b==bytes.fromhex('0000000100000000');vals=(0,0,0,0)
        for yy in range(4):
            for xx in range(4):
                v=vals[(b[4+yy]>>(6-2*xx))&3];target=expected.getpixel((x+xx,y+yy));assert abs(v-target)<=43
                pixels+=v>0
    assert changed and pixels>0
    return changed,pixels

def verify(root=ROOT,source=S,patched=None):
    assert patched is not None;stats=collections.Counter();expected={(r['pak'],int(r['member'])):r for r in rows(root)};assert set(patched)==set(expected)
    for key,r in expected.items():
        path,i=key;data=(source/path).read_bytes();info=package(data);d=extract_member(data,info,i);b,p=verify_item(d,patched[key],r);stats['blocks']+=b;stats['ink']+=p
    stats['labels']=len(expected);return dict(stats)
