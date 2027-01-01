"""RMVE69 read-only source archive, exact XML lexical values and stable native identity."""
from pathlib import Path
import argparse,csv,hashlib,json,re,subprocess,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RMVE69/kaynak/files/data'
OUT=ROOT/'ceviri/kaynak_diller';DISC=Path(r'E:\wbfs\MOH5 [RMVE69]\RMVE69.wbfs');WIT=ROOT.parent/'araclar/wit/wit.exe'
PAT=re.compile(r'<localstring name="([^"]*)"><english value="([^"]*)" /></localstring>')
FIELDS=['disc','ordinal','localstring','name_lexical','EN','value_lexical','canonical_exact']
def sha(b):return hashlib.sha256(b).hexdigest()
def baseline():
 paths=[p for p in (ROOT/'ceviri').glob('*') if p.is_file()]+[p for p in (ROOT/'yama').rglob('*') if p.is_file()]
 return {p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in sorted(paths)}
def collect(src):
 existing=json.loads((ROOT/'ceviri/viv_guard.json').read_text(encoding='utf8'))['viv'];rows=[];spec={};
 with (ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='') as f:canonical={r['EN'] for r in csv.DictReader(f)}
 fst=subprocess.check_output([str(WIT),'FILES',str(DISC),'--psel','DATA']).decode('utf8','replace').splitlines();fst={x[len('./files'):] for x in fst if x.startswith('./files/')}
 for name,old in sorted(existing.items()):
  path='/data/'+name;assert path in fst;b=(src/name).read_bytes();assert sha(b)==old['source_sha256'] and b[:2]==bytes.fromhex('c0fb') and len(b)-28==int.from_bytes(b[9:12],'big') and b[28:30]==bytes.fromhex('fffe')
  payload=b[28:].decode('utf-16-le');assert payload.encode('utf-16-le')==b[28:];root=ET.fromstring(b[28:]);assert root.tag=='document' and root.attrib=={'type':'stringtable'} and len(root)==1 and root[0].tag=='xmlstringtable' and root[0].attrib=={'name':'LevelTable'}
  nodes=list(root[0]);ms=list(PAT.finditer(payload));assert len(nodes)==len(ms) and len({x.attrib['name'] for x in nodes})==len(nodes)
  for i,(n,m) in enumerate(zip(nodes,ms)):
   assert n.tag=='localstring' and list(n.attrib)==['name'] and len(n)==1 and n[0].tag=='english' and list(n[0].attrib)==['value'];assert ET.fromstring(m[0]).attrib==n.attrib and ET.fromstring(m[0])[0].attrib==n[0].attrib
   if i:assert ms[i-1].end()==m.start()
   rows.append(dict(zip(FIELDS,[path,str(i),n.attrib['name'],m[1],n[0].attrib['value'],m[2],'1' if m[2] in canonical else '0'])))
  prefix=payload[:ms[0].start()] if ms else payload;suffix=payload[ms[-1].end():] if ms else ''
  spec[path]={'source_sha256':sha(b),'header_hex':b[:28].hex(),'prefix':prefix,'suffix':suffix,'count':len(ms),'locale_tags':['english'] if ms else []}
 assert len(spec)==19 and len(rows)==1499
 return rows,spec

def reconstruct(rows,spec,src):
 for disc,s in spec.items():
  r=[x for x in rows if x['disc']==disc];assert len(r)==s['count'] and [int(x['ordinal']) for x in r]==list(range(len(r)))
  # Independent exact lexical reconstruction; no XML reserialization.
  parts=[]
  for x in r:
   node='<localstring name="'+x['name_lexical']+'"><english value="'+x['value_lexical']+'" /></localstring>'
   e=ET.fromstring(node);assert e.attrib['name']==x['localstring'] and e[0].attrib['value']==x['EN'];parts.append(node)
  b=bytes.fromhex(s['header_hex'])+(s['prefix']+''.join(parts)+s['suffix']).encode('utf-16-le');assert sha(b)==s['source_sha256'] and b==(src/disc[len('/data/'):]).read_bytes()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--export',action='store_true');a=ap.parse_args();rows,spec=collect(a.source)
 if a.export:
  OUT.mkdir(exist_ok=True);before=baseline()
  with (OUT/'viv_english.csv').open('w',encoding='utf-8-sig',newline='') as f:w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
  (OUT/'viv_manifest.json').write_text(json.dumps({'banks':spec,'unchanged':before},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 m=json.loads((OUT/'viv_manifest.json').read_text(encoding='utf8'));assert m['banks']==spec and m['unchanged']==baseline()
 with (OUT/'viv_english.csv').open(encoding='utf-8-sig',newline='') as f:loaded=list(csv.DictReader(f))
 assert loaded==rows;reconstruct(loaded,m['banks'],a.source)
 print('HATA 0:',len(rows),'physical English values,',len(spec),'FST banks,',sum(not x['count'] for x in spec.values()),'empty; canonical raw matches',sum(x['canonical_exact']=='1' for x in rows),'physical; all 19 source VIV byte exact; canonical/yama/XML',len(m['unchanged']),'SHA exact')
if __name__=='__main__':main()
