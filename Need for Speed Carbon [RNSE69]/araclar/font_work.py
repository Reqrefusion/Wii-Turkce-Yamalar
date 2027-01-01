"""Editable native Carbon glyph strips; only new glyph ROI pixels are exported."""
import hashlib,json,struct
from pathlib import Path
from PIL import Image
import font,cikar,jdlz
ROOT=cikar.GAME/'varliklar/font_native'
PLAN=ROOT/'plan.json'
def sha(x):return hashlib.sha256(x).hexdigest()
def identity(a):
 return 'debug' if a.fmt=='RGBA8' else ('title' if a.w==512 else 'body')
def pixels(a,rect):
 x,y,w,h=rect
 return [[a.get(x+i,y+j) for i in range(w)] for j in range(h)]
def raw_roi(a,rect):
 x,y,w,h=rect;out=bytearray()
 for j in range(y,y+h):
  for i in range(x,x+w):
   p=a.pos(i,j);out+=a.raw[p:p+2]
   if a.fmt=='RGBA8':out+=a.raw[p+32:p+34]
 return bytes(out)
def donors(name,records,r):
 ch=chr(r[0]);old={chr(x[0]):x for x in records}
 if name=='title' and ch in 'çöüı': candidates=[old[ch.upper()]]
 elif ch in 'Ğğ':candidates=[old.get('G' if ch=='Ğ' else 'g') or old['G']]
 elif ch=='İ':candidates=[old['I']]
 elif ch=='ı':candidates=[old['i'],old['I']] if name=='debug' else [old['i']]
 elif ch in 'Şş':
  s='S' if ch=='Ş' or name=='title' else 's';c='Ç' if ch=='Ş' or name=='title' else 'ç';candidates=[old[s],old[c]]
 else:raise AssertionError(ch)
 return [list(x) for x in candidates]
def build_descriptor(f,a,nf,rects,added,newa):
 name=identity(a);o,k,records=font.font_records(f);record_data=[]
 h=max(r[3] for r in rects);w=sum(r[2] for r in rects);im=Image.new('RGBA',(w,h),(255,255,255,0));x=0;cells=[]
 for rect in rects:
  px,py,ww,hh=rect;assert all(v[0]==0 for row in pixels(a,rect)for v in row)
  for j,row in enumerate(pixels(newa,rect)):
   for i,(alpha,r,g,b) in enumerate(row):im.putpixel((x+i,j),(r,g,b,alpha))
  cells.append({'rect':list(rect),'strip_x':x,'source_roi_sha256':sha(raw_roi(a,rect)),'target_roi_sha256':sha(raw_roi(newa,rect))});x+=ww
 for rec in added:
  rect=tuple((rec[3],rec[4],rec[1],rec[2]));record_data.append({'record':list(rec),'roi':rects.index(rect) if rect in rects else None,'donors':donors(name,records,rec)})
 return {'name':name,'source_fnt_sha256':sha(f),'source_atlas_sha256':sha(a.raw),'source_record_sha256':sha(f[o:k]),'source_kerning_tail_sha256':sha(f[k:]),'format':a.fmt,'width':a.w,'height':a.h,'png':name+'.png','cells':cells,'new_records':record_data,'baseline_fnt_sha256':sha(nf),'baseline_atlas_sha256':sha(newa.raw)},im
def source_fonts(root):
 rows=cikar.directory(root);g=cikar.entry(root,rows,'LANGUAGES\\ENGLISH_GLOBAL.BIN');a=cikar.entry(root,rows,'GLOBAL\\GLOBALA.BUN');tex=cikar.entry(root,rows,'LANGUAGES\\LANGUAGETEXTURES.BIN') if sum(r[0]==cikar.hash_name('LANGUAGES\\LANGUAGETEXTURES.BIN') for r in rows)==1 else None
 if tex is None:
  import arsiv_yama
  p=[arsiv_yama.entry(root,r) for r in rows if r[0]==arsiv_yama.TEX];assert len(p)==4 and len(set(p))==1;tex=p[0]
 def fnt(b,name):return next(c[c.index(b'FNTG'):]for t,c in cikar.chunks(b)if t==0x30201 and name.encode()in c[:40])
 raw,_=font.unpack_blocks(tex,0x280,struct.unpack_from('<I',tex,0xf4)[0],0x555e4,jdlz.decode)
 return [(fnt(g,'title'),font.Atlas(a[0x680:0x40680],512,256,'RGB5A3')),(fnt(a,'body'),font.Atlas(a[0x43180:0x63180],256,256,'RGB5A3')),(fnt(g,'debug'),font.Atlas(raw[:0x40000],256,256,'RGBA8'))],raw
def export(root):
 src,mips=source_fonts(root);plans=[]
 ROOT.mkdir(parents=True,exist_ok=True);assert not PLAN.exists()
 for f,a in src:
  work=font.Atlas(bytes(a.raw),a.w,a.h,a.fmt);out,rects,added=font._synthesize_glyphs(f,work);desc,im=build_descriptor(f,a,out,rects,added,work)
  im.save(ROOT/desc['png']);plans.append(desc)
 PLAN.write_text(json.dumps({'format_version':1,'source_zdir_sha256':sha((root/'ZDIR.BIN').read_bytes()),'debug_mip_source_sha256':sha(mips[0x40000:]),'debug_mip_sizes':[128,64,32,16,8],'fonts':plans},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def plan_for(f,a):
 plan=json.loads(PLAN.read_text(encoding='utf-8'));assert plan['format_version']==1
 p=next(x for x in plan['fonts'] if x['name']==identity(a));assert (p['format'],p['width'],p['height'])==(a.fmt,a.w,a.h)
 o,k,old=font.font_records(f);assert (p['source_fnt_sha256'],p['source_atlas_sha256'],p['source_record_sha256'],p['source_kerning_tail_sha256'])==(sha(f),sha(a.raw),sha(f[o:k]),sha(f[k:]))
 im=Image.open(ROOT/p['png']);assert im.mode=='RGBA' and im.size==(sum(x['rect'][2]for x in p['cells']),max(x['rect'][3]for x in p['cells']))
 rects=[];targets=[];old_cells={(x,y) for r in old for x in range(r[3],r[3]+r[1])for y in range(r[4],r[4]+r[2])};used=set();sx=0
 for c in p['cells']:
  rect=tuple(c['rect']);x,y,w,h=rect;assert c['strip_x']==sx
  area={(i,j)for i in range(x,x+w)for j in range(y,y+h)}
  assert not area&(used|old_cells) and all(0<=i<a.w and 0<=j<a.h and not a.get(i,j)[0]for i,j in area)
  assert sha(raw_roi(a,rect))==c['source_roi_sha256'];used.update(area)
  rgba=[[im.getpixel((sx+i,j))for i in range(w)]for j in range(h)]
  targets.append([[(aa,r,g,b)for r,g,b,aa in row]for row in rgba]);rects.append(rect);sx+=w
  assert all(im.getpixel((i,j))==(255,255,255,0)for i in range(sx-w,sx)for j in range(h,im.height))
 added=[];oldcodes={r[0]for r in old}
 for d in p['new_records']:
  r=tuple(d['record']);assert r[0] not in oldcodes and r[0] not in {x[0]for x in added};assert d['donors']==donors(p['name'],old,r)
  rect=(r[3],r[4],r[1],r[2]);assert (rect==rects[d['roi']] if d['roi']is not None else any(rect==(x[3],x[4],x[1],x[2])for x in old+added))
  added.append(r)
 assert len(added)==(9 if p['name']=='title' else 6)
 return p,rects,targets,added
def apply(f,a):
 p,rects,targets,added=plan_for(f,a)
 for rect,b in zip(rects,targets):a.paste(rect[0],rect[1],b)
 o,k,old=font.font_records(f);allrecs=sorted(old+added,key=lambda r:r[0])
 out=bytearray(f[:o])+b''.join(struct.pack(font.REC,*r)for r in allrecs)+f[k:]
 struct.pack_into('>H',out,10,len(allrecs));struct.pack_into('>I',out,0x18,k+len(added)*16);struct.pack_into('>I',out,0x30,len(out)-32)
 return bytes(out),rects,added
def verify_saved(original,new,old_atlas,new_atlas):
 p,rects,targets,added=plan_for(original,old_atlas)
 _,_,origs=font.font_records(original);_,_,final=font.font_records(new)
 assert sorted(origs+added,key=lambda r:r[0])==final
 for rect,rows in zip(rects,targets):
  # Independent native pixel check with exact RGB5A3 quantization.
  for j,row in enumerate(rows):
   for i,v in enumerate(row):
    x,y=rect[0]+i,rect[1]+j;pos=new_atlas.pos(x,y)
    expected=font.rgb5(v).to_bytes(2,'big') if new_atlas.fmt=='RGB5A3' else bytes(v)
    actual=bytes(new_atlas.raw[pos:pos+2])+(bytes(new_atlas.raw[pos+32:pos+34]) if new_atlas.fmt=='RGBA8' else b'')
    assert actual==expected,(p['name'],rect,x,y)
 return len(added)
def check_baseline(root):
 sources,mips=source_fonts(root);plan=json.loads(PLAN.read_text(encoding='utf-8'))
 assert plan['source_zdir_sha256']==sha((root/'ZDIR.BIN').read_bytes()) and plan['debug_mip_source_sha256']==sha(mips[0x40000:])
 for f,a in sources:
  old=font.Atlas(bytes(a.raw),a.w,a.h,a.fmt);prior,rects,added=font._synthesize_glyphs(f,old);new,rr,aa=apply(f,a)
  p=next(x for x in plan['fonts']if x['name']==identity(a))
  assert (new,rr,aa,bytes(a.raw))==(prior,rects,added,bytes(old.raw));assert (sha(new),sha(a.raw))==(p['baseline_fnt_sha256'],p['baseline_atlas_sha256'])
  assert [sha(raw_roi(a,tuple(c['rect'])))for c in p['cells']]==[c['target_roi_sha256']for c in p['cells']]
 print('FONT WORK HATA 0: 3 source fonts, 21 glyph records, exact prior bitmap/metrics')
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=cikar.SOURCE);g=ap.add_mutually_exclusive_group(required=True);g.add_argument('--export',action='store_true');g.add_argument('--check',action='store_true');args=ap.parse_args()
 if args.export:export(args.source)
 else:check_baseline(args.source)
