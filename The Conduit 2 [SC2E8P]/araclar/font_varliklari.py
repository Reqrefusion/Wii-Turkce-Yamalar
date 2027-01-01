"""Editable source-proven Scaleform GX CMPR Turkish glyph ROI inputs."""
import hashlib,json,struct,collections,os
from pathlib import Path
from functools import lru_cache
from PIL import Image
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
ROOT=BASE.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
@lru_cache(None)
def plans():return json.loads((BASE/'plan.json').read_text(encoding='utf8'))['movies']
def movie_key(raw,wrapper,gfx):return sha(raw)+':'+f'{wrapper:x}'+':'+sha(gfx)
def glyph_key(fid,cp):return f'{fid}:{cp}'
def lookup(raw,wrapper,gfx):
 if os.environ.get('SC2E8P_RENDER_GENERATED')=='1':return None
 return plans()[movie_key(raw,wrapper,gfx)]
def load_glyph(saved,fid,ch,gi):
 p=saved['glyphs'][glyph_key(fid,ord(ch))];assert p['glyph_index']==gi
 with Image.open(BASE/p['mask']) as im:
  x,y,X,Y=p['roi'];assert im.mode=='L' and im.size==(X-x,Y-y) and im.getextrema()[1]>30
  b=list(im.getdata());w=im.width;pixels=[b[i:i+w] for i in range(0,len(b),w)]
 return pixels,*p['origin']
def glyph_record(raw,source_font,output_font,fid,ch,gi,atlas_tag_index,a,where,wh,ox,oy,r):
 import gfx_font as gf
 x,y=where;w,h=wh;fid0,codes,metric,adv,bounds,kerning,_=gf.font_parse(output_font);assert fid0==fid and codes[gi]==ord(ch)
 offset=a['offset'];tex=a['tex'];assert tex.w%8==tex.h%8==0
 return {'fid':fid,'codepoint':ord(ch),'glyph_index':gi,'source_font_sha256':sha(source_font),'advance':adv[gi],'bounds_hex':bounds[gi].hex(),'atlas_tag_index':atlas_tag_index,'atlas_id':gf.u16(a['tag'],0),'source_atlas_tag_sha256':sha(a['tag']),'source_atlas_sha256':sha(raw[offset:offset+len(tex.raw)]),'texture_offset':offset,'atlas_size':[tex.w,tex.h],'rect_index':len(a['rects']),'roi':[x,y,x+w,y+h],'origin':[ox,oy],'native_rect_hex':struct.pack('<6f',*r).hex()}
def check_record(saved,meta):
 p=saved['glyphs'][glyph_key(meta['fid'],meta['codepoint'])]
 assert {k:v for k,v in p.items() if k not in ('mask','initial_mask_sha256')}==meta
def read_scope():
 import cikar as C,yama_uret as Y,dogrula as D
 target=ROOT/'yama/riivolution';m=json.loads((target.parent/'manifest.json').read_text(encoding='utf8'))
 srcbase=Path(os.environ['SC2E8P_FILES']) if os.environ.get('SC2E8P_FILES') else C.SOURCE.parents[2]
 paths={p.name:p for p in srcbase.rglob('*.gcs')}
 for a in m['archives']:
  if not a['fonts']:continue
  src=paths[a['name']];hdr,raw,rel=C.read(src);assert sha(raw)==a['source_raw'] and sha(rel)==a['source_rel']
  with src.open('rb') as f:b=bytearray(f.read(a['patch_length']))
  b+=bytes(a['patch_length']-len(b))
  for p in a['parts']:
   data=(target/p['file']).read_bytes();assert sha(data)==p['sha'];off=p['offset'];b[off:off+len(data)]=data
  assert sha(b)==a['patch']
  new,nrel,_=D.independent_parse_prefix(bytes(b));assert sha(new)==a['raw'] and sha(nrel)==a['rel']
  orels=[v[0] for v in struct.iter_unpack('>I',rel)];nrels=[v[0] for v in struct.iter_unpack('>I',nrel)]
  of=Y.font_movies(raw,orels);nf=Y.font_movies(new,nrels);assert len(of)==len(nf)
  count=0
  for (ow,ov,on),(nw,nv,nn) in zip(of,nf):
   oldgfx=raw[ov:ov+on];newgfx=new[nv:nv+nn]
   if oldgfx==newgfx:continue
   count+=1
   yield a['name'],raw,new,ow,nw,oldgfx,newgfx
  assert count==a['fonts']
def verify_movie(raw,new,ow,nw,oldgfx,newgfx,saved):
 import gfx_font as gf
 _,oldtags,_=gf.tags(oldgfx);_,newtags,_=gf.tags(newgfx)
 assert len(oldtags)==len(newtags)
 # Native tag/map/metric old prefix preserved; full atlas raw equality below
 # is stronger than re-decoding each old glyph pixel individually.
 oldfonts={};newfonts={}
 for (typ,src,_),(ntyp,dst,_) in zip(oldtags,newtags):
  assert typ==ntyp
  if typ==75:
   f,oc,om,oa,ob,ok,_=gf.font_parse(src);nf,nc,nm,na,nb,nk,_=gf.font_parse(dst)
   assert f==nf and oc==nc[:len(oc)] and om==nm and oa==na[:len(oa)] and ob==nb[:len(ob)] and ok==nk
   oldfonts[f]=oc;newfonts[f]=nc
  elif typ!=1002:assert src==dst
 assert {(f,i,cp) for f,oc in oldfonts.items() for i,cp in enumerate(newfonts[f][len(oc):],len(oc))}=={(r['fid'],r['glyph_index'],r['codepoint']) for r in saved['glyphs'].values()}
 groups=collections.defaultdict(list)
 for r in saved['glyphs'].values():groups[r['atlas_tag_index']].append(r)
 for i,items in groups.items():
  t,src,_=oldtags[i];tag,dst,_=newtags[i];assert t==tag==1002
  a=gf.atlas_parse(raw,ow,src);b=gf.atlas_parse(new,nw,dst)
  original=bytes(a['tex'].raw);result=bytes(b['tex'].raw);W,H=a['tex'].w,a['tex'].h
  expected=bytearray(original);used=set()
  assert a['rects']==b['rects'][:len(a['rects'])] and a['size']==b['size']
  assert a['maps'].keys()==b['maps'].keys() and all(oldmap==b['maps'][fid][:len(oldmap)] for fid,oldmap in a['maps'].items())
  assert len(b['rects'])-len(a['rects'])==len(items) and sum(len(v) for v in b['maps'].values())-sum(len(v) for v in a['maps'].values())==len(items)
  for r in items:
   assert r['atlas_id']==gf.u16(src,0) and r['source_atlas_tag_sha256']==sha(src) and r['source_atlas_sha256']==sha(original) and r['texture_offset']==a['offset'] and r['atlas_size']==[W,H]
   assert (r['glyph_index'],r['rect_index']) in b['maps'][r['fid']]
   assert struct.pack('<6f',*b['rects'][r['rect_index']]).hex()==r['native_rect_hex']
   x,y,X,Y=r['roi'];ox,oy=r['origin'];assert x%4==y%4==0 and 0<=x<X<=W and 0<=y<Y<=H
   coords=(x/W,y/H,X/W,Y/H,(x+ox)/W,(y+oy)/H);assert struct.pack('<6f',*coords).hex()==r['native_rect_hex']
   pix,_,_=load_glyph(saved,r['fid'],chr(r['codepoint']),r['glyph_index']);ww=X-x;hh=Y-y
   for by in range((hh+3)//4):
    for bx in range((ww+3)//4):
     xx=x//4+bx;yy=y//4+by;assert (xx,yy) not in used and not a['mask'][yy][xx];used.add((xx,yy))
     assert all(a['tex'].get(i,j)<=12 for j in range(yy*4,yy*4+4) for i in range(xx*4,xx*4+4))
     v=[pix[by*4+j][bx*4+k] if by*4+j<hh and bx*4+k<ww else 0 for j in range(4) for k in range(4)]
     high=(max(v)*63+127)//255;low=(min(v)*63+127)//255
     pa=[high*255//63,low*255//63,(2*high+low)*255//189,(high+2*low)*255//189] if high>low else [high*255//63,low*255//63,(high+low)*255//126,0]
     indices=[min(range(4),key=lambda j:abs(pa[j]-p)) for p in v]
     block=struct.pack('>HH',high<<5,low<<5)+bytes(sum(indices[j*4+k]<<(6-2*k) for k in range(4)) for j in range(4))
     at=((yy//2)*(W//8)+xx//2)*32+((yy%2)*2+xx%2)*8;expected[at:at+8]=block
  assert bytes(expected)==result
 # The source metrics, donor advances, bounds, and actual per-glyph map are native records.
 for r in saved['glyphs'].values():
  f=next(x for t,x,_ in oldtags if t==75 and gf.u16(x,0)==r['fid'])
  z=next(x for t,x,_ in newtags if t==75 and gf.u16(x,0)==r['fid'])
  fid,codes,metric,advance,bounds,kern,_=gf.font_parse(z);i=r['glyph_index']
  assert sha(f)==r['source_font_sha256'] and codes[i]==r['codepoint'] and advance[i]==r['advance'] and bounds[i].hex()==r['bounds_hex']
 return len(saved['glyphs'])
def run(export=False):
 import gfx_font as gf,dogrula as D
 results={};total=0;seen=set()
 for name,raw,new,ow,nw,oldgfx,newgfx in read_scope():
  k=movie_key(raw,ow,oldgfx);assert k not in seen;seen.add(k)
  captured={}
  def capture(meta,pixels):
   q=glyph_key(meta['fid'],meta['codepoint']);assert q not in captured;captured[q]=(meta,pixels)
  built,tex=gf.patch_movie(raw,ow,oldgfx,capture=capture if export else None)
  assert built==newgfx,(name,ow,'GFX bytes')
  aa=gf.tags(oldgfx)[1];bb=gf.tags(newgfx)[1]
  for (t,x,_),(u,z,_) in zip(aa,bb):
   if t==1002:
    a=gf.atlas_parse(raw,ow,x);b=gf.atlas_parse(new,nw,z)
    assert tex.get(a['offset'],bytes(a['tex'].raw))==bytes(b['tex'].raw),(name,ow,'atlas bytes')
  if export:
   p={'archive':name,'source_raw_sha256':sha(raw),'wrapper':ow,'source_gfx_sha256':sha(oldgfx),'previous_gfx_sha256':sha(newgfx),'glyphs':{}}
   folder=f'{sha(raw)[:16]}_{ow:x}_{sha(oldgfx)[:16]}'
   for q,(meta,pix) in captured.items():
    w,h=len(pix[0]),len(pix);mask=Image.new('L',(w,h));mask.putdata([v for row in pix for v in row])
    path=f'{folder}/font_{meta["fid"]}_U+{meta["codepoint"]:04X}.png';dest=BASE/path;dest.parent.mkdir(parents=True,exist_ok=True);mask.save(dest)
    meta['mask']=path;meta['initial_mask_sha256']=sha(mask.tobytes());p['glyphs'][q]=meta
   results[k]=p
  else:
   p=plans()[k];assert p['archive']==name and p['source_raw_sha256']==sha(raw) and p['wrapper']==ow and p['source_gfx_sha256']==sha(oldgfx) and p['previous_gfx_sha256']==sha(newgfx)
  n=verify_movie(raw,new,ow,nw,oldgfx,newgfx,p)
  if export:assert D.verify_font(raw,new,ow,nw,oldgfx,newgfx)==n
  total+=n
  if len(seen)%20==0:print('Verified movies',len(seen),'glyphs',total,flush=True)
 assert len(seen)==124 and total==750
 if export:(BASE/'plan.json').write_text(json.dumps({'movies':results},indent=2)+'\n',encoding='utf8')
 else:assert seen==plans().keys()
 print('FONT HATA 0',len(seen),'GFX',total,'native glyph masks; old GFX/atlas bytes exact')
def sparse_check():
 import xml.etree.ElementTree as ET
 target=ROOT/'yama/riivolution';m=json.loads((target.parent/'manifest.json').read_text(encoding='utf8'))
 es=ET.parse(target/'SC2E8P.xml').findall('./patch/file');parts={p['file']:(a['name'],p) for a in m['archives'] for p in a['parts']}
 assert len(es)==len(parts)==len({e.get('external') for e in es});total=0
 for e in es:
  name,p=parts[e.get('external')];b=(target/p['file']).read_bytes()
  assert e.get('disc').lstrip('/')==name and int(e.get('offset'),0)==p['offset'] and p['offset']%4==0 and int(e.get('length'),0)==len(b)==p['length'] and sha(b)==p['sha'] and (e.get('resize')=='true')==p['resize']
  total+=len(b)
 assert total==m['bytes'] and set(parts)=={p.relative_to(target).as_posix() for p in (target/'SC2E8P').rglob('*') if p.is_file()}
 print('SPARSE HATA 0',len(m['archives']),'archives',len(parts),'parts',total,'bytes; no full stream reconstruction')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();m=p.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=p.parse_args()
 run(export=a.export);sparse_check()
