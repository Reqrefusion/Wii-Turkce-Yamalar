"""Actual native MotionPlus RFNT, HOME I4/RFNT and strap RGB5A3 masks."""
import json,hashlib,struct,csv
from functools import lru_cache
from PIL import Image
from native_abe import ROOT
BASE=ROOT/'varliklar/sdk_native';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RD2X41/files'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def members(d):
 import home
 root=home.u32(d,4);cnt=home.u32(d,root+8);names=root+12*cnt
 for i in range(1,cnt):
  t,o,n=struct.unpack_from('>III',d,root+i*12)
  if not t>>24:
   pos=names+(t&0xffffff);yield d[pos:d.index(0,pos)].decode(),d[o:o+n]
def save_cell(font,gid,fn):
 mat=font.matris(gid);w,h=len(mat[0]),len(mat);raw=bytes(v*17 for row in mat for v in row);Image.frombytes('L',(w,h),raw).save(BASE/fn)
 return dict(gid=gid,metric=list(font.metrik(gid)),dimensions=[w,h],native_sha=sha(raw),png=fn,roi=list(font.hucre(gid)))
def cell(r):
 im=Image.open(BASE/r['png']);assert im.mode=='L' and list(im.size)==r['dimensions'] and all(v%17==0 for v in im.tobytes())
 w,h=im.size;raw=im.tobytes();return [[v//17 for v in raw[y*w:(y+1)*w]] for y in range(h)]
def strap_crop(raw,box):
 import strap
 w,h,o=strap.info(raw);x,y,X,Y=box
 return b''.join(struct.pack('<H',struct.unpack_from('>H',raw,strap.pos(w,o,a,b))[0]) for b in range(y,Y) for a in range(x,X))
def donor_proof(name,code,mask):
 import motionplus as m,home
 c=chr(code)
 if c in m.TARGETS:return None
 a=home.gfx.Font((m.FONTS/name).read_bytes());local=m.TEMP/'kaynak/DATA/files/sys/mpls_movie/font'
 other=next(n for n in m.FONT_NAMES if n!=name);sc=39 if code==8217 else code
 refs=[(z,home.gfx.Font(z.read_bytes())) for n in (name,other) for z in sorted(local.glob('*/'+n))]
 path,f=next((path,f) for path,f in refs if sc in f.cmap);gid=f.cmap[sc]
 mat=home.gfx.glyph_planes(f,gid)[0];im=Image.new('L',(f.cw,f.ch));im.putdata([v*17 for row in mat for v in row])
 if (f.cw,f.ch,f.baseline)!=(a.cw,a.ch,a.baseline):im=im.resize((a.cw,a.ch),Image.Resampling.LANCZOS);im=im.point(lambda x:round(x/17)*17)
 assert mask.tobytes()==im.tobytes()
 return dict(file=path.relative_to(local).as_posix(),sha=sha(path.read_bytes()),code=sc,gid=gid,metric=list(f.metrik(gid)))
def export():
 import home,red_home,motionplus as m,strap
 BASE.mkdir(parents=True,exist_ok=True);p=dict(motionplus={},home_labels={},home_glyphs={},strap={})
 for name in m.FONT_NAMES:
  old=(m.FONTS/name).read_bytes();new=(OUT/name).read_bytes();a=home.gfx.Font(old);b=home.gfx.Font(new)
  assert a.fmt==b.fmt==0 and a.cw==b.cw and a.ch==b.ch and a.ptr==b.ptr
  rr=[]
  for code,gid in b.cmap.items():
   if code in a.cmap:continue
   q=save_cell(b,gid,f'{name}_{code:04x}.png');q['code']=code
   proof=donor_proof(name,code,Image.open(BASE/q['png']))
   if proof:q['source_donor']=proof
   rr.append(q)
  r=dict(source_sha=sha(old),target_sha=sha(new),dimensions=[b.cw,b.ch],source_atlas_sha=sha(a.tex),target_atlas_sha=sha(b.tex),prefix=new[:b.ptr].hex(),suffix=new[b.ptr+len(b.tex):].hex(),atlas_size=len(b.tex),glyphs=rr)
  p['motionplus'][name]=r
 a=dict(members(red_home.source('homeBtn_ENG.arc')));b=dict(members((OUT/'HomeButton2/homeBtn_ENG.arc').read_bytes()));rr={x['dosya']:x['TR'] for x in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
 for n,old in a.items():
  new=b[n]
  if old==new:continue
  if old[:4]==b'RFNT':
   aa,_=home.cmap_correct(old);bb,_=home.cmap_correct(new);f=home.gfx.Font(new);f.cmap=bb;src=home.gfx.Font(old);src.cmap=aa
   for c,g in bb.items():
    if c in aa:continue
    q=save_cell(f,g,f'home_glyph_{c:04x}.png');donor={'\u00f6':ord('o'),'\u011f':ord('g'),'\u0131':ord('i'),'\u015f':ord('s')}[chr(c)]
    q.update(source_sha=sha(old),target_sha=sha(new),donor=donor,donor_gid=aa[donor],donor_metric=list(src.metrik(aa[donor])),blank_sha=sha(bytes(v for row in src.matris(g) for v in row)))
    p['home_glyphs'][str(c)]=q
  else:
   im=home.decode(new);fn=f'home_{len(p["home_labels"]):02}.png';im.save(BASE/fn)
   p['home_labels'][sha(old)]=dict(member=n,translation=rr[n],target_sha=sha(new),dimensions=list(im.size),native_sha=sha(im.tobytes()),png=fn)
 for r in csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig')):
  n=r['file'];old=(strap.SOURCE/strap.PREFIX/'noa'/n).read_bytes();new=(OUT/strap.PREFIX/'noa'/n).read_bytes()
  assert (strap.SOURCE/strap.PREFIX/'noe'/n).read_bytes()==old and (OUT/strap.PREFIX/'noe'/n).read_bytes()==new
  box=tuple(map(int,(r['x0'],r['y0'],r['x1'],r['y1'])));x,y,X,Y=box;raw=strap_crop(new,box);fn=f'strap_{len(p["strap"]):02}_{r["style"]}.png'
  Image.frombytes('I;16',(X-x,Y-y),raw).save(BASE/fn)
  t=p['strap'].setdefault(n,dict(source_sha=sha(old),target_sha=sha(new),rows=[]));t['rows'].append(dict(roi=list(box),source_roi_sha=sha(strap_crop(old,box)),native_sha=sha(raw),translation=r['TR'],png=fn))
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def motionplus(name):
 import motionplus as m,home
 old=(m.FONTS/name).read_bytes();r=read()['motionplus'][name];assert sha(old)==r['source_sha']
 a=home.gfx.Font(old);assert sha(a.tex)==r['source_atlas_sha']
 # Exact target native metadata shell, not original atlas; source planes are copied.
 b=home.gfx.Font(bytes.fromhex(r['prefix'])+bytes(a.tex)+bytes(r['atlas_size']-len(a.tex))+bytes.fromhex(r['suffix']))
 assert all(b.cmap[c]==g and b.metrik(g)==a.metrik(g) for c,g in a.cmap.items())
 for q in r['glyphs']:
  gid=q['gid'];assert b.cmap[q['code']]==gid and list(b.metrik(gid))==q['metric'] and list(b.hucre(gid))==q['roi'];b.matris_yaz(gid,cell(q))
 b.f[b.ptr:b.ptr+len(b.tex)]=b.tex
 return bytes(b.f)
def home_label(tpl,tr):
 import home
 r=read()['home_labels'][sha(tpl)];assert tr==r['translation'];im=Image.open(BASE/r['png'])
 assert im.mode=='L' and im.size==home.decode(tpl).size and all(v%17==0 for v in im.tobytes());w,h=im.size;px=im.load();off=struct.unpack_from('>I',tpl,28)[0];out=bytearray(tpl[:off])
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for y in range(8):
    for x in range(0,8,2):out.append(px[xx+x,yy+y]//17<<4|px[xx+x+1,yy+y]//17)
 return bytes(out)
def home_glyph(data,f,ch,gid,ng):
 r=read()['home_glyphs'][str(ord(ch))];assert sha(data)==r['source_sha'] and gid==r['donor_gid'] and ng==r['gid'] and list(f.metrik(gid))==r['donor_metric']==r['metric']
 assert sha(bytes(v for row in f.matris(ng) for v in row))==r['blank_sha']
 return cell(r)
def strap_apply(raw,rows):
 import strap
 r=read()['strap'][rows[0]['file']];assert sha(raw)==r['source_sha'];w,h,o=strap.info(raw);out=bytearray(raw)
 for row,q in zip(rows,r['rows']):
  x,y,X,Y=q['roi'];assert row['TR']==q['translation'] and sha(strap_crop(raw,(x,y,X,Y)))==q['source_roi_sha']
  im=Image.open(BASE/q['png']);assert im.size==(X-x,Y-y)
  for b in range(y,Y):
   for a in range(x,X):
    off=strap.pos(w,o,a,b);v=im.getpixel((a-x,b-y));src=struct.unpack_from('>H',raw,off)[0]
    red,g,blue,alpha=strap.color(src)
    assert not (row['style']=='cyan' and red>blue) or v==src
    struct.pack_into('>H',out,off,v)
 return bytes(out)
def verify():
 import motionplus as m,red_home,strap
 r=read()
 for name in m.FONT_NAMES:
  assert motionplus(name)==(OUT/name).read_bytes()
  for g in r['motionplus'][name]['glyphs']:
   proof=donor_proof(name,g['code'],Image.open(BASE/g['png']))
   assert proof==g.get('source_donor')
 for n,b in red_home.payloads().items():assert b==(OUT/n).read_bytes()
 for n,b in strap.payloads().items():assert b==(OUT/n).read_bytes()
 print('SDK ASSET HATA 0',sum(len(q['glyphs']) for q in r['motionplus'].values()),'MP glyphs',len(r['home_glyphs']),'HOME glyphs',len(r['home_labels']),'I4 labels',sum(len(q['rows']) for q in r['strap'].values()),'strap ROIs')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
