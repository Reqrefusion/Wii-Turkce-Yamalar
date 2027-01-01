"""Story archive producer. Requires local English original and OCR index."""
from sonic_one import *
from yama_uret import cellfont,textwrap_lines,FONT
from PIL import ImageDraw,ImageFont
import csv,json,re,hashlib,sys,xml.etree.ElementTree as ET
from native_index import INDEX_DIR as T
ROOT=B/'yama/riivolution'
REPORTS=B/'raporlar'
import native_visual_inputs as NI
def normal(s):return re.sub(r'\s+',' ',s).strip()
def sourcekey(s):return hashlib.sha256(normal(s).encode()).hexdigest()[:20]
def catalog(allow_pending=False):
 out={}
 for p in sorted((B/'ceviri').glob('story.csv')):
  for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   assert r['id']==sourcekey(r['EN_OCR']) and r['id'] not in out
   assert allow_pending or r['TR'],('missing',p,r['id'])
   assert r['scope']!='original' or r['TR']==r['EN_OCR']
   out[r['id']]=r
 return out
def index():
 out=collections.defaultdict(lambda:collections.defaultdict(list))
 with (T/'story_ocr.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):out[r['file']][(tuple(filter(None,r['inner'].split('/'))),r['fco'])].append(r)
 return out
def append_glyphs(tex,gl,chars,size,prefix,atlases,cache):
 # Re-render all translated glyphs to avoid reusing a visually ambiguous
 # original atlas label. Original atlases remain byte-exact.
 H=size*1.125;hi=math.ceil(H);font=None
 for c in sorted(set(chars)):
  if c=='\n':continue
  if (size,c) in cache:continue
  if c==' ':
   wi=size*.5
   gl.append((0,0.0,0.0,wi/tex[0][1],0.0))
   cache[size,c]=len(gl)+9;continue
  saved=NI.story_mask(size,c)
  if saved is not None:
   w=saved.width;assert saved.height==hi
  else:
   if font is None:font=ImageFont.truetype(str(FONT),max(1,round(size*.9)))
   bbox=font.getbbox(c,anchor='ls');w=math.ceil(font.getlength(c)+size*.42+max(0,-bbox[0])+max(0,bbox[2]-font.getlength(c)))
  assert w<=256 and hi<=256
  def new_atlas():
   image=Image.new('L',(256,256),0)
   name=f'tr_{prefix}_{len(atlases):03}'
   tex.append((name,256,256))
   a=[image,len(tex)-1,0,0,0];atlases.append(a);return a
  a=atlases[-1] if atlases else new_atlas()
  if a[2]+w+2>256:a[3]+=a[4]+2;a[2]=0;a[4]=0
  if a[3]+hi>256:a=new_atlas()
  x,y=a[2],a[3]
  if saved is not None:patch=saved
  else:
   patch=Image.new('L',(w,hi),0)
   baseline=min(hi-bbox[3],max(-bbox[1],round(size*.88)))
   dx=max(-bbox[0],round(size*.18))
   ImageDraw.Draw(patch).text((dx,baseline),c,font=font,fill=255,anchor='ls')
  ink=patch.getbbox()
  assert ink is not None,(c,size,bbox)
  assert ink[0]>=0 and ink[2]<=w and ink[1]>=0 and ink[3]<=hi
  a[0].paste(patch,(x,y))
  gl.append((a[1],x/256,y/256,(x+w)/256,(y+H)/256))
  cache[size,c]=len(gl)+9;a[2]+=w+2;a[4]=max(a[4],hi)
def mutate(data,pre,subindex,cat,mapping,path,counts):
 entries=one(data);repl={};extras=[]
 for name,d in entries:
  if d[:4]==b'one.':
   child=mutate(d,pre+(name,),subindex,cat,mapping,path,counts)
   if child!=d:repl[name]=child
  if (pre,name) not in subindex:continue
  keys=subindex[pre,name];g=fco(d);ftname=name[:-4]+'.fte';ft=dict(entries)[ftname];tex,gl=fte(ft);original_len=len(gl)
  cache={};atlases=[];grouped=[]
  for r in keys:
   gi,ci=int(r['group_idx']),int(r['cell_idx']);gn,cells=g[gi];cell,ids,styles=cells[ci]
   assert gn==r['group'] and cell==r['cell'] and ','.join(map(str,ids))==r['ids']
   en=normal(r['EN'])
   if not en:continue
   key=sourcekey(en);record=cat[key];assert record['EN_OCR']==en
   tr=record['TR']
   if not tr or tr==en:continue
   assert not re.search(r'\[\d+\]',en),('unknown control',path,name,en)
   assert all(x>=10 or x==0 for x in ids)
   assert all(a==0 and z==len(ids)-1 for a,z,typ,v in styles)
   size=cellfont(styles)
   tr=textwrap_lines(normal(tr),r['EN'])
   assert tr.count('\n')==r['EN'].count('\n')
   grouped.append((gi,ci,tr,size))
  if not grouped:continue
  pf=hashlib.sha1(('/'.join(pre)+'/'+name).encode()).hexdigest()[:12]
  chars=collections.defaultdict(str)
  for gi,ci,tr,size in grouped:chars[size]+=tr
  for size,ch in chars.items():append_glyphs(tex,gl,ch+'ÇĞİÖŞÜçğıöşü',size,pf,atlases,cache)
  for gi,ci,tr,size in grouped:
   cell=g[gi][1][ci];newids=[0 if c=='\n' else cache[size,c] for c in tr]
   cell[1]=newids
   for st in cell[2]:st[1]=len(newids)-1
  repl[name]=pack_fco(g);repl[ftname]=pack_fte(tex,gl)
  extras.extend((tex[a[1]][0]+'.gvr',pack_gvr(a[0])) for a in atlases)
  assert len({x[0] for x in entries+extras})==len(entries)+len(extras)
  mapping['/'.join(pre+(name,))]={'initial':original_len,'glyphs':{str(i):[size,c] for (size,c),i in cache.items()},'changed':len(grouped)}
  counts['cells']+=len(grouped);counts['sheets']+=1;counts['glyphs']+=len(gl)-original_len
 if not repl:return data
 return pack_one([(n,repl.get(n,d)) for n,d in entries]+extras)
def build(src=DEFAULT,allow_pending=False):
 cat=catalog(allow_pending);idx=index();rc=collections.Counter(sourcekey(r['EN']) for f in idx.values() for rows in f.values() for r in rows if normal(r['EN']))
 assert set(rc)==set(cat) and all(rc[k]==int(v['adet']) for k,v in cat.items())
 manifest={};counts=collections.Counter();files=[]
 for path,sub in idx.items():
  p=src/path;raw=p.read_bytes();d=lz11dec(raw);mapping={}
  new=mutate(d,(),sub,cat,mapping,path,counts)
  if new==d:continue
  packed=lz11enc(new);assert lz11dec(packed)==new
  q=ROOT/'RSVP8P/files/one_wii_lUS'/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(packed)
  manifest[path]={'source_sha256':hashlib.sha256(raw).hexdigest(),'patch_sha256':hashlib.sha256(packed).hexdigest(),'sheets':mapping}
  files.append(path);counts['files']+=1
  if counts['files']%30==0:print('checkpoint',dict(counts),flush=True)
 (REPORTS/'story_glyph_map.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 # Keep core XML entries, replace only story entries currently owned by this producer.
 xp=ROOT/'RSVP8P.xml';tree=ET.parse(xp);patch=tree.getroot().find('patch');assert patch is not None
 for child in list(patch):
  if child.tag=='file' and not child.get('disc','').startswith('/one_wii_lUS/font/'):patch.remove(child)
 for path in sorted(files):
  ET.SubElement(patch,'file',disc='/one_wii_lUS/'+path,external='RSVP8P/files/one_wii_lUS/'+path,resize='true')
 ET.indent(tree);tree.write(xp.with_suffix('.xml.tmp'),encoding='utf-8',xml_declaration=True);ET.parse(xp.with_suffix('.xml.tmp'));xp.with_suffix('.xml.tmp').replace(xp)
 print('STORY',dict(counts),flush=True)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=DEFAULT);p.add_argument('--pending',action='store_true')
 a=p.parse_args();build(a.source,a.pending)

