"""Target-only native 2-bit glyph masks/metrics and HOME I4 assets."""
from pathlib import Path
import hashlib,json,struct,csv
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/font_home'
PLAN=DIR/'plan.json'
OUT=ROOT/'yama/riivolution/ROLP8P/files'
def sha(b):return hashlib.sha256(b).hexdigest()
from functools import lru_cache
@lru_cache(maxsize=1)
def plan():return json.loads(PLAN.read_text(encoding='utf8'))
def read(r):
 with Image.open(DIR/r['file']) as im:
  assert im.mode=='L' and list(im.size)==r['size'] and im.getextrema()[1]<=r['max']
  return im.copy()
def native(inf,bpp,library,gid,code):
 a=plan();r=a['physical'][sha(inf)+':'+sha(bpp)+':'+library.aspect+':'+str(gid)+':'+str(code)]
 m=a['masks'][r['mask']];assert r['source_inf_sha256']==sha(inf) and r['source_bpp_sha256']==sha(bpp)
 return read(m).point(lambda x:x*85),tuple(r['metric'][:2])
def home_glyph(f,ch):
 r=plan()['home'][sha(f)+':'+str(ord(ch))];return np.array(read(r)).tolist(),r
def home_label(q,text):
 r=plan()['labels'][sha(q)+':'+text];return read(r),r
def archive(b):
 assert b[:4]==bytes.fromhex('55aa382d');base=int.from_bytes(b[4:8],'big');n=int.from_bytes(b[base+8:base+12],'big');pool=base+12*n;s=[(n,'')];result={}
 for j in range(1,n):
  while j>=s[-1][0]:s.pop()
  t,o,l=struct.unpack_from('>III',b,base+12*j);p=pool+(t&0xffffff);name=b[p:b.index(0,p)].decode('ascii');key=s[-1][1]+'/'+name
  if t>>24:s.append((l,key))
  else:result[key]=b[o:o+l]
 return result
def donor(lib,ch):
 import font as F
 direct=ord(ch) in lib.store;base=dict(zip('ĞğİıŞş','GgIiSs')).get(ch)
 if direct:codes=[ch];mode='native direct'
 elif base:
  codes=[base]+(['i'] if ch=='İ' else ['Ç' if ch=='Ş' else 'ç'] if ch in 'Şş' else []);mode='native base/mark'
 else:codes=[];mode='historical Arial fallback'
 refs=[]
 for char in codes:
  p,w,h,metric=lib.store[ord(char)];im,_=lib.get(char)
  refs.append({'code':ord(char),'path':p.relative_to(F.SOURCE).as_posix(),'inf_sha256':sha(p.read_bytes()),'bpp_sha256':sha(p.with_suffix('.bpp').read_bytes()),'metric':list(metric),'mask_sha256':sha(im.tobytes())})
 return mode,refs
def export():
 import font as F,home as H,dogrula as D
 from format import sources,SOURCE
 DIR.mkdir(parents=True,exist_ok=True)
 data={k:{} for k in ('masks','physical','home','labels')}
 def add(kind,key,im,maximum,**meta):
  assert key not in data[kind];fn=f'{kind}_{len(data[kind]):03d}.png';im.save(DIR/fn)
  data[kind][key]={'file':fn,'size':list(im.size),'max':maximum,'pixels_sha256':sha(im.tobytes()),**meta}
 lib={a:F.Native(a) for a in ('16_9','4_3')}
 physical=0
 for p in sources():
  rel=p.relative_to(SOURCE).as_posix()[:-3];ip=p.with_suffix('.inf');bp=p.with_suffix('.bpp');a,b=ip.read_bytes(),bp.read_bytes()
  oi,ob=OUT/'message'/(rel+'inf'),OUT/'message'/(rel+'bpp')
  if not oi.exists():continue
  A,B=oi.read_bytes(),ob.read_bytes();w,h,m,r=D.finfo(a);W,Hh,M,R=D.finfo(A);assert w==W
  for c,g in R.items():
   if c in r:continue
   l,rr,x,y=M[g];raw=D.cell(B,W,x,y);mode,refs=donor(lib[p.parent.name],chr(c));key=sha(raw)
   old,metric=lib[p.parent.name].create(chr(c));assert bytes((v+42)//85 for v in old.tobytes())==raw and metric==(l,rr)
   if key not in data['masks']:add('masks',key,Image.frombytes('L',(24,24),raw),3)
   ptr=sha(a)+':'+sha(b)+':'+p.parent.name+':'+str(g)+':'+str(c)
   rec={'source_inf_sha256':sha(a),'source_bpp_sha256':sha(b),'source_geometry':[w,h],'target_geometry':[W,Hh],'aspect':p.parent.name,'codepoint':c,'gid':g,'metric':[l,rr,x,y],'roi':[x-12,y-12,x+12,y+12],'mask':key,'mode':mode,'donors':refs,'paths':[rel+'inf']}
   if ptr in data['physical']:
    assert all(data['physical'][ptr][k]==v for k,v in rec.items() if k!='paths');data['physical'][ptr]['paths'].append(rel+'inf')
   else:data['physical'][ptr]=rec
   physical+=1
 assert physical==632
 old=(H.SOURCE/'homeBtn_ENG.arc').read_bytes();new=(OUT/'hbm/HomeButton2/homeBtn_ENG.arc').read_bytes();a,b=archive(old),archive(new)
 key=next(k for k in a if a[k][:4]==b'RFNT');f,F2=H.gfx.Font(a[key]),H.gfx.Font(b[key]);f.cmap=H.cmap_correct(a[key])[0];F2.cmap=H.cmap_correct(b[key])[0]
 for c,g in F2.cmap.items():
  if c in f.cmap:continue
  donorchar={'ö':'o','ğ':'g','ı':'i','ş':'s'}[chr(c)];dg=f.gid(donorchar);im=Image.fromarray(np.array(F2.matris(g),dtype=np.uint8),'L')
  add('home',sha(a[key])+':'+str(c),im,15,source_sha256=sha(a[key]),member=key,gid=g,metric=list(F2.metrik(g)),cell=list(F2.hucre(g)),donor=ord(donorchar),donor_gid=dg,donor_metric=list(f.metrik(dg)),donor_mask_sha256=sha(np.array(f.matris(dg),dtype=np.uint8).tobytes()))
 labels={r['dosya']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
 for key,q in a.items():
  name=key.rsplit('/',1)[-1]
  if name not in labels:continue
  Q=b[key];s=np.array(H.decode(q))//17;t=np.array(H.decode(Q))//17;yy,xx=np.where(s!=t);x,y,X,Y=int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)
  add('labels',sha(q)+':'+labels[name],Image.fromarray(t[y:Y,x:X].astype('uint8'),'L'),15,source_sha256=sha(q),member=key,geometry=list(H.decode(q).size),box=[x,y,X,Y],text=labels[name])
 PLAN.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:len(v) for k,v in data.items()},'physical',physical)
def strict_rfnt(b):
 assert b[:4]==b'RFNT' and int.from_bytes(b[8:12],'big')==len(b)
 p=16;arr={}
 while p<len(b):
  t=b[p:p+4];n=int.from_bytes(b[p+4:p+8],'big');assert n>=8 and p+n<=len(b);arr[p+8]=(t,b[p:p+n]);p+=n
 assert p==len(b) and len(arr)==int.from_bytes(b[14:16],'big')
 f=next(q for t,q in arr.values() if t==b'FINF');o=struct.unpack_from('>III',f,16);assert arr[o[0]][0]==b'TGLP' and arr[o[1]][0]==b'CWDH';p=o[2];seen=set()
 while p:
  assert p not in seen and arr[p][0]==b'CMAP';seen.add(p);p=int.from_bytes(arr[p][1][16:20],'big')
 assert seen=={p for p,(t,q) in arr.items() if t==b'CMAP'}
def check():
 import font as F,home as H,dogrula as D,yama_uret as Yama,re,collections
 from format import SOURCE,sources,one,records,onepack,replace_text
 a=plan();assert len(a['masks'])==58 and len(a['physical'])==632 and len(a['home'])==4 and len(a['labels'])==14
 lookup,rows=Yama.load();lib={n:F.Native(n) for n in ('16_9','4_3')};verified=set();seen=set();physical=0;mode=collections.Counter()
 manifest=json.loads((ROOT/'yama/manifest.json').read_text(encoding='utf8'));files={r['path']:r for r in manifest['files']}
 def exact(path,old,new):
  if old==new:assert path not in files;return
  rec=files[path];assert rec['source']==sha(old) and rec['output']==sha(new) and new==(OUT/path).read_bytes()
  seen.add(path)
 for p in sources():
  raw=p.read_bytes();ref,d=one(raw);rr=records(ref,d);base='message/'+p.relative_to(SOURCE).as_posix()[:-3]
  exact(base+'one',raw,onepack(raw,replace_text(ref,d,lookup)) if any(lookup[x[-1]]!=x[-1] for x in rr) else raw)
  needed=''.join(sorted(set(''.join(re.sub(r'<[^>]*>','',lookup[x[-1]]) for x in rr))))
  i,b=p.with_suffix('.inf').read_bytes(),p.with_suffix('.bpp').read_bytes();I,B,n=F.patch(i,b,needed,lib[p.parent.name])
  exact(base+'inf',i,I);exact(base+'bpp',b,B)
  w,h,m,r=D.finfo(i);W,Hh,M,R=D.finfo(I);expected=bytearray(b+bytes(len(B)-len(b)))
  for cp,g in R.items():
   if cp in r:continue
   rec=a['physical'][sha(i)+':'+sha(b)+':'+p.parent.name+':'+str(g)+':'+str(cp)]
   assert base.removeprefix('message/')+'inf' in rec['paths'] and rec['metric']==list(M[g]);mask=read(a['masks'][rec['mask']]);pixels=mask.tobytes()
   assert pixels==D.cell(B,W,M[g][2],M[g][3])
   x,y,X,Y=rec['roi'];assert [x,y,X,Y]==[M[g][2]-12,M[g][3]-12,M[g][2]+12,M[g][3]+12]
   for yy in range(y,Y):
    for xx in range(x,X):
     j=(yy*W+xx)//4;k=2*(xx%4);assert expected[j]&(3<<k)==0
     expected[j]|=pixels[(yy-y)*24+xx-x]<<k
   mode[rec['mode']]+=1
   for d in rec['donors']:
    k=(d['path'],d['code'])
    if k in verified:continue
    p0=SOURCE/d['path'];ri,rb=p0.read_bytes(),p0.with_suffix('.bpp').read_bytes();assert sha(ri)==d['inf_sha256'] and sha(rb)==d['bpp_sha256']
    w0,h0,m0,r0=D.finfo(ri);assert d['metric']==list(m0[r0[d['code']]])
    assert sha(bytes(v*85 for v in D.cell(rb,w0,d['metric'][2],d['metric'][3])))==d['mask_sha256'];verified.add(k)
   physical+=1
  assert bytes(expected)==B
 assert physical==632
 for fn in ('home.csv','home_nosave.csv','homeBtn_ENG.arc'):
  old=(H.SOURCE/fn).read_bytes();new=H.archive(old) if fn.endswith('.arc') else H.csv_patch(fn,old);exact('hbm/HomeButton2/'+fn,old,new)
  if not fn.endswith('.arc'):continue
  of,nf=archive(old),archive(new);key=next(k for k in of if of[k][:4]==b'RFNT');of,nf=of[key],nf[key];strict_rfnt(of);strict_rfnt(nf)
  f,z=H.gfx.Font(of),H.gfx.Font(nf);f.cmap=H.cmap_correct(of)[0];z.cmap=H.cmap_correct(nf)[0]
  for c,g in z.cmap.items():
   if c in f.cmap:continue
   m,rec=home_glyph(of,chr(c));assert rec['gid']==g and m==z.matris(g) and rec['metric']==list(z.metrik(g))
   assert rec['donor_gid']==f.gid(chr(rec['donor'])) and rec['donor_metric']==list(f.metrik(rec['donor_gid'])) and rec['donor_mask_sha256']==sha(np.array(f.matris(rec['donor_gid']),dtype=np.uint8).tobytes())
 for M in (Yama.tls_ui,Yama.grade_ci8,Yama.grade_team,Yama.pause_native,Yama.header_native,Yama.competition_native):
  for path,old,new,*_ in M.patches():exact(path,old,new)
 assert seen==set(files) and len(seen)==157
 print('FONT/HOME EDITABLE HATA 0',physical,'native physical glyphs, donor proofs',len(verified),dict(mode),len(seen),'all previous payloads exact',sum(files[k]['size'] for k in seen))
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--check']:check()
 elif sys.argv[1:]==['--export']:export()
 else:raise SystemExit('Use --check or explicit --export (overwrites editable masks).')
