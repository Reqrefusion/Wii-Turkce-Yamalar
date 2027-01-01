"""Advanced extra UI and gallery text producer; keeps all non-target bytes."""
from story_uret import *
from sonic_fco_full import fco_full,pack_full
def extra_catalog():
 out={}
 for p in sorted((B/'ceviri').glob('extra.csv')):
  for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   assert r['id']==sourcekey(r['EN_OCR']) and r['id'] not in out and r['TR']
   assert r['scope']!='original' or r['TR']==r['EN_OCR']
   out[r['id']]=r
 return out
def extra_index():
 out=collections.defaultdict(lambda:collections.defaultdict(list))
 for r in csv.DictReader((T/'extras_ocr.csv').open(encoding='utf-8-sig',newline='')):
  out[r['file']][(tuple(filter(None,r['inner'].split('/'))),r['fco'])].append(r)
 return out
def plan(cell,r,record):
 cn,ids,styles,aux,ruby=cell
 assert cn==r['cell'] and ','.join(map(str,ids))==r['ids']
 assert aux==json.loads(r['aux']) and ruby==json.loads(r['ruby'])==[]
 assert all(a==0 and z==len(ids)-1 for a,z,typ,v in styles)
 size=cellfont(styles);tr=record['TR'];en=normal(r['EN'])
 if tr==en:return None
 if aux:
  breaks=[i for i,x in enumerate(ids) if x==0]
  assert breaks[0]==0 and len(breaks)==2 and r['fco']=='pause_text.fco'
  if '\n' in tr:
   a,z=tr.strip().split('\n',1)
  elif 'Uyarı:' in tr:
   a,z=tr.split('Uyarı:',1);z='Uyarı:'+z
  else:raise ValueError(('pause header/warning missing',tr))
  tr='\n'+a.strip()+'\n'+z.strip()
  split=tr.rfind('\n');sizes=[size if i<=split else next(v for a,z,t,v in aux if t==1) for i in range(len(tr))]
  ax=[(0,split,t,v) if a==0 else (split+1,len(tr)-1,t,v) for a,z,t,v in aux]
 else:
  tr=textwrap_lines(normal(tr),r['EN']);sizes=[size]*len(tr);ax=[]
 assert tr.count('\n')==r['EN'].count('\n')
 return tr,sizes,ax
def mutate_extra(data,pre,idx,cat,mapping,path,cnt):
 entries=one(data);repl={};extra=[]
 for name,d in entries:
  if d[:4]==b'one.':
   child=mutate_extra(d,pre+(name,),idx,cat,mapping,path,cnt)
   if child!=d:repl[name]=child
  if (pre,name) not in idx:continue
  keys=idx[pre,name];g=fco_full(d);ft=name[:-4]+'.fte';tx,gl=fte(dict(entries)[ft]);initial=len(gl);cache={};atlases=[];updates=[];chars=collections.defaultdict(str)
  for r in keys:
   gi,ci=int(r['group_idx']),int(r['cell_idx']);gn,cs=g[gi];assert gn==r['group']
   result=plan(cs[ci],r,cat[sourcekey(r['EN'])])
   if not result:continue
   tr,sizes,aux=result;updates.append((gi,ci,tr,sizes,aux))
   for c,size in zip(tr,sizes):chars[size]+=c
  if not updates:continue
  pref=hashlib.sha1(('/'.join(pre)+'/'+name).encode()).hexdigest()[:12]
  for size,c in chars.items():append_glyphs(tx,gl,c+'ÇĞİÖŞÜçğıöşü',size,pref,atlases,cache)
  for gi,ci,tr,sizes,aux in updates:
   cell=g[gi][1][ci];newids=[0 if c=='\n' else cache[size,c] for c,size in zip(tr,sizes)]
   cell[1]=newids
   for st in cell[2]:st[1]=len(newids)-1
   cell[3]=[list(x) for x in aux]
  repl[name]=pack_full(g);repl[ft]=pack_fte(tx,gl)
  extra.extend((tx[a[1]][0]+'.gvr',pack_gvr(a[0])) for a in atlases)
  mapping['/'.join(pre+(name,))]={'initial':initial,'glyphs':{str(i):[size,c] for (size,c),i in cache.items()},'changed':len(updates)}
  cnt['cells']+=len(updates);cnt['sheets']+=1;cnt['glyphs']+=len(gl)-initial
 if not repl:return data
 assert len({x[0] for x in entries+extra})==len(entries)+len(extra)
 return pack_one([(n,repl.get(n,d)) for n,d in entries]+extra)
def build_extra(src=DEFAULT):
 cat=extra_catalog();idx=extra_index();rc=collections.Counter(sourcekey(r['EN']) for v in idx.values() for rs in v.values() for r in rs)
 assert set(rc)==set(cat) and all(rc[k]==int(v['adet']) for k,v in cat.items())
 story=json.loads((REPORTS/'story_glyph_map.json').read_text(encoding='utf8'));assert not set(idx)&set(story)
 manifest={};cnt=collections.Counter()
 for p,sub in idx.items():
  raw=(src/p).read_bytes();d=lz11dec(raw);m={}
  new=mutate_extra(d,(),sub,cat,m,p,cnt)
  if new==d:continue
  packed=lz11enc(new);q=ROOT/'RSVP8P/files/one_wii_lUS'/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(packed)
  manifest[p]={'source_sha256':hashlib.sha256(raw).hexdigest(),'patch_sha256':hashlib.sha256(packed).hexdigest(),'sheets':m}
  cnt['files']+=1
  if cnt['files']%10==0:print('extra checkpoint',dict(cnt),flush=True)
 (REPORTS/'extra_glyph_map.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 xp=ROOT/'RSVP8P.xml';tree=ET.parse(xp);patch=tree.getroot().find('patch')
 for c in list(patch):
  if c.get('disc','').removeprefix('/one_wii_lUS/') in idx:patch.remove(c)
 for p in sorted(manifest):ET.SubElement(patch,'file',disc='/one_wii_lUS/'+p,external='RSVP8P/files/one_wii_lUS/'+p,resize='true')
 from sonic_home import append_home
 append_home(ROOT,patch)
 from gvr_grafik import append_graphics
 append_graphics(ROOT,patch)
 ET.indent(tree);tree.write(xp.with_suffix('.xml.tmp'),encoding='utf-8',xml_declaration=True);ET.parse(xp.with_suffix('.xml.tmp'));xp.with_suffix('.xml.tmp').replace(xp)
 print('EXTRA',dict(cnt))
if __name__=='__main__':build_extra()

