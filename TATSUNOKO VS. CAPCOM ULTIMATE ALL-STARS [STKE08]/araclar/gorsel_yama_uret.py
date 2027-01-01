import pathlib,struct
def prs(s,n):
 o=bytearray();i=0;flags=bits=0
 def bit():
  nonlocal i,flags,bits
  if not bits:flags=s[i];i+=1;bits=8
  v=flags>>7;flags=(flags<<1)&255;bits-=1;return v
 while len(o)<n:
  if bit():o.append(s[i]);i+=1;continue
  if bit():
   a,c=s[i:i+2];i+=2;w=(a<<8)|c
   off=(w>>3)-8192;ln=w&7
   if ln:ln+=2
   else:ln=s[i]+1;i+=1
  else:
   ln=(bit()<<1|bit())+2;off=s[i]-256;i+=1
  for _ in range(ln):o.append(o[off])
 return bytes(o),i

def members(b):
 n=struct.unpack_from('>I',b,4)[0]
 for i in range(n):
  x=b[16+i*48:64+i*48];name=x[:36].split(b'\0')[0].decode('ascii','replace');off,size,raw=struct.unpack_from('>III',x,36)
  yield i,name,off,size,raw
def u8(b):
 assert b[:4]==b'U\xaa8-'
 start,head,data=struct.unpack_from('>III',b,4);n=struct.unpack_from('>I',b,start+8)[0];base=start+n*12
 dirs=[(n,'')]
 for i in range(1,n):
  while i>=dirs[-1][0]:dirs.pop()
  a,c,d=struct.unpack_from('>III',b,start+i*12);loc=base+(a&0xffffff);name=b[loc:b.index(0,loc)].decode('ascii','replace');path=dirs[-1][1]+'/'+name
  if a>>24:dirs.append((d,path))
  else:yield i,path,c,d

from PIL import Image,ImageDraw,ImageFont
def rgb5a3(v):
 if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
 return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def rgb565(v):return ((v>>11)*255//31,(v>>5&63)*255//63,(v&31)*255//31,255)

def tpl_info(q):
 assert q[:4]==bytes.fromhex('0020af30')
 count,table=struct.unpack_from('>II',q,4);assert count==1
 hdr,pal=struct.unpack_from('>II',q,table);h,w,fmt,off=struct.unpack_from('>HHII',q,hdr)
 tiles={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),4:(4,4,32),5:(4,4,32),6:(4,4,64),8:(8,8,32),9:(8,4,32),14:(8,8,32)}
 tw,th,bs=tiles[fmt];size=((w+tw-1)//tw)*((h+th-1)//th)*bs
 assert off+size<=len(q)
 colors=[]
 if pal:
  n,unpacked,pad,pt,pdata=struct.unpack_from('>HBBII',q,pal)
  for i in range(n):
   v=struct.unpack_from('>H',q,pdata+2*i)[0]
   colors.append(rgb5a3(v) if pt==2 else rgb565(v) if pt==1 else (v&255,)*3+(v>>8,))
 return w,h,fmt,off,size,tw,th,bs,colors,hdr
def tpl(q):
 w,h,fmt,off,size,tw,th,bs,colors,hdr=tpl_info(q);im=Image.new('RGBA',(w,h));px=im.load()
 for y in range(0,h,th):
  for x in range(0,w,tw):
   raw=q[off:off+bs];off+=bs
   if fmt==14:
    for block in range(4):
     c0,c1,ix=struct.unpack_from('>HHI',raw,block*8);a,b=rgb565(c0),rgb565(c1)
     blend=lambda p,q,n,d:tuple((p[i]*n+q[i]*(d-n))//d for i in range(4))
     pal=[a,b,blend(a,b,2,3),blend(b,a,2,3)] if c0>c1 else [a,b,blend(a,b,1,2),(0,0,0,0)]
     for j in range(16):
      xx=x+(block%2)*4+j%4;yy=y+(block//2)*4+j//4
      if xx<w and yy<h:px[xx,yy]=pal[ix>>(30-j*2)&3]
    continue
   for j in range(tw*th):
    xx=x+j%tw;yy=y+j//tw
    if xx>=w or yy>=h:continue
    if fmt in (0,8):v=raw[j//2]>>(4 if j%2==0 else 0)&15;c=colors[v] if fmt==8 else (v*17,)*3+(255,)
    elif fmt in (1,9):v=raw[j];c=colors[v] if fmt==9 else (v,)*3+(255,)
    elif fmt==2:v=raw[j];c=((v&15)*17,)*3+((v>>4)*17,)
    elif fmt==3:a,v=raw[j*2:j*2+2];c=(v,v,v,a)
    elif fmt==4:c=rgb565(int.from_bytes(raw[j*2:j*2+2],'big'))
    elif fmt==5:c=rgb5a3(int.from_bytes(raw[j*2:j*2+2],'big'))
    elif fmt==6:a,rr=raw[j*2:j*2+2];g,b=raw[32+j*2:34+j*2];c=(rr,g,b,a)
    px[xx,yy]=c
 return im

import hashlib,csv,os,collections,xml.etree.ElementTree as ET
from PIL import ImageFilter
ROOT=pathlib.Path(__file__).resolve().parents[1]
WORK=pathlib.Path.home()/'AppData/Local/Temp/opencode/wii/STKE08'
SOURCE=WORK/'kaynak/files'
PATCH=ROOT/'yama/riivolution'
def sha(b):return hashlib.sha256(b).hexdigest()
def align(x,n=16):return (x+n-1)//n*n
def compress(raw):
 out=bytearray();ctrl=-1;bits=0;idx=collections.defaultdict(list);pos=0
 def bit(v):
  nonlocal ctrl,bits
  if not bits:ctrl=len(out);out.append(0);bits=8
  bits-=1
  if v:out[ctrl]|=1<<bits
 while pos<len(raw):
  key=raw[pos:pos+3];best=0;dist=0
  if len(key)==3:
   for prev in reversed(idx[key][-64:]):
    d=pos-prev
    if d>8192:break
    n=3
    while n<256 and pos+n<len(raw) and raw[prev+n]==raw[pos+n]:n+=1
    if n>best:best=n;dist=d
    if n==256:break
  if best>=3:
   if dist<=256 and best<=5:
    bit(0);bit(0);bit((best-2)>>1);bit((best-2)&1);out.append((-dist)&255)
   else:
    bit(0);bit(1);word=((-dist)&8191)<<3
    if best<=9:word|=best-2;out.extend(word.to_bytes(2,'big'))
    else:out.extend(word.to_bytes(2,'big'));out.append(best-1)
   step=best
  else:bit(1);out.append(raw[pos]);step=1
  for j in range(pos,pos+step):
   if j+3<=len(raw):
    bucket=idx[raw[j:j+3]];bucket.append(j)
    if len(bucket)>128:del bucket[:64]
  pos+=step
 bit(0);bit(1);out.extend(b'\0\0')
 return bytes(out)
def encode_tpl(q,img):
 w,h,fmt,off,size,tw,th,bs,colors,hdr=tpl_info(q);assert img.size==(w,h)
 # Single-level native source only: unchanged headers/palette and storage bounds.
 assert q[hdr+33]==0 and q[hdr+34]==0,('mipmap',q[hdr:hdr+36].hex())
 px=img.load();out=bytearray();cache={}
 if fmt==14:
  import io
  ww=(w+7)&~7;hh=(h+7)&~7;padded=Image.new('RGBA',(ww,hh));padded.paste(img,(0,0))
  stream=io.BytesIO();padded.save(stream,format='DDS',pixel_format='DXT1');dds=stream.getvalue();assert dds[84:88]==b'DXT1' and len(dds)==128+ww*hh//2
  raw=dds[128:];bw=ww//4
  for y in range(0,hh//4,2):
   for x in range(0,bw,2):
    for dy,dx in ((0,0),(0,1),(1,0),(1,1)):
     pos=((y+dy)*bw+x+dx)*8;a,b,ix=struct.unpack_from('<HHI',raw,pos)
     rev=sum(((ix>>(2*j))&3)<<(30-2*j) for j in range(16));out+=struct.pack('>HHI',a,b,rev)
  assert len(out)==size;return q[:off]+bytes(out)+q[off+size:]
 def nearest(c):
  if c not in cache:
   r,g,b,a=c
   cache[c]=min(range(len(colors)),key=lambda i:sum((c[k]*a-colors[i][k]*colors[i][3])**2 for k in range(3))+3*255**2*(a-colors[i][3])**2)
  return cache[c]
 for y in range(0,h,th):
  for x in range(0,w,tw):
   block=bytearray(bs)
   for j in range(tw*th):
    xx=x+j%tw;yy=y+j//tw;c=px[xx,yy] if xx<w and yy<h else (0,0,0,0)
    r,g,b,a=c;v=round((r+g+b)/3)
    if fmt in (8,9):
     v=nearest(c)
     if fmt==8:block[j//2]|=v<<(4 if j%2==0 else 0)
     else:block[j]=v
    elif fmt==0:block[j//2]|=round(v/17)<<(4 if j%2==0 else 0)
    elif fmt==1:block[j]=v
    elif fmt==2:block[j]=(round(a/17)<<4)|round(v/17)
    elif fmt==3:block[j*2:j*2+2]=bytes((a,v))
    elif fmt==5:
     v=(0x8000|round(r*31/255)<<10|round(g*31/255)<<5|round(b*31/255)) if a>=250 else (round(a*7/255)<<12|round(r/17)<<8|round(g/17)<<4|round(b/17))
     block[j*2:j*2+2]=v.to_bytes(2,'big')
    elif fmt==6:block[j*2:j*2+2]=bytes((a,r));block[32+j*2:34+j*2]=bytes((g,b))
    else:raise ValueError(('unsupported write format',fmt))
   out+=block
 assert len(out)==size
 return q[:off]+bytes(out)+q[off+size:]
def render(q,text,style):
 src=tpl(q);w,h=src.size
 if style=='home_mask':
  bb=src.convert('L').point(lambda v:255 if v>32 else 0).getbbox();assert bb
  from fontTools.ttLib import TTFont
  cmap=TTFont('C:/Windows/Fonts/arial.ttf').getBestCmap();assert all(ord(c) in cmap for c in text)
  font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',100);z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+4,z[3]-z[1]+4));ImageDraw.Draw(mask).text((2-z[0],2-z[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox())
  x,y,x2,y2=bb;scale=min((w-4)/mask.width,(y2-y)/mask.height);nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale));im=Image.new('L',(w,h));xx=0 if x<2 else max(0,min(w-nw,(x+x2-nw)//2));im.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(xx,y+(y2-y-nh)//2));return im.convert('RGBA')
 if style.startswith('repeat_'):
  final=Image.new('RGBA',(w,h));font=ImageFont.truetype('C:/Windows/Fonts/arialbi.ttf',100)
  for left,right in ((0,w//2),(w//2,w)):
   bb=src.crop((left,0,right,h)).getchannel('A').point(lambda a:255 if a>40 else 0).getbbox();assert bb
   bx,by,bx2,by2=bb;tbox=font.getbbox(text,stroke_width=0);patch=Image.new('RGBA',(tbox[2]-tbox[0]+2,tbox[3]-tbox[1]+2));d=ImageDraw.Draw(patch)
   d.text((1-tbox[0],1-tbox[1]),text,font=font,fill=(210,0,0,255) if style=='repeat_red' else (255,255,255,255));patch=patch.crop(patch.getbbox())
   final.alpha_composite(patch.resize((bx2-bx,by2-by),Image.Resampling.LANCZOS),(left+bx,by))
  return final
 bbox=src.getchannel('A').point(lambda a:255 if a>48 else 0).getbbox();assert bbox
 x0,y0,x1,y1=bbox
 if text=='.':
  im=Image.new('RGBA',(w,h));d=ImageDraw.Draw(im);sz=max(3,round((y1-y0)*.18));d.ellipse((x0,y1-sz-2,x0+sz+2,y1),fill='black');d.ellipse((x0+1,y1-sz-1,x0+sz+1,y1-1),fill='white');return im
 # Text-only sprites: use original visual bounds, colors and alpha; preserve native palette.
 pal=tpl_info(q)[8]
 colors=collections.Counter(c for c in src.getdata() if c[3]>210)
 saturated=[c for c in colors if max(c[:3])-min(c[:3])>90]
 outline=max(saturated,key=lambda c:colors[c])[:3] if style in ('battle','hudassist') and saturated else (8,8,8)
 fontname={'battle':'georgiab.ttf','title':'georgiaz.ttf','italic':'arialbi.ttf','normal':'arialbd.ttf','rank':'arialbi.ttf','gold':'georgiab.ttf','menu':'ariblk.ttf','menu_blur':'ariblk.ttf','menu_red':'ariblk.ttf','hud':'georgiab.ttf','hudsmall':'arialbd.ttf','hudassist':'arialbd.ttf'}[style]
 fontpath=pathlib.Path('C:/Windows/Fonts')/fontname
 from fontTools.ttLib import TTFont
 cmap=TTFont(fontpath).getBestCmap()
 assert all(ord(c) in cmap for c in text if c not in '\n'),('missing glyph',fontname,text)
 font=ImageFont.truetype(str(fontpath),120)
 titlecolor=max(saturated,key=lambda c:colors[c])[:3] if style in ('title','hud','hudsmall') and saturated else None
 if titlecolor:outline=(8,8,8) if style=='hudsmall' else (255,255,255)
 if style=='menu_red':outline=(8,8,8)
 # Fill/outline masks rendered at 2x; fit measured source bounds, retaining transparent margins.
 lines=text.split('\\n');spacing=6
 boxes=[font.getbbox(t,stroke_width=5) for t in lines]
 tw=max(z[2]-z[0] for z in boxes)+12;th=sum(z[3]-z[1] for z in boxes)+spacing*(len(lines)-1)+12
 canvas=Image.new('RGBA',(tw,th));d=ImageDraw.Draw(canvas);yy=6
 for t,z in zip(lines,boxes):
  xx=(tw-(z[2]-z[0]))//2-z[0]
  fill=(255,255,255,255)
  if style=='menu_red':fill=(255,130,0,255)
  if titlecolor:fill=titlecolor+(255,)
  elif style=='gold':fill=(255,222,155,255)
  elif style=='rank':fill=(180,215,246,255)
  d.text((xx,yy-z[1]),t,font=font,fill=fill,stroke_width=5,stroke_fill=outline+(255,))
  yy+=z[3]-z[1]+spacing
 box=canvas.getbbox();assert box;canvas=canvas.crop(box)
 # Avoid distorting short translations: cap native aspect to max width, keep original height.
 boxw=x1-x0;boxh=y1-y0
 scale=min(boxw/canvas.width,boxh/canvas.height)
 rw=min(boxw,max(1,round(canvas.width*scale)));rh=min(boxh,max(1,round(canvas.height*scale)))
 if style=='battle':rw=boxw;rh=boxh
 if style in ('hud','hudsmall','hudassist'):rh=boxh
 img=Image.new('RGBA',(w,h));img.alpha_composite(canvas.resize((rw,rh),Image.Resampling.LANCZOS),(x0+(boxw-rw)//2,y0+(boxh-rh)//2))
 if style=='menu_blur':img=img.filter(ImageFilter.GaussianBlur(radius=2))
 return img

def tex0_members(raw):
 import re
 for m in re.finditer(b'TEX0',raw):
  o=m.start()
  if o+44>len(raw):continue
  length,ver,parent,dat,nm=struct.unpack_from('>IIiIi',raw,o+4)
  if ver not in (1,2,3) or not (0<length<=len(raw)-o) or not 0<=o+nm<len(raw):continue
  name=raw[o+nm:].split(b'\0',1)[0].decode('ascii','replace')
  w,h,fmt,levels=struct.unpack_from('>HHII',raw,o+28)
  if fmt not in (2,3,5,6,14) or levels!=1:continue
  tw,th,bs={2:(8,4,32),3:(4,4,32),5:(4,4,32),6:(4,4,64),14:(8,8,32)}[fmt]
  size=((w+tw-1)//tw)*((h+th-1)//th)*bs
  if dat+size>length:continue
  yield name,o,length,dat,size,w,h,fmt
def fake_tpl(raw,t):
 name,o,length,dat,size,w,h,fmt=t
 q=bytearray(64);struct.pack_into('>III',q,0,0x0020af30,1,12);struct.pack_into('>II',q,12,20,0);struct.pack_into('>HHII',q,20,h,w,fmt,64)
 return bytes(q)+raw[o+dat:o+dat+size]
def csv_rows():
 return list(csv.DictReader((ROOT/'ceviri/gorseller.csv').open(encoding='utf-8-sig',newline='')))
def entry_for(b,i):
 return list(members(b))[i]
def rel_home_member_guard(i,original):
 return entry_for(original,i)[1] in ('cmn/homebutton2/home.csv','cmn/homebutton2/home_nosave.csv','cmn/homebutton2/homebtn_eng.arc')
def reconstruct(original,replacements):
 b=bytearray(original)
 for i,raw in replacements.items():
  _,name,off,size,oldraw=entry_for(original,i);assert len(raw)==oldraw or rel_home_member_guard(i,original)
  comp=compress(raw);assert prs(comp,len(raw))[0]==raw
  if len(comp)>size:
   newoff=align(len(b));b.extend(b'\0'*(newoff-len(b)));b.extend(comp);b.extend(b'\0'*(align(len(b))-len(b)))
  else:
   newoff=off;b[off:off+len(comp)]=comp
  struct.pack_into('>III',b,16+i*48+36,newoff,len(comp),len(raw))
 struct.pack_into('>I',b,12,len(b))
 return bytes(b)
def produce():
 from ui_render_plan import load as load_render_plan,selected
 render_plan=load_render_plan()
 rows=csv_rows();groups=collections.defaultdict(list)
 for row in rows:
  for spec in row['targets'].split(';'):
   rel,i=spec.split('@');groups[rel,int(i)].append(row)
 edits=collections.defaultdict(dict);previews=[];count=0
 for (rel,i),items in sorted(groups.items()):
  original=(SOURCE/rel).read_bytes();_,name,off,size,n=entry_for(original,i);raw,k=prs(original[off:off+size],n);assert len(raw)==n
  is_u8=raw[:4]==bytes.fromhex('55aa382d');buf=bytearray(raw)
  m={path:(o,sz) for j,path,o,sz in u8(raw)} if is_u8 else {'TEX0/'+t[0]:t for t in tex0_members(raw)}
  for row in items:
   if is_u8:o,sz=m[row['path']];q=raw[o:o+sz];reference=q
   else:
    t=m[row['path']];_,to,tl,dat,sz,*_=t;o=to+dat;q=fake_tpl(raw,t);reference=raw[to:to+tl]
   if row['EN']==row['TR']:continue
   # Each row references the verified source texture SHA per target. Fail closed.
   expected=dict(x.split('=',1) for x in row['sha256'].split(';'))[rel+'@'+str(i)]
   assert sha(reference)==expected,(row['path'],rel,i)
   im=render_plan.render(q,row,rel,i,reference,o,sz) if selected(row) else render(q,row['TR'],row['style']);new=encode_tpl(q,im)
   assert len(new)==len(q) and new!=q
   payload=new if is_u8 else new[64:]
   assert len(payload)==sz
   buf[o:o+sz]=payload;count+=1
   if (row['path'],row['TR']) not in {(a,b) for a,b,c in previews}:previews.append((row['path'],row['TR'],tpl(new)))
  if (rel,i)==('fpack/cmn/0000.fpk',5):
   from home_menu import patch_font_arc
   buf=bytearray(patch_font_arc(bytes(buf),ROOT))
  if buf!=raw:edits[rel][i]=bytes(buf)
 from home_menu import patch_csv,home_rows
 if home_rows(ROOT):
  rel='fpack/cmn/0000.fpk';original=(SOURCE/rel).read_bytes()
  for i in (2,12):
   _,_,off,size,n=entry_for(original,i);raw,k=prs(original[off:off+size],n);edits[rel][i]=patch_csv(raw,ROOT,i)
 from seq_metni import entries as seq_entries,patch as seq_patch,safe as seq_safe
 seq_count=0
 for (rel,i),seqrows in seq_entries(ROOT).items():
  original=(SOURCE/rel).read_bytes();_,_,off,size,n=entry_for(original,i);raw,k=prs(original[off:off+size],n);new=seq_patch(raw,seqrows)
  if new!=raw:edits[rel][i]=new;seq_count+=sum(seq_safe(x) for x in seqrows)
 print('SEQ fixed-slot translated',seq_count)
 root=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(root,'id',game='STKE',developer='08')
 opt=ET.SubElement(ET.SubElement(ET.SubElement(root,'options'),'section',name='Tatsunoko vs. Capcom'),'option',name='Türkçe görsel yama (kısmi)',id='tr',default='1');ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
 patch=ET.SubElement(root,'patch',id='tr_patch');total=0
 def add(rel,tag,offset,payload,resize=False):
  nonlocal total
  dest=PATCH/'STKE08/files'/(rel+'.'+tag);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(payload);total+=len(payload)
  ET.SubElement(patch,'file',disc='/'+rel,external=dest.relative_to(PATCH).as_posix(),offset=hex(offset),length=hex(len(payload)),resize='true' if resize else 'false')
 for rel,repl in sorted(edits.items()):
  original=(SOURCE/rel).read_bytes();new=reconstruct(original,repl)
  indexlen=16+48*len(list(members(original)))
  add(rel,'index',0,new[:indexlen])
  for i in repl:
   _,_,o,s,_=entry_for(new,i)
   if o<len(original):add(rel,'member_'+str(i),o,new[o:o+s])
  if len(new)>len(original):add(rel,'append',len(original),new[len(original):],True)
 from seq_native_font import add_memory
 add_memory(patch)
 ET.indent(root);PATCH.mkdir(parents=True,exist_ok=True);ET.ElementTree(root).write(PATCH/'STKE08.xml',encoding='utf-8',xml_declaration=True)
 sheet=Image.new('RGB',(700,len(previews)*100),'#343434');d=ImageDraw.Draw(sheet)
 for i,(name,tr,im) in enumerate(previews):
  im.thumbnail((695,76));sheet.paste(im,(0,100*i+20),im);d.text((0,100*i),tr+' '+name,fill='white',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',12))
 sheet.save(WORK/'translated_contact.png')
 print('produced',count,'textures across',len(edits),'FPKs',total,'bytes',len(rows),'logical rows')
if __name__=='__main__':produce()
