"""Game-local editable native BadaBoom, HOME glyphs and text-only graphic ROIs."""
import csv,hashlib,json,struct
from pathlib import Path
from PIL import Image
import font_tr as f, warning as w, home as h, ben_home, loading_font
from loc_codec import GAME,ROOT,unpack,pack
ASSET=GAME/'varliklar/native_work';PLAN=ASSET/'plan.json';OUT=GAME/'yama/riivolution/S5TPAF'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path):return list(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
def pixels(rows):return bytes(x for row in rows for x in row)
def u8(b):
 off=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,off+8)[0];pool=off+n*12;d={}
 for i in range(1,n):
  t,p,l=struct.unpack_from('>III',b,off+12*i)
  if not t>>24:d[b[pool+(t&0xffffff):].split(b'\0')[0].decode()]=b[p:p+l]
 return d
def save_l(name,rows,scale=1):
 im=Image.new('L',(len(rows[0]),len(rows)));im.putdata([v*scale for row in rows for v in row]);im.save(ASSET/name)
def read_l(name,size,scale=1):
 im=Image.open(ASSET/name);assert im.mode=='L'and im.size==size
 vals=list(im.getdata());assert all(v%scale==0 for v in vals)
 return [[v//scale for v in vals[i:i+size[0]]]for i in range(0,len(vals),size[0])]
def gam_meta(d):
 plane=d[f.ALPHA:f.ALPHA+f.PLANE];return {'source_decoded_sha256':sha(d),'source_glyph_table_sha256':sha(d[f.GLYPH:f.GLYPH+f.COUNT*f.WIRE]),'source_color_sha256':sha(d[0x7991:0x7991+f.PLANE]),'source_alpha_sha256':sha(plane),'format':'GX CMPR alpha green, endpoints 07e0/0000; actual 0/85/170/255 values','source_aliases':{str(k):list(f.table(d)[k])for k in f.ALIASES}}
def gam_donors(codes,old,plane):
 chars={'Ğğ':'GÅ','İ':'IÏ','Şş':'SÇ'}[codes]
 return [{'record':list(old[ord(ch)]),'roi_sha256':sha(pixels(f.crop(plane,old[ord(ch)])))}for ch in chars]
def gam_export():
 src=(ROOT/f.FONT_REL).read_bytes();d=unpack(src);nd=unpack((OUT/f.FONT_REL).read_bytes());assert f._plan_reference(d)==nd
 old=f.table(d);new=f.table(nd);plane=d[f.ALPHA:f.ALPHA+f.PLANE];np=nd[f.ALPHA:f.ALPHA+f.PLANE];meta=gam_meta(d)
 cells=[]
 for codes in ('Ğğ','İ','Şş'):
  r=new[ord(codes[0])];assert all(new[ord(c)][1:]==r[1:]for c in codes);name=f'gam_{ord(codes[0]):04x}.png';im=f.crop(np,r);save_l(name,im)
  _,x,y,ww,hh,*_=r; active=[f.tile_offset(xx,yy)for yy in range(y,y+(hh+7)//8*8,4)for xx in range(x,x+(ww+7)//8*8,4)if plane[f.tile_offset(xx,yy):f.tile_offset(xx,yy)+8]!=np[f.tile_offset(xx,yy):f.tile_offset(xx,yy)+8]]
  cells.append({'codes':codes,'records':[list(new[ord(c)])for c in codes],'png':name,'donors':gam_donors(codes,old,plane),'source_roi_sha256':sha(pixels(f.crop(plane,r))),'baseline_roi_sha256':sha(pixels(im)),'baseline_active_blocks':active})
 meta.update({'source_compressed_sha256':sha(src),'loading_source_sha256':sha((ROOT/loading_font.REL).read_bytes()),'loading_delta':loading_font.DELTA,'cells':cells,'alias_record':list(new[ord('ı')]),'baseline_decoded_sha256':sha(nd)})
 return meta
def gam_apply(d):
 p=load()['gam'];assert all(p[k]==v for k,v in gam_meta(d).items());old=f.table(d);plane=d[f.ALPHA:f.ALPHA+f.PLANE];changed=bytearray(plane);new={k:v for k,v in old.items()if k not in f.ALIASES};used=set()
 for c in p['cells']:
  r=tuple(c['records'][0]);cp,x,y,ww,hh,*_=r;codes=c['codes'];assert c['donors']==gam_donors(codes,old,plane)
  assert sha(pixels(f.crop(plane,r)))==c['source_roi_sha256'] and x%8==y%8==0
  rows=read_l(c['png'],(ww,hh));assert all(v in (0,85,170,255)for row in rows for v in row)and any(map(any,rows))
  assert all(y>=r[2]+r[4]or x>=r[1]+r[3]or y+hh<=r[2]or x+ww<=r[1]for r in old.values())
  for yy in range(y,y+(hh+7)//8*8,4):
   for xx in range(x,x+(ww+7)//8*8,4):
    k=f.tile_offset(xx,yy);assert k not in used;used.add(k)
    assert not any(f.pixel(plane,xx+i,yy+j)for j in range(4)for i in range(4))
    vals=[rows[yy-y+j][xx-x+i]if yy-y+j<hh and xx-x+i<ww else 0 for j in range(4)for i in range(4)]
    if any(vals) or k in c["baseline_active_blocks"]:changed[k:k+8]=f.encode_block(vals)
  for ch,rr in zip(codes,c['records']):
   assert rr[0]==ord(ch)and tuple(rr[1:])==r[1:];new[rr[0]]=tuple(rr)
 alias=tuple(p['alias_record']);assert alias==(ord('ı'),*old[ord('I')][1:]);new[alias[0]]=alias
 assert set(new)==(set(old)-set(f.ALIASES))|f.ADDED
 out=bytearray(d);out[f.ALPHA:f.ALPHA+f.PLANE]=changed;out[f.GLYPH:f.GLYPH+f.COUNT*f.WIRE]=b''.join(struct.pack('>3H7B',*r)for _,r in sorted(new.items()))
 assert f.table(out)==new
 return bytes(out)
def warn_roi(raw,rect):
 ww,hh,o=w.info(raw);x0,y0,x1,y1=rect
 return b''.join(raw[w.pos(ww,o,x,y):w.pos(ww,o,x,y)+2]for y in range(y0,y1)for x in range(x0,x1))
def warning_export():
 result=[];groups={}
 for r in read(GAME/'ceviri/warning.csv'):groups.setdefault(r['file'],[]).append(r)
 for name,rows in groups.items():
  rel=w.PREFIX+name;src=(w.SOURCE/rel).read_bytes();new=(OUT/rel).read_bytes();assert w._patch_reference(src,rows)==new
  for r in rows:
   rect=tuple(int(r[k])for k in ('x0','y0','x1','y1'));x0,y0,x1,y1=rect;old=warn_roi(src,rect);dst=warn_roi(new,rect);im=Image.new('RGBA',(x1-x0,y1-y0));vals=[]
   for i in range(0,len(old),2):
    v=int.from_bytes(dst[i:i+2],'big')
    if old[i:i+2]==dst[i:i+2]:vals.append((0,0,0,0))
    else:vals.append(w.color(v));assert v&0x8000
   im.putdata(vals);filename=name.removesuffix('.tpl')+'_'+r['style']+'.png';im.save(ASSET/filename)
   result.append({'file':name,'style':r['style'],'rect':list(rect),'source_sha256':sha(src),'source_roi_sha256':sha(old),'baseline_roi_sha256':sha(dst),'png':filename,'TR':r['TR']})
 return result
def warning_apply(raw,rows):
 ww,hh,o=w.info(raw);result=bytearray(raw)
 for r in rows:
  p=next(x for x in load()['warning']if x['file']==r['file']and x['style']==r['style']);rect=tuple(int(r[k])for k in ('x0','y0','x1','y1'));assert tuple(p['rect'])==rect and p['TR']==r['TR'] and p['source_sha256']==sha(raw) and p['source_roi_sha256']==sha(warn_roi(raw,rect))
  x0,y0,x1,y1=rect;im=Image.open(ASSET/p['png']);assert im.mode=='RGBA'and im.size==(x1-x0,y1-y0)
  for y in range(y0,y1):
   for x in range(x0,x1):
    rr,gg,bb,a=im.getpixel((x-x0,y-y0));assert a in (0,255)
    if not a:continue
    k=w.pos(ww,o,x,y);old=w.color(int.from_bytes(raw[k:k+2],'big'));assert not(r['style']=='cyan'and old[0]>old[2])
    struct.pack_into('>H',result,k,w.word((rr,gg,bb)))
 return bytes(result)
def home_export():
 src=ben_home.source('homeBtn_ENG.arc');dst=(OUT/'files/HomeButton/homeBtn_ENG.arc').read_bytes();a,b=u8(src),u8(dst)
 rr=read(GAME/'ceviri/home_grafik.csv');labels=[]
 for r in rr:
  n=r['dosya'];assert h.render(a[n],r['TR'])==b[n]
  im=h.decode(b[n]);box=im.getbbox();name=n+'.png';im.crop(box).save(ASSET/name)
  labels.append({'member':n,'source_sha256':sha(a[n]),'header_hex':a[n][:64].hex(),'source_bbox':list(h.decode(a[n]).getbbox()),'target_bbox':list(box),'size':list(im.size),'TR':r['TR'],'png':name,'baseline_sha256':sha(b[n])})
 n=next(k for k,v in a.items()if v[:4]==b'RFNT');srcfont=a[n];dstfont=b[n];old=h.cmap_correct(srcfont)[0];new=h.cmap_correct(dstfont)[0];fa=h.gfx.Font(srcfont);fa.cmap=old;fb=h.gfx.Font(dstfont);fb.cmap=new;cells=[]
 for cp in sorted(set(new)-set(old)):
  ch=chr(cp);base={'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch];gid=old[ord(base)];g=new[cp];raw=fb.matris(g);name=f'home_glyph_{cp:04x}.png';save_l(name,raw,17)
  cells.append({'codepoint':cp,'gid':g,'donor_gid':gid,'metrics':list(fb.metrik(g)),'donor_roi_sha256':sha(pixels(fa.matris(gid))),'source_empty_roi_sha256':sha(pixels(fa.matris(g))),'png':name,'size':[len(raw[0]),len(raw)],'baseline_roi_sha256':sha(pixels(raw))})
 return {'source_archive_sha256':sha(src),'font_member':n,'source_font_sha256':sha(srcfont),'source_font_texture_sha256':sha(fa.tex),'baseline_font_sha256':sha(dstfont),'labels':labels,'cells':cells}
def home_render(tpl,tr,name):
 p=next(x for x in load()['home']['labels']if x['member']==name);assert p['TR']==tr and p['source_sha256']==sha(tpl) and p['header_hex']==tpl[:64].hex()
 im=h.decode(tpl);assert list(im.getbbox())==p['source_bbox']and list(im.size)==p['size'];out=Image.new('L',im.size);crop=Image.open(ASSET/p['png']);assert crop.mode=='L'and crop.size==(p['target_bbox'][2]-p['target_bbox'][0],p['target_bbox'][3]-p['target_bbox'][1])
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
def export():
 ASSET.mkdir(parents=True,exist_ok=True);assert not PLAN.exists()
 p={'version':1,'gam':gam_export(),'warning':warning_export(),'home':home_export()}
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def check():
 d=unpack((ROOT/f.FONT_REL).read_bytes());new=gam_apply(d);assert new==f._plan_reference(d)==unpack((OUT/f.FONT_REL).read_bytes())
 gp=pack((ROOT/f.FONT_REL).read_bytes(),new);assert gp==(OUT/f.FONT_REL).read_bytes()and loading_font.payload(gp)==(OUT/loading_font.REL).read_bytes()
 groups={}
 for r in read(GAME/'ceviri/warning.csv'):groups.setdefault(r['file'],[]).append(r)
 for name,rs in groups.items():
  rel=w.PREFIX+name;src=(w.SOURCE/rel).read_bytes();assert warning_apply(src,rs)==w._patch_reference(src,rs)==(OUT/rel).read_bytes()==(OUT/rel.replace('.tpl','EU.tpl')).read_bytes()
 raw=ben_home.source('homeBtn_ENG.arc');assert h.archive(raw)==(OUT/'files/HomeButton/homeBtn_ENG.arc').read_bytes()
 print('NATIVE WORK HATA 0: GAM/LS, 4 warning, HOME RFNT +14 labels byte exact')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();g=p.add_mutually_exclusive_group(required=True);g.add_argument('--export',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
 if a.export:export()
 else:check()
