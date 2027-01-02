from ff_codec import *
import font_native as font
import os,xml.etree.ElementTree as ET,argparse,tempfile
ROOT=G/'yama/riivolution'; OUT=ROOT/'SC7E52/files';XML=ROOT/'SC7E52.xml';MAN=G/'ceviri/manifest.json';FONTS={'code_post_gfx.ff','code_post_gfx_mp.ff','code_post_gfx_zombie.ff'}
def csv_hashes():
 return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ((G/'ceviri')/'metin.csv',)}
def source_records():
 files=json.loads(MAN.read_text(encoding='utf8'));records=[]
 for fn,m in files.items():
  b=(SRC/fn).read_bytes();assert hashlib.sha256(b).hexdigest()==m['sha256'];z=unpack(b);runs,rs=locate(z);assert [list(x) for x in runs]==m['runs'] and len(rs)==m['assets']
  for end,key,v,a,k,st,vo in rs:
   if v is not None:records.append((fn,vo,key if key is not None else f'@NAME_{k:08X}',v))
 return files,records

def read_trans(records,strict=False):
 rows=dedup(records);actual=[]
 for p in ((G/'ceviri')/'metin.csv',):
  with p.open(encoding='utf-8-sig',newline='') as f:actual+=list(csv.DictReader(f))
 assert len(rows)==len(actual)
 mapping={};status=collections.Counter();bad=[]
 for i,(exp,r) in enumerate(zip(rows,actual)):
  assert all(str(exp[k])==r[k] for k in exp if k!='TR'),(i,exp,r)
  en=r['EN'];v=encode(en);tr=r['TR'];
  if not tr and en:status['untranslated']+=1;mapping[v]=v;continue
  if en==tr:status['reviewed_original']+=1;mapping[v]=v;continue
  try:
   b=encode(tr);assert CTR.findall(en)==CTR.findall(tr),'control mismatch';assert len(b)<=len(v),'over budget';assert not any(c in font.OLD for c in b),'obsolete font slot';assert b or not v,'empty'
  except Exception as e:
   status['fallback']+=1;bad.append({'index':i,'key':r['key'],'reason':str(e),'max_bytes':len(v)});mapping[v]=v;continue
  status['translated']+=1;mapping[v]=b+b' '*(len(v)-len(b))
 if strict:assert status['untranslated']==status['fallback']==0,(status,bad[:10])
 return mapping,status,bad

def build(strict=False):
 guard=csv_hashes();files,records=source_records();mapping,status,bad=read_trans(records,strict);assert csv_hashes()==guard;group=collections.defaultdict(list)
 for fn,o,key,v in records:
  if mapping[v]!=v:group[fn].append((o,v,mapping[v]))
 OUT.mkdir(parents=True,exist_ok=True);stage=Path(tempfile.mkdtemp(prefix='SC7E52_build_',dir=SRC.parent.parent)); staged=[];root=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(root,'id',game='SC7E',developer='52');opt=ET.SubElement(ET.SubElement(ET.SubElement(root,'options'),'section',name='Black Ops Türkçe'),'option',name='Türkçe',id='tr',default='1');ch=ET.SubElement(opt,'choice',name='Açık');ET.SubElement(ch,'patch',id='tr_patch');pg=ET.SubElement(root,'patch',id='tr_patch');size=0;physical=0;glyph=0
 for fn in files:
  if fn not in group and fn not in FONTS:continue
  z=unpack((SRC/fn).read_bytes());new=bytearray(z)
  for o,v,b in group[fn]:assert len(b)==len(v) and new[o:o+len(v)]==v;new[o:o+len(v)]=b
  if fn in FONTS:
   assert not any(c in font.OLD for _,_,_,v in records for c in v),'source uses repurposed font slots'
   n=font.patch(bytes(new));glyph+=font.validate(bytes(new),n);new=bytearray(n)
  assert len(new)==len(z)
  b=pack(new);assert unpack(b)==new;assert len(b)<100*1024*1024
  q=stage/fn;q.write_bytes(b);staged.append(q);ET.SubElement(pg,'file',disc='/'+fn,external='SC7E52/files/'+fn);size+=len(b);physical+=len(group[fn]);print(fn,len(group[fn]),len(b),flush=True)
 if csv_hashes()!=guard:
  for p in staged:p.unlink()
  stage.rmdir();raise RuntimeError('CSV changed during build; no published changes')
 for p in staged:os.replace(p,OUT/p.name)
 import strap
 for path in strap.build(OUT):ET.SubElement(pg,'file',disc='/'+path,external='SC7E52/files/'+path)
 # Wii Zapper uyarısını araclar/kayis_ciz.py üretir; XML yeniden yazılırken korunur
 zap='images/zap_bh_english.iwi'
 if (OUT/zap).is_file():ET.SubElement(pg,'file',disc='/'+zap,external='SC7E52/files/'+zap)
 import home
 for path in home.build_home(OUT):ET.SubElement(pg,'file',disc='/'+path,external='SC7E52/files/'+path)
 stage.rmdir();ET.indent(root);tmp=XML.with_suffix('.tmp');tmp.write_bytes(ET.tostring(root,encoding='utf-8',xml_declaration=True));os.replace(tmp,XML)
 rep=G/'raporlar';rep.mkdir(exist_ok=True);(rep/'yerel_durum.json').write_text(json.dumps({'csv_sha256':guard,'unique':len(mapping),'physical':len(records),'physical_changed':physical,'status':dict(status),'fallback':bad,'glyphs':glyph,'files':len(staged),'bytes':size},ensure_ascii=False,indent=2),encoding='utf8')
 print('STATUS',dict(status),'PHYSICAL',physical,'/',len(records),'GLYPHS',glyph,'FF FILES',len(staged),'STRAP FILES',4,'BYTES',size,flush=True)
def home_only():
 import home
 root=ET.parse(XML).getroot();pg=root.find('patch');assert pg is not None
 prior={f.get('disc'):f.get('external') for f in pg.findall('file') if not f.get('disc').startswith('/hbm/')};assert len(prior)==37
 for node in list(pg):
  if node.tag=='file' and node.get('disc').startswith('/hbm/'):pg.remove(node)
 for path in home.build_home(OUT):ET.SubElement(pg,'file',disc='/'+path,external='SC7E52/files/'+path)
 assert prior=={f.get('disc'):f.get('external') for f in pg.findall('file') if not f.get('disc').startswith('/hbm/')}
 ET.indent(root);tmp=XML.with_suffix('.tmp');tmp.write_bytes(ET.tostring(root,encoding='utf-8',xml_declaration=True));os.replace(tmp,XML)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--strict',action='store_true');parser.add_argument('--home-only',action='store_true');args=parser.parse_args()
 if args.home_only:home_only()
 else:build(args.strict)
