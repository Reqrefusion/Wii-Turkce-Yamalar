"""RFEP01 editable pure label native render and HOME glyph assets."""
from pathlib import Path
import csv,hashlib,json,os
from functools import lru_cache
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/native_graphics_inputs'
def sha(b):return hashlib.sha256(b).hexdigest()
def generated():return os.environ.get('RFEP01_ASSET_MODE')=='generated'
def rows(n,group=None):
 if n=='menu_extra.csv':
  from menu_rows import read_menu
  return read_menu(ROOT,group)
 return list(csv.DictReader((ROOT/'ceviri'/n).open(encoding='utf-8-sig',newline='')))
def save(im,prefix):
 h=sha(im.tobytes());name=f'{prefix}_{im.width}x{im.height}_{h[:20]}.png';p=DIR/name
 if not p.exists():im.save(p)
 return dict(png=name,mode=im.mode,size=list(im.size),baseline_pixels_sha256=h)
def read(r):
 p=DIR/r['png'];assert p.resolve().is_relative_to(DIR.resolve())
 with Image.open(p) as im:
  assert im.mode==r['mode'] and list(im.size)==r['size'];return im.copy()
@lru_cache(maxsize=1)
def plan():return json.loads((DIR/'manifest.json').read_text(encoding='utf8'))
def key(group,row):return group+'#'+row['path']+'#'+row['index']
def expected(group,row,old,draw):
 if generated():return draw()
 r=plan()['graphics'][key(group,row)];assert r['row']=={k:v for k,v in row.items() if k!='TR'} and sha(old)==r['source_texture_sha256']
 if row['TR']!=r['TR']:return draw()
 return read(r)
def home_label(orig,text,member):
 if generated():return None
 r=plan()['home_labels'][member];assert sha(orig)==r['source_sha256']
 if text!=r['TR']:return None
 im=read(r);assert all(v%17==0 for v in im.tobytes()) and im.getbbox();return im
def home_glyph(source,cp,gid,geometry):
 if generated():return None
 r=plan()['home_font']['glyphs'][str(cp)];assert sha(source)==plan()['home_font']['source_sha256'] and gid==r['gid'] and list(geometry)==plan()['home_font']['source_geometry']
 im=read(r);assert all(v%17==0 for v in im.tobytes()) and im.getbbox()
 return im,tuple(r['metric'])
def export():
 import graphics_menu as G,menu_extra as M,menu_extra2 as N,menu_extra3 as P,home_menu as H,home_dogrula as D
 from font_tr import lz10
 DIR.mkdir(parents=True,exist_ok=True);out=ROOT/'yama/riivolution/RFEP01/files';m={'title':'RFEP01','graphics':{},'home_labels':{},'home_font':{}}
 for group,filename,source,mod in [('title','graphics_labels.csv',G.SOURCE,G),('extra1','menu_extra.csv',M.SOURCE,M),('extra2','menu_extra2.csv',N.SOURCE,N),('extra3','menu_extra.csv',P.SOURCE,N)]:
  raw_cache={}
  for r in rows(filename,group):
   path=r['path'];packed=(source/path).read_bytes()
   if path not in raw_cache:raw_cache[path]=(lz10(packed),lz10((out/path).read_bytes()))
   a,b=raw_cache[path]
   if group=='title':
    w,h,o=G.unpack(a,int(r['index']));fmt=5;z=w*h*2;old=a[o:o+z];im=G.render(G.decode(old,w,h),r['TR'],r['kind']);encoded=G.encode(im)
   else:
    w,h,fmt,o,z=mod.tex(a,int(r['index']));old=a[o:o+z];src=mod.decode(old,w,h,fmt)
    im=P.draw(src,r['TR']) if group=='extra3' else mod.draw(src,r['TR'],r['style']);encoded=mod.encode(im,old,fmt)
   assert sha(packed)==r['source_sha256'] and sha(old)==r['texture_sha256'] and encoded==b[o:o+z] and encoded!=old
   rec=dict(row={k:v for k,v in r.items() if k!='TR'},TR=r['TR'],source_archive_sha256=sha(packed),source_texture_sha256=sha(old),baseline_target_native_sha256=sha(encoded),geometry=dict(index=int(r['index']),width=w,height=h,format=fmt,offset=o,length=z),source_alpha_bbox=list(mod.decode(old,w,h,fmt).getchannel('A').getbbox()) if group!='title' else list(G.decode(old,w,h).getchannel('A').getbbox()))
   rec.update(save(im,'label'));m['graphics'][key(group,r)]=rec
  print(group,len([k for k in m['graphics'] if k.startswith(group+'#')]))
 a=lz10((H.SOURCE/H.ARC_PATH).read_bytes());b=lz10((out/H.ARC_PATH).read_bytes());oi=D.u8(a);ni=D.u8(b)
 for r in rows('home_labels.csv'):
  if r['EN']==r['TR']:continue
  name=r['member'];_,o,z=oi[name];_,O,Z=ni[name];old=a[o:o+z];new=b[O:O+Z];im,off=D.read_i4(new)
  assert sha(old)==r['source_sha256'] and H.render_label(old,r['TR'])==new
  m['home_labels'][name]=dict(TR=r['TR'],source_sha256=sha(old),source_arc_sha256=sha(a),target_native_sha256=sha(new),native_offset=off,format=0,**save(im,'home_label'))
 name=next(k for k in oi if k.endswith('.brfnt'));_,o,z=oi[name];_,O,Z=ni[name];ff=a[o:o+z];FF=b[O:O+Z];F,met,geo,gl=D.parse_rfnt(ff);T,tm,tg,tgl=D.parse_rfnt(FF);_,_,_,PGeo=H.parse_font(ff)
 m['home_font']=dict(member=name,source_arc_sha256=sha(a),source_sha256=sha(ff),target_sha256=sha(FF),source_geometry=list(PGeo),glyphs={})
 cw,ch=geo[:2]
 for cp in sorted(set(T)-set(F)):
  gid=T[cp];pix=tgl(gid);im=Image.frombytes('L',(cw,ch),bytes(v*17 for v in pix))
  page,slot=divmod(gid,geo[6]*geo[7]);roi=[page,1+slot%geo[6]*(cw+1),1+slot//geo[6]*(ch+1),cw,ch]
  m['home_font']['glyphs'][str(cp)]=dict(codepoint=cp,gid=gid,metric=list(tm[gid]),roi=roi,**save(im,'home_glyph'))
 assert len(m['graphics'])==110 and len(m['home_labels'])==14 and len(m['home_font']['glyphs'])==13
 (DIR/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+chr(10),encoding='utf8')
 print('110 pure lexical native textures,14 HOME labels,13 new HOME RFNT glyphs')
def verify(root,outputs):
 import graphics_menu as G,menu_extra as M,menu_extra2 as N,menu_extra3 as P,home_menu as H,home_dogrula as D
 from font_tr import lz10
 count=0
 for group,filename,source,mod in [('title','graphics_labels.csv',G.SOURCE,G),('extra1','menu_extra.csv',M.SOURCE,M),('extra2','menu_extra2.csv',N.SOURCE,N),('extra3','menu_extra.csv',P.SOURCE,N)]:
  cache={}
  for row in rows(filename,group):
   rec=plan()['graphics'][key(group,row)];path=row['path']
   if path not in cache:
    pp=(source/path).read_bytes();cache[path]=(pp,lz10(pp),lz10((outputs/path).read_bytes()))
   pp,a,b=cache[path];geo=rec['geometry'];i=geo['index'];w,h,fmt,o,z=[geo[k] for k in ('width','height','format','offset','length')]
   # Independent TPL header parser verifies exact native identity.
   native=DIG(a,i);assert native==(w,h,fmt,o) and N.sha(pp)==rec['source_archive_sha256']
   old=a[o:o+z];target=b[o:o+z];assert sha(old)==rec['source_texture_sha256']
   if row['TR']==rec['TR']:
    im=read(rec)
    if group=='title':exp=G.encode(im)
    else:exp=mod.encode(im,old,fmt)
    assert target==exp
    if sha(im.tobytes())==rec['baseline_pixels_sha256']:assert sha(target)==rec['baseline_target_native_sha256']
   count+=1
 a=lz10((H.SOURCE/H.ARC_PATH).read_bytes());b=lz10((outputs/H.ARC_PATH).read_bytes());oi=D.u8(a);ni=D.u8(b)
 for row in rows('home_labels.csv'):
  if row['EN']==row['TR']:continue
  name=row['member'];r=plan()['home_labels'][name];_,o,z=oi[name];_,O,Z=ni[name];old=a[o:o+z];new=b[O:O+Z];im,off=D.read_i4(new)
  assert sha(old)==r['source_sha256'] and off==r['native_offset'] and old[:off]==new[:off]
  if row['TR']==r['TR']:assert im.tobytes()==read(r).tobytes()
 rf=plan()['home_font'];name=rf['member'];_,o,z=oi[name];_,O,Z=ni[name];old=a[o:o+z];new=b[O:O+Z]
 om,omt,og,oglyph=D.parse_rfnt(old);nm,nmt,ng,nglyph=D.parse_rfnt(new)
 assert sha(old)==rf['source_sha256'] and all(oglyph(i)==nglyph(i) for i in range(len(omt))) and omt==nmt[:len(omt)]
 for cp,r in rf['glyphs'].items():
  cp=int(cp);assert nm[cp]==r['gid'] and nmt[nm[cp]]==tuple(r['metric']);assert nglyph(nm[cp])==bytes(v//17 for v in read(r).tobytes())
 print('Native editable label masks/metadata HATA 0',count,'textures',len(plan()['home_labels']),'HOME labels',len(rf['glyphs']),'HOME glyphs')
def DIG(b,i):
 import struct
 assert b[:4]==bytes.fromhex('0020af30');n,t=struct.unpack_from('>II',b,4);assert 0<=i<n
 p,pal=struct.unpack_from('>II',b,t+8*i);h,w,fmt,o=struct.unpack_from('>HHII',b,p);assert pal==0
 return w,h,fmt,o
if __name__=='__main__':
 export()
 verify(ROOT,ROOT/'yama/riivolution/RFEP01/files')
