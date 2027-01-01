"""Editable native I4 glyph masks for the three existing R7XE69 FNTG/TPK fonts."""
import hashlib,json,os,struct
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/native_font_inputs'
NAMES={'bold':('_NFSBOLD',15),'cond':('_NFSCONDENSED',8),'med':('_NFSMEDIUM',8)}
CODES=dict(zip('ğĞıİşŞ',range(0x87,0x8d)))
BASE={'ğ':'g','Ğ':'G','ı':'i','İ':'I','ş':'s','Ş':'S'}
DONORS={'ş':['ç'],'Ş':['Ç'],'ğ':[],'Ğ':[],'ı':[],'İ':[]}
def sha(b):return hashlib.sha256(b).hexdigest()
def native_sha(im):return sha(bytes(v for row in im for v in row))
def recbytes(r):return struct.pack('>HBBHHbbbBHH',*r)
def crop(im,r):
 _,w,h,x,y,*_=r
 return [line[x:x+w] for line in im[y:y+h]]
@lru_cache(maxsize=1)
def plan():
 m=json.loads((DIR/'manifest.json').read_text('utf-8'));assert m['title']=='R7XE69' and set(m['fonts'])==set(NAMES);return m
def read_mask(f,r):
 p=DIR/r['png'];assert p.resolve().is_relative_to(DIR.resolve())
 with Image.open(p) as im:
  assert im.mode=='L' and list(im.size)==r['target_roi'][2:]
  b=im.tobytes()
 assert all(v%17==0 for v in b) and any(v//17!=f['background_nibble'] for v in b)
 w,h=im.size;return [[v//17 for v in b[y*w:(y+1)*w]] for y in range(h)]
def editable(name,tr,source_fntg,source_atlas,record,generated):
 if os.environ.get('R7XE69_FONT_MODE')=='generated':return generated
 f=plan()['fonts'][name];r=f['glyphs'][tr]
 assert sha(source_fntg)==f['source_fntg_sha256'] and sha(source_atlas)==f['source_atlas_sha256']
 assert recbytes(record).hex()==r['target_record_hex'] and native_sha(generated)==r['baseline_pixels_sha256']
 return read_mask(f,r)
def source_guard(b):
 if os.environ.get('R7XE69_FONT_MODE')!='generated':assert sha(b)==plan()['source_bun_sha256']
def chunks(b):
 out=[];p=0
 while p+8<=len(b):
  code,n=struct.unpack_from('<II',b,p);assert p+8+n<=len(b)
  out.append((code,b[p+8:p+8+n],p));p+=8+n
 assert p==len(b);return out
def parse(b):
 ch=chunks(b);tpk=[(i,p,o) for i,(a,p,o) in enumerate(ch) if a==0xb3300000 and (b'GLOBAL\\GlobalTextures.tpk' in p[:0x200] or b'GLOBALTEXTURES\0' in p[:0x200])];assert len(tpk)==1
 ti,t,to=tpk[0];md=None;p=0x38
 while p+8<=len(t):
  a,n=struct.unpack_from('<II',t,p)
  if a==0xb3310000:
   q=p+8
   while q+8<=p+8+n:
    z,l=struct.unpack_from('<II',t,q)
    if z==0x33310004:md=(q+8,l)
    q+=8+l
  p+=8+n
 assert md
 q,end=md[0]+4,sum(md);placements={}
 while q+0x54<=end:
  off=struct.unpack_from('<I',t,q+16)[0];w,h=struct.unpack_from('<HH',t,q+0x24);ln=t[q+0x54];name=t[q+0x55:q+0x55+ln].decode('latin1').rstrip('\0').upper()
  placements[name]=(q,off,w,h);q+=(0x55+ln+1+3)&~3
 result={}
 for name,(tpkad,bg) in NAMES.items():
  meta,off,w,h=placements[tpkad];assert (w,h)==(512,256);at=off+0x4478
  font_name={'bold':'nfsbold','cond':'nfscondensed','med':'nfsmedium'}[name]
  fs=[(i,v,o) for i,(a,v,o) in enumerate(ch) if a==0x30201 and v.split(b'\0',1)[0].decode('latin1').lstrip('_').lower()==font_name];assert len(fs)==1
  fi,f,fo=fs[0];f=f[0x200:];assert f[:4]==b'FNTG'
  n=struct.unpack_from('>H',f,10)[0];ct,kt=struct.unpack_from('>II',f,20);r={v[0]:v for i in range(n) for v in [struct.unpack_from('>HBBHHbbbBHH',f,ct+16*i)]};assert len(r)==n
  atlas=t[at:at+0x10000];assert len(atlas)==0x10000
  # Independent native nibble decoder (not the producer's row-write logic).
  im=[]
  for y in range(h):
   row=[]
   for x in range(w):
    v=atlas[((y//8)*64+x//8)*32+(y%8)*4+(x%8)//2]
    row.append(v>>(4 if x%2==0 else 0)&15)
   im.append(row)
  result[name]=dict(tpk_index=ti,tpk_metadata_offset=meta,atlas_offset=at,atlas_file_offset=to+8+at,atlas=atlas,image=im,font_index=fi,fntg_file_offset=fo+8+0x200,fntg=f,recs=r,bg=bg)
 return result
def source_proof(rec,im):
 return dict(record_hex=recbytes(rec).hex(),roi=[rec[3],rec[4],rec[1],rec[2]],pixels_sha256=native_sha(crop(im,rec)))
def export():
 import yama_uret as y
 source=y.BUN.read_bytes();final=(ROOT/'yama/riivolution/R7XE69/files/GLOBAL/GLOBALB.BUN').read_bytes()
 a,b=parse(source),parse(final);DIR.mkdir(parents=True,exist_ok=True);fonts={}
 for name,(label,bg) in NAMES.items():
  s,d=a[name],b[name];assert len(s['recs'])==198 and len(d['recs'])==204
  f=dict(tpk_name=label,background_nibble=bg,atlas_geometry=[512,256],native_format='GX I4 nibble',source_atlas_sha256=sha(s['atlas']),source_fntg_sha256=sha(s['fntg']),source_tpk_index=s['tpk_index'],source_tpk_metadata_offset=s['tpk_metadata_offset'],source_atlas_offset=s['atlas_offset'],source_atlas_file_offset=s['atlas_file_offset'],source_font_index=s['font_index'],source_fntg_file_offset=s['fntg_file_offset'],baseline_atlas_sha256=sha(d['atlas']),baseline_fntg_sha256=sha(d['fntg']),glyphs={})
  for tr,code in CODES.items():
   rec=d['recs'][code];_,w,h,x,y,*_=rec;px=crop(d['image'],rec)
   png=f'{name}_U{ord(tr):04X}.png';im=Image.frombytes('L',(w,h),bytes(v*17 for z in px for v in z));im.save(DIR/png)
   r=dict(codepoint=f'U+{ord(tr):04X}',native_code=code,target_roi=[x,y,w,h],target_record_hex=recbytes(rec).hex(),base_source=source_proof(s['recs'][ord(BASE[tr])],s['image']),donor_sources=[source_proof(s['recs'][ord(c)],s['image']) for c in DONORS[tr]],source_roi_sha256=native_sha(crop(s['image'],rec)),png=png,baseline_pixels_sha256=native_sha(px),baseline_png_sha256=sha((DIR/png).read_bytes()))
   assert read_mask(f,r)==px;f['glyphs'][tr]=r
  fonts[name]=f
 (DIR/'manifest.json').write_text(json.dumps(dict(title='R7XE69',source_bun_sha256=sha(source),baseline_bun_sha256=sha(final),fonts=fonts),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 verify(source,final)
def verify(source,final):
 m=plan();assert sha(source)==m['source_bun_sha256'];a,b=parse(source),parse(final);count=0
 for name,f in m['fonts'].items():
  s,d=a[name],b[name];assert sha(s['atlas'])==f['source_atlas_sha256'] and sha(s['fntg'])==f['source_fntg_sha256']
  assert s['tpk_index']==f['source_tpk_index'] and s['tpk_metadata_offset']==f['source_tpk_metadata_offset'] and s['atlas_offset']==f['source_atlas_offset'] and s['atlas_file_offset']==f['source_atlas_file_offset'] and s['font_index']==f['source_font_index'] and s['fntg_file_offset']==f['source_fntg_file_offset']
  assert len(s['recs'])==198 and len(d['recs'])==204 and all(d['recs'][k]==r for k,r in s['recs'].items())
  used=set()
  for tr,r in f['glyphs'].items():
   code=CODES[tr];rec=d['recs'][code];_,w,h,x,y,*_=rec
   assert r['target_roi']==[x,y,w,h] and recbytes(rec).hex()==r['target_record_hex']
   assert r['base_source']==source_proof(s['recs'][ord(BASE[tr])],s['image']) and r['donor_sources']==[source_proof(s['recs'][ord(c)],s['image']) for c in DONORS[tr]]
   assert native_sha(crop(s['image'],rec))==r['source_roi_sha256']
   got=crop(d['image'],rec)
   if os.environ.get('R7XE69_FONT_MODE')=='generated':assert native_sha(got)==r['baseline_pixels_sha256']
   else:assert got==read_mask(f,r)
   pix={(xx,yy) for yy in range(y,y+h) for xx in range(x,x+w)};assert not used&pix;used|=pix;count+=1
  assert all(s['image'][y][x]==d['image'][y][x] for y in range(256) for x in range(512) if (x,y) not in used),'non-target atlas pixel changed'
 print('EDITABLE NATIVE I4 HATA 0',count,'glyph masks; only exact target ROIs changed')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');a=p.parse_args()
 if a.export:export()
 else:
  import yama_uret as y
  verify(y.BUN.read_bytes(),(ROOT/'yama/riivolution/R7XE69/files/GLOBAL/GLOBALB.BUN').read_bytes())
