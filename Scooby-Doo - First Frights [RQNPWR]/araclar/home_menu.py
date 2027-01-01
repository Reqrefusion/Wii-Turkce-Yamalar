"""HOME overlay: preserve all original locales, add genuine Turkish RFNT glyphs."""
import csv,io,pathlib,struct,hashlib,math
from PIL import Image,ImageDraw,ImageFont
def sha(x):return hashlib.sha256(x).hexdigest()
def align(x,n=4):return (x+n-1)//n*n
def home_rows(root):
 return list(csv.DictReader((root/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
def patch_csv(raw,root,index):
 assert raw[:2]==b'\xfe\xff'
 text=raw[2:].decode('utf-16-be')
 old=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'))
 rows=[x for x in home_rows(root) if int(x['member'])==index]
 assert len(rows)==len(old)==4
 import re
 fields=[];record=[];pos=0
 while pos<len(text):
  m=re.match(r'"(?:[^"]|"")*"',text[pos:]);assert m,(pos,text[pos:pos+40]);record.append((pos,pos+m.end()));pos+=m.end()
  while text[pos:pos+1]==' ':pos+=1
  if text[pos:pos+1]=='\t':pos+=1;continue
  assert text[pos:pos+2]=='\r\n' or pos==len(text)
  fields.append(record);record=[];pos+=2 if pos<len(text) else 0
 assert len(fields)==len(old) and all(len(a)==len(b) for a,b in zip(fields,old))
 changes=[]
 for x in rows:
  j=int(x['row']);en=x['EN'];tr=x['TR']
  assert old[j][1]==en and sha(raw)==x['source_sha256']
  assert en.count('\r\n')==tr.count('\r\n') and tuple(c for c in en if c in '①②')==tuple(c for c in tr if c in '①②')
  before='"'+en.replace('"','""')+'"';after='"'+tr.replace('"','""')+'"'
  a,b=fields[j][1];assert text[a:b]==before;changes.append((a,b,after))
 for a,b,after in reversed(changes):text=text[:a]+after+text[b:]
 new=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'))
 for x in rows:
  j=int(x['row']);assert new[j][:1]+new[j][2:]==old[j][:1]+old[j][2:] and new[j][1]==x['TR']
 return b'\xfe\xff'+text.encode('utf-16-be')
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
 from glif_varliklari import home_inputs
 glyph_masks=home_inputs(f,missing)
 for code in missing:
  gid=len(newmetrics);target_gid,metric,mask=glyph_masks[code];assert gid==target_gid
  newmap[code]=gid
  left,width,advance=metric;assert 0<width<=cw and len(mask)==cw*ch
  sh,cell=divmod(gid,rows*cols);x0=1+(cell%rows)*(cw+1);y0=1+(cell//rows)*(ch+1)
  for y in range(ch):
   for x in range(cw):
    xx=x0+x;yy=y0+y;off=sh*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
    v=mask[y*cw+x]
    if xx%2:pixels[off]=(pixels[off]&0xf0)|v
    else:pixels[off]=(pixels[off]&15)|(v<<4)
  newmetrics.append(metric)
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
def u8_entries(raw):
 tab,head,data=struct.unpack_from('>III',raw,4);n=struct.unpack_from('>I',raw,tab+8)[0];s=tab+12*n
 dirs=[(n,'')];result={}
 for j in range(1,n):
  while j>=dirs[-1][0]:dirs.pop()
  t,o,l=struct.unpack_from('>III',raw,tab+j*12);name=raw[s+(t&0xffffff):].split(b'\0',1)[0].decode('ascii')
  path=dirs[-1][1]+'/'+name
  if t>>24:dirs.append((l,path))
  else:result[path]=(tab+j*12,o,l)
 return result
def patch_font_arc(raw,root):
 rows=home_rows(root);required={ord(c) for x in rows for c in x['TR'] if c not in '\r\n'}|set(map(ord,'ÇĞİÖŞÜçğıöşü'))
 entries=u8_entries(raw);name=next(k for k in entries if k.endswith('.brfnt'));idx,off,n=entries[name]
 old=raw[off:off+n];new=expand_font(old,required)
 if new==old:return raw
 result=bytearray(raw);pos=align(len(result),32);result+=b'\0'*(pos-len(result))+new;result+=b'\0'*(align(len(result),32)-len(result))
 struct.pack_into('>II',result,idx+4,pos,len(new));return bytes(result)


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

def render_label(q,text,use_assets=True):
 if use_assets:
  from grafik_varliklari import home_label
  return home_label(q,text)
 src,off=tpl_mask(q);w,h=src.size;bb=src.point(lambda v:255 if v>32 else 0).getbbox();assert bb
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',100);z=font.getbbox(text);mask=Image.new('L',(z[2]-z[0]+4,z[3]-z[1]+4));ImageDraw.Draw(mask).text((2-z[0],2-z[1]),text,font=font,fill=255);mask=mask.crop(mask.getbbox());assert mask.getbbox()
 x,y,x2,y2=bb;scale=min((w-4)/mask.width,(y2-y)/mask.height);nw,nh=max(1,round(mask.width*scale)),max(1,round(mask.height*scale));im=Image.new('L',(w,h));xx=0 if x<2 else max(0,min(w-nw,(x+x2-nw)//2));im.paste(mask.resize((nw,nh),Image.Resampling.LANCZOS),(xx,y+(y2-y-nh)//2));out=bytearray()
 for yy in range(0,h,8):
  for x in range(0,w,8):
   for a in range(yy,yy+8):
    for b in range(x,x+8,2):out.append(((im.getpixel((b,a))+8)//17)<<4|((im.getpixel((b+1,a))+8)//17))
 assert len(out)==len(q)-off
 return q[:off]+out


HOME_CHUNK=502
def home_members(raw):
 # Exactly three source-proven members in the English native HomeMenuBin group.
 import yama_uret as y
 a=y.native_resources(raw)
 return {n.decode():parts[1][1] for (t,n),parts in a if t==b'HomeMenuBin'}

def build_home_members(root,raw):
 source=home_members(raw);assert set(source)=={'homebtn_eng','config','home','homebtnicon','homebuttonse','home_nosave','speakerse'}
 result={n:patch_csv(source[n],root,j) for j,n in enumerate(['home','home_nosave'])}
 labels=list(csv.DictReader((root/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline='')));assert len(labels)==18
 orig=source['homebtn_eng'];b=bytearray(orig);entries=u8_entries(orig);changes=0
 for row in labels:
  assert row['archive']=='homebtn_eng'
  i,o,n=entries[row['member']];q=orig[o:o+n];assert sha(q)==row['source_sha256']
  if row['EN']!=row['TR']:
   new=render_label(q,row['TR']);assert len(new)==n;b[o:o+n]=new;changes+=1
 assert changes==14
 result['homebtn_eng']=patch_font_arc(bytes(b),root)
 return result

def patch_home(root,raw):
 # Home resource payloads are separately length-prefixed chunks. The game memory group
 # is exactly the sum of all seven payloads independently aligned to 32 bytes.
 source=home_members(raw);targets=build_home_members(root,raw);out=bytearray(raw)
 assert raw[24+72:88+72].split(b'\0',1)[0]==b'game'
 old_group=struct.unpack_from('<I',raw,88+72)[0]
 assert old_group==sum(align(len(v),32) for v in source.values())
 p=0;edits=[];name=None
 while p<len(raw):
  n,tag=struct.unpack_from('<II',raw,p);e=p+8+n;b=raw[p+8:e]
  if tag==0x40071:
   t,name=b[10:].split(b'\0')[:2];assert t==b'HomeMenuBin';name=name.decode()
  elif tag==0x201085:
   assert name in source and b==source[name]
   if name in targets:
    q=targets[name];edits.append((p,e,struct.pack('<II',len(q),tag)+q))
  elif tag==0x40072:name=None
  p=e
 assert p==len(raw) and len(edits)==3
 for p,e,b in reversed(edits):out[p:e]=b
 new_group=sum(align(len(targets.get(k,v)),32) for k,v in source.items())
 struct.pack_into('<I',out,88+72,new_group)
 assert home_members(bytes(out))=={**source,**targets}
 return bytes(out)
