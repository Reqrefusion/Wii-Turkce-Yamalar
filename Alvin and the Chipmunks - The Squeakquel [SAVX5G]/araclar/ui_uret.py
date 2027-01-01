"""SAVX5G SumoTool TEXT, PTEX and FONT localization. No audio assets."""
import argparse,csv,hashlib,json,math,pathlib,re,struct,xml.etree.ElementTree as ET
BASE=pathlib.Path(__file__).resolve().parents[1]
SRC=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SAVX5G\ui-kaynak\DATA\files\Platform\Wii\SumoTool')
NEEDED='ğĞıİşŞ'
def up(n,a):return (n+a-1)//a*a
def chunks(raw):
 o=0
 while o<len(raw):
  tag,n,u,magic=struct.unpack_from('>4sIII',raw,o)
  assert n>=16 and n%64==0 and o+n<=len(raw) and u<=n-16 and magic==0x44332211
  yield tag,raw[o+16:o+16+u],raw[o:o+n]
  o+=n
def chunk(tag,q):
 n=up(len(q)+16,64)
 return struct.pack('>4sIII',tag,n,len(q),0x44332211)+q+bytes(n-16-len(q))
def text_rows(q):
 n=struct.unpack_from('>I',q,8)[0]
 return [(h,off,q[off:q.index(b'\0',off)].decode('utf-8')) for h,off in (struct.unpack_from('>II',q,12+8*i) for i in range(n))]
def text_patch(q,mp):
 r=text_rows(q); changed=sum(mp.get(t,t)!=t for h,a,t in r)
 if not changed:return q,0
 offs=sorted({a for h,a,t in r}); prefix=bytearray(q[:offs[0]])
 table={a:t for h,a,t in r}; new={}
 for a in offs:
  new[a]=len(prefix);prefix.extend(mp.get(table[a],table[a]).encode('utf-8')+b'\0')
 for i,(h,a,t) in enumerate(r):struct.pack_into('>I',prefix,16+8*i,new[a])
 assert [(h,mp.get(t,t)) for h,a,t in r]==[(h,t) for h,a,t in text_rows(prefix)]
 return bytes(prefix),changed
class Tex:
 def __init__(self,r,data):
  self.r=list(r);self.data=data;self.new=[]
  self.w,self.h=r[4:6];self.plane=r[-1];self.fmt=r[1]
  if self.fmt in (1,2):assert len(data)==2*self.plane==self.w*self.h
 def color_alpha(self,x,y):
  assert 0<=x<self.w and 0<=y<self.h
  j=(y//8*(self.w//8)+x//8)*32+(y%8//4*2+x%8//4)*8
  c0,c1=struct.unpack_from('>HH',self.data,j)
  def unpack(c):return ((c>>11)*255//31,((c>>5)&63)*255//63,(c&31)*255//31)
  a,b=unpack(c0),unpack(c1)
  pal=[a,b,tuple((2*u+v)//3 for u,v in zip(a,b)),tuple((u+2*v)//3 for u,v in zip(a,b))] if c0>c1 else [a,b,tuple((u+v)//2 for u,v in zip(a,b)),(0,0,0)]
  idx=(self.data[j+4+y%4]>>(6-2*(x%4)))&3
  j=self.plane+(y//8*(self.w//8)+x//8)*32+(y%8)*4+x%8//2
  alpha=(self.data[j]>>(4 if x%2==0 else 0))&15
  return (*pal[idx],alpha)
 def sample(self,r):
  x,y,w,h=r[2:6]
  return [[self.color_alpha(x+i,y+j) for i in range(w)] for j in range(h)]
 def add(self,img,r):
  w,h=len(img[0]),len(img); assert w+16<=self.w
  x=0;y=self.h
  if self.new:
   last=self.new[-1]; x=up(last[0]+len(last[2][0]),8); y=last[1]
   if x+up(w,8)>self.w:x=0;y=up(max(s[1]+len(s[2]) for s in self.new),8)
  self.new.append((x,y,img))
  rr=list(r);rr[2:6]=x,y,w,h
  return tuple(rr)
 def output(self):
  if not self.new:return self.r,self.data
  W=self.w; H=up(max(y+len(img) for x,y,img in self.new),8)
  pixels=[[(0,0,0,0)]*W for _ in range(H-self.h)]
  for x,y,img in self.new:
   for j,row in enumerate(img):pixels[y-self.h+j][x:x+len(row)]=row
  def rgb565(p):return (p[0]*31//255<<11)|(p[1]*63//255<<5)|(p[2]*31//255)
  def rgb(c):return ((c>>11)*255//31,((c>>5)&63)*255//63,(c&31)*255//31)
  color=bytearray();alpha=bytearray()
  for y in range(0,H-self.h,8):
   for x in range(0,W,8):
    for dy,dx in [(0,0),(0,4),(4,0),(4,4)]:
     pp=[pixels[y+dy+j][x+dx+i] for j in range(4) for i in range(4)]
     lit=[p for p in pp if p[3]] or [(0,0,0,0)]
     c0=rgb565(max(lit,key=lambda p:sum(p[:3])));c1=rgb565(min(lit,key=lambda p:sum(p[:3])))
     if c0<c1:c0,c1=c1,c0
     if c0==c1:
      if c0==0:c0=1
      else:c1=c0-1
     p0,p1=rgb(c0),rgb(c1);pal=[p0,p1,tuple((2*a+b)//3 for a,b in zip(p0,p1)),tuple((a+2*b)//3 for a,b in zip(p0,p1))]
     color.extend(struct.pack('>HH',c0,c1))
     for j in range(4):
      z=0
      for p in pp[4*j:4*j+4]:
       k=min(range(4),key=lambda k:sum((pal[k][i]-p[i])**2 for i in range(3)));z=(z<<2)|k
      color.append(z)
    for j in range(8):
     for i in range(0,8,2):alpha.append((pixels[y+j][x+i][3]<<4)|pixels[y+j][x+i+1][3])
  assert len(color)==len(alpha)==W*(H-self.h)//2
  r=self.r[:];r[3]=H;r[5]=H;r[8]=1.0;r[9]=W*H//2
  assert r[9]==self.plane+len(color)
  return r,self.data[:self.plane]+color+self.data[self.plane:]+alpha
def tex_read(q):
 n=struct.unpack_from('>I',q,8)[0];rr=[struct.unpack_from('>II4HIffI',q,12+32*i) for i in range(n)]
 order=sorted(range(n),key=lambda i:rr[i][6]);out={}
 for k,i in enumerate(order):
  r=rr[i];end=rr[order[k+1]][6] if k+1<len(order) else len(q)
  out[r[0]]=Tex(r,q[r[6]:end])
 return rr,out
def tex_write(q,rr,tex):
 p=bytearray(q[:min(r[6] for r in rr)])
 for i,r in sorted(enumerate(rr), key=lambda t:t[1][6]):
  new,b=tex[r[0]].output();new[6]=len(p);struct.pack_into('>II4HIffI',p,12+32*i,*new);p.extend(b)
 return bytes(p)
def font_read(q):
 n=struct.unpack_from('>I',q,8)[0];out=[]
 for i in range(n):
  h,c,zero,a,e=struct.unpack_from('>IHHII',q,12+32*i)
  rows=[struct.unpack_from('>I10H',q,a+24*j) for j in range(c)]
  assert len({r[1] for r in rows})==len(rows)
  out.append((h,c,zero,a,e,rows))
 return out
def glyph(c,rows,tex,asset=None):
 by={r[1]:r for r in rows}
 base={'ğ':'g','Ğ':'G','ı':'i','İ':'I','ş':'s','Ş':'S'}[c]
 r=list(by[ord(base)]);t=tex[r[0]];img=t.sample(r);w,h=len(img[0]),len(img);empty=(0,0,0,0)
 def blank(n):return [[empty]*w for _ in range(n)]
 # Dotless i: erase top disconnected dot while retaining shaft's original metrics.
 if c=='ı':
  used=[any(p[3]>=3 for p in line) for line in img];a=next(i for i,v in enumerate(used) if v);z=next((i for i in range(a+1,len(used)) if not used[i] and any(used[i+1:])),None)
  if z is not None:img[:z]=blank(z)
  else:
   # Some all-caps display faces map lowercase i to uppercase I already.
   alt=by[ord('I')];r=list(alt);t=tex[r[0]];img=t.sample(r)
 elif c in 'şŞ':
  # Borrow the actual cedilla raster from the corresponding C/ç glyph.
  src=by[ord('Ç' if c=='Ş' else 'ç')];im=tex[src[0]].sample(src)
  mark=im[src[8]+1:]; assert mark and any(p[3]>0 for row in mark for p in row)
  bw=len(mark[0]);pad=blank(len(mark));dx=(w-bw)//2
  for y,row in enumerate(mark):
   for x,p in enumerate(row):
    if 0<=x+dx<w:pad[y][x+dx]=p
  # Base is already padded at baseline; keep its full raster and attach below baseline.
  start=r[8]+1
  img=img+blank(max(0,start+len(pad)-h))
  for y,row in enumerate(pad):
   for x,p in enumerate(row):
    if p[3]>img[start+y][x][3]:img[start+y][x]=p
 else:
  # Top accent: preserve base shape, add centered short mark with palette sampled from source.
  mark_h=max(3,round(h*.16));extra=mark_h+1;over=blank(extra)
  col=max((p for row in img for p in row if p[3]>=12),key=lambda p:sum(p[:3]))
  linecol=(*col[:3],15)
  if c=='İ':
   d=max(2,round(w*.45))
   for y in range(1,min(mark_h,d+1)):
    for x in range(max(0,(w-d)//2),min(w,(w+d)//2)):over[y][x]=linecol
  else:
   span=max(3,min(w-2,round(w*.65)));left=(w-span)//2
   for j in range(span):
    xx=(j-(span-1)/2)/max(.5,(span-1)/2)
    yy=round(1+(1-xx*xx)*max(1,mark_h-2))
    for k in range(max(0,yy-1),min(mark_h,yy+1)):over[k][left+j]=linecol
  img=over+img;r[8]+=extra
 r[1]=ord(c)
 assert any(p[3]>0 for row in img for p in row)
 if asset is not None:img=asset.mask(c,rows,tex,img,r)
 result=t.add(img,r)
 if asset is not None:asset.record(result)
 return result
def font_patch(q,tex,asset=None):
 old=font_read(q);new={}
 for i,(_,_,_,a,e,rows) in enumerate(old):
  needed=[c for c in NEEDED if ord(c) not in {r[1] for r in rows}]
  extra=[glyph(c,rows,tex) if asset is None else glyph(c,rows,tex,asset) for c in needed];new[i]=sorted(rows+extra,key=lambda r:r[1])
 if not any(len(new[i])!=len(r[-1]) for i,r in enumerate(old)):return q,0
 prefix=bytearray(q[:min(x[3] for x in old)]);ends={}
 for i,desc in sorted(enumerate(old),key=lambda x:x[1][3]):
  rows=new[i];start=len(prefix);struct.pack_into('>H',prefix,16+32*i,len(rows))
  struct.pack_into('>I',prefix,20+32*i,start)
  for r in rows:prefix.extend(struct.pack('>I10H',*r))
  ends[i]=desc[4]-len(q)
 for i,delta in ends.items():struct.pack_into('>I',prefix,24+32*i,len(prefix)+delta)
 return bytes(prefix),sum(len(new[i])-len(r[-1]) for i,r in enumerate(old))
def process(raw,mp,asset=None):
 c=list(chunks(raw));texq=next((q for tag,q,_ in c if tag==b'PTEX'),None);tt=tex_read(texq) if texq is not None else None
 fs={};count=ng=0
 for i,(tag,q,orig) in enumerate(c):
  if tag==b'FONT':
   assert tt; fs[i],n=font_patch(q,tt[1],asset);ng+=n
 out=[]
 for i,(tag,q,orig) in enumerate(c):
  if tag==b'FONT':nq=fs[i]
  elif tag==b'PTEX' and ng:nq=tex_write(q,*tt)
  elif tag==b'TEXT':nq,n=text_patch(q,mp);count+=n
  else:nq=q
  out.append(orig if nq==q else chunk(tag,nq))
 return b''.join(out),count,ng
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=pathlib.Path,default=SRC);ap.add_argument('--overwrite',action='store_true');ap.add_argument('--dry-run',action='store_true');a=ap.parse_args()
 manifest=json.loads((BASE/'ceviri/ui-source-sha.json').read_text(encoding='utf-8'));mp={r['EN']:r['TR'] for r in csv.DictReader((BASE/'ceviri/ui.csv').open(encoding='utf-8-sig',newline='')) if r['scope']=='TR'}
 root=BASE/'yama/riivolution';xml=root/'SAVX5G.xml'
 from glif_girdi import AssetReader
 assets=AssetReader()
 outputs={};num=ng=0
 for rel,sha in manifest.items():
  orig=(a.source/rel).read_bytes();assert hashlib.sha256(orig).hexdigest()==sha,rel
  asset=assets.for_file(rel,orig)
  out,c,g=process(orig,mp,asset);assert (asset is not None)==bool(g),rel
  if asset is not None:asset.finish()
  num+=c;ng+=g
  if orig!=out:outputs['files/Platform/Wii/SumoTool/'+rel]=out
 assets.finish()
 print('UI',num,'glyphs',ng,'files',len(outputs))
 if a.dry_run:return
 for rel,data in outputs.items():
  p=root/'SAVX5G'/rel;assert p.resolve().is_relative_to(BASE)
  if p.exists() and p.read_bytes()!=data and not a.overwrite:raise SystemExit('existing output differs: '+rel)
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 tree=ET.parse(xml);patch=tree.getroot().find('patch')
 assert patch.find('file').get('disc')=='/language.lua'
 for el in list(patch):
  if el.tag=='file' and el.get('disc').startswith('/Platform/Wii/SumoTool/'):patch.remove(el)
 for rel in sorted(outputs):ET.SubElement(patch,'file',disc='/'+rel.removeprefix('files/'),external='SAVX5G/'+rel)
 ET.indent(tree);tree.write(xml,encoding='utf-8',xml_declaration=True)
 print('written',len(outputs))
if __name__=='__main__':main()
