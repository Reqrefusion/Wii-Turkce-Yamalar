"""Editable native masks for RS9P8P; preserve source palettes and ROI bytes."""
import csv,hashlib,json,struct as s,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
import numpy as np
import yama_uret as y, font_native as F, strap_native as S, home_native as H, home_dogrula as HD, ui_native as U
from riders_codec import walk,read,ooch
ROOT=y.ROOT/'varliklar/native_work';PLAN=ROOT/'plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))
def palette(raw):
 rgb=[];alpha=[]
 for v, in s.iter_unpack('>H',raw):
  if v&0x8000:alpha.append(255);rgb.extend(((v>>k)&31)*255//31 for k in (10,5,0))
  else:alpha.append(((v>>12)&7)*255//7);rgb.extend(((v>>k)&15)*17 for k in (8,4,0))
 return rgb,bytes(alpha)
def save_p(path,a,pal):
 rgb,al=palette(pal);im=Image.fromarray(np.asarray(a,dtype=np.uint8),'P');im.putpalette(rgb+[0]*(768-len(rgb)));im.save(path,transparency=al)
def read_p(path,size,pal):
 im=Image.open(path);rgb,al=palette(pal);assert im.mode=='P'and im.size==size and im.getpalette()[:len(rgb)]==rgb and im.info.get('transparency')==al
 return np.asarray(im).copy()
def font_meta(f):
 return {'source_raw_sha256':sha(f.raw),'source_record_sha256':sha(f.raw[f.a:f.g]),'source_atlas_sha256':sha(f.data),'source_palette_hex':bytes(f.texhdr[-32:]).hex(),'source_header_sha256':sha(f.texhdr),'geometry':[f.W,f.H,f.cols,f.rows,f.cw,f.ch,f.pw,f.ph]}
def font_export(name,old,new,lib):
 f=F.Font(old);g=F.Font(new);p=font_meta(f);missing=sorted(set(g.records)-set(f.records))
 a=np.zeros((f.ph,f.pw*len(missing)),dtype=np.uint8);cells=[]
 for i,ch in enumerate(missing):
  x,w,z,gid=g.records[ch];raw=g.cell(gid);a[:,i*f.pw:(i+1)*f.pw]=np.frombuffer(raw,dtype=np.uint8).reshape(f.ph,f.pw)
  donor=lib.get((f.pw,f.ph,ch));assert not donor or (donor['native_record'][:3]==[x,w,z] and donor['source_cell_sha256']==sha(raw));base=f.cell(gid)if gid//f.cols<f.rows else bytes(f.pw*f.ph)
  assert not any(base)
  cells.append({'character':ch,'codepoint':ord(ch),'gid':gid,'metrics':[x,w,z],'strip_x':i*f.pw,'source_empty_cell_sha256':sha(base),'baseline_cell_sha256':sha(raw),'donor':donor})
 filename=name.strip('/').replace('.','_').replace(';','_')+'.png';save_p(ROOT/filename,a,bytes(f.texhdr[-32:]))
 p.update({'bank':name,'png':filename,'cells':cells,'baseline_sha256':sha(new),'target_height':g.H});return p
def font_lookup(f,missing):
 p=next(x for x in load()['fonts']if x['source_raw_sha256']==sha(f.raw));assert all(p[k]==v for k,v in font_meta(f).items())
 assert [x['character']for x in p['cells']]==missing
 a=read_p(ROOT/p['png'],(f.pw*len(missing),f.ph),bytes(f.texhdr[-32:]));assert int(a.max())<=15
 result={}
 for i,c in enumerate(p['cells']):
  assert c['strip_x']==i*f.pw and c['codepoint']==ord(c['character'])
  v=a[:,i*f.pw:(i+1)*f.pw].tobytes();assert c['character']==' 'or any(v)
  gid=c['gid'];base=f.cell(gid)if gid//f.cols<f.rows else bytes(f.pw*f.ph);assert sha(base)==c['source_empty_cell_sha256']and not any(base)
  result[c['character']]=(tuple(c['metrics']),v,gid)
 return result
def strap_export(src):
 rows=S.rows(y.ROOT);cells=[]
 for i,r in enumerate(rows):
  im=S._render_reference(r);name=f'strap_{i}.png';im.save(ROOT/name);cells.append({'row':r,'png':name,'mask_sha256':sha(im.tobytes())})
 return {'source_sha256':sha(src),'cells':cells}
def strap_mask(r):
 p=next(x for x in load()['strap']['cells']if x['row']==r);im=Image.open(ROOT/p['png']);assert im.mode=='L'and im.size==(r['x1']-r['x0'],r['y1']-r['y0'])and im.getbbox();return im
def ui_coords(raw,r):
 x0,y0,x1,y1=(int(r[k])for k in ('X0','Y0','X1','Y1'));t=int(r['TEX']);style=r['STYLE']
 if style.startswith('r_'):
  p,e,w,h=U.rgba_info(raw,t);codec='RGBA8';pts=[U.rgba_address(p,w,x,j)for j in range(y0,y1)for x in range(x0,x1)];pal=b''
 elif style.startswith('w_'):
  p,e,w,h=U.rgb5a3_info(raw,t);codec='RGB5A3';pts=[(i,i+1)for j in range(y0,y1)for x in range(x0,x1)for i in [U.rgb5a3_address(p,w,x,j)]];pal=b''
 else:
  p,e,w,h,_=U.info(raw,t);codec='CI8';pts=[(U.address(p,w,x,j),)for j in range(y0,y1)for x in range(x0,x1)];pal=raw[p+16:p+528]
 assert sha(raw[p:e])==r['SHA256']and 0<=x0<x1<=w and 0<=y0<y1<=h
 return codec,pts,pal,(x1-x0,y1-y0),(p,e,w,h)
def roi_bytes(raw,pts):return bytes(raw[i]for q in pts for i in q)
def ui_export(r,src,dst,i):
 codec,pts,pal,size,meta=ui_coords(src,r);a=roi_bytes(src,pts);b=roi_bytes(dst,pts);assert a!=b
 name=f'ui_{i:03d}.png'
 if codec=='CI8':save_p(ROOT/name,np.frombuffer(b,dtype=np.uint8).reshape(size[1],size[0]),pal)
 elif codec=='RGB5A3':Image.fromarray(np.frombuffer(b,dtype='>u2').astype(np.uint16).reshape(size[1],size[0])).save(ROOT/name)
 else:
  im=Image.new('RGBA',size);im.putdata([(b[i+1],b[i+2],b[i+3],b[i])for i in range(0,len(b),4)]);im.save(ROOT/name)
 return {'row':r,'codec':codec,'source_roi_sha256':sha(a),'baseline_roi_sha256':sha(b),'palette_hex':pal.hex(),'native_texture':list(meta),'png':name}
def ui_apply(raw,rr):
 out=bytearray(raw);used=set();count=0;plan=load()['ui']
 for r in rr:
  c=next(x for x in plan if x['row']==r);codec,pts,pal,size,meta=ui_coords(raw,r);assert c['codec']==codec and c['palette_hex']==pal.hex()and c['native_texture']==list(meta)and c['source_roi_sha256']==sha(roi_bytes(raw,pts))
  assert not any(i in used for q in pts for i in q);used.update(i for q in pts for i in q)
  if codec=='CI8':
   b=read_p(ROOT/c['png'],size,pal).tobytes();allowed=set(raw[meta[0]+528:meta[1]]);assert set(b)<=allowed
   if r['STYLE'].startswith(('m_','menu_')):
    alpha=palette(pal)[1];source=roi_bytes(raw,pts);assert all(x in source or alpha[x]==0 for x in b)
  elif codec=='RGB5A3':
   im=Image.open(ROOT/c['png']);assert im.mode in ('I','I;16','I;16L','I;16B')and im.size==size;arr=np.asarray(im);assert np.all((arr>=0)&(arr<=65535));b=arr.astype('>u2').tobytes();old=roi_bytes(raw,pts);assert set(s.iter_unpack('>H',b))<=set(s.iter_unpack('>H',old))
  else:
   im=Image.open(ROOT/c['png']);assert im.mode=='RGBA'and im.size==size;b=bytes(x for rr,gg,bb,aa in im.getdata()for x in (aa,rr,gg,bb))
  n=len(pts[0])
  for k,q in enumerate(pts):
   v=b[k*n:(k+1)*n];count+=any(raw[i]!=x for i,x in zip(q,v))
   for i,x in zip(q,v):out[i]=x
 return bytes(out),count
def home_export(old,new):
 a,b=old[32:],new[32:];oa=H.u8_entries(a);ob=H.u8_entries(b);labels=[]
 for r in H.home_rows(y.ROOT):pass
 for r in list(csv.DictReader((y.ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline=''))):
  if r['EN']==r['TR']:continue
  _,o,n=oa[r['member']];_,p,z=ob[r['member']];src=a[o:o+n];dst=b[p:p+z];im,off=H.tpl_mask(dst);box=im.getbbox();name='home_'+str(len(labels))+'.png';im.crop(box).save(ROOT/name)
  labels.append({'member':r['member'],'TR':r['TR'],'source_sha256':sha(src),'target_bbox':list(box),'size':list(im.size),'header_hex':src[:off].hex(),'png':name,'baseline_sha256':sha(dst)})
 fn=next(k for k in oa if k.endswith('.brfnt'));_,o,n=oa[fn];_,p,z=ob[fn];src=a[o:o+n];dst=b[p:p+z];om,omt,oinf,og=HD.parse_rfnt(src);nm,nmt,ninf,ng=HD.parse_rfnt(dst);cw,ch=oinf[:2];missing=sorted(set(nm)-set(om));im=Image.new('L',(cw*len(missing),ch));cells=[]
 for i,cp in enumerate(missing):
  gid=nm[cp];mask=ng(gid);im.paste(Image.frombytes('L',(cw,ch),bytes(v*17 for v in mask)),(i*cw,0));cells.append({'codepoint':cp,'gid':gid,'metrics':list(nmt[gid]),'strip_x':i*cw,'baseline_roi_sha256':sha(mask)})
 im.save(ROOT/'home_font.png')
 return {'source_archive_sha256':sha(old),'source_font_sha256':sha(src),'source_metrics':len(omt),'font_geometry':list(oinf),'target_geometry':list(ninf),'glyphs':cells,'font_png':'home_font.png','labels':labels}
def home_glyph(source,code,gid):
 p=load()['home'];assert sha(source)==p['source_font_sha256'];c=next(x for x in p['glyphs']if x['codepoint']==code);assert c['gid']==gid
 cw,ch=p['font_geometry'][:2];im=Image.open(ROOT/p['font_png']);assert im.mode=='L'and im.size==(cw*len(p['glyphs']),ch);mask=im.crop((c['strip_x'],0,c['strip_x']+cw,ch));assert all(v%17==0 for v in mask.tobytes());return tuple(c['metrics']),mask
def home_label(src,text,member=None):
 p=next(x for x in load()['home']['labels']if x['source_sha256']==sha(src)and x['TR']==text and (member is None or x['member']==member));old,off=H.tpl_mask(src);assert p['header_hex']==src[:off].hex()and p['size']==list(old.size)
 im=Image.new('L',old.size);mask=Image.open(ROOT/p['png']);box=p['target_bbox'];assert mask.mode=='L'and mask.size==(box[2]-box[0],box[3]-box[1]);assert all(v%17==0 for v in mask.tobytes());im.paste(mask,tuple(box[:2]));w,h=im.size;out=bytearray(src[:off])
 for y0 in range(0,h,8):
  for x0 in range(0,w,8):
   for j in range(y0,y0+8):
    for i in range(x0,x0+8,2):out.append((im.getpixel((i,j))//17<<4)|(im.getpixel((i+1,j))//17))
 return bytes(out)
def export():
 from dogrula import Overlay
 ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists();root=y.ROOT/'yama/riivolution';ps=[(int(e.get('offset'),0),(root/e.get('external')).read_bytes())for e in ET.parse(root/'RS9P8P.xml').findall('.//file')]
 plan={'version':1,'fonts':[],'ui':[]};uirows=U.rows(y.ROOT)
 with y.SOURCE.open('rb')as f:
  a=walk(f);ov=Overlay(f,ps);b={r[0]:r for r in walk(ov)};lib={}
  for r in a:
   if not y.wanted(r[0])or r[0]in y.NEW:continue
   x=F.Font(read(f,r))
   for c,(xx,w,z,gid)in x.records.items():lib.setdefault((x.pw,x.ph,c),{'bank':r[0],'source_raw_sha256':sha(x.raw),'native_record':[xx,w,z,gid],'source_cell_sha256':sha(x.cell(gid))})
  for r in a:
   name=r[0]
   if y.wanted(name):plan['fonts'].append(font_export(name,read(f,r),read(ov,b[name]),lib))
   elif name==S.NAME:plan['strap']=strap_export(read(f,r))
   elif name==H.ARC:plan['home']=home_export(read(f,r),read(ov,b[name]))
   elif any(x['PACK']==name for x in uirows):
    old,new=read(f,r),read(ov,b[name])
    for i,rr in enumerate(uirows):
     if rr['PACK']==name:plan['ui'].append(ui_export(rr,old,new,i))
 assert len(plan['fonts'])==24 and len(plan['ui'])==245
 PLAN.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def check():
 from dogrula import Overlay
 root=y.ROOT/'yama/riivolution';ps=[(int(e.get('offset'),0),(root/e.get('external')).read_bytes())for e in ET.parse(root/'RS9P8P.xml').findall('.//file')];groups=y.source_groups();tr=y.translation(groups);lib={}
 for n,f in groups.items():
  if n in y.NEW:continue
  for c,(x,w,z,gid)in f.records.items():lib.setdefault((f.pw,f.ph,c),((x,w,z),f.cell(gid)))
 with y.SOURCE.open('rb')as f:
  a=walk(f);ov=Overlay(f,ps);b={r[0]:r for r in walk(ov)};count=0
  for r in a:
   name=r[0];n=b[name];rr=[x for x in U.rows(y.ROOT)if x['PACK']==name]
   if y.wanted(name):old=read(f,r);new,_,_=F.Font(old).build(tr,lib)
   elif name==S.NAME:old=read(f,r);new,_=S.build(old,S.rows(y.ROOT))
   elif name==H.ARC:old=read(f,r);new=H.build_archive(old)
   elif rr:old=read(f,r);new,_=U.build(old,rr)
   else:continue
   assert new==read(ov,n),name;count+=1
 print('NATIVE WORK HATA 0',count,'native packages exact')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=p.parse_args()
 if a.export:export()
 else:check()
