"""R3RP8P actual native text-only HOME labels, RFNT masks and CI8 safety ROIs."""
import argparse,csv,hashlib,io,json,struct
from pathlib import Path
import numpy as np
from PIL import Image
import home,strap
G=Path(__file__).resolve().parents[1];V=G/'varliklar/sistem'
ROOT=G/'yama/riivolution/R3RP8P/files/Resource/System'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def assets():return json.loads((V/'sistem_manifest.json').read_text(encoding='utf8'))
def u8(b):
 root=home.u32(b,4);n=home.u32(b,root+8);pool=root+12*n;out={}
 for i in range(1,n):
  t,o,l=struct.unpack_from('>III',b,root+12*i)
  if t>>24:continue
  at=pool+(t&0xffffff);name=b[at:b.index(0,at)].decode('ascii');assert name not in out;out[name]=b[o:o+l]
 return out
def load(m,mode):
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:assert f.mode==mode and list(f.size)==m['size'];im=f.copy()
 return im
def rawcell(f,gid):
 return bytes(v*17 for row in f.matris(gid) for v in row)
def rfnt_spec(src,dst):
 om,_=home.cmap_correct(src);nm,_=home.cmap_correct(dst);of=home.gfx.Font(src);nf=home.gfx.Font(dst)
 assert all(nm[k]==v for k,v in om.items()) and all(of.metrik(gid)==nf.metrik(gid) and rawcell(of,gid)==rawcell(nf,gid) for gid in set(om.values()))
 added=sorted(set(nm)-set(om));assert len(added)==4
 im=Image.new('L',(4*(nf.cw+1)-1,nf.ch),0);rows=[]
 for i,c in enumerate(added):
  gid=nm[c];base=ord({'ö':'o','ğ':'g','ı':'i','ş':'s'}[chr(c)]);bg=om[base];raw=rawcell(nf,gid);x=i*(nf.cw+1);im.paste(Image.frombytes('L',(nf.cw,nf.ch),raw),(x,0))
  rows.append(dict(codepoint=c,gid=gid,base_codepoint=base,base_gid=bg,base_metric=list(of.metrik(bg)),base_mask_sha=sha(rawcell(of,bg)),target_metric=list(nf.metrik(gid)),native_cell=list(nf.hucre(gid)),sheet_xywh=[x,0,nf.cw,nf.ch],working_mask_sha=sha(raw)))
 return dict(source_sha256=sha(src),baseline_sha256=sha(dst),old_mapped_glyphs=len(set(om.values())),png='HOME_RFNT_calisma.png',size=list(im.size),glyphs=rows),im
def rfnt_apply(src,baseline):
 m=assets()['HOME_RFNT'];assert sha(src)==m['source_sha256'] and sha(baseline)==m['baseline_sha256']
 p,_=rfnt_spec(src,baseline);assert p==m
 im=load(m,'L');f=home.gfx.Font(baseline);allowed={};cells=set()
 for c in m['glyphs']:
  x,y,w,h=c['sheet_xywh'];raw=im.crop((x,y,x+w,y+h)).tobytes();assert any(raw) and all(v%17==0 for v in raw)
  gid=c['gid'];assert list(f.metrik(gid))==c['target_metric'];sh,rx,ry=f.hucre(gid);assert [sh,rx,ry]==c['native_cell']
  for j in range(h):
   for i in range(w):
    assert (x+i,y+j) not in cells;cells.add((x+i,y+j));off,alt=f._adres(rx+i,ry+j,sh);shift=0 if alt else 4;mask=15<<shift;allowed[off]=allowed.get(off,0)|mask;f.tex[off]=(f.tex[off]&~mask)|((raw[j*w+i]//17)<<shift)
 assert all(im.getpixel((x,y))==0 for y in range(im.height) for x in range(im.width) if (x,y) not in cells)
 f.f[f.ptr:f.ptr+len(f.tex)]=f.tex;f.arc[f.off:f.off+f.font_boyutu]=f.f;out=bytes(f.arc)
 assert all(not((a^b)&~allowed.get(i-f.ptr-f.off,0)) for i,(a,b) in enumerate(zip(baseline,out)))
 return out
def home_label(tpl,text):
 m=next(x for x in assets()['HOME_LABELS'] if x['source_sha256']==sha(tpl) and x['TR']==text);im=load(m,'L')
 old=home.decode(tpl);off=struct.unpack_from('>I',tpl,28)[0];assert list(old.size)==m['size'] and sha(tpl[:off])==m['native_header_sha256']
 assert im.getbbox() and all(x%17==0 for x in im.tobytes())
 w,h=im.size;b=bytearray(tpl[:off])
 for y in range(0,h,8):
  for x in range(0,w,8):
   for yy in range(y,y+8):
    for xx in range(x,x+8,2):b.append(im.getpixel((xx,yy))//17<<4|im.getpixel((xx+1,yy))//17)
 assert len(b)==len(tpl)
 return bytes(b)
def strap_region(data,row):
 m=next(x for x in assets()['STRAP'] if x['row']==row);assert sha(data)==m['source_sha256']
 i=int(row['texture']);off,pal=list(strap.textures(data))[i];poff=(64,576)[i];assert sha(data[poff:poff+512])==m['palette_sha256']
 im=load(m,'P');assert im.getpalette()==pal.astype(np.uint8).reshape(-1).tolist()
 x,y,X,Y=strap.REGIONS[i,row['kind']];a=np.asarray(im);assert a.shape==(Y-y,X-x)
 return a
def export():
 out={};labels=[];straps=[]
 old=(home.SOURCE/'homeBtn_ENG.arc').read_bytes();new=(ROOT/'HomeButton2/homeBtn_ENG.arc').read_bytes();a=u8(old);b=u8(new)
 fn=next(k for k in a if a[k][:4]==b'RFNT')
 with (G/'ceviri/home.csv').open(encoding='utf-8-sig') as f:needed=''.join(r['TR'] for r in csv.DictReader(f))
 assert home.font_patch(a[fn],needed,use_assets=False)==b[fn]
 rf,im=rfnt_spec(a[fn],b[fn]);out[rf['png']]=png(im)
 for r in csv.DictReader((G/'ceviri/home_grafik.csv').open(encoding='utf-8-sig')):
  n=r['dosya'];src=a[n];dst=b[n];assert home.render(src,r['TR'],use_assets=False)==dst
  si=home.decode(src);im=home.decode(dst);off=struct.unpack_from('>I',src,28)[0];assert src[:off]==dst[:off]
  name='HOME_'+Path(n).stem+'.png';out[name]=png(im);labels.append(dict(member=n,EN=r['EN'],TR=r['TR'],source_sha256=sha(src),baseline_sha256=sha(dst),native_header_sha256=sha(src[:off]),native_data_offset=off,png=name,size=list(im.size),source_bbox=list(si.getbbox()),target_bbox=list(im.getbbox()),working_mask_sha=sha(im.tobytes())))
 src=strap.SOURCE.read_bytes();dst=(ROOT/'WristStrap/strap_ENG.tpl').read_bytes();assert strap.patch(src,use_assets=False)==dst
 for r in strap.rows():
  i=int(r['texture']);off,pal=list(strap.textures(src))[i];x,y,X,Y=strap.REGIONS[i,r['kind']]
  native=bytes(dst[off+strap.idx(xx,yy)] for yy in range(y,Y) for xx in range(x,X));orig=bytes(src[off+strap.idx(xx,yy)] for yy in range(y,Y) for xx in range(x,X))
  im=Image.frombytes('P',(X-x,Y-y),native);im.putpalette(pal.astype(np.uint8).reshape(-1).tolist());name=f'strap_{i}_{r["kind"]}.png';out[name]=png(im)
  straps.append(dict(row=r,png=name,size=list(im.size),source_sha256=sha(src),baseline_sha256=sha(dst),palette_sha256=sha(src[(64,576)[i]:(64,576)[i]+512]),source_native_roi_sha256=sha(orig),working_native_roi_sha256=sha(native),native_texture_offset=off,roi=[x,y,X,Y]))
 assert len(labels)==14 and len(straps)==4
 out['sistem_manifest.json']=(json.dumps(dict(HOME_RFNT=rf,HOME_LABELS=labels,STRAP=straps),ensure_ascii=False,indent=2)+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/n).exists() or (V/n).read_bytes()==b for n,b in out.items()),'Existing masks differ; preserve edits'
 for n,b in out.items():(V/n).write_bytes(b)
 print('SISTEM EXPORT HATA 0: 4 RFNT glyphs,14 I4 labels,4 CI8 strap ROIs')
def check():
 src=(home.SOURCE/'homeBtn_ENG.arc').read_bytes();dst=(ROOT/'HomeButton2/homeBtn_ENG.arc').read_bytes();assert home.archive(src)==dst
 old=strap.SOURCE.read_bytes();new=(ROOT/'WristStrap/strap_ENG.tpl').read_bytes();assert strap.patch(old)==new
 import strap_dogrula
 strap_dogrula.verify(old,new)
 print('SISTEM GIRDI HATA 0: exact HOME archive and two CI8 safety textures')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
