"""Independent static verification of compact RNPE69 patch, without importing builder."""
from pathlib import Path
import argparse,csv,hashlib,struct,re,xml.etree.ElementTree as ET
B=Path(__file__).resolve().parents[1]
DEFAULT=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RNPE69\kaynak\DATA\files\NFS')
if not DEFAULT.is_dir():DEFAULT=DEFAULT.parent.parent.parent/"files/NFS"
ARCH=('00MOVIES.BIN','01CARS.BIN','02SOUND.BIN','03SOUND.BIN','04TRACKS.BIN')
GLOBAL=0xa2f278d3;FE=0x474798c2;IG=0x76d553;BUN=0x4c937012;LZ=0x4c939b36;BOOT=0x4c815791;CACHE=0x84d0d95d
TARGETS={GLOBAL,FE,IG,BUN,LZ,BOOT}
TOK=re.compile(r'\^|\{[^{}]*\}|%[0-9.+#\-]*[A-Za-z%]|%[123](?!\d)|\u2028|\r\n|\r|\n')
def le(b,o,n=4):return int.from_bytes(b[o:o+n],'little')
def be(b,o,n=4):return int.from_bytes(b[o:o+n],'big')
def hash_(name):
 h=-1
 for c in name.upper().encode('ascii'): h=(h*33+c)&0xffffffff
 return h
def parse(b):
 out=[];o=0
 while o<len(b):
  t=le(b,o);n=le(b,o+4);assert o+8+n<=len(b)
  out.append((t,b[o+8:o+8+n]));o+=8+n
 assert o==len(b)
 return out
def stringlist(q):
 n=le(q,0);t=le(q,4);s=le(q,8)
 assert t==28 and s==t+n*8
 label=q[12:t].split(bytes(1))[0].decode('ascii')
 out=[]
 for i in range(n):
  j=t+8*i;h=le(q,j);o=s+le(q,j+4)
  assert s<=o<len(q)
  end=q.index(0,o);out.append((h,q[o:end]))
 return label,out
def valhist(q):
 n=le(q,0);return [le(q,4+2*i,2) for i in range(n)]
def unpack_str(s,h):
 out=[];i=0
 while i<len(s):
  a=s[i];i+=1
  if a<128:out.append(chr(a));continue
  v=h[a]
  if 0<v<128:
   assert i<len(s) and s[i]>=128
   v=h[v*128+s[i]-128];i+=1
  elif v==0:v=a
  out.append(chr(v))
 return ''.join(out)
def decode_display(raw):
 return ''.join(bytes([v]).decode('cp1252',errors='replace') if v not in (129,141,143,144,157) else chr(v) for v in raw)
def jdlz(b):
 assert b[:8]==b'JDLZ\x02\x10\0\0' and le(b,12)==len(b)
 n=le(b,8);out=bytearray();p=18;mask=1;mask2=1;flags=b[16];flags2=b[17]
 while len(out)<n:
  reference=flags&mask
  if reference:
   a=b[p];c=b[p+1];p+=2
   if flags2&mask2:length=(a//16)*256+c+3;distance=a%16+1
   else:length=a%32+3;distance=(a//32)*256+c+17
   assert 0<distance<=len(out) and len(out)+length<=n
   for _ in range(length):out+=out[-distance:-distance+1] if distance>1 else out[-1:]
  else:out.append(b[p]);p+=1
  mask*=2
  if mask==256 and len(out)<n:flags=b[p];p+=1;mask=1
  if reference:
   mask2*=2
   if mask2==256 and len(out)<n:flags2=b[p];p+=1;mask2=1
 assert len(out)==n
 return bytes(out)
def font_records(q):
 assert q[:4]==b'FNTG'
 s=be(q,20);e=be(q,24);n=be(q,10,2);assert s==128 and e==s+n*16
 r=[q[o:o+16] for o in range(s,e,16)]
 keys=[be(v,0,2) for v in r]
 assert keys==sorted(set(keys))
 return dict(zip(keys,r))
def pix(b,w,x,y):
 o=(y//8*(w//8)+x//8)*32+(y%8)*4+(x%8)//2
 return (b[o]>>(4 if x%2==0 else 0))&15
def verify_fonts(orig,new,kind):
 if kind=='global':
  defs={'menu':(0x4c500+0x11780,256,256,1),'fx':(0x4c500+0x1bb80,512,256,2),'title':(0x4c500+0x1780,512,256,1)}
 else:defs={'body':(0x780+0x1a00,256,256,1)}
 a=parse(orig);b=parse(new);assert [t for t,_ in a]==[t for t,_ in b]
 count=0
 fontdata={}
 for (t,q),(_,v) in zip(a,b):
  if t==0x30201 and q.startswith(b'font_nfs_'):
   name=q[9:q.index(0)].decode()
   if name not in defs:assert q==v;continue
   assert q[:512]==v[:512]
   x=font_records(q[512:]);y=font_records(v[512:])
   assert all(y[k]==r for k,r in x.items())
   assert set(y)-set(x)==set(map(ord,'ĞğİıŞş'))-set(x)
   assert set(map(ord,'ÇçĞğİıÖöŞşÜü'))<=set(y)
   # Every non-font resource except the texture atlas has identical bytes.
   # Font's native texture footer and its other records are retained.
   oldf=q[512:];newf=v[512:];e=be(oldf,24);ne=be(newf,24);o=be(oldf,48);no=be(newf,48)
   assert newf[ne:ne+o-e]==oldf[e:o] and newf[no:]==oldf[o:]
   fontdata[name]=(x,y,v)
  elif t==0xb3300000:
   assert len(q)==len(v)
   if q!=v:assert (b'FONT_NFS_TITLE' if kind=='global' else b'FONT_NFS_BODY') in q
   # Exact texture byte verification occurs below in original file coordinates.
  else:assert q==v,hex(t)
 allowed=set()
 for name,(start,w,h,scale) in defs.items():
  assert name in fontdata
  oldg,newg,_=fontdata[name]
  src=orig[start:start+w*h//2];dst=new[start:start+w*h//2]
  assert len(src)==len(dst)==w*h//2
  from font_work import verify_saved
  oq=next(q for t,q in a if t==0x30201 and q.startswith(("font_nfs_"+name+"\0").encode()))
  nq=fontdata[name][2]
  assert verify_saved(struct.pack("<2I",0x30201,len(oq))+oq,struct.pack("<2I",0x30201,len(nq))+nq,src,dst,w,h,scale)==len(newg)-len(oldg)
  changed_regions=set()
  for k,r in newg.items():
   x,y=be(r,4,2),be(r,6,2);ww,hh=r[2],r[3]
   x0=x//scale;y0=y//scale;x1=(x+ww+scale-1)//scale;y1=(y+hh+scale-1)//scale
   assert x1<=w and y1<=h
   if k in oldg:
    for j in range(y0,y1):
     for i in range(x0,x1):assert pix(src,w,i,j)==pix(dst,w,i,j),(name,chr(k),'old glyph pixels')
   else:
    count+=1;changed_regions.update((i,j) for j in range(y0,y1) for i in range(x0,x1))
    assert any(pix(src,w,i,j)!=pix(dst,w,i,j) for j in range(y0,y1) for i in range(x0,x1))
  for j in range(h):
   for i in range(w):
    if (i,j) not in changed_regions: assert pix(src,w,i,j)==pix(dst,w,i,j)
  allowed.update(range(start,start+w*h//2))
 # Verify all non-atlas texture chunks (absolute coordinates still unchanged
 # before first font chunk) by replacing only declared atlas byte ranges.
 pos=0
 for t,q in a:
  if t==0xb3300000 and pos<min(0xa9a00, len(orig)) and (kind=='global' or pos==0):
   # All modified atlases are before the font region (no shift).
   for i in range(pos+8,pos+8+len(q)):
    if i not in allowed:assert orig[i]==new[i]
  pos+=8+len(q)
 return count,fontdata
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=DEFAULT);a=p.parse_args()
 src=a.source;root=B/'yama/riivolution';xml=ET.parse(root/'RNPE69.xml').getroot()
 assert xml.find('id').attrib=={'game':'RNPE','developer':'69'}
 for name,expected,size in [('00MOVIES.BIN','cebd6b386a375fc377b4b5a7c17c1b9168f52fbaf98abdcb8bb91cb4d129905d',717041664),('01CARS.BIN','b8726a1da437775ae024683cdaf566e07075cc640f024dfda7713ce6ebf2c4a5',545603584)]:
  h=hashlib.sha256()
  assert (src/name).stat().st_size==size
  with (src/name).open('rb') as f:
   for data in iter(lambda:f.read(8*1024*1024),b''):h.update(data)
  assert h.hexdigest()==expected,(name,'source archive hash mismatch')
 # Actual disc roots no /files/ wrapper.
 pp={}
 for el in xml.findall('.//file'):
  disc=el.get('disc');assert disc.startswith('/NFS/')
  f=disc[5:];off=int(el.get('offset'),0);ln=int(el.get('length'),0);resize=el.get('resize')=='true'
  external=root/el.get('external')
  assert external.resolve().is_relative_to(root.resolve());data=external.read_bytes()
  assert len(data)==ln and off%4==0
  size=(src/f).stat().st_size
  assert off==size if resize else off+ln<=size
  assert (f,off) not in pp;pp[f,off]=(data,resize)
 assert len(pp)==4
 raw=(src/'ZDIR.BIN').read_bytes();assert hashlib.sha256(raw).hexdigest()=='7984b6ef07830a8a54f16e9b222bb1b3cb10bc0f5ebf83284f172c3161a4d51c'
 old=list(struct.iter_unpack('<6I',raw));new=list(struct.iter_unpack('<6I',pp['ZDIR.BIN',0][0]))
 assert len(old)==len(new)==1636
 changed=set();oldidx={v[0]:v for v in old};newidx={v[0]:v for v in new}
 def get(r,patched=False):
  f=ARCH[r[1]];off=r[2]*2048;ln=r[4];sz=(src/f).stat().st_size
  if patched and off>=sz:
   block=pp[f,sz][0];assert off-sz+ln<=len(block)
   return block[off-sz:off-sz+ln]
  with (src/f).open('rb') as q:q.seek(off);out=q.read(ln)
  assert len(out)==ln;return out
 for x,y in zip(old,new):
  if x==y:continue
  assert x[0]==y[0] and x[1]==y[1] and x[5]==y[5]
  assert y[0] in TARGETS and y[2]>x[2] and y[3]-y[2]==x[3]-x[2]
  changed.add(y[0])
 assert changed==TARGETS
 for f in ARCH[:2]:
  eof=(src/f).stat().st_size;block=pp[f,eof][0];assert len(block)%2048==0
  intervals=sorted((r[2]*2048-eof,r[4]) for r in new if r[0] in TARGETS and ARCH[r[1]]==f)
  end=0
  for off,ln in intervals:
   assert off==end;end=(off+ln+2047)//2048*2048
   assert not any(block[off+ln:end])
  assert end==len(block)
 oldg=get(oldidx[GLOBAL]);newg=get(newidx[GLOBAL],True)
 assert len(oldg)==len(newg)
 cache=get(oldidx[CACHE]);assert cache[0x8030:0x8030+len(oldg)]==oldg
 assert pp['00MOVIES.BIN',oldidx[CACHE][2]*2048+0x8030]==(newg,False)
 hist0=next(q for t,q in parse(oldg) if t==0x39001);hist1=next(q for t,q in parse(newg) if t==0x39001);h0=valhist(hist0);h1=valhist(hist1)
 assert h1[:len(h0)]==h0 and set(h1[len(h0):])==set(map(ord,'ĞğİıŞş'))
 assert hist0[4+len(h1)*2:]==hist1[4+len(h1)*2:]
 rows={}
 for p in sorted((B/'ceviri').glob('*.csv')):
  name=p.stem.capitalize();rows.setdefault(name,[]).extend(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
 total=changed_text=0
 for key,label in [(GLOBAL,'GLOBAL'),(FE,'FRONTEND'),(IG,'INGAME')]:
  orig=get(oldidx[key]);dest=get(newidx[key],True)
  ac=parse(orig);bc=parse(dest);assert [t for t,_ in ac]==[t for t,_ in bc]
  others={};hh={}
  for lang,locale in [('FR','FRENCH'),('DE','GERMAN'),('ES','SPANISH'),('IT','ITALIAN')]:
   d=get(oldidx[hash_('LANGUAGES\\'+locale+'_'+label+'.BIN')])
   others[lang]={n:dict(v) for n,v in (stringlist(q) for t,q in parse(d) if t==0x39000)}
   gd=get(oldidx[hash_('LANGUAGES\\'+locale+'_GLOBAL.BIN')]);hh[lang]=valhist(next(q for t,q in parse(gd) if t==0x39001))
  for (t,q),(_,v) in zip(ac,bc):
   if t==0x39000:
    name,x=stringlist(q);nm,y=stringlist(v);assert name==nm
    rs=rows[name.capitalize()];assert len(rs)==len(x)==len(y)
    for r,(k,en),(kk,tr) in zip(rs,x,y):
     assert k==kk==int(r['anahtar'],16) and en.hex()==r['raw_hex'] and unpack_str(en,h0)==r['EN']
     assert all(unpack_str(others[l].get(name,{}).get(k,b''),hh[l])==r[l] for l in others)
     if r['scope']=='original' or r['TR']==r['EN']:assert tr==en
     else:
      assert r['TR'] and unpack_str(tr,h1)==r['TR']
      assert TOK.findall(r['EN'])==TOK.findall(r['TR'])
     total+=1;changed_text+=(en!=tr)
   elif t==0x39001:assert q==hist0 and v==hist1
   elif t==0x30201 and q.startswith(b'font_nfs_title\0'):pass
   else:assert q==v
 assert total==6863
 ob=get(oldidx[BUN]);nb=get(newidx[BUN],True)
 assert jdlz(get(oldidx[LZ]))==ob and jdlz(get(newidx[LZ],True))==nb
 n,fonts=verify_fonts(ob,nb,'global')
 bootn,boot=verify_fonts(get(oldidx[BOOT]),get(newidx[BOOT],True),'boot')
 title=next(q for t,q in parse(newg) if t==0x30201 and q.startswith(b'font_nfs_title\0'))
 assert title==fonts['title'][2] and n+bootn==21
 assert set(x.relative_to(root).as_posix() for x in root.rglob('*') if x.is_file())=={'RNPE69.xml',*(el.get('external') for el in xml.findall('.//file'))}
 print(f'HATA 0; {total} records, {changed_text} text changes, {n+bootn} Turkish glyphs, {len(pp)} compact file patches; source/archive/encoding/font/controls verified.')
if __name__=='__main__':main()
