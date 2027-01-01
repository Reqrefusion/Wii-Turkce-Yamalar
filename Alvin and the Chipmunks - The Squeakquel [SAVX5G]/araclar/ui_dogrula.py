"""Independent SumoTool archive, glyph and text verification for SAVX5G."""
import argparse,csv,hashlib,json,pathlib,re,struct,xml.etree.ElementTree as ET
B=pathlib.Path(__file__).resolve().parents[1]
SRC=pathlib.Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SAVX5G\ui-kaynak\DATA\files\Platform\Wii\SumoTool')
def be(b,o,n=4):return int.from_bytes(b[o:o+n],'big')
def parse(b):
 r=[];o=0
 while o<len(b):
  tag=b[o:o+4];n=be(b,o+4);u=be(b,o+8)
  assert n>=16 and n%64==0 and o+n<=len(b) and u<=n-16 and b[o+12:o+16]==b'D3"\x11'
  q=b[o+16:o+16+u];assert not any(b[o+16+u:o+n]);r.append((tag,q));o+=n
 return r
def words(q):
 N=be(q,8)
 return [(be(q,12+i*8),q[be(q,16+i*8):q.index(0,be(q,16+i*8))].decode('utf-8')) for i in range(N)]
def fonts(q):
 out={}
 for i in range(be(q,8)):
  d=12+32*i;k=be(q,d);n=be(q,d+4,2);start=be(q,d+8)
  end=be(q,d+12)
  assert start+n*24<=len(q) and len(q)-8<=end<=len(q)+16
  out[k]={}
  for j in range(n):
   v=q[start+j*24:start+j*24+24];cp=be(v,4,2);assert cp not in out[k];out[k][cp]=v
  assert sorted(out[k])==list(out[k])
 return out
def textures(q):
 out={}
 for i in range(be(q,8)):
  d=12+32*i;k=be(q,d);fmt=be(q,d+4);w=be(q,d+12,2);h=be(q,d+14,2);start=be(q,d+16);plane=be(q,d+28)
  assert w%8==0 and h%8==0
  if fmt in (1,2):
   assert plane==w*h//2 and start+plane*2<=len(q)
   out[k]=(fmt,w,h,q[start:start+plane],q[start+plane:start+plane*2])
 return out
def alpha(plane,w,x,y):
 j=(y//8*(w//8)+x//8)*32+(y%8)*4+x%8//2
 return (plane[j]>>(4 if x%2==0 else 0))&15
def main():
 a=argparse.ArgumentParser();a.add_argument('--source',type=pathlib.Path,default=SRC);args=a.parse_args()
 manifest=json.loads((B/'ceviri/ui-source-sha.json').read_text(encoding='utf-8'))
 rows=list(csv.DictReader((B/'ceviri/ui.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rows)==352
 mp={r['EN']:r['TR'] for r in rows if r['scope']=='TR'}
 root=B/'yama/riivolution';files={el.get('disc'):el.get('external') for el in ET.parse(root/'SAVX5G.xml').getroot().findall('.//file')}
 assert files.pop('/language.lua')=='SAVX5G/files/language.lua'
 actual=set();c=ng=0;fontcount=0
 for rel,sha in manifest.items():
  b=(args.source/rel).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
  src=parse(b);disc='/Platform/Wii/SumoTool/'+rel
  if disc in files:
   ext=files[disc]; assert ext=='SAVX5G/files'+disc
   path=(root/ext).resolve();assert path.is_relative_to(root.resolve())
   dest=parse(path.read_bytes());actual.add(disc)
  else:dest=src
  assert len(src)==len(dest) and [x[0] for x in src]==[x[0] for x in dest]
  reloc=parse((args.source/rel).with_suffix('.rel').read_bytes())
  assert len(reloc)==len(src)
  for (tag,q),(_,r),(rt,v) in zip(src,dest,reloc):
   assert rt==b'RELO' and v[:4]==tag and (len(v)-4)%8==0
   assert v[-8:]==bytes(8)
   for j in range(4,len(v)-8,8):
    t,loc=be(v,j),be(v,j+4)
    assert t==65536 and loc+4<=min(len(q),len(r))
    assert be(q,loc)<=len(q)+16 and be(r,loc)<=len(r)+16
  oldtex=newtex={}
  for (tag,q),(_,r) in zip(src,dest):
   if tag==b'PTEX':
    oldtex,newtex=textures(q),textures(r)
    for k,v in oldtex.items():
     fmt,w,h,col,al=v;nf,nw,nh,ncol,nal=newtex[k]
     assert (fmt,w)==(nf,nw) and nh>=h
     assert ncol.startswith(col) and nal.startswith(al),(rel,k,'original atlas changed')
   elif tag==b'TEXT':
    old,new=words(q),words(r)
    assert len(old)==len(new)
    for (k,txt),(kk,tr) in zip(old,new):
     assert k==kk and tr==mp.get(txt,txt),(rel,txt,tr)
     c+=txt!=tr
   elif tag==b'FONT':
    old,new=fonts(q),fonts(r);assert old.keys()==new.keys()
    for name,old_g in old.items():
     new_g=new[name];fontcount+=1
     assert all(new_g[k]==v for k,v in old_g.items())
     assert set(new_g)-set(old_g)=={ord(x) for x in 'ğĞıİşŞ'}-set(old_g)
     assert set(map(ord,'çÇğĞıİöÖşŞüÜ')).issubset(new_g)
     for cp in set(new_g)-set(old_g):
      g=new_g[cp];tex=be(g,0);x,y,w,h=(be(g,i,2) for i in (6,8,10,12))
      assert tex in oldtex and tex in newtex
      _,aw,ah,_,al=newtex[tex];assert x+w<=aw and y+h<=ah and y>=oldtex[tex][2]
      assert w>0 and h>0 and any(alpha(al,aw,i,j)>1 for i in range(x,x+w) for j in range(y,y+h)),(rel,chr(cp),'empty glyph')
      ng+=1
   else:assert q==r
 assert actual==set(files)
 assert set(q.relative_to(root).as_posix() for q in root.rglob('*') if q.is_file())=={'SAVX5G.xml','SAVX5G/files/language.lua',*files.values()}
 print(f'HATA 0: {len(actual)} UI files; {c} changed string records, {fontcount} font tables, {ng} added bitmap glyphs; original textures intact.')
if __name__=='__main__':main()
