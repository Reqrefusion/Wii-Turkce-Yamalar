"""Independent native overlay, executable mapping, POD CRC, font and text roundtrip audit."""
from pod_codec import *
from metal_home import validate_home,PREFIXES
import home_source_dogrula
from font_native import validate,FONTS
import re,csv,xml.etree.ElementTree as ET
ROOT=G/'yama/riivolution'
def csvrows(name):
 with (G/'ceviri'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def overlay(old,parts):
 out=bytearray(old);prev=0
 for off,data,res in sorted(parts):
  assert off%4==0 and off>=prev
  end=off+len(data)
  if end>len(out):
   assert res;out.extend(bytes(end-len(out)))
  out[off:end]=data;prev=end
 return bytes(out)
def check_strap(name,old,new):
 import hashlib
 rs=[r for r in csvrows('strap.csv') if r['asset']==name];assert len(rs)==2
 assert old[:544]==new[:544] and len(old)==len(new)
 w,h=struct.unpack_from('<II',old,8);assert w==h and w in (512,1024) and len(old)==544+w*h
 assert struct.unpack_from('<II',old,0)==(4,19)
 restored=bytearray(new);changed=0
 for r in rs:
  assert hashlib.sha256(old).hexdigest()==r['sha256'] and r['EN'] and r['TR'] and (w,h)==(int(r['width']),int(r['height']))
  x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
  count=0
  for tile in range((w//8)*(h//4)):
   xx=tile%(w//8)*8;yy=tile//(w//8)*4
   if xx+8<=x0 or xx>=x1 or yy+4<=y0 or yy>=y1:continue
   for n in range(32):
    x=xx+n%8;y=yy+n//8
    if x0<=x<x1 and y0<=y<y1:
     p=544+32*tile+n;count+=new[p]!=old[p];restored[p]=old[p]
  assert count>1000
  changed+=count
 assert bytes(restored)==old
 return changed
def verify():
 root=ET.parse(ROOT/'RMLEH4.xml').getroot();assert root.get('root')=='/riivolution';id=root.find('id');assert id.get('game')+id.get('developer')=='RMLEH4'
 pg=root.find('patch');memory_patches=pg.findall('memory');parts={};whole={};size=0
 home_nodes={}
 for f in pg.findall('file'):
  if f.get('disc').startswith(tuple('/'+x for x in PREFIXES)):
   assert f.get('disc') not in home_nodes;home_nodes[f.get('disc')]=f.get('external');continue
  p=ROOT/f.get('external');assert p.is_file(); data=p.read_bytes();size+=len(data);name=f.get('disc');assert name in ['/emu.dol','/ms6.dol','/interview_EN.txt','/unlockable.tbl','/GCBART.POD','/GCBARTB.POD'];
  if f.get('offset') is None:assert name not in whole;whole[name]=data
  else:
   off=int(f.get('offset'),0);assert int(f.get('length'),0)==len(data);parts.setdefault(name,[]).append((off,data,f.get('resize')=='true'))
 main=MAIN.read_bytes();assert main==(ART/'emu.dol').read_bytes();sources={'main.dol':main,'ms6.dol':(SRC/'ms6.dol').read_bytes()};proof={k:bytearray(v) for k,v in sources.items()};memmap={};count=0
 for r in csvrows('menu.csv'):
  src=sources[r['file']];o=int(r['offset'],0);z=int(r['max_bytes']);a=r['EN'].encode('utf8')+b'\0';t=r['TR'].encode('cp1254');assert src[o:o+z+1]==a and len(t)<=z and len(a)==z+1;v=t+bytes(z+1-len(t));assert re.findall(r'%[a-z]|\n|WII:',r['EN'])==re.findall(r'%[a-z]|\n|WII:',r['TR']);proof[r['file']][o:o+len(v)]=v;count+=1
  if r['file']=='main.dol':
   addr=memory(src,o,len(v));assert addr not in memmap;memmap[addr]=(a,v)
 assert len(memory_patches)==len(memmap)
 for m in memory_patches:
  addr=int(m.get('offset'),0);a=bytes.fromhex(m.get('original'));v=bytes.fromhex(m.get('value'));assert memmap.pop(addr)==(a,v)
 assert not memmap
 for fn,disc in [('main.dol','/emu.dol'),('ms6.dol','/ms6.dol')]:assert overlay(sources[fn],parts[disc])==bytes(proof[fn])
 old=(SRC/'interview_EN.txt').read_bytes();new=whole['/interview_EN.txt'];a=re.split(rb'((?:\r\n){2,})',old);b=re.split(rb'((?:\r\n){2,})',new);assert len(a)==len(b);rr=iter(csvrows('interview.csv'));ninter=0
 for j,(x,y) in enumerate(zip(a,b)):
  if j%2 or not x.strip():assert x==y;continue
  r=next(rr);assert r['key']==str(j//2) and x.decode('ascii')==r['EN'] and y.decode('cp1254')==r['TR'];assert x.count(b'\r\n')==y.count(b'\r\n');ninter+=1
 assert next(rr,None) is None
 old=(SRC/'unlockable.tbl').read_bytes().split(b'\r\n');new=whole['/unlockable.tbl'].split(b'\r\n');assert len(old)==len(new);rr=iter(csvrows('galeri.csv'));ng=0
 for i,(x,y) in enumerate(zip(old,new)):
  if i==0 or not x:assert x==y;continue
  a=x.split(b'\t');b=y.split(b'\t');r=next(rr);assert int(r['index'])==i-1 and a[1].decode('ascii')==r['EN'] and b[1].decode('cp1254')==r['TR'] and a[:1]+a[2:]==b[:1]+b[2:];ng+=1
 assert next(rr,None) is None
 allfont={};members=0;modified=0;glyphs=0;added=0;strap_count=0;strap_pixels=0;strap_names={r["asset"] for r in csvrows("strap.csv")};assert len(strap_names)==3
 for filename in ('GCBART.POD','GCBARTB.POD'):
  old=(ART/filename).read_bytes();new=overlay(old,parts['/'+filename]);ar,ao,ab,ae=pod(old);br,bo,bb,be=pod(new);assert len(ar)==len(br) and old[ae:]==new[be:] and old[ab:ae]==new[bb:be];assert old[0x120:len(old)]==new[0x120:len(old)]
  a={x[0]:x for x in ar};b={x[0]:x for x in br};assert list(a)==list(b);members+=len(a)
  for name,oldrow,newrow in zip(a,ar,br):
   _,k,z,o,t,c,p=oldrow;_,nk,nz,no,nt,nc,np=newrow;assert (k,t)==(nk,nt);assert crc(old[o:o+z])==c and crc(new[no:no+nz])==nc
   if old[o:o+z]==new[no:no+nz]:assert (z,o,c)==(nz,no,nc);continue
   assert no>=len(old)
   if name in strap_names:
    assert filename=='GCBART.POD';strap_count+=1;strap_pixels+=check_strap(name,old[o:o+z],new[no:no+nz]);continue
   assert name.startswith(('ART\\FPSFONT_','DATA\\FPSFONT_'));modified+=1
  for key in FONTS:
   fn='DATA\\FPSFONT_'+key+'.FNT';tn='ART\\FPSFONT_'+key+'.TEX'
   def asset(d,row):return d[row[3]:row[3]+row[2]]
   if filename=='GCBART.POD':
    nf=asset(new,b[fn]);nt=asset(new,b[tn]);chg,n=validate(asset(old,a[fn]),asset(old,a[tn]),nf,nt);added+=chg;glyphs+=n;allfont[fn]=nf
   else:assert asset(new,b[fn])==allfont[fn]
 assert modified==15 and glyphs==60 and added==42 and strap_count==3
 print("STRAP HATA 0:",strap_count,"TEX / 6 rectangles,",strap_pixels,"native changed indices; palette and all exterior bytes exact")
 home_source_dogrula.verify()
 validate_home(ROOT,home_nodes)
 print(f'HATA 0; DOL {count} UI rows, {len(memory_patches)} guarded RAM; interview {ninter}; gallery {ng}; POD {members} members/{modified} modified; {glyphs} glyphs ({added} added/rebound); {sum(len(v) for v in parts.values())+len(whole)} parts {size} bytes')
if __name__=='__main__':verify()
