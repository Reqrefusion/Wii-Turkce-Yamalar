"""RZJP69 small editable native IA8 alpha crops; original GEOM source only."""
from pathlib import Path
import argparse,hashlib,struct,json,io
from PIL import Image
import yama_uret as y
ROOT=Path(__file__).resolve().parents[1];ASSETS=ROOT/'varliklar/geom_font';SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RZJP69/edb_full/i_fonts.edb';PATCH=ROOT/'yama/riivolution/RZJP69/files/Filelist.000.font';MANIFEST=ASSETS/'font_plan.json';PAIRS=list(zip('ĞğİıŞş','GgIiSs'))
def sha(b):return hashlib.sha256(b).hexdigest()
def pix(b,x,y0,w,h,shift=0):return b''.join(b[y.atlas_index(xx,yy)+shift:y.atlas_index(xx,yy)+shift+2] for yy in range(y0,y0+h) for xx in range(x,x+w))
def native(b):assert b[:4]==b'GEOM';return b[:y.u32(b,20)]
def encode_png(a,w,h):
 im=Image.frombytes('L',(w,h),a);f=io.BytesIO();im.save(f,format='PNG',optimize=True);return f.getvalue()
def read_png(data,w,h):
 with Image.open(io.BytesIO(data)) as im:
  assert im.format=='PNG' and im.mode=='L' and im.size==(w,h)
  a=im.tobytes();assert any(a)
 return [list(a[i*w:(i+1)*w]) for i in range(h)]
def bootstrap(original,patch):
 new=native(patch);assert y.font_patch(original,generated=True)==new;delta=len(new)-len(original);assert delta==160
 plan={'version':1,'format':'GX IA8 alpha PNG L; I plane source unchanged', 'source_sha256':sha(original),'baseline_native_sha256':sha(new),'baseline_full_patch_sha256':sha(patch),'delta':delta,'source_atlas_sha256':sha(original[y.ATLAS:y.ATLAS+y.W*y.H*2]),'glyphs':[]};files={}
 for ch,donor in PAIRS:
  sp,sx,sy,w,h=y.glyph_pos(original,donor);tp,x,yy,W,H=y.glyph_pos(new,ch);assert (w,h)==(W,H)
  src=pix(original,sx,sy,w,h);before=pix(original,x,yy,w,h);out=pix(new,x,yy,w,h,delta);assert before==bytes([0,128])*(w*h) and out[1::2]==before[1::2]
  name=f'{ord(ch):04x}.png';raw=out[::2];files[name]=encode_png(raw,w,h);assert b''.join(bytes(row) for row in read_png(files[name],w,h))==raw
  plan['glyphs'].append({'char':ch,'donor':donor,'source_record_offset':sp,'source_record_hex':original[sp:sp+24].hex(),'target_record_offset':tp,'target_record_hex':new[tp:tp+24].hex(),'source_roi':[sx,sy,w,h],'target_roi':[x,yy,w,h],'source_crop_sha256':sha(src),'source_blank_roi_sha256':sha(before),'baseline_alpha_sha256':sha(raw),'mask':name})
 return plan,files

def load_masks(original,plan=None,read=None):
 plan=plan or json.loads(MANIFEST.read_text(encoding='utf8'));read=read or (lambda n:(ASSETS/n).read_bytes())
 assert plan['version']==1 and plan['source_sha256']==sha(original) and plan['source_atlas_sha256']==sha(original[y.ATLAS:y.ATLAS+y.W*y.H*2]) and plan['delta']==160
 assert [(g['char'],g['donor']) for g in plan['glyphs']]==PAIRS;result={};x=1
 for g,(ch,donor) in zip(plan['glyphs'],PAIRS):
  p,sx,sy,w,h=y.glyph_pos(original,donor);assert g['source_record_offset']==p and g['source_record_hex']==original[p:p+24].hex() and g['source_roi']==[sx,sy,w,h] and g['target_roi']==[x,101,w,h]
  assert g['source_crop_sha256']==sha(pix(original,sx,sy,w,h)) and g['source_blank_roi_sha256']==sha(pix(original,x,101,w,h)) and g['mask']==f'{ord(ch):04x}.png';result[ch]=read_png(read(g['mask']),w,h);x+=w+1
 return result

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--bootstrap',action='store_true');a=ap.parse_args();src=a.source.read_bytes();patch=PATCH.read_bytes()
 if a.bootstrap:
  assert not MANIFEST.exists(),'editable mask sources already exist';plan,files=bootstrap(src,patch);assert y.font_patch(src,masks=load_masks(src,plan,lambda n:files[n]))==native(patch);ASSETS.mkdir(parents=True,exist_ok=True)
  for n,b in files.items():(ASSETS/n).write_bytes(b)
  MANIFEST.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 plan=json.loads(MANIFEST.read_text(encoding='utf8'));assert {p.name for p in ASSETS.glob('*.png')}=={g['mask'] for g in plan['glyphs']};q=y.font_patch(src);assert q==native(patch)
 print('GEOM native font HATA 0:',len(plan['glyphs']),'editable IA8 alpha crops;',len(q),'native bytes exact; outer sector padding not re-read')
if __name__=='__main__':main()
