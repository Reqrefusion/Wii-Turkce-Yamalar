"""Independent native story validation: source ids, labels, XML and all bytes."""
import csv,json,re,hashlib,collections,xml.etree.ElementTree as ET
from pathlib import Path
from sonic_one import DEFAULT,B,lz11dec
from dogrula import archive,sheet,glyphs,visible
from yama_uret import textwrap_lines
ROOT=B/'yama/riivolution'
from native_index import INDEX_DIR as T
def norm(s):return re.sub(r'\s+',' ',s).strip()
def key(s):return hashlib.sha256(norm(s).encode()).hexdigest()[:20]
def load():
 cat={}
 for p in sorted((B/'ceviri').glob('story.csv')):
  for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   assert key(r['EN_OCR'])==r['id'] and r['id'] not in cat and r['TR'];assert r['scope']!='original' or r['TR']==r['EN_OCR']
   cat[r['id']]=r
 idx=collections.defaultdict(lambda:collections.defaultdict(list))
 for r in csv.DictReader((T/'story_ocr.csv').open(encoding='utf-8-sig',newline='')):
  idx[r['file']][(tuple(filter(None,r['inner'].split('/'))),r['fco'])].append(r)
 return idx,cat
def walk(src,patched,prefix,idx,cat,manifest,cnt,seen):
 a=archive(src);b=archive(patched);assert set(a)<=set(b) and b.order[:len(a.order)]==a.order
 expected_extras=set();changed_names=set()
 for n,d in a.items():
  if d[:4]==b'one.':
   walk(d,b[n],prefix+(n,),idx,cat,manifest,cnt,seen);changed_names.add(n)
  if (prefix,n) not in idx:continue
  rr=idx[prefix,n];f=n[:-4]+'.fte';gn=sheet(d);nn=sheet(b[n]);assert len(gn)==len(nn)
  t0,g0=glyphs(a[f]);t1,g1=glyphs(b[f]);assert t0==t1[:len(t0)] and g0==g1[:len(g0)]
  sn='/'.join(prefix+(n,));m=manifest.get(sn);changed=0
  mp={int(k):(v[0],v[1]) for k,v in m['glyphs'].items()} if m else {}
  if m:
   assert m['initial']==len(g0) and set(mp)==set(range(len(g0)+10,len(g1)+10))
   assert all(any(c==ch and visible(g1[k-10],t1,b) for k,(_,c) in mp.items()) for ch in 'ÇĞİÖŞÜçğıöşü')
   for name,w,h in t1[len(t0):]:expected_extras.add(name+'.gvr')
   seen.add(sn)
  i=0
  for gi,((grp,cells),(grp2,cells2)) in enumerate(zip(gn,nn)):
   assert grp==grp2 and len(cells)==len(cells2)
   for ci,((cn,ids,st),(cn2,ids2,st2)) in enumerate(zip(cells,cells2)):
    r=rr[i];i+=1;cnt['records']+=1
    assert (r['group'],r['cell'],int(r['group_idx']),int(r['cell_idx']))==(grp,cn,gi,ci) and cn==cn2 and r['ids']==','.join(map(str,ids))
    en=norm(r['EN'])
    if not en or cat[key(en)]['TR']==en:
     assert ids==ids2 and st==st2
     continue
    assert m is not None
    tr=textwrap_lines(norm(cat[key(en)]['TR']),r['EN'])
    size=next(v for a,z,k,v in st if k==1)
    text=''.join('\n' if x==0 else mp[x][1] for x in ids2)
    assert text==tr and ids2.count(0)==ids.count(0) and all(mp[x][0]==size for x in ids2 if x>=10)
    assert [(a,k,v) for a,z,k,v in st]==[(a,k,v) for a,z,k,v in st2] and all(z==len(ids2)-1 for a,z,k,v in st2)
    changed+=1;cnt['changes']+=1
  assert i==len(rr)
  if changed:
   assert changed==m['changed'];changed_names.update([n,f]);cnt['sheets']+=1
  else:assert m is None
 assert set(b)-set(a)==expected_extras
 assert all(b[k]==v for k,v in a.items() if k not in changed_names)
def main():
 idx,cat=load();manifest=json.loads((B/'raporlar/story_glyph_map.json').read_text(encoding='utf8'));cnt=collections.Counter()
 xp=ET.parse(ROOT/'RSVP8P.xml').getroot();actual={x.get('disc'):x.get('external') for x in xp.findall('.//file') if x.get('disc','').removeprefix('/one_wii_lUS/') in manifest}
 assert actual=={'/one_wii_lUS/'+p:'RSVP8P/files/one_wii_lUS/'+p for p in manifest}
 for path,r in idx.items():
  src=(DEFAULT/path).read_bytes();m=manifest.get(path);p=ROOT/'RSVP8P/files/one_wii_lUS'/path
  if m:
   d=p.read_bytes();assert hashlib.sha256(src).hexdigest()==m['source_sha256'] and hashlib.sha256(d).hexdigest()==m['patch_sha256']
  else:d=src
  seen=set();walk(lz11dec(src),lz11dec(d),(),r,cat,m['sheets'] if m else {},cnt,seen)
  assert seen==set(m['sheets'] if m else {})
  if m:cnt['files']+=1
 print('HATA 0; story',dict(cnt),'unique',len(cat),'12 Turkish glyphs / sheet; unchanged data, source IDs, style ranges and actual FST XML verified.')
if __name__=='__main__':main()

