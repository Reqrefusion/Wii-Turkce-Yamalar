"""Editable native target-only glyph/label assets; no original atlas is stored."""
from pathlib import Path
import hashlib,json
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/native'
PLAN=DIR/'plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan():return json.loads(PLAN.read_text(encoding='utf8'))
def lookup(kind,source,key):
 return plan()[kind][sha(source)+':'+str(key)]
def mask(rec):
 with Image.open(DIR/rec['file']) as im:
  assert im.mode=='L' and list(im.size)==rec['size']
  a=np.array(im)
 assert a.max()<=rec['max']
 return a
def bitmap(q,s,c):
 r=lookup('bitmap',q+s,ord(c));assert r['surface_sha256']==sha(s)
 return mask(r),r
def vector(q,c):
 import cfx_font as C
 r=lookup('vector',q,ord(c))
 d=json.loads((DIR/r['file']).read_text(encoding='utf8'));raw=bytes.fromhex(d['native_shape_hex'])
 # Preserve native encoding byte-exact; edited contours re-encode only this glyph.
 if json.loads(json.dumps(C.shape_read(raw)[0]))!=d['contours']:raw=C.shape_write(d['contours'])
 assert C.shape_read(raw)[0]
 return raw,int(d['advance']),bytes.fromhex(d['bounds_hex'])
def home_glyph(f,c):
 r=lookup('home_glyph',f,c);return mask(r),r
def label(q,text):
 r=lookup('label',q,text);return mask(r),r
def region(kind,q,row):
 r=lookup(kind,q,row['TR']);assert r['box']==[int(row[k]) for k in ('x0','y0','x1','y1')]
 if kind=='legal':hdr=192
 else:
  import startup_native as S
  hdr=S.layout(q)[3]
 assert sha(q[:hdr])==r['palette_header_sha256']
 return mask(r),r
def export():
 from res_codec import SOURCE
 import cfx_font as C,res_font as R,home_menu as H,home_dogrula as D,legal_native as L,startup_native as S
 out=ROOT/'yama/riivolution/SKUP78/files'
 data={k:{} for k in ('bitmap','vector','home_glyph','label','legal','startup')}
 DIR.mkdir(parents=True,exist_ok=True)
 def add(kind,source,key,arr=None,**meta):
  rec={'source_sha256':sha(source),**meta};idx=rec['source_sha256']+':'+str(key)
  if arr is not None:
   a=np.asarray(arr,dtype='uint8');rec['size']=[a.shape[1],a.shape[0]];rec['max']=int(meta['max']);rec['pixels_sha256']=sha(a.tobytes())
   fn=f'{kind}_{len(data[kind]):03d}.png';rec['file']=fn
   if idx in data[kind]:
    prev=data[kind][idx];assert all(prev[k]==v for k,v in rec.items() if k not in ('file','archive','member'));prev.setdefault('copies',[]).append({k:rec[k] for k in ('archive','member') if k in rec});return
   Image.fromarray(a,'L').save(DIR/fn)
  assert idx not in data[kind];data[kind][idx]=rec
 for name in ('fonts_embedded.res','interface.res'):
  orig=(SOURCE/name).read_bytes();new=(out/name).read_bytes();a=R.parse_generic(orig)[2];b=R.parse_generic(new)[2]
  for fi in ([3,5] if name=='fonts_embedded.res' else [4]):
   q,s=a[fi][6],a[fi-1][6];Q,T=b[fi][6],b[fi-1][6];g,G=R.glyphs(q),R.glyphs(Q);v=R.decode(T)
   for c,base in zip('ĞİŞğış','GISgis'):
    code=ord(c);x,y,X,Y=R.box(G[code]);add('bitmap',q+s,code,v[y:Y,x:X],font_sha256=sha(q),archive=name,member=fi,surface_sha256=sha(s),box=[x,y,X,Y],donor=ord(base),donor_record_hex=g[ord(base)].hex(),native_record_hex=G[code].hex(),max=int(R.decode(s).max()),palette_header_sha256=sha(s[8:96]))
 donor={}
 for t,q in C.read_cfx((SOURCE/'scaleform/fonts_eng_p.gfx').read_bytes())[1]:
  if t==75:donor[C.parse_font(q)[3]]=q
 for name in ('fonts_eng_ptemp.gfx','gfxfontlib.gfx'):
  p='scaleform/'+name;raw=(SOURCE/p).read_bytes();z=(out/p).read_bytes()
  for (t,q),(T,Q) in zip(C.read_cfx(raw)[1],C.read_cfx(z)[1]):
   if t!=75:continue
   f,F=C.parse_font(q),C.parse_font(Q)
   for c,base in zip(C.TR,C.BASE):
    if ord(c) in f[5]:continue
    v=F[5][ord(c)];actual=C.shape_read(v[0])[0];d=donor.get(f[3]);dval=C.parse_font(d)[5][ord(c)] if d else f[5][ord(base)]
    fn=f'vector_{len(data["vector"]):03d}.json'
    (DIR/fn).write_text(json.dumps({'native_shape_hex':v[0].hex(),'contours':actual,'advance':v[1],'bounds_hex':v[2].hex()},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    add('vector',q,ord(c),file=fn,archive=p,font_id=f[0],font_name=f[3].decode('ascii').rstrip(chr(0)),donor_code=ord(c) if d else ord(base),donor_font_sha256=sha(d or q),donor_shape_sha256=sha(dval[0]),donor_advance=dval[1],donor_bounds_hex=dval[2].hex(),shape_sha256=sha(v[0]),mode='native copy' if d else 'native outline plus diacritic')
 a,b=[H.unwrap(R.parse_generic((base/'wiihomebutton_eng.res').read_bytes())[2][2][6]) for base in (SOURCE,out)]
 ai,bi=H.u8_entries(a),H.u8_entries(b)
 for row in H.home_rows(ROOT):pass
 import csv
 for r in csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline='')):
  if r['TR']==r['EN']:continue
  _,o,n=ai[r['member']];_,O,N=bi[r['member']];q=a[o:o+n];Q=b[O:O+N]
  x=np.asarray(H.tpl_mask(q)[0])//17;y=np.asarray(H.tpl_mask(Q)[0])//17
  yy,xx=np.where(x!=y);X,Y,XX,YY=int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)
  add('label',q,r['TR'],y[Y:YY,X:XX],member=r['member'],box=[X,Y,XX,YY],max=15,texture_size=list(H.tpl_mask(q)[0].size))
 key=next(k for k in ai if k.endswith('.brfnt'));_,o,n=ai[key];_,O,N=bi[key];f,F=a[o:o+n],b[O:O+N];old,om,oi,og=D.parse_rfnt(f);new,nm,ni,ng=D.parse_rfnt(F)
 for c in sorted(set(new)-set(old)):
  g=new[c];add('home_glyph',f,c,np.frombuffer(ng(g),dtype='uint8').reshape(ni[1],ni[0]),member=key,gid=g,metrics=list(nm[g]),geometry=list(ni),max=15,mode='Arial historical fallback')
 for kind,source,path,rr in [('legal',L.SOURCE,L.PATH,L.spec_rows()),('startup',S.SOURCE,S.PATH,S.rows())]:
  a,b=source.read_bytes(),(out/path).read_bytes();base,_,di=__import__('struct').unpack_from('>III',a,12)
  for r in rr:
   i=int(r['member']);_,o,n,*_=__import__('struct').unpack_from('>4s5I',a,di+8+24*i);q,Q=a[base+o:base+o+n],b[base+o:base+o+n];x,y,X,Y=[int(r[k]) for k in ('x0','y0','x1','y1')]
   if kind=='legal':v=L.decode(Q);maxi=63;hdr=192
   else:_,_,_,hdr,pal,v=S.layout(Q);maxi=len(pal)-1
   add(kind,q,r['TR'],v[y:Y,x:X],archive=path,member=i,box=[x,y,X,Y],max=maxi,palette_header_sha256=sha(q[:hdr]),text=r['TR'])
 PLAN.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print({k:len(v) for k,v in data.items()})
def check():
 from res_codec import SOURCE,repack,text_patch,tr_map
 from font_native import build_fonts
 from home_menu import build_home
 from legal_native import build_legal
 from startup_native import build as build_startup
 import cfx_font as C
 import font_dogrula as F
 import res_font as R
 data=plan();assert {k:len(v) for k,v in data.items()}=={'bitmap':18,'vector':57,'home_glyph':13,'label':14,'legal':2,'startup':12}
 full={}
 for t,q in C.read_cfx((SOURCE/'scaleform/fonts_eng_p.gfx').read_bytes())[1]:
  if t==75:full[C.parse_font(q)[3]]=q
 for name in ('fonts_eng_ptemp.gfx','gfxfontlib.gfx'):
  path='scaleform/'+name
  for t,q in F.tags((SOURCE/path).read_bytes())[1]:
   if t!=75:continue
   f=F.fnt(q)
   for c,base in zip(C.TR,C.BASE):
    if ord(c) in f[5]:continue
    r=lookup('vector',q,ord(c));d=full.get(f[3],q);donor=F.fnt(d)[5][r['donor_code']]
    assert ord(c) not in f[5] and sha(d)==r['donor_font_sha256'] and sha(donor[0])==r['donor_shape_sha256'] and int.from_bytes(donor[1],'little',signed=True)==r['donor_advance'] and donor[2].hex()==r['donor_bounds_hex']
    raw,adv,bounds=vector(q,c);assert F.outlines(raw) and len(bounds)>0
 for name in ('fonts_embedded.res','interface.res'):
  aa=R.parse_generic((SOURCE/name).read_bytes())[2]
  for fi in ([3,5] if name=='fonts_embedded.res' else [4]):
   q,s=aa[fi][6],aa[fi-1][6];g=F.gmap(q)
   for c,base in zip('ĞİŞğış','GISgis'):
    m,r=bitmap(q,s,c)
    assert r['font_sha256']==sha(q) and r['palette_header_sha256']==sha(s[8:96]) and r['donor_record_hex']==g[ord(base)].hex()
    assert ord(c) not in g and r['donor']==ord(base) and any(m.flat)
 b=(SOURCE/'loc/eng.res').read_bytes()
 assets={'loc/eng.res':repack(b,text_patch(b,tr_map(SOURCE))),**build_fonts(ROOT,SOURCE),**build_home(ROOT,SOURCE),**build_legal(),**build_startup()}
 for path,raw in assets.items():assert raw==(ROOT/'yama/riivolution/SKUP78/files'/path).read_bytes(),path
 print('NATIVE ASSET HATA 0',len(assets),sum(map(len,assets.values())),'all previous payloads byte exact; 116 target-only editable inputs')
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--check']:check()
 elif sys.argv[1:]==['--export']:export()
 else:raise SystemExit('Use --check or explicit --export (overwrites editable assets).')
