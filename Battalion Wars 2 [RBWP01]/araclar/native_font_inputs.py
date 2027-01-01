"""Editable native glyph inputs for seven RBWP01 additive FNC/BTF fonts."""
import csv,hashlib,json,os,struct
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/native_font_inputs'
def sha(b):return hashlib.sha256(b).hexdigest()
def native_sha(fmt,pixels):
 n={'I8':1,'IA4':1,'P8':2,'RGBA8':4}[fmt]
 return sha(b''.join(int(v).to_bytes(n,'big') for row in pixels for v in row))
def rgb5a3(v):
 if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
 return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def palette_bytes(pal):
 colors=[rgb5a3(v) for v in pal]
 return [x for c in colors for x in c[:3]],bytes(c[3] for c in colors)
@lru_cache(maxsize=1)
def plan():
 d=json.loads((DIR/'manifest.json').read_text('utf-8'))
 assert d['title']=='RBWP01' and len(d['fonts'])==7 and sum(len(x['glyphs']) for x in d['fonts'].values())==42
 return d
def editable(name,row,source_f,source_a,fmt,page,x,y,adv,bx,by,generated):
 if os.environ.get('RBWP01_FONT_MODE')=='generated':return generated
 f=plan()['fonts'][name];r=f['glyphs'][str(ord(row['TR']))]
 assert f['source_fnc_sha256']==sha(source_f) and f['source_btf_sha256']==sha(source_a)
 assert f['format']==fmt and r['recipe']==row and r['target_page']==page
 assert r['target_roi']==[x,y,len(generated[0]),len(generated)] and r['advance']==adv and r['bearing']==[bx,by&255]
 assert native_sha(fmt,generated)==r['baseline_native_sha256'],'source recipe changed'
 return read_mask(f,r)
def read_mask(f,r):
 fmt=f['format'];x,y,w,h=r['target_roi'];p=DIR/r['png'];assert p.resolve().is_relative_to(DIR.resolve())
 with Image.open(p) as im:
  assert im.size==(w,h)
  if fmt=='I8':
   assert im.mode=='L';flat=list(im.getdata())
  elif fmt=='IA4':
   assert im.mode=='LA';flat=[]
   for i,a in im.getdata():
    assert i%17==0 and a%17==0
    flat.append((a//17)<<4|i//17)
  elif fmt=='RGBA8':
   assert im.mode=='RGBA';flat=[a<<24|r<<16|g<<8|b for r,g,b,a in im.getdata()]
  else:
   assert fmt=='P8' and im.mode=='P'
   pal=f['native_target_palette'];colors,alpha=palette_bytes(pal)
   assert im.getpalette()==colors and im.info.get('transparency')==alpha,'native palette must not change'
   flat=[pal[i] for i in im.getdata()]
  pixels=[flat[j*w:(j+1)*w] for j in range(h)]
  assert any(v!=f['empty'] for row in pixels for v in row),'blank editable glyph'
  return pixels
def export():
 import font_additive_dogrula as one
 import font_additive_more_dogrula as more
 dst=ROOT/'yama/riivolution/RBWP01/files/Data/font';DIR.mkdir(parents=True,exist_ok=True)
 plans={}
 for label,names,mod in (('native_glifler.csv',one.NAMES,one),('native_glifler_more.csv',more.NAMES,more)):
  with (ROOT/'ceviri'/label).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
  for name in names:
   rr=[r for r in rows if r['font']==name]
   fmt=('I8' if name=='Chisel_CN' else 'P8') if mod is one else ('IA4' if name=='Chisel_CN_L' else 'RGBA8' if name=='Debugging' else 'P8')
   empty=0 if mod is one or fmt=='IA4' else 0x77000000 if fmt=='RGBA8' else 0x0fff
   fn=name+'0.fnc';an=name+'.btf';f0=((one.A if '/' in name else one.F)/fn).read_bytes();a0=(one.A/an).read_bytes()
   f1=(dst/fn).read_bytes();a1=(dst/an).read_bytes()
   n0,old,_,lo=one.parse_fnc(f0);n1,new,_,ln=one.parse_fnc(f1)
   aa=mod.atlas(a0) if mod is one else mod.atlas(a0,fmt);ab=mod.atlas(a1) if mod is one else mod.atlas(a1,fmt)
   assert aa==ab[:len(aa)] and n1==len(ab)==len(aa)+1
   template=1 if fmt=='IA4' else 0;c0,w,h,q,n,pal0=aa[template];c,W,H,Q,N,pal=ab[-1];assert (w,h,q,n)==(W,H,Q,N)
   fmeta=dict(source_fnc_sha256=sha(f0),source_btf_sha256=sha(a0),source_page_count=n0,source_chunk_count=len(aa),source_template_page=template,source_template_chunk_sha256=sha(c0),source_template_palette_sha256=sha(struct.pack('>256H',*pal0)) if pal0 else None,format=fmt,empty=empty,target_page=len(aa),target_geometry=[w,h],native_target_palette=list(pal) if pal else None,baseline_fnc_sha256=sha(f1),baseline_btf_sha256=sha(a1),glyphs={})
   def crop(pgs,r):return mod.crop(pgs,r) if mod is one else mod.crop(pgs,r,fmt)
   def native_source(char):
    gid=lo(ord(char));geo,px=crop(aa,old[gid])
    return dict(gid=gid,advance=old[gid][0],native_roi=list(geo),pixel_sha256=native_sha(fmt,px),chunk_sha256=sha(aa[geo[0]][0]))
   for j,row in enumerate(rr):
    code=ord(row['TR']);gid=ln(code);assert gid==247+j
    (page,x,y,bx,by,gw,gh),px=crop(ab,new[gid]);assert page==len(aa)
    path=name.replace('/','_')+f'_U{code:04X}.png';png=DIR/path
    if fmt=='I8':
     im=Image.new('L',(gw,gh));im.putdata([v for z in px for v in z]);im.save(png)
    elif fmt=='IA4':
     im=Image.new('LA',(gw,gh));im.putdata([((v&15)*17,(v>>4)*17) for z in px for v in z]);im.save(png)
    elif fmt=='RGBA8':
     im=Image.new('RGBA',(gw,gh));im.putdata([((v>>16)&255,(v>>8)&255,v&255,(v>>24)&255) for z in px for v in z]);im.save(png)
    else:
     # Actual native palette indices, not approximate color quantization.
     pix=[]
     for yy in range(y,y+gh):
      for xx in range(x,x+gw):
       i=q+32*((yy//4)*(w//8)+xx//8)+8*(yy%4)+(xx%8);pix.append(c[i])
     assert [pal[i] for i in pix]==[v for z in px for v in z]
     im=Image.new('P',(gw,gh));colors,alpha=palette_bytes(pal);im.putpalette(colors);im.putdata(pix);im.save(png,transparency=alpha)
    r=dict(codepoint=f'U+{code:04X}',gid=gid,target_page=page,target_roi=[x,y,gw,gh],advance=new[gid][0],bearing=[bx,by],recipe=row,base_source=native_source(row['base']),donor_source=native_source(row['donor']) if row['donor'] and row['donor']!='breve' else None,png=path,baseline_native_sha256=native_sha(fmt,px),baseline_png_sha256=sha(png.read_bytes()))
    assert read_mask(fmeta,r)==px
    fmeta['glyphs'][str(code)]=r
   plans[name]=fmeta
 (DIR/'manifest.json').write_text(json.dumps(dict(title='RBWP01',fonts=plans),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('EXPORTED',sum(len(f['glyphs']) for f in plans.values()),'editable native masks')
def verify_glyph(name,row,f0,a0,fmt,geo,advance,got):
 """Independently decoded final native output must equal saved editable target."""
 if os.environ.get('RBWP01_FONT_MODE')=='generated':return True
 f=plan()['fonts'][name];r=f['glyphs'][str(ord(row['TR']))];pg,x,y,bx,by,w,h=geo
 assert f['source_fnc_sha256']==sha(f0) and f['source_btf_sha256']==sha(a0) and f['format']==fmt
 assert r['recipe']==row and r['target_page']==pg and r['target_roi']==[x,y,w,h] and r['bearing']==[bx,by] and r['advance']==advance
 assert got==read_mask(f,r),'output native glyph differs from saved editable crop'
 # For the unedited baseline the independent donor geometry proof must still run.
 return native_sha(fmt,got)==r['baseline_native_sha256']
def check():
 import font_additive_dogrula as one
 import font_additive_more_dogrula as more
 dst=ROOT/'yama/riivolution/RBWP01/files/Data/font';count=0
 for name,f in plan()['fonts'].items():
  mod=one if name in one.NAMES else more
  fn=name+'0.fnc';an=name+'.btf'
  f0=((one.A if '/' in name else one.F)/fn).read_bytes();a0=(one.A/an).read_bytes()
  f1=(dst/fn).read_bytes();a1=(dst/an).read_bytes();_,rec,_,lookup=one.parse_fnc(f1)
  n0,old,_,lo=one.parse_fnc(f0);fmt=f['format']
  aa=mod.atlas(a0) if mod is one else mod.atlas(a0,fmt)
  ab=mod.atlas(a1) if mod is one else mod.atlas(a1,fmt)
  assert n0==f['source_page_count'] and len(aa)==f['source_chunk_count']==f['target_page'] and aa==ab[:len(aa)]
  template=aa[f['source_template_page']];assert sha(template[0])==f['source_template_chunk_sha256'] and list(template[1:3])==f['target_geometry']
  assert (sha(struct.pack('>256H',*template[5])) if template[5] else None)==f['source_template_palette_sha256']
  def source_proof(char):
   gid=lo(ord(char));geo,px=mod.crop(aa,old[gid]) if mod is one else mod.crop(aa,old[gid],fmt)
   return dict(gid=gid,advance=old[gid][0],native_roi=list(geo),pixel_sha256=native_sha(fmt,px),chunk_sha256=sha(aa[geo[0]][0]))
  for code,r in f['glyphs'].items():
   gid=lookup(int(code));assert gid==r['gid'];geo,got=mod.crop(ab,rec[gid]) if mod is one else mod.crop(ab,rec[gid],f['format'])
   assert r['base_source']==source_proof(r['recipe']['base'])
   donor=r['recipe']['donor'];assert r['donor_source']==(source_proof(donor) if donor and donor!='breve' else None)
   verify_glyph(name,r['recipe'],f0,a0,f['format'],geo,rec[gid][0],got);count+=1
 print('EDITABLE FONT INPUT HATA 0',count,'native editable crops')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');a=p.parse_args()
 if a.export:export()
 else:check()
