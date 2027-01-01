"""Preserve the independent U English bank and its 29 source variants."""
from rcf_codec import G,entries,walk,language
import csv
def u_mapping(b,mapping,ctl):
 e={};u={}
 for member,o,z,*_ in entries(b):
  if not member.endswith('.p3d'):continue
  for cid,p,s,t in walk(b,o,o+z):
   if cid!=0x1800e:continue
   name,lang,hs,offs,texts,_,_=language(b,p,s)
   if lang not in ('E','U'):continue
   dest=e if lang=='E' else u
   key=(member,name[:-1]);assert key not in dest
   dest[key]=hs,texts
 with (G/'ceviri/locale_u.csv').open(encoding='utf-8-sig',newline='') as f:
  rows=list(csv.DictReader(f))
 variants={(int(r['hash']),r['E'],r['U']):r['TR'] for r in rows}
 assert len(variants)==len(rows)==29
 used=set();out={};count=changed=0
 for (member,bank),(hashes,texts) in u.items():
  # Source-confirmed US/UK standalone in-game banks, identical key vectors.
  origin=(member,bank) if (member,bank) in e else (member.replace('7a88cba0','7a8185b0'),bank)
  assert origin in e
  eh,et=e[origin];assert hashes==eh
  for i,(h,en,us) in enumerate(zip(hashes,et,texts)):
   if en==us:tr=mapping[en]
   else:
    key=h,en,us;tr=variants[key];used.add(key)
   assert bool(us)==bool(tr) and ctl.findall(us)==ctl.findall(tr)
   out[(member,bank+'U',i)]=(us,tr)
   count+=1;changed+=us!=tr
 assert used==set(variants) and count==4186
 return out,set(m for m,n,i in out),count,changed
