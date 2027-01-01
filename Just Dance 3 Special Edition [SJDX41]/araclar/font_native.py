"""LyN native font/CMPR atlas expansion, preserving all original glyph sampling and metrics."""
import struct,io,hashlib,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
FONTS=[(0xda1ba,[0xc5803efe]),(0xdc2e6,[0xc5803f11,0xc5803f13])]
NEW='ĞğİıŞş'
def parse_tex(d):
 o=2;out={}
 for i in range(struct.unpack_from('<H',d)[0]):
  key,key2,z,z2,flag,fmt,w,h=struct.unpack_from('<6I2H',d,o);assert key==key2 and z==z2 and o+12+z<=len(d)
  out[key]=(o,w,h,fmt,d[o+28:o+12+z]);o+=12+z
 assert o==len(d)
 return out
def decode(raw,w,h):
 # Native Wii CMPR macroblock order, BE RGB565, 2-bit selectors MSB-first.
 im=Image.new('RGB',(w,h));px=im.load();p=0
 def rgb(v):return ((v>>11&31)*255//31,(v>>5&63)*255//63,(v&31)*255//31)
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for q in range(4):
    c0,c1,idx=struct.unpack_from('>HHI',raw,p);p+=8;a,b=rgb(c0),rgb(c1)
    pal=[a,b,tuple((2*x+y)//3 for x,y in zip(a,b)),tuple((x+2*y)//3 for x,y in zip(a,b))] if c0>c1 else [a,b,tuple((x+y)//2 for x,y in zip(a,b)),(0,0,0)]
    for j in range(16):px[xx+(q%2)*4+j%4,yy+(q//2)*4+j//4]=pal[(idx>>(30-2*j))&3]
 assert p==len(raw)
 return im
def encode(im):
 w,h=im.size;assert w%8==0 and h%8==0
 bio=io.BytesIO();im.convert('RGBA').save(bio,format='DDS',pixel_format='DXT1');dds=bio.getvalue();assert dds[84:88]==b'DXT1' and len(dds)==128+w*h//2
 raw=dds[128:];bw=w//4;out=bytearray()
 for y in range(0,h//4,2):
  for x in range(0,w//4,2):
   for dy,dx in [(0,0),(0,1),(1,0),(1,1)]:
    o=((y+dy)*bw+x+dx)*8;a,b,ix=struct.unpack_from('<HHI',raw,o);rev=sum(((ix>>(2*j))&3)<<(30-2*j) for j in range(16));out+=struct.pack('>HHI',a,b,rev)
 return bytes(out)
def parse_font(d,o):
 assert d[o:o+4]==bytes.fromhex('dec00400')
 fw,fh,n,m=struct.unpack_from('<ffHH',d,o+4);pairs=list(struct.iter_unpack('<HH',d[o+16:o+16+4*m]));rr=[struct.unpack_from('<H8f',d,o+16+4*m+34*i) for i in range(n)]
 assert len(pairs)==m==n==200 and {i for _,i in pairs}==set(range(n)) and all(row[0]==i for i,row in enumerate(rr))
 return fw,fh,pairs,rr
def crop(im,r):
 _,x,X,y,Y,*_=r;w,h=im.size
 box=(round(x*w-.5),round(y*h-.5),round(X*w+.5),round(Y*h+.5));return im.crop(box).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
def ink_box(im):return im.convert('L').point(lambda v:255 if v>=30 else 0).getbbox()
def compose(base,acc,kind,dot,extra,cedilla_y=None):
 # All glyph images upright while composing.
 W,H=base.size
 if kind=='dotless':
  b=base.copy();b.paste((0,0,0),(0,0,W,dot));return b
 shift=extra if kind in ('breve','dot') else 0
 img=Image.new('RGB',(W,H+extra),(0,0,0));img.paste(base,(0,shift))
 b=ink_box(acc);assert b
 if kind=='dot':
  a=acc.crop(b);nw=min(W,max(2,a.width));nh=min(extra-1,max(2,a.height));a=a.resize((nw,nh),Image.Resampling.LANCZOS)
  img.paste(a,((W-nw)//2,0))
 elif kind=='breve':
  # Native U bowl, shallow and open upwards; same stroke character.
  a=acc.crop(b);nw=min(W,max(4,round(W*.48)));nh=max(2,extra-1);a=a.resize((nw,nh),Image.Resampling.LANCZOS)
  img.paste(a,((W-nw)//2,0))
 elif kind=='cedilla':
  # Native cedilla tail begins just above original baseline.
  a=acc.crop((b[0],0,b[2],acc.height));nw=min(W,a.width);a=a.resize((nw,a.height),Image.Resampling.LANCZOS)
  y=cedilla_y;x=(W-nw)//2;assert y>=0 and y+a.height<=H+extra
  orig=img.crop((x,y,x+nw,y+a.height));img.paste(ImageChops.lighter(orig,a),(x,y))
 return img
def build(FFF,FEF,generated=False):
 tex=parse_tex(FEF);texpatch={};fontpatch={};proof=[]
 for offset,ids in FONTS:
  fw,fh,pairs,rows=parse_font(FFF,offset);mp=dict(pairs);w,h=tex[ids[0]][1:3]
  layers=[decode(tex[k][4],w,h) for k in ids];sharp=layers[0]
  # Determine dot cut from actual native i row gap, applying same in all texture layers.
  i= crop(sharp,rows[mp[ord('i')]])
  rowink=[max(i.crop((0,y,i.width,y+1)).convert('L').getextrema())>=50 for y in range(i.height)]
  first=next(y for y,v in enumerate(rowink) if v);after=next(y for y in range(first+1,len(rowink)) if not rowink[y]);body=next(y for y in range(after+1,len(rowink)) if rowink[y]);dotcut=(after+body)//2
  donor='GgIiSs';kinds=['breve','breve','dot','dotless','cedilla','cedilla'];extras=[]
  for j,(basec,kind) in enumerate(zip(donor,kinds)):
   b=crop(sharp,rows[mp[ord(basec)]])
   if kind in ('dot','breve'):
    cap=basec.isupper();accented=crop(sharp,rows[mp[ord('Ö' if cap else 'ö')]]);plain=crop(sharp,rows[mp[ord('O' if cap else 'o')]]);extra=accented.height-plain.height
   elif kind=='cedilla':
    cap=basec.isupper();accented=crop(sharp,rows[mp[ord('Ç' if cap else 'ç')]]);plain=crop(sharp,rows[mp[ord('C' if cap else 'c')]]);extra=accented.height-plain.height
   else:extra=0
   extras.append(extra)
  assert all(2<=x<=10 for j,x in enumerate(extras) if j!=3)
  appended=[Image.new('RGB',(w,h),(0,0,0)) for _ in layers]
  newrows=[]
  for j,(ch,basec,kind,extra) in enumerate(zip(NEW,donor,kinds,extras)):
   x=8+(j%3)*80;y=8+(j//3)*80
   imgs=[];cy=None;cs=None;ce=None
   if kind=='cedilla':
    plain='C' if basec.isupper() else 'c';accent='Ç' if basec.isupper() else 'ç'
    cs=ink_box(crop(sharp,rows[mp[ord(plain)]]))[3]-1
    ce=max(ink_box(crop(l,rows[mp[ord(accent)]]))[3] for l in layers)
    cy=ink_box(crop(sharp,rows[mp[ord(basec)]]))[3]-1
   for tid,layer in zip(ids,layers):
    b=crop(layer,rows[mp[ord(basec)]])
    if kind=='dot':acc=crop(layer,rows[mp[ord('i')]]).crop((0,0,i.width,after))
    elif kind=='breve':
     a=crop(layer,rows[mp[ord('U' if basec.isupper() else 'u')]]);acc=a.crop((0,max(0,a.height-round(a.height*.34)),a.width,a.height))
    elif kind=='cedilla':
     a=crop(layer,rows[mp[ord('Ç' if basec.isupper() else 'ç')]]);acc=a.crop((0,cs,a.width,ce))
    else:acc=b
    if generated:new=compose(b,acc,kind,dotcut,extra,cy)
    else:
     from native_varliklar import lyn
     new=lyn(FFF,FEF,offset,tid,ch,basec,extra,(x,y,x+b.width,y+b.height+extra),rows[mp[ord(basec)]])
    imgs.append(new)
   assert all(im.size==imgs[0].size for im in imgs)
   gw,gh=imgs[0].size;assert x+gw<=w and y+gh<=h
   for canvas,im in zip(appended,imgs):canvas.paste(im.transpose(Image.Transpose.FLIP_TOP_BOTTOM),(x,y))
   _,u,U,v,V,ml,mt,mr,mb=rows[mp[ord(basec)]]
   if kind in ('dot','breve'):mt-=extra/h
   if kind=='cedilla':mb-=extra/h
   newrows.append((200+j,(w+x+.5)/(2*w),(w+x+gw-.5)/(2*w),(y+.5)/h,(y+gh-.5)/h,ml/2,mt,mr/2,mb))
  for k,raw,canvas,origim in zip(ids,[tex[k][4] for k in ids],appended,layers):
   add=encode(canvas);row=w//8*32;assert len(raw)==len(add)==w*h//2
   merged=b''.join(raw[o:o+row]+add[o:o+row] for o in range(0,len(raw),row));texpatch[k]=merged
   ni=decode(merged,2*w,h);assert ni.crop((0,0,w,h)).tobytes()==origim.tobytes()
   for j,(rec,ch) in enumerate(zip(newrows,NEW)):
    proof.append((hex(k),ch,crop(ni,rec)))
  oldrows=[(i,u/2,U/2,v,V,ml/2,mt,mr/2,mb) for i,u,U,v,V,ml,mt,mr,mb in rows]
  pairs2=pairs+[(ord(ch),200+j) for j,ch in enumerate(NEW)]
  new=bytes.fromhex('dec00400')+struct.pack('<ffHH',fw*2,fh,206,206)+b''.join(struct.pack('<HH',*t) for t in pairs2)+b''.join(struct.pack('<H8f',*t) for t in oldrows+newrows)
  assert len(new)==7844
  fontpatch[offset]=new
 # rebuild only these exact native records, preserve all remaining bytes.
 fo=bytearray();p=0
 for o,b in sorted(fontpatch.items()):
  key,z,sz=struct.unpack_from('<III',FFF,o-12);assert z==sz+4==7620
  fo+=FFF[p:o-12]+struct.pack('<III',key,len(b)+4,len(b))+b;p=o+sz
 fo+=FFF[p:]
 fe=bytearray(FEF[:2]);o=2
 for i in range(struct.unpack_from('<H',FEF)[0]):
  k,k2,z,z2,fl,fmt,w,h=struct.unpack_from('<6I2H',FEF,o);end=o+12+z
  if k in texpatch:
   raw=texpatch[k];fe+=struct.pack('<6I2H',k,k2,len(raw)+16,len(raw)+16,fl,fmt,w*2,h)+raw
  else:fe+=FEF[o:end]
  o=end
 return bytes(fo),bytes(fe),proof


# Append two changed resource payloads only. Old archive bytes remain in place,
# including every unrelated audio/media/scene resource and the former font payloads.
def patch_archive(data, BigFile):
 import json
 baseline=json.loads(Path(__file__).with_name('font_baseline.json').read_text(encoding='utf-8'))
 bf=BigFile(data);e={x['nm']:x for x in bf.files}
 source={}
 for n,v in baseline['entries'].items():
  ent=e[n];raw=bf.read(ent)
  assert hashlib.sha256(raw).hexdigest()==v['sha'],('unexpected source',n)
  source[n]=raw
 f,t,proof=build(source['fff19953.bin'],source['fef19953.bin'])
 out=bytearray(data)
 for n,d in [('fff19953.bin',f),('fef19953.bin',t)]:
  ent=e[n];rec=ent['rec']
  while len(out)%4:out.append(0)
  off=len(out);payload=struct.pack('<4I',len(d),len(d),0,2)+b"\xaa"*12+b"\xff"*4+d
  out.extend(payload)
  struct.pack_into('<I',out,rec+0x58,len(payload));struct.pack_into('<II',out,rec+0x68,off>>32,off&0xffffffff)
  struct.pack_into('<I',out,rec+0x74,len(d))
 return bytes(out)

def font_only(path, BigFile):
 import json
 from font_dogrula import verify_snapshot
 baseline=json.loads(Path(__file__).with_name('font_baseline.json').read_text(encoding='utf-8'))
 data=path.read_bytes()
 if hashlib.sha256(data).hexdigest()!=baseline['sha']:
  verify_snapshot(data,BigFile)
  print('Font-only patch already verified; no rewrite needed.')
  return
 out=patch_archive(data,BigFile)
 verify_snapshot(out,BigFile)
 tmp=path.with_suffix('.bf.tmp')
 assert not tmp.exists(),tmp
 tmp.write_bytes(out)
 assert hashlib.sha256(tmp.read_bytes()).digest()==hashlib.sha256(out).digest()
 tmp.replace(path)
 print('Font-only patched',len(data),'->',len(out),'bytes')
