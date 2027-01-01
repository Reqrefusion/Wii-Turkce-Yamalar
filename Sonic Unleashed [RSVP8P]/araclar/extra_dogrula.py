"""Independent extended FCO validation and source-byte preservation."""
import csv,hashlib,json,re,collections,struct,xml.etree.ElementTree as ET
from sonic_one import B,DEFAULT,lz11dec
from dogrula import archive,glyphs,visible
from yama_uret import textwrap_lines
ROOT=B/'yama/riivolution'
from native_index import INDEX_DIR as T
def norm(s):return re.sub(r'\s+',' ',s).strip()
def key(s):return hashlib.sha256(norm(s).encode()).hexdigest()[:20]
def fco_check(d):
 pos=0
 def u():
  nonlocal pos
  v=struct.unpack_from('>I',d,pos)[0];pos+=4;return v
 def string():
  nonlocal pos
  ln=u();x=d[pos:pos+ln].decode('ascii');pos+=(ln+3)&~3;return x
 assert (u(),u())==(4,0);out=[]
 for _ in range(u()):
  group=string();cells=[]
  for _ in range(u()):
   name=string();ids=[u() for _ in range(u())]
   styles=[tuple(u() for _ in range(4)) for _ in range(u())]
   aux=[tuple(u() for _ in range(4)) for _ in range(u())]
   ruby=[]
   for _ in range(u()):
    a,z,n=u(),u(),u();ruby.append((a,z,tuple(u() for _ in range(n))))
   cells.append((name,ids,styles,aux,ruby))
  out.append((group,cells))
 assert pos==len(d)
 return out
def read_catalog():
 out={}
 for p in sorted((B/'ceviri').glob('extra.csv')):
  for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   assert key(r['EN_OCR'])==r['id'] and r['id'] not in out and r['TR'];assert r['scope']!='original' or r['TR']==r['EN_OCR'];out[r['id']]=r
 idx=collections.defaultdict(lambda:collections.defaultdict(dict))
 for r in csv.DictReader((T/'extras_ocr.csv').open(encoding='utf-8-sig',newline='')):
  idx[r['file']][(tuple(filter(None,r['inner'].split('/'))),r['fco'])][int(r['group_idx']),int(r['cell_idx'])]=r
 return out,idx
def walk(a0,b0,pre,idx,cat,manifest,seen,cnt):
 a,b=archive(a0),archive(b0);assert b.order[:len(a.order)]==a.order
 expected_extras=set();changed_names=set()
 for n,d in a.items():
  if d[:4]==b'one.':
   walk(d,b[n],pre+(n,),idx,cat,manifest,seen,cnt);changed_names.add(n)
  if (pre,n) not in idx:continue
  rr=idx[pre,n];ft=n[:-4]+'.fte';g0,g1=fco_check(d),fco_check(b[n]);t0,r0=glyphs(a[ft]);t1,r1=glyphs(b[ft])
  assert t1[:len(t0)]==t0 and r1[:len(r0)]==r0 and len(g0)==len(g1)
  sn='/'.join(pre+(n,));m=manifest.get(sn);mp={int(k):v for k,v in m['glyphs'].items()} if m else {}
  if m:
   assert m['initial']==len(r0) and set(mp)==set(range(len(r0)+10,len(r1)+10))
   assert all(any(c==ch and visible(r1[k-10],t1,b) for k,(_,c) in mp.items()) for ch in 'ÇĞİÖŞÜçğıöşü')
   seen.add(sn)
   for nm,w,h in t1[len(t0):]:expected_extras.add(nm+'.gvr')
  changed=0
  for gi,((gn,c0),(gn2,c1)) in enumerate(zip(g0,g1)):
   assert gn==gn2 and len(c0)==len(c1)
   for ci,(old,new) in enumerate(zip(c0,c1)):
    r=rr.get((gi,ci))
    if not r:assert old==new;continue
    cnt['records']+=1
    cn,ids,st,aux,ruby=old;cn2,ids2,st2,aux2,ruby2=new
    assert cn==cn2==r['cell'] and gn==r['group'] and ','.join(map(str,ids))==r['ids']
    assert [list(x) for x in aux]==json.loads(r['aux']) and ruby==ruby2==[]
    txt=cat[key(r['EN'])]['TR']
    if txt==norm(r['EN']):assert old==new;continue
    assert m is not None
    default=next(v for a,z,t,v in st if t==1)
    tr=''.join('\n' if x==0 else mp[x][1] for x in ids2)
    if aux:
     expected='\n'+txt.strip().replace('\r\n','\n')
     if '\n' not in txt.strip():
      title,warn=txt.split('Uyarı:',1);expected='\n'+title.strip()+'\nUyarı:'+warn.strip()
     br=tr.rfind('\n');assert len([x for x in ids2 if x==0])==2 and tr==expected
     assert aux2==[(0,br,t,v) if a==0 else (br+1,len(ids2)-1,t,v) for a,z,t,v in aux]
     size2=next(v for a,z,t,v in aux if t==1)
     assert all(mp[x][0]==(default if i<=br else size2) for i,x in enumerate(ids2) if x)
    else:
     assert tr==textwrap_lines(norm(txt),r['EN']) and not aux2
     assert all(mp[x][0]==default for x in ids2 if x)
    assert ids2.count(0)==ids.count(0)
    assert [(a,t,v) for a,z,t,v in st]==[(a,t,v) for a,z,t,v in st2] and all(z==len(ids2)-1 for a,z,t,v in st2)
    changed+=1;cnt['changes']+=1
  if changed:assert changed==m['changed'];cnt['sheets']+=1;changed_names.update((n,ft))
  else:assert m is None
 assert set(b)-set(a)==expected_extras
 assert all(b[k]==v for k,v in a.items() if k not in changed_names)
def main():
 cat,idx=read_catalog();cnt=collections.Counter()
 manifest=json.loads((B/'raporlar/extra_glyph_map.json').read_text(encoding='utf8'))
 actual={x.get('disc'):x.get('external') for x in ET.parse(ROOT/'RSVP8P.xml').getroot().findall('.//file') if x.get('disc','').removeprefix('/one_wii_lUS/') in manifest}
 assert actual=={'/one_wii_lUS/'+p:'RSVP8P/files/one_wii_lUS/'+p for p in manifest}
 for p,sub in idx.items():
  raw=(DEFAULT/p).read_bytes();m=manifest.get(p);patched=(ROOT/'RSVP8P/files/one_wii_lUS'/p).read_bytes() if m else raw
  if m:assert hashlib.sha256(raw).hexdigest()==m['source_sha256'] and hashlib.sha256(patched).hexdigest()==m['patch_sha256'];cnt['files']+=1
  seen=set();walk(lz11dec(raw),lz11dec(patched),(),sub,cat,m['sheets'] if m else {},seen,cnt);assert seen==set(m['sheets'] if m else {})
 from sonic_home import validate_home_xml
 validate_home_xml(ROOT)
 from gvr_dogrula import main as verify_graphics
 verify_graphics()
 print('HATA 0; extra',dict(cnt),'unique',len(cat),'independent auxiliary styles, source records, glyphs, XML and non-target data verified.')
if __name__=='__main__':main()

