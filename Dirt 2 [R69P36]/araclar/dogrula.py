"""Independent native DAT/RELO source comparison."""
import csv,re,struct as s,xml.etree.ElementTree as ET
from dirt_codec import *
from font_native import ptex,fonts,i4_decode,cmpr_decode,TR
from dirt_home import validate_home,PREFIX
from strap_dogrula import validate_strap,TARGET
from raster_dogrula import selected,verify_label,verify_shared
from licence_dogrula import validate_licence,TARGET as LIC_TARGET
def tokens(x):return re.findall(r'%[%sdifuxXc]|[\r\n]',x)
def source_us(tr):
 source={};expected={};variants={};seen=set()
 for f in (ROOT/'ceviri').glob('metin.csv'):
  for r in csv.DictReader(f.open(encoding='utf-8-sig',newline='')):source[r['EN']]=r
 for r in csv.DictReader((ROOT/'ceviri/us_variants.csv').open(encoding='utf8',newline='')):
  key=(r['FILE'],int(r['INDEX']));assert key not in variants;variants[key]=r
 assert len(variants)==4
 for n in ('front','global','mcmsgs','race','wiifront'):
  fn=n+'_US.dat';en=n+'_EN.dat';a=next(b for tag,b,pad in chunks((SOURCE/en).read_bytes()) if tag==b'TEXT');u=next(b for tag,b,pad in chunks((SOURCE/fn).read_bytes()) if tag==b'TEXT');aa=texts(a);uu=texts(u)
  assert len(aa)==len(uu) and [r[0] for r in aa]==[r[0] for r in uu]
  assert (SOURCE/fn.replace('.dat','.rel')).read_bytes()==(SOURCE/en.replace('.dat','.rel')).read_bytes()
  want=[]
  for i,((k,oe,e),(ku,ou,v)) in enumerate(zip(aa,uu)):
   if e==v:t=tr.get(e,e)
   else:
    key=fn,i;r=variants[key];seen.add(key);assert r['HASH']==f'{k:08X}' and (r['EN'],r['US'])==(e,v)
    orig=source[e];assert (orig['FILE'],orig['HASH'],orig['US'])==(en,r['HASH'],v)
    t=r['TR'];assert t and '\0' not in t
    if k==0xE2F9C46D:assert 'Bronze: 3:10' in v and 'Bronz: 3:10' in t and 'Bronz: 3:00' not in t
   assert tokens(v)==tokens(t);want.append(t)
  expected[fn]=want
 assert seen==set(variants)
 return expected
def verify_source_languages():
 # All aligned source locale values are retained in the one canonical table.
 from functools import lru_cache
 @lru_cache(None)
 def native(name):
  return [x for tag,b,pad in chunks((SOURCE/name).read_bytes()) if tag==b'TEXT' for x in texts(b)]
 rows=list(csv.DictReader((ROOT/'ceviri/metin.csv').open(encoding='utf-8-sig',newline='')))
 langs={'FR':'FR','DE':'GE','IT':'IT','ES':'SP','US':'US','CA':'CA','HI':'HI','JP':'JP'}
 for i,r in enumerate(rows):
  assert int(r['ID'])==i
  en=native(r['FILE']);matches=[j for j,(key,o,t) in enumerate(en) if f'{key:08X}'==r['HASH'] and t==r['EN']];assert matches
  for col,suffix in langs.items():
   other=native(r['FILE'].replace('_EN.',f'_{suffix}.'))
   assert [x[0] for x in en]==[x[0] for x in other],(r['FILE'],col)
   assert r[col] in {other[j][2] for j in matches},(i,col)
 print('SOURCE LOCALES HATA 0:',len(rows),'rows,',len(rows)*len(langs),'aligned auxiliary source fields')
def main(root=None):
 verify_source_languages()
 root=root or ROOT/'yama'/'riivolution';xml=ET.parse(root/'R69P36.xml')
 assert xml.getroot().find('id').attrib=={'game':'R69P','developer':'36'}
 tr={}
 for p in sorted((ROOT/'ceviri').glob('metin.csv')):
  for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   assert r['EN'] not in tr and r['TR'] and tokens(r['EN'])==tokens(r['TR'])
   tr[r['EN']]=r['TR']
 us=source_us(tr);seen=set();used=set();physical=changed=font_count=total=0;us_physical=us_changed=us_fonts=0
 home_nodes={};strap_seen=False;licence_seen=False;shared_seen=set();raster_count=raster_tiles=0
 for x in xml.findall('.//file'):
  if x.get('disc')=='/'+LIC_TARGET:
   assert not licence_seen;validate_licence(root,x.get('external'));licence_seen=True;continue
  if x.get('disc') in {'/UI/race.dat'}:
   name=x.get('disc').split('/')[-1];assert name not in shared_seen and x.get('external')=='R69P36/files/UI/'+name;shared_seen.add(name)
   c,t=verify_shared(name,(SOURCE/name).read_bytes(),(root/x.get('external')).read_bytes());raster_count+=c;raster_tiles+=t;continue
  if x.get('disc')=='/'+TARGET:
   assert not strap_seen;validate_strap(root,x.get('external'));strap_seen=True;continue
  if x.get('disc').startswith('/'+PREFIX):
   assert x.get('disc') not in home_nodes;home_nodes[x.get('disc')]=x.get('external');continue
  d=x.get('disc');assert d.startswith('/UI/') and (d.endswith('_EN.dat') or d.split('/')[-1] in us)
  p=(root/x.get('external')).resolve();assert p.is_relative_to(root.resolve())
  name=p.name;assert name not in seen and d=='/UI/'+name;seen.add(name)
  old=(SOURCE/name).read_bytes();new=p.read_bytes();total+=len(new)
  oc=chunks(old);nc=chunks(new);assert [t for t,b,pad in oc]==[t for t,b,pad in nc]
  src={tag:b for tag,b,pad in oc};dst={tag:b for tag,b,pad in nc}
  # The original REL entries refer to pointer slots; validate unchanged positions and targets.
  rel=chunks((SOURCE/name.replace('.dat','.rel')).read_bytes())
  for tag,b,pad in rel:
   assert tag==b'RELO' and b[-8:]==bytes(8)
   target=b[:4];assert target in src and target in dst
   ptrs=[off for kind,off in s.iter_unpack('>II',b[4:-8]) if kind==0x10000]
   assert len(ptrs)==(len(b)-12)//8
   if target==b'TEXT':
    assert ptrs==[16+i*8 for i in range(len(texts(src[target])))]
   elif target==b'FONT':
    assert ptrs==[x for off,r,g,k in fonts(src[target]) for x in (off+8,off+12)]
   elif target==b'PTEX':
    assert ptrs==[off+16 for h,(off,r,col,a) in ptex(src[target]).items()]
   else:raise AssertionError(target)
   for off in ptrs:
    assert off+4<=len(dst[target])
    pointer=s.unpack_from('>I',dst[target],off)[0];assert pointer<len(dst[target])
  ot=texts(src[b'TEXT']);nt=texts(dst[b'TEXT'])
  assert len(ot)==len(nt)
  # Original pool bytes remain exactly unchanged; only changed hash pointer words are edited.
  old_pool_start=min(o for k,o,t in ot)
  assert src[b'TEXT'][old_pool_start:]==dst[b'TEXT'][old_pool_start:len(src[b'TEXT'])]
  for i,((a,o,en),(b,oo,actual)) in enumerate(zip(ot,nt)):
   assert a==b and actual==(us[name][i] if name in us else tr.get(en,en)) and tokens(en)==tokens(actual)
   if name in us:us_physical+=1;us_changed+=en!=actual
   else:
    physical+=1;changed+=en!=actual
    if en:used.add(en)
  # Native header/key words, original pool, untouched pointer addresses, and newly allocated text ranges exact.
  if name in us:
   proof=bytearray(src[b'TEXT']);added={}
   for i,((k,o,en),(k2,oo,t)) in enumerate(zip(ot,nt)):
    if en==t:assert oo==o;continue
    if t not in added:added[t]=len(proof);proof+=t.encode('utf8')+b'\0'
    assert oo==added[t];s.pack_into('>I',proof,16+i*8,oo)
   assert bytes(proof)==dst[b'TEXT']
  if b'FONT' not in src:
   for tag in src:
    if tag!=b'TEXT': assert src[tag]==dst[tag],(name,tag)
   continue
  orig_tex=ptex(src[b'PTEX']);new_tex=ptex(dst[b'PTEX']);assert set(orig_tex)==set(new_tex)
  old_fonts=fonts(src[b'FONT']);new_fonts=fonts(dst[b'FONT']);assert len(old_fonts)==len(new_fonts)
  touched=set()
  for (a,ra,ga,ka),(b,rb,gb,kb) in zip(old_fonts,new_fonts):
   assert a==b and ra[0]==rb[0] and ra[2]==rb[2] and ra[5:]==rb[5:] and ka==kb
   oldgl={x[1]:x for x in ga};newgl={x[1]:x for x in gb}
   assert all(newgl[k]==v for k,v in oldgl.items()) and len(newgl)==len(oldgl)+6
   assert all(ord(c) in newgl for c in TR)
   for c in TR:
    g=newgl[ord(c)];h=g[0];_,r,col,alpha=new_tex[h]
    x,y,w,hh=g[2:6];assert x+w<=r[4] and y+hh<=r[5]
    if ord(c) not in oldgl:
     touched.add(h);assert y>=orig_tex[h][1][5]
     im=i4_decode(alpha,r[4],r[5]);co=cmpr_decode(col,r[4],r[5]);assert im.crop((x,y,x+w,y+hh)).getbbox() and co.crop((x,y,x+w,y+hh)).getbbox()
   from font_work import verify as verify_editable_font
   verify_editable_font((a,ra,ga,ka),orig_tex,(b,rb,gb,kb),new_tex)
   if name in us:us_fonts+=1
   else:font_count+=1
  for h,(o,r,col,alpha) in orig_tex.items():
   o2,r2,c2,a2=new_tex[h]
   assert o==o2 and r[0:3]==r2[0:3] and r[4]==r2[4] and r[7]==r2[7]
   if h in touched:
    assert c2.startswith(col) and a2.startswith(alpha) and r2[5]>r[5]
   elif h in selected(name):
    raster_tiles+=verify_label(name,h,orig_tex[h],new_tex[h]);raster_count+=1
   else:
    assert col==c2 and alpha==a2 and r[3:6]==r2[3:6] and r[8:]==r2[8:]
  for tag in src:
   if tag not in {b'PTEX',b'FONT',b'TEXT'}:assert src[tag]==dst[tag]
 assert used==set(tr) and seen=={'front_EN.dat','global_EN.dat','mcmsgs_EN.dat','race_EN.dat','wiifront_EN.dat',*us}
 assert font_count==6 and us_fonts==6 and us_physical==609 and strap_seen and licence_seen and shared_seen=={'race.dat'} and raster_count==82
 print("RASTER HATA 0",raster_count,"native labels",raster_tiles,"changed tiles; blank tiles and other native textures exact")
 validate_home(root,home_nodes)
 assert {p.relative_to(root).as_posix() for p in (root/'R69P36').rglob('*') if p.is_file()}=={x.get('external') for x in xml.findall('.//file')}
 print('US HATA 0',us_physical,'physical',us_changed,'changed',us_fonts,'fonts')
 print('HATA 0','distinct',len(used),'physical',physical,'changed',changed,'fonts',font_count,'files',len(seen),'bytes',total)
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--home-source',type=Path);a=ap.parse_args()
 from home_source import select
 select(a.home_source);main(a.output)
