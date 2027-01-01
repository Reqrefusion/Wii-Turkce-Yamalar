"""Editable native Pure3D indexed font and text-only legal/strap masks."""
import csv,hashlib,json,struct,io
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
from rcf_codec import *
import font_native as f,legal_native as l,strap_native as s,home as h,home_source
ROOT=G/'varliklar/native_work';PLAN=ROOT/'plan.json';OUT=G/'yama/riivolution/RQJE7D/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def readcsv(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def trans_meta(t):return t if isinstance(t,int) else t.hex()
def imgmeta(im):
 return {'size':list(im.size),'mode':im.mode,'palette_hex':bytes(im.getpalette() or []).hex(),'transparency':trans_meta(im.info.get('transparency',b''))}
def chunk_sources():
 result={};patched={};index=(OUT/'rcf_index.bin').read_bytes();append=(OUT/'rcf_append.bin').read_bytes()
 with SRC.open('rb')as fh,mmap.mmap(fh.fileno(),0,access=mmap.ACCESS_READ)as b:
  base=(len(b)+2047)//2048*2048
  for name,o,z,k,t in entries(b):
   if name.replace('\\','/') not in ('package/b4c85fe7.p3d','package/7efdcd91.p3d'):continue
   old=b[o:o+z];no,nz=struct.unpack_from('>II',index,t+4);assert no>=base;new=append[no-base:no-base+nz];assert len(new)==nz
   for ident,data,target in [(0,old,result),(1,new,patched)]:
    fonts=[];images={}
    for cid,p,ss,tt in walk(data,0,len(data)):
     if cid==0x22000:fonts.append(data[p:p+tt])
     elif cid==0x19005:
      nm=s.name_of(data,p,ss)
      if nm in s.TEXTS or nm in l.TEXTURES:images[nm]=data[p:p+tt]
    for i,x in enumerate(fonts):target['font'+str(i)]=x
    target.update(images)
 assert len(result)==len(patched)==6 and result.keys()==patched.keys()
 return result,patched
def font_meta(src):
 ch,at,(gp,gs,rr)=f.glyphs(src);large=at[1][-1].height==256;page=3 if large else 1
 ims=[]
 for entry in at:
  texture,ts,tt,dp,ds,im=entry;im.load()
  ims.append({**imgmeta(im),'source_png_sha256':sha(src[dp+16:dp+ds]),'source_indices_sha256':sha(im.tobytes())})
 return {'source_sha256':sha(src),'source_metrics_sha256':sha(src[gp:gp+gs]),'pages':ims,'target_page':page,'new_height':at[page][-1].height if large else 256,'font_style':'Titans_Large'if large else 'Titans_Small'}
def donor(cp,rr,at):
 by={x[-1]:x for x in rr};ch=chr(cp);base=dict(zip(f.NEW,'GISgis'))[ch];extra={'İ':'i','Ş':'ÇC','ş':'çc'}.get(ch,'')
 return [{'native_record_hex':struct.pack('<I8fI',*by[ord(c)]).hex(),'source_alpha_sha256':sha(at[by[ord(c)][0]][-1].convert('RGBA').getchannel('A').crop(f.rect(by[ord(c)],at[by[ord(c)][0]][-1])).tobytes())}for c in base+extra]
def font_export(src,new):
 meta=font_meta(src);_,at,(_,_,rr)=f.glyphs(src);_,nat,(_,_,nr)=f.glyphs(new);by={r[-1]:r for r in nr};page=meta['target_page'];im=nat[page][-1];orig=at[page][-1];cells=[];rois=[]
 for ch in f.NEW:
  r=by[ord(ch)];box=f.rect(r,im);rois.append((r,box,im.crop(box)))
 strip=Image.new('P',(sum(x[2].width for x in rois),max(x[2].height for x in rois)),0);strip.putpalette(orig.getpalette());strip.info['transparency']=orig.info['transparency'];sx=0
 for r,box,crop in rois:
  strip.paste(crop,(sx,0));cells.append({'codepoint':r[-1],'metric_record_hex':struct.pack('<I8fI',*r).hex(),'rect':list(box),'strip_x':sx,'donors':donor(r[-1],rr,at),'source_roi_sha256':sha(orig.crop(box).tobytes()),'baseline_roi_sha256':sha(crop.tobytes())});sx+=crop.width
 name=meta['font_style']+'.png';strip.save(ROOT/name,transparency=orig.info['transparency'])
 meta.update({'png':name,'cells':cells,'baseline_sha256':sha(new)})
 return meta
def pixels(rows):return bytes(x for row in rows for x in row)
def u8(b):
 off=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,off+8)[0];pool=off+n*12;d={}
 for i in range(1,n):
  t,p,l=struct.unpack_from('>III',b,off+12*i)
  if not t>>24:d[b[pool+(t&0xffffff):].split(b'\0')[0].decode()]=b[p:p+l]
 return d
def save_l(name,rows,scale=1):
 im=Image.new('L',(len(rows[0]),len(rows)));im.putdata([v*scale for row in rows for v in row]);im.save(ROOT/name)
def read_l(name,size,scale=1):
 im=Image.open(ROOT/name);assert im.mode=='L'and im.size==size
 vals=list(im.getdata());assert all(v%scale==0 for v in vals)
 return [[v//scale for v in vals[i:i+size[0]]]for i in range(0,len(vals),size[0])]
def home_export():
 src=home_source.source('homeBtn_ENG.arc',allow_extract=False);dst=(OUT/'homebutton/homeBtn_ENG.arc').read_bytes();a,b=u8(src),u8(dst)
 rr=readcsv(G/'ceviri/home_grafik.csv');labels=[]
 for r in rr:
  n=r['dosya'];assert h.render(a[n],r['TR'])==b[n]
  im=h.decode(b[n]);box=im.getbbox();name=n+'.png';im.crop(box).save(ROOT/name)
  labels.append({'member':n,'source_sha256':sha(a[n]),'header_hex':a[n][:64].hex(),'source_bbox':list(h.decode(a[n]).getbbox()),'target_bbox':list(box),'size':list(im.size),'TR':r['TR'],'png':name,'baseline_sha256':sha(b[n])})
 n=next(k for k,v in a.items()if v[:4]==b'RFNT');srcfont=a[n];dstfont=b[n];old=h.cmap_correct(srcfont)[0];new=h.cmap_correct(dstfont)[0];fa=h.gfx.Font(srcfont);fa.cmap=old;fb=h.gfx.Font(dstfont);fb.cmap=new;cells=[]
 for cp in sorted(set(new)-set(old)):
  ch=chr(cp);base={'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch];gid=old[ord(base)];g=new[cp];raw=fb.matris(g);name=f'home_glyph_{cp:04x}.png';save_l(name,raw,17)
  cells.append({'codepoint':cp,'gid':g,'donor_gid':gid,'metrics':list(fb.metrik(g)),'donor_roi_sha256':sha(pixels(fa.matris(gid))),'source_empty_roi_sha256':sha(pixels(fa.matris(g))),'png':name,'size':[len(raw[0]),len(raw)],'baseline_roi_sha256':sha(pixels(raw))})
 return {'source_archive_sha256':sha(src),'font_member':n,'source_font_sha256':sha(srcfont),'source_font_texture_sha256':sha(fa.tex),'baseline_font_sha256':sha(dstfont),'labels':labels,'cells':cells}
def home_render(tpl,tr,name):
 p=next(x for x in load()['home']['labels']if x['member']==name);assert p['TR']==tr and p['source_sha256']==sha(tpl) and p['header_hex']==tpl[:64].hex()
 im=h.decode(tpl);assert list(im.getbbox())==p['source_bbox']and list(im.size)==p['size'];out=Image.new('L',im.size);crop=Image.open(ROOT/p['png']);assert crop.mode=='L'and crop.size==(p['target_bbox'][2]-p['target_bbox'][0],p['target_bbox'][3]-p['target_bbox'][1])
 assert all(v%17==0 for v in crop.getdata());out.paste(crop,tuple(p['target_bbox'][:2]))
 ww,hh=out.size;off=struct.unpack_from('>I',tpl,28)[0];px=out.load();coded=bytearray(tpl[:off])
 for yy in range(0,hh,8):
  for xx in range(0,ww,8):
   for v in range(8):
    for u in range(0,8,2):coded.append((px[xx+u,yy+v]//17<<4)|(px[xx+u+1,yy+v]//17))
 assert len(coded)==len(tpl)
 return bytes(coded)
def home_glif(data,ff,ch,gid,ng):
 p=load()['home'];assert sha(data)==p['source_font_sha256'] and sha(ff.tex)==p['source_font_texture_sha256'] if ng==108 else sha(data)==p['source_font_sha256']
 c=next(x for x in p['cells']if x['codepoint']==ord(ch));assert c['gid']==ng and c['donor_gid']==gid and list(ff.metrik(gid))==c['metrics'] and sha(pixels(ff.matris(gid)))==c['donor_roi_sha256']and sha(pixels(ff.matris(ng)))==c['source_empty_roi_sha256']
 return read_l(c['png'],tuple(c['size']),17)
def load():return json.loads(PLAN.read_text(encoding='utf-8'))
def font_fill(src,dest,page,newh,records):
 p=next(x for x in load()['fonts']if x['source_sha256']==sha(src));assert all(p[k]==v for k,v in font_meta(src).items())and page==p['target_page'] and newh==p['new_height']
 _,at,(_,_,rr)=f.glyphs(src);orig=at[page][-1];im=Image.open(ROOT/p['png']);im.load();assert im.mode=='P'and im.getpalette()==orig.getpalette()and im.info.get('transparency')==orig.info.get('transparency')
 assert im.size==(sum(c['rect'][2]-c['rect'][0]for c in p['cells']),max(c['rect'][3]-c['rect'][1]for c in p['cells']))
 added=[];sx=0;used=set()
 for cp,c in zip(map(ord,f.NEW),p['cells']):
  r=struct.unpack('<I8fI',bytes.fromhex(c['metric_record_hex']));box=tuple(c['rect']);x,y,X,Y=box;assert r[0]==page and r[-1]==cp and f.rect(r,dest)==box and c['strip_x']==sx and c['donors']==donor(cp,rr,at)
  assert sha(orig.crop(box).tobytes())==c['source_roi_sha256']and not dest.convert('RGBA').getchannel('A').crop(box).getbbox()
  region={(i,j)for i in range(x,X)for j in range(y,Y)};assert not region&used;used|=region
  cell=im.crop((sx,0,sx+X-x,Y-y));assert cell.convert('RGBA').getchannel('A').getbbox()
  assert all(v==0 for v in im.crop((sx,Y-y,sx+X-x,im.height)).getdata());dest.paste(cell,(x,y));sx+=X-x;added.append(r)
 return added
def legal_paint(canvas,rr):
 draw=ImageDraw.Draw(canvas)
 for r in rr:
  L,Y,R,B=map(int,[r['x0'],r['y0'],r['x1'],r['y1']]);draw.rectangle((L,Y,R-1,B-1),fill=(0,0,0,255));font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',17 if Y==140 else 18)
  left,top,right,bottom=font.getbbox(r['TR']);ww,hh=right-left,bottom-top;assert 0<ww<=R-L-4 and 0<hh<=B-Y-2
  draw.text(((L+R-ww)//2-left,(Y+B-hh)//2-top),r['TR'],font=font,fill=(255,255,255,255))
 return canvas
def legal_canvas(src):
 cid,p,t=struct.unpack_from('<III',src);assert cid==0x19005 and t==len(src)
 canvas=Image.new('RGBA',(448,256));x=0;meta=[]
 for ci,q,z,ll in chunks(src,p,t):
  raw=s.raw_codec(src,q,z,ll);im=Image.open(io.BytesIO(raw));im.load();meta.append({'sha256':sha(raw),'codec':'DDS'if raw[:4]==b'DDS 'else 'PNG',**imgmeta(im)})
  if raw[:4]==b'DDS ':canvas.paste(ImageOps.flip(im),(x,0));x+=im.width
 assert x==448
 return canvas,meta
def legal_export(name,src,patched):
 rr=l.rows()[name];canvas,meta=legal_canvas(src);new=legal_paint(canvas.copy(),rr);cells=[]
 for i,r in enumerate(rr):
  box=tuple(int(r[k])for k in ('x0','y0','x1','y1'));namepng=name.replace('.tga','')+f'_{i}.png';new.crop(box).save(ROOT/namepng)
  cells.append({'rect':list(box),'TR':r['TR'],'png':namepng,'source_roi_sha256':sha(canvas.crop(box).tobytes()),'render_roi_sha256':sha(new.crop(box).tobytes())})
 return {'name':name,'source_sha256':sha(src),'source_tiles':meta,'cells':cells,'baseline_sha256':sha(patched)}
def legal_apply(src,canvas,rr):
 p=next(x for x in load()['legal']if x['source_sha256']==sha(src));assert p['source_tiles']==legal_canvas(src)[1]
 for c,r in zip(p['cells'],rr):
  box=tuple(int(r[k])for k in ('x0','y0','x1','y1'));assert tuple(c['rect'])==box and c['TR']==r['TR']and sha(canvas.crop(box).tobytes())==c['source_roi_sha256']
  im=Image.open(ROOT/c['png']);assert im.mode=='RGBA'and im.size==(box[2]-box[0],box[3]-box[1]);canvas.paste(im,box)
 return canvas
def strap_export(name,src,patched):
 _,p,t=struct.unpack_from('<III',src);tiles,widths=s.layout(src,0,p,t);old=s.canvases(tiles,widths);new=s._paint_reference(name,old);cells=[]
 for i,box in enumerate(s.boxes(name)):
  file=name.replace('.bmp','')+f'_{i}.png';new[i].crop(box).save(ROOT/file)
  cells.append({'layer':i,'rect':list(box),'png':file,'source_roi_sha256':sha(old[i].crop(box).tobytes()),'render_roi_sha256':sha(new[i].crop(box).tobytes())})
 return {'name':name,'source_sha256':sha(src),'source_tiles':[{'sha256':sha(raw), 'layer':n,'x':x,**imgmeta(im)}for q,z,ll,raw,im,n,x in tiles],'cells':cells,'translation_rows_sha256':sha((G/'ceviri/strap.csv').read_bytes()),'baseline_sha256':sha(patched)}
def strap_apply(name,canvas,src):
 p=next(x for x in load()['strap']if x['name']==name);assert p['source_sha256']==sha(src) and p['translation_rows_sha256']==sha((G/'ceviri/strap.csv').read_bytes())
 _,head,total=struct.unpack_from('<III',src);tt,_=s.layout(src,0,head,total);assert p['source_tiles']==[{'sha256':sha(raw),'layer':n,'x':x,**imgmeta(im)}for q,z,ll,raw,im,n,x in tt]
 result=[im.copy()for im in canvas]
 for c,box in zip(p['cells'],s.boxes(name)):
  i=c['layer'];assert tuple(c['rect'])==box and sha(canvas[i].crop(box).tobytes())==c['source_roi_sha256']
  im=Image.open(ROOT/c['png']);assert im.mode=='RGBA'and im.size==(box[2]-box[0],box[3]-box[1]);result[i].paste(im,box)
 return result
def export():
 ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists();old,new=chunk_sources();p={'version':1,'fonts':[],'strap':[],'legal':[],'home':home_export()}
 for name,src in old.items():
  patched=new[name]
  if name.startswith('font'):assert f._font_reference(src)==patched;p['fonts'].append(font_export(src,patched))
  elif name in l.TEXTURES:p['legal'].append(legal_export(name,src,patched))
  else:p['strap'].append(strap_export(name,src,patched))
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def check():
 old,new=chunk_sources()
 for name,src in old.items():
  _,head,total=struct.unpack_from('<III',src)
  if name.startswith('font'):out=f.font_patch(src);assert out==f._font_reference(src)
  elif name in l.TEXTURES:out=l.patch(src,0,head,total)
  else:out=s.patch(src,0,head,total)
  assert out==new[name],name
 assert h.archive(home_source.source('homeBtn_ENG.arc',allow_extract=False))==(OUT/'homebutton/homeBtn_ENG.arc').read_bytes()
 print('NATIVE WORK HATA 0: 2 Pure3D fonts, 12 glyphs, 4 legal/strap chunks and HOME archive byte exact')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');args=p.parse_args()
 if args.export:export()
 else:check()
