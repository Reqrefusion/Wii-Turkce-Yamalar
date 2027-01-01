"""Independent nested U8, LZH8 and changed native title pixel verification."""
from pathlib import Path
import csv,struct,hashlib
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageChops
from strap_dogrula import lzh,filesystem
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R2TP41/ui_1230/files'
SECOND_SOURCE=SOURCE.parent.parent/'ui_second/files'
THIRD_SOURCE=SOURCE.parent.parent/'ui_third/files'
THIRD_COUNTS={'STAGE0.PAC':1}
SECOND_COUNTS={'BONUS.PAC': 1, 'COLLECTION2D.PAC': 1, 'CSEL.PAC': 1, 'CUP.PAC': 1, 'CUPRESULT.PAC': 2, 'CUPSELECT.PAC': 2, 'CUPVIEW.PAC': 1, 'HOT.PAC': 1, 'LOBBY.PAC': 2, 'RESULT_BON.PAC': 1, 'RESULT_BR.PAC': 1, 'RESULT_STR.PAC': 1, 'RESULT_SUR.PAC': 1, 'TOURNAMENT.PAC': 1, 'WIN_ENT.PAC': 2, 'WIN_NXT.PAC': 2, 'WIN_SEL.PAC': 2}
FACE='C:/Windows/Fonts/ariblk.ttf'
COUNTS={'EXTRA.PAC':2,'MAINMENU.PAC':2,'MISSION.PAC':1,'OPTION.PAC':1,'RESULT_MIS.PAC':1,'RULE.PAC':1,'STAGE.PAC':1}
def sha(x):return hashlib.sha256(x).hexdigest()
def groups(root,table="menu_titles.csv",counts=COUNTS):
 d=defaultdict(list)
 with (root/'ceviri'/table).open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):d[r['pac']].append(r)
 assert {k:len(v) for k,v in d.items()}==counts
 return d
def layer(color,mask):
 a=Image.new('RGBA',mask.size,color);a.putalpha(mask);return a
def metallic(text,w,h):
 # The original uses black outline, light upper bevel and a cool steel lower gradient.
 font=ImageFont.truetype(FACE,120);l,t,r,b=font.getbbox(text)
 mask=Image.new('L',(r-l+56,b-t+56));ImageDraw.Draw(mask).text((28-l,28-t),text,font=font,fill=255)
 outer=mask.filter(ImageFilter.MaxFilter(21))
 shadow=Image.new('L',mask.size);shadow.paste(outer,(3,6));shadow=shadow.filter(ImageFilter.GaussianBlur(4))
 out=layer((0,0,0,255),shadow)
 out.alpha_composite(layer((31,37,44,255),outer))
 edge=mask.filter(ImageFilter.MaxFilter(7));out.alpha_composite(layer((210,219,224,255),edge))
 y0,y1=mask.getbbox()[1::2]
 grad=Image.new('RGBA',mask.size);d=ImageDraw.Draw(grad)
 stops=[(0.0,(250,252,255)),(.18,(219,225,229)),(.44,(161,168,174)),(.52,(217,226,235)),(.76,(156,175,193)),(1.0,(101,119,138))]
 for y in range(mask.height):
  u=max(0,min(1,(y-y0)/max(1,y1-y0-1)))
  for (a,A),(b,B) in zip(stops,stops[1:]):
   if u<=b:
    col=tuple(round(v+(z-v)*(u-a)/(b-a)) for v,z in zip(A,B));break
  d.line((0,y,mask.width-1,y),fill=col+(255,))
 grad.putalpha(mask);out.alpha_composite(grad)
 # Thin native-like bright bevel at the top stroke.
 bevel=ImageChops.subtract(mask,mask.filter(ImageFilter.MinFilter(7))).point(lambda v:round(v*.42))
 out.alpha_composite(layer((255,255,255,255),bevel))
 out=out.crop(out.getchannel('A').getbbox())
 scale=h/out.height
 nw=max(1,min(w,round(out.width*scale)));nh=h
 return out.resize((nw,nh),Image.Resampling.LANCZOS)

def verify_tex(src,new,row):
 assert sha(src)==row['source_tpl_sha'] and len(src)==len(new) and src[:64]==new[:64]
 h,w,fmt,base=struct.unpack_from('>HHII',src,20);assert fmt==6 and base==64
 # Parse native blocks in physical order, independent from producer coordinates.
 coords={}
 for by in range((h+3)//4):
  for bx in range((w+3)//4):
   p=base+64*(by*((w+3)//4)+bx)
   for j in range(16):
    x=4*bx+j%4;y=4*by+j//4
    if x<w and y<h:
     ar=p+j*2;gb=p+32+j*2;coords[x,y]=(ar+1,gb,gb+1,ar)
 active=[(x,y) for (x,y),p in coords.items() if src[p[3]]]
 L=min(x for x,y in active);R=max(x for x,y in active)+1;T=min(y for x,y in active);B=max(y for x,y in active)+1
 assert (L,T,R,B)==tuple(map(int,row['roi'].split(',')))
 from varlik_plan import title_image
 im=title_image(src,row);left=(L+R-im.width)//2;top=(T+B-im.height)//2
 expected=bytearray(src);changed=0
 for y in range(T,B):
  for x in range(L,R):
   off=coords[x,y];old=tuple(src[k] for k in off)
   v=im.getpixel((x-left,y-top)) if left<=x<left+im.width and top<=y<top+im.height else (0,0,0,0)
   if not old[3] and not v[3]:continue
   for n,b in zip(off,v):expected[n]=b
   changed+=old!=v
 assert new==expected and changed>0
 return changed
def verify_titles(root,source,outputs,fst,table="menu_titles.csv",counts=COUNTS):
 total=0;count=0
 for pac,rs in groups(root,table,counts).items():
  paths=['menu/0/'+pac,'menu/1/'+pac];assert all('/'+p in fst for p in paths)
  a,b=((source/p).read_bytes() for p in paths)
  assert a==b and all(r['source_pac_sha']==sha(a) for r in rs)
  assert outputs[paths[0]]==outputs[paths[1]]
  raw,p=lzh(a);new,p2=lzh(outputs[paths[0]])
  assert p==p2 and a[4:p]==outputs[paths[0]][4:p2] and len(raw)==len(new) and filesystem(raw)==filesystem(new)
  expected=bytearray(raw);fs=filesystem(raw)
  for r in rs:
   o,n=fs[r['archive']];orig=raw[o:o+n];after=new[o:o+n];sub=filesystem(orig);assert sub==filesystem(after)
   q,z=sub[r['member']];oldtex=orig[q:q+z];newtex=after[q:q+z]
   px=verify_tex(oldtex,newtex,r);total+=px;count+=1
   expected[o+q:o+q+z]=newtex
  assert bytes(expected)==new
 assert count==sum(counts.values())
 print('MENU TITLES HATA 0',count,'unique physical paths',count*2,'locale copies',total*2,'native changed pixels')
 return total
