"""Independent native GVR coordinates, palette and ONE byte-preservation validation."""
import struct,xml.etree.ElementTree as ET
import numpy as np
from sonic_one import lz11dec
from gvr_grafik import B,ROOT,DEFAULT,catalog,roi,sha,quantize,draw_label
import native_visual_inputs as NI
def ranges(d):
    assert d[:4]==b'one.'
    n=int.from_bytes(d[4:8],'little');out=[]
    for i in range(n):
        row=d[8+i*64:8+(i+1)*64]
        name=row[:56].split(b'\0',1)[0].decode('ascii')
        x=int.from_bytes(row[56:60],'little');sz=int.from_bytes(row[60:64],'little')
        assert 8+n*64<=x<=x+sz<=len(d);out.append((name,x,sz))
    return out
def unpack(b):
    assert b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[26]==0x28
    w,h=struct.unpack_from('>HH',b,28);fmt=b[27];assert fmt in (8,9)
    n=16 if fmt==8 else 256;at=32+2*n;th=8 if fmt==8 else 4
    rgba=[]
    for v in struct.unpack_from('>'+str(n)+'H',b,32):
        rgba.append(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255) if v&0x8000 else ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7))
    pix=np.empty((h,w),dtype=np.uint8)
    for y in range(h):
        for x in range(w):
            block=(y//th*(w//8)+x//8)*32
            if fmt==8:
                v=b[at+block+(y%th)*4+(x%8)//2]
                pix[y,x]=v&15 if x%2 else v>>4
            else:pix[y,x]=b[at+block+(y%th)*8+x%8]
    return pix,np.asarray(rgba,dtype=np.uint8),at
def verify(old,new,targets):
    assert len(old)==len(new) and ranges(old)==ranges(new)
    allowed=np.zeros(len(old),dtype=bool);seen=set();pixels=labels=0
    for name,o,n in ranges(old):
        if name not in targets:continue
        seen.add(name);a=old[o:o+n];b=new[o:o+n]
        assert all(sha(a)==r['sha256'] for r in targets[name])
        v,p,at=unpack(a);q,p1,at1=unpack(b)
        assert at==at1 and a[:at]==b[:at] and np.array_equal(p,p1) and v.shape==q.shape
        mask=np.zeros(v.shape,dtype=bool)
        for r in targets[name]:
            x1,y1,x2,y2=roi(r);assert 0<=x1<x2<=v.shape[1] and 0<=y1<y2<=v.shape[0]
            assert not mask[y1:y2,x1:x2].any();mask[y1:y2,x1:x2]=True
            aa=v[y1:y2,x1:x2];bb=q[y1:y2,x1:x2]
            h,w=v.shape;fmt=a[27];N=len(p);th=8 if fmt==8 else 4
            expect=NI.ci_mask(r,a,aa,p,(w,h,fmt,N,th,at,x1,y1,x2,y2))
            if expect is None:expect=quantize(draw_label(r,x2-x1,y2-y1),p)
            clear=(p[aa][:,:,3]==0)&(p[expect][:,:,3]==0);expect[clear]=aa[clear]
            assert np.array_equal(bb,expect) and (aa!=bb).any() and p[bb][:,:,3].any()
            pixels+=int((aa!=bb).sum());labels+=1
        assert np.array_equal(v[~mask],q[~mask])
        # Native nibble-level checks above protect CI4 pixels sharing a byte.
        allowed[o+at:o+n]=True
    assert seen==set(targets)
    assert np.array_equal(np.frombuffer(old,dtype=np.uint8)[~allowed],np.frombuffer(new,dtype=np.uint8)[~allowed])
    return labels,pixels
def main():
    tree=ET.parse(ROOT/'RSVP8P.xml');cat=catalog()
    allfiles=tree.getroot().findall('.//file')
    assert len(set(n.get('disc') for n in allfiles))==len(allfiles)
    fst={x.strip() for x in (B.parent/'raporlar/dosya-listeleri/RSVP8P.txt').read_text(encoding='utf-8-sig').splitlines()}
    labels=pixels=size=0
    for path,m in cat.items():
        disc='/one_wii_lUS/'+path
        nodes=[n for n in allfiles if n.get('disc')==disc]
        assert len(nodes)==1 and nodes[0].get('external')=='RSVP8P/files'+disc and nodes[0].get('resize')=='true'
        assert 'DATA/files'+disc in fst
        raw=(DEFAULT/path).read_bytes();patched=(ROOT/nodes[0].get('external')).read_bytes()
        a,b=verify(lz11dec(raw),lz11dec(patched),m);labels+=a;pixels+=b;size+=len(patched)
    print('GVR HATA 0:',labels,'labels;',pixels,'native indices;',len(cat),'ONZ;',size,'bytes; other members, headers, palettes, artwork exact')
if __name__=='__main__':main()
