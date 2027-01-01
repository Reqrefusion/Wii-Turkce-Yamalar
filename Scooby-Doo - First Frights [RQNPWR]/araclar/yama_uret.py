from pathlib import Path
import struct as S,re,collections,json

u32=lambda b,o:S.unpack_from('<I',b,o)[0]
be=lambda b,o:S.unpack_from('>I',b,o)[0]
def tables(b):
 for m in re.finditer(b'StringTable\x00',b):
  a=m.start(); n=b.index(0,a+12); name=b[a+12:n].decode('ascii','replace'); size=u32(b,n+1); o=n+9; end=o+size
  if b[n+5:n+9]!=b'\x0f\x10\x04\x00' or end>len(b):continue
  cnt=be(b,o+8); p1,p2,p3=S.unpack_from('<III',b,o+12)
  if not (p1+cnt*4==p2 and p2+cnt*4==p3 and p3+cnt*4<end-o):continue
  def strs(off,wide):
   pos=o+off
   if wide:
    q=pos
    while q+2<=end and b[q:q+2]!=b'\0\0':q+=2
    assert q<end
    return b[pos:q].decode('utf-16-be')
   q=b.index(0,pos,end);return b[pos:q].decode('ascii')
  ents=[]
  for i in range(cnt):
   x=be(b,o+p1+i*4);k=be(b,o+p3+i*4)
   ents.append((strs(k,False),strs(x,True)))
  yield name,ents,(a,n,size,o,end)

def pack_table(raw, translations):
 n=be(raw,8);p1,p2,p3=S.unpack_from('<III',raw,12)
 xs=[be(raw,p1+i*4) for i in range(n)];ks=[be(raw,p3+i*4) for i in range(n)]
 def str16(pos):
  e=pos
  while e+2<=len(raw) and raw[e:e+2]!=b'\0\0':e+=2
  assert e+2<=len(raw), 'Missing string terminator in source table'
  return raw[pos:e].decode('utf-16-be'),e+2
 us=sorted(set(xs)); end=min(ks); out=bytearray(raw[:us[0]]); newmap={}
 for pos,to in zip(us,us[1:]+[end]):
  t,e=str16(pos);v=translations[t]
  newmap[pos]=len(out);out.extend(v.encode('utf-16-be')+b'\0\0')
  out.extend(b'\0'*((-len(out))%4))
 delta=len(out)-end; assert delta%4==0
 out.extend(raw[end:])
 for i,(x,k) in enumerate(zip(xs,ks)):
  S.pack_into('>I',out,p1+i*4,newmap[x]);S.pack_into('>I',out,p3+i*4,k+delta)
 return bytes(out)


def patch_text(b,translations):
 edits=[];delta=0
 for name,ents,(a,n,sz,o,end) in tables(b):
  if not name.endswith('_en_GB'):continue
  raw=b[o:end];tt={t:translations[t] for k,t in ents}
  if all(k==v for k,v in tt.items()):continue
  out=pack_table(raw,tt);edits.append((n+1,end,S.pack('<I',len(out))+b[n+5:o]+out));delta+=len(out)-sz
 if not edits:return b
 out=bytearray(b)
 for a,end,x in reversed(edits):out[a:end]=x
 g=next(i for i in range(8) if b[24+i*72:88+i*72].split(b'\0',1)[0]==b'default')
 off=88+g*72;S.pack_into('<I',out,off,u32(b,off)+delta)
 assert len(out)==len(b)+delta
 actual=[(n,e) for n,e,_ in tables(out)]
 expected=[(n,[(k,translations[t]) for k,t in e] if n.endswith('_en_GB') else e) for n,e,_ in tables(b)]
 assert actual==expected
 return bytes(out)

import struct as S,re,collections,hashlib
from pathlib import Path

u16=lambda b,o:S.unpack_from('>H',b,o)[0]
u32=lambda b,o:S.unpack_from('<I',b,o)[0]
be=lambda b,o:S.unpack_from('>I',b,o)[0]
def font_parts(b,typ):
 sp={'ui':'UI','subtitle':'Subtitle'}[typ]
 f=re.search(b'TSEFontDescriptor\x00font_'+typ.encode()+b'\x00',b);s=re.search(b'RenderSprite\x00Font_'+sp.encode()+b'\x00',b)
 if not f:return None
 assert s
 fo=f.end()+8;fs=u32(b,f.end());so=s.end()+8;ss=u32(b,s.end())
 t=re.search(b'RenderTextureSet\x00',b);n=b.index(0,t.end());to=n+9;ts=u32(b,n+1)
 ct=u16(b,to+4);meta=u32(b,to+8);names=b[to+24:to+meta].split(b'\0');assert len(names)>=ct
 q=to+meta+names.index(('Font_'+sp+'0').encode())*92
 assert S.unpack_from('>2H',b,q+52)==(256,256) and u16(b,q+64)==9
 po=to+ts;assert u32(b,po+4)==0x201034;g=po+8+u32(b,po);assert u32(b,g+4)==0x201035
 atlas=g+8+be(b,q+72);palette=po+8+be(b,q+76)
 assert atlas+65536<=g+8+u32(b,g) and palette+512<=po+8+u32(b,po)
 return fo,fs,so,ss,atlas,palette
def pixpos(x,y):return (y//4*32+x//8)*32+y%4*8+x%8
def rotcw(a):return [list(row) for row in zip(*a[::-1])]
def glyph(b,fo,so,atlas,char):
 cp=ord(char);cnt=u16(b,fo+8);mo=u32(b,fo+28)
 slot=next(i for i in range(cnt) if u16(b,fo+32+8*i)==cp);fr=u16(b,fo+mo+slot*4)
 frame=so+u32(b,so+16+fr*4);d=b[frame:frame+60];x,y,X,Y=map(lambda v:round(v*256),S.unpack_from('>4f',d,20));w,h=S.unpack_from('>2H',d,36)
 a=[[b[atlas+pixpos(xx,yy)] for xx in range(x,X)] for yy in range(y,Y)]
 flag=be(d,40)
 if flag==4:
  a=rotcw(a)
 assert (len(a[0]),len(a))==(w,h),(char,w,h,len(a[0]),len(a),flag)
 assert flag in (0,4)
 return slot,fr,frame,(x,y,X,Y),flag,a, S.unpack_from('>2h',d,44)
def show(a):return '\n'.join(''.join(' ' if v==0 else '.' if v<12 else '#' for v in row) for row in a)
def font_patch(b,typ,debug=False,use_assets=True):
 fo,fs,so,ss,atlas,palette=font_parts(b,typ);orig=b;old=orig[fo:fo+fs];ct=u16(old,8);mo=u32(old,28);arr=[old[32+i*8:40+i*8] for i in range(ct)];maps=[old[mo+i*4:mo+i*4+4] for i in range(ct)]
 assert len(old)==mo+ct*4
 donors={'ui':'ÂåÏðÕý','subtitle':'ÂåÎðÝý'}[typ]
 bases='GgIiSs'; targets='ĞğİıŞş'
 out=bytearray(b);added=[]
 for target,base,donor in zip(targets,bases,donors):
  si,_,_,_,_,body,(sx,sy)=glyph(orig,fo,so,atlas,base)
  di,fr,frame,box,flag,dold,(dx,dy)=glyph(orig,fo,so,atlas,donor)
  assert not flag
  w,h=len(dold[0]),len(dold);bw,bh=len(body[0]),len(body)
  canvas=[[0]*w for _ in range(h)]
  def place(a,x,y):
   assert x>=0 and y>=0 and y+len(a)<=h and x+len(a[0])<=w,(target,w,h,x,y,len(a[0]),len(a))
   for j,row in enumerate(a):
    for i,v in enumerate(row):
     if v:canvas[y+j][x+i]=max(canvas[y+j][x+i],v)
  top=0
  if target in 'Ğğ':
   top=min(3,h-bh)
   assert top>=2
   aw=min(7,bw-1);accent=[[0]*aw for _ in range(top+1)]
   # Breve sampled in the native palette: curved two-pixel stroke and its original shadow index.
   for j in range(top+1):
    for i in range(aw):
     dist=abs(i-(aw-1)/2)/((aw-1)/2)
     y0=round((1-dist**1.6)*(top-1))
     if j==y0:accent[j][i]=16
     elif abs(j-y0)==1:accent[j][i]=8
   place(accent,(w-aw)//2,0)
  elif target=='İ':
   _,_,_,_,_,small,_=glyph(orig,fo,so,atlas,'i');top=min(4,h-bh);assert top>=2
   dot=[row[:] for row in small[:top]]
   if len(dot[0])>w:dot=[row[:w] for row in dot]
   place(dot,(w-len(dot[0]))//2,0)
  elif target=='ı':
   # Dot/shaft separation on the native lowercase i, ignoring the connected shadow.
   scores=[sum(v>=12 for v in row) for row in body]
   low=min(range(2,max(3,bh//2)),key=lambda i:(scores[i],abs(i-bh//3)))
   body=[[0]*bw if j<=low else row[:] for j,row in enumerate(body)]
   assert sum(v>=12 for row in body for v in row)>0
  elif target in 'Şş':
   ced='Ç' if target=='Ş' else 'ç';_,_,_,_,_,cc,_=glyph(orig,fo,so,atlas,ced)
   avail=h-bh;assert avail>=3
   mark=cc[-min(avail+1,6 if typ=='ui' else 5):]
   place(mark,(w-len(mark[0]))//2 if w>=len(mark[0]) else 0,bh-1)
  if bw>w:
   # The only oversized cedilla source is clipped to its centered, nonempty accent.
   raise AssertionError((typ,target,bw,w))
  place(body,(w-bw)//2,top)
  # Position original base glyph with native frame baseline; accent extends above or below.
  S.pack_into('>2h',out,frame+44,sx-(w-bw)//2,sy+top)
  x,y,X,Y=box
  for j,row in enumerate(canvas):
   for i,v in enumerate(row):out[atlas+pixpos(x+i,y+j)]=v
  assert canvas!=dold and canvas!=body
  cp=ord(target);record=S.pack('>H',cp)+arr[si][2:6]+b'\xff\xff';mapping=S.pack('>H',fr)+maps[di][2:]
  low=cp&255
  if u16(arr[low],0)==0 and not any(maps[low]):
   arr[low]=record;maps[low]=mapping
  else:added.append((cp,record,mapping))
  if debug:print(typ,target,'base',base,'donor',donor,'frame',fr,'size',w,h,'top',top,'baseline',sy+top,'low',low,'image\n'+show(canvas))
 # Additional entries sorted by scalar value, with native source extended entries intact.
 ext=[(u16(arr[i],0),arr[i],maps[i]) for i in range(256,ct)]+added
 ext.sort(key=lambda x:x[0]);arr=arr[:256]+[x[1] for x in ext];maps=maps[:256]+[x[2] for x in ext];delta=(len(arr)-ct)*8
 header=bytearray(old[:32]);S.pack_into('>H',header,8,len(arr))
 for off in (20,24,28):
  v=u32(header,off)
  if v:S.pack_into('<I',header,off,v+delta)
 desc=bytes(header)+b''.join(arr)+old[32+8*ct:mo]+b''.join(maps)
 assert len(desc)==fs+12*(len(arr)-ct)
 # Descriptor resides in default memory group and alignment preserved.
 g=next(i for i in range(8) if orig[24+i*72:88+i*72].split(b'\0',1)[0]==b'default')
 off=88+g*72;S.pack_into('<I',out,off,u32(orig,off)+len(desc)-fs)
 S.pack_into('<I',out,fo-8,len(desc));out[fo:fo+fs]=desc
 # Verify native map and distinct glyph output for all Turkish letters.
 fo2,fs2,so2,ss2,a2,_=font_parts(out,typ)
 for c in 'ÇĞİÖŞÜçğıöşü':
  _,_,_,_,_,image,_=glyph(out,fo2,so2,a2,c);assert any(any(row) for row in image)
  if c in targets:
   assert image!=glyph(orig,fo,so,atlas,bases[targets.index(c)])[5]
 # Every source-used byte glyph that wasn't a donor retains identical original bitmap and width.
 for i in range(ct):
  cp=u16(old,32+8*i)
  if not cp or chr(cp) in donors:continue
  c=chr(cp)
  try:before=glyph(orig,fo,so,atlas,c);after=glyph(out,fo2,so2,a2,c)
  except (AssertionError,IndexError):continue # button sprites may occupy secondary page; unaffected by pixel edits
  assert before[5]==after[5],(typ,c)
 if use_assets:
  from glif_varliklari import apply_ci8
  out=apply_ci8(orig,bytes(out),typ)
 return bytes(out)

import argparse,csv,io,zlib,xml.etree.ElementTree as ET,os
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RQNPWR/kaynak/files/packfile/packfile.dat'
CONTROL=re.compile(r'&[A-Za-z]+;|%[a-zA-Z]|[\r\n\v{}\[\]<>*¢£\u00a0]')
def read_csv():
 trans={}
 for f in [ROOT/'ceviri/metin.csv']:
  with f.open(encoding='utf-8-sig',newline='') as fh:
   for x in csv.DictReader(fh):
    e,t=x['EN'],x['TR'];assert e and t and e not in trans,(f,e)
    assert x['id']==hashlib.sha256(e.encode()).hexdigest()[:20]
    assert CONTROL.findall(e)==CONTROL.findall(t),(e,t)
    trans[e]=t
 assert len(trans)==1860,len(trans)
 return trans
def header(fp):
 h=fp.read(8);assert h[:4]==b'PAK\0';n=be(h,4);assert n==1384
 h+=fp.read(12*n);return h,[S.unpack_from('>III',h,8+12*i) for i in range(n)]
def unpack(fp,k,o,l):
 fp.seek(o);raw=fp.read(l);assert len(raw)==l
 if raw[:4]==b'!ZLS':
  obj=zlib.decompressobj();data=obj.decompress(raw[8:])+obj.flush();assert obj.eof and not obj.unused_data and len(data)==u32(raw,4)
  return raw,data,True
 return raw,raw,False
def pack_chunk(data,compressed):
 if not compressed:return data
 return b'!ZLS'+S.pack('<I',len(data))+zlib.compress(data,9)
def build(source,out):
 from glif_varliklari import load as load_glyph_assets,psig
 glyph_assets=load_glyph_assets();source_digest=file_hash(source);assert source_digest==glyph_assets["source_pack_sha256"]
 trans=read_csv();out.mkdir(parents=True,exist_ok=True)
 folder=out/'RQNPWR/files/packfile';folder.mkdir(parents=True,exist_ok=True)
 xml=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(xml,'id',game='RQNP',developer='WR')
 opts=ET.SubElement(xml,'options');sec=ET.SubElement(opts,'section',name='Scooby-Doo! First Frights');opt=ET.SubElement(sec,'option',name='Türkçe',id='turkce',default='1');ch=ET.SubElement(opt,'choice',name='Etkin');ET.SubElement(ch,'patch',id='turkce')
 xp=ET.SubElement(xml,'patch',id='turkce')
 disc='/packfile/packfile.dat';idx_name='RQNPWR/files/packfile/packfile.index'
 with source.open('rb') as fp:
  old,entries=header(fp);idx=bytearray(old);size=source.stat().st_size
  tail=bytearray();changed=[];seen=set();nt=0;ne=0;font_counts=collections.Counter()
  for i,(k,o,l) in enumerate(entries):
   raw,b,compressed=unpack(fp,k,o,l)
   text_tables=[(name,ents) for name,ents,_ in tables(b) if name.endswith('_en_GB')]
   if text_tables:
    nt+=len(text_tables);ne+=sum(len(ents) for _,ents in text_tables)
    seen.update(t for _,ents in text_tables for _,t in ents)
   c=patch_text(b,trans) if text_tables else b
   # 21 numaralı kulüp paketinin UI fontu değişirse yükleme duruyor.
   for typ in (() if i==21 else ('ui','subtitle')):
    if re.search(b'TSEFontDescriptor\x00font_'+typ.encode()+b'\x00',c):
     group=next(m for m in glyph_assets["groups"] if m["source_font_signature"]==psig(c,typ))
     assert any((z["chunk"],z["source_key"],z["source_offset"],z["source_length"])==(i,k,o,l) for z in group["identities"])
     c=font_patch(c,typ);font_counts[typ]+=1
   if i==502:
    from home_menu import patch_home
    assert c==b;c=patch_home(ROOT,b)
   if i in (215,331,625,1095,1332):
    from painted_menu import apply_graphics
    assert c==b;c=apply_graphics(ROOT,i,b)
   if i==21:
    from clubhouse_graphics import apply_clubhouse
    c=apply_clubhouse(ROOT,c)
   if c==b:continue
   new=pack_chunk(c,compressed)
   if len(new)<=l:
    off=o;name=f'packfile.{i:04d}.bin';(folder/name).write_bytes(new)
    ET.SubElement(xp,'file',disc=disc,external=f'RQNPWR/files/packfile/{name}',offset=hex(off),length=hex(len(new)),resize='false')
   else:
    tail.extend(b'\0'* (-(size+len(tail))%64));off=size+len(tail);tail.extend(new)
   S.pack_into('>III',idx,8+i*12,k,off,len(new));changed.append((i,k,o,l,off,len(new)))
  assert seen==set(trans) and (nt,ne)==(78,10940)
  assert font_counts=={'ui':31,'subtitle':24}
  (folder/'packfile.index').write_bytes(idx)
  xp.insert(0,ET.Element('file',disc=disc,external=idx_name,offset='0x0',length=hex(len(idx)),resize='false'))
  if tail:
   name='packfile.tail';assert len(tail)<95*1024*1024
   (folder/name).write_bytes(tail)
   ET.SubElement(xp,'file',disc=disc,external=f'RQNPWR/files/packfile/{name}',offset=hex(size),length=hex(len(tail)),resize='true')
  ET.indent(xml);ET.ElementTree(xml).write(out/'RQNPWR.xml',encoding='utf-8',xml_declaration=True)
  manifest={'source_sha256':source_digest,'source_size':size,'entries':len(entries),'changed':changed,'tables':nt,'occurrences':ne,'unique':len(trans),'fonts':dict(font_counts),'tail_bytes':len(tail)}
  print(json.dumps(manifest,ensure_ascii=False)[:2000]);print('changed',len(changed),'tail',len(tail),'total patches',sum(x.stat().st_size for x in folder.iterdir()))
 return manifest
def file_hash(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  while a:=f.read(8*1024*1024):h.update(a)
 return h.hexdigest()

def native_resources(b):
 # Every native resource pack consists of length/tag chunks. Asset header and data
 # are distinct; compare the payload of every untouched resource byte-for-byte.
 off=0;name=None;res=[];parts=[]
 while off<len(b):
  assert off+8<=len(b)
  size,tag=S.unpack_from('<II',b,off);end=off+8+size;assert end<=len(b),(off,size,tag)
  payload=b[off+8:end]
  if tag==0x40070: assert off==0
  elif tag==0x40071:
   assert name is None and len(payload)>=10
   typ,nm=payload[10:].split(b'\0')[:2];name=(typ,nm);parts=[(tag,payload)]
  elif tag==0x40072:
   assert name is not None and not size
   res.append((name,parts));name=None;parts=[]
  else:
   assert name is not None;parts.append((tag,payload))
  off=end
 assert name is None and off==len(b)
 return res
def validate_resource_scope(b,c):
 if b==c:return
 old=native_resources(b);new=native_resources(c);assert [x[0] for x in old]==[x[0] for x in new]
 target_fonts={typ for typ in ('ui','subtitle') if re.search(b'TSEFontDescriptor\x00font_'+typ.encode()+b'\x00',b)}
 for ((ty,nm),a),(_,d) in zip(old,new):
  if a==d:continue
  assert [x[0] for x in a]==[x[0] for x in d] and a[0]==d[0]
  if ty==b'StringTable':
   assert nm.endswith(b'_en_GB') and len(a)==3 and a[-1]==d[-1]
  elif ty==b'TSEFontDescriptor':
   assert nm in [b'font_'+t.encode() for t in target_fonts] and a[-1]==d[-1]
  elif ty==b'RenderSprite':
   assert nm in [b'Font_'+{'ui':b'UI','subtitle':b'Subtitle'}[t] for t in target_fonts] and a[-1]==d[-1]
  elif ty==b'RenderTextureSet':
   assert target_fonts and len(a)==len(d)
   # Only the existing native CI8 font atlas texels may change, no palettes or other textures.
   allowed=set()
   for t in target_fonts:
    fo,fs,so,ss,atlas,palette=font_parts(b,t)
    for donor in {'ui':'ÂåÏðÕý','subtitle':'ÂåÎðÝý'}[t]:
     _,_,_,(x,y,X,Y),flag,_,_=glyph(b,fo,so,atlas,donor);assert not flag
     allowed.update(atlas+pixpos(xx,yy) for yy in range(y,Y) for xx in range(x,X))
   # Data chunk payloads can be compared using original absolute offsets, lengths unchanged.
   for (tag,payload),(_,q) in zip(a,d):
    assert len(payload)==len(q)
    if payload!=q:
     assert tag==0x201035
     pos=b.find(payload);assert pos>=0
     diffs={pos+i for i,(x,y) in enumerate(zip(payload,q)) if x!=y}
     assert diffs and diffs<=allowed,(len(diffs),len(allowed))
  else:raise AssertionError((ty,nm,'unrelated resource changed'))

def validate(source,out):
 trans=read_csv();xml=ET.parse(out/'RQNPWR.xml');patches=xml.findall('.//patch/file');assert patches
 ranges=[]
 for q in patches:
  assert q.attrib['disc']=='/packfile/packfile.dat';f=out/q.attrib['external'];a=int(q.attrib['offset'],0);l=int(q.attrib['length'],0);assert f.stat().st_size==l
  ranges.append((a,a+l,f,q.attrib['resize']))
 ranges.sort();assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
 assert ranges[0][0]==0
 newh=ranges[0][2].read_bytes()
 with source.open('rb') as fp:
  oldh,entities=header(fp);assert len(newh)==len(oldh) and newh[:8]==oldh[:8]
  sz=source.stat().st_size
  for a,e,p,r in ranges:assert (r=='true' and a==sz) or (r=='false' and e<=sz)
  def read_new(pos,length):
   # Every changed chunk is wholly covered by exactly one external range.
   matches=[r for r in ranges[1:] if r[0]<=pos and pos+length<=r[1]]
   assert len(matches)<=1
   if matches:
    a,e,f,_=matches[0]
    with f.open('rb') as h:h.seek(pos-a);return h.read(length),True
   fp.seek(pos);return fp.read(length),False
  count=0;nts=0;nes=0;fonts=collections.Counter();observed=set()
  for i,(k,o,l) in enumerate(entities):
   oldraw,b,compressed=unpack(fp,k,o,l);nk,no,nl=S.unpack_from('>III',newh,8+12*i);assert nk==k
   nraw,changed=read_new(no,nl)
   assert len(nraw)==nl
   if no!=o or nl!=l:assert changed,(i,no,nl)
   if not changed: assert nraw==oldraw
   c=zlib.decompress(nraw[8:]) if compressed else nraw
   if compressed:assert nraw[:4]==b'!ZLS' and len(c)==u32(nraw,4)
   exp=[(n,[(k,trans[t]) for k,t in es] if n.endswith('_en_GB') else es) for n,es,_ in tables(b)]
   act=[(n,es) for n,es,_ in tables(c)];assert exp==act,(i,'text')
   if i==502:
    from home_dogrula import verify_home_chunk
    assert changed;verify_home_chunk(ROOT,b,c)
   elif i in (215,331,625,1095,1332):
    from painted_dogrula import verify_graphics
    assert changed;verify_graphics(ROOT,i,b,c)
   elif i==21:
    from clubhouse_dogrula import verify_clubhouse
    assert changed and verify_clubhouse(ROOT,b,c)==b
   elif changed:validate_resource_scope(b,c)
   for n,es,_ in tables(b):
    if n.endswith('_en_GB'):nts+=1;nes+=len(es);observed.update(t for _,t in es)
   expected_change=i in (21,215,331,502,625,1095,1332) or any(n.endswith('_en_GB') and any(t!=trans[t] for _,t in es) for n,es,_ in tables(b))
   for typ in (() if i==21 else ('ui','subtitle')):
    if not re.search(b'TSEFontDescriptor\x00font_'+typ.encode()+b'\x00',b):continue
    expected_change=True;fonts[typ]+=1
    fo,fs,so,ss,a,_=font_parts(c,typ);oldfo,oldfs,oldso,oldss,olda,_=font_parts(b,typ)
    for tr in 'ÇĞİÖŞÜçğıöşü':
     slot,fr,frame,box,flag,pixels,metrics=glyph(c,fo,so,a,tr)
     assert any(any(row) for row in pixels),(i,typ,tr)
     assert u16(c,fo+32+slot*8)==ord(tr)
     if tr in 'ĞğİıŞş':
      base='GgIiSs'['ĞğİıŞş'.index(tr)];assert pixels!=glyph(b,oldfo,oldso,olda,base)[5]
    # Verify all used source glyphs mapped and unmodified. Font atlas page0 fonts only; controls on page1 remain untouched.
    for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789ÇÖÜçöü':
     assert glyph(b,oldfo,oldso,olda,ch)[5]==glyph(c,fo,so,a,ch)[5],(i,typ,ch)
   assert changed==expected_change,(i,changed,expected_change)
   count+=int(changed)
  assert (nts,nes,len(observed))==(78,10940,1860) and fonts=={'ui':31,'subtitle':24}
  print('HATA 0:',len(entities),'native chunks;',count,'changed;',nts,'EN tables;',nes,'EN occurrences;',len(observed),'unique;',dict(fonts),'fonts; XML ranges',len(ranges))
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','validate']);parser.add_argument('--source',type=Path,default=SOURCE);parser.add_argument('--output',type=Path,default=ROOT/'yama/riivolution');a=parser.parse_args()
 if a.action=='build':build(a.source,a.output)
 validate(a.source,a.output)

