"""Source-proven core clipped glyph restoration; existing FTE geometry is unchanged."""
from pathlib import Path
from functools import lru_cache
import hashlib,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
import native_visual_inputs as N
from sonic_one import pack_gvr
DIR=N.B/'varliklar/core_glyph_repair'
FONT=Path('C:/Windows/Fonts/arial.ttf')
PAD=16
def quantize(im):return (np.rint(np.asarray(im,dtype=np.float32)/17).astype(np.uint8)*17)
def source_glyph(rect,size,c):
 i,x,y,X,Y=rect;p=Image.new('L',(288,288));f=ImageFont.truetype(str(FONT),size)
 ImageDraw.Draw(p).text((x+PAD+size*.2,y+PAD+size*.86),c,font=f,fill=255,anchor='ls')
 a=quantize(p);ys,xs=np.where(a);bb=[int(xs.min())-PAD,int(ys.min())-PAD,int(xs.max())+1-PAD,int(ys.max())+1-PAD]
 return a,bb
def save(a,path):
 Image.fromarray(a).save(DIR/path)
 return dict(png=path,pixels_sha256=N.sha(a.tobytes()),size=[a.shape[1],a.shape[0]])
def read(r):
 with Image.open(DIR/r['png']) as im:
  assert im.mode=='L' and list(im.size)==r['size'];a=np.array(im)
 assert np.all(a%17==0) and N.sha(a.tobytes())==r['pixels_sha256']
 return a
def export():
 DIR.mkdir(parents=True,exist_ok=True);m={'title':'RSVP8P','font_sha256':N.sha(FONT.read_bytes()),'source_font':'Arial regular exact pre-existing core renderer','padding':PAD,'pages':{}}
 for stem,r in N.plan()['core'].items():
  assert len(r['pages'])==1;p=r['pages'][0];legacy=np.array(N.read(p));N.check_core_page(r,p,Image.fromarray(legacy))
  old=np.zeros((288,288),np.uint8);new=old.copy();old_support=np.zeros(old.shape,np.uint8);new_support=old_support.copy();records=[]
  for k,v in r['glyphs'].items():
   size,cp=map(int,k.split(':'));c=chr(cp);i,x,y,X,Y=v['rect'];assert i==p['texture_index']
   if c==' ':continue
   a,bb=source_glyph(v['rect'],size,c);bx,by,BX,BY=bb
   dx=max(x-bx,0)-max(BX-X,0);dy=max(y-by,0)-max(BY-Y,0);assert dx==0
   assert x<=bx+dx<=BX+dx<=X and y<=by+dy<=BY+dy<=Y
   q=np.roll(a,dy,axis=0)
   old_support+=(a>0);new_support+=(q>0);old=np.maximum(old,a);new=np.maximum(new,q)
   if dy==0:continue
   assert dy in (1,2) and by<y and c in 'ĞİÖÜ'
   full=a[by+PAD:BY+PAD,bx+PAD:BX+PAD];target=q[y+PAD:Y+PAD,x+PAD:X+PAD]
   outside=int(np.count_nonzero(a)-np.count_nonzero(a[y+PAD:Y+PAD,x+PAD:X+PAD]));phys=int(np.count_nonzero(a[:PAD]))
   r0=dict(stem=stem,key=k,gid=v['gid'],native_row_hex=v['native_row_hex'],rect=v['rect'],codepoint=cp,size_native=size,preexisting_draw_position=[x+size*.2,y+size*.86],source_tight_bounds=bb,shift_y=dy,clipped_outside_uv=outside,clipped_above_page=phys)
   r0['source_full']=save(full,f'{stem}_{v["gid"]}_complete_source.png')
   r0['repaired_roi']=save(target,f'{stem}_{v["gid"]}_repaired.png')
   records.append(r0)
  assert not np.any(old_support>1) and not np.any(new_support>1)
  assert np.array_equal(old[PAD:PAD+256,PAD:PAD+256],legacy)
  if records:
   actual=new[PAD:PAD+256,PAD:PAD+256]
   N.check_core_page(r,p,Image.fromarray(legacy))
   allowed=np.zeros(legacy.shape,bool)
   for rr in records:
    _,x,y,X,Y=rr['rect'];allowed[y:Y,x:X]=True
    bx,by,BX,BY=rr['source_tight_bounds'];a=read(rr['source_full']);assert np.array_equal(legacy[max(0,by):min(256,BY),max(0,bx):min(256,BX)],a[max(0,-by):a.shape[0]-max(0,BY-256),max(0,-bx):a.shape[1]-max(0,BX-256)]) or False
    # Protect other glyphs, including any legacy alpha outside the affected UV.
    allowed[max(0,by):min(256,BY),max(0,bx):min(256,BX)]|=a[max(0,-by):a.shape[0]-max(0,BY-256),max(0,-bx):a.shape[1]-max(0,BX-256)]>0
   assert np.array_equal(actual[~allowed],legacy[~allowed])
   cov=np.zeros(legacy.shape,bool)
   for v in r['glyphs'].values():
    _,x,y,X,Y=v['rect'];cov[y:Y,x:X]=True
   assert not actual[~cov].any()
   m['pages'][stem]=dict(texture_index=p['texture_index'],name=p['name'],legacy_native_sha256=p['native_sha256'],legacy_pixel_sha256=N.sha(legacy.tobytes()),new_native_sha256=N.sha(pack_gvr(Image.fromarray(actual))),new_pixel_sha256=N.sha(actual.tobytes()),changed_pixels=int(np.count_nonzero(actual!=legacy)),glyphs=records)
 print('Proof',len(m['pages']),sum(len(r['glyphs']) for r in m['pages'].values()),sum(x['clipped_outside_uv'] for r in m['pages'].values() for x in r['glyphs']),sum(x['clipped_above_page'] for r in m['pages'].values() for x in r['glyphs']),flush=True)
 assert len(m['pages'])==6 and sum(len(r['glyphs']) for r in m['pages'].values())==21
 (DIR/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+chr(10),encoding='utf8')
@lru_cache(maxsize=1)
def plan():return json.loads((DIR/'manifest.json').read_text(encoding='utf8'))
def repair(stem,i,im):
 r=plan()['pages'].get(stem)
 if r is None or r['texture_index']!=i:return im
 legacy=quantize(im);assert N.sha(legacy.tobytes())==r['legacy_pixel_sha256']
 a=legacy.copy();allowed=np.zeros(a.shape,bool)
 # First clear only actual prior affected glyph ink (including bleed outside UV).
 for rr in r['glyphs']:
  _,x,y,X,Y=rr['rect'];bx,by,BX,BY=rr['source_tight_bounds'];full=read(rr['source_full']);dy=rr['shift_y']
  assert full.shape==(BY-by,BX-bx) and x<=bx<BX<=X and y<=by+dy<BY+dy<=Y
  xx,yy,XX,YY=max(0,bx),max(0,by),min(256,BX),min(256,BY)
  old=full[yy-by:YY-by,xx-bx:XX-bx];mask=old>0
  assert np.array_equal(a[yy:YY,xx:XX][mask],old[mask])
  a[yy:YY,xx:XX][mask]=0;allowed[yy:YY,xx:XX]|=mask
 # Apply exact whole source glyph translated minimally into existing native UV.
 for rr in r['glyphs']:
  _,x,y,X,Y=rr['rect'];bx,by,BX,BY=rr['source_tight_bounds'];full=read(rr['source_full']);dy=rr['shift_y']
  expected=np.zeros((Y-y,X-x),np.uint8);expected[by+dy-y:BY+dy-y,bx-x:BX-x]=full
  target=read(rr['repaired_roi']);assert np.array_equal(expected,target)
  assert not np.any(a[y:Y,x:X][target>0])
  a[y:Y,x:X][target>0]=target[target>0];allowed[y:Y,x:X]|=target>0
 assert np.array_equal(a[~allowed],legacy[~allowed]) and N.sha(a.tobytes())==r['new_pixel_sha256'] and int(np.count_nonzero(a!=legacy))==r['changed_pixels']
 im=Image.fromarray(a);assert N.sha(pack_gvr(im))==r['new_native_sha256']
 return im
def verify(stem,i,legacy,actual):
 r=plan()['pages'].get(stem)
 expected=repair(stem,i,legacy)
 assert N.sha(actual)==N.sha(pack_gvr(expected)) and np.array_equal(N.fast_alpha(actual),np.array(expected))
 if r is not None and r['texture_index']==i:
  roi=np.zeros((256,256),bool)
  core=N.plan()['core'][stem]
  for v in core['glyphs'].values():
   _,x,y,X,Y=v['rect'];roi[y:Y,x:X]=True
  assert not N.fast_alpha(actual)[~roi].any()
  for rr in r['glyphs']:
   old=core['glyphs'][rr['key']];assert old['gid']==rr['gid'] and old['native_row_hex']==rr['native_row_hex'] and old['rect']==rr['rect']
def source_check():
 assert N.sha(FONT.read_bytes())==plan()['font_sha256']
 for stem,p in plan()['pages'].items():
  for r in p['glyphs']:
   a,bb=source_glyph(r['rect'],r['size_native'],chr(r['codepoint']));assert bb==r['source_tight_bounds'];x,y,X,Y=bb
   assert np.array_equal(a[y+PAD:Y+PAD,x+PAD:X+PAD],read(r['source_full']))
 print('Original renderer padded source proof HATA 0; 21 clipped glyph masks exact')
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--export',action='store_true');args=ap.parse_args()
 if args.export:
  assert not (DIR/'manifest.json').exists(),'Preserve saved repair plan; export only to a new empty asset directory'
  export()
 source_check()
 for stem,r in plan()['pages'].items():
  p=N.plan()['core'][stem]['pages'][0];repair(stem,p['texture_index'],N.read(p))
  print(stem,len(r['glyphs']),r['changed_pixels'])
