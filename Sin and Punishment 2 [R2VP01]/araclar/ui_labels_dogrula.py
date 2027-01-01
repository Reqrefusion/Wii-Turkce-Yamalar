"""Independent native IA8/RGBA8 mip geometry and exact outside-byte checks."""
import csv,struct,collections
from xml.etree import ElementTree as ET
from opening_dogrula import S,G,read_dir,data,digest
def verify(xml):
    rows=list(csv.DictReader((G/'ceviri/ui_labels.csv').open(encoding='utf8',newline='')));assert len(rows)==13
    names={'M_FONT02EU','MENU02EEN','MSICON04EEN','M_ICON03EEN'};assert {r['member'] for r in rows}==names
    nodes={n.get('external'):n for n in ET.parse(xml).iter('file') if n.get('external','').startswith('R2VP01/files/label_')}
    assert set(nodes)=={'R2VP01/files/label_'+n.lower()+'.bin' for n in names}
    src=S/'texture_eu.arc';idx=read_dir(src);assert len(idx)==555
    verify_menu_locales(rows,src,idx)
    counts=collections.Counter()
    for n in sorted(names):
        b=data(src,idx[n]);assert b[:4]==b'bres' and b[128:132]==b'TEX0'
        dat=128+struct.unpack_from('>I',b,144)[0];w,h,fmt,l=struct.unpack_from('>HHII',b,156)
        assert dat==192 and (n,w,h,fmt,l) in (('M_FONT02EU',512,128,3,2),('MENU02EEN',256,128,6,1),('MSICON04EEN',256,512,6,1),('M_ICON03EEN',512,512,6,1))
        length=sum((w>>i)*(h>>i)*(2 if fmt==3 else 4) for i in range(l));old=b[dat:dat+length]
        ext='R2VP01/files/label_'+n.lower()+'.bin';node=nodes[ext];new=(xml.parent/ext).read_bytes()
        assert node.get('disc')=='/texture_eu.arc' and int(node.get('offset'),0)==idx[n][0]+dat and int(node.get('length'),0)==length and node.get('resize')=='false'
        assert len(new)==len(old);q=0
        for i in range(l):
            W,H=w>>i,h>>i;stride=2 if fmt==3 else 4;allowed=set()
            for r in [r for r in rows if r['member']==n]:
                assert digest(b)==r['source_sha256']
                arc=S/r['archive'];spr=data(arc,read_dir(arc)[r['sprite']]);assert digest(spr)==r['sprx_sha256']
                frame=int(r['frame']);p=struct.unpack_from('>I',spr,24)[0]+40*frame
                assert spr[:4]==b'SPRX' and frame<spr[5] and spr[p:p+2]==b'\0('
                assert spr[32+16*spr[p+2]:48+16*spr[p+2]].split(b'\0')[0].decode().upper()==n+'.TGA'
                _,_,u,v,_,_,U,V=struct.unpack_from('>8f',spr,p+8);box=tuple(round(k) for k in (u*w,v*h,U*w,V*h));assert box==tuple(map(int,r['box'].split()))
                if n=='MENU02EEN' and frame==2:
                    assert spr[p+8:p+40]==spr[p+80+8:p+80+40] # the exact duplicate time UV frame 4
                    assert spr[p+2]==spr[p+82];counts['duplicate_uv']+=1
                x,y,X,Y=map(int,r['mip_roi' if i else 'roi'].split())
                assert box[0]>>i<=x<X<=box[2]>>i and box[1]>>i<=y<Y<=box[3]>>i
                num=0;alpha=0
                for yy in range(y,Y):
                    for xx in range(x,X):
                        # Independently use tile indices and pixel's plane position.
                        p0=q+((yy//4)*(W//4)+xx//4)*16*stride+2*((yy&3)*4+(xx&3))
                        if n in ('MSICON04EEN','M_ICON03EEN'):
                            assert fmt==6 and i==0
                            expect=(47,36,32) if n=='MSICON04EEN' and frame in (8,11) else ((76,68,41) if n=='MSICON04EEN' else (69,73,77))
                            assert (old[p0+1],old[p0+32],old[p0+33])==(new[p0+1],new[p0+32],new[p0+33])==expect
                            assert old[p0]<=110 and new[p0]<=110;ps={p0}
                        else:
                            ps={p0,p0+1}
                            if fmt==6:ps|={p0+32,p0+33}
                        assert not allowed&ps;allowed.update(ps)
                        num+=any(old[k]!=new[k] for k in ps);alpha+=new[p0]>0
                assert num>10 and alpha>10
                counts['changed_pixels']+=num;counts['mip_regions']+=1
            assert all(old[j]==new[j] for j in range(q,q+W*H*stride) if j not in allowed)
            q+=W*H*stride
        assert q==length;counts['bytes']+=length
    assert counts['mip_regions']==15 and counts['duplicate_uv']==1
    print('UI LABEL HATA 0',dict(counts),'13 physical source labels, 4 source textures, no other bytes changed')
    return set(nodes)

def verify_menu_locales(rows,src,idx):
    p=list(csv.DictReader((G/'ceviri/ui_menu_locale_proofs.csv').open(encoding='utf8',newline='')))
    expected={(r['member'],r['frame']) for r in rows if r['member'] in ('MSICON04EEN','M_ICON03EEN')}
    assert len(p)==15 and len(expected)==5
    actual=set()
    for r in p:
        k=(r['EN_member'],r['EN_frame']);lang=r['language'];assert k in expected and lang in ('de','fr','it') and r['source_label']
        assert r['member']==k[0][:-2]+lang.upper()
        assert (k,lang) not in actual;actual.add((k,lang))
        b=data(src,idx[r['member']]);w,h,fmt,l=struct.unpack_from('>HHII',b,156)
        assert digest(b)==r['source_sha256'] and fmt==6 and l==1
        arc=S/r['archive'];spr=data(arc,read_dir(arc)[r['sprite']]);assert digest(spr)==r['sprx_sha256']
        frame=int(r['frame']);p0=struct.unpack_from('>I',spr,24)[0]+40*frame
        assert spr[:4]==b'SPRX' and frame<spr[5] and spr[p0:p0+2]==b'\0('
        assert spr[32+16*spr[p0+2]:48+16*spr[p0+2]].split(b'\0')[0].decode().upper()==r['member']+'.TGA'
        _,_,u,v,_,_,U,V=struct.unpack_from('>8f',spr,p0+8)
        assert tuple(round(k)for k in(u*w,v*h,U*w,V*h))==tuple(map(int,r['box'].split()))
    assert actual=={(k,l) for k in expected for l in ('de','fr','it')}
    print('MENU source-locale UV proofs',len(actual))
