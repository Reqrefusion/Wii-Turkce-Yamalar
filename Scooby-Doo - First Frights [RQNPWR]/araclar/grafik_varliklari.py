"""Editable text-only HOME I4, clubhouse CMPR and CI4 typed native inputs."""
import argparse,csv,hashlib,io,json
from pathlib import Path
from PIL import Image
import numpy as np
import glif_varliklari as fonts
import yama_uret as y
import home_menu as hm
import home_dogrula as hd
import clubhouse_graphics as cg
G=Path(__file__).resolve().parents[1];V=G/'varliklar/grafikler'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 p=io.BytesIO();im.save(p,format='PNG',compress_level=9);return p.getvalue()
def read_rows(name):
 with (G/'ceviri'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def get_assets():
 return json.loads((V/'grafik_manifest.json').read_text(encoding='utf8'))
def load_mask(m):
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:
  assert f.mode=='L' and list(f.size)==m['size']
  im=f.copy()
 assert im.getbbox()
 return im
def home_label(q,text):
 m=next(z for z in get_assets()['HOME'] if z['source_sha256']==sha(q) and z['TR']==text)
 old,off=hm.tpl_mask(q);assert list(old.size)==m['size'] and off==m['native_data_offset'] and sha(q[:off])==m['native_header_sha256']
 im=load_mask(m);assert all(v%17==0 for v in im.tobytes())
 w,h=im.size;out=bytearray()
 for y in range(0,h,8):
  for x in range(0,w,8):
   for yy in range(y,y+8):
    for xx in range(x,x+8,2):out.append((im.getpixel((xx,yy))//17<<4)|(im.getpixel((xx+1,yy))//17))
 assert len(out)==len(q)-off
 return q[:off]+out
def sound_mask(r,source_roi):
 m=next(x for x in get_assets()['SOUND'] if x['row']==r)
 assert sha(source_roi.tobytes())==m['source_decoded_roi_sha256']
 im=load_mask(m);assert im.size==(source_roi.shape[1],source_roi.shape[0])
 return np.asarray(im)
def sold_alpha(raw,pal,row):
 m=get_assets()['SOLD'];assert m['row']==row and sha(raw)==m['source_sha256'] and sha(pal)==m['palette_sha256']
 im=load_mask(m);x,y,X,Y=cg.SOLD_BOXES[0];assert im.size==(X-x,Y-y)
 image=Image.new('L',(128,64));image.paste(im,(x,y));return image
def export():
 out={};home=[];snd=[];sold=None
 for idx,sid,did,b,c,types,nr,comp in fonts.pairs():
  if idx==502:
   src=hm.home_members(b)['homebtn_eng'];dst=hm.home_members(c)['homebtn_eng'];a=hm.u8_entries(src);z=hm.u8_entries(dst)
   for r in read_rows('home_labels.csv'):
    if r['EN']==r['TR']:continue
    member=r['member'];_,o,n=a[member];_,p,q=z[member];old=src[o:o+n];new=dst[p:p+q]
    assert sha(old)==r['source_sha256'] and hm.render_label(old,r['TR'],use_assets=False)==new
    orig,off=hd.read_i4(old);im,no=hd.read_i4(new);assert off==no and old[:off]==new[:off] and orig.size==im.size
    name='home_'+Path(member).stem+'.png';assert name not in out;out[name]=png(im)
    home.append(dict(**r,png=name,size=list(im.size),source_ink_bbox=list(orig.getbbox()),target_ink_bbox=list(im.getbbox()),native_data_offset=off,native_header_sha256=sha(old[:off]),baseline_target_sha256=sha(new),working_mask_sha256=sha(im.tobytes())))
  if idx==21:
   s,t,pal=cg.targets(b);ss,tt,pp=cg.targets(c);assert pal==pp
   a,n=t[-2:];A,N=tt[-2:];raw=b[a:a+n];target=c[A:A+N];rr=[r for r in cg.rows() if r['texture']=='CH_SoundOptionLabels_d'];assert cg.sound_patch(raw,rr,use_assets=False)==target
   source=cg.decode_texture(raw[:16384],256,128);pre=cg.sound_image(source,rr,use_assets=False)
   stats=[];start=0
   for lv in range(5):
    W,H=256>>lv,128>>lv;L=W*H//2;aa=raw[start:start+L];bb=target[start:start+L]
    changed=[i for i in range(0,L,8) if aa[i:i+8]!=bb[i:i+8]]
    stats.append(dict(mip=lv,width=W,height=H,source_sha256=sha(aa),baseline_target_sha256=sha(bb),changed_native_block_offsets=changed))
    start+=L
   for i,r in enumerate(rr):
    x,y,X,Y=cg.roi(r);mask=pre[y:Y,x:X,0];im=Image.fromarray(mask);name=f'sound_{i:02d}.png';out[name]=png(im)
    src=source[y:Y,x:X];ink=Image.fromarray((src[:,:,:3].max(2)>20).astype('uint8')*255).getbbox()
    snd.append(dict(row=r,png=name,size=list(im.size),source_decoded_roi_sha256=sha(src.tobytes()),source_local_ink_bbox=list(ink),working_mask_sha256=sha(im.tobytes())))
   a,n=s[-2:];A,N=ss[-2:];raw=b[a:a+n];target=c[A:A+N];r=next(x for x in cg.rows() if x['texture']=='CH_CostumeBookPageSOLD');assert cg.sold_patch(raw,pal,r,use_assets=False)==target
   x,y,X,Y=cg.SOLD_BOXES[0];ink=cg.sold_image(r,use_assets=False).crop((x,y,X,Y));name='sold_ink.png';out[name]=png(ink)
   st=[];start=0
   for lv,box in enumerate(cg.SOLD_BOXES):
    W,H=128>>lv,64>>lv;L=W*H//2;aa=raw[start:start+L];bb=target[start:start+L];u=cg.ci4(aa,W,H);v=cg.ci4(bb,W,H)
    st.append(dict(mip=lv,roi=list(box),source_sha256=sha(aa),baseline_target_sha256=sha(bb),changed_indices=int((u!=v).sum())))
    start+=L
   sold=dict(row=r,source_sha256=sha(raw),palette_sha256=sha(pal),palette_native_hex=pal.hex(),baseline_target_sha256=sha(target),png=name,size=list(ink.size),working_mask_sha256=sha(ink.tobytes()),mips=st)
 assert len(home)==14 and len(snd)==6 and sold is not None
 m=dict(HOME=home,SOUND=snd,SOUND_MIPS=stats,SOLD=sold)
 out['grafik_manifest.json']=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/k).exists() or (V/k).read_bytes()==v for k,v in out.items()),'Existing masks differ; preserve edits'
 for k,v in out.items():(V/k).write_bytes(v)
 print('GRAFIK EXPORT HATA 0: 14 HOME text masks, 6 CMPR typography masks, 1 CI4 ink mask')
def check():
 # Rebuild the complete native source blocks using current CSV, glyphs and saved masks.
 count=0
 for i,sid,did,b,c,types,nr,comp in fonts.pairs():
  if i not in (21,502):continue
  if i==21:
   work=y.patch_text(b,y.read_csv());work=y.font_patch(work,'ui');work=cg.apply_clubhouse(G,work)
   from clubhouse_dogrula import verify_clubhouse
   verify_clubhouse(G,b,work)
  else:
   work=hm.patch_home(G,b)
   hd.verify_home_chunk(G,b,work)
  assert work==c and y.pack_chunk(work,comp)==nr,i
  count+=1
 assert count==2
 print('GRAFIK GIRDI HATA 0: 21 text masks, exact complete compressed chunks 21 and 502')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
