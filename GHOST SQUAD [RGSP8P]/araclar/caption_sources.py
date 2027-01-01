#!/usr/bin/env python3
"""Archive real source caption masks, never infer multilingual text."""
import argparse, csv, hashlib, json, struct
from pathlib import Path
import numpy as np
from PIL import Image
import yama_uret as Y
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'varliklar/caption_source_locales'
NAMES={'EN':'e','DE':'de','ES':'es','FR':'fr','IT':'it','JP':'j'}
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(b):
    zero,n,idx,isz,base,psz,z2,z3=struct.unpack_from('<8I',b)
    assert (zero,idx,isz,base,z2,z3)==(0,32,16*n+16,32+isz,0,0) and base+psz==len(b)
    last=base; tags=set()
    for i in range(n):
        off,tag,sz,sz2=struct.unpack_from('<4I',b,idx+16*i)
        assert tag not in tags and off==last and sz==sz2 and off+sz<=len(b); tags.add(tag)
        q=b[off:off+sz]; w,h=struct.unpack_from('>HH',q,28)
        assert q[:4]==b'GCIX' and q[16:20]==b'GVRT' and q[24:28]==bytes((0,0,0,2))
        assert w in (128,256,512) and h in (32,64) and sz==32+w*h and struct.unpack_from('<I',q,20)[0]==8+w*h
        yield i,off,tag,w,h,q
        last+=sz
    assert last==len(b)
def untile(q,w,h):return np.frombuffer(q[32:],dtype=np.uint8).reshape(h//4,w//8,4,8).transpose(0,2,1,3).reshape(h,w)
def tile(a):
    h,w=a.shape
    return a.reshape(h//4,4,w//8,8).transpose(0,2,1,3).tobytes()
def bounds(a):
    yy,xx=np.nonzero(a)
    return [int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1] if len(xx) else None
def snapshot(source,write):
    source=source/'files/caption'; banks={}; allrows=[]; pngs={}
    en={t:i for i,o,t,w,h,q in parse((source/'capdat_e.bin').read_bytes())}
    canonical=Y.load_rows(); assert len(canonical)==len(en)==499
    for lang,name in NAMES.items():
        p=source/f'capdat_{name}.bin'; b=p.read_bytes(); records=list(parse(b)); counts={}; tags=[t for i,o,t,w,h,q in records]
        assert [t for t in tags if t in en]==list(en)
        assert len(tags)==(517 if lang=='JP' else 499)
        banks[lang]={'path':f'caption/{p.name}','bytes':len(b),'sha256':sha(b),'records':len(tags),'index_sha256':sha(b[:records[0][1]]),'counts':counts}
        for i,off,tag,w,h,q in records:
            ident=en.get(tag); raw=untile(q,w,h); alpha=raw>>4; intensity=raw&15; bb=bounds(alpha); logical=bounds(intensity)
            row={'locale':lang,'ordinal':i,'tag':f'{tag:08x}','en_ordinal':ident,'offset':off,'size':len(q),'width':w,'height':h,'record_sha256':sha(q),'header_hex':q[:32].hex(),'alpha_bbox':bb,'intensity_bbox':logical,'mask':None}
            if lang=='EN':
                assert int(canonical[i]['tag'])==tag and canonical[i]['source_sha256']==sha(q)
                status='canonical_source_metadata'
            elif ident is None:status='japanese_only_metadata'
            elif ident in Y.PRESERVE_RIGHT:status='mixed_icon_metadata'
            elif np.any((raw!=0)&(intensity!=15)):status='nonwhite_native_metadata'
            elif not logical or not bb or logical[:2]!=[0,0] or np.count_nonzero(intensity==15)!=logical[2]*logical[3]:status='nonrect_or_blank_metadata'
            else:
                x,y,X,Z=bb; crop=(alpha[y:Z,x:X]*17).astype(np.uint8); key=sha(struct.pack('>HH',X-x,Z-y)+crop.tobytes()); filename=key+'.png'; row['mask']=filename; status='native_caption_alpha_crop'
                # Prove original native bytes from crop + rectangular source intensity; no atlas stored.
                recon=np.zeros((h,w),np.uint8); recon[:logical[3],:logical[2]]=15; recon[y:Z,x:X]|=(crop//17)<<4
                assert tile(recon)==q[32:]
                pngs[filename]=(crop.shape,crop.tobytes())
            row['status']=status; counts[status]=counts.get(status,0)+1; allrows.append(row)
    obj={'format':'GCIX/GVRT IA4 8x4 tiles; cropped source alpha only, no OCR or translation','banks':banks,'records':allrows,'unique_masks':len(pngs)}
    if write:
        OUT.mkdir(parents=True,exist_ok=True)
        for name,(shape,data) in pngs.items():Image.frombytes('L',(shape[1],shape[0]),data).save(OUT/name,optimize=True)
        (OUT/'manifest.json').write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
    else:
        assert json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))==obj
        assert {p.name for p in OUT.glob('*.png')}==set(pngs)
        for name,(shape,data) in pngs.items():
            with Image.open(OUT/name) as im:assert im.mode=='L' and im.size==(shape[1],shape[0]) and im.tobytes()==data
    print('HATA 0',len(allrows),'records',len(pngs),'unique masks', {k:v['counts'] for k,v in banks.items()})
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=Y.SOURCE);ap.add_argument('--export',action='store_true');a=ap.parse_args();snapshot(a.source,a.export)
