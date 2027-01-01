"""Actual native DefineFont3 vector SHAPE records and DefineEditText field provenance."""
import json,hashlib,struct
from pathlib import Path
from functools import lru_cache
from big_font import font,CHARS
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/gfx_native';PLAN=BASE/'plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def inventory():
 import big_native as B,yama_uret as Y
 a=(Y.SOURCE/'files/WD_bin_wii.bf').read_bytes();b=(ROOT/'yama/riivolution/SDNP41/files/WD_bin_wii.bf').read_bytes()
 old=B.flash(B.big(a)[1][2][1])[1];new=B.flash(B.big(b)[1][2][1])[1]
 return old,new
def export():
 import big_native as B
 BASE.mkdir(parents=True,exist_ok=True);a,b=inventory();r={'fonts':{},'labels':{}}
 d={font(z)[1]:z for k,z,_,_ in B.gfx_clip(a[1][2])[1] if k==75}
 j={font(z)[1]:z for k,z,_,_ in B.gfx_clip(b[0][2])[1] if k==75}
 for k,z,frame,wide in B.gfx_clip(a[0][2])[1]:
  if k!=75:continue
  h,name,m,g,ker=font(z);dh,dn,dm,dg,dk=font(d[name]);nh,nn,nm,ng,nk=font(j[name]);assert m==dm==nm and not ker and not dk and not nk and all(ng[c]==v for c,v in g.items())
  rr=[]
  for c in sorted(set(map(ord,CHARS))-g.keys()):
   sh,adv,box=ng[c];assert (sh,adv,box)==dg[c];fn=f'{name.rstrip(bytes([0])).decode()}_{c:04x}.shape';(BASE/fn).write_bytes(sh)
   rr.append(dict(code=c,shape=fn,shape_sha=sha(sh),advance=adv.hex(),bounds=box.hex()))
  r['fonts'][name.hex()]=dict(source_tag_sha=sha(z),donor_tag_sha=sha(d[name]),target_tag_sha=sha(j[name]),name=name.rstrip(bytes([0])).decode(),source_count=len(g),metrics=m.hex(),glyphs=rr)
 groups=B.label_rows(ROOT)
 for i,(name,rec,v) in enumerate(a):
  if name not in groups:continue
  tags=B.gfx_clip(v)[1];ntags=B.gfx_clip(b[i][2])[1];assert len(tags)==len(ntags)
  for (k,z,_,wide),(nk,nz,_,nw) in zip(tags,ntags):
   assert k==nk
   c=int.from_bytes(z[:2],'little') if k==37 else -1
   if c not in groups[name]:continue
   row=groups[name][c];off,t=B.initial(z);new_off,new_t=B.initial(nz);assert off==new_off and z[:off]==nz[:off] and row['EN']==t and row['TR']==new_t
   r['labels'][f'{name}:{c}']=dict(source_clip_sha=sha(v),source_tag_sha=sha(z),target_tag_sha=sha(nz),prefix_hex=z[:off].hex(),source_utf8=z[off:].hex(),original_translation_utf8=nz[off:].hex(),wide=wide)
 PLAN.write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8')
def glyphs(z,donor,check=False):
 h,name,m,g,ker=font(z);M,G,Ker=donor[name];r=read()['fonts'][name.hex()]
 assert sha(z)==r['source_tag_sha'] and m.hex()==r['metrics'] and m==M and all(G[c]==v for c,v in g.items()) and not ker and not Ker and len(g)==r['source_count']
 out={}
 for q in r['glyphs']:
  c=q['code'];shape=(BASE/q['shape']).read_bytes();adv=bytes.fromhex(q['advance']);box=bytes.fromhex(q['bounds'])
  assert G[c][1:]==(adv,box) and len(shape)>0
  if check:assert sha(shape)==q['shape_sha'] and (shape,adv,box)==G[c]
  out[c]=(shape,adv,box)
 assert set(out)==set(map(ord,CHARS))-g.keys()
 return out
def label(name,c,z,row,check=False):
 import big_native as B
 r=read()['labels'][f'{name}:{c}'];off,t=B.initial(z)
 assert sha(z)==r['source_tag_sha'] and z[:off].hex()==r['prefix_hex'] and z[off:].hex()==r['source_utf8'] and t==row['EN']
 new=z[:off]+row['TR'].encode('utf8')+b'\0'
 if check:assert sha(new)==r['target_tag_sha'] and new[off:].hex()==r['original_translation_utf8']
 return new
def verify():
 import big_native as B
 a,b=inventory();d={};source_tags={}
 for k,z,frame,w in B.gfx_clip(a[1][2])[1]:
  if k==75:
   h,n,m,g,ker=font(z);d[n]=(m,g,ker);assert sha(z)==read()['fonts'][n.hex()]['donor_tag_sha']
 target={font(z)[1]:z for k,z,_,_ in B.gfx_clip(b[0][2])[1] if k==75}
 for k,z,_,_ in B.gfx_clip(a[0][2])[1]:
  if k!=75:continue
  h,name,m,g,ker=font(z);g.update(glyphs(z,d,True));g=dict(sorted(g.items()))
  from big_font import packfont
  assert packfont(h,m,g,ker)==target[name]
 groups=B.label_rows(ROOT);n=0
 for i,(name,rec,v) in enumerate(a):
  if name not in groups:continue
  for k,z,_,w in B.gfx_clip(v)[1]:
   c=int.from_bytes(z[:2],'little') if k==37 else -1
   if c in groups[name]:label(name,c,z,groups[name][c],True);n+=1
 assert n==len(read()['labels'])
 print('VECTOR ASSET HATA 0',sum(len(r['glyphs']) for r in read()['fonts'].values()),'native shapes',n,'native label fields')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
