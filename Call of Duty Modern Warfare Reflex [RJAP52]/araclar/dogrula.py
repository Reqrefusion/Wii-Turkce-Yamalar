"""Original/native structure comparison without generator. Exact byte offsets and byte budget; alias pointers untouched."""
from ff_codec import *
import font_native as font
import xml.etree.ElementTree as ET
ROOT=G/'yama/riivolution';MAN=G/'ceviri/manifest.json'
MODES={'code_post_gfx.ff','code_post_gfx_mp.ff'}
def csv_hashes():
 return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ((G/'ceviri')/'metin.csv',)}
def verify():
 guard=csv_hashes();report=json.loads((G/'raporlar/yerel_durum.json').read_text(encoding='utf8')); assert report['csv_sha256']==guard
 manifest=json.loads(MAN.read_text(encoding='utf8'));root=ET.parse(ROOT/'RJAP52.xml').getroot();assert root.get('root')=='/riivolution';i=root.find('id');assert i.get('game')+i.get('developer')=='RJAP52';mapping={};expectedrows=[]
 inventory=json.loads((G/'raporlar/source_inventory.json').read_text(encoding='utf8'))
 fst=(G.parent/'raporlar/dosya-listeleri/RJAP52.txt').read_text(encoding='utf-8-sig').splitlines()
 fstff={r.strip().removeprefix('DATA/files/english/') for r in fst if r.strip().startswith('DATA/files/english/') and r.strip().endswith('.ff')}
 assert fstff==set(inventory) and len(fstff)==51
 assert set(manifest)=={k for k,m in inventory.items() if m['type23_count']} and len(manifest)==26
 assert sum(m['type23_count'] for m in inventory.values())==13752
 actualfiles={q.name for q in SRC.glob('*.ff')};assert set(manifest)<=actualfiles<=fstff
 for k in actualfiles-set(manifest):
  b=(SRC/k).read_bytes();assert hashlib.sha256(b).hexdigest()==inventory[k]['sha256'] and not asset_runs(unpack(b))[1]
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
   n=encode(t);assert CTR.findall(r['EN'])==CTR.findall(t) and 0<len(n)<=len(old) and not any(chr(c) in t for c in font.OLD)
  except Exception:status['fallback']+=1;mapping[old]=old;continue
  mapping[old]=n+b' '*(len(old)-len(n));status['translated']+=1
 patches={};size=0;strap_nodes={}
 for f in root.findall('./patch/file'):
  disc=f.get('disc');
  if disc.startswith('/hbm/'):continue
  if disc.startswith('/images/'):
   assert disc not in strap_nodes;strap_nodes[disc]=f.get('external');continue
  name=disc.removeprefix('/english/');assert disc=='/english/'+name and name in sources and '/' not in name;assert f.get('external')=='RJAP52/files/english/'+name;q=ROOT/f.get('external');assert name not in patches and q.is_file();patches[name]=q;size+=q.stat().st_size
 assert {p.name for p in (ROOT/'RJAP52/files/english').glob('*.ff')}==set(patches)
 import strap_dogrula
 strap_dogrula.verify_all(ROOT/'RJAP52/files',strap_nodes,fst)
 import home_dogrula
 home_dogrula.validate_home(root)
 assert all('DATA/files'+x.get('disc') in fst for x in root.findall('./patch/file') if x.get('disc','').startswith('/hbm/'))
 count=0;glyphs=0
 for name,rs in sources.items():
  changed=[(vo,v,mapping[v]) for vo,v,k in rs if mapping[v]!=v];count+=len(changed)
  if not changed and name not in MODES:assert name not in patches;continue
  assert name in patches;old=unpack((SRC/name).read_bytes());new=unpack(patches[name].read_bytes());assert len(old)==len(new);proof=bytearray(old)
  for o,v,n in changed:assert old[o:o+len(v)]==v and new[o:o+len(v)]==n;proof[o:o+len(n)]=n
  if name in MODES:
   glyphs+=font.validate(old,new);q,_=font.getatlas(old);proof[q:q+font.ATLAS_BYTES]=new[q:q+font.ATLAS_BYTES]
   for k,(o,gs) in font.tables(old).items():
    for j,g in enumerate(gs):
     if g[0] in font.OLD:proof[o+j*24:o+j*24+24]=new[o+j*24:o+j*24+24]
  assert bytes(proof)==new,name
  assert asset_runs(old)==asset_runs(new)
 # all source-localize aliased pointers, IDs and any bytes outside exact regions are covered by full proof equality.
 assert count==sum(mapping[v]!=v for rs in sources.values() for _,v,_ in rs) and glyphs==144
 assert csv_hashes()==guard;assert report['status']==dict(status) and report['physical_changed']==count and report['glyphs']==glyphs and report['files']==len(patches) and report['bytes']==size
 print('HATA 0',len(manifest),'source FF; unique',len(mapping),'physical',physical,'changed',count,'status',dict(status),'glyphs',glyphs,'patched',len(patches),'bytes',size)
if __name__=='__main__':verify()
