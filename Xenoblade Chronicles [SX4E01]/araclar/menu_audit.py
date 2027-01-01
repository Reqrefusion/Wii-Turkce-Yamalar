"""Read-only native Wii menu PKB archive/TPL inventory and preview."""
import struct,re,collections,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from bdat_codec import u8
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SX4E01/kaynak/files'
TARGET='menu/en/menu.pkb'
def archives(d):
 starts=[i for i in range(0,len(d),2048) if d[i:i+4]==bytes.fromhex('55aa382d')]
 for x,e in zip(starts,starts[1:]+[len(d)]):
  ar=u8(d[x:e]);assert all(o+l<=e-x for _,o,l in ar.values())
  yield x,e,ar
def tpl_header(b):
 magic,n,t=struct.unpack_from('>III',b)
 assert magic==0x20af30 and n==1
 i,p=struct.unpack_from('>II',b,t)
 h,w,f,o=struct.unpack_from('>HHII',b,i)
 return w,h,f,o,p
def rgb565(q):return ((q>>11&31)*255//31,(q>>5&63)*255//63,(q&31)*255//31,255)
def rgb5a3(q):
 if q&0x8000:return ((q>>10&31)*255//31,(q>>5&31)*255//31,(q&31)*255//31,255)
 return ((q>>8&15)*17,(q>>4&15)*17,(q&15)*17,(q>>12&7)*255//7)
def palette(b,p):
 n,_,_,f,o=struct.unpack_from('>HBBII',b,p)
 vals=struct.unpack_from('>'+str(n)+'H',b,o)
 if f==0:return [(q&255,q&255,q&255,q>>8) for q in vals]
 if f==1:return list(map(rgb565,vals))
 if f==2:return list(map(rgb5a3,vals))
 raise ValueError(f)
def decode_tpl(b):
 w,h,f,o,p=tpl_header(b);im=Image.new('RGBA',(w,h));pix=im.load()
 dims={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),4:(4,4,32),5:(4,4,32),6:(4,4,64),8:(8,8,32),9:(8,4,32),10:(4,4,32),14:(8,8,32)}
 tw,th,size=dims[f];pal=palette(b,p) if f in (8,9,10) else None
 for y in range(0,h,th):
  for x in range(0,w,tw):
   a=b[o:o+size];assert len(a)==size;o+=size
   if f==14:
    for k in range(4):
     t=a[k*8:(k+1)*8];c0,c1=struct.unpack_from('>HH',t);c=[rgb565(c0),rgb565(c1)]
     if c0>c1:c += [tuple((2*u+v)//3 for u,v in zip(c[0],c[1])),tuple((u+2*v)//3 for u,v in zip(c[0],c[1]))]
     else:c += [tuple((u+v)//2 for u,v in zip(c[0],c[1])),(0,0,0,0)]
     for yy in range(4):
      for xx in range(4):
       px=x+(k%2)*4+xx;py=y+(k//2)*4+yy
       if px<w and py<h:pix[px,py]=c[(t[4+yy]>>(6-2*xx))&3]
    continue
   for j in range(tw*th):
    xx=x+j%tw;yy=y+j//tw
    if xx>=w or yy>=h:continue
    if f in (0,8):
     v=(a[j//2]>>(4 if j%2==0 else 0))&15
     q=pal[v] if f==8 else (v*17,)*3+(255,)
    elif f in (1,2,9):
     v=a[j];q=pal[v] if f==9 else ((v,)*3+(255,) if f==1 else ((v&15)*17,)*3+((v>>4)*17,))
    elif f in (3,4,5,10):
     v=int.from_bytes(a[2*j:2*j+2],'big')
     q=((v&255,)*3+(v>>8,)) if f==3 else (rgb565(v) if f==4 else (rgb5a3(v) if f==5 else pal[v&0x3fff]))
    elif f==6:q=(a[2*j+1],a[32+2*j],a[32+2*j+1],a[2*j])
    pix[xx,yy]=q
 return im
def candidates(d):
 seen=set()
 for x,e,ar in archives(d):
  for name,(_,o,l) in ar.items():
   if not name.endswith('.tpl'):continue
   b=d[x+o:x+o+l];n=Path(name).name
   try:w,h,f,_,_=tpl_header(b)
   except Exception:continue
   key=hashlib.sha256(b).hexdigest()
   if key in seen:continue
   seen.add(key)
   # Include all likely text strips, tutorial images (separately), and named title/crafting labels.
   if re.search('title|text|txt|msg|logo|[a-z]btn|button|tutorial|guide|help|word|menu|_new|_lv|_exp|_rank',n,re.I) or (w>=36 and w>=2.5*h and h<=100 and n.startswith('mf')):
    yield x,name,b
def sheets(items,dest):
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',12);cw,ch=320,100
 for j in range(0,len(items),60):
  chunk=items[j:j+60];im=Image.new('RGB',(cw*4,ch*((len(chunk)+3)//4)),(42,42,45));draw=ImageDraw.Draw(im)
  for i,(x,n,b) in enumerate(chunk):
   try:p=decode_tpl(b)
   except Exception:continue
   p.thumbnail((cw-10,ch-24));xx=(i%4)*cw;yy=(i//4)*ch
   # Intensity-only textures are masks, show white values as gray for text.
   im.paste(p,(xx+(cw-p.width)//2,yy+18),p)
   draw.text((xx+4,yy+2),f'{j+i:03} {Path(n).name}',font=font,fill='white')
  out=dest/f'menu_labels_{j:03}.png';im.save(out);print(out)
if __name__=='__main__':
 d=(SOURCE/TARGET).read_bytes();items=list(candidates(d));print('candidate unique',len(items));sheets(items,SOURCE.parent.parent)
