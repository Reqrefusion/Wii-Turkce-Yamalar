"""RVYP52 generic native I4 font-only localization input; no gameplay text decoding."""
import argparse,hashlib,io,json,struct
from pathlib import Path
from PIL import Image
import yama_uret as y
G=Path(__file__).resolve().parents[1];V=G/'varliklar/glifler'
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RVYP52/control-audit/DATA/files/english'
DST=G/'yama/riivolution/RVYP52/files/english'
NAMES=('code_post_gfx.ff','code_post_gfx_mp.ff')
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 o=io.BytesIO();im.save(o,format='PNG',compress_level=9);return o.getvalue()
def view(z):
 at=z.index(y.ATLAS_ADI)+len(y.ATLAS_ADI);atlas=z[at:at+y.ATLAS_BOY];assert len(atlas)==y.ATLAS_BOY
 fonts=[r for _,r in y.fontlari_bul(z) if len(r)!=95];assert len(fonts)==7 and [len(r) for r in fonts]==[253,206,253,206,206,206,206]
 return at,atlas,fonts
def fontsha(z,fonts):
 return sha(b''.join(z[o:o+24] for r in fonts for _,o in r))
def roi(rec):
 u,v,uu,vv=struct.unpack_from('>4f',rec,8)
 x,y0=int(u*y.W),int(v*y.H);w,h=rec[5:7]
 assert 0<=x<x+w<=y.W and 0<=y0<y0+h<=y.H
 return x,y0,w,h
def mask(atlas,box):
 x,y0,w,h=box;return bytes(y.atlas_al(atlas,x+i,y0+j)*17 for j in range(h) for i in range(w))
def glyphs(src,dst):
 sa,sp,sf=view(src);ta,tp,tf=view(dst);items=[];used=set()
 for fi,(old,new) in enumerate(zip(sf,tf)):
  sm={c:(i,o) for i,(c,o) in enumerate(old)};tm={c:(i,o) for i,(c,o) in enumerate(new)}
  changed=[]
  for i,((oc,oo),(nc,no)) in enumerate(zip(old,new)):
   if src[oo:oo+24]!=dst[no:no+24]:changed.append(i)
  assert len(changed)==6
  for code,base in zip(y.TR_SIRA,y.TR_TABAN):
   i,no=tm[code];assert i in changed;oc,oo=old[i];assert oc==code if len(old)==253 else oc in y.YEDEK_206
   bi,bo=sm[ord(base)];base_rec=src[bo:bo+24];target=dst[no:no+24];box=roi(target);x,Y,w,h=box;assert Y>=888
   raw=mask(tp,box);assert any(raw)
   for yy in range(Y,Y+h):
    for xx in range(x,x+w):assert (xx,yy) not in used;used.add((xx,yy))
   items.append(dict(font_index=fi,record_count=len(old),native_record_index=i,target_code=code,source_slot_code=oc,source_slot_record=src[oo:oo+24].hex(),source_base_code=ord(base),source_base_record_index=bi,source_base_record=base_rec.hex(),source_base_roi=list(roi(base_rec)),source_base_mask_sha=sha(mask(sp,roi(base_rec))),target_record=target.hex(),native_roi=list(box),sheet_xywh=[x,Y-888,w,h],source_roi_mask_sha=sha(mask(sp,box)),working_mask_sha=sha(raw)))
 # Actual source/target atlas all exterior nibbles equal.
 for j in range(y.H):
  for i in range(y.W):
   if (i,j) not in used:assert y.atlas_al(sp,i,j)==y.atlas_al(tp,i,j)
 width=y.W;height=max(m['sheet_xywh'][1]+m['sheet_xywh'][3] for m in items)
 im=Image.new('L',(width,height),0)
 for m in items:
  x,Y,w,h=m['sheet_xywh'];im.paste(Image.frombytes('L',(w,h),mask(tp,m['native_roi'])),(x,Y))
 return dict(source_atlas_sha=sha(sp),source_font_records_sha=fontsha(src,sf),target_atlas_sha=sha(tp),target_font_records_sha=fontsha(dst,tf),sheet_size=list(im.size),native_atlas=[y.W,y.H],png='I4_42glif_calisma.png',glyphs=items),im
def export():
 common=None;refs=[];im=None
 for n in NAMES:
  sa=(SRC/n).read_bytes();ta=(DST/n).read_bytes();s=y.ff_ac(sa);t=y.ff_ac(ta)
  m,z=glyphs(s,t)
  if common is None:common=m;im=z
  else:assert m==common and z.tobytes()==im.tobytes()
  old=bytearray(s);report={};y.font_yamala(old,report,use_assets=False);at,px,fonts=view(old)
  _,q,qf=view(t);assert bytes(px)==bytes(q) and fontsha(old,fonts)==fontsha(t,qf)
  refs.append(dict(FST='english/'+n,source_ff_sha=sha(sa),target_ff_sha=sha(ta),source_ff_size=len(sa),target_ff_size=len(ta),source_atlas_offset=view(s)[0],target_atlas_offset=view(t)[0],source_font_offsets=[r[0][1] for r in view(s)[2]],target_font_offsets=[r[0][1] for r in view(t)[2]]))
 common['physical_fonts']=14;common['physical_glyphs']=84;common['unique_cells']=42;common['identities']=refs
 out={'glif_manifest.json':(json.dumps(common,ensure_ascii=False,indent=2)+'\n').encode('utf8'),common['png']:png(im)}
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/k).exists() or (V/k).read_bytes()==b for k,b in out.items()),'Existing working masks differ; preserve edits'
 for k,b in out.items():(V/k).write_bytes(b)
 print('GLIF EXPORT HATA 0: 42 unique cells /84 physical, two source-identical native atlases')
def apply(z,report):
 m=json.loads((V/'glif_manifest.json').read_text(encoding='utf8'));before=bytes(z);at,atlas,fonts=view(before)
 assert sha(atlas)==m['source_atlas_sha'] and fontsha(before,fonts)==m['source_font_records_sha']
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:assert f.mode=='L' and list(f.size)==m['sheet_size'];im=f.copy()
 px=bytearray(atlas);allowed={};cells=set()
 for c in m['glyphs']:
  r=fonts[c['font_index']];i=c['native_record_index'];oc,o=r[i];assert oc==c['source_slot_code'] and before[o:o+24].hex()==c['source_slot_record']
  _,bo=r[c['source_base_record_index']];assert before[bo:bo+24].hex()==c['source_base_record'] and sha(mask(atlas,c['source_base_roi']))==c['source_base_mask_sha']
  target=bytes.fromhex(c['target_record']);assert roi(target)==tuple(c['native_roi'])
  x,Y,w,h=c['native_roi'];sx,sy,W,H=c['sheet_xywh'];assert (w,h)==(W,H) and sha(mask(atlas,c['native_roi']))==c['source_roi_mask_sha']
  raw=im.crop((sx,sy,sx+w,sy+h)).tobytes();assert any(raw) and all(v%17==0 for v in raw)
  for j in range(h):
   for i0 in range(w):
    assert (sx+i0,sy+j) not in cells;cells.add((sx+i0,sy+j))
    xx=x+i0;yy=Y+j;tile=(yy//8)*(y.W//8)+xx//8;idx=(tile*8+yy%8)*8+xx%8;off=at+idx//2;bit=240 if idx%2==0 else 15
    assert not allowed.get(off,0)&bit;allowed[off]=allowed.get(off,0)|bit
    y.atlas_yaz(px,xx,yy,raw[j*w+i0]//17)
  z[o:o+24]=target
  for k in range(o,o+24):allowed[k]=255
  assert mask(px,c['native_roi'])==raw
 assert all(im.getpixel((x,j))==0 for j in range(im.height) for x in range(im.width) if (x,j) not in cells)
 z[at:at+y.ATLAS_BOY]=px;assert len(z)==len(before)
 assert all(not((a^b)&~allowed.get(i,0)) for i,(a,b) in enumerate(zip(before,z)))
 report['glif']=42;report['font']=7;report['atlas_y']=max(c['native_roi'][1]+c['native_roi'][3] for c in m['glyphs'])
def check():
 m=json.loads((V/'glif_manifest.json').read_text(encoding='utf8'))
 for n,r in zip(NAMES,m['identities']):
  sa=(SRC/n).read_bytes();ta=(DST/n).read_bytes();assert sha(sa)==r['source_ff_sha']
  s=y.ff_ac(sa);t=y.ff_ac(ta);sa0,sp,sf=view(s);ta0,tp,tf=view(t)
  # Restore only original font/atlas data in the existing patched zone; all other bytes opaque and untouched.
  base=bytearray(t);base[ta0:ta0+y.ATLAS_BOY]=sp
  for old,new in zip(sf,tf):
   for (_,o),(_,p) in zip(old,new):base[p:p+24]=s[o:o+24]
  rep={};y.font_yamala(base,rep)
  assert bytes(base)==t and y.ff_kapat(bytes(base))==ta
 print('GLIF GIRDI HATA 0: 42 unique masks, 84 physical records, exact two existing FF payloads')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
