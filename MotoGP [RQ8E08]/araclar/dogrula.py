
"""Independent validation of native string keys, source coverage, font and all untouched archive members."""
from format import *
from pathlib import Path
import argparse,csv,hashlib,struct,xml.etree.ElementTree as ET
def fst_paths(data):
 count=struct.unpack_from('>I',data,8)[0];base=count*12;stack=[(count,'')];paths=set()
 for i in range(1,count):
  while i>=stack[-1][0]:stack.pop()
  word,off,size=struct.unpack_from('>III',data,i*12)
  j=base+(word&0xffffff);name=data[j:data.index(0,j)].decode('ascii')
  path=stack[-1][1]+'/'+name
  if word>>24:stack.append((size,path))
  else:paths.add(path)
 return paths
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=S);args=ap.parse_args()
 src=(args.source/'files/MENU.MIX').read_bytes()
 dst=(ROOT/'yama/riivolution/RQ8E08/files/MENU.MIX').read_bytes()
 orig=archive(src);new=archive(dst)
 assert len(orig)==len(new)==4442
 assert repack(src,{})==src
 assert all(a[:2]==b[:2] for a,b in zip(orig,new))
 eligible=dict(list(english(orig))+list(fallback(orig))+list(common_extra(orig)))
 # Independently enumerate exact guarded native ranges; verify both endian copies.
 ext=json.loads((ROOT/'ceviri/common_extra_sources.json').read_text(encoding='utf-8'));assert hashlib.sha256(src).hexdigest()==ext['source_sha256']
 extras={x['index']:x for x in ext['banks']}; assert len(extras)==336
 base=set(dict(english(orig)))|set(dict(fallback(orig)));assert not base&set(extras)
 actual={i for i,(_,_,d) in enumerate(orig) if i not in base and endian(d) and any(lo<=i<=hi for lo,hi in ((748,749),(1672,1688),(2149,2542),(3006,3037)))};assert actual==set(extras)
 oldpairs=collections.defaultdict(collections.Counter);newpairs=collections.defaultdict(collections.Counter)
 for i,x in extras.items():
  n,m,d=orig[i];assert n.hex()==x['name'] and m.hex()==x['meta'] and hashlib.sha256(d).hexdigest()==x['sha256']
  oldpairs[repr(parse(d))][endian(d)]+=1;newpairs[repr(parse(new[i][2]))][endian(new[i][2])]+=1
 assert all(x['>']==x['<'] for x in oldpairs.values()) and all(x['>']==x['<'] for x in newpairs.values())
 rows=[]
 for f in [ROOT/'ceviri/metin.csv']:rows.extend(csv.DictReader(f.open(encoding='utf-8-sig')))
 expected={}
 # Independent original source metadata check: explicit English inventory first,
 # then only previously unseen fallback texts in their native order.
 refs={}
 for i,rr in english(orig):
  for key,ss in rr:
   for h,s in enumerate(ss):
    if s.strip():refs.setdefault(s,[]).append((i,key,h))
 fallback_refs={}
 for i,rr in fallback(orig):
  for key,ss in rr:
   for h,s in enumerate(ss):
    if s.strip() and s not in refs:fallback_refs.setdefault(s,[]).append((i,key,h))
 extra_refs={}
 for i,rr in common_extra(orig):
  for key,ss in rr:
   for h,s in enumerate(ss):
    if s.strip() and s not in refs and s not in fallback_refs:extra_refs.setdefault(s,[]).append((i,key,h))
 assert len(extra_refs)==60
 inventory=list(refs)+list(fallback_refs)+list(extra_refs)
 assert len(inventory)==len(rows)
 assert sorted(int(r['id']) for r in rows)==list(range(len(rows)))
 for r in rows:
  s=r['EN'];rr=(refs if s in refs else fallback_refs if s in fallback_refs else extra_refs)[s];i,key,h=rr[0]
  assert inventory[int(r['id'])]==s and int(r['adet'])==len(rr) and r['ornek']==f'{i}:{key:08x}:{h}',r['id']
 for r in rows:
  assert r['EN'] not in expected and r['TR'].strip() and controls(r['TR'])==controls(r['EN'])
  expected[r['EN']]=r['TR']
 assert set(expected)=={s for records in eligible.values() for _,ss in records for s in ss if s.strip()}
 alluses=changeduses=translated_count=0
 for i,old in eligible.items():
  real=parse(new[i][2])
  assert [key for key,ss in real]==[key for key,ss in old],i
  assert [len(ss) for _,ss in real]==[len(ss) for _,ss in old],i
  for (key,a),(_,b) in zip(old,real):
   for s,t in zip(a,b):
    assert t==expected.get(s,s),(i,key,s,t)
    if s.strip():alluses+=1
    if s!=t:changeduses+=1
  translated_count+=new[i][2]!=orig[i][2]
 from font_native import verify_fonts,patch_fonts
 font_ids=set(patch_fonts(orig))
 verify_fonts(orig,new)
 assert not font_ids&set(eligible)
 for i,(a,b) in enumerate(zip(orig,new)):
  if i not in eligible and i not in font_ids: assert a[2]==b[2],i
 # Native glyph metrics intersection must support all newly occurring Turkish characters.
 metric_sets=[]
 for i,(_,_,d) in enumerate(new):
  if d.startswith(b'METRICS1'):
   metric_sets.append({int(m.group(1)) for m in re.finditer(rb'(?m)^([0-9]+) [0-9]+ [0-9]+ [0-9]+ [0-9]+ ',d)})
 assert len(metric_sets)==7
 for r in rows:
  added={ord(c) for c in set(r['TR'])-set(r['EN']) if not c.isspace()}
  assert all(added<=x for x in metric_sets),(r['id'],added)
 for code in map(ord,'ğĞıİşŞçÇöÖüÜ'):
  assert all(code in x for x in metric_sets),code
 fst=fst_paths((args.source/'sys/fst.bin').read_bytes());xml=ET.parse(ROOT/'yama/riivolution/RQ8E08.xml').getroot()
 assert xml.find('id').get('game')=='RQ8E'
 from home_dogrula import validate_home
 validate_home(xml)
 from strap_dogrula import validate_strap
 validate_strap(xml)
 files=xml.findall('.//file');assert len(files)==9
 for x in files:assert x.get('disc') in fst and (ROOT/'yama/riivolution'/x.get('external')).is_file()
 print('HATA 0',len(rows),'benzersiz',alluses,'native uses',changeduses,'değişen kullanımlar',translated_count,'metin üyesi',len(font_ids),'font üyesi',len(dst),'bytes',hashlib.sha256(dst).hexdigest())
if __name__=='__main__':main()

