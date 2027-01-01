"""Original/native structure comparison without generator. Exact byte offsets and byte budget; alias pointers untouched."""
from ff_codec import *
import font_native as font
import xml.etree.ElementTree as ET
ROOT=G/'yama/riivolution';MAN=G/'ceviri/manifest.json'
MODES={'code_post_gfx.ff','code_post_gfx_mp.ff','code_post_gfx_zombie.ff'}
def csv_hashes():
 return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ((G/'ceviri')/'metin.csv',)}
def verify():
 guard=csv_hashes();report=json.loads((G/'raporlar/yerel_durum.json').read_text(encoding='utf8')); assert report['csv_sha256']==guard
 manifest=json.loads(MAN.read_text(encoding='utf8'));root=ET.parse(ROOT/'SC7E52.xml').getroot();assert root.get('root')=='/riivolution';i=root.find('id');assert i.get('game')+i.get('developer')=='SC7E52';mapping={};expectedrows=[]
 sources={};physical=0
 for name,m in manifest.items():
  b=(SRC/name).read_bytes();assert hashlib.sha256(b).hexdigest()==m['sha256'];z=unpack(b);runs,rs=locate(z);assert [list(x) for x in runs]==m['runs'] and len(rs)==m['assets'];sources[name]=[(vo,v,key or f'@NAME_{k:08X}') for end,key,v,a,k,st,vo in rs if v is not None];physical+=len(sources[name])
 records=[(name,vo,k,v) for name,rs in sources.items() for vo,v,k in rs];expectedrows=dedup(records);actual=[]
 for p in ((G/'ceviri')/'metin.csv',):
  with p.open(encoding='utf-8-sig',newline='') as f:actual+=list(csv.DictReader(f))
 assert len(expectedrows)==len(actual);status=collections.Counter()
 for ex,r in zip(expectedrows,actual):
  assert all(str(ex[k])==r[k] for k in ex if k!='TR');old=encode(r['EN']);t=r['TR'];
  if not t and old:status['untranslated']+=1;mapping[old]=old;continue
  if t==r['EN']:status['reviewed_original']+=1;mapping[old]=old;continue
  try:
   n=encode(t);assert CTR.findall(r['EN'])==CTR.findall(t) and 0<len(n)<=len(old) and not any(c in font.OLD for c in n)
  except Exception:status['fallback']+=1;mapping[old]=old;continue
  mapping[old]=n+b' '*(len(old)-len(n));status['translated']+=1
 patches={};size=0;strap_nodes={}
 for f in root.findall('./patch/file'):
  disc=f.get('disc');
  if disc.startswith('/hbm/'):continue
  if disc.startswith('/images/'):
   assert disc not in strap_nodes;strap_nodes[disc]=f.get('external');continue
  name=disc[1:];assert disc=='/'+name and name in sources and '/' not in name;assert f.get('external')=='SC7E52/files/'+name;q=ROOT/f.get('external');assert name not in patches and q.is_file();patches[name]=q;size+=q.stat().st_size
 assert {p.name for p in (ROOT/'SC7E52/files').glob('*.ff')}==set(patches)
 import home_dogrula
 home_dogrula.validate_home(root)
 import strap_dogrula
 fst=(G.parent/'raporlar/dosya-listeleri/SC7E52.txt').read_text(encoding='utf-8-sig').splitlines()
 strap_dogrula.verify_all(ROOT/'SC7E52/files',strap_nodes,fst)
 count=0;glyphs=0
 for name,rs in sources.items():
  changed=[(vo,v,mapping[v]) for vo,v,k in rs if mapping[v]!=v];count+=len(changed)
  if not changed and name not in MODES:assert name not in patches;continue
  assert name in patches;old=unpack((SRC/name).read_bytes());new=unpack(patches[name].read_bytes());assert len(old)==len(new);proof=bytearray(old)
  for o,v,n in changed:assert old[o:o+len(v)]==v and new[o:o+len(v)]==n;proof[o:o+len(n)]=n
  if name in MODES:
   glyphs+=font.validate(old,new);q,_=font.getatlas(old);proof[q:q+font.W*font.H]=new[q:q+font.W*font.H]
   for k,(o,gs) in font.tables(old).items():
    for j,g in enumerate(gs):
     if g[0] in font.OLD:proof[o+j*24:o+j*24+24]=new[o+j*24:o+j*24+24]
  assert bytes(proof)==new,name
  assert asset_runs(old)==asset_runs(new)
 # all source-localize aliased pointers, IDs and any bytes outside exact regions are covered by full proof equality.
 assert count==sum(mapping[v]!=v for rs in sources.values() for _,v,_ in rs) and glyphs==216
 assert csv_hashes()==guard;assert report['status']==dict(status) and report['physical_changed']==count and report['glyphs']==glyphs and report['files']==len(patches) and report['bytes']==size
 print('HATA 0',len(manifest),'source FF; unique',len(mapping),'physical',physical,'changed',count,'status',dict(status),'glyphs',glyphs,'patched',len(patches),'bytes',size)
if __name__=='__main__':verify()
