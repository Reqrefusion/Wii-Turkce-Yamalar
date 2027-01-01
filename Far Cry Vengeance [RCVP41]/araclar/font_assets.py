#!/usr/bin/env python3
"""Editable native DXT3 glyph alpha cells and source donor proof."""
from __future__ import annotations
import argparse, hashlib, json, os, struct, math
from pathlib import Path
from PIL import Image
import font_native as N
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'varliklar/font_native'
def sha(b):return hashlib.sha256(b).hexdigest()
def saved():return os.environ.get('RCVP41_FONT_MODE')!='generated' and (OUT/'manifest.json').exists()
def signature(g):return struct.pack(N.FORMAT,*g).hex()
def bitmap_key(im):return sha(struct.pack('>HH',*im.size)+im.tobytes())+'.png'
def donor_names(c,uppercase):
    if c not in N.ALIASES:return [c.upper()]
    base=dict(zip('ĞğİıŞş','GgIiSs'))[c]
    if uppercase:base=base.upper()
    donors=[base]
    if c in 'Şş':donors.append('Ç' if c=='Ş' or uppercase else 'ç')
    return donors

def native_box(g,imgs):
    page=int(g[6]);w,h=imgs[page].size
    return [page,math.floor((g[6]-page)*w)+1,math.floor((g[7]-page)*h)+1,math.ceil((g[8]-page)*w)-1,math.ceil((g[9]-page)*h)-1]
def entry(g,imgs,put):
    im=N.crop_alpha(g,imgs);return {'record_hex':signature(g),'box':native_box(g,imgs),'mask':put(im)}
def manifest(resources,updates,put):
    result={}
    for h,ds in N.FONTS.items():
        _,_,old,_,_,dims=N.parse_font(resources[h]); _,_,new,_,_,newdims=N.parse_font(updates[h]); rows={g[0]:g for g in old}; nr={g[0]:g for g in new}
        imgs=[N.parse_dds(resources[x]) for x in ds]; ni=[N.parse_dds(updates.get(x,resources[x])) for x in ds]; details={}
        for c in N.TR:
            code=ord(N.ALIASES.get(c,c));g=nr[code]
            d={'target':entry(g,ni,put),'new':code not in rows,'donors':[]}
            if code not in rows:
                for base in donor_names(c,h==0xc820c1ac):d['donors'].append({'character':base,**entry(rows[ord(base)],imgs,put)})
            else:d['donors']=[{'character':c,**entry(rows[code],imgs,put)}]
            details[c]=d
        result[f'{h:08x}']={'source_font_sha':sha(resources[h]),'source_pages':{f'{x:08x}':sha(resources[x]) for x in ds},'source_dims':dims,'target_dims':newdims,'target_font_sha':sha(updates[h]),'target_page_sha':sha(updates[ds[-1]]),'glyphs':details}
    return result

def read_mask(name):
    with Image.open(OUT/name) as im:
        assert im.mode=='L';return im.copy()
def get(h,c,resources,rows,imgs):
    d=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))[f'{h:08x}'];item=d['glyphs'][c]; assert item['new']
    assert d['source_font_sha']==sha(resources[h]) and d['source_pages']=={f'{x:08x}':sha(resources[x]) for x in N.FONTS[h]}
    for donor in item['donors']:
        g=rows[ord(donor['character'])]; assert signature(g)==donor['record_hex'] and native_box(g,imgs)==donor['box']
        assert N.crop_alpha(g,imgs).tobytes()==read_mask(donor['mask']).tobytes()
    im=read_mask(item['target']['mask']);g=struct.unpack(N.FORMAT,bytes.fromhex(item['target']['record_hex']));assert im.size==g[1:3]
    return im,*g[3:6]

def main():
    import yama_uret as Y
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=Y.SRC);ap.add_argument('--export',action='store_true');a=ap.parse_args()
    fat,dat,recs,r=Y.read_source(a.source); oldmode=os.environ.get('RCVP41_FONT_MODE');os.environ['RCVP41_FONT_MODE']='generated';u=N.patch_all(r)
    # Reconstruct previous patch from real FAT and tail; compare every modified font resource.
    import xml.etree.ElementTree as ET
    out=ROOT/'yama/riivolution';doc=ET.parse(out/'RCVP41.xml');node=doc.find('.//file[@disc="/common.dat"]');off=int(node.get('offset')); olddat=dat[:off]+(out/node.get('external')).read_bytes();oldfat=(out/'RCVP41/common.fat').read_bytes();prev={h:olddat[o:o+n] for o,n,h in struct.iter_unpack('<III',oldfat[8:])}
    assert all(prev[h]==v for h,v in u.items())
    masks={}
    def put(im):
        name=bitmap_key(im);masks[name]=(im.size,im.tobytes());return name
    plan=manifest(r,u,put)
    if a.export:
        OUT.mkdir(parents=True,exist_ok=True)
        for name,(size,data) in masks.items():Image.frombytes('L',size,data).save(OUT/name,optimize=True)
        (OUT/'manifest.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    else:
        assert json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))==json.loads(json.dumps(plan));assert {p.name for p in OUT.glob('*.png')}==set(masks)
        for name,(size,data) in masks.items():
            im=read_mask(name);assert im.size==size and im.tobytes()==data
    os.environ.pop('RCVP41_FONT_MODE',None);actual=N.patch_all(r);assert actual==u and N.validate_font(r,{**r,**actual})==36
    if oldmode is not None:os.environ['RCVP41_FONT_MODE']=oldmode
    print('HATA 0',len(masks),'native masks; 36 mappings, 21 new; six resources exactly unchanged')
if __name__=='__main__':main()
