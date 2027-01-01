"""R2TP41 English HOME U8 overlay; source text and real raster labels."""

import csv,io,pathlib,struct,hashlib,math

from PIL import Image,ImageDraw,ImageFont

def sha(x):return hashlib.sha256(x).hexdigest()

def align(x,n=4):return (x+n-1)//n*n

def parse_font(f):
 assert f[:4]==b'RFNT' and struct.unpack_from('>I',f,8)[0]==len(f)
 p=16;blocks={}
 while p<len(f):
  tag=f[p:p+4].decode('ascii');size=struct.unpack_from('>I',f,p+4)[0];assert size>=8 and p+size<=len(f)
  blocks.setdefault(tag,[]).append((p,bytes(f[p:p+size])));p+=size
 assert p==len(f)
 fo,finf=blocks['FINF'][0];to,tglp=blocks['TGLP'][0];co,cwdh=blocks['CWDH'][0];maps=blocks['CMAP']
 start,end=struct.unpack_from('>HH',cwdh,8);assert start==0
 metrics=[struct.unpack_from('>bBB',cwdh,16+3*j) for j in range(end+1)]
 cmap={}
 for o,m in maps:
  first,last,method=struct.unpack_from('>HHH',m,8)
  if method==1:
   for c in range(first,last+1):
    gid=struct.unpack_from('>H',m,20+2*(c-first))[0]
    if gid!=65535:cmap[c]=gid
  elif method==2:
   count=struct.unpack_from('>H',m,20)[0]
   for j in range(count):
    c,gid=struct.unpack_from('>HH',m,22+j*4);assert c not in cmap;cmap[c]=gid
  else:raise ValueError(method)
 cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=struct.unpack_from('>BBBBIHHHHHHI',tglp,8)
 assert fmt==0 and rows==1 and cols==8 and (tw,th)==(32,256) and ss==4096
 assert ptr==to+48 and ptr+ss*sheets==co
 return blocks,cmap,metrics,(cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr)

def expand_font(f,required):
 blocks,cmap,metrics,info=parse_font(f);cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=info
 missing=sorted(set(required)-set(cmap))
 if not missing:return f
 # Preserve all 108 existing glyphs and metrics. Add as many actual sheets as needed.
 newmap=dict(cmap);newmetrics=list(metrics);newsheets=math.ceil((len(metrics)+len(missing))/(rows*cols));pixels=bytearray(f[ptr:ptr+sheets*ss]);pixels.extend(b'\0'*((newsheets-sheets)*ss))
 from native_work import image,sha
 for code in missing:
  char=chr(code);gid=len(newmetrics);newmap[code]=gid
  sh,cell=divmod(gid,rows*cols);ox=1+(cell%rows)*(cw+1);oy=1+(cell//rows)*(ch+1)
  proof={'source_sha256':sha(f),'char':char,'gid':gid,'page':sh,'roi':[ox,oy,ox+cw,oy+ch],'geometry':list(info),'source_metric_count':len(metrics)}
  def make():
   font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',26)
   left,top,right,bottom=font.getbbox(char,anchor='ls');width=right-left;advance=round(font.getlength(char))
   assert 0<width<=cw and top+baseline>=0 and bottom+baseline<=ch
   canvas=Image.new('L',(cw,ch));ImageDraw.Draw(canvas).text((-left,baseline),char,font=font,fill=255,anchor='ls')
   return canvas,{'metric':[left,width,advance]}
  canvas,meta=image('home_font',proof,make);left,width,advance=meta['metric']
  sh,cell=divmod(gid,rows*cols);x0=1+(cell%rows)*(cw+1);y0=1+(cell//rows)*(ch+1)
  for y in range(ch):
   for x in range(cw):
    xx=x0+x;yy=y0+y;off=sh*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
    v=round(canvas.getpixel((x,y))/17)
    if xx%2:pixels[off]=(pixels[off]&0xf0)|v
    else:pixels[off]=(pixels[off]&15)|(v<<4)
  newmetrics.append((left,width,advance))
 # Rebuild blocks with exact native offsets and new mapping entries; preserve all old glyph IDs.
 oldto,oldtglp=blocks['TGLP'][0];tglp=bytearray(oldtglp[:48])+pixels;struct.pack_into('>I',tglp,4,len(tglp));struct.pack_into('>H',tglp,16,newsheets)
 oldco,oldcwdh=blocks['CWDH'][0];cwdh=bytearray(oldcwdh[:16]);cwdh.extend(b''.join(struct.pack('>bBB',*m) for m in newmetrics));cwdh.extend(b'\0'*(align(len(cwdh))-len(cwdh)));struct.pack_into('>IHHI',cwdh,4,len(cwdh),0,len(newmetrics)-1,0)
 (o1,m1),(o2,m2)=blocks['CMAP'];a=bytearray(m1);first,last,method=struct.unpack_from('>HHH',a,8);assert method==1
 scan={}
 count=struct.unpack_from('>H',m2,20)[0]
 for j in range(count):
  c,g=struct.unpack_from('>HH',m2,22+j*4);scan[c]=g
 for c in missing:
  if first<=c<=last:
   assert struct.unpack_from('>H',a,20+2*(c-first))[0]==65535
   struct.pack_into('>H',a,20+2*(c-first),newmap[c])
  else:scan[c]=newmap[c]
 z=bytearray(m2[:20]);z+=struct.pack('>H',len(scan));z+=b''.join(struct.pack('>HH',c,g) for c,g in sorted(scan.items()));z+=b'\0'*(align(len(z))-len(z));struct.pack_into('>I',z,4,len(z))
 co=48+len(tglp);mo=co+len(cwdh);m2o=mo+len(a)
 struct.pack_into('>I',a,16,m2o+8)
 prefix=bytearray(f[:48]);struct.pack_into('>III',prefix,32,56,co+8,mo+8)
 # FINF first pointer stored at +16 from block header (absolute32).
 result=prefix+tglp+cwdh+a+z;struct.pack_into('>I',result,8,len(result))
 _,map2,m2s,info2=parse_font(result);assert all(map2[c]==g for c,g in cmap.items()) and all(c in map2 for c in required) and m2s[:len(metrics)]==metrics
 print('HOME font added',len(missing),''.join(chr(c) for c in missing),'sheets',sheets,'->',newsheets)
 return bytes(result)

def tpl_mask(q):
 assert q[:4]==bytes.fromhex('0020af30') and struct.unpack_from('>I',q,4)[0]==1
 table=struct.unpack_from('>I',q,8)[0];hdr,pal=struct.unpack_from('>II',q,table);assert pal==0
 h,w,fmt,off=struct.unpack_from('>HHII',q,hdr);assert fmt==0 and w%8==h%8==0 and off+w*h//2==len(q)
 im=Image.new('L',(w,h));pix=im.load();i=off
 for y in range(0,h,8):
  for x in range(0,w,8):
   for yy in range(y,y+8):
    for xx in range(x,x+8,2):v=q[i];i+=1;pix[xx,yy]=(v>>4)*17;pix[xx+1,yy]=(v&15)*17
 return im,off

def render_label(q,text):
 src,off=tpl_mask(q);w,h=src.size;bb=src.point(lambda v:255 if v>32 else 0).getbbox();assert bb
 from native_work import image
 proof={'source_sha256':sha(q),'text':text,'source_bbox':list(bb),'native_size':[w,h],'offset':off}
 def make():
  font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',100);z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+4,z[3]-z[1]+4));ImageDraw.Draw(mask).text((2-z[0],2-z[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox());assert mask.getbbox()
  x,y,x2,y2=bb;scale=min((w-4)/mask.width,(y2-y)/mask.height);nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale));im=Image.new('L',(w,h));xx=0 if x<2 else max(0,min(w-nw,(x+x2-nw)//2));im.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(xx,y+(y2-y-nh)//2))
  return im,{}
 im,_=image('render_label',proof,make);out=bytearray()
 for yy in range(0,h,8):
  for x in range(0,w,8):
   for a in range(yy,yy+8):
    for b in range(x,x+8,2):out.append(((im.getpixel((b,a))+8)//17)<<4|((im.getpixel((b+1,a))+8)//17))
 assert len(out)==len(q)-off
 return q[:off]+out

# TMNT source menu/0 and menu/1 archives are identical English HBM copies.
from native import SOURCE,ROOT,member,ALL_TR
from pac_codec import u8,rebuild_u8
import re
EN_COLUMNS=(1,8)
def parse_csv(raw):
 assert raw[:2]==b'\xfe\xff'
 text=raw[2:].decode('utf-16-be')
 rows=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'))
 spans=[];rec=[];pos=0
 while pos<len(text):
  m=re.match(r'"(?:[^"]|"")*"',text[pos:]);assert m,(pos,text[pos:pos+40])
  rec.append((pos,pos+m.end()));pos+=m.end()
  while text[pos:pos+1]==' ':pos+=1
  if text[pos:pos+1]=='\t':pos+=1;continue
  assert text[pos:pos+2]=='\r\n' or pos==len(text)
  spans.append(rec);rec=[];pos+=2 if pos<len(text) else 0
 assert len(rows)==len(spans)==4 and all(len(row)==len(sp)==10 for row,sp in zip(rows,spans))
 return text,rows,spans
def home_rows(root=ROOT):
 return list(csv.DictReader((root/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
def label_rows(root=ROOT):
 return list(csv.DictReader((root/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline='')))
def patch_csv(raw,root=ROOT):
 text,rows,spans=parse_csv(raw);tr=home_rows(root)
 assert len(tr)==8
 changes=[]
 for r in tr:
  j,k=int(r['row']),int(r['col']);en=r['EN'];v=r['TR']
  assert k in EN_COLUMNS and rows[j][k]==en and sha(raw)==r['source_sha256']
  assert en.count('\r\n')==v.count('\r\n') and tuple(c for c in en if c in '①②')==tuple(c for c in v if c in '①②')
  a,b=spans[j][k];assert text[a:b]=='"'+en.replace('"','""')+'"'
  changes.append((a,b,'"'+v.replace('"','""')+'"'))
 assert len({(int(x['row']),int(x['col'])) for x in tr})==8
 for a,b,v in sorted(changes,reverse=True):text=text[:a]+v+text[b:]
 return b'\xfe\xff'+text.encode('utf-16be')
def patch_hbm(raw,root=ROOT):
 text=member(raw,'/HBM/home.csv');arc=member(raw,'/HBM/homeBtn.arc')
 labels=label_rows(root);assert len(labels)==18
 changes={}
 for x in labels:
  k=x['member'];q=member(arc,k);assert sha(q)==x['source_sha256']
  if x['EN']!=x['TR']:changes[k]=render_label(q,x['TR'])
 assert len(changes)==14
 font=next(k for k in u8(arc) if k.endswith('.brfnt'))
 required={ord(c) for x in home_rows(root) for c in x['TR'] if c not in '\r\n'}|set(map(ord,ALL_TR))
 changes[font]=expand_font(member(arc,font),required)
 a=rebuild_u8(arc,changes);return rebuild_u8(raw,{'/HBM/home.csv':patch_csv(text,root),'/HBM/homeBtn.arc':a})
def build_home(root=ROOT,source=SOURCE):
 a=(source/'files/menu/0/HBM.arc').read_bytes();b=(source/'files/menu/1/HBM.arc').read_bytes()
 assert sha(a)==sha(b)=='49c00e4ccdc5d7a1f256fcef64fb34e55d3b3b93e835fa4502093f88d0d95cae'
 out=patch_hbm(a,root);return {f'menu/{i}/HBM.arc':out for i in (0,1)}
