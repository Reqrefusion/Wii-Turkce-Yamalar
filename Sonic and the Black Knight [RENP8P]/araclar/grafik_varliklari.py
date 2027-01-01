"""Editable native HOME, strap and MMENU text masks only."""
import argparse,csv,hashlib,io,json,struct
from pathlib import Path
from PIL import Image
import numpy as np
import home_menu as hm
import home_dogrula as hd
import knight_codec as K
import strap,mmenu_labels as mm
G=K.B;V=G/'varliklar/sistem';ROOT=G/'yama/riivolution/RENP8P/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def load():return json.loads((V/'sistem_manifest.json').read_text(encoding='utf8'))
def read(m,mode):
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:assert f.mode==mode and list(f.size)==m['size'];im=f.copy()
 return im
def home_spec(src,dst):
 om,omt,oi,og=hd.parse_rfnt(src);nm,nmt,ni,ng=hd.parse_rfnt(dst)
 assert len(omt)==108 and len(nmt)==121 and all(nm[c]==g for c,g in om.items()) and omt==nmt[:108]
 assert all(og(i)==ng(i) for i in range(108))
 cw,ch=oi[:2];missing=sorted(set(nm)-set(om));assert len(missing)==13
 im=Image.new('L',(len(missing)*(cw+1)-1,ch),0);items=[]
 for i,c in enumerate(missing):
  gid=nm[c];raw=ng(gid);assert any(raw);x=i*(cw+1);im.paste(Image.frombytes('L',(cw,ch),bytes(v*17 for v in raw)),(x,0))
  sh,slot=divmod(gid,oi[6]*oi[7]);items.append(dict(codepoint=c,gid=gid,target_metrics=list(nmt[gid]),native_cell=[sh,1+slot%oi[6]*(cw+1),1+slot//oi[6]*(ch+1)],sheet_xywh=[x,0,cw,ch],native_mask_sha256=sha(raw)))
 return dict(source_font_sha256=sha(src),baseline_font_sha256=sha(dst),source_cmap_sha=sha(json.dumps(sorted(om.items()),separators=(',',':')).encode()),old_metrics_count=108,target_metrics_count=121,source_geometry=list(oi),target_geometry=list(ni),sheet_size=list(im.size),glyphs=items,png='HOME_RFNT_calisma.png'),im

def home_inputs(src,missing):
 m=load()['home'];assert sha(src)==m['source_font_sha256']
 om,omt,oi,og=hd.parse_rfnt(src);assert len(omt)==m['old_metrics_count'] and list(oi)==m['source_geometry'] and sha(json.dumps(sorted(om.items()),separators=(',',':')).encode())==m['source_cmap_sha']
 assert list(missing)==[x['codepoint'] for x in m['glyphs']]
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:assert f.mode=='L' and list(f.size)==m['sheet_size'];im=f.copy()
 out={};cells=set()
 for c in m['glyphs']:
  x,y,w,h=c['sheet_xywh'];assert (w,h)==tuple(oi[:2])
  for yy in range(y,y+h):
   for xx in range(x,x+w):assert (xx,yy) not in cells;cells.add((xx,yy))
  raw=im.crop((x,y,x+w,y+h)).tobytes();assert any(raw) and all(v%17==0 for v in raw)
  out[c['codepoint']]=(c['gid'],tuple(c['target_metrics']),bytes(v//17 for v in raw))
 assert all(im.getpixel((x,y))==0 for y in range(im.height) for x in range(im.width) if (x,y) not in cells)
 return out

def verify_home_masks(src,target):
 om,omt,oi,og=hd.parse_rfnt(src);nm,nmt,ni,ng=hd.parse_rfnt(target);m=load()['home']
 masks=home_inputs(src,sorted(set(nm)-set(om)));assert all(nm[c]==g and nmt[g]==metric and ng(g)==mask for c,(g,metric,mask) in masks.items())
 # Exact outside all edited native I4 nibble slots in original and extended pages.
 _,_,_,info=hm.parse_font(src);_,_,_,ni2=hm.parse_font(target)
 cw,ch,_,_,ss,sheets,_,rows,cols,tw,th,ptr=info;newptr=ni2[-1]
 prior=src[ptr:ptr+sheets*ss]+bytes((ni2[5]-sheets)*ss);new=target[newptr:newptr+ni2[5]*ss];allowed={}
 for c,(gid,metric,mask) in masks.items():
  sh,cell=divmod(gid,rows*cols);ox=1+cell%rows*(cw+1);oy=1+cell//rows*(ch+1)
  for y0 in range(oy,oy+ch):
   for x0 in range(ox,ox+cw):
    o=sh*ss+((y0//8)*(tw//8)+x0//8)*32+(y0%8)*4+x0%8//2;allowed[o]=allowed.get(o,0)|(15 if x0%2 else 240)
 assert all(not((a^b)&~allowed.get(i,0)) for i,(a,b) in enumerate(zip(prior,new)))

def home_label(q,text):
 m=next(x for x in load()['HOME_LABELS'] if x['source_sha256']==sha(q) and x['TR']==text)
 src,off=hm.tpl_mask(q);assert list(src.size)==m['size'] and sha(q[:off])==m['native_header_sha256']
 im=read(m,'L');assert im.getbbox() and all(v%17==0 for v in im.tobytes());w,h=im.size;out=bytearray(q[:off])
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for y in range(yy,yy+8):
    for x in range(xx,xx+8,2):out.append((im.getpixel((x,y))//17<<4)|(im.getpixel((x+1,y))//17))
 assert len(out)==len(q)
 return bytes(out)
def pal5a3(raw):
 q=[]
 for v, in struct.iter_unpack('>H',raw):
  if v&0x8000:q.append(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255))
  else:q.append(((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7))
 return [v for p in q for v in p[:3]],bytes(p[3] for p in q)
def strap_region(b,r):
 m=next(x for x in load()['STRAP'] if x['row']==r);assert sha(b)==m['source_sha256'] and sha(b[32:544])==m['palette_sha256']
 pal,a=strap.unpack_gvr(b);im=read(m,'P');assert im.getpalette()==pal.astype(np.uint8).reshape(-1).tolist()
 x,y,X,Y=map(int,r['roi'].split(','));assert sha(a[y:Y,x:X].tobytes())==m['source_native_roi_sha']
 out=np.asarray(im);assert out.shape==(Y-y,X-x)
 return out
def mm_atlas(d):
 j=12+40*4;o,l=struct.unpack_from('>II',d,j-4);assert d[j+4:j+36].split(b'\0')[0]==b'MMENU_TEXT'
 b=d[o:o+l];a=np.frombuffer(b[544:],np.uint8).reshape(128,64,4,8).transpose(0,2,1,3).reshape(512,512)
 return b,a
def mm_region(b,a,r):
 m=next(x for x in load()['MMENU'] if x['row']==r);assert sha(b)==m['source_sha256'] and sha(b[32:544])==m['palette_sha256']
 im=read(m,'P');pal,alpha=pal5a3(b[32:544]);assert im.getpalette()==pal and im.info.get('transparency')==alpha
 x,y,X,Y=map(int,r['roi'].split(','));assert sha(a[y:Y,x:X].tobytes())==m['source_native_roi_sha']
 result=np.asarray(im);assert result.shape==(Y-y,X-x) and set(np.unique(result))<=set(range(239,256))
 return result
def export():
 out={};labels=[];straps=[];main=[]
 src=(hm.SOURCE/hm.ARC_PATH).read_bytes();dst=(ROOT/hm.ARC_PATH).read_bytes();a=hm.u8_entries(src);b=hm.u8_entries(dst)
 name=next(k for k in a if k.endswith('.brfnt'));_,o,n=a[name];_,p,q=b[name];old=src[o:o+n];new=dst[p:p+q]
 home,im=home_spec(old,new);home['member']=name;out[home['png']]=png(im)
 for r in csv.DictReader((G/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline='')):
  if r['EN']==r['TR']:continue
  k=r['member'];_,o,n=a[k];_,p,q=b[k];old=src[o:o+n];new=dst[p:p+q];assert sha(old)==r['source_sha256'] and hm.render_label(old,r['TR'],use_assets=False)==new
  si,off=hm.tpl_mask(old);im,no=hm.tpl_mask(new);assert off==no and old[:off]==new[:no]
  pn='home_'+Path(k).stem+'.png';out[pn]=png(im);labels.append(dict(**r,png=pn,size=list(im.size),source_bbox=list(si.getbbox()),target_bbox=list(im.getbbox()),native_header_sha256=sha(old[:off]),baseline_sha256=sha(new),working_mask_sha=sha(im.tobytes())))
 srcs=[(K.DEFAULT/p).read_bytes() for p in strap.PATHS];dsts=[(ROOT/p).read_bytes() for p in strap.PATHS]
 assert srcs[0]==srcs[1] and dsts[0]==dsts[1]
 aa={n:K.prsdec(z,l) for n,z,l in K.parse_one(srcs[0])};bb={n:K.prsdec(z,l) for n,z,l in K.parse_one(dsts[0])}
 for name in aa:
  rs=[r for r in strap.rows() if r['member']==name];old=aa[name];new=bb[name];assert strap.patch_gvr(old,rs,use_assets=False)==new
  pal,srcidx=strap.unpack_gvr(old);_,dstidx=strap.unpack_gvr(new)
  for i,r in enumerate(rs):
   x,y,X,Y=map(int,r['roi'].split(','));im=Image.fromarray(dstidx[y:Y,x:X],'P');im.putpalette(pal.astype(np.uint8).reshape(-1).tolist());pn=f'strap_{name}_{i}.png';out[pn]=png(im)
   straps.append(dict(row=r,png=pn,size=list(im.size),source_sha256=sha(old),baseline_sha256=sha(new),palette_sha256=sha(old[32:544]),source_native_roi_sha=sha(srcidx[y:Y,x:X].tobytes()),working_native_roi_sha=sha(im.tobytes())))
 raw=(K.DEFAULT/mm.PATH).read_bytes();patched=(ROOT/mm.PATH).read_bytes()
 s=next(K.prsdec(z,l) for n,z,l in K.parse_one(raw) if n==mm.MEMBER);t=next(K.prsdec(z,l) for n,z,l in K.parse_one(patched) if n==mm.MEMBER);assert mm.render(s,use_assets=False)==t
 old,srcidx=mm_atlas(s);new,dstidx=mm_atlas(t);pal,alpha=pal5a3(old[32:544]);assert old[:544]==new[:544]
 for i,r in enumerate(mm.rows()):
  x,y,X,Y=map(int,r['roi'].split(','));im=Image.fromarray(dstidx[y:Y,x:X],'P');im.putpalette(pal);im.info['transparency']=alpha;pn=f'mmenu_{i}.png';out[pn]=png(im)
  main.append(dict(row=r,png=pn,size=list(im.size),source_sha256=sha(old),baseline_sha256=sha(new),palette_sha256=sha(old[32:544]),source_native_roi_sha=sha(srcidx[y:Y,x:X].tobytes()),working_native_roi_sha=sha(im.tobytes())))
 assert len(labels)==14 and len(straps)==4 and len(main)==6
 out['sistem_manifest.json']=(json.dumps(dict(home=home,HOME_LABELS=labels,STRAP=straps,STRAP_ALIASES=[dict(path=p,source_sha256=sha(s),target_sha256=sha(d)) for p,s,d in zip(strap.PATHS,srcs,dsts)],MMENU=main),ensure_ascii=False,indent=2)+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True);assert all(not(V/n).exists() or (V/n).read_bytes()==v for n,v in out.items()),'Preserve existing edited masks'
 for n,v in out.items():(V/n).write_bytes(v)
 print('SISTEM EXPORT HATA 0: 13 RFNT cells,14 HOME labels,4 unique strap/8 physical,6 MMENU masks')
def check():
 outputs=hm.build_home(G,hm.SOURCE)
 for p,b in outputs.items():assert b==(ROOT/p).read_bytes(),p
 hd.verify_home(G,hm.SOURCE,outputs)
 for p,b in strap.build_strap(K.DEFAULT).items():assert b==(ROOT/p).read_bytes(),p
 for p,b in mm.build_mmenu(K.DEFAULT).items():assert b==(ROOT/p).read_bytes(),p
 print('SISTEM GIRDI HATA 0: exact HOME, both strap ONEs, MMENU ONE')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
