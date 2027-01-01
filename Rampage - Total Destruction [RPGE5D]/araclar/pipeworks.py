import pathlib,struct,re,csv,sys
from collections import namedtuple
from PIL import Image, ImageDraw
ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RPGE5D\kaynak')
ID='RPGE5D'
TEXT_FILES={'Shell/Loading.bdg':'common','Shell/Loading_Controller.bdg':'common','Shell/VShell.bdg':'common','Shell/MemoryCard.bdg':'memory','Shell/Shell.bdg':'shell','Game/WorldGui.bdg':'world'}
for name in ['Chicago','Dallas','HongKong','LasVegas','London','LosAngeles','NewYork','SanFrancisco']:TEXT_FILES['Game/'+name+'.bdg']=name
SIG=lambda x:re.findall(r'\x0b[^\x0b]*\x0b|%[a-zA-Z]|\n',x)
def u32(b,o):return struct.unpack_from('>I',b,o)[0]
def align(x,a=4):return (x+a-1)//a*a
def cstr(b,o):
 end=b.index(0,o);return b[o:end]
def tables(b,typ):
 for m in re.finditer(rb'\x00\x00\x00\x04\x00\x00\x00\x09\x00\x00',b):
  q=m.start(); n=u32(b,q+8);base=q-28
  if not 1<=n<=10000 or u32(b,q+12)!=84 or u32(b,q+16)-84!=4*n:continue
  tabs=[u32(b,q+12+j*4) for j in range(10)]
  assert all(tabs[k]==84+k*4*n for k in range(10))
  pts=[[base+u32(b,base+t+4*i) for i in range(n)] for t in tabs]
  assert all(base+84+40*n<=off<len(b) for p in pts for off in p)
  key=[cstr(b,a).decode('ascii') for a in pts[0]]
  name=typ if typ!='world' else ('common' if n==85 else 'game')
  yield name,base,tabs,pts,key
def load_rows(root=ROOT):
 with (root/'ceviri/loc.csv').open(encoding='utf-8-sig',newline='') as f:
  rows=list(csv.DictReader(f))
 d={(x['table'],int(x['index'])):x for x in rows}
 assert len(d)==len(rows)==503
 return d
def patch_loc(b,typ,rows):
 out=bytearray(b); ranges=[];changed=0
 for name,base,tabs,pts,keys in tables(b,typ):
  first=min(pts[1]);last=min(pts[2]); assert first<last
  assert all(first<=x<last for x in pts[1])
  assert all(not first<=x<last for p in pts[:1]+pts[2:] for x in p)
  pool=bytearray(); refs={}
  for i,(key,old) in enumerate(zip(keys,pts[1])):
   row=rows[name,i];en=cstr(b,old).decode('cp1252');assert row['key']==key and row['EN']==en
   tr=row['TR'];assert SIG(tr)==SIG(en)
   v=tr.encode('cp1254');assert b'\0' not in v
   if v not in refs:
    refs[v]=len(pool)+first-base;pool+=v+b'\0';pool+=b'\0'*(align(len(pool))-len(pool))
   struct.pack_into('>I',out,base+tabs[1]+i*4,refs[v])
   changed+=v!=cstr(b,old)
  assert len(pool)<=last-first,(name,len(pool),last-first)
  out[first:last]=pool+b'\0'*(last-first-len(pool))
  ranges.append((base+tabs[1],base+tabs[1]+len(keys)*4));ranges.append((first,last))
 return bytes(out),ranges,changed
# BDG section descriptors: native 18-byte records in platform 0, metadata/group tables before data.
def bdg(b):
 assert b.startswith(b'Pipeworks Bundle File version 1.4')
 n=u32(b,0x60);a=u32(b,0x68);asz=u32(b,0x6c);t=u32(b,0x70);tsz=u32(b,0x74)
 assert len(b)>=t+tsz and a+asz<=t
 rec=[]
 for i in range(n):
  q=0x78+i*18;idx,off,size,to,ts=struct.unpack_from('>HIIII',b,q)
  assert idx==i and off+size<=asz and to+ts<=tsz
  rec.append((off,size,to,ts))
 assert all(rec[i][0]+rec[i][1]<=rec[i+1][0] and rec[i][2]+rec[i][3]<=rec[i+1][2] for i in range(n-1))
 return a,t,rec
def gxsize(w,h,kind):
 bw,bh,bytespp=(8,4,1) if kind==1 else (4,4,2)
 return align(w,bw)*align(h,bh)*bytespp
def gx_decode(raw,w,h,kind):
 bw,bh,pp=(8,4,1) if kind==1 else (4,4,2)
 aw,ah=align(w,bw),align(h,bh);assert len(raw)==aw*ah*pp
 # use integer image to preserve actual 16-bit pixels exactly
 im=Image.new('I',(aw,ah));pix=im.load();i=0
 for y in range(0,ah,bh):
  for x in range(0,aw,bw):
   for yy in range(bh):
    for xx in range(bw):
     pix[x+xx,y+yy]=int.from_bytes(raw[i:i+pp],'big');i+=pp
 return im
def gx_encode(im,kind):
 bw,bh,pp=(8,4,1) if kind==1 else (4,4,2);w,h=im.size;assert w%bw==h%bh==0
 p=im.load();out=bytearray()
 for y in range(0,h,bh):
  for x in range(0,w,bw):
   for yy in range(bh):
    for xx in range(bw):out+=int(p[x+xx,y+yy]).to_bytes(pp,'big')
 return bytes(out)
def fdf_parse(d):
 l1,l2=struct.unpack_from('<II',d,0x308);p=0x358
 assert l1%4==0 and l2%4==0
 a=d[p:p+l1];z=d[p+l1:p+l1+l2];start=p+l1+l2
 chars=cstr(a,0);aliases=cstr(z,0)
 assert (len(d)-start)%36==0
 records=[d[i:i+36] for i in range(start,len(d),36)]
 assert all(r[32] in chars and (r[33:]==b'\0'*3 or r[32:]==b'\x81\x7d\0\0') for r in records)
 return chars,aliases,records
def coords(r,w,h):
 x0,x1,y0,y1=struct.unpack_from('<4f',r)
 return round(x0*w),round(x1*w-.5)+1,round(y0*h),round(y1*h-.5)+1
def draw_variant(src,letter,kind):
 # native crop is re-used, accents rendered in the native glyph's dominant visible pixel color.
 w,h=src.size;out=Image.new('I',(w,h));p=src.load()
 nonzero=[p[x,y] for y in range(h) for x in range(w) if p[x,y] != 0]
 assert nonzero
 if kind==1:
  visible=lambda v:v>30
  ink=max(nonzero)
 else:
  # RGB5A3: high-bit opaque RGB555; otherwise A3RGB4.
  visible=lambda v:bool(v&0x8000 or ((v>>12)&7)>1)
  vals=[v for v in nonzero if visible(v)]
  assert vals
  from collections import Counter
  ink=Counter(vals).most_common(1)[0][0]
 ys=[y for y in range(h) if any(visible(p[x,y]) for x in range(w))]
 if not ys: raise ValueError('blank donor')
 xlo=min(x for y in ys for x in range(w) if visible(p[x,y]));xhi=max(x for y in ys for x in range(w) if visible(p[x,y]))
 top,bottom=min(ys),max(ys);stroke=max(1,round(h/25));accent=max(3,round(h*.16));center=round((xlo+xhi)/2)
 if letter=='ı':
  # remove disconnected dot from lowercase i.
  separated=[y for y in range(top+1,bottom) if not any(visible(p[x,y]) for x in range(w))]
  if separated:
   top=max(separated)+1
   out.paste(src.crop((0,top,w,h)),(0,top))
  else:
   out.paste(src)
  return out
 # pack original shape to leave a small accent margin if required.
 is_bottom=letter in 'ÇçŞş'
 body=src
 if is_bottom:
  if bottom>h-accent-1:
   body=src.resize((w,max(1,h-accent)),Image.Resampling.NEAREST)
  out.paste(body,(0,0))
  bot=max(y for y in range(h) if any(visible(out.getpixel((x,y))) for x in range(w)))
  draw=ImageDraw.Draw(out)
  y=min(h-3,bot+1);dx=max(1,round(w*.12))
  draw.line([(center,y),(center-dx,y+stroke),(center+dx,y+2*stroke),(center,y+3*stroke)],fill=ink,width=stroke)
 else:
  if top<accent:
   body=src.resize((w,max(1,h-accent)),Image.Resampling.NEAREST)
   out.paste(body,(0,accent));y=0
  else:
   out.paste(body);y=max(0,top-accent)
  draw=ImageDraw.Draw(out)
  dx=max(1,round(w*.16))
  if letter in 'Ğğ':
   draw.line([(center-dx,y),(center-dx,y+stroke),(center,y+2*stroke),(center+dx,y+stroke),(center+dx,y)],fill=ink,width=stroke)
  elif letter in 'ÖöÜü':
   draw.rectangle((max(0,center-dx-stroke//2),y,min(w-1,center-dx+stroke//2),min(h-1,y+stroke)),fill=ink)
   draw.rectangle((max(0,center+dx-stroke//2),y,min(w-1,center+dx+stroke//2),min(h-1,y+stroke)),fill=ink)
  elif letter=='İ':
   draw.rectangle((max(0,center-stroke//2),y,min(w-1,center+stroke//2),min(h-1,y+stroke)),fill=ink)
  else:raise ValueError(letter)
 return out
def patch_font(meta,pix,desc,masks=None):
 w,h=struct.unpack_from('>HH',desc,8)
 kind=u32(desc,4);assert kind in (1,5)
 assert len(pix)==gxsize(w,h,kind)
 oldim=gx_decode(pix,w,h,kind);chars,aliases,records=fdf_parse(meta)
 mapping={r[32]:r for r in reversed(records)};uppercase=bool(aliases.startswith(b'aA'))
 wanted='ÇĞİÖŞÜ' if uppercase else 'ÇçĞğİıÖöŞşÜü'
 pairs={a:b for a,b in zip(aliases[::2],aliases[1::2])} if uppercase else {}
 new=[]
 for letter in wanted:
  c=letter.encode('cp1254')[0]
  if c in mapping:continue
  donor={'Ç':'C','ç':'c','Ğ':'G','ğ':'g','İ':'I','ı':'i','Ö':'O','ö':'o','Ş':'S','ş':'s','Ü':'U','ü':'u'}[letter]
  r=mapping[ord(donor)];x0,x1,y0,y1=coords(r,w,h)
  assert 0<=x0<x1<=w and 0<=y0<y1<=h
  crop=oldim.crop((x0,y0,x1,y1));v=draw_variant(crop,letter,kind) if masks is None else masks[c]
  assert v.mode=='I' and v.size==crop.size
  new.append((c,r,v))
 if masks is not None:assert set(masks)=={c for c,r,v in new}
 if uppercase:
  for lo,up in zip('çğöşü','ÇĞÖŞÜ'):
   c,d=lo.encode('cp1254')[0],up.encode('cp1254')[0]
   if c not in mapping and c not in pairs:pairs[c]=d
  # Lowercase dotless i displays undotted uppercase I (matching native uppercase convention).
  pairs['ı'.encode('cp1254')[0]]=ord('I')
 # append new glyphs in a fresh row, preserve old atlas tile bytes and original glyph pixels
 baseh=align(h,4);x=0;y=baseh;rowh=0;placements=[]
 for c,r,img in new:
  iw,ih=img.size
  if x+iw>w:x=0;y+=rowh+2;rowh=0
  placements.append((c,r,img,x,y));x+=iw+1;rowh=max(rowh,ih)
 nh=align(y+rowh,4)
 assert nh<=1024
 tex=Image.new('I',(oldim.width,nh));tex.paste(oldim,(0,0))
 for c,r,img,x,y in placements:tex.paste(img,(x,y))
 records2=[]
 for r in records:
  y0,y1=struct.unpack_from('<ff',r,8)
  r=bytearray(r);struct.pack_into('<ff',r,8,y0*h/nh,y1*h/nh);records2.append(bytes(r))
 chars2=chars+bytes(c for c,_,_,_,_ in placements)
 for c,r,img,x,y in placements:
  iw,ih=img.size;r=bytearray(r)
  struct.pack_into('<4f',r,0,x/w,(x+iw-.5)/w,y/nh,(y+ih-.5)/nh);r[32]=c
  records2.append(bytes(r))
 alias2=bytes(v for k,p in pairs.items() for v in (k,p)) if uppercase else aliases
 def lp(v):return v+b'\0'+b'\0'*(align(len(v)+1)-len(v)-1)
 ca,al=lp(chars2),lp(alias2)
 head=bytearray(meta[:0x358]);struct.pack_into('<II',head,0x308,len(ca),len(al))
 out=bytes(head)+ca+al+b''.join(records2)
 hd=bytearray(desc);struct.pack_into('>H',hd,10,nh)
 px=gx_encode(tex,kind)
 assert px[:len(pix)]==pix # original full tile blocks
 assert fdf_parse(out)[0]==chars2
 return out,px,bytes(hd)
FONTS={'Shell/CommonGUI.bdg':[(17,18),(19,20)],'Shell/Shell.bdg':[(32,33),(106,107)]}
def rebuild_fonts(b,pairs,bundle=None,root=ROOT,asset_plan=None):
 a,t,rec=bdg(b)
 data=[b[a+o:a+o+s] for o,s,to,ts in rec]; tex=[b[t+to:t+to+ts] for o,s,to,ts in rec]
 for ti,fi in pairs:
  if bundle is not None and asset_plan is None:
   from fdf_assets import load
   asset_plan=load(root)
  masks=None if bundle is None else asset_plan.masks(bundle,ti,fi,data[fi],tex[ti],data[ti])
  data[fi],tex[ti],data[ti]=patch_font(data[fi],tex[ti],data[ti],masks)
 # Reflow in original order, preserve all native resource references and padding pattern.
 pre=bytearray(b[:a]);d=bytearray();p=bytearray()
 for i,(o,s,to,ts) in enumerate(rec):
  nd,nt=len(d),len(p);d+=data[i];p+=tex[i]
  struct.pack_into('>HIIII',pre,0x78+18*i,i,nd,len(data[i]),nt,len(tex[i]))
  if i+1<len(rec):
   texgap=rec[i+1][2]-(to+ts);assert texgap>=0;p+=b[t+to+ts:t+to+ts+texgap]
   gap=rec[i+1][0]-(o+s);orig=b[a+o+s:a+o+s+gap]
   pad=align(len(d),32)-len(d)
   assert pad==gap or (i in {fi for ti,fi in pairs})
   if gap==pad:d+=orig
   else:d+=bytes([orig[0] if orig else 0xff])*pad
 # update metadata section boundary and remaining platform descriptors (end-of-file empty groups)
 dsz=len(d);newt=a+align(dsz,32);tail=newt-(a+dsz)
 oldgap=b[a+u32(b,0x6c):t]
 if tail==len(oldgap):d+=oldgap
 else:d+=bytes([oldgap[0] if oldgap else 0xff])*tail
 struct.pack_into('>III',pre,0x6c,dsz,newt,len(p))
 # group directory headers for other platforms have original EOF at 3 offsets, all empty
 oldend=t+u32(b,0x74);newend=newt+len(p);delta=newend-oldend
 for off in range(0x3c,0x60,4):
  q=u32(b,off)
  if q!=u32(b,0x3c):
   for f in (4,8,16):
    v=u32(b,q+f);assert oldend<=v<=len(b);struct.pack_into('>I',pre,q+f,v+delta)
 out=bytes(pre)+bytes(d)+bytes(p)+b[oldend:]
 ba,bt,rr=bdg(out)
 for i,(o,s,to,ts) in enumerate(rr):
  assert out[ba+o:ba+o+s]==data[i] and out[bt+to:bt+to+ts]==tex[i]
 return out

