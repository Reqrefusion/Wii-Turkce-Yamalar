"""Source-bound CI8 atlas edits: ordinary save and shop labels only."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import csv,hashlib,struct as s
from mmsea_native import textures as mmsea_textures
def rows(root):
 with (root/'ceviri/ui_labels.csv').open(encoding='utf-8',newline='') as f:
  return list(csv.DictReader(f))
def info(d,i):
 if d[:6] in (b'pack\0\x0a',b'pack\0\x07'):
  p,expected_end,_,_,_=mmsea_textures(d)[i]
 else:
  assert d[:4]==b'pack' and d[8:10]==b'\x01\x02'
  p=-1
  for _ in range(i+1):p=d.index(b'GVRT',p+1)
  expected_end=None
 assert d[p+10:p+12]==b'\x28\x09'
 w,h=s.unpack_from('>HH',d,p+12);end=p+8+s.unpack_from('<I',d,p+4)[0]
 assert w%8==h%4==0 and end==p+528+w*h and (expected_end is None or end==expected_end)
 pal=[]
 for v in s.unpack_from('>256H',d,p+16):
  pal.append(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255) if v&32768 else ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7))
 return p,end,w,h,pal
def address(p,w,x,y):return p+528+((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8
COLORS={'dark':((0,74,156),(164,255,255)), 'cyan':((0,123,255),(0,246,255)), 'light':((0,123,255),(255,255,255)), 'trade':((0,0,255),(0,246,255)), 'r_cyan':((1,108,252),(1,239,255)), 'r_light':((0,120,254),(255,255,255)), 'r_title':((1,4,35),(231,254,255)), 'w_cyan':((0,51,255),(0,246,255)), 'm_mst':((153,85,0),(255,255,255)), 'menu_left':((0,123,255),(255,255,255)), 'menu_right':((0,0,70),(213,255,255)), 'menu_cyan':((0,123,255),(0,238,255)), 'menu_gray':((74,74,74),(238,238,238)), 'menu_italic':((0,123,255),(255,255,255))}
def render(t,w,h,style):
 fontpath=Path('C:/Windows/Fonts/arialbi.ttf' if style=='menu_italic' else 'C:/Windows/Fonts/arialbd.ttf')
 # 4x raster and outline; retain native bounding extent, no UV change.
 sz=(h-4)*4;stroke=6
 font=ImageFont.truetype(str(fontpath),sz);b=font.getbbox(t,stroke_width=stroke)
 ww,hh=b[2]-b[0],b[3]-b[1]
 outer=Image.new('L',(ww,hh));inner=Image.new('L',(ww,hh))
 ImageDraw.Draw(outer).text((-b[0],-b[1]),t,font=font,fill=255,stroke_width=stroke,stroke_fill=255)
 ImageDraw.Draw(inner).text((-b[0],-b[1]),t,font=font,fill=255)
 ratio=min(1,(h-1)*4/hh);ww=max(1,round(ww*ratio/4));hh=max(1,round(hh*ratio/4));ww=min(w,ww)
 outer=outer.resize((ww,hh),Image.Resampling.LANCZOS);inner=inner.resize((ww,hh),Image.Resampling.LANCZOS)
 out=Image.new('RGBA',(w,h));fg,bg=COLORS[style][1],COLORS[style][0]
 ox=0 if style in ('dark','m_mst','menu_left','menu_right','menu_cyan','menu_gray','menu_italic') else (w-ww)//2;oy=(h-hh)//2
 for y in range(hh):
  for x in range(ww):
   a=outer.getpixel((x,y));q=min(a,inner.getpixel((x,y)))
   if a:out.putpixel((ox+x,oy+y),tuple((bg[i]*(a-q)+fg[i]*q)//a for i in range(3))+(a,))
 return out
# Native status sprites have italic, three-outline, vertical highlight styles.
MISSION={
 'm_gold':((255,221,136),(139,0,0),(255,255,255),(255,246,170),(238,82,0)),
 'm_red':((255,136,136),(98,0,0),(255,255,255),(255,213,213),(213,32,32)),
 'm_blue':((136,255,255),(0,16,139),(255,255,255),(164,255,255),(0,65,238)),
 'm_sky':((0,255,255),(0,82,255),(255,255,255),(131,255,255),(0,123,255)),
 'm_go':((136,255,255),(0,57,255),(255,255,255),(164,255,255),(0,106,255)),
 'm_tallgold':((255,221,85),(238,131,0),(255,255,255),(255,255,255),(246,123,0)),
 'w_gold':((255,187,0),(255,180,0),(255,255,255),(255,255,197),(255,172,0)),
 'w_blue':((0,255,255),(0,170,255),(255,255,255),(197,255,255),(0,170,255)),
 'm_tallblue':((136,255,255),(0,106,255),(255,255,255),(255,255,255),(0,139,255)),
}
def mission_render(t,w,h,style):
 from PIL import ImageFilter
 # Render in a roomy supersampled canvas, then map the complete glyph outline
 # into the exact original sprite bounds, preserving the atlas cell geometry.
 font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf' if style.startswith('w_') else 'C:/Windows/Fonts/arialbi.ttf',96)
 tall='tall' in style;stroke=[15,11,6,0] if not tall else [11,8,4,0]
 box=font.getbbox(t,stroke_width=stroke[0]);size=(box[2]-box[0],box[3]-box[1])
 masks=[]
 for k in stroke:
  im=Image.new('L',size);ImageDraw.Draw(im).text((-box[0],-box[1]),t,font=font,fill=255,stroke_width=k,stroke_fill=255)
  masks.append(im.resize((w,h),Image.Resampling.BOX))
 glow,edge,highlight,top,bottom=MISSION[style]
 out=Image.new('RGBA',(w,h))
 for y in range(h):
  for x in range(w):
   a=masks[0].getpixel((x,y))
   if not a:continue
   e=min(a,masks[1].getpixel((x,y)));hi=min(e,masks[2].getpixel((x,y)));fg=min(hi,masks[3].getpixel((x,y)))
   grad=tuple(round(top[i]*(1-y/max(1,h-1))+bottom[i]*y/max(1,h-1)) for i in range(3))
   out.putpixel((x,y),tuple((glow[i]*(a-e)+edge[i]*(e-hi)+highlight[i]*(hi-fg)+grad[i]*fg)//a for i in range(3))+(a,))
 return out
def rgba_info(raw,idx):
 p=-1
 for _ in range(idx+1):p=raw.index(b'GVRT',p+1)
 assert raw[p+10:p+12]==b'\0\x06'
 w,h=s.unpack_from('>HH',raw,p+12);end=p+8+s.unpack_from('<I',raw,p+4)[0]
 assert w%4==h%4==0 and end==p+16+w*h*4
 return p,end,w,h
def rgba_address(p,w,x,y):
 a=p+16+((y//4)*(w//4)+x//4)*64+2*((y%4)*4+x%4)
 return a,a+1,a+32,a+33
def rgba_region(raw,out,r,used):
 p,end,w,h=rgba_info(raw,int(r['TEX']));assert hashlib.sha256(raw[p:end]).hexdigest()==r['SHA256']
 x0,y0,x1,y1=(int(r[k]) for k in ('X0','Y0','X1','Y1'));assert 0<=x0<x1<=w and 0<=y0<y1<=h
 coords=[rgba_address(p,w,x,y) for y in range(y0,y1) for x in range(x0,x1)]
 assert not used.intersection(a for c in coords for a in c);used.update(a for c in coords for a in c)
 src=Image.new('RGBA',(x1-x0,y1-y0));src.putdata([(raw[l],raw[m],raw[n],raw[k]) for k,l,m,n in coords]);assert src.getchannel('A').getbbox()==(0,0,x1-x0,y1-y0)
 im=render(r['TR'],x1-x0,y1-y0,r['STYLE']);count=0
 for (a,b,c,d),(red,green,blue,alpha) in zip(coords,im.getdata()):
  if alpha<18:red=green=blue=255;alpha=0
  v=(alpha,red,green,blue);count+=any(raw[z]!=n for z,n in zip((a,b,c,d),v))
  for z,n in zip((a,b,c,d),v):out[z]=n
 return count
def rgb5a3_info(raw,idx):
 p=-1
 for _ in range(idx+1):p=raw.index(b'GVRT',p+1)
 assert raw[p+10:p+12]==b'\0\x05'
 w,h=s.unpack_from('>HH',raw,p+12);end=p+8+s.unpack_from('<I',raw,p+4)[0]
 assert w%4==h%4==0 and end==p+16+w*h*2
 return p,end,w,h
def rgb5a3_address(p,w,x,y):return p+16+32*((y//4)*(w//4)+x//4)+2*((y%4)*4+x%4)
def rgb5a3_color(v):
 return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255) if v&32768 else ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def rgb5a3_region(raw,out,r,used):
 p,end,w,h=rgb5a3_info(raw,int(r['TEX']));assert hashlib.sha256(raw[p:end]).hexdigest()==r['SHA256']
 x0,y0,x1,y1=(int(r[k]) for k in ('X0','Y0','X1','Y1'));assert 0<=x0<x1<=w and 0<=y0<y1<=h
 coords=[rgb5a3_address(p,w,x,y) for y in range(y0,y1) for x in range(x0,x1)]
 assert not used.intersection(z for a in coords for z in (a,a+1));used.update(z for a in coords for z in (a,a+1))
 orig=[s.unpack_from('>H',raw,a)[0] for a in coords]
 colors={v:rgb5a3_color(v) for v in set(orig)};clear=min((v for v,c in colors.items() if c[3]==0),key=lambda v:sum(abs(i-255) for i in colors[v][:3]))
 src=Image.new('RGBA',(x1-x0,y1-y0));src.putdata([colors[v] for v in orig]);assert src.getchannel('A').getbbox()==(0,0,x1-x0,y1-y0)
 im=mission_render(r['TR'],x1-x0,y1-y0,r['STYLE']) if r['STYLE'] in MISSION else render(r['TR'],x1-x0,y1-y0,r['STYLE'])
 count=0
 for a,v,c in zip(coords,orig,im.getdata()):
  if c[3]<18:n=clear
  else:n=min(colors,key=lambda k:sum((c[i]*c[3]-colors[k][i]*colors[k][3])**2 for i in range(3))+3*255**2*(c[3]-colors[k][3])**2)
  s.pack_into('>H',out,a,n);count+=n!=v
 return count
def _build_reference(raw,rr):
 out=bytearray(raw);used=set();count=0
 for r in rr:
  if r['STYLE'].startswith('w_'):
   count+=rgb5a3_region(raw,out,r,used);continue
  if r['STYLE'].startswith('r_'):
   count+=rgba_region(raw,out,r,used);continue
  p,end,w,h,pal=info(raw,int(r['TEX']));assert hashlib.sha256(raw[p:end]).hexdigest()==r['SHA256']
  x0,y0,x1,y1=(int(r[k]) for k in ('X0','Y0','X1','Y1'));assert 0<=x0<x1<=w and 0<=y0<y1<=h
  pixels=[address(p,w,x,y) for y in range(y0,y1) for x in range(x0,x1)];assert not used.intersection(pixels);used.update(pixels)
  src=Image.new('RGBA',(x1-x0,y1-y0));src.putdata([pal[raw[i]] for i in pixels]);assert src.getchannel('A').getbbox()==(0,0,x1-x0,y1-y0)
  allowed=set(raw[p+528:end]);clear=min((i for i in allowed if not pal[i][3]),key=lambda i:sum(abs(v-255) for v in pal[i][:3]))
  if r['STYLE'] in MISSION or r['STYLE'] in ('m_mst','menu_left','menu_right','menu_cyan','menu_gray','menu_italic'):
   # Use only palette indices that physically exist in this same source sprite.
   allowed=set(raw[i] for i in pixels)|{clear}
   im=render(r['TR'],x1-x0,y1-y0,r['STYLE']) if r['STYLE'] in ('m_mst','menu_left','menu_right','menu_cyan','menu_gray','menu_italic') else mission_render(r['TR'],x1-x0,y1-y0,r['STYLE'])
  else:
   allowed={i for i in allowed if not pal[i][3] or pal[i][2]>=pal[i][1]-10>=pal[i][0]-20}
   im=render(r['TR'],x1-x0,y1-y0,r['STYLE'])
  assert im.getchannel('A').getbbox()
  for i,c in zip(pixels,im.getdata()):
   if c[3]<18:n=clear
   else:
    # Match premultiplied channels plus opacity, restricted to native indices.
    n=min(allowed,key=lambda j:sum((c[k]*c[3]-pal[j][k]*pal[j][3])**2 for k in range(3))+3*255**2*(c[3]-pal[j][3])**2)
   out[i]=n;count+=n!=raw[i]
 return bytes(out),count


def build(raw,rr):
 from native_work import ui_apply
 return ui_apply(raw,rr)
