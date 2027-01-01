"""Editable target-only RFNA/HOME glyph data, source native metrics and proof."""
from pathlib import Path
import hashlib,json,struct,csv
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/font_home'
PLAN=DIR/'plan.json'
OUT=ROOT/'yama/riivolution/SX4E01/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan():return json.loads(PLAN.read_text(encoding='utf8'))
def lookup(kind,source,k):
 r=plan()[kind][sha(source)+':'+str(k)]
 with Image.open(DIR/r['file']) as im:
  assert im.mode=='L' and list(im.size)==r['size'] and im.getextrema()[1]<=15
  return im.copy(),r
def rfna(f,g,ch):
 mask,r=lookup('rfna',f.raw,ord(ch));assert r['gid']==g and r['cell']==list(f.loc(g)) and r['geometry']==[f.cw,f.ch,f.fmt,f.w,f.h]
 assert r['donor_gid']==f.m[r['donor']] and r['donor_metric']==list(f.metrics[r['donor_gid']]) and r['donor_mask_sha256']==sha(f.glyph(r['donor_gid']))
 from rfna_font import huff_tree
 sh=f.loc(g)[0];assert r['source_sheet_sha256']==sha(f.origcomp[sh]) and r['huff_tree_sha256']==sha(huff_tree(f.origcomp[sh])[1])
 return mask.tobytes(),tuple(r['metric'])
def home(f,c):
 mask,r=lookup('home',f,c);return mask,r
def label(q,text):
 return lookup('labels',q,text)
def export():
 import rfna_font as F,rfna_dogrula as D,home_menu as H,home_dogrula as HD
 from bdat_codec import SOURCE,u16,u32
 data={k:{} for k in ('rfna','home','labels')};DIR.mkdir(parents=True,exist_ok=True)
 def add(kind,src,k,mask,**meta):
  idx=sha(src)+':'+str(k);assert idx not in data[kind];fn=f'{kind}_{len(data[kind]):03d}.png';mask.save(DIR/fn)
  data[kind][idx]={'file':fn,'source_sha256':sha(src),'size':list(mask.size),'mask_sha256':sha(mask.tobytes()),**meta}
 pkh,fonts=F.font_entries(SOURCE);pkb=(OUT/'font.pkb').read_bytes();D.verify_fonts(SOURCE,pkb,pkh)
 for j,f in enumerate(fonts):
  o=u32(pkh,len(pkh)-20+4*j)*2048;n=u32(pkb,o+8);z=F.Font(pkb[o:o+n])
  for ch in F.TR:
   c=ord(ch)
   if c in f.m:continue
   g=z.m[c];p,m=f.draw(ch);donor=dict(zip(F.TR,'GgIiSsCcOoUu'))[ch];dg=f.m[ord(donor)];sh,x,y=f.loc(g)
   _,tree,code=F.huff_tree(f.origcomp[sh]);assert g in f.free and tuple(m)==z.metrics[g]
   add('rfna',f.raw,c,Image.frombytes('L',(f.cw,f.ch),p),font=j,codepoint=c,gid=g,cell=[sh,x,y],geometry=[f.cw,f.ch,f.fmt,f.w,f.h],metric=list(m),donor=ord(donor),donor_gid=dg,donor_metric=list(f.metrics[dg]),donor_mask_sha256=sha(f.glyph(dg)),source_sheet_sha256=sha(f.origcomp[sh]),huff_tree_sha256=sha(tree),final_mask_sha256=sha(z.glyph(g)),native_sheet_format=f.fmt,groupnames=f.groupnames)
  rebuilt,_=f.patch(generated=True);assert rebuilt==z.raw
 old,new=[H.member((base/H.P).read_bytes(),H.IN) for base in (SOURCE,OUT)];oi,ni=HD.u8(old),HD.u8(new)
 key=next(k for k in oi if k.endswith('.brfnt'));a,b=HD.payload(old,oi[key]),HD.payload(new,ni[key]);fm,mm,inf,fg=HD.parse_rfnt(a);FM,MM,INF,FG=HD.parse_rfnt(b)
 for c in sorted(set(FM)-set(fm)):
  g=FM[c];add('home',a,c,Image.frombytes('L',(INF[0],INF[1]),FG(g)),member=key,gid=g,metrics=list(MM[g]),geometry=list(INF),archive_sha256=sha(old),mode='historical Arial fallback')
 for r in HD.rows(ROOT/'ceviri/home_labels.csv'):
  if r['EN']==r['TR']:continue
  k=r['member'];a,b=HD.payload(old,oi[k]),HD.payload(new,ni[k]);s=np.array(HD.read_i4(a)[0])//17;t=np.array(HD.read_i4(b)[0])//17;yy,xx=np.where(s!=t);x,y,X,Y=int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)
  add('labels',a,r['TR'],Image.fromarray(t[y:Y,x:X].astype('uint8'),'L'),member=k,box=[x,y,X,Y],text=r['TR'],geometry=list(HD.read_i4(a)[0].size),archive_sha256=sha(old))
 PLAN.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:len(v) for k,v in data.items()})
def check():
 from bdat_codec import SOURCE,u32
 import rfna_font as F,rfna_dogrula as D
 from yama_uret import build_assets
 data=plan();assert {k:len(v) for k,v in data.items()}=={'rfna':42,'home':13,'labels':14}
 pkh,fonts=F.font_entries(SOURCE);pkb=(OUT/'font.pkb').read_bytes()
 D.verify_fonts(SOURCE,pkb,pkh)
 for j,f in enumerate(fonts):
  o=u32(pkh,len(pkh)-20+4*j)*2048;n=u32(pkb,o+8);z=F.Font(pkb[o:o+n])
  for c,g in z.m.items():
   if c in f.m:continue
   mask,r=lookup('rfna',f.raw,c);assert r['gid']==g and r['cell']==list(z.loc(g)) and r['metric']==list(z.metrics[g]) and r['final_mask_sha256']==sha(z.glyph(g))
   assert F.huff_tree(f.origcomp[f.loc(g)[0]])[1]==F.huff_tree(z.origcomp[z.loc(g)[0]])[1]
 assets=build_assets(ROOT,SOURCE)
 assert set(assets)=={p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
 for k,p in assets.items():assert p==(OUT/k).read_bytes(),k
 print('FONT/HOME ASSET HATA 0',len(assets),sum(map(len,assets.values())),'all previous files byte exact; 69 editable masks')
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--check']:check()
 elif sys.argv[1:]==['--export']:export()
 else:raise SystemExit('Use --check or explicit --export (overwrites editable masks).')
