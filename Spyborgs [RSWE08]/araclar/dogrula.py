"""Independent source and Riivolution verification; never imports the producer."""
from pathlib import Path
import csv,re,struct,json,argparse,hashlib,collections,xml.etree.ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RSWE08/kaynak'
def sha(b):return hashlib.sha256(b).hexdigest()
def U(b,o,n=4):return int.from_bytes(b[o:o+n],'big')
def esc(b):
 out=[];p=0
 for m in re.finditer(rb'[\x80-\xff]+',b):
  if b'\xee\xb8' not in m.group():continue
  out.extend([b[p:m.start()].decode('utf-8'),'{#'+m.group().hex()+'}']);p=m.end()
 out.append(b[p:].decode('utf-8'));return ''.join(out)
def token(s):
 c=re.findall(r'\{#[0-9a-f]+\}|\{[^{}]*\}|<[^<>]*>|\[[^\[\]]*\]|[\r\n\t]',s)
 return c+[m.group().replace('%','') for m in re.finditer(r'\d+%|%\d+',s)]
def native(s):
 return b''.join(bytes.fromhex(x[2:-1]) if x.startswith('{#') and x.endswith('}') else x.encode('utf-8') for x in re.split(r'(\{#[0-9a-f]+\})',s))
def lcl(b):
 n=U(b,0);r=[tuple(U(b,4+16*i+4*j) for j in range(4)) for i in range(n)];offs=sorted(set(v[1] for v in r));assert offs[0]==4+16*n and n==1696
 return r,{o:b[o:b.index(0,o)] for o in offs},dict(zip(offs,offs[1:]+[len(b)]))
def check_lcl(a,b,tr):
 x,old,oldend=lcl(a);y,new,newend=lcl(b);assert len(x)==len(y);mapping={r[1]:s[1] for r,s in zip(x,y)}
 assert len(mapping)==len(old)==len(new) and set(mapping.values())==set(new)
 changed=physical=0
 for r,s in zip(x,y):
  h,o,z,c=r;H,O,Z,C=s;assert h==H and z==Z
  en=esc(old[o]);want=native(tr.get(en,en));assert new[O]==want and token(en)==token(esc(new[O]))
  assert a[o+len(old[o])+1:oldend[o]]==b[O+len(new[O])+1:newend[O]]
  if z:assert c==C
  else:assert a[c:a.index(0,c)]==b[C:b.index(0,C)]
  physical+=bool(en);changed+=old[o]!=new[O]
 return physical,changed
def wad(b):
 n=U(b,0x98);tail=U(b,0x1c);assert U(b,0x24)==tail and U(b,0x20)==n+3
 entries=[tuple(U(b,0xa0+12*i+4*j) for j in range(3)) for i in range(n)]
 refs=[(U(b,tail+8*i),U(b,tail+8*i+4)) for i in range(n+3)]
 names=[b[o:b.index(0,o)] for h,o in refs];assert [h for h,o in refs[3:]]==[h for h,l,o in entries]
 return entries,tail,refs,names
def wad_members(a,b,allowed):
 x,xt,xp,xn=wad(a);y,yt,yp,yn=wad(b);assert len(x)==len(y) and xn==yn and [h for h,l,o in x]==[h for h,l,o in y]
 assert all(h==H and O-o==yt-xt for (h,o),(H,O) in zip(xp,yp))
 h1=bytearray(a[:x[0][2]]);h2=bytearray(b[:y[0][2]])
 for off in [0x1c,0x24]:h1[off:off+4]=h2[off:off+4]
 for i in range(len(x)):h1[0xa0+12*i+4:0xa0+12*i+12]=h2[0xa0+12*i+4:0xa0+12*i+12]
 assert h1==h2
 assert a[xt+8*len(xp):]==b[yt+8*len(yp):]
 old=[];new=[]
 for i,((h,l,o),(H,L,O)) in enumerate(zip(x,y)):
  ae=x[i+1][2] if i+1<len(x) else xt;be=y[i+1][2] if i+1<len(y) else yt
  assert a[o+l:ae]==bytes(ae-o-l) and b[O+L:be]==bytes(be-O-L)
  av=a[o:o+l];bv=b[O:O+L];old.append(av);new.append(bv)
  if i not in allowed:assert av==bv
 return old,new
def fontmeta(b):
 n=U(b,2,2);off=U(b,12);g=[struct.unpack_from('>8h',b,off+16*i) for i in range(n)]
 mapping={}
 for pg in range(256):
  block=U(b,16+4*pg)
  if block==0xffffffff:continue
  for lo in range(256):
   j=0x410+block*1024+lo*4;assert j+4<=off;idx=U(b,j)
   if idx!=0xffffffff:assert idx<n;mapping[(pg<<8)|lo]=idx
 return g,mapping
def pixel(q,x,y,fmt):
 if fmt==1:return bytes([q[((y//4)*32+x//8)*32+(y%4)*8+x%8]])
 i=((y//4)*64+x//4)*64+(y%4)*8+(x%4)*2
 return bytes((q[i+1],q[i+32],q[i+33],q[i]))
def crop(q,g,fmt):
 _,_,x,y,w,h,_,_=g;return b''.join(pixel(q,X,Y,fmt) for Y in range(y,y+h) for X in range(x,x+w))
def check_fonts(a,b,c,d,proof):
 old,new=wad_members(a,b,{1,2,3});r,_,_,_=wad(c);assert len(c)==len(d);_,size,o=r[25];ctx=c[o:o+size];expected=bytearray(c)
 for name,entry in proof.items():
  i=entry['member'];fmt=entry['format'];tex=entry['tex'];g,m=fontmeta(old[i]);G,M=fontmeta(new[i]);assert len(g)==entry['old_count'] and len(G)==entry['new_count'];assert all(M[k]==v for k,v in m.items())
  h,to=U(ctx,4+8*tex),U(ctx,8+8*tex);assert h==entry['hash'];s=256*512*(1 if fmt==1 else 4);q=c[o+to:o+to+s];Q=d[o+to:o+to+s]
  from native_work import record,mask
  saved=record("game",old[i]);assert saved["atlas_sha256"]==sha(q) and saved["source_ctx_sha256"]==sha(ctx) and saved["texture"]==tex and saved["format"]==fmt and saved["texture_hash"]==h
  expected[o+to:o+to+s]=Q;allowed=set();new_ids={z['gid'] for z in entry['glyphs']}
  for j,x in enumerate(g):
   if j not in new_ids:assert G[j]==x and crop(q,x,fmt)==crop(Q,x,fmt)
   else:assert x[4]==x[5]==0
  for z in entry['glyphs']:
   j=z['gid'];assert M[ord(z['char'])]==j;xx,yy,w,hh=z['box'];assert tuple(G[j][2:6])==(xx,yy,w,hh)
   rec=next(r for r in saved["glyphs"] if r["char"]==z["char"]);assert rec["gid"]==j and rec["metric"]==list(G[j]) and rec["donor_gid"]==m[ord(rec["base"])] and rec["donor_metric"]==list(g[rec["donor_gid"]]) and rec["donor_pixel_sha256"]==sha(crop(q,g[rec["donor_gid"]],fmt))
   pix=crop(Q,G[j],fmt);assert pix==mask(rec).tobytes();assert sha(pix)==z['pixels_sha256'] and any(pix[0::1] if fmt==1 else pix[3::4])
   for y in range(yy,yy+hh):
    for x in range(xx,xx+w):
     before=pixel(q,x,y,fmt);assert not(before[0] if fmt==1 else before[3]);assert (x,y) not in allowed;allowed.add((x,y))
  for y in range(512):
   for x in range(256):
    if (x,y) not in allowed:assert pixel(q,x,y,fmt)==pixel(Q,x,y,fmt)
  for char in 'ÇĞİÖŞÜçğıöşü':
   j=M[ord(char)];px=crop(Q,G[j],fmt);assert any(px if fmt==1 else px[3::4])
 assert bytes(expected)==d
def fst(b):
 n=U(b,8);s=12*n;dirs=[(n,'')];paths=set()
 for i in range(1,n):
  t=U(b,12*i);end=U(b,12*i+8)
  while i>=dirs[-1][0]:dirs.pop()
  o=s+(t&0xffffff);p=dirs[-1][1]+'/'+b[o:b.index(0,o)].decode('ascii')
  if t>>24:dirs.append((end,p))
  else:paths.add(p)
 return paths
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);a=ap.parse_args();source=a.source/'files';dest=ROOT/'yama/riivolution/RSWE08/files';manifest=json.loads((ROOT/'raporlar/manifest.json').read_text('utf-8'))
 table={}
 for f,h in manifest['csv'].items():assert sha((ROOT/'ceviri'/f).read_bytes())==h
 refs=collections.OrderedDict()
 for file in ['american.lcl','english.lcl']:
  r,t,_=lcl((source/file).read_bytes())
  for h,o,z,c in r:
   en=esc(t[o])
   if en:refs.setdefault(en,[]).append((file,h))
 for f in sorted((ROOT/'ceviri').glob('metin.csv')):
  for row in csv.DictReader(f.open(encoding='utf-8-sig',newline='')):
   en=row['EN'];assert en not in table and token(en)==token(row['TR']) and row['TR'];assert int(row['id'])==len(table);assert int(row['adet'])==len(refs[en]);assert row['ornek']==f'{refs[en][0][0]}:{refs[en][0][1]:08x}';table[en]=row['TR']
 assert list(table)==list(refs) and len(table)==1429
 for path,m in manifest['files'].items():
  before=(source/path).read_bytes();after=(dest/path).read_bytes();assert (len(before),sha(before),len(after),sha(after))==(m['source_size'],m['source_sha256'],m['size'],m['sha256'])
 physical=changed=0
 from home_dogrula import verify_home
 for bank in ['american','english']:
  p=bank+'.lcl';x=(source/p).read_bytes();y=(dest/p).read_bytes();ph,ch=check_lcl(x,y,table);physical+=ph;changed+=ch
  p='Global/'+bank+'.wad';old,new=wad_members((source/p).read_bytes(),(dest/p).read_bytes(),{0,1,4}|{i for i,n in enumerate(wad((source/p).read_bytes())[3][3:]) if n.startswith(b'WIISTRAP')});assert old[0]==x and new[0]==y
  verify_home(ROOT,old[1],new[1],old[4],new[4])
 assert physical==manifest['physical'] and changed==manifest['physical_changed']
 p='Global/Globals.mem1';q='Global/Globals.mem2';check_fonts((source/p).read_bytes(),(dest/p).read_bytes(),(source/q).read_bytes(),(dest/q).read_bytes(),manifest['fonts']);assert sum(len(v['glyphs']) for v in manifest['fonts'].values())==26
 paths=fst((a.source/'sys/fst.bin').read_bytes());xml=ET.parse(ROOT/'yama/riivolution/RSWE08.xml');entries=xml.findall('.//file');assert len(entries)==6 and {e.attrib['disc'] for e in entries}=={'/'+k for k in manifest['files']}<=paths
 assert all((ROOT/'yama/riivolution'/e.attrib['external']).is_file() for e in entries)
 print('HATA 0:',len(table),'unique;',physical,'physical;',changed,'changed;',26,'native game glyphs; 26 HOME glyphs; 28 HOME labels; 6 FST targets')
if __name__=='__main__':main()
