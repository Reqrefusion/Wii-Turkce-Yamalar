"""Native PTEX CMPR color + I4 alpha font atlas extension."""
import struct as s,math
from PIL import Image,ImageDraw
from dirt_codec import *
MISSING={'Ğ':'G','ğ':'g','İ':'I','ı':'i','Ş':'S','ş':'s'}
TR='ÇçĞğİıÖöŞşÜü'
def align(n,a=8):return (n+a-1)//a*a
def ptex(b):
 n=s.unpack_from('>I',b,8)[0];out={}
 for i in range(n):
  off=12+i*32;r=s.unpack_from('>II4H4I',b,off)
  h,fmt,w,h0,pw,ph,o,fx,fy,z=r
  assert fmt==2 and pw%8==0 and ph%8==0 and z==pw*ph//2 and o+z*2<=len(b)
  out[h]=(off,r,b[o:o+z],b[o+z:o+2*z])
 return out
def fonts(b):
 n=s.unpack_from('>I',b,8)[0];out=[]
 for i in range(n):
  off=12+i*32;r=s.unpack_from('>IHHIIIIII',b,off)
  h,nch,nk,gp,kp,z,height,fx,fy=r
  gl=[s.unpack_from('>I10H',b,gp+j*24) for j in range(nch)]
  assert len({v[1] for v in gl})==nch
  out.append((off,r,gl,b[kp:kp+nk*8]))
 return out
def i4_decode(data,w,h):
 im=Image.new('L',(w,h));pos=0
 for y in range(0,h,8):
  for x in range(0,w,8):
   for dy in range(8):
    for dx in range(0,8,2):
     v=data[pos];pos+=1;im.putpixel((x+dx,y+dy),(v>>4)*17);im.putpixel((x+dx+1,y+dy),(v&15)*17)
 assert pos==len(data)
 return im
def i4_encode(im):
 w,h=im.size;assert w%8==0 and h%8==0;out=bytearray()
 for y in range(0,h,8):
  for x in range(0,w,8):
   for dy in range(8):
    for dx in range(0,8,2):
     a=round(im.getpixel((x+dx,y+dy))/17);b=round(im.getpixel((x+dx+1,y+dy))/17);out.append(a*16+b)
 return bytes(out)
def cmpr_decode(data,w,h):
 im=Image.new('L',(w,h));pos=0
 def rgb565(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
 for y in range(0,h,8):
  for x in range(0,w,8):
   for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
    a,b=s.unpack_from('>HH',data,pos);aa,bb=map(rgb565,(a,b));u=sum(aa)//3;v=sum(bb)//3
    pal=[u,v,(2*u+v)//3,(u+2*v)//3] if a>b else [u,v,(u+v)//2,0]
    for yy in range(4):
     b0=data[pos+4+yy]
     for xx in range(4):im.putpixel((x+dx+xx,y+dy+yy),pal[(b0>>(6-2*xx))&3])
    pos+=8
 assert pos==len(data)
 return im
def cmpr_encode(im):
 w,h=im.size;out=bytearray()
 def rgb565(v):return (round(v*31/255)<<11)|(round(v*63/255)<<5)|round(v*31/255)
 for y in range(0,h,8):
  for x in range(0,w,8):
   for dy,dx in ((0,0),(0,4),(4,0),(4,4)):
    vals=[im.getpixel((x+dx+xx,y+dy+yy)) for yy in range(4) for xx in range(4)]
    hi,lo=max(vals),min(vals);a,b=rgb565(hi),rgb565(lo)
    out+=s.pack('>HH',a,b)
    pal=[hi,lo,(2*hi+lo)//3,(hi+2*lo)//3] if a>b else [hi,lo,(hi+lo)//2,0]
    for i in range(0,16,4):
     z=0
     for v in vals[i:i+4]:z=(z<<2)|min(range(4),key=lambda j:abs(pal[j]-v))
     out.append(z)
 return bytes(out)
def glyphs(font,tex,hook=None):
 _,r,gl,k=font;by={chr(v[1]):v for v in gl};hashes={v[0] for v in gl if v[4] and v[5]};assert len(hashes)==1
 h=next(iter(hashes));_,t,col,alpha=tex[h];_,fmt,W,H,pw,ph,o,fx,fy,z=t
 im=i4_decode(alpha,pw,ph);colorim=cmpr_decode(col,pw,ph);new=[]
 def crop(c,plane=im):
  r=by[c];return plane.crop((r[2],r[3],r[2]+r[4],r[3]+r[5]))
 for c,base in MISSING.items():
  q=list(by[base]);assert c not in by
  src=crop(base);src_col=crop(base,colorim);w,h0=src.size;assert w and h0
  rise=0
  if c in 'Ğğİ':
   rise=max(3,round(h0*0.25));canvas=Image.new('L',(w,h0+rise));canvas.paste(src,(0,rise));cc=Image.new('L',(w,h0+rise));cc.paste(src_col,(0,rise))
   mark=Image.new('L',(w*4,rise*4))
   dr=ImageDraw.Draw(mark);cx=w*2
   if c=='İ':
    radius=max(1,round(w*0.18))*4;dr.ellipse((cx-radius,rise*2-radius,cx+radius,rise*2+radius),fill=255)
   else:
    rx=max(2,round(w*.28))*4;ry=max(1,rise-1)*4
    dr.arc((cx-rx,-ry//2,cx+rx,ry+1),start=0,end=180,fill=255,width=max(4,round(h0*.085)*4))
   mark=mark.resize((w,rise),Image.Resampling.LANCZOS);canvas.paste(mark,(0,0));cc.paste(mark,(0,0))
  elif c=='ı':
   canvas=src.copy();cc=src_col.copy();occupied=[any(src.getpixel((x,y))>30 for x in range(w)) for y in range(h0)]
   # Dot is disconnected in native glyph bitmap. Remove rows preceding the first central gap.
   runs=[];st=None
   for i,v in enumerate(occupied+[False]):
    if v and st is None:st=i
    elif not v and st is not None:runs.append((st,i));st=None
   if len(runs)>=2:canvas.paste(0,(0,0,w,runs[0][1]));cc.paste(0,(0,0,w,runs[0][1]))
   else:canvas.paste(0,(0,0,w,max(1,round(h0*.25))));cc.paste(0,(0,0,w,max(1,round(h0*.25))))
  else:
   donor='Ç' if c=='Ş' else 'ç';base_d='C' if c=='Ş' else 'c';donorim=crop(donor);body=crop(base_d)
   extra=max(2,donorim.height-body.height);cedilla=donorim.crop((0,donorim.height-extra,donorim.width,donorim.height));bbox=cedilla.getbbox()
   assert bbox
   cedillacolor=crop(donor,colorim).crop((0,donorim.height-extra,donorim.width,donorim.height)).crop(bbox);cedilla=cedilla.crop(bbox)
   canvas=Image.new('L',(w,h0+extra));canvas.paste(src,(0,0));canvas.paste(cedilla,((w-cedilla.width)//2,h0+extra-cedilla.height));cc=Image.new('L',(w,h0+extra));cc.paste(src_col,(0,0));cc.paste(cedillacolor,((w-cedilla.width)//2,h0+extra-cedilla.height))
  q[1]=ord(c);q[4],q[5]=canvas.size;q[8]+=rise
  new.append((q,canvas,cc))
 if hook is None:
  from font_work import editable
  hook=editable
 new=hook(font,tex,new)
 # Every new glyph rectangle is in added rows. Old texture blocks/alpha remain bytes exact.
 height=align(max(v.height for q,v,cc in new));row=Image.new('L',(pw,height));rowcol=Image.new('L',(pw,height));x=0
 for q,v,cc in new:
  assert x+v.width<=pw
  q[2]=x;q[3]=ph;row.paste(v,(x,0));rowcol.paste(cc,(x,0));x+=align(v.width+2)
 newcol=col+cmpr_encode(rowcol)
 newalpha=alpha+i4_encode(row)
 assert len(newcol)==len(newalpha)==pw*(ph+height)//2
 return h,(newcol,newalpha,ph+height),gl+[tuple(q) for q,v,cc in new]
def extend(p,f):
 Tex=ptex(p);Fonts=fonts(f);new_tex={};new_fonts={}
 for font in Fonts:
  h,t,gl=glyphs(font,Tex);assert h not in new_tex
  new_tex[h]=t;new_fonts[font[0]]=sorted(gl,key=lambda a:a[1])
 # Rebuild textures in physical order, preserving all non-target planes and any padding.
 out=bytearray(p[:min(r[1][6] for r in Tex.values())]);last=len(out)
 for key,(off,r,col,alpha) in sorted(Tex.items(),key=lambda x:x[1][1][6]):
  h,fmt,w,h0,pw,ph,o,fx,fy,z=r
  out+=p[last:o];last=o+z*2;new_off=len(out)
  if h in new_tex:
   col,alpha,newh=new_tex[h];h0=newh;ph=newh;fy=0x3f800000;z=len(col)
  out+=col+alpha
  s.pack_into('>II4H4I',out,off,h,fmt,w,h0,pw,ph,new_off,fx,fy,z)
 out+=p[last:]
 # Keep original descriptor offsets/RELO pointer locations; repack glyph and kerning arrays.
 first=min(r[1][3] for r in Fonts);fo=bytearray(f[:first]);glyph_ptr={};kern_ptr={}
 for off,r,gl,ker in sorted(Fonts,key=lambda x:x[1][3]):
  glyph_ptr[off]=len(fo);fo+=b''.join(s.pack('>I10H',*g) for g in new_fonts[off])
 for off,r,gl,ker in sorted(Fonts,key=lambda x:x[1][4]):
  kern_ptr[off]=len(fo);fo+=ker
 for off,r,gl,ker in Fonts:
  h,n,nk,gp,kp,z,height,fx,fy=r
  s.pack_into('>IHHIIIIII',fo,off,h,len(new_fonts[off]),nk,glyph_ptr[off],kern_ptr[off],z,height,fx,fy)
 return bytes(out),bytes(fo)
