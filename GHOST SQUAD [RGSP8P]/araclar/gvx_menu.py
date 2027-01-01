"""Native English HUD/training graphical labels, selected transparent RGB5A3 sprites."""
import csv,struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from mode_menu import paint,decode,encode,sha
# Source-matched text-only labels; no mixed art or icon is redrawn.
FLEX_STYLES={'rank','rank_small','goldmulti','greenmulti','redtext','plainmulti','notavailable','whiteoutline','creamtext','outline_red','player1','player2','player3','player4','rank_badge','partyblue','partyred','tactical','circuit_on','circuit_off','anim_red','anim_blue','anim_green','anim_gold','outline_white'}
def atlas_text(im,text,style,fontdir):
 w,h=im.size;a=np.asarray(im);r,g,b,alpha=a.transpose(2,0,1)
 active=(alpha>=130)&((r>90)|(g>90)|(b>90));active=active if active.any() else alpha>60
 yy,xx=np.where(active);assert len(xx);x0,x1,y0,y1=int(xx.min()),int(xx.max()+1),int(yy.min()),int(yy.max()+1)
 names={'rank':'timesbd.ttf','rank_small':'arial.ttf','goldmulti':'impact.ttf','greenmulti':'arialbd.ttf','redtext':'arial.ttf','plainmulti':'arial.ttf','notavailable':'impact.ttf','whiteoutline':'impact.ttf','creamtext':'timesbd.ttf','outline_red':'impact.ttf','player1':'impact.ttf','player2':'impact.ttf','player3':'impact.ttf','player4':'impact.ttf','partyblue':'arialbd.ttf','partyred':'arialbd.ttf','tactical':'timesbi.ttf','circuit_on':'timesbi.ttf','circuit_off':'timesbi.ttf','anim_red':'arialbi.ttf','anim_blue':'arialbi.ttf','anim_green':'arialbi.ttf','anim_gold':'arialbi.ttf','outline_white':'arialbi.ttf'}
 font=ImageFont.truetype(str(fontdir/names[style]),72);lines=text.splitlines();assert lines and all(z.strip() for z in lines)
 pad=2 if min(w,h)<35 else 3;Htot=min(h-2*pad,max(y1-y0,len(lines)*7));cell=Htot/len(lines);mask=Image.new('L',im.size);line_masks=[]
 for k,l in enumerate(lines):
  L,T,R,B=font.getbbox(l);m=Image.new('L',(R-L+8,B-T+8));ImageDraw.Draw(m).text((4-L,4-T),l,font=font,fill=255);m=m.crop(m.getbbox());assert m.width and m.height
  H=max(5,min(round(cell-1),h-2*pad));W=max(1,round(H*m.width/m.height));scale=min(1,(w-2*pad)/W);W=max(1,round(W*scale));H=max(5,round(H*scale));x=max(pad,min(w-W-pad,round((x0+x1-W)/2)));y=max(pad,min(h-H-pad,round((y0+y1-Htot)/2+k*cell+(cell-H)/2)));m=m.resize((W,H),Image.Resampling.LANCZOS);line=Image.new('L',im.size);line.paste(m,(x,y));mask.paste(m,(x,y));line_masks.append(line)
 out=Image.new('RGBA',im.size)
 def layer(rgb,m):
  q=Image.new('RGBA',im.size,rgb);q.putalpha(m);out.alpha_composite(q)
 if style in ('rank','goldmulti','creamtext','redtext','outline_red'):layer((175,10,0),mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)))
 if style=='greenmulti':layer((0,200,0),mask.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1)))
 if style!='plainmulti':layer((0,0,0),mask.filter(ImageFilter.MaxFilter(3)))
 if style=='outline_red':
  q=Image.new('RGBA',im.size,(65,0,0,0));q.putalpha(mask.point(lambda v:v//2));out.alpha_composite(q)
 elif style=='outline_white':
  layer((220,220,220),mask.filter(ImageFilter.MaxFilter(3)));q=Image.new('RGBA',im.size);q.putalpha(mask);out.paste((0,0,0,0),(0,0,w,h),mask)
 elif style.startswith('player') or style.startswith('anim_'):
  color={'player1':(23,95,255),'player2':(220,20,10),'player3':(0,165,0),'player4':(250,180,0),'anim_red':(230,25,15),'anim_blue':(27,90,255),'anim_green':(20,195,40),'anim_gold':(255,195,20)}[style];grad=np.clip((np.arange(h)-y0)/max(1,y1-y0),0,1)[:,None];top=np.array((255,255,255));bottom=np.array(color);c=(top*(1-grad)+bottom*grad).astype('uint8');q=Image.fromarray(np.repeat(c[:,None,:],w,axis=1),'RGB').convert('RGBA');q.putalpha(mask);out.alpha_composite(q)
 elif style in ('partyblue','partyred'):
  layer((245,200,65),mask);end=text.find(' ');prefix=text[:end] if end>=0 else text;fraction=font.getlength(prefix)/font.getlength(text);box=mask.getbbox();cut=round(box[0]+fraction*(box[2]-box[0]));m=Image.new('L',im.size);m.paste(mask.crop((0,0,cut,h)),(0,0));layer((85,225,255) if style=='partyblue' else (240,75,20),m)
 elif style=='notavailable':
  for j,m in enumerate(line_masks):layer((53,150,45) if j==0 else (225,20,30),m)
 elif style in ('circuit_on','circuit_off'):
  layer((255,235,140),line_masks[0]);layer((255,85,30) if style=='circuit_on' else (75,105,255),line_masks[1])
 elif style=='tactical':layer((255,244,172),mask)
 elif style in ('rank','goldmulti','creamtext'):
  grad=np.clip((np.arange(h)-y0)/max(1,y1-y0),0,1)[:,None];top=np.array((255,255,255));bottom=np.array((255,175,0));c=(top*(1-grad)+bottom*grad).astype('uint8');q=Image.fromarray(np.repeat(c[:,None,:],w,axis=1),'RGB').convert('RGBA');q.putalpha(mask);out.alpha_composite(q)
 elif style=='rank_small':layer((255,243,175),mask)
 else:layer((255,255,255),mask)
 return out
def hud_paint(im,text,style,fontdir):
 if style=='blur_gold':return atlas_text(im,text,'goldmulti',fontdir).filter(ImageFilter.GaussianBlur(1.1))
 if style=='rot_rank':return atlas_text(im.transpose(Image.Transpose.ROTATE_90),text,'rank',fontdir).transpose(Image.Transpose.ROTATE_270)
 if style=='rot_dot':
  src=im.transpose(Image.Transpose.ROTATE_90);w,h=src.size;bb=src.getchannel('A').point(lambda v:255 if v>80 else 0).getbbox();assert bb
  font=ImageFont.truetype(str(fontdir/'arialbd.ttf'),10);L,T,R,B=font.getbbox(text);grid=Image.new('L',(R-L+4,B-T+4));ImageDraw.Draw(grid).text((2-L,2-T),text,font=font,fill=255);grid=grid.crop(grid.getbbox());assert grid.width and grid.height
  step=min(4,max(2,(w-6)//grid.width),max(2,(h-8)//grid.height));gw,gh=grid.width*step,grid.height*step;x=max(3,min(w-gw-3,round((bb[0]+bb[2]-gw)/2)));y=max(3,min(h-gh-3,round((bb[1]+bb[3]-gh)/2)));m=Image.new('L',(w,h));draw=ImageDraw.Draw(m)
  for yy in range(grid.height):
   for xx in range(grid.width):
    if grid.getpixel((xx,yy))>85:draw.ellipse((x+xx*step,y+yy*step,x+xx*step+max(1,step-2),y+yy*step+max(1,step-2)),fill=255)
  out=Image.new('RGBA',(w,h));q=Image.new('RGBA',(w,h),(0,165,0));q.putalpha(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)));out.alpha_composite(q);q=Image.new('RGBA',(w,h),(235,255,230));q.putalpha(m);out.alpha_composite(q);return out.transpose(Image.Transpose.ROTATE_270)
 if style=='ordinal':
  w,h=im.size;out=Image.new('RGBA',im.size);bb=im.getchannel('A').getbbox();assert bb;x=bb[0]+3;y=bb[3]-7;dr=ImageDraw.Draw(out);dr.ellipse((x-2,y-2,x+6,y+6),fill=(150,10,0,255));dr.ellipse((x,y,x+4,y+4),fill=(255,205,0,255));return out
 if style.startswith('credit_role_'):
  cutoff=int(style.rsplit('_',1)[1]);assert cutoff<im.width
  pane=im.crop((0,0,cutoff,im.height));alpha=pane.getchannel('A');bb=alpha.point(lambda v:255 if v>60 else 0).getbbox();assert bb
  x0,y0,x1,y1=bb;font=ImageFont.truetype(str(fontdir/'impact.ttf'),80);L,T,R,B=font.getbbox(text);m=Image.new('L',(R-L+8,B-T+8));ImageDraw.Draw(m).text((4-L,4-T),text,font=font,fill=255);m=m.crop(m.getbbox());H=max(5,y1-y0);W=max(1,round(H*m.width/m.height));ratio=min(1,x1/max(1,W));W=max(1,round(W*ratio));H=max(5,round(H*ratio));m=m.resize((W,H),Image.Resampling.LANCZOS);out=im.copy();new=Image.new('RGBA',pane.size);q=Image.new('RGBA',m.size,'white');q.putalpha(m);new.paste(q,(max(0,x1-W),y0+(y1-y0-H)//2));out.paste(new,(0,0));return out
 if style=='rank_badge':
  assert im.size==(120,26)
  out=im.copy();out.paste(atlas_text(im.crop((0,0,87,im.height)),text,'plainmulti',fontdir),(0,0));return out
 if style=='bar_title':
  assert im.height==26
  out=im.copy();out.paste(atlas_text(im.crop((0,0,im.width,20)),text,'goldmulti',fontdir),(0,0));return out
 if style in FLEX_STYLES:return atlas_text(im,text,style,fontdir)
 if style in ('black','red','warm','header','green','white'):
  if style!='white':return paint(im,text,style,fontdir)
 # Match color, source line count and native placement.
 w,h=im.size;arr=np.asarray(im);r,g,b,a=arr.transpose(2,0,1)
 colors={'yellow':(255,249,172),'gray':(133,133,133),'cyan':(88,222,255),'cream':(255,239,160),'alertred':(255,70,40),'alertblue':(90,226,255),'success':(255,226,0),'graybold':(160,160,160),'cyanbold':(110,170,255),'white':(255,255,255),'greentrain':(249,255,240),'yellowglow':(255,255,210),'redglow':(255,255,220),'ready':(255,240,105),'change':(255,115,20),'alertredmixed':(255,255,255),'alertbluemixed':(255,255,255)}
 color=colors[style]
 if style=='gray':mask=(a>=100)&(r>65)&(g>65)&(b>65)
 elif style in ('cyan','alertblue','cyanbold'):mask=(a>=110)&(b>100)&(g>75)
 elif style=='alertred':mask=(a>=80)&(r>100)
 else:mask=(a>=130)&(r>110)&(g>100)
 if not mask.any():mask=a>70
 yy,xx=np.where(mask);assert len(xx)>0
 x0,x1,y0,y1=map(int,(xx.min(),xx.max()+1,yy.min(),yy.max()+1));lines=text.splitlines()
 bold=style in ('success','graybold','cyanbold','white','greentrain','cream','alertred','alertblue','alertredmixed','alertbluemixed','yellowglow','redglow','ready','change');serif=style in ('cream','alertred','alertblue','alertredmixed','alertbluemixed')
 name='timesbi.ttf' if serif else 'impact.ttf' if style in ('success','graybold','cyanbold','white','yellowglow','redglow','ready','change') else 'arialbd.ttf' if bold or style in ('gray','cyan','yellow') else 'arial.ttf'
 font=ImageFont.truetype(str(fontdir/name),72);m=Image.new('L',im.size)
 padding=4 if style=='greentrain' else 1
 block_h=min(h-2*padding,max(y1-y0,len(lines)*9));cell=block_h/len(lines)
 for k,l in enumerate(lines):
  L,T,R,B=font.getbbox(l);gim=Image.new('L',(R-L+8,B-T+8));ImageDraw.Draw(gim).text((4-L,4-T),l,font=font,fill=255);gim=gim.crop(gim.getbbox())
  H=max(7,min(round(cell-1),h-2*padding));W=min(w-2*padding,max(1,round(H*gim.width/gim.height)))
  if len(lines)==1 and not bold and x0<5:x=padding
  else:x=min(w-W-padding,max(padding,round((x0+x1-W)/2)))
  y=min(h-H-padding,max(padding,round((y0+y1-block_h)/2+k*cell)))
  gim=gim.resize((W,H),Image.Resampling.LANCZOS);m.paste(gim,(x,y))
 out=Image.new('RGBA',im.size)
 def layer(rgb,alpha):
  q=Image.new('RGBA',im.size,rgb);q.putalpha(alpha);out.alpha_composite(q)
 if style=='greentrain':
  layer((0,235,0),m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1)))
  layer((220,0,0),m.filter(ImageFilter.MaxFilter(5)))
 if style in ('success','redglow'):layer((180,32,0),m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)))
 if style=='yellowglow':layer((255,212,0),m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(1)))
 layer((0,0,0),m.filter(ImageFilter.MaxFilter(3)));layer(color,m)
 if style.endswith('mixed'):
  # Retain the source color-coded first word and white explanatory text.
  prefix=text.split(':',1)[0]+':'; frac=font.getlength(prefix)/font.getlength(text);mask=Image.new('L',im.size);cut=min(w,x+round(W*frac));mask.paste(m.crop((0,0,cut,h)),(0,0));layer((255,72,40) if style=='alertredmixed' else (85,225,255),mask)
 return out
def build_gvx(root,source,fontdir,preview=None):
 table=root/'ceviri/gvx_labels.csv';rows=list(csv.DictReader(table.open(encoding='utf-8')));result={}
 for file in sorted(set(r['file'] for r in rows)):
  rel='spr/'+file;b=(source/'files'/rel).read_bytes();out=bytearray(b);n,idx,count,sp=struct.unpack_from('>4I',b);base=idx+4*n
  sprites=[struct.unpack_from('>IIffffHHHH',b,sp+32*i) for i in range(count)];records=[];pics=[]
  for row in (r for r in rows if r['file']==file):
   i,t,x,y,X,Y=map(lambda k:int(row[k]),('sprite','texture','x','y','X','Y'));s=sprites[i];assert (t,x,y,X,Y)==(s[0],*s[-4:])
   assert len(row['EN'].splitlines())==len(row['TR'].splitlines()) or row['style'] in FLEX_STYLES or row['style']=='rot_rank'
   for j,z in enumerate(sprites):
    if j!=i and z[0]==t:
     u,v,U,V=z[-4:];assert max(x,u)>=min(X,U) or max(y,v)>=min(Y,V),(i,j)
   o=base+struct.unpack_from('>I',b,idx+4*t)[0];w,h=struct.unpack_from('>HH',b,o+28);assert b[o+27]==5 and 0<=x<X<=w and 0<=y<Y<=h
   vals=np.frombuffer(b,dtype='>u2',offset=o+32,count=w*h).reshape(h//4,w//4,4,4).transpose(0,2,1,3).reshape(h,w)
   before=vals[y:Y,x:X].copy();im=decode(before)
   from rgb_assets import apply
   packed=apply(file,row,before)
   assert (before!=packed).any()
   for yy in range(y,Y):
    for xx in range(x,X):
     j=o+32+2*((yy//4)*(w//4)*16+(xx//4)*16+(yy%4)*4+xx%4);out[j:j+2]=int(packed[yy-y,xx-x]).to_bytes(2,'big')
   records.append({'sprite':i,'before_sha256':sha(before.astype('>u2').tobytes()),'after_sha256':sha(packed.tobytes()),'TR':row['TR']})
   pics.append((i,im,decode(packed)))
  dest=root/'yama/riivolution/RGSP8P/files'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(out)
  if preview:
   preview.mkdir(parents=True,exist_ok=True)
   for j in range(0,len(pics),16):
    sheet=Image.new('RGB',(1140,16*90),'#222222');d=ImageDraw.Draw(sheet)
    for k,(i,a,c) in enumerate(pics[j:j+16]):
     d.text((2,k*90),str(i),fill='white')
     for x,v in ((42,a),(590,c)):sheet.paste(v,(x,k*90+5),v)
    sheet.save(preview/f'{file}_{j:03}.png')
  result[file]={'source_sha256':sha(b),'patched_sha256':sha(out),'size':len(b),'records':records}
 return {'csv_sha256':sha(table.read_bytes()),'files':result}
