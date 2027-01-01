"""Build game-local Turkish FCO/FTE/GVR patches in native BE ONE/PRS."""
from knight_codec import *
from home_menu import build_home, SOURCE as HOME_SOURCE
import csv,re,hashlib,json,xml.etree.ElementTree as ET
from PIL import ImageDraw,ImageFont
ROOT=B/'yama/riivolution'
from native_index import INDEX_DIR as T
FONT=Path(r'C:\Windows\Fonts\georgia.ttf')
def norm(s):return re.sub(r'\s+',' ',s).strip()
def key(s):return hashlib.sha256(norm(s).encode()).hexdigest()[:20]
def catalog(pending=False):
 out={}
 for p in sorted((B/'ceviri').glob('metin.csv')):
  for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   assert r['id']==key(r['EN_OCR']) and r['id'] not in out
   assert pending or r['TR'];assert r['scope']!='original' or r['TR']==r['EN_OCR']
   out[r['id']]=r
 return out
def index():
 out=collections.defaultdict(lambda:collections.defaultdict(list))
 for r in csv.DictReader((T/'knight_index.csv').open(encoding='utf-8-sig',newline='')):
  out[r['file']][r['fco']].append(r)
 return out
def reflow(tr,old,size,font):
 # Preserve physical newline count/blank prefix/suffix; balance lengths
 # over original number of lines, splitting only between words.
 lead=len(old)-len(old.lstrip('\n'));tail=len(old)-len(old.rstrip('\n'))
 count=max(1,old.count('\n')+1-lead-tail)
 words=norm(tr).split();parts=[]
 for k in range(count-1):
  if not words:parts.append('');continue
  target=font.getlength(' '.join(words))/(count-k);j=1
  while j<len(words)-count+k+1 and abs(font.getlength(' '.join(words[:j+1]))-target)<abs(font.getlength(' '.join(words[:j]))-target):j+=1
  parts.append(' '.join(words[:j]));words=words[j:]
 parts.append(' '.join(words))
 return '\n'*lead+'\n'.join(parts)+'\n'*tail
def append_glyphs(tex,gl,size,chars,prefix,atlases,cache):
 # Wii I4 intensity format; keep all original texture descriptors/bytes.
 H=size;px=max(1,round(H*3/4));font=ImageFont.truetype(str(FONT),px);w0,h0=512,256
 for c in sorted(set(chars)):
  if c=='\n' or (size,c) in cache:continue
  if c==' ':
   wi=px*.5
   gl.append((0,0.,0.,wi/tex[0][1],0.));cache[size,c]=len(gl)+9;continue
  box=font.getbbox(c,anchor='ls')
  w=math.ceil(font.getlength(c)+px*.12+max(0,-box[0])+max(0,box[2]-font.getlength(c)))
  def allocate():
   name=f'tr_{prefix}_{len(atlases):03}'
   tex.append((name,w0,h0));a=[Image.new('L',(w0,h0),0),len(tex)-1,0,0,0];atlases.append(a);return a
  a=atlases[-1] if atlases else allocate()
  if a[2]+w+2>w0:a[3]+=a[4]+2;a[2]=0;a[4]=0
  if a[3]+H>h0:a=allocate()
  x,y=a[2],a[3];patch=Image.new('L',(w,H),0)
  baseline=min(H-box[3],max(-box[1],round(px*1.04)));dx=max(-box[0],round(px*.06))
  ImageDraw.Draw(patch).text((dx,baseline),c,font=font,fill=255,anchor='ls')
  assert patch.getbbox(),(c,size)
  a[0].paste(patch,(x,y));gl.append((a[1],x/w0,y/h0,(x+w)/w0,(y+H)/h0))
  cache[size,c]=len(gl)+9;a[2]+=w+2;a[4]=max(a[4],H)
def build_archive(path,rows,cat,pending=False):
 p=DEFAULT/path;raw=p.read_bytes();entries,data=parse_text(p)
 sha=hashlib.sha256(raw).hexdigest()
 groups={n:fco_full(data[n]) for n in rows};upd=collections.defaultdict(list)
 for n,rr in rows.items():
  g=groups[n]
  for r in rr:
   assert r['sha256']==sha
   gi,ci=int(r['gi']),int(r['ci']);gn,cells=g[gi];cn,ids,st,aux,ruby=cells[ci]
   assert gn==r['group'] and cn==r['cell'] and ','.join(map(str,ids))==r['ids']
   en=norm(r['EN'])
   if not en or r['scope']!='TR':continue
   item=cat[key(en)];tr=item['TR']
   if not tr or tr==en:continue
   assert all(x>=10 or x==0 for x in ids),r
   assert not aux and not ruby and all(a==0 and z==len(ids)-1 for a,z,typ,v in st)
   tx,gr=fte(data[r['fte']+'.fte']);heights=[round((gr[z-10][4]-gr[z-10][2])*tx[gr[z-10][0]][2]) for z in ids if z>=10 and gr[z-10][4]>gr[z-10][2]]
   assert heights
   size=collections.Counter(heights).most_common(1)[0][0]
   f=ImageFont.truetype(str(FONT),max(1,round(size*3/4)))
   tr=reflow(tr,r['EN'],size,f)
   assert tr.count('\n')==r['EN'].count('\n'),(tr,r)
   upd[r['fte']].append((n,gi,ci,tr,size))
 if not upd:return None
 repl={};extra=[];meta={}
 for fn,changes in upd.items():
  tx,gl=fte(data[fn+'.fte']);initial=len(gl)
  chars=collections.defaultdict(str);atlases=[];cache={}
  for n,gi,ci,tr,size in changes:chars[size]+=tr
  prefix=hashlib.sha1((path+'/'+fn).encode()).hexdigest()[:10]
  from glif_varliklari import load_group
  atlases,cache=load_group(path,fn,sha,data,tx,gl,chars)
  for n,gi,ci,tr,size in changes:
   c=groups[n][gi][1][ci];ids=[0 if ch=='\n' else cache[size,ch] for ch in tr];c[1]=ids
   for st in c[2]:st[1]=len(ids)-1
  for n in set(x[0] for x in changes):repl[n]=pack_full(groups[n])
  repl[fn+'.fte']=pack_fte(tx,gl)
  for a in atlases:extra.append((tx[a[1]][0].upper()+'.GVR',pack_i4(a[0])))
  meta[fn]={'initial':initial,'glyphs':{str(i):[sz,ch] for (sz,ch),i in cache.items()},'changed':len(changes)}
 output=[]
 for name,compressed,n in entries:
  if name.lower() in repl:
   d=repl[name.lower()];output.append((name,prsenc(d),len(d)))
  else:output.append((name,compressed,n))
 for name,d in extra:output.append((name,prsenc(d),len(d)))
 assert len(set(x[0].lower() for x in output))==len(output)
 packed=pack_one(output);assert parse_one(packed)==output
 return packed,{'sha256':sha,'patch_sha256':hashlib.sha256(packed).hexdigest(),'sheets':meta}
def main():
 cat=catalog();idx=index();count=collections.Counter(key(r['EN']) for sh in idx.values() for rr in sh.values() for r in rr if r['scope']=='TR' and norm(r['EN']))
 assert set(count)==set(cat) and all(count[k]==int(v['adet']) for k,v in cat.items())
 manifest={};cnt=collections.Counter()
 for path,rows in idx.items():
  result=build_archive(path,rows,cat)
  if result is None:continue
  packed,info=result;q=ROOT/'RENP8P/files'/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(packed);manifest[path]=info
  cnt['files']+=1;cnt['changed']+=sum(v['changed'] for v in info['sheets'].values())
  print(path,len(packed),sum(v['changed'] for v in info['sheets'].values()),flush=True)
 (B/'raporlar').mkdir(exist_ok=True);(B/'raporlar/glyph_map.json').write_text(json.dumps(manifest,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 r=ET.Element('wiidisc',version='1');ET.SubElement(r,'id',game='RENP');o=ET.SubElement(r,'options');s=ET.SubElement(o,'section',name='Sonic and the Black Knight');op=ET.SubElement(s,'option',name='Türkçe',id='turkish',default='1');ch=ET.SubElement(op,'choice',name='Etkin');ET.SubElement(ch,'patch',id='tr');pt=ET.SubElement(r,'patch',id='tr')
 home=build_home(B,HOME_SOURCE)
 for path,data in home.items():
  q=ROOT/'RENP8P/files'/path;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data)
 from strap import build_strap
 strap=build_strap(DEFAULT)
 for path,data in strap.items():
  (ROOT/'RENP8P/files'/path).write_bytes(data)
 from mmenu_labels import build_mmenu
 mmenu=build_mmenu(DEFAULT)
 for path,data in mmenu.items():
  (ROOT/'RENP8P/files'/path).write_bytes(data)
 for path in sorted(set(manifest)|set(home)|set(strap)|set(mmenu)):ET.SubElement(pt,'file',disc='/'+path,external='RENP8P/files/'+path,resize='true')
 xp=ROOT/'RENP8P.xml';ET.indent(r);ET.ElementTree(r).write(xp.with_suffix('.xml.tmp'),encoding='utf-8',xml_declaration=True);ET.parse(xp.with_suffix('.xml.tmp'));xp.with_suffix('.xml.tmp').replace(xp)
 print('TOTAL',dict(cnt))
if __name__=='__main__':main()

