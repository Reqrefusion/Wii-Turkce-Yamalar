"""Build compact ProStreet Riivolution patch only from user-owned disc extraction."""
import argparse,csv,hashlib,pathlib,re,struct,xml.etree.ElementTree as ET
from ceviri_cikar import B,DEFAULT,zdir,b_hash,chunk,strings
from font_uret import patch_bundle
from jdlz import unpack,pack
ARCH=('00MOVIES.BIN','01CARS.BIN','02SOUND.BIN','03SOUND.BIN','04TRACKS.BIN')
GLOBAL=0xa2f278d3;FRONTEND=0x474798c2;INGAME=0x76d553
BUN=0x4c937012;LZC=0x4c939b36;BOOT=0x4c815791;CACHE=0x84d0d95d
SHAS={GLOBAL:'1c9793da0d8464e8c0698a77abc5c9987609771e3124cd4333c9c9952522d63e',
 FRONTEND:'dd6e11cc77dcdcabe6815c622b9cb101cca0add1e74f0a3d2145e312f4104797',
 INGAME:'6bc7adeaa0f43a0aebbc97859220a247c9c015330c38015c6128dd4987820051',
 BUN:'2dc50a60c95f023fcd522333da9571128564b46753df7c1ce5d360c2365336dd',
 BOOT:'bb6d789c2d00ee36bf443eb6951f8f31491277205441bb2f2f05cb17a4de41e0',
 CACHE:'37e0ad6c0266907d1decc9aa62d8fad2a7c1251c47f8b8e75e1e98867c3888df'}
TOK=re.compile(r'\^|\{[^{}]*\}|%[0-9.+#\-]*[a-zA-Z%]|%[123](?!\d)|\u2028|\r\n|\r|\n')
def digest(p):return hashlib.sha256(p).hexdigest()
def align(n,a):return (n+a-1)//a*a
def read_asset(src,idx,key):
 r=idx[key]
 with (src/ARCH[r[1]]).open('rb') as f:
  f.seek(r[2]*2048);data=f.read(r[4])
 assert len(data)==r[4]
 if key in SHAS:assert digest(data)==SHAS[key],(hex(key),'source hash')
 return data
def histogram(b):
 q=next(q for t,q in chunk(b) if t==0x39001)
 assert len(q)==6148 and struct.unpack_from('<I',q)[0]==307
 values=list(struct.unpack_from('<3072H',q,4))
 cp='ĞğİıŞş';assert not set(map(ord,cp))&set(values[:307])
 assert values[307:313]==[0]*6
 out=bytearray(q);struct.pack_into('<I',out,0,313)
 struct.pack_into('<6H',out,4+307*2,*map(ord,cp))
 values[307:313]=list(map(ord,cp))
 return bytes(out),values[:313]
def encode(s,vals):
 out=bytearray()
 for c in s:
  x=ord(c)
  if x<128:
   assert x!=0;out.append(x);continue
  if x not in vals:raise ValueError(f'Unsupported source glyph: {c!r} U+{x:04X}')
  i=vals.index(x,128)
  if i<256:out.append(i)
  else:
   idx=next(j for j in range(128,256) if vals[j]==i//128)
   out.extend((idx,i%128+128))
 return bytes(out)
def load_tables(allow_incomplete):
 tabs={};stats=[0,0,0]
 for p in sorted((B/'ceviri').glob('*.csv')):
  name=p.stem.capitalize();tabs.setdefault(name,[])
  rows=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
  for r in rows:
   assert r['scope'] in ('original','TR')
   raw=bytes.fromhex(r['raw_hex']);h=int(r['anahtar'],16);en=r['EN'];tr=r['TR']
   if r['scope']=='original':assert en==tr
   if r['scope']=='TR' and not tr:
    assert allow_incomplete,(p.name,r['anahtar'],'untranslated')
    stats[2]+=1;tr=en
   if tr!=en:
    assert TOK.findall(en)==TOK.findall(tr),(p.name,r['anahtar'],'format tags')
    stats[1]+=1
   stats[0]+=1
   tabs[name].append((h,raw,en,tr))
 assert stats[0]==6863
 return tabs,stats
def rebuild_text(q,rows,vals,target=None):
 label,old=strings(q);assert len(old)==len(rows)
 n,t,s=struct.unpack_from('<3I',q);head=bytearray(q[:s]);pool=bytearray();offsets={}
 for i,((h,raw),(hh,src,en,tr)) in enumerate(zip(old,rows)):
  assert h==hh and raw==src
  value=raw if en==tr else encode(tr,vals)
  assert b'\0' not in value
  if value not in offsets: offsets[value]=len(pool);pool.extend(value+b'\0')
  struct.pack_into('<I',head,t+i*8+4,offsets[value])
 out=head+pool
 # Resource's following chunk must retain its alignment.
 if target is None:target=len(out)+((len(q)-len(out))%128)
 assert len(out)<=target,(label,'fixed boot cache capacity',len(out),target)
 return bytes(out)+bytes(target-len(out))
def rebuild_language(key,b,tabs,vals,hist,title):
 out=bytearray()
 for t,q in chunk(b):
  if t==0x39000:
   label,_=strings(q);n=label.capitalize()
   # Keep the cached English Global resource the exact original byte size:
   # deduplicated text pool pays for the title font's 128-byte expansion.
   target=len(q)-128 if key==GLOBAL and label=='Global' else len(q) if key==GLOBAL else None
   v=rebuild_text(q,tabs[n],vals,target)
  elif t==0x39001:v=hist
  elif t==0x30201 and q.startswith(b'font_nfs_title\0'):
   assert len(title)-len(q)-8==128
   v=title[8:]
  else:v=q
  out.extend(struct.pack('<2I',t,len(v)));out.extend(v)
 if key==GLOBAL:assert len(out)==len(b)
 return bytes(out)
def make_outputs(src,allow_incomplete=False):
 for name,expected,size in [('00MOVIES.BIN','cebd6b386a375fc377b4b5a7c17c1b9168f52fbaf98abdcb8bb91cb4d129905d',717041664),('01CARS.BIN','b8726a1da437775ae024683cdaf566e07075cc640f024dfda7713ce6ebf2c4a5',545603584)]:
  h=hashlib.sha256()
  assert (src/name).stat().st_size==size
  with (src/name).open('rb') as f:
   for data in iter(lambda:f.read(8*1024*1024),b''):h.update(data)
  assert h.hexdigest()==expected,(name,'source archive hash mismatch')
 idx=zdir(src);old={k:read_asset(src,idx,k) for k in SHAS}
 old[LZC]=read_asset(src,idx,LZC);assert unpack(old[LZC])==old[BUN]
 hist,vals=histogram(old[GLOBAL]);tab,stats=load_tables(allow_incomplete)
 bun,font,pl=patch_bundle(old[BUN],'global');boot,bootfont,bootpl=patch_bundle(old[BOOT],'boot')
 assert old[GLOBAL][222224:227464]==old[BUN][0xac300:0xad778]
 gl=rebuild_language(GLOBAL,old[GLOBAL],tab,vals,hist,font['title'])
 fe=rebuild_language(FRONTEND,old[FRONTEND],tab,vals,hist,font['title'])
 ig=rebuild_language(INGAME,old[INGAME],tab,vals,hist,font['title'])
 zl=pack(bun);assert unpack(zl)==bun
 # Cache contains a byte-identical English global at a fixed indexed location.
 cache=old[CACHE];row=struct.unpack_from('<5I',cache,16+2*20)
 assert row[:4]==(GLOBAL,0x8030,len(old[GLOBAL]),len(old[GLOBAL]))
 assert cache[row[1]:row[1]+row[3]]==old[GLOBAL]
 cacheoff=idx[CACHE][2]*2048+row[1]
 new_assets={GLOBAL:gl,FRONTEND:fe,INGAME:ig,BUN:bun,LZC:zl,BOOT:boot}
 zbytes=bytearray((src/'ZDIR.BIN').read_bytes())
 table=list(struct.iter_unpack('<6I',zbytes))
 patches=[('00MOVIES.BIN',cacheoff,gl,False,'00MOVIES.BIN.global_cache')]
 for fileidx in (0,1):
  srcp=src/ARCH[fileidx];eof=srcp.stat().st_size;assert eof%2048==0
  block=bytearray()
  for key,data in new_assets.items():
   r=idx[key]
   if r[1]!=fileidx:continue
   sector=(eof+len(block))//2048
   i=next(i for i,v in enumerate(table) if v==r)
   # Last field is build-time signature; native OpenDisculatorFile
   # constructor does not read it. Preserve it rather than invent one.
   struct.pack_into('<6I',zbytes,i*24,key,fileidx,sector,r[3]-r[2]+sector,len(data),r[5])
   block.extend(data);block.extend(bytes((-len(block))%2048))
  if block:patches.append((ARCH[fileidx],eof,bytes(block),True,ARCH[fileidx]+'.append'))
 patches.insert(0,('ZDIR.BIN',0,bytes(zbytes),False,'ZDIR.BIN'))
 print('records',stats,'font glyphs',sum(len(x) for x in pl.values())+sum(len(x) for x in bootpl.values()),'patch bytes',sum(len(x[2]) for x in patches))
 return patches,stats
def main():
 a=argparse.ArgumentParser();a.add_argument('--source',type=pathlib.Path,default=DEFAULT)
 a.add_argument('--dry-run',action='store_true');a.add_argument('--allow-incomplete',action='store_true')
 a.add_argument('--overwrite',action='store_true');args=a.parse_args()
 assert not args.allow_incomplete or args.dry_run,'Incomplete output only allowed in dry-run'
 patches,stats=make_outputs(args.source,args.allow_incomplete)
 if args.dry_run:return
 root=B/'yama/riivolution';dest=root/'RNPE69/files/NFS';xp=root/'RNPE69.xml'
 xml=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(xml,'id',game='RNPE',developer='69')
 opt=ET.SubElement(ET.SubElement(ET.SubElement(xml,'options'),'section',name='Need for Speed ProStreet'),'option',name='Türkçe (İngilizce)',id='tr',default='1')
 ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
 patch=ET.SubElement(xml,'patch',id='tr_patch')
 outputs={}
 for file,off,data,resize,name in patches:
  ET.SubElement(patch,'file',disc='/NFS/'+file,external='RNPE69/files/NFS/'+name,offset=hex(off),length=hex(len(data)),resize=str(resize).lower())
  outputs[dest/name]=data
 ET.indent(xml);outputs[xp]=ET.tostring(xml,encoding='utf-8',xml_declaration=True)
 for p,data in outputs.items():
  assert p.resolve().is_relative_to(B)
  if p.exists() and p.read_bytes()!=data and not args.overwrite:raise SystemExit('existing output differs: '+str(p))
 for p,data in outputs.items():
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
 print('Handoff',len(outputs),'files',sum(len(v) for v in outputs.values()))
if __name__=='__main__':main()
