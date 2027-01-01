"""Editable native CI4 game glyphs and I4 HOME cells/labels."""
from pathlib import Path
from PIL import Image
import hashlib,json,struct,csv
from format import GAME,SOURCE,OUTPUT_GLYPHS
BASE=GAME/'varliklar/native_fonts';PLAN=BASE/'plan.json'
OUT=GAME/'yama/riivolution/SB3P08/files/nativeWii'
def sha(b):return hashlib.sha256(b).hexdigest()
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def font_export():
 import font
 p=font.P;out=OUT/'msg/ascii/eng';f=(p/'ascii.fnt').read_bytes();nf=(out/'ascii.fnt').read_bytes();t=(p/'ascii_01_ID_HQ.tex').read_bytes();nt=(out/'ascii_01_ID_HQ.tex').read_bytes()
 a,_=font.decode(t);b,_=font.decode(nt);rows=font.parse_fnt(f);nn=font.parse_fnt(nf);assert nn[:184]==rows
 r=dict(source_fnt_sha=sha(f),source_tex_sha=sha(t),target_fnt_sha=sha(nf),target_tex_sha=sha(nt),glyphs=[])
 for gid,(cell,x,y,w) in enumerate(nn[184:],184):
  assert cell>>8==1;box=(x,y,x+22,y+26);old=a.crop(box);im=b.crop(box)
  name=f'game_{gid}.png';im.point(lambda v:v*17).save(BASE/name)
  r['glyphs'].append(dict(gid=gid,code=OUTPUT_GLYPHS.get(gid,''),metric=[cell,x,y,w],roi=list(box),source_crop_sha=sha(old.tobytes()),native_sha=sha(im.tobytes()),png=name))
 return r
def font_apply(r=None,check=False):
 import font
 r=r or read()['game'];f=(font.P/'ascii.fnt').read_bytes();t=(font.P/'ascii_01_ID_HQ.tex').read_bytes()
 assert sha(f)==r['source_fnt_sha'] and sha(t)==r['source_tex_sha'];rows=font.parse_fnt(f);im,_=font.decode(t)
 for q in r['glyphs']:
  assert q['gid']==len(rows) and q['code']==OUTPUT_GLYPHS.get(q['gid'],'')
  box=tuple(q['roi']);assert sha(im.crop(box).tobytes())==q['source_crop_sha']
  png=Image.open(BASE/q['png']);assert png.mode=='L' and png.size==(22,26) and all(v%17==0 for v in png.tobytes())
  cell=png.point(lambda v:v//17)
  if check:assert sha(cell.tobytes())==q['native_sha']
  im.paste(cell,box[:2]);rows.append(tuple(q['metric']))
 nf=bytearray(f[:32]);struct.pack_into('>I',nf,8,len(rows));nf+=b''.join(struct.pack('>4H',*r) for r in rows);nt=font.encode(t,im)
 if check:assert sha(nf)==r['target_fnt_sha'] and sha(nt)==r['target_tex_sha']
 return {'ascii.fnt':bytes(nf),'ascii_01_ID_HQ.tex':nt}
def cell(f,info,gid):
 cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=info
 sh,i=divmod(gid,rows*cols);x0=1+(i%rows)*(cw+1);y0=1+(i//rows)*(ch+1)
 out=[]
 for y in range(ch):
  for x in range(cw):
   xx=x0+x;yy=y0+y;off=ptr+sh*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
   out.append((f[off]&15 if xx%2 else f[off]>>4)*17)
 return bytes(out)
def hbm_export():
 import hbm_menu,hbm_util as h
 src=(hbm_menu.SOURCE/hbm_menu.PATH).read_bytes();dst=(OUT/hbm_menu.PATH).read_bytes()
 a,*_=hbm_menu.split(src);b,*_=hbm_menu.split(dst);ae=h.u8_entries(a);be=h.u8_entries(b)
 r=dict(labels={},glyphs={})
 for row in csv.DictReader((GAME/'ceviri/home_labels.csv').open(encoding='utf8')):
  if row['EN']==row['TR']:continue
  k=row['member'];_,o,n=ae[k];_,p,l=be[k];old=a[o:o+n];new=b[p:p+l];im,_=h.tpl_mask(new)
  assert sha(old)==row['source_sha256'];fn=f'home_{len(r["labels"])}.png';im.save(BASE/fn)
  r['labels'][sha(old)]=dict(member=k,translation=row['TR'],target_sha=sha(new),dimensions=list(im.size),native_sha=sha(im.tobytes()),png=fn)
 k=next(k for k in ae if k.endswith('.brfnt'));_,o,n=ae[k];_,p,l=be[k];old=a[o:o+n];new=b[p:p+l]
 _,am,metrics,info=h.parse_font(old);_,bm,nmetrics,ninfo=h.parse_font(new)
 r['source_font_sha']=sha(old);r['target_font_sha']=sha(new);r['member']=k
 for c,g in bm.items():
  if c in am:continue
  raw=cell(new,ninfo,g);fn=f'home_glyph_{c:04x}.png';Image.frombytes('L',ninfo[:2],raw).save(BASE/fn)
  r['glyphs'][str(c)]=dict(gid=g,metric=list(nmetrics[g]),native_sha=sha(raw),png=fn,dimensions=list(ninfo[:2]))
 return r
def home_label(q,text,check=False):
 import hbm_util as h
 r=read()['home']['labels'][sha(q)];assert text==r['translation']
 im=Image.open(BASE/r['png']);src,off=h.tpl_mask(q);assert im.mode=='L' and im.size==src.size and list(im.size)==r['dimensions']
 raw=im.tobytes();assert all(v%17==0 for v in raw);w,hh=im.size;px=im.load();out=bytearray(q[:off])
 for yy in range(0,hh,8):
  for xx in range(0,w,8):
   for y in range(8):
    for x in range(0,8,2):out.append(px[xx+x,yy+y]//17<<4|px[xx+x+1,yy+y]//17)
 if check:assert sha(raw)==r['native_sha'] and sha(out)==r['target_sha']
 return bytes(out)
def home_glyph(f,code,gid,cw,ch):
 rr=read()['home'];assert sha(f)==rr['source_font_sha'];r=rr['glyphs'][str(code)];assert gid==r['gid'] and [cw,ch]==r['dimensions']
 im=Image.open(BASE/r['png']);assert im.mode=='L' and im.size==(cw,ch) and all(v%17==0 for v in im.tobytes())
 return im,tuple(r['metric'])
def export():
 BASE.mkdir(parents=True,exist_ok=True);p={'game':font_export(),'home':hbm_export()}
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def verify():
 import hbm_menu,hbm_util
 p=read();forbidden=None
 for name,b in font_apply(check=True).items():assert b==(OUT/'msg/ascii/eng'/name).read_bytes()
 old,new=hbm_menu.build();assert new==(OUT/hbm_menu.PATH).read_bytes()
 print('FONT ASSET HATA 0',len(p['game']['glyphs']),'game glyph slots',len(p['home']['glyphs']),'HOME glyphs',len(p['home']['labels']),'HOME labels')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
