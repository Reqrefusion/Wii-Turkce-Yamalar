"""Editable target-only HOME/startup masks, source physical reference proof."""
from pathlib import Path
import hashlib,json,struct,csv,gzip
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/home_startup'
PLAN=DIR/'plan.json'
OUT=ROOT/'yama/riivolution/R8JPWR/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan():return json.loads(PLAN.read_text(encoding='utf8'))
def read(rec):
 with Image.open(DIR/rec['file']) as im:
  assert im.mode=='L' and list(im.size)==rec['size'];return im.copy()
def glyph(b,ch):
 rec=plan()['rfnt'][sha(b)+':'+str(ord(ch))]
 im=read(rec);assert im.getextrema()[1]<=15
 return np.array(im).tolist(),rec
def label(tpl,text):
 rec=plan()['labels'][sha(tpl)+':'+text];mask=read(rec)
 x,y,X,Y=rec['box'];assert mask.size==(X-x,Y-y)
 assert mask.getextrema()[1]<=rec['max']
 return mask,rec
def startup(kind,key,text,w,h):
 rec=plan()[kind][f'{key}:{w}:{h}'];assert rec['text']==text
 return read(rec)
def prove(kind,key,name,j,source,chunk,rect,excluded):
 x,y,X,Y=rect;rec=plan()[kind][f'{key}:{X-x}:{Y-y}'];ref=next(r for r in rec['references'] if (r['member'],r['chunk'])==(name,j))
 assert ref['source_sha256']==sha(source) and ref['chunk_sha256']==sha(chunk) and ref['box']==list(rect) and ref['excluded']==sorted(map(list,excluded))
def export():
 import home as H,home_dogrula as D,startup_strap as S,startup_warning as W
 DIR.mkdir(parents=True,exist_ok=True);data={k:{} for k in ('rfnt','labels','strap','warning')}
 def add(kind,idx,im,ref,**meta):
  if idx in data[kind]:
   r=data[kind][idx];assert r['pixels_sha256']==sha(im.tobytes()) and all(r[k]==v for k,v in meta.items());r['references'].append(ref);return
  fn=f'{kind}_{len(data[kind]):03d}.png';im.save(DIR/fn);data[kind][idx]={'file':fn,'size':list(im.size),'pixels_sha256':sha(im.tobytes()),'references':[ref],**meta}
 for path,digest in H.inventory().items():
  if not path.endswith('.arc'):continue
  old=(H.SOURCE/path).read_bytes();new=(OUT/path).read_bytes();assert sha(old)==digest;a,b=D.archive(old),D.archive(new)
  specs={r['member']:r for r in H.labels() if r['path']==path}
  for k,q in a.items():
   Q=b[k];name=k.rsplit('/',1)[-1];ref={'member':path,'archive_sha256':digest,'inner':k}
   if q[:4]==b'RFNT' and path.endswith('homeBtn_ENG.arc'):
    f,F=H.gfx.Font(q),H.gfx.Font(Q);f.cmap=H.cmap_correct(q)[0];F.cmap=H.cmap_correct(Q)[0]
    for c,g in F.cmap.items():
     if c in f.cmap:continue
     donor={'ö':'o','ğ':'g','ı':'i','ş':'s'}[chr(c)];dg=f.gid(donor);im=Image.fromarray(np.array(F.matris(g),dtype=np.uint8),'L')
     add('rfnt',sha(q)+':'+str(c),im,ref,source_sha256=sha(q),codepoint=c,gid=g,metrics=list(F.metrik(g)),cell=list(F.hucre(g)),geometry=[F.cw,F.ch,F.baseline,F.sheets,F.tw,F.th],donor=ord(donor),donor_gid=dg,donor_metric=list(f.metrik(dg)),donor_mask_sha256=sha(np.array(f.matris(dg),dtype=np.uint8).tobytes()),max=15)
   elif name in specs:
    r=specs[name];fmt=H.u32(q,24);assert fmt in (0,1);decoder=H.decode if fmt==0 else H.decode8;div=17 if fmt==0 else 1
    s=np.array(decoder(q))//div;t=np.array(decoder(Q))//div;yy,xx=np.where(s!=t);x,y,X,Y=int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)
    add('labels',sha(q)+':'+r['TR'],Image.fromarray(t[y:Y,x:X].astype('uint8'),'L'),ref,source_sha256=sha(q),text=r['TR'],box=[x,y,X,Y],format=fmt,max=15 if fmt==0 else 255,geometry=list(decoder(q).size))
 for kind,M in [('strap',S),('warning',W)]:
  rows={r['key']:r['TR'] for r in csv.DictReader((ROOT/f'ceviri/startup_{kind}.csv').open(encoding='utf8',newline=''))}
  for name,digest in M.HASH.items():
   source=(M.SRC/name).read_bytes();assert sha(source)==digest;packed=name.endswith('.gz');a=gzip.decompress(source) if packed else source;i=12
   previous=(M.DST/name).read_bytes();b=gzip.decompress(previous) if packed else previous;result=bytearray(a)
   n=struct.unpack_from('<I',a,8)[0]
   for j in range(n):
    l=struct.unpack_from('<I',a,i+4)[0];raw=a[i:i+l+8];c=bytearray(raw);w,h=struct.unpack_from('>II' if packed else '<II',c,40 if packed else 24)
    if kind=='strap':
     common=(144,360,704,436) if w==853 else (40,360,600,436)
     side=(376 if j==0 else 400,224,684,272 if j==0 else 324) if w==853 else (272 if j==0 else 296,224,576,272 if j==0 else 324)
     rr=[('common',common,set()),('A' if j==0 else 'B',side,set())];header=152
    else:rr=M.regions(name,j);header=len(c)-((w+7)//8*8)*((h+7)//8*8)//2
    for k,rect,exclude in rr:
     x,y,X,Y=rect;im=(M.render if kind=='strap' else M.mask_for)(k,rows[k],X-x,Y-y,generated=True)
     add(kind,f'{k}:{X-x}:{Y-y}',im,{'member':name,'chunk':j,'source_sha256':digest,'chunk_sha256':sha(raw),'box':list(rect),'excluded':sorted(map(list,exclude)),'geometry':[w,h],'header_sha256':sha(raw[:header])},text=rows[k],max=255)
     if kind=='strap':M.change(c,w,rect,k,rows[k],generated=True)
     else:M.change(c,w,h,header,k,rect,exclude,rows[k],generated=True)
    result[i:i+l+8]=c;i+=l+8
   assert bytes(result)==b and (gzip.compress(result,compresslevel=9,mtime=0) if packed else result)==previous
 PLAN.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print({k:(len(v),sum(len(r['references']) for r in v.values())) for k,v in data.items()})
def strict_rfnt(b):
 assert b[:4]==b'RFNT' and int.from_bytes(b[8:12],'big')==len(b)
 p=16;arr={}
 while p<len(b):
  tag=b[p:p+4];n=int.from_bytes(b[p+4:p+8],'big');assert n>=8 and p+n<=len(b);arr[p+8]=(tag,b[p:p+n]);p+=n
 assert p==len(b) and len(arr)==int.from_bytes(b[14:16],'big')
 finf=next(q for t,q in arr.values() if t==b'FINF');o=struct.unpack_from('>III',finf,16)
 assert arr[o[0]][0]==b'TGLP' and arr[o[1]][0]==b'CWDH';p=o[2];seen=set()
 while p:
  assert p not in seen and arr[p][0]==b'CMAP';seen.add(p);p=int.from_bytes(arr[p][1][16:20],'big')
 assert seen=={p for p,(t,q) in arr.items() if t==b'CMAP'}
def check():
 import home as H,home_dogrula as D,yama_uret as Y
 data=plan()
 assert {k:(len(v),sum(len(r['references']) for r in v.values())) for k,v in data.items()}=={'rfnt':(4,8),'labels':(18,32),'strap':(5,8),'warning':(8,9)}
 for path,digest in H.inventory().items():
  b=(H.SOURCE/path).read_bytes();assert sha(b)==digest
  if not path.endswith('homeBtn_ENG.arc'):continue
  old,new=D.archive(b),D.archive((OUT/path).read_bytes())
  for k,f0 in old.items():
   if f0[:4]!=b'RFNT':continue
   f1=new[k];strict_rfnt(f0);strict_rfnt(f1);f,F=H.gfx.Font(f0),H.gfx.Font(f1);f.cmap=H.cmap_correct(f0)[0];F.cmap=H.cmap_correct(f1)[0]
   for c,g in F.cmap.items():
    if c in f.cmap:continue
    m,r=glyph(f0,chr(c));assert m==F.matris(g) and r['gid']==g and r['metrics']==list(F.metrik(g)) and r['cell']==list(F.hucre(g))
    assert r['donor_gid']==f.gid(chr(r['donor'])) and r['donor_metric']==list(f.metrik(r['donor_gid'])) and r['donor_mask_sha256']==sha(np.array(f.matris(r['donor_gid']),dtype=np.uint8).tobytes())
 # Run normal producer with writes intercepted: every emitted payload must already exist and match.
 expected={p.resolve() for p in OUT.rglob('*') if p.is_file()};seen=set()
 def compare(self,data):
  p=self.resolve();assert p in expected and p.read_bytes()==data,p;seen.add(p);return len(data)
 def mkdir(self,*a,**k):assert self.is_dir(),self
 wb,mk,xml=Path.write_bytes,Path.mkdir,Y.riivolution_xml.uret
 try:
  Path.write_bytes=compare;Path.mkdir=mkdir;Y.riivolution_xml.uret=lambda *a,**k:ROOT/'yama/riivolution/R8JPWR.xml'
  Y.main()
 finally:Path.write_bytes=wb;Path.mkdir=mk;Y.riivolution_xml.uret=xml
 assert expected==seen and len(seen)==159
 print('HOME/STARTUP EDITABLE HATA 0',len(seen),sum(p.stat().st_size for p in seen),'all previous payloads exact; 35 unique masks / 57 physical')
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--check']:check()
 elif sys.argv[1:]==['--export']:export()
 else:raise SystemExit('Use --check or explicit --export (overwrites editable masks).')
