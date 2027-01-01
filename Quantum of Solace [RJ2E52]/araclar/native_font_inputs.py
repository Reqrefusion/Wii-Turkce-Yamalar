"""Editable native RJ2E52 alpha masks, outline paths and code swap proof."""
import hashlib,json,os
from pathlib import Path
from functools import lru_cache
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/native_font_inputs'
def sha(b):return hashlib.sha256(b).hexdigest()
def norm(x):return json.dumps(x,separators=(',',':'))
def generated():return os.environ.get('RJ2E52_FONT_MODE')=='generated'
class Reader:
 def __init__(self,b):self.b=b;self.p=0
 def read(self,n,signed=False):
  q=0
  for _ in range(n):q=q*2+((self.b[self.p//8]>>(7-self.p%8))&1);self.p+=1
  return q-(1<<n) if signed and n and q>>(n-1) else q
class Writer:
 def __init__(self):self.b=bytearray();self.p=0
 def write(self,v,n):
  v&=(1<<n)-1
  for i in range(n-1,-1,-1):
   if self.p%8==0:self.b.append(0)
   self.b[-1]|=((v>>i)&1)<<(7-self.p%8);self.p+=1
def shape(raw):
 r=Reader(raw);f,l=r.read(4),r.read(4);assert (f,l)==(1,0)
 commands=[]
 while True:
  if not r.read(1):
   flag=r.read(5)
   if not flag:break
   assert not flag&16 and not flag&8
   move=None
   if flag&1:
    n=r.read(5);move=[r.read(n,True),r.read(n,True)]
   fill0=r.read(f) if flag&2 else None
   fill1=r.read(f) if flag&4 else None
   commands.append(['style',flag,move,fill0,fill1])
  else:
   straight=r.read(1);n=r.read(4)+2
   if straight:
    if r.read(1):dx,dy=r.read(n,True),r.read(n,True)
    elif r.read(1):dx,dy=0,r.read(n,True)
    else:dx,dy=r.read(n,True),0
    commands.append(['l',dx,dy])
   else:commands.append(['q',*(r.read(n,True) for _ in range(4))])
 return commands
def encode(commands):
 w=Writer();w.write(1,4);w.write(0,4)
 def bits(v):return max(2,abs(v).bit_length()+1)
 for kind,*ds in commands:
  if kind=='style':
   flag,move,fill0,fill1=ds;assert 0<flag<8
   w.write(0,1);w.write(flag,5)
   if flag&1:
    x,y=move;n=max(bits(x),bits(y));assert n<=31;w.write(n,5);w.write(x,n);w.write(y,n)
   if flag&2:w.write(fill0,1)
   if flag&4:w.write(fill1,1)
  else:
   assert kind in ('l','q') and len(ds)==(2 if kind=='l' else 4)
   w.write(1,1);w.write(kind=='l',1);n=max(bits(v) for v in ds);assert n<=17;w.write(n-2,4)
   if kind=='l':w.write(1,1)
   for v in ds:w.write(v,n)
 w.write(0,6);out=bytes(w.b);assert norm(shape(out))==norm(commands);return out
def bounds(commands):
 x=y=0;xx=[];yy=[]
 for kind,*ds in commands:
  if kind=='style':
   if ds[1] is not None:x,y=ds[1];xx.append(x);yy.append(y)
  else:
   for i in range(0,len(ds),2):x+=ds[i];y+=ds[i+1];xx.append(x);yy.append(y)
 assert xx and yy
 return min(xx),min(yy),max(xx),max(yy)

def read_fonts(path):
 from gfx_font_lib import gfx_read,parse_tags,parse_font_body,parse_fti
 h,r=gfx_read(str(path));tags,_=parse_tags(r)
 return next(parse_font_body(b) for _,c,_,b,_ in tags if c==75),{t.tid:t for t in [parse_fti(b) for _,c,_,b,_ in tags if c==1002]}
def glyph(f,i):return dict(gid=i,code=f.codes[i],shape_sha256=sha(f.shapes[i]),advance=f.adv[i],bounds=list(f.bounds[i]))
def cell(ts,tid,slot):
 t=ts[tid];return dict(tid=tid,slot=slot,page=t.name.decode(),rect=[round(v*128) for v in t.tgs[slot][:4]],origin=[round(v*128) for v in t.tgs[slot][4:]],format=t.fmt,width=t.w,height=t.h)
def crop(path,rec):
 from gfx_font_lib import dds_read
 h,w,H,p,tail=dds_read(str(path));x,y,X,Y=rec['rect'];a=np.frombuffer(p,dtype=np.uint8).reshape(H,w,4)
 return a[y:Y,x:X,3].copy()
def export(source,out,fonts,full):
 from font_patch import TR_MAP,UNI,BASE,glyph_map
 data={'title':'RJ2E52','subset':{},'full':{}}
 DIR.mkdir(parents=True,exist_ok=True)
 for name in fonts:
  F,T=read_fonts(source/name);f,t=read_fonts(out/name);m=glyph_map(T);M=glyph_map(t)
  item={'source_gfx_sha256':sha((source/name).read_bytes()),'baseline_gfx_sha256':sha((out/name).read_bytes()),'font_id':F.fid,'glyphs':{}}
  for bc,ch in TR_MAP.items():
   i=F.codes.index(bc);j=F.codes.index(ord(BASE[ch]));u=f.codes.index(UNI[ch]);assert i==f.codes.index(bc) and M[i]==M[u]==m[i]
   a=cell(T,*m[i]);b=cell(t,*M[i]);assert a['rect']==b['rect'] and a['page']==b['page']
   base=cell(T,*m[j]);s=source/a['page'];o=out/a['page'];v=crop(o,b);r=crop(s,a)
   assert v.any() and not np.array_equal(v,r)
   assert f.shapes[i]==f.shapes[u]==F.shapes[j] and f.adv[i]==f.adv[u]==F.adv[j] and f.bounds[i]==f.bounds[u]==F.bounds[j]
   raw=f.shapes[i];commands=shape(raw);assert norm(shape(encode(commands)))==norm(commands)
   png=f'{Path(name).stem}_{bc:02x}.png';Image.fromarray(v).save(DIR/png)
   item['glyphs'][str(bc)]={'char':ch,'unicode':UNI[ch],'source_slot':glyph(F,i),'source_base':glyph(F,j),'source_base_atlas':base,'source_cell':a,'target_cell':b,'source_page_sha256':sha(s.read_bytes()),'source_alpha_sha256':sha(r.tobytes()),'baseline_page_sha256':sha(o.read_bytes()),'baseline_alpha_sha256':sha(v.tobytes()),'png':png,'target':glyph(f,i),'unicode_gid':u,'shape_hex':raw.hex(),'commands':commands,'vector_note':'exact unaccented source base outline; Turkish visible marks reside in edited atlas alpha, not vector fallback'}
  data['subset'][name]=item
 F,T=read_fonts(source/full);f,t=read_fonts(out/full);m=glyph_map(T);M=glyph_map(t)
 data['full']={'name':full,'source_gfx_sha256':sha((source/full).read_bytes()),'baseline_gfx_sha256':sha((out/full).read_bytes()),'swaps':[]}
 for bc,ch in TR_MAP.items():
  u=UNI[ch];i=F.codes.index(bc);j=F.codes.index(u);assert f.codes[i]==u and f.codes[j]==bc
  assert f.shapes==F.shapes and f.bounds==F.bounds and f.adv==F.adv and m==M
  data['full']['swaps'].append({'byte':bc,'unicode':u,'source_byte':glyph(F,i),'source_unicode':glyph(F,j),'source_byte_atlas':cell(T,*m[i]),'source_unicode_atlas':cell(T,*m[j]),'target_byte_gid':j,'target_unicode_gid':i})
 (DIR/'manifest.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+chr(10),encoding='utf8')
 print('Exported native alpha masks:',sum(len(v['glyphs']) for v in data['subset'].values()),'and six native alias swaps')
@lru_cache(maxsize=1)
def plan():return json.loads((DIR/'manifest.json').read_text(encoding='utf8'))
def target_pages(name):
 return {r['source_cell']['tid'] for r in plan()['subset'][name]['glyphs'].values()}
def read_asset(name,bc,font,ftis,pages,srcgfx):
 from font_patch import glyph_map
 item=plan()['subset'][name];r=item['glyphs'][str(bc)];i=font.codes.index(bc);j=r['source_base']['gid'];gidmap=glyph_map(ftis)
 assert sha(Path(srcgfx).read_bytes())==item['source_gfx_sha256'] and font.fid==item['font_id'] and glyph(font,i)==r['source_slot'] and glyph(font,j)==r['source_base']
 a=cell(ftis,*gidmap[i]);assert a==r['source_cell'] and cell(ftis,*gidmap[j])==r['source_base_atlas']
 pg=pages[a['tid']];x,y,X,Y=a['rect'];assert sha(pg['hdr']+pg['pix'].tobytes()+pg['tail'])==r['source_page_sha256'] or sha(pg['pix'][y:Y,x:X,3].tobytes())==r['source_alpha_sha256']
 assert sha(pg['pix'][y:Y,x:X,3].tobytes())==r['source_alpha_sha256']
 with Image.open(DIR/r['png']) as im:
  assert im.mode=='L' and im.size==(X-x,Y-y);alpha=np.array(im)
 assert alpha.any()
 raw=bytes.fromhex(r['shape_hex']);assert sha(raw)==r['target']['shape_sha256'] and raw==font.shapes[j]
 if norm(shape(raw))!=norm(r['commands']):
  raw=encode(r['commands'])
 return r,alpha,raw
def verify(source,out):
 from font_patch import TR_MAP,UNI,BASE,glyph_map
 count=0
 for name,item in plan()['subset'].items():
  F,T=read_fonts(source/name);f,t=read_fonts(out/name);m=glyph_map(T);M=glyph_map(t)
  assert sha((source/name).read_bytes())==item['source_gfx_sha256'] and len(f.codes)==len(F.codes)+6
  assert f.codes[:len(F.codes)]==F.codes and f.kerning==F.kerning
  edited=set()
  for bc,ch in TR_MAP.items():
   r=item['glyphs'][str(bc)];i=f.codes.index(bc);u=f.codes.index(UNI[ch]);j=F.codes.index(ord(BASE[ch]));edited.add(i)
   assert glyph(F,i)==r['source_slot'] and glyph(F,j)==r['source_base']
   a=cell(T,*m[i]);b=cell(t,*M[i]);assert a==r['source_cell'] and b==r['target_cell'] and M[i]==M[u]==m[i]
   raw=bytes.fromhex(r['shape_hex']);expected=raw if norm(shape(raw))==norm(r['commands']) else encode(r['commands'])
   assert f.shapes[i]==f.shapes[u]==expected and f.adv[i]==f.adv[u]==r['target']['advance'] and f.bounds[i]==f.bounds[u]==r['target']['bounds']
   assert sha((source/a['page']).read_bytes())==r['source_page_sha256'] and sha(crop(source/a['page'],a).tobytes())==r['source_alpha_sha256']
   with Image.open(DIR/r['png']) as im:
    assert im.mode=='L'
    expected=np.array(im)
    if bc==0xC4:
     from font_dot_repair import repaired
     expected=repaired(name,expected,source/name)
    assert crop(out/b['page'],b).tobytes()==expected.tobytes()
   count+=1
  from gfx_font_lib import dds_read
  for name_page in {r['target_cell']['page'] for r in item['glyphs'].values()}:
   h,w,H,p,tail=dds_read(str(source/name_page));h2,w2,H2,p2,tail2=dds_read(str(out/name_page))
   assert (h,w,H,tail)==(h2,w2,H2,tail2)
   a=np.frombuffer(p,dtype=np.uint8).reshape(H,w,4).copy();b=np.frombuffer(p2,dtype=np.uint8).reshape(H,w,4)
   for r in item['glyphs'].values():
    if r['target_cell']['page']==name_page:
     x,y,X,Y=r['target_cell']['rect'];a[y:Y,x:X,3]=b[y:Y,x:X,3]
   assert np.array_equal(a,b)
  assert all((f.shapes[i],f.adv[i],f.bounds[i],M[i])==(F.shapes[i],F.adv[i],F.bounds[i],m[i]) for i in range(len(F.codes)) if i not in edited and i in m)
 full=plan()['full'];name=full['name'];F,T=read_fonts(source/name);f,t=read_fonts(out/name)
 assert sha((source/name).read_bytes())==full['source_gfx_sha256'] and f.shapes==F.shapes and f.adv==F.adv and f.bounds==F.bounds and f.kerning==F.kerning and glyph_map(T)==glyph_map(t)
 codes=list(F.codes)
 for r in full['swaps']:
  i=r['source_byte']['gid'];j=r['source_unicode']['gid'];assert glyph(F,i)==r['source_byte'] and glyph(F,j)==r['source_unicode'];codes[i],codes[j]=codes[j],codes[i]
 assert codes==f.codes
 print(f'Native editable masks/outline aliases: {count} cells, 36 outline mappings, 6 unchanged native full-font swaps')
if __name__=='__main__':
 import yama_uret as Y
 export(Y.KAYNAK/'scaleform',Y.FILES/'scaleform',Y.FONT_DOSYALAR,Y.FONT_TAM)
 verify(Y.KAYNAK/'scaleform',Y.FILES/'scaleform')
