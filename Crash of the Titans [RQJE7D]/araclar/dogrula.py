"""Independent comparison of sparse RCF, native Pure3D node tree, original text, textures and glyphs."""
from rcf_codec import *
from crash_home import validate_home,PREFIX
import home_source_dogrula
from font_native import validate_font
from strap_dogrula import verify as verify_strap, REGIONS, name as strap_name
import legal_dogrula as legalcheck
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=G/'yama/riivolution';XML=ROOT/'RQJE7D.xml'
def expected_usa(raw,translations,controls):
 # Enumerate source English vectors independently; pair the explicit U archive
 # with its E sibling, then validate all equal keys and original text variants.
 en={};usa=[]
 for member,o,z,key,t in entries(raw):
  if not member.endswith('.p3d'):continue
  for cid,q,size,total in walk(raw,o,o+z):
   if cid!=0x1800e:continue
   name,lang,hs,offs,txt,_,_=language(raw,q,size)
   if lang=='E':en[(member,name[:-1])]=(tuple(hs),tuple(txt))
   elif lang=='U':usa.append((member,name,tuple(hs),tuple(txt)))
 with (G/'ceviri/locale_u.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 lookup={(int(r['hash']),r['E'],r['U']):r['TR'] for r in rows}
 assert len(lookup)==len(rows)==29 and len(usa)==12
 used=set();by={};phys=0;changed=0;diff=0
 for member,name,hs,txt in usa:
  peer=member if (member,name[:-1]) in en else 'package\\7a8185b0.p3d'
  eh,et=en[(peer,name[:-1])];assert eh==hs
  result=[]
  for key,e,u in zip(hs,et,txt):
   if e!=u:
    k=key,e,u;assert k in lookup;used.add(k);tr=lookup[k];diff+=1
   else:tr=translations[e]
   assert bool(u)==bool(tr) and controls.findall(u)==controls.findall(tr)
   result.append(tr);phys+=1;changed+=u!=tr
  assert len(result)==len(txt)
  by[(member,name)]=(hs,txt,result)
 assert used==set(lookup) and phys==4186 and diff==83
 return by,phys,changed,diff

def compare(src,dst,expected,member,usa):
 """Do not invoke generator: native chunk structure and content compare."""
 cnt=[0,0,0,0,0,0,0]
 def visit(a,b,oa,ea,ob,eb):
  aa=list(chunks(a,oa,ea));bb=list(chunks(b,ob,eb));assert len(aa)==len(bb)
  for (i,p,s,t),(j,q,v,w) in zip(aa,bb):
   assert i==j
   if i==0x1800e:
    x=language(a,p,s);y=language(b,q,v)
    if x[1] not in ('E','U'):assert a[p:p+t]==b[q:q+w];continue
    assert x[:3]==y[:3] and len(x[4])==len(y[4])
    if x[1]=='U':
     hs,txt,tx=usa[(member,x[0])];assert tuple(x[2])==hs and tuple(x[4])==txt and y[4]==tx
     cnt[5]+=len(tx);cnt[6]+=sum(o!=n for o,n in zip(x[4],tx))
    else:
     tx=[expected[z] for z in x[4]];assert y[4]==tx
     cnt[0]+=len(tx);cnt[1]+=sum(o!=n for o,n in zip(x[4],tx))
   elif i==0x22000:cnt[2]+=validate_font(a[p:p+t],b[q:q+w])
   elif i==0x19005 and strap_name(a,p,s) in REGIONS:verify_strap(a,b,p,s,t,q,v,w)
   elif i==0x19005 and legalcheck.name(a,p,s) in legalcheck.SOURCE_HASHES:
    cnt[3]+=1;cnt[4]+=legalcheck.verify(a[p:p+t],b[q:q+w])
   else:
    assert a[p+12:p+s]==b[q+12:q+v],hex(i)
    visit(a,b,p+s,p+t,q+v,q+w)
 visit(src,dst,0,len(src),0,len(dst));return cnt

def verify():
 home_source_dogrula.verify()
 root=ET.parse(XML).getroot();assert root.find('id').get('game')=='RQJE' and root.find('id').get('developer')=='7D' and root.get('root')=='/riivolution';nodes=root.findall('./patch/file');home_nodes={p.get('disc'):p.get('external') for p in nodes if p.get('disc').startswith('/'+PREFIX)};assert len(nodes)==5;validate_home(ROOT,home_nodes);patches=[p for p in nodes if p.get('disc')=='/default.rcf'];assert len(patches)==2
 raw=[]
 for p in patches:
  assert p.get('disc')=='/default.rcf';q=ROOT/p.get('external');assert q.is_file();d=q.read_bytes();assert len(d)==int(p.get('length'),0);raw.append((int(p.get('offset'),0),d,p.get('resize')))
 (zero,index,r),(base,append,r2)=sorted(raw);assert zero==0 and r=='false' and r2=='true'
 with SRC.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
  assert base==(len(b)+2047)//2048*2048;assert len(index)==struct.unpack_from('>I',b,44)[0];original,occ,mem=all_text(b);actual=[]
  for p in sorted((G/'ceviri').glob('metin.csv')):
   with p.open(encoding='utf-8-sig',newline='') as h:actual+=list(csv.DictReader(h))
  assert len(actual)==len(original);mapping={};controls=re.compile(r'[±²³´µ¶·¸¹º»¼½¾®†\r\n]|\([Pp][12]\)')
  for x,y in zip(actual,original):
   assert all(x[k]==y[k] for k in y if k!='TR');assert x['TR'] or not x['EN'];assert controls.findall(x['EN'])==controls.findall(x['TR']); mapping[x['EN']]=x['TR']
  usa,uphysical,uchanged,udiff=expected_usa(b,mapping,controls);names={name for name,*_ in mem}|{m for m,n in usa};ranges=[];tot=[0,0,0,0,0,0,0];changed=[];proof=bytearray(b[:len(index)])
  for name,o,z,key,t in entries(b):
   k,no,nz=struct.unpack_from('>III',index,t);assert k==key
   if name not in names:assert (o,z)==(no,nz);continue
   if (o,z)==(no,nz):d=b[o:o+z]
   else:
    assert no%2048==0 and base<=no<=base+len(append)-nz; d=append[no-base:no-base+nz];ranges.append((no-base,no-base+nz));changed.append(name);struct.pack_into('>II',proof,t+4,no,nz)
   assert len(d)==nz; c=compare(b[o:o+z],d,mapping,name,usa);tot=[i+j for i,j in zip(tot,c)]
  assert bytes(proof)==index;assert tot[0]==len(occ) and tot[1]==sum(mapping[z]!=z for *_,z in occ);assert tot[2]==24 and tot[3]==2 and tot[4]>0 and tot[5]==uphysical and tot[6]==uchanged
  prev=0
  for q,e in sorted(ranges):assert prev<=q and not any(append[prev:q]);prev=e
  assert not any(append[prev:]);print('HATA 0; RCF',len(entries(b)),'entries; unique',len(mapping),'physical E',tot[0],'changed E',tot[1],'physical U',tot[5],'changed U',tot[6],'E/U source variants',udiff,'glyphs',tot[2],'relocated',len(changed),'bytes',len(index)+len(append),'legal copies',tot[3],'legal changed DXT1 blocks',tot[4])
if __name__=='__main__':verify()
