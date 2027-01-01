"""Native SMNP01 HOME and WiiStrap overlay; only original source-proven text regions."""
import csv,io,struct,hashlib,math,re
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SMNP01/ui-audit/files'
HOME='EU/HomeButton2/homeBtn_ENG.arc'
STRAP='EU/EngEU/Layout/wiiStrap/wiiStrap.arc'
CSV_PATHS=('HomeButton2/home.csv','HomeButton2/home_nosave.csv')
HASHES={'EU/HomeButton2/homeBtn_ENG.arc':'9e792bc11935e79cb94a7d036e00225ac911e33f8c213409d2d2b02e624df6c2','HomeButton2/home.csv':'670d37a7857c66f677580793bf561a6c42e1fe52c7577847a24d49e648d9a664','HomeButton2/home_nosave.csv':'c1add6f75385a4464b272dda1314cc5e3ba8fa7c2a2ecb6f83eac975bd270bf5','EU/EngEU/Layout/wiiStrap/wiiStrap.arc':'412bfbb348555db37e38fd703c0becfe4d4a673bd16c21be58c6f37cb4d770a2'}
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
 from native_system import home_glyph
 for code in missing:
  gid=len(newmetrics);newmap[code]=gid
  canvas,(left,width,advance)=home_glyph(f,code,gid,info)
  assert 0<width<=cw and advance>0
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
 from native_system import label
 return label(q,text)

def sha(b):return hashlib.sha256(b).hexdigest()
def specs(name):
    with (ROOT/'ceviri'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def source(path):
    b=(SOURCE/path).read_bytes();assert sha(b)==HASHES[path]
    return b

def patch_csv(path,raw):
    assert raw[:2]==b'\xfe\xff'
    text=raw[2:].decode('utf-16be')
    old=list(csv.reader(io.StringIO(text,newline=''),delimiter='\t'))
    spec=[r for r in specs('home_prompts.csv') if r['path']==path]
    assert len(old)==len(spec)==4
    fields=[];record=[];pos=0
    while pos<len(text):
        m=re.match(r'"(?:[^"]|"")*"',text[pos:]);assert m,(pos,text[pos:pos+30])
        record.append((pos,pos+m.end()));pos+=m.end()
        while text[pos:pos+1]==' ':pos+=1
        if text[pos:pos+1]=='\t':pos+=1;continue
        assert text[pos:pos+2]=='\r\n' or pos==len(text)
        fields.append(record);record=[];pos+=2 if pos<len(text) else 0
    assert len(fields)==len(old) and all(len(a)==len(b)==10 for a,b in zip(fields,old))
    changes=[]
    for r in spec:
        i=int(r['row']);en,tr=r['EN'],r['TR'];assert old[i][1]==en and sha(raw)==r['source_sha256']
        assert en.count('\r\n')==tr.count('\r\n') and tuple(c for c in en if c in '①②')==tuple(c for c in tr if c in '①②')
        a,b=fields[i][1];assert text[a:b]=='"'+en.replace('"','""')+'"'
        changes.append((a,b,'"'+tr.replace('"','""')+'"'))
    for a,b,tr in reversed(changes):text=text[:a]+tr+text[b:]
    return b'\xfe\xff'+text.encode('utf-16be')

def home_patch(raw):
    entries=u8_entries(raw);by={k.rsplit('/',1)[-1]:v for k,v in entries.items()};b=bytearray(raw)
    changes=0
    for r in specs('home_labels.csv'):
        _,off,size=by[r['member']];q=raw[off:off+size];assert sha(q)==r['source_sha256']
        if r['EN']!=r['TR']:
            new=render_label(q,r['TR']);assert new!=q and len(new)==size;b[off:off+size]=new;changes+=1
    assert changes==14
    required={ord(c) for x in specs('home_prompts.csv') for c in x['TR'] if c not in '\r\n'}|set(map(ord,'ÇĞİÖŞÜçğıöşü'))
    key=next(k for k in entries if k.endswith('.brfnt'));idx,off,n=entries[key]
    font=raw[off:off+n];assert sha(font)=='fe2e0d0e83b588f01a682dea0fa880934642712ec78823c98f49d07037ece6cb'
    new=expand_font(font,required)
    # Append the replacement font; source container and unchanged members
    # remain byte exact, including every original layout and illustration.
    pos=align(len(b),32);b+=bytes(pos-len(b))+new;b+=bytes(align(len(b),32)-len(b))
    struct.pack_into('>II',b,idx+4,pos,len(new))
    return bytes(b)

def c565(v):return ((v>>11)*255//31,((v>>5)&63)*255//63,(v&31)*255//31)
def c5(v):return (((v>>10)&31)*255//31,((v>>5)&31)*255//31,(v&31)*255//31)
def enc5(r,g,b):return 0x8000|(round(r*31/255)<<10)|(round(g*31/255)<<5)|round(b*31/255)
def enc565(r,g,b):return (round(r*31/255)<<11)|(round(g*63/255)<<5)|round(b*31/255)
def palette(a,b):
    c,d=c565(a),c565(b)
    if a>b:return (c,d,tuple((2*x+y)//3 for x,y in zip(c,d)),tuple((x+2*y)//3 for x,y in zip(c,d)))
    return c,d,tuple((x+y)//2 for x,y in zip(c,d)),None

def render_safety(tr,w,h,style):
    lines=tr.splitlines();color=(0,165,222) if style=='cyan' else (92,92,92)
    face='C:/Windows/Fonts/arialbd.ttf' if style=='cyan' else 'C:/Windows/Fonts/arial.ttf'
    for size in range(24 if style=='cyan' else 22,13,-1):
        ft=ImageFont.truetype(face,size);bounds=[ft.getbbox(t) for t in lines];lh=size+3
        if max(z[2]-z[0] for z in bounds)<=w-8 and lh*len(lines)<=h-4:break
    else:raise ValueError('Safety overflow')
    img=Image.new('RGB',(w,h),'white');d=ImageDraw.Draw(img);y=(h-lh*len(lines))//2
    for t,bb in zip(lines,bounds):
        d.text((4-bb[0],y-bb[1]),t,font=ft,fill=color);y+=lh
    assert img.convert('L').point(lambda x:255 if x<250 else 0).getbbox() is not None
    return img

def pos16(start,w,x,y):return start+((y//4)*(w//4)+x//4)*32+2*((y%4)*4+x%4)
def cmpr_pos(start,w,x,y):
    return start+((y//8)*((w+7)//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8

def strap_member(raw,r):
    assert sha(raw)==r['source_sha256'] and raw[:4]==bytes.fromhex('0020af30')
    hp=struct.unpack_from('>I',raw,12)[0];h,w,fmt,start=struct.unpack_from('>HHII',raw,hp)
    x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']));assert 0<=x0<x1<=w and 0<=y0<y1<=h
    from native_system import strap
    img=strap(raw,r);b=bytearray(raw)
    if fmt==5:
        assert r['style']=='cyan' and w%4==h%4==0
        for y in range(y0,y1):
            for x in range(x0,x1):
                p=pos16(start,w,x,y);v=struct.unpack_from('>H',raw,p)[0]
                c=c5(v);assert v&0x8000 and c[0]<=c[1]<=c[2],(x,y,v)
                struct.pack_into('>H',b,p,enc5(*img.getpixel((x-x0,y-y0))))
    elif fmt==14:
        assert r['style']=='gray' and not any(q%4 for q in (x0,y0,x1,y1))
        for y in range(y0,y1,4):
            for x in range(x0,x1,4):
                p=cmpr_pos(start,w,x,y);a,z,idx=struct.unpack_from('>HHI',raw,p)
                old=palette(a,z)
                for i in range(16):
                    c=old[(idx>>(30-2*i))&3]
                    assert c is not None and max(c)-min(c)<=9,(x,y,c)
                colors=[img.getpixel((x-x0+dx,y-y0+dy)) for dy in range(4) for dx in range(4)]
                if all(c==(255,255,255) for c in colors):
                    # Preserve original white block encoding where possible.
                    if all(old[(idx>>(30-2*i))&3]==(255,255,255) for i in range(16)):continue
                    struct.pack_into('>HHI',b,p,65535,65535,0);continue
                hi=65535;lo=enc565(*min(colors,key=sum))
                if hi==lo:lo=65534
                pp=palette(hi,lo);indices=0
                for i,c in enumerate(colors):
                    k=min(range(4),key=lambda j:sum((x-y)**2 for x,y in zip(c,pp[j])))
                    indices|=k<<(30-2*i)
                struct.pack_into('>HHI',b,p,hi,lo,indices)
    else:raise ValueError(fmt)
    assert bytes(b)!=raw and len(b)==len(raw)
    return bytes(b)

def strap_patch(raw):
    b=bytearray(raw);entries=u8_entries(raw);by={k.rsplit('/',1)[-1]:v for k,v in entries.items()}
    spec=specs('strap.csv');assert len(spec)==3
    for r in spec:
        _,off,n=by[r['member']];b[off:off+n]=strap_member(raw[off:off+n],r)
    return bytes(b)

def build(dest):
    outputs={}
    for path in CSV_PATHS:outputs[path]=patch_csv(path,source(path))
    outputs[HOME]=home_patch(source(HOME))
    outputs[STRAP]=strap_patch(source(STRAP))
    for path,data in outputs.items():
        p=dest/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    print('HOME 8 EN prompts + 14 native I4 labels, safety 3 native regions')
