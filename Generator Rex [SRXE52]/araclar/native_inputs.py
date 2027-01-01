"""Editable native GFX outlines, HOME glyph/label masks and strap text regions."""
import csv,hashlib,json,mmap,os,struct
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/native_inputs'
def sha(b):return hashlib.sha256(b).hexdigest()
def generated():return os.environ.get('SRXE52_ASSET_MODE')=='generated'
def rows(n):
 with (ROOT/'ceviri'/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def norm(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def native_mat_sha(mat):return sha(bytes(v for row in mat for v in row))
def glyph_data(t):return dict(shape_sha256=sha(t[0]),advance=t[1],bounds_hex=t[2].hex())
def u8members(b):
 assert b[:4]==bytes.fromhex('55aa382d');r=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,r+8)[0];pool=r+12*n;out={}
 for i in range(1,n):
  t,o,l=struct.unpack_from('>III',b,r+12*i)
  if t>>24:continue
  at=pool+(t&0xffffff);name=b[at:b.index(0,at)].decode('ascii');out[name]=(i,o,l,b[o:o+l])
 return out
@lru_cache(maxsize=1)
def plan():
 m=json.loads((DIR/'manifest.json').read_text('utf-8'));assert m['title']=='SRXE52'
 return m
@lru_cache(maxsize=1)
def outlines():return json.loads((DIR/'gfx_outlines.json').read_text('utf-8'))
def shape_for(key):
 import gfxfont as gf
 r=outlines()[key];raw=bytes.fromhex(r['native_hex']);assert sha(raw)==key
 original=gf.shape(raw)
 if norm(original)==norm(r['paths']):return raw
 paths=[[tuple(p[0]),[tuple(x) for x in p[1]]] for p in r['paths']]
 assert paths and all(p[1] for p in paths)
 a,b,c,d=gf.mergebox(original);x,y,u,v=gf.mergebox(paths)
 assert a<=x<=u<=c and b<=y<=v<=d,'editable outline must retain established bounding range'
 out=gf.encode(paths);assert norm(gf.shape(out))==norm(paths);return out
def font_key(name,fid):return name+'#'+str(fid)
def editable_gfx(name,raw,b,q,add):
 if generated():return add
 f=plan()['gfx_fonts'][font_key(name,q[0])]
 assert f['source_gfx_sha256']==sha(raw) and f['source_font_tag_sha256']==sha(b) and f['font_id']==q[0]
 assert set(map(str,add))==set(f['glyphs'])
 out={}
 for c,x in add.items():
  r=f['glyphs'][str(c)];assert glyph_data(x)==r['baseline']
  out[c]=(shape_for(r['outline']),r['advance'],bytes.fromhex(r['bounds_hex']))
 return out
def verify_gfx(name,raw,b,h0,q0,h1,q1):
 f=plan()['gfx_fonts'][font_key(name,h0[0])]
 assert f['source_gfx_sha256']==sha(raw) and f['source_font_tag_sha256']==sha(b) and f['font_id']==h0[0]
 assert set(map(str,set(q1)-set(q0)))==set(f['glyphs'])
 for k in set(q1)-set(q0):
  r=f['glyphs'][str(k)]
  if generated():assert glyph_data(q1[k])==r['baseline']
  else:assert q1[k]==(shape_for(r['outline']),r['advance'],bytes.fromhex(r['bounds_hex']))
def verify_providers(d,source_index):
 from dogrula import resource,tags,fonts
 cache={}
 for f in plan()['gfx_fonts'].values():
  for g in f['glyphs'].values():
   for p in g['source_providers']:
    name=p['asset']
    if name not in cache:
     raw=resource(d,source_index[name])[0][1]
     cache[name]={fonts(b)[0][0]:(sha(b),fonts(b)[1]) for t,b in tags(raw) if t==75}
    h,r=cache[name][p['font_id']];assert h==p['font_tag_sha256'] and glyph_data(r[p['code']])==p['native']
def rfnt_roi(f,gid):
 page,x,y=f._cell(gid) if hasattr(f,'_cell') else (lambda sh_rem:(sh_rem[0],1+(sh_rem[1]%f.rows)*(f.cw+1),1+(sh_rem[1]//f.rows)*(f.ch+1)))(divmod(gid,f.per))
 return [page,x,y,f.cw,f.ch]
def rfnt_meta(f,ch):
 gid=f.gid(ch);return dict(gid=gid,roi=rfnt_roi(f,gid),metric=list(f.metrik(gid)),pixels_sha256=native_mat_sha(f.matris(gid)))
def image_read(meta,mode):
 p=DIR/meta['png'];assert p.resolve().is_relative_to(DIR.resolve())
 with Image.open(p) as im:
  assert im.mode==mode and list(im.size)==meta['size'];return im.copy()
def home_font_mask(data,f,ch,gid,ng,mat):
 if generated():return mat
 m=plan()['home_font'];r=m['glyphs'][ch]
 assert sha(data)==m['source_sha256'] and r['source']==rfnt_meta(f,{'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch]) and r['target_gid']==ng and r['target_roi']==rfnt_roi(f,ng)
 assert native_mat_sha(mat)==r['baseline_pixels_sha256'] and list(f.metrik(gid))==r['metric']
 im=image_read(r,'L');w,h=im.size;b=im.tobytes();assert all(x%17==0 for x in b)
 return [[v//17 for v in b[y*w:(y+1)*w]] for y in range(h)]
def home_label(tpl,tr,name):
 r=plan()['home_labels'][name];assert sha(tpl)==r['source_sha256'] and tr==r['TR']
 im=image_read(r,'L');assert all(v%17==0 for v in im.tobytes());return im
def strap_image(raw,row):
 k=str(row['texture'])+':'+','.join(row[v] for v in ('x0','y0','x1','y1'));r=plan()['strap'][k]
 assert sha(raw)==r['source_sha256'] and row==r['recipe']
 return image_read(r,'RGBA')
def guard_label(name,i,b,pre,txt,rect,fid,maxlen,height):
 if generated():return
 r=plan()['dynamic_labels'][font_key(name,i)]
 assert r['source_tag_sha256']==sha(b) and r['prefix_sha256']==sha(pre) and r['EN']==txt and r['rect']==rect and r['font']==fid and r['maxlen']==maxlen and r['height']==height
def guard_static(row,b):
 if generated():return
 r=plan()['static_label'];assert r['asset']==row['asset'] and r['id']==int(row['id']) and r['source_tag_sha256']==sha(b)
def verify_home(old,new):
 import home
 a,b=u8members(old),u8members(new);m=plan()
 for name,r in m['home_labels'].items():
  src=a[name][3];dest=b[name][3];assert sha(src)==r['source_sha256'] and src[:64]==dest[:64]
  im=home.decode(dest)
  if generated():assert sha(im.tobytes())==r['baseline_pixels_sha256']
  else:assert im.tobytes()==image_read(r,'L').tobytes()
 f=m['home_font'];src=a[f['member']][3];dst=b[f['member']][3];assert sha(src)==f['source_sha256']
 x=home.gfx.Font(src);x.cmap=home.cmap_correct(src)[0];y=home.gfx.Font(dst);y.cmap=home.cmap_correct(dst)[0]
 for ch,r in f['glyphs'].items():
  gid=y.gid(ch);assert gid==r['target_gid'] and rfnt_roi(y,gid)==r['target_roi'] and list(y.metrik(gid))==r['metric']
  base={'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch];assert rfnt_meta(x,base)==r['source']
  got=y.matris(gid)
  if generated():assert native_mat_sha(got)==r['baseline_pixels_sha256']
  else:assert bytes(v*17 for line in got for v in line)==image_read(r,'L').tobytes()
 assert all(x.matris(k)==y.matris(k) and x.metrik(k)==y.metrik(k) for k in set(x.cmap.values()))
 print('EDITABLE HOME HATA 0',len(m['home_labels']),'labels',len(f['glyphs']),'RFNT masks')
def verify_strap(a,b):
 import strap
 info=strap.entries(a)
 for r in plan()['strap'].values():
  n=int(r['recipe']['texture']);w,h,o=info[n];x0,y0,x1,y1=r['roi']
  assert sha(a)==r['source_sha256'] and o==r['texture_offset'] and sha(bytes(v for y in range(y0,y1) for x in range(x0,x1) for v in strap.pixel(a,w,o,x,y)))==r['source_roi_sha256']
  raw=bytes(v for y in range(y0,y1) for x in range(x0,x1) for v in strap.pixel(b,w,o,x,y))
  if generated():assert sha(raw)==r['baseline_pixels_sha256']
  else:assert raw==image_read(r,'RGBA').tobytes()
 print('EDITABLE STRAP HATA 0',len(plan()['strap']),'RGBA8 ROIs')
def verify_dynamic_label(name,cid,fid,pre,en,tr,old,new):
 r=plan()['dynamic_labels'][font_key(name,cid)]
 assert r['source_tag_sha256']==sha(old) and r['prefix_sha256']==sha(pre) and r['EN']==en and r['font']==fid
 if tr==r['TR']:assert r['baseline_target_tag_sha256']==sha(new)
def verify_static_label(row,old,new,en,tr,ea,ta):
 r=plan()['static_label']
 assert r['asset']==row['asset'] and r['source_tag_sha256']==sha(old) and r['EN']==en and r['source_advances']==ea and r['source_view_prefix_hex']==old[:25].hex()
 if tr==r['TR']:assert r['baseline_target_tag_sha256']==sha(new) and r['target_advances']==ta and r['target_view_prefix_hex']==new[:25].hex()
def export():
 import format as fm,gfxfont as gf,gfx_ui_dogrula as gd,gfx_ui_codec as gc,home,strap
 from gfx_static_dogrula import text,codes_for
 DIR.mkdir(parents=True,exist_ok=True);bi,bt,m=gd.recover_base();source_index=fm.index((fm.SOURCE/'Data.pak').read_bytes());patched={r[0]:r for r in fm.index(bi)};finaltail=(ROOT/'yama/riivolution/SRXE52/files/Data.dat.tail').read_bytes();finalidx={r[0]:r for r in fm.index((ROOT/'yama/riivolution/SRXE52/files/Data.pak').read_bytes())}
 fonts={};shapes={};dynamic={};static=None
 ui={(r['asset'],int(r['id'])):r for r in rows('gfx_ui.csv')};sr=rows('gfx_static.csv')[0]
 basechars={'Ç':'C','Ğ':'G','İ':'I','Ö':'O','Ş':'S','Ü':'U','ç':'c','ğ':'g','ı':'i','ö':'o','ş':'s','ü':'u','â':'a','î':'i','û':'u','Â':'A','Î':'I','Û':'U'}
 with (fm.SOURCE/'Data.dat').open('rb') as h,mmap.mmap(h.fileno(),0,access=mmap.ACCESS_READ) as d:
  lib=gf.Fonts(d,source_index);source_tags={}
  for rec in source_index:
   if rec[1]!='Flash_Resource':continue
   raw=fm.asset(d,rec)[0][1]
   for t,st,at,b in gf.tags(raw):
    if t==75:
     q=gf.font(b);source_tags[rec[0],q[0]]=sha(b)
  def provider(fam,code,value):
   for (name,fid),q in lib.records.items():
    if (q[3],q[1]&3)==fam and q[4].get(code)==value:return dict(asset=name,font_id=fid,font_tag_sha256=source_tags[name,fid],code=code,native=glyph_data(value))
   raise AssertionError((fam,code))
  for rec in source_index:
   name=rec[0]
   if rec[1]!='Flash_Resource':continue
   raw=fm.asset(d,rec)[0][1];q=list(patched[name])
   if q[2]>=m['base']:
    q[2]-=m['base'];base=fm.asset(bt,q)[0][1]
   else:base=raw
   q=list(finalidx[name])
   if q[2]>=m['base']:
    q[2]-=m['base'];final=fm.asset(finaltail,q)[0][1]
   else:final=raw
   for (t,st,at,b),(_,_,_,c),(_,_,_,end) in zip(gf.tags(raw),gf.tags(base),gf.tags(final)):
    if t==75 and b!=c:
     old=gf.font(b);new=gf.font(c);fam=(old[3],old[1]&3);available=dict(lib.families[fam])|old[4];add={}
     for code,v in new[4].items():
      if code in old[4]:continue
      sh,adv,bd=v;key=sha(sh);paths=gf.shape(sh)
      if key not in shapes:shapes[key]=dict(native_hex=sh.hex(),paths=paths)
      if code in available:
       assert available[code]==v;prov=[provider(fam,code,v)];recipe='source family glyph copy'
      else:
       char=chr(code);assert gf.synth(char,available)==v
       bc=ord(basechars[char]);prov=[provider(fam,bc,available[bc])];recipe='source family synthetic accent'
       donor=('Ç' if char.isupper() else 'ç') if char in 'ÇçŞş' else ('Ï' if char.isupper() else 'ï') if char in 'İÖÜöü' else None
       if donor and ord(donor) in available:prov.append(provider(fam,ord(donor),available[ord(donor)]))
      add[str(code)]=dict(outline=key,advance=adv,bounds_hex=bd.hex(),baseline=glyph_data(v),recipe=recipe,source_providers=prov)
     assert add
     fonts[font_key(name,old[0])]=dict(asset=name,font_id=old[0],family_name_hex=old[3].hex(),flags=old[1],source_gfx_sha256=sha(raw),source_font_tag_sha256=sha(b),source_glyph_count=len(old[4]),glyphs=add)
    elif t==37:
     i,fid,rect,height,maxlen,pre,en,fl,cl,var=gc.edit(b);r=ui.get((name,i))
     if r:
      assert b==c and gc.edit(end)[6]==r['TR'];dynamic[font_key(name,i)]=dict(asset=name,id=i,font=fid,rect=rect,height=height,maxlen=maxlen,prefix_sha256=sha(pre),source_tag_sha256=sha(b),baseline_target_tag_sha256=sha(end),EN=en,TR=r['TR'],variable=var,flags=list(fl))
    elif t==11 and name==sr['asset'] and int.from_bytes(b[:2],'little')==int(sr['id']):
     assert b==c and sha(b)==sr['source_sha']
     codes=next(codes_for(v) for t,_,_,v in gf.tags(base) if t==75 and int.from_bytes(v[:2],'little')==int(sr['font']))
     en,ea=text(b,codes);tr,ta=text(end,codes);assert en==sr['EN'] and tr==sr['TR']
     static=dict(asset=name,id=int(sr['id']),font=int(sr['font']),source_tag_sha256=sha(b),baseline_target_tag_sha256=sha(end),EN=en,TR=tr,source_advances=ea,target_advances=ta,source_view_prefix_hex=b[:25].hex(),target_view_prefix_hex=end[:25].hex())
 assert len(fonts)==41 and sum(len(f['glyphs']) for f in fonts.values())==410 and len(shapes)==159 and len(dynamic)==111 and static
 (DIR/'gfx_outlines.json').write_text(json.dumps(shapes,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 actual=ROOT/'yama/riivolution/SRXE52/files';a=u8members((fm.SOURCE/'hbm/layout/ENG').read_bytes());b=u8members((actual/'hbm/layout/ENG').read_bytes())
 labels={};rfnt={}
 for r in rows('home_grafik.csv'):
  name=r['dosya'];src=a[name][3];dst=b[name][3];im=home.decode(dst);png='home_'+name+'.png';im.save(DIR/png)
  labels[name]=dict(source_sha256=sha(src),source_member_index=a[name][0],source_member_offset=a[name][1],source_header_sha256=sha(src[:64]),size=list(im.size),png=png,EN=r['EN'],TR=r['TR'],baseline_pixels_sha256=sha(im.tobytes()))
 fn=next(n for n,v in a.items() if v[3][:4]==b'RFNT');src=a[fn][3];dst=b[fn][3];x=home.gfx.Font(src);x.cmap=home.cmap_correct(src)[0];y=home.gfx.Font(dst);y.cmap=home.cmap_correct(dst)[0]
 for ch in sorted(set(y.cmap)-set(x.cmap)):
  char=chr(ch);gid=y.gid(char);base={'ö':'o','ğ':'g','ı':'i','ş':'s'}[char];mat=y.matris(gid);png=f'home_font_U{ch:04X}.png';Image.frombytes('L',(y.cw,y.ch),bytes(v*17 for line in mat for v in line)).save(DIR/png)
  rfnt[char]=dict(target_gid=gid,target_roi=rfnt_roi(y,gid),source=rfnt_meta(x,base),metric=list(y.metrik(gid)),size=[y.cw,y.ch],png=png,baseline_pixels_sha256=native_mat_sha(mat))
 homefont=dict(member=fn,source_sha256=sha(src),source_geometry=[x.fmt,x.sheets,x.rows,x.cols,x.cw,x.ch,x.tw,x.th],glyphs=rfnt)
 raw=(fm.SOURCE/strap.PATH).read_bytes();dest=(actual/strap.PATH).read_bytes();ss={}
 for r in rows('strap.csv'):
  n=int(r['texture']);w,h,o=strap.entries(raw)[n];x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));key=str(n)+':'+','.join(r[v] for v in ('x0','y0','x1','y1'))
  px=bytes(v for y in range(y0,y1) for x in range(x0,x1) for v in strap.pixel(dest,w,o,x,y));png='strap_'+key.replace(':','_').replace(',','_')+'.png';Image.frombytes('RGBA',(x1-x0,y1-y0),px).save(DIR/png)
  ss[key]=dict(recipe=r,source_sha256=sha(raw),texture_offset=o,roi=[x0,y0,x1,y1],size=[x1-x0,y1-y0],png=png,source_roi_sha256=sha(bytes(v for y in range(y0,y1) for x in range(x0,x1) for v in strap.pixel(raw,w,o,x,y))),baseline_pixels_sha256=sha(px))
 assert len(labels)==14 and len(rfnt)==4 and len(ss)==4
 (DIR/'manifest.json').write_text(json.dumps(dict(title='SRXE52',gfx_fonts=fonts,dynamic_labels=dynamic,static_label=static,home_labels=labels,home_font=homefont,strap=ss),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('EXPORTED 410 native glyph placements /159 editable shapes, 111 dynamic +1 static text proof, 4 RFNT +14 HOME +4 strap PNG')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');a=p.parse_args()
 if a.export:export()
 else:
  import format as fm
  actual=ROOT/'yama/riivolution/SRXE52/files';verify_home((fm.SOURCE/'hbm/layout/ENG').read_bytes(),(actual/'hbm/layout/ENG').read_bytes());verify_strap((fm.SOURCE/'StrapReminder/en.tpl').read_bytes(),(actual/'StrapReminder/en.tpl').read_bytes())
