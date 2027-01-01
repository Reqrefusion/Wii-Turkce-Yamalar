"""Persistent, editable PNG input and native source proof for RMAP01 raster banks."""
import csv,io,os
from pathlib import Path
from PIL import Image,ImageChops
import stpl
ROOT=stpl.ROOT/'varliklar'/'stpl'
INVENTORY=ROOT/'inventory.csv'
TARGETS=ROOT/'targets.csv'
MODIFIED=ROOT/'modified'
FIELDS=('bank','texture','EN','TR','width','height','format','offset','size','original_sha256','source_x0','source_y0','source_x1','source_y1','style','png','png_sha256','native_sha256')

def load_inventory():
    with INVENTORY.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    result={(r['bank'],int(r['texture'])):r for r in rows};assert len(result)==len(rows)
    return result

def load_manifest():
    with TARGETS.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    result={(r['bank'],int(r['texture'])):r for r in rows};assert len(result)==len(rows)
    return result

def source_region(raw,info):
    _,w,h,fmt,off,size=info;im=stpl.decode(raw,info);opaque=im.getchannel('A').getextrema()==(255,255);box=im.getbbox()
    if opaque:
        assert all(im.getpixel(pt)==(0,0,0,255) for pt in ((0,0),(0,h-1),(w-1,0),(w-1,h-1)))
        box=ImageChops.difference(im.convert('RGB'),Image.new('RGB',(w,h))).getbbox()
    assert box;return box,opaque

def raster_png(r):return MODIFIED/r['bank']/f'{int(r["texture"]):03}.png'

def check_source(row,raw,info,inv):
    _,w,h,fmt,off,size=info;assert fmt==14 and stpl.sha(raw[off:off+size])==row['original_sha256']
    assert tuple(map(int,(inv['width'],inv['height'],inv['format'],inv['offset'],inv['size'])))==(w,h,fmt,off,size)
    assert inv['original_sha256']==row['original_sha256'];return w,h,fmt,off,size

def create_inventory():
    # Metadata only; do not copy the source PNG previews, ISO, WBFS or media.
    output=io.StringIO(newline='');wr=csv.writer(output);wr.writerow(('bank','texture','width','height','format','offset','size','original_sha256','png'))
    count=0
    for p in stpl.locate():
        name=p.relative_to(stpl.SOURCE).as_posix();raw=stpl.decompress(p.read_bytes())
        for i,w,h,fmt,off,size in stpl.entries(raw):
            wr.writerow((name,i,w,h,fmt,off,size,stpl.sha(raw[off:off+size]),f'original/{name}/{i:03}.png'));count+=1
    ROOT.mkdir(parents=True,exist_ok=True);INVENTORY.write_bytes(output.getvalue().encode('utf-8-sig'));print('inventory',count,'source texture records (metadata only)')

def prepare(rows,render,bootstrap=False):
    if not INVENTORY.exists():create_inventory()
    inv=load_inventory();previous=load_manifest() if TARGETS.exists() else {};cache={};result=[];pending=[];restored=0
    if bootstrap:assert not previous,'bootstrap must not replace edited persistent inputs'
    for row in rows:
        key=row['bank'];i=int(row['texture']);assert row['TR']
        if key not in cache:cache[key]=stpl.decompress((stpl.SOURCE/key).read_bytes())
        raw=cache[key];info=stpl.entries(raw)[i];w,h,fmt,off,size=check_source(row,raw,info,inv[key,i]);box,opaque=source_region(raw,info);p=raster_png(row)
        old=previous.get((key,i));target=stpl.decompress((stpl.PATCH/key).read_bytes())[off:off+size] if bootstrap else None
        # PNG edits are authoritative unless the corresponding TR CSV value changes.
        data=None
        if bootstrap:
            legacy=stpl.WORK/'modified'/key/f'{i:03}.png'
            if legacy.is_file():data=legacy.read_bytes()
            else:
                bio=io.BytesIO();render(row['TR'],w,h,box,opaque).save(bio,format='PNG');data=bio.getvalue();restored+=1
        elif not p.is_file() or old is None or old['TR']!=row['TR']:
            bio=io.BytesIO();render(row['TR'],w,h,box,opaque).save(bio,format='PNG');data=bio.getvalue()
        else:data=p.read_bytes()
        with Image.open(io.BytesIO(data)) as im:assert im.size==(w,h);encoded=stpl.cmpr_encode(im)
        assert len(encoded)==size and encoded!=raw[off:off+size]
        if bootstrap:assert encoded==target,(key,i,'cannot reproduce prior native payload')
        if not p.is_file() or data!=p.read_bytes():pending.append((p,data))
        result.append(dict(bank=key,texture=i,EN=row['EN'],TR=row['TR'],width=w,height=h,format=fmt,offset=off,size=size,original_sha256=row['original_sha256'],source_x0=box[0],source_y0=box[1],source_x1=box[2],source_y1=box[3],style='opaque_black' if opaque else 'transparent',png=p.relative_to(ROOT).as_posix(),png_sha256=stpl.sha(data),native_sha256=stpl.sha(encoded)))
    assert len({(r['bank'],r['texture']) for r in result})==len(rows)
    for p,data in pending:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    with TARGETS.open('w',encoding='utf-8-sig',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=FIELDS);wr.writeheader();wr.writerows(result)
    print('persistent raster inputs',len(result),'PNG; new/updated',len(pending),'bootstrap source-render recovered',restored)
