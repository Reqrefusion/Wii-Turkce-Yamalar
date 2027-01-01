"""Editable native SEMP4Q DefineFont3 paths, HOME and selected controller/strap ROI inputs."""
import csv,hashlib,io,json,os,struct
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/native_inputs'
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(n):return list(csv.DictReader((ROOT/'ceviri'/n).open(encoding='utf-8-sig',newline='')))
def generated():return os.environ.get('SEMP4Q_ASSET_MODE')=='generated'
def norm(x):return json.dumps(x,separators=(',',':'))
class Reader:
 def __init__(self,b):self.b=b;self.p=0
 def read(self,n,signed=False):
  q=0
  for _ in range(n):q=q*2+((self.b[self.p//8]>>(7-self.p%8))&1);self.p+=1
  return q-(1<<n) if signed and n and q>>(n-1) else q
class Writer:
 def __init__(self):self.b=bytearray();self.p=0
 def write(self,v,n):
  v&=(1<<n)-1
  for i in range(n-1,-1,-1):
   if self.p%8==0:self.b.append(0)
   self.b[-1]|=((v>>i)&1)<<(7-self.p%8);self.p+=1
def shape(raw):
 r=Reader(raw);f,l=r.read(4),r.read(4);assert (f,l)==(1,0)
 commands=[]
 while True:
  if not r.read(1):
   flag=r.read(5)
   if not flag:break
   assert not flag&16 and not flag&8
   move=None
   if flag&1:
    n=r.read(5);move=[r.read(n,True),r.read(n,True)]
   fill0=r.read(f) if flag&2 else None
   fill1=r.read(f) if flag&4 else None
   commands.append(['style',flag,move,fill0,fill1])
  else:
   straight=r.read(1);n=r.read(4)+2
   if straight:
    if r.read(1):dx,dy=r.read(n,True),r.read(n,True)
    elif r.read(1):dx,dy=0,r.read(n,True)
    else:dx,dy=r.read(n,True),0
    commands.append(['l',dx,dy])
   else:commands.append(['q',*(r.read(n,True) for _ in range(4))])
 return commands
def encode(commands):
 w=Writer();w.write(1,4);w.write(0,4)
 def bits(v):return max(2,abs(v).bit_length()+1)
 for kind,*ds in commands:
  if kind=='style':
   flag,move,fill0,fill1=ds;assert 0<flag<8
   w.write(0,1);w.write(flag,5)
   if flag&1:
    x,y=move;n=max(bits(x),bits(y));assert n<=31;w.write(n,5);w.write(x,n);w.write(y,n)
   if flag&2:w.write(fill0,1)
   if flag&4:w.write(fill1,1)
  else:
   assert kind in ('l','q') and len(ds)==(2 if kind=='l' else 4)
   w.write(1,1);w.write(kind=='l',1);n=max(bits(v) for v in ds);assert n<=17;w.write(n-2,4)
   if kind=='l':w.write(1,1)
   for v in ds:w.write(v,n)
 w.write(0,6);out=bytes(w.b);assert norm(shape(out))==norm(commands);return out
def bounds(commands):
 x=y=0;xx=[];yy=[]
 for kind,*ds in commands:
  if kind=='style':
   if ds[1] is not None:x,y=ds[1];xx.append(x);yy.append(y)
  else:
   for i in range(0,len(ds),2):x+=ds[i];y+=ds[i+1];xx.append(x);yy.append(y)
 assert xx and yy
 return min(xx),min(yy),max(xx),max(yy)
def tuple_meta(v):return dict(shape_sha256=sha(v[0]),advance_hex=v[1].hex(),bounds_hex=v[2].hex())
@lru_cache(maxsize=1)
def plan():
 m=json.loads((DIR/'manifest.json').read_text('utf-8'));assert m['title']=='SEMP4Q';return m
def read_image(r,mode):
 p=DIR/r['png'];assert p.resolve().is_relative_to(DIR.resolve())
 with Image.open(p) as im:
  assert im.mode==mode and list(im.size)==r['size'];return im.copy()
def font_record(en,lib,name,old_tag,c,donor):
 if generated():return donor
 f=plan()['gfx_font'];r=f['faces'][name.hex()]['glyphs'][str(c)]
 assert sha(en)==f['source_donor_sha256'] and sha(lib)==f['source_library_sha256'] and sha(old_tag)==f['faces'][name.hex()]['source_library_tag_sha256']
 assert tuple_meta(donor)==r['baseline']
 raw=bytes.fromhex(r['native_shape_hex']);assert sha(raw)==r['baseline']['shape_sha256']
 old=shape(raw);paths=r['paths']
 if norm(old)!=norm(paths):
  a,b,d,e=bounds(old);x,y,X,Y=bounds(paths);assert a<=x<=X<=d and b<=y<=Y<=e
  raw=encode(paths)
 return raw,bytes.fromhex(r['baseline']['advance_hex']),bytes.fromhex(r['baseline']['bounds_hex'])
def verify_font(en,lib,name,old_tag,c,donor,result):
 assert result==font_record(en,lib,name,old_tag,c,donor)
def label_guard(name,c,raw,q,offset,en):
 if generated():return
 r=plan()['gfx_labels'][name+'#'+str(c)]
 assert r['source_asset_sha256']==sha(raw) and r['source_tag_sha256']==sha(q) and r['prefix_sha256']==sha(q[:offset]) and r['EN']==en
def label_verify(name,c,a,q,p,txt,Q,Txt):
 r=plan()['gfx_labels'][name+'#'+str(c)]
 assert r['source_asset_sha256']==sha(a) and r['source_tag_sha256']==sha(q) and r['prefix_sha256']==sha(p) and r['EN']==txt
 if Txt==r['TR']:assert sha(Q)==r['baseline_target_tag_sha256']
def home_glyph(f,info,code,gid):
 m=plan()['home_font'];r=m['glyphs'][str(code)];assert sha(f)==m['source_font_sha256'] and list(info)==m['source_geometry'] and gid==r['gid']
 im=read_image(r,'L');assert all(v%17==0 for v in im.tobytes()) and im.getbbox()
 return im,tuple(r['metric'])
def home_label(q,text,name):
 r=plan()['home_labels'][name];assert sha(q)==r['source_sha256'] and r['TR']==text
 im=read_image(r,'L');assert all(v%17==0 for v in im.tobytes());return im
def home_verify_glyph(src,code,gid,metric,pixels):
 r=plan()['home_font']['glyphs'][str(code)];assert sha(src)==plan()['home_font']['source_font_sha256'] and gid==r['gid'] and list(metric)==r['metric']
 assert bytes(v*17 for v in pixels)==read_image(r,'L').tobytes()
def home_verify_label(orig,new,text,name):
 from home_dogrula import read_i4
 r=plan()['home_labels'][name];assert sha(orig)==r['source_sha256'] and text==r['TR']
 a,off=read_i4(orig);b,no=read_i4(new);assert off==no and orig[:off]==new[:off] and b.tobytes()==read_image(r,'L').tobytes()
def crop_key(r):return r['sha256']+':'+r['id']
def rect(r):return tuple(int(r[x]) for x in ('x0','y0','x1','y1'))
def blocks(b,r):
 x,y,X,Y=rect(r);return b''.join(b[128+((yy//4)*160+xx//4)*8:128+((yy//4)*160+xx//4)*8+8] for yy in range(y,Y,4) for xx in range(x,X,4))
def control_image(b,row):
 r=plan()['controls'][crop_key(row)];assert sha(b)==row['sha256'] and row['path'] in r['paths'] and {k:v for k,v in row.items() if k!='path'}==r['recipe']
 im=read_image(r,'RGB');return im,r
def control_blocks(row,candidate,im,r):
 if sha(im.tobytes())!=r['baseline_render_sha256']:return blocks(candidate,row)
 p=DIR/r['bc1'];assert p.resolve().is_relative_to(DIR.resolve());raw=p.read_bytes();assert sha(raw)==r['baseline_blocks_sha256'];return raw
def control_verify(a,b,row):
 r=plan()['controls'][crop_key(row)];im,_=control_image(a,row);assert sha(blocks(a,row))==r['source_blocks_sha256']
 if sha(im.tobytes())==r['baseline_render_sha256']:assert sha(blocks(b,row))==r['baseline_blocks_sha256']
def strap_image(b,row):
 r=plan()['strap'][crop_key(row)];assert sha(b)==row['sha256'] and row['path'] in r['paths'] and {k:v for k,v in row.items() if k!='path'}==r['recipe']
 return read_image(r,'RGB')
def strap_verify(b,row,got):
 import strap_grafik as sg
 r=plan()['strap'][crop_key(row)];x,y,X,Y=rect(row);assert sha(sg.decode(b)[y:Y,x:X,1:4].tobytes())==r['source_roi_sha256']
 assert got==strap_image(b,row).tobytes()
def export():
 import font_native as fn,home_menu as hm,home_dogrula as hv,controls_grafik as cg,strap_grafik as sg,gfx_labels_dogrula as gv,numpy as np
 out=ROOT/'yama/riivolution/SEMP4Q/files';DIR.mkdir(parents=True,exist_ok=True)
 en=(fn.S/fn.EN).read_bytes();lib=(fn.S/fn.LIB).read_bytes();target=(out/fn.LIB).read_bytes();donors={fn.font(q)[1]:(q,fn.font(q)) for t,q in fn.tags(en)[1] if t==75};faces={}
 for (t,old),(T,new) in zip(fn.tags(lib)[1],fn.tags(target)[1]):
  if t!=75:continue
  h,name,m,g,k=fn.font(old);H,N,M,G,K=fn.font(new);dt,d=donors[name];a={}
  assert g.keys()<G.keys() and all(G[c]==d[3][c] for c in set(G)-set(g))
  for c in sorted(set(G)-set(g)):
   v=G[c];a[str(c)]=dict(codepoint=f'U+{c:04X}',native_shape_hex=v[0].hex(),paths=shape(v[0]),baseline=tuple_meta(v),source_donor_tag_sha256=sha(dt))
  placeholder=d[3][ord('Ğ')][0];same=[c for c,v in d[3].items() if v[0]==placeholder]
  assert len(same)==515 and all(d[3][ord(c)][0]==placeholder for c in 'ĞğİŞş') and d[3][ord('ı')][0]!=placeholder
  faces[name.hex()]=dict(name=name.decode('latin1'),source_library_tag_sha256=sha(old),source_donor_tag_sha256=sha(dt),glyphs=a,placeholder_proof=dict(shape_sha256=sha(placeholder),shared_native_codepoint_count=len(same),placeholder_TR_codes=[ord(c) for c in 'ĞğİŞş'],outline_bounds=list(bounds(shape(placeholder))),visual_classification='source missing-glyph box; not real Turkish letter shapes'))
 font=dict(source_donor_sha256=sha(en),source_library_sha256=sha(lib),baseline_target_sha256=sha(target),faces=faces)
 path='Nintendo/HomeButton2/homeBtn_ENG.arc';a=(fn.S/path).read_bytes();b=(out/path).read_bytes();ae=hv.u8(a);be=hv.u8(b);hl={}
 for r in rows('home_labels.csv'):
  if r['EN']==r['TR']:continue
  name=r['member'];_,o,n=ae[name];_,p,q=be[name];src=a[o:o+n];dst=b[p:p+q];im,off=hv.read_i4(dst);png='home_label_'+Path(name).name+'.png';im.save(DIR/png)
  hl[name]=dict(source_sha256=sha(src),source_member_offset=o,source_i4_offset=off,EN=r['EN'],TR=r['TR'],size=list(im.size),png=png,baseline_pixels_sha256=sha(im.tobytes()))
 name=next(k for k in ae if k.endswith('.brfnt'));_,o,n=ae[name];_,p,q=be[name];src=a[o:o+n];dst=b[p:p+q];_,om,oldmetrics,info=hm.parse_font(src);nm,mt,ni,pixels=hv.parse_rfnt(dst);hf={}
 for c in sorted(set(nm)-set(om)):
  gid=nm[c];cw,ch=ni[:2];raw=pixels(gid);png=f'home_font_U{c:04X}.png';Image.frombytes('L',(cw,ch),bytes(v*17 for v in raw)).save(DIR/png)
  page,cell=divmod(gid,ni[6]*ni[7]);roi=[1+(cell%ni[6])*(cw+1),1+(cell//ni[6])*(ch+1),cw,ch]
  hf[str(c)]=dict(gid=gid,metric=list(mt[gid]),target_page=page,target_roi=roi,size=[cw,ch],png=png,baseline_pixels_sha256=sha(raw))
 homefont=dict(member=name,source_font_sha256=sha(src),source_geometry=list(info),source_font_metrics_count=len(oldmetrics),arial_sha256=sha(Path('C:/Windows/Fonts/arial.ttf').read_bytes()),glyphs=hf)
 controls={};ss={}
 rr=rows('controls_grafik.csv')
 for n in sorted({r['path'] for r in rr}):
  rr2=[r for r in rr if r['path']==n];src=(cg.SOURCE/n).read_bytes();dst=(out/n).read_bytes();im=cg.decode(src)
  for r in rr2:cg.render_label(im,r)
  mem=io.BytesIO();im.save(mem,format='DDS',pixel_format='DXT1');candidate=mem.getvalue()
  for r in rr2:
   key=crop_key(r);region=im.crop(rect(r));assert blocks(candidate,r)==blocks(dst,r)
   if key in controls:
    x=controls[key];assert x['baseline_render_sha256']==sha(region.tobytes()) and x['baseline_blocks_sha256']==sha(blocks(dst,r));x['paths'].append(n);continue
   stem='control_'+r['sha256'][:8]+'_'+r['id'];png=stem+'.png';bc1=stem+'.bc1';region.save(DIR/png);(DIR/bc1).write_bytes(blocks(dst,r))
   controls[key]=dict(recipe={k:v for k,v in r.items() if k!='path'},paths=[n],roi=list(rect(r)),size=list(region.size),png=png,bc1=bc1,source_blocks_sha256=sha(blocks(src,r)),baseline_render_sha256=sha(region.tobytes()),baseline_blocks_sha256=sha(blocks(dst,r)))
 for r in rows('strap_grafik.csv'):
  n=r['path'];src=(cg.SOURCE/n).read_bytes();dst=(out/n).read_bytes();x,y,X,Y=rect(r);area=sg.decode(dst)[y:Y,x:X,1:4];key=crop_key(r)
  if key in ss:
   assert ss[key]['baseline_pixels_sha256']==sha(area.tobytes());ss[key]['paths'].append(n);continue
  png='strap_'+r['sha256'][:8]+'_'+r['id']+'.png';Image.fromarray(area,'RGB').save(DIR/png)
  ss[key]=dict(recipe={k:v for k,v in r.items() if k!='path'},paths=[n],roi=list(rect(r)),size=[X-x,Y-y],png=png,source_roi_sha256=sha(sg.decode(src)[y:Y,x:X,1:4].tobytes()),baseline_pixels_sha256=sha(area.tobytes()))
 labels={}
 for n in sorted({r['asset'] for r in rows('gfx_labels.csv')}):
  src=(fn.S/n).read_bytes();dst=(out/n).read_bytes();targets={int(r['character']):r for r in rows('gfx_labels.csv') if r['asset']==n}
  for (t,q,_),(T,Q,_) in zip(gv.frame(src)[1],gv.frame(dst)[1]):
   if t!=37:continue
   c=int.from_bytes(q[:2],'little')
   if c not in targets:continue
   pre,en=gv.field(q);P,tr=gv.field(Q);assert pre==P
   labels[n+'#'+str(c)]=dict(asset=n,id=c,source_asset_sha256=sha(src),source_tag_sha256=sha(q),prefix_sha256=sha(pre),prefix_hex=pre.hex(),baseline_target_tag_sha256=sha(Q),EN=en,TR=tr)
 assert sum(len(f['glyphs']) for f in faces.values())==12 and len(hf)==13 and len(hl)==14 and len(controls)==26 and len(ss)==4 and len(labels)==38
 (DIR/'manifest.json').write_text(json.dumps(dict(title='SEMP4Q',gfx_font=font,home_font=homefont,home_labels=hl,controls=controls,strap=ss,gfx_labels=labels),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('EXPORTED 12 existing native font vector records, 13 RFNT, 14 HOME, 26 BC1 ROI render masks, 4 strap ROI, 38 native text label proofs')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');a=p.parse_args()
 if a.export:export()
 else:print('Use dogrula.py for full independent verification')
