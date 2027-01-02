"""Advanced extra UI and gallery text producer; keeps all non-target bytes."""
from story_uret import *
from PIL import Image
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
def lz11_en_iyi(veri,derinlik=400):
 """En iyi ayrıştırmalı LZ11. Açılış paketinin sıkıştırılmış hali asıldan büyük olursa ekran kararıyor;
 oyunun açıcısı 1 uzaklığını da kaldırmadığı için en küçük geri uzaklık 2."""
 n=len(veri);zincir={};boylar=[0]*n;uzaklar=[0]*n
 for i in range(n-2):
  anahtar=veri[i:i+3];liste=zincir.setdefault(anahtar,[]);sinir=min(n-i,0x10110);en=0
  for j in liste[:-derinlik-1:-1]:
   if i-j>4096:break
   if i-j<2 or (en and (en>=sinir or veri[j+en]!=veri[i+en])):continue
   u=3
   while u<sinir and veri[j+u]==veri[i+u]:u+=1
   if u>en:
    en=u;uzaklar[i]=i-j
    if u==sinir:break
  boylar[i]=en;liste.append(i)
 bedel=[0]*(n+1);secim=[1]*n
 for i in range(n-1,-1,-1):
  iyi=bedel[i+1]+9;sec=1;en=boylar[i]
  if en>=3:
   for ilk,son,agirlik in ((3,16,17),(17,272,25),(273,0x10110,33)):
    ust=min(son,en)
    if ust<ilk:break
    dilim=bedel[i+ilk:i+ust+1] if ust-ilk<300 else bedel[i+ust-299:i+ust+1]
    taban=ilk if ust-ilk<300 else ust-299
    m=min(dilim)
    if m+agirlik<iyi:iyi=m+agirlik;sec=taban+dilim.index(m)
  bedel[i]=iyi;secim[i]=sec
 o=bytearray(b'\x11'+n.to_bytes(3,'little'));i=0
 while i<n:
  yer=len(o);bayrak=0;o.append(0)
  for bit in range(7,-1,-1):
   if i>=n:break
   boy=secim[i]
   if boy==1:o.append(veri[i])
   else:
    bayrak|=1<<bit;u=uzaklar[i]-1
    if boy<=16:o+=bytes(((boy-1)<<4|u>>8,u&255))
    elif boy<=272:
     v=boy-17;o+=bytes((v>>4,(v&15)<<4|u>>8,u&255))
    else:
     v=boy-273;o+=bytes((0x10|v>>12,v>>4&255,(v&15)<<4|u>>8,u&255))
   i+=boy
  o[yer]=bayrak
 return bytes(o)
def one_wii_kopyasi(root):
 """Avrupa diski İngilizce açılışta /one_wii/startup_save.onz okuyor. Açılışta belleğe sığması için
 yalnız öteki dillerin kullandığı ikinci harf dokusu küçültülür (İngilizce hücreler 000 ve tr_ dokularını kullanır)."""
 d=lz11dec((root/'RSVP8P/files/one_wii_lUS/startup_save.onz').read_bytes());ust=one(d);yeni=[]
 for n,v in ust:
  if n=='caution_message.one':
   v=pack_one([(m,pack_gvr(Image.new('L',(8,8))) if m=='CautionMessage_Caution_001.gvr' else w) for m,w in one(v)])
  yeni.append((n,v))
 paket=lz11_en_iyi(pack_one(yeni));assert lz11dec(paket)==pack_one(yeni) and len(paket)<=174919,len(paket)
 q=root/'RSVP8P/files/one_wii/startup_save.onz';q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(paket)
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
 one_wii_kopyasi(ROOT)
 ET.SubElement(patch,'file',disc='/one_wii/startup_save.onz',external='RSVP8P/files/one_wii/startup_save.onz',resize='true')
 from sonic_home import append_home
 append_home(ROOT,patch)
 from gvr_grafik import append_graphics
 append_graphics(ROOT,patch)
 ET.indent(tree);tree.write(xp.with_suffix('.xml.tmp'),encoding='utf-8',xml_declaration=True);ET.parse(xp.with_suffix('.xml.tmp'));xp.with_suffix('.xml.tmp').replace(xp)
 print('EXTRA',dict(cnt))
if __name__=='__main__':build_extra()

