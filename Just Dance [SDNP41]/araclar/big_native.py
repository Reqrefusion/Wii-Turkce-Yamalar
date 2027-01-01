"""Just Dance native BIG/CLIP/TextPackages, English only. No media edits."""
import csv,hashlib,struct,re
from collections import defaultdict
from big_font import font,packfont,CHARS,rectsize

def u32(b,p):return struct.unpack_from('<I',b,p)[0]
def put(b,p,n):struct.pack_into('<I',b,p,n)
def sha(b):return hashlib.sha256(b).hexdigest()
CTRL=re.compile(r'<[^>]+>|\[[^]]+\]|[\n\r\t]')

def big(b):
 assert b[:4]==b'BIG\0' and u32(b,8)==24
 offsets=[u32(b,0x70+8*i) for i in range(24)]+[len(b)];assert all(a<b for a,b in zip(offsets,offsets[1:]))
 items=[]
 for i,(a,z) in enumerate(zip(offsets,offsets[1:])):
  meta=40112+124*i;name=b[meta+20:meta+84].split(b'\0',1)[0].decode('ascii');q=b[a:z];assert q[:4]==b[meta:meta+4];items.append((name,q))
 assert items[2][0]=='FlashPackages.bin' and items[3][0]=='TextPackages.bin'
 return offsets[0],items

def text_rows(q):
 assert u32(q,0)+8==len(q) and u32(q,4)==9 and u32(q,8)==215
 p=12;out=[]
 for i in range(215):
  fields=[]
  for j in range(10):
   n=struct.unpack_from('<H',q,p)[0];assert n>=2 and n%2==0 and p+2+n<=len(q);v=q[p+2:p+2+n];p+=2+n;assert v[-2:]==b'\0\0';fields.append(v)
  out.append(fields)
 assert q[p:]==b'\0'*4
 return out

def patch_text(q,root):
 with (root/'ceviri/ana_metin.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 source=text_rows(q);assert len(rows)==len(source)==215;out=bytearray(q[:12]);changes=0
 for i,(r,fields) in enumerate(zip(rows,source)):
  en=fields[1].decode('utf-16le');txt=en.rstrip('\0');assert int(r['index'])==i and r['ID']==fields[0].decode('utf-16le').rstrip('\0') and r['EN']==txt and r['english_sha256']==sha(fields[1]) and int(r['nulls'])==len(en)-len(txt)
  tr=r['TR'];assert CTRL.findall(txt)==CTRL.findall(tr) and tr and '\0' not in tr
  replacement=(tr+'\0'*int(r['nulls'])).encode('utf-16le');changes+=replacement!=fields[1]
  vals=fields[:1]+[replacement]+fields[2:]
  for v in vals:out+=struct.pack('<H',len(v))+v
 out+=b'\0'*4;put(out,0,len(out)-8);return bytes(out),changes

def flash(q):
 assert u32(q,0)+4==len(q) and u32(q,4)==1 and u32(q,8)==69;count=69;base=12+72*count;out=[];pos=0
 for i in range(count):
  rec=q[12+i*72:12+(i+1)*72];name=rec[:32].split(b'\0',1)[0].decode('ascii');size,offset=struct.unpack_from('<II',rec,64);assert offset==pos;v=q[base+offset:base+offset+size];assert len(v)==size and v[:4]==b'CLIP';pos+=size;out.append((name,rec,v))
 assert base+pos==len(q);return base,out

def gfx_clip(v):
 # Only three audited uncompressed CLIP v3 font and text-only display members are edited.
 assert v[:4]==b'CLIP' and u32(v,4)==3
 n=u32(v,8);a=len(v)-n;assert a>=24 and v[a:a+3]==b'GFX';g=v[a:];assert u32(g,4)==len(g)
 raw=g[8:];p=rectsize(raw,0)+4;h=raw[:p];tt=[]
 while p<len(raw):
  start=p;tag=struct.unpack_from('<H',raw,p)[0];p+=2;k=tag>>6;l=tag&63;wide=l==63
  if wide:l=u32(raw,p);p+=4
  q=raw[p:p+l];assert len(q)==l;p+=l;tt.append((k,q,raw[start:p],wide))
  if k==0:break
 assert p==len(raw) and tt[-1][0]==0;return h,tt

def format_tag(k,q,wide):
 wide=wide or len(q)>=63
 return struct.pack('<H',(k<<6)|(63 if wide else len(q)))+(struct.pack('<I',len(q)) if wide else b'')+q

def rebuild_clip(v,h,frames):
 raw=h+b''.join(frames);a=len(v)-u32(v,8);g=v[a:a+4]+struct.pack('<I',len(raw)+8)+raw;head=bytearray(v[:a]);put(head,8,len(g));return bytes(head)+g

def initial(q):
 p=2+rectsize(q,2);a,b=q[p:p+2];p+=2
 if a&1:p+=2
 if b&128:p=q.index(0,p)+1
 if a&1:p+=2
 if a&4:p+=4
 if a&2:p+=2
 if b&32:p+=9
 p=q.index(0,p)+1;assert a&128 and q.index(0,p)==len(q)-1
 return p,q[p:-1].decode('utf8')

def label_rows(root):
 groups=defaultdict(dict)
 for filename in ('gfx_metin.csv','gfx_menu.csv'):
  with (root/'ceviri'/filename).open(encoding='utf-8-sig',newline='') as f:
   for r in csv.DictReader(f):
    key=int(r['character']);assert key not in groups[r['clip']];assert r['EN']!=r['TR'] and re.findall('<[^>]+>',r['EN'])==re.findall('<[^>]+>',r['TR']);groups[r['clip']][key]=r
 return groups

def menu_fit(q,t,donor):
 face=re.search('face="([^"]+)"',t)[1]
 family={'$TitleFont':b'Milford\0','$NormalFont':b'LiteraDMed\0','$SmallFont':b'SCORE\0'}[face]
 g=donor[family][1];size=int(re.search('size="([^"]+)"',t)[1]);text=re.sub('<[^>]+>','',t)
 assert set(map(ord,text))<=set(g)
 bs=''.join(f'{b:08b}' for b in q[2:]);n=int(bs[:5],2)
 def signed(v):return int(v,2)-(1<<n) if v[0]=='1' else int(v,2)
 xmin,xmax,ymin,ymax=[signed(bs[5+n*i:5+n*(i+1)]) for i in range(4)]
 assert sum(int.from_bytes(g[ord(c)][1],'little',signed=True) for c in text)*size/1024<=xmax-xmin
def patch_flash(q,root):
 base,clips=flash(q);assert clips[0][0]=='fonts_enext_fr' and clips[1][0]=='gfxfontlib'
 donor={}
 for k,z,frame,wide in gfx_clip(clips[1][2])[1]:
  if k==75:
   h,name,m,g,ker=font(z);donor[name]=(m,g,ker)
 assert len(donor)==3
 hdr,tt=gfx_clip(clips[0][2]);frames=[];added=0
 assert all(k not in (11,33) for k,z,f,w in tt)
 for k,z,frame,wide in tt:
  if k!=75:frames.append(frame);continue
  h,name,m,g,ker=font(z);M,G,Ker=donor[name];assert m==M and all(G[c]==v for c,v in g.items()) and not ker and not Ker and list(g)==sorted(g)
  missing=set(map(ord,CHARS))-g.keys();assert len(missing)==6
  from vector_assets import glyphs
  allg=dict(g);allg.update(glyphs(z,donor));allg=dict(sorted(allg.items()));new=packfont(h,m,allg,ker);frames.append(format_tag(k,new,wide));added+=len(missing)
 front=rebuild_clip(clips[0][2],hdr,frames);assert added==18
 groups=label_rows(root);seen=set();data=[];table=bytearray(q[:base]);pos=0;labels=0
 for i,(name,rec,v) in enumerate(clips):
  if i==0:v=front
  elif name in groups:
   rows=groups[name];hdr,tt=gfx_clip(v);frames=[];done=set();seen.add(name)
   for k,z,frame,wide in tt:
    c=int.from_bytes(z[:2],'little') if k==37 else -1
    if c not in rows:frames.append(frame);continue
    r=rows[c];assert sha(v)==r['clip_sha256'] and sha(z)==r['tag_sha256'] and c not in done;off,t=initial(z);assert t==r['EN'];done.add(c);labels+=1
    if name not in ('lava','score','pause'):
     menu_fit(z,r['TR'],donor)
    from vector_assets import label
    frames.append(format_tag(k,label(name,c,z,r),wide))
   assert done==set(rows);v=rebuild_clip(v,hdr,frames)
  struct.pack_into('<II',table,12+72*i+64,len(v),pos);pos+=len(v);data.append(v)
 assert seen==set(groups);out=table+b''.join(data);put(out,0,len(out)-4);return bytes(out),added,labels

def build(root,source):
 old=(source/'files/WD_bin_wii.bf').read_bytes();base,items=big(old);header=bytearray(old[:base]);patch={}
 f,glyphs,labels=patch_flash(items[2][1],root);patch[2]=f;t,count=patch_text(items[3][1],root);patch[3]=t
 pos=base;out=[]
 for i,(name,q) in enumerate(items):
  payload=patch.get(i,q);put(header,0x70+8*i,pos);put(header,40112+124*i,u32(payload,0));pos+=len(payload);out.append(payload)
 result=bytes(header)+b''.join(out);assert len(result)==pos
 print('BIG native',count,'English text changes',glyphs,'new glyphs',labels,'hardcoded labels',len(result),'bytes')
 return result
