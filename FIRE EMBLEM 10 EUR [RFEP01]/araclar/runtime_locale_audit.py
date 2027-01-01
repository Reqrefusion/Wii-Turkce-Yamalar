"""Read-only source executable locale routing and source text coverage audit."""
import struct,re,json,collections,hashlib
from pathlib import Path
from cikar import GAME,SOURCE,parse,decode,text_only
DOL=Path.home()/'AppData/Local/Temp/opencode/wii/RFEP01/runtime-audit/DATA/sys/main.dol'
def audit():
 b=DOL.read_bytes();assert hashlib.sha256(b).hexdigest()=='d42f5e8f2e818ca586a3b2826dfdc17f97b75987c63a6f337c5ab4df676da30a'
 # Source DOL virtual address sections; pointer table loaded by two indexed
 # PowerPC instructions in the dialogue and epilogue path code.
 sections=[]
 for i in range(18):
  o,a,s=(struct.unpack_from('>I',b,k+4*i)[0] for k in (0,0x48,0x90))
  if s:sections.append((o,a,s))
 def string(addr):
  o,a,s=next((o,a,s) for o,a,s in sections if a<=addr<a+s);p=o+addr-a
  return b[p:b.index(0,p,o+s)].decode('ascii')
 paths=tuple(string(x) for x in struct.unpack_from('>7I',b,0x385a30))
 ep=tuple(string(x) for x in struct.unpack_from('>7I',b,0x390460))
 assert paths==('mess/%s.m','mess/e_%s.m','mess/d_%s.m','mess/f_%s.m','mess/s_%s.m','mess/i_%s.m','mess/e_%s.m')
 assert ep==('Mess/epilogue.m','Mess/e_epilogue.m','Mess/d_epilogue.m','Mess/f_epilogue.m','Mess/s_epilogue.m','Mess/i_epilogue.m','Mess/e_epilogue.m')
 for p,h in ((0x163934,'3cc08039809a003038c699307c000774386100985400103a80a400087c86002e4cc631824812bd79386100984bef28f1'),(0x163be8,'3cc08039809f003038c699307c000774386100085400103a80a400087c86002e4cc631824812bac5386100084bef2ca5'),(0x253f34,'88031bc83c608039386343607c0007745400103a7c63002e4be02305907f00343c808039')):
  assert b[p:p+len(bytes.fromhex(h))]==bytes.fromhex(h)
 files=SOURCE/'Mess';refs=json.loads((GAME/'ceviri/source_refs.json').read_text(encoding='utf8'))['files']
 assert {x['file'] for x in refs}=={f.name for f in files.glob('e_*.m') if not f.name.startswith('e_n')}
 skipped=records=0
 for f in refs:
  raw=(files/f['file']).read_bytes()
  assert hashlib.sha256(raw).hexdigest()==f['sha']
  keys={bytes.fromhex(k) for k,*_ in f['translated']}
  for key,t,*_ in parse(raw):
   records+=1
   if key in keys:continue
   skipped+=1;s,j=decode(t)
   assert not re.search('[A-Za-z]{2,}',text_only(s)),(f['file'],key)
 c=collections.Counter()
 for f in sorted(files.glob('e_n*.m')):
  c['banks']+=1;a={k:t for k,t,*_ in parse(f.read_bytes())};c['records']+=len(a)
  n=f.with_name(f.name[2:]);e=f.with_name(f.name.replace('e_n','e_c'))
  if n.exists():
   na={k:t for k,t,*_ in parse(n.read_bytes())};c['n keys']+=len(a.keys()&na.keys());c['n identical']+=sum(a[k]==na[k] for k in a.keys()&na.keys());c['n files exact']+=int(n.read_bytes()==f.read_bytes())
  if e.exists():
   en={k:t for k,t,*_ in parse(e.read_bytes())};c['c keys']+=len(a.keys()&en.keys());c['c identical']+=sum(a[k]==en[k] for k in a.keys()&en.keys())
  for k,t in a.items():
   s,j=decode(t)
   assert j or not re.search('[A-Za-z]{2,}',text_only(s)),(f.name,k)
 assert c['banks']==43 and c['records']==1847 and c['n keys']==1847 and c['n identical']==1839 and c['n files exact']==37 and c['c keys']==1842 and c['c identical']==37
 print('HATA 0 | runtime locale indices 1 and 6 same English path; index 0 unprefixed other locale')
 print('English source',len(refs),'banks',records,'records;',skipped,'skips with no ASCII words')
 print('Excluded Japanese alternatives',dict(c))
if __name__=='__main__':audit()
