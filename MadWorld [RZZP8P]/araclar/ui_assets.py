"""RZZP8P edited UI ROI inputs only. Native CI8 indices and CMPR exact blocks + editable PNG."""
from pathlib import Path
import argparse,csv,collections,hashlib,io,json,struct
from PIL import Image
import idd_ui as I
import strap as S
import madworld_codec as C
ROOT=C.ROOT;OUT=ROOT/'yama/riivolution/RZZP8P';ASSET='varliklar/ui_native';MANIFEST='ui_plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def key(r):return '|'.join(r[k] for k in ('file','texture','x0','y0','x1','y1'))
def region(r):return tuple(int(r[k]) for k in ('x0','y0','x1','y1'))
def labels(r):return {k:r[k] for k in ('EN','TR','style')}
def filename(r,kind):return f"{kind}/{Path(r['file']).stem}_{r['texture']}_{r['x0']}_{r['y0']}.png"
def png(im):
 f=io.BytesIO();im.save(f,format='PNG',optimize=True);return f.getvalue()
def idd_source(raw,r):
 i=int(r['texture']);off,pal=I.atlas(raw,i);x,y,X,Y=region(r);src=Image.frombytes('L',(X-x,Y-y),bytes(pal[raw[I.loc(off,a,b)]][3] for b in range(y,Y) for a in range(x,X)));a,b,c,d=src.getbbox();box=(x+a,y+b,x+c,y+d);return off,pal,box
def idd_raw_palette(raw,r):
 t=4096;i=int(r['texture']);_,pal=struct.unpack_from('>II',raw,t+12+8*i);n,_,fmt,pp=struct.unpack_from('>HHII',raw,t+pal);assert (n,fmt)==(256,2);return raw[t+pp:t+pp+512]
def idd_pixels(raw,off,box):
 x,y,X,Y=box;return bytes(raw[I.loc(off,a,b)] for b in range(y,Y) for a in range(x,X))
def idd_png(data,pal,size):
 im=Image.frombytes('P',size,data);im.putpalette([v for c in pal for v in c[:3]]);im.info['transparency']=bytes(c[3] for c in pal);return png(im)
def read_idd_png(raw,pal,size):
 with Image.open(io.BytesIO(raw)) as im:
  assert im.format=='PNG' and im.mode=='P' and im.size==tuple(size) and im.getpalette()==[v for c in pal for v in c[:3]] and bytes(im.info['transparency'])==bytes(c[3] for c in pal);return im.tobytes()
def strap_source(raw,r):
 w,h,o=S.entries(raw)[int(r['texture'])];x,y,X,Y=region(r);assert not any(v%4 for v in (x,y,X,Y));return w,h,o,(x,y,X,Y)
def blocks(raw,w,o,box):
 x,y,X,Y=box;return b''.join(raw[S.loc(w,o,a,b):S.loc(w,o,a,b)+8] for b in range(y,Y,4) for a in range(x,X,4))
def decode_cmpr(raw,size):
 w,h=size;assert len(raw)==w*h//2;im=Image.new('RGBA',size)
 for j in range(0,len(raw),8):
  k=j//8;x=(k%(w//4))*4;y=(k//(w//4))*4;colors=S.decode_block(raw[j:j+8])
  for i,c in enumerate(colors):im.putpixel((x+i%4,y+i//4),c)
 return im

def encode_cmpr(im):
 f=io.BytesIO();im.save(f,format='DDS',pixel_format='DXT1');d=f.getvalue();assert d[84:88]==b'DXT1' and len(d)==128+im.width*im.height//2
 out=bytearray()
 for j in range(128,len(d),8):
  c,z,ix=struct.unpack_from('<HHI',d,j);rev=sum(((ix>>(2*k))&3)<<(30-2*k) for k in range(16));out+=struct.pack('>HHI',c,z,rev)
 return bytes(out)
def load(root=None):
 folder=(root or ROOT)/ASSET;plan=json.loads((folder/MANIFEST).read_text(encoding='utf8'));assert plan['version']==1;return folder,plan

def idd_apply(raw,rows,root=None):
 folder,plan=load(root);out=bytearray(raw);seen=set()
 for r in rows:
  g=plan['idd'][key(r)];assert sha(raw)==g['source_sha256'] and labels(r)==g['labels'];off,pal,box=idd_source(raw,r);assert list(box)==g['roi'] and off==g['atlas_offset'] and [list(c) for c in pal]==g['palette'] and idd_raw_palette(raw,r).hex()==g['palette_raw_hex'] and sha(idd_pixels(raw,off,box))==g['source_roi_sha256'];x,y,X,Y=box
  assert g['mask']==filename(r,'idd');v=read_idd_png((folder/g['mask']).read_bytes(),pal,(X-x,Y-y));j=0
  for yy in range(y,Y):
   for xx in range(x,X):
    k=I.loc(off,xx,yy);assert k not in seen;seen.add(k);a=v[j];j+=1
    if a!=raw[k] and pal[a][3]:assert pal[a][:3]==(255,255,255)
    out[k]=a
 return bytes(out)

def strap_apply(raw,rows,root=None):
 folder,plan=load(root);out=bytearray(raw);seen=set()
 for r in rows:
  g=plan['strap'][key(r)];w,h,o,box=strap_source(raw,r);x,y,X,Y=box;size=(X-x,Y-y);assert sha(raw)==g['source_sha256'] and labels(r)==g['labels'] and [w,h,o]==g['texture'] and list(box)==g['roi'] and sha(blocks(raw,w,o,box))==g['source_blocks_sha256']
  assert g['mask']==filename(r,'strap') and g['native']==g['mask'].replace('.png','.cmpr');base=(folder/g['native']).read_bytes();assert sha(base)==g['baseline_cmpr_sha256'] and sha(decode_cmpr(base,size).tobytes())==g['baseline_rgba_sha256']
  with Image.open(folder/g['mask']) as im:
   assert im.format=='PNG' and im.mode=='RGBA' and im.size==size and all(c[3]==255 for c in im.getdata());data=base if sha(im.tobytes())==g['baseline_rgba_sha256'] else encode_cmpr(im)
  j=0
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    p=S.loc(w,o,xx,yy);assert p not in seen;seen.add(p);out[p:p+8]=data[j:j+8];j+=8
 return bytes(out)

def bootstrap():
 plan={'version':1,'idd':{},'strap':{},'baseline_xml_sha256':sha((ROOT/'yama/riivolution/RZZP8P.xml').read_bytes())};blobs={}
 for name,rs in I.load(ROOT).items():
  rel='files/subscr/'+name;raw=(C.SOURCE/rel).read_bytes();dst=(OUT/rel).read_bytes();assert I.patch(raw,rs,generated=True)==dst
  for r in rs:
   off,pal,box=idd_source(raw,r);x,y,X,Y=box;old=idd_pixels(raw,off,box);new=idd_pixels(dst,off,box);fname=filename(r,'idd');blobs[fname]=idd_png(new,pal,(X-x,Y-y));assert read_idd_png(blobs[fname],pal,(X-x,Y-y))==new;plan['idd'][key(r)]={'source_sha256':sha(raw),'baseline_output_sha256':sha(dst),'labels':labels(r),'roi':list(box),'atlas_offset':off,'palette':[list(c) for c in pal],'palette_raw_hex':idd_raw_palette(raw,r).hex(),'source_roi_sha256':sha(old),'baseline_roi_sha256':sha(new),'mask':fname}
 by=collections.defaultdict(list)
 with (ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):by[r['file']].append(r)
 for name,rs in by.items():
  rel='files/strap/'+name;raw=(C.SOURCE/rel).read_bytes();dst=(OUT/rel).read_bytes();assert S.patch(raw,rs,generated=True)==dst
  for r in rs:
   w,h,o,box=strap_source(raw,r);x,y,X,Y=box;old=blocks(raw,w,o,box);new=blocks(dst,w,o,box);im=decode_cmpr(new,(X-x,Y-y));fname=filename(r,'strap');native=fname.replace('.png','.cmpr');blobs[fname]=png(im);blobs[native]=new;plan['strap'][key(r)]={'source_sha256':sha(raw),'baseline_output_sha256':sha(dst),'labels':labels(r),'texture':[w,h,o],'roi':list(box),'source_blocks_sha256':sha(old),'baseline_cmpr_sha256':sha(new),'baseline_rgba_sha256':sha(im.tobytes()),'mask':fname,'native':native}
 assert len(plan['idd'])==24 and len(plan['strap'])==16;return plan,blobs

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true');a=ap.parse_args();folder=ROOT/ASSET
 if a.bootstrap:
  assert not (folder/MANIFEST).exists(),'editable native UI plan exists';plan,blobs=bootstrap();folder.mkdir(parents=True,exist_ok=True)
  for n,b in blobs.items():p=folder/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  (folder/MANIFEST).write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 result=I.build_idd(ROOT,C.SOURCE)|S.build_strap(ROOT,C.SOURCE);assert all((OUT/n).read_bytes()==b for n,b in result.items());print('UI native masks HATA 0: 24 IDD CI8, 16 unique CMPR rectangles/24 physical, 8 existing outputs byte exact')
if __name__=='__main__':main()
