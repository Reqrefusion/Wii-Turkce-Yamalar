"""Avatar RV9P78 actual editable RGB5A3 glyph masks and verified alias groups."""
import argparse,hashlib,io,json,zlib,struct
from pathlib import Path
import numpy as np
from PIL import Image
from avatar_codec import GAME,SOURCE,pak,data
import font_native as fn
from flying_font_dogrula import font_read
V=GAME/'varliklar/glifler'
ROOT=GAME/'yama/riivolution/RV9P78/files/Data'
def sha(b):return hashlib.sha256(b).hexdigest()
def words(a):return a.astype('>u2').tobytes()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def rgba_word(v):
 v=int(v)
 if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
 return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def rgba(a):
 return bytes(c for v in a.flat for c in rgba_word(v))
def encode_pixel(px,previous):
 if px==rgba_word(previous):return int(previous)
 r,g,b,a=px
 if a==255 and previous&0x8000:
  return 0x8000|(round(r*31/255)<<10)|(round(g*31/255)<<5)|round(b*31/255)
 return (round(a*7/255)<<12)|(round(r*15/255)<<8)|(round(g*15/255)<<4)|round(b*15/255)
def members():
 for p in sorted((SOURCE/'Data').glob('*_en_*.pak')):
  d=p.read_bytes();h=(ROOT/(p.stem+'_index.bin')).read_bytes();ap=(ROOT/(p.stem+'_append.bin')).read_bytes();patched=h+d[len(h):]+ap
  pd={r[0]:r for r in pak(patched)}
  for r in pak(d):
   if r[0] not in fn.FONT_NAMES:continue
   dest=pd[r[0]];old=data(d,r);new=data(patched,dest);assert dest[0]==r[0]
   yield dict(pak=p.stem,member=r[0],source_pak_sha256=sha(d),source_member_index=r[1],source_member_offset=r[2],target_member_offset=dest[2],source_codec=r[5].decode('ascii')),old,new,patched[dest[2]:dest[2]+dest[4]]
def spec(src,dst):
 p=fn.parse(src);q=fn.parse(dst);assert fn.validate_font(src,dst)==12
 aa,ar,ag,ad,ap=font_read(src);bb,br,bg,bd,bp=font_read(dst)
 assert all(bb[k]==v for k,v in aa.items()) and set(bb)-set(aa)==set(map(ord,fn.MISSING))
 assert all(bp[k]==v for k,v in ap.items() if k!=(ar[1][0],0))
 a=fn.atlas_pages(src,p);t=fn.decode(q['atlas'],q['w'],q['h'])
 item=[];imgs=[]
 for c,base in zip(fn.MISSING,'GgIiSs'):
  v=q['glyph'][ord(c)][1];x,y,w,h=map(int,v[5:9]);yy=q['h']-y-h
  orig=fn.crop(a,p['glyph'][ord(base)][1]);cell=t[yy:yy+h,x:x+w];assert cell.shape==(h,w) and fn.alpha(cell).max()>0
  item.append(dict(character=c,source_base=base,source_base_metric_hex=aa[ord(base)].hex(),source_base_native_sha256=sha(words(orig)),target_native_metric_hex=bb[ord(c)].hex(),atlas_xywh=[x,yy,w,h],target_page=1,target_native_mask_sha256=sha(words(cell)),working_rgba_sha256=sha(rgba(cell))))
  imgs.append(Image.frombytes('RGBA',(w,h),rgba(cell)))
  # Preserve borrowed native mark identity independently of the editable target.
  refs=['i','o'] if c in 'İı' else ['C','Ç'] if c=='Ş' else ['c','ç'] if c=='ş' else []
  item[-1]['source_auxiliary']=[dict(character=r,metric_hex=aa[ord(r)].hex(),native_sha256=sha(words(fn.crop(a,p['glyph'][ord(r)][1])))) for r in refs]
 W=sum(z.width for z in imgs)+len(imgs)-1;H=max(z.height for z in imgs);im=Image.new('RGBA',(W,H),(255,255,255,0));x=0
 for z,m in zip(imgs,item):
  im.paste(z,(x,0));m['sheet_xywh']=[x,0,z.width,z.height];x+=z.width+1
 return dict(source_font_sha256=sha(src),baseline_font_sha256=sha(dst),source_font_bytes=len(src),source_old_glyph_count=p['n'],target_glyph_count=q['n'],source_atlas=[p['w'],p['h']],target_atlas=[q['w'],q['h']],source_page_sha256=sha(p['atlas']),source_glyph_table_sha256=sha(src[p['i']:p['e']]),sheet_size=list(im.size),glyphs=item),im
def export():
 groups={};out={}
 for i,src,dst,packed in members():
  h=sha(src)
  if h not in groups:
   baseline=fn.font_patch(src,use_assets=False);assert baseline==dst
   m,im=spec(src,dst);name=f'{h[:12]}_calisma.png';m['png']=name;m['identities']=[];out[name]=png(im);groups[h]=m
  else:assert sha(dst)==groups[h]['baseline_font_sha256']
  groups[h]['identities'].append(i)
 assert len(groups)==8 and sum(len(m['identities']) for m in groups.values())==92
 out['glif_manifest.json']=(json.dumps(dict(physical_fonts=92,physical_added_glyphs=552,physical_covered_turkish_glyphs=1104,unique_editable_cells=48,groups=list(groups.values())),ensure_ascii=False,indent=2)+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/n).exists() or (V/n).read_bytes()==b for n,b in out.items()),'Existing glyph inputs differ; preserve edited PNGs'
 for n,b in out.items():(V/n).write_bytes(b)
 print('GLIF EXPORT HATA 0: 48 unique, 552 physical new glyphs, 92 fonts')
def read_groups():
 m=json.loads((V/'glif_manifest.json').read_text(encoding='utf8'));assert m['physical_fonts']==92 and m['unique_editable_cells']==48
 groups={g['source_font_sha256']:g for g in m['groups']}
 assert len(groups)==8 and sum(len(g['identities']) for g in groups.values())==92
 return groups
def verify_identity(groups,pakname,pak_sha,record,src):
 m=groups[sha(src)]
 ident=[x for x in m['identities'] if (x['pak'],x['member'])==(pakname,record[0])]
 assert len(ident)==1
 z=ident[0];assert z['source_pak_sha256']==pak_sha and z['source_member_index']==record[1] and z['source_member_offset']==record[2] and z['source_codec']==record[5].decode('ascii')
 return m

def apply_mask(src,baseline):
 m=read_groups()[sha(src)];assert sha(baseline)==m['baseline_font_sha256']
 spec0,_=spec(src,baseline);assert all(m[k]==v for k,v in json.loads(json.dumps(spec0)).items())
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:assert f.mode=='RGBA' and list(f.size)==m['sheet_size'];im=f.copy()
 old=fn.parse(src);q=fn.parse(baseline);atlas=fn.decode(q['atlas'],q['w'],q['h']);original=atlas.copy();allowed=np.zeros(atlas.shape,bool);cells=set()
 for c in m['glyphs']:
  sx,sy,w,h=c['sheet_xywh'];x,y,aw,ah=c['atlas_xywh'];assert (w,h)==(aw,ah)
  assert not allowed[y:y+h,x:x+w].any();allowed[y:y+h,x:x+w]=True
  raw=list(im.crop((sx,sy,sx+w,sy+h)).getdata())
  assert sha(words(original[y:y+h,x:x+w]))==c['target_native_mask_sha256']
  for j in range(h):
   for i in range(w):
    assert (sx+i,sy+j) not in cells;cells.add((sx+i,sy+j));atlas[y+j,x+i]=encode_pixel(raw[j*w+i],original[y+j,x+i])
  assert fn.alpha(atlas[y:y+h,x:x+w]).max()>0
 assert all(im.getpixel((x,y))==(255,255,255,0) for y in range(im.height) for x in range(im.width) if (x,y) not in cells),'edited outside editable glyph ROI'
 assert np.array_equal(atlas[~allowed],original[~allowed])
 out=baseline[:q['start']]+fn.encode(atlas)+baseline[q['start']+len(q['atlas']):]
 assert fn.validate_font(src,out)==12
 aa,ar,ag,ad,ap=font_read(src);bb,br,bg,bd,bp=font_read(out);cc,cr,cg,cd,cp=font_read(baseline)
 assert bb==cc and br==cr and bg==cg and bd==cd and all(bp[k]==v for k,v in cp.items() if k!=(br[1][0],0))
 return out
def check():
 groups=read_groups();cache={};seen=set();count=0
 for identity,src,dst,packed in members():
  h=sha(src);m=groups[h];assert identity in m['identities'];key=(identity['pak'],identity['member']);assert key not in seen;seen.add(key)
  if h not in cache:cache[h]=fn.font_patch(src)
  out=cache[h];assert out==dst and (zlib.compress(out,9) if identity['source_codec']=='zlib' else out)==packed
  count+=1
 assert count==92 and len(cache)==8
 print('GLIF GIRDI HATA 0: 92 physical fonts, 48 unique/552 new glyph masks, 1104 Turkish coverage; exact PAK member bytes')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
