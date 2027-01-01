"""HOME overlay: preserve all original locales, add genuine Turkish RFNT glyphs."""
import csv,io,pathlib,struct,hashlib,math
from PIL import Image,ImageDraw,ImageFont
def sha(x):return hashlib.sha256(x).hexdigest()
def align(x,n=4):return (x+n-1)//n*n
def home_rows(root):
 return list(csv.DictReader((root/'ceviri/home.csv').open(encoding='utf-8-sig',newline='')))
def fields(raw):
 assert raw[:2]==b'\xfe\xff';text=raw[2:].decode('utf-16-be')
 rows=[];row=[];pos=0
 import re
 while pos<len(text):
  if text[pos:].strip('\r\n')=='':break
  m=re.match(r'"(?:[^"]|"")*"',text[pos:]);assert m,(pos,text[pos:pos+40])
  end=pos+m.end();row.append((pos,end,m.group()[1:-1].replace('""','"')));pos=end
  while text[pos:pos+1]==' ':pos+=1
  if text[pos:pos+1]=='\t':pos+=1;continue
  assert text[pos:pos+2]=='\r\n' or pos==len(text),(pos,repr(text[pos:pos+8]))
  rows.append(row);row=[];pos+=2 if pos<len(text) else 0
 assert len(rows)==4 and all(len(row)==10 for row in rows)
 return text,rows
def patch_csv(raw,root):
 text,old=fields(raw);rows=home_rows(root);assert len(rows)==len(old)==4
 edits=[]
 for x in rows:
  j=int(x['row']);en=x['EN'];tr=x['TR'];a,b,ss=old[j][1]
  assert ss==en and sha(raw)==x['source_sha256']
  assert en.count('\r\n')==tr.count('\r\n') and tuple(c for c in en if c in '①②')==tuple(c for c in tr if c in '①②')
  edits.append((a,b,'"'+tr.replace('"','""')+'"'))
 for a,b,t in reversed(edits):text=text[:a]+t+text[b:]
 out=b'\xfe\xff'+text.encode('utf-16-be');_,new=fields(out)
 assert all([v[2] for v in x[:1]+x[2:]]==[v[2] for v in y[:1]+y[2:]] for x,y in zip(old,new))
 return out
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
 from font_varliklari import home
 for code in missing:
  char=chr(code);gid=len(newmetrics);newmap[code]=gid
  canvas,rec=home(f,code);assert rec['gid']==gid and canvas.size==(cw,ch)
  left,width,advance=rec['metrics']
  sh,cell=divmod(gid,rows*cols);x0=1+(cell%rows)*(cw+1);y0=1+(cell//rows)*(ch+1)
  for y in range(ch):
   for x in range(cw):
    xx=x0+x;yy=y0+y;off=sh*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2
    v=canvas.getpixel((x,y))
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

def render_label(q,text):
 from font_varliklari import label
 src,off=tpl_mask(q);w,h=src.size;mask,rec=label(q,text);x,y,X,Y=rec['box']
 assert mask.size==(X-x,Y-y) and rec['geometry']==[w,h]
 im=src.copy();im.paste(mask.point(lambda v:v*17),(x,y));out=bytearray()
 for yy in range(0,h,8):
  for x in range(0,w,8):
   for a in range(yy,yy+8):
    for b in range(x,x+8,2):out.append(((im.getpixel((b,a))+8)//17)<<4|((im.getpixel((b+1,a))+8)//17))
 assert len(out)==len(q)-off
 return q[:off]+out


P='hbm/en/hbm.arc'
IN='/hbm/homeBtn.arc'
CSV='/hbm/home.csv'
def member(raw,name):
 _,p,n=u8_entries(raw)[name];return raw[p:p+n]
def append_members(raw,mods):
 result=bytearray(raw);entries=u8_entries(raw)
 for path,new in mods.items():
  idx,old,n=entries[path]
  pos=align(len(result),32);result+=bytes(pos-len(result))+new;result+=bytes(align(len(result),32)-len(result))
  struct.pack_into('>II',result,idx+4,pos,len(new))
 return bytes(result)
def build_home(root,src):
 raw=(src/P).read_bytes();inner=member(raw,IN);csvdata=member(raw,CSV)
 labels=list(csv.DictReader((root/'ceviri/home_labels.csv').open(encoding='utf8',newline='')));entries=u8_entries(inner);b=bytearray(inner);count=0
 for row in labels:
  assert row['archive']==IN
  _,o,n=entries[row['member']];t=inner[o:o+n];assert sha(t)==row['source_sha256']
  if row['EN']!=row['TR']:
   z=render_label(t,row['TR']);assert len(z)==n;b[o:o+n]=z;count+=1
 assert count==14 and len(labels)==18
 z=patch_font_arc(bytes(b),root)
 return {P:append_members(raw,{CSV:patch_csv(csvdata,root),IN:z})}
