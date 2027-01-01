"""Independent verifier of byte-range overlays and every native record."""
from pathlib import Path
import argparse,csv,struct,hashlib,collections,re,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RDSPAF/kaynak/files/wzs3eu1.afs';ID='RDSPAF';OUT=ROOT/'yama/riivolution'/ID
CTRL=re.compile(r'<PAD=[^>]*>|[\r\n\t♪\u3000]|%(?:[0-9]+\$)?[-+0#.\d]*[sdifuxXc%]')
def U(b,i,e='little'):return int.from_bytes(b[i:i+4],e)
def digest(b):return hashlib.sha256(b).hexdigest()
def csvrows(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def slots(raw,e='little'):
 n=U(raw,0,e);assert n<=4096;off=[U(raw,i*4+4,e) for i in range(n)]+[len(raw)];assert 4+4*n<=off[0] and all(a<=b<=len(raw) for a,b in zip(off,off[1:]));return off,[raw[a:b] for a,b in zip(off,off[1:])]
def text(q):
 assert q[:2]==b'\xff\xfe' and len(q)%2==0;s=q[2:].decode('utf-16le').rstrip('\0');assert '\0' not in s and q[2+len(s.encode('utf-16le')):]==bytes(len(q)-2-len(s.encode('utf-16le')));return s

def font(f):
 assert f[:8]==b'Fnt5WII ';off,n=U(f,20,'big'),U(f,24,'big');w,h=2**f[105],2**f[104];rows=[tuple(struct.unpack_from('>H4B',f,off+6*i)) for i in range(n)];assert off==0x4a0+w*h//2 and all(a[0]<=b[0] for a,b in zip(rows,rows[1:]));return off,n,w,h,rows

def verify_font(a,b):
 O,N,w,h,old=font(a);Q,M,w2,h2,new=font(b);assert (O,N,w,h,Q,M,w2,h2)==(O,208,512,128,O,213,512,128);assert len(b)==len(a)+64
 delta=collections.Counter(new)-collections.Counter(old);assert len(delta)==5 and all(v==1 for v in delta.values()) and {chr(r[0]) for r in delta}==set('Ğİğış') and collections.Counter(old)<=collections.Counter(new)
 assert {ord(c) for c in 'ÇĞİÖŞÜçğıöşü'}<={x[0] for x in new};assert all(x[2]&1 for x in delta)
 allowed={(x*4+i,y*4+j) for _,x,m,y,v in delta for i in range(20) for j in range(20)};assert len(allowed)==5*400
 assert not allowed.intersection({(x*4+i,y*4+j) for _,x,m,y,v in old if m&1 for i in range(20) for j in range(20)})
 def nib(data,x,y):
  i=0xa0+32*((y//8)*(w//8)+x//8)+(y%8)*4+x%8//2;return (data[i]>>(4 if x%2==0 else 0))&15
 for y in range(h):
  for x in range(w):
   v,c=nib(a,x,y),nib(b,x,y)
   if (x,y) in allowed:assert v<4 and (v&3)==(c&3)
   else:assert v==c
 for _,x,m,y,ht in delta:assert any(nib(b,x*4+i,y*4+j)>>2 for i in range(20) for j in range(20))
 assert a[:24]==b[:24] and a[28:0xa0]==b[28:0xa0] and a[0xa0+w*h//2:O]==b[0xa0+w*h//2:Q] and not any(b[Q+M*6:]);return len(delta)

def verify_text_slots(orig,patched,rows,mode):
 ao,aa=slots(orig,mode);bo,bb=slots(patched,mode);assert ao==bo and orig[:ao[0]]==patched[:bo[0]];seen=set()
 for i,(a,b) in enumerate(zip(aa,bb)):
  if i not in rows:assert a==b;continue
  r=rows[i];assert digest(a)==r['sha256'] and text(a)==r['EN'] and text(b)==r['TR'] and CTRL.findall(r['EN'])==CTRL.findall(r['TR']);assert b== (b'\xff\xfe'+r['TR'].encode('utf-16le')+b'\0\0').ljust(len(a),b'\0');seen.add(i)
 assert seen==set(rows);return sum(r['EN']!=r['TR'] for r in rows.values())

def verify_skill(source,f,ee,result,patches):
 # Re-parse original big-endian 252-member PAKs independently.
 pattern=re.compile(r'(!F(?:&\d{3})?(?:[$%]\d|\*\d{3}))(.*)');rows=[]
 for path in sorted((ROOT/'ceviri').glob('skill.csv')):rows.extend(csvrows(path))
 lookup={v['EN']:v for v in rows};assert len(rows)==len(lookup)==518
 native=collections.OrderedDict();fall=collections.Counter();count=changed=0;curkeys=set()
 for i,(o,z) in enumerate(ee[:-1]):
  if i<2063:continue
  f.seek(o);n=int.from_bytes(f.read(4),'big')
  if n!=252:continue
  q=f.read(n*4);off=[U(q,j*4,'big') for j in range(n)]+[z]
  if not all(a<=b<=z for a,b in zip(off,off[1:])):continue
  f.seek(o+off[44]);orig=f.read(off[47]-off[44]);begin=off[44];a=off[45]-begin;b=off[46]-begin
  if orig[:2]!=b'\xff\xfe' or orig[b:b+2]!=b'\xff\xfe':continue
  rel=f'files/afs1/skill_{i:04}.bin';new=result.get(rel,orig);assert len(new)==len(orig) and new[a:b]==orig[a:b]
  if rel in result:assert orig!=new and patches[rel]==('/wzs3eu1.afs',o+begin,len(new));curkeys.add(rel)
  for j,aa,bb in [(44,orig[:a],new[:a]),(46,orig[b:],new[b:])]:
   src=text(aa);dst=text(bb);ss=src.split('\n');dd=dst.split('\n');assert len(ss)==len(dd);translated=[];positive=[]
   for k,line in enumerate(ss):
    m=pattern.fullmatch(line)
    if m:
     prefix,en=m.groups();r=native.setdefault(en,[i,j,0]);r[2]+=1;tr=lookup[en]['TR'];assert tr;translated.append(prefix+tr)
     delta=len(tr.encode('utf-16le'))-len(en.encode('utf-16le'))
     if delta>0:positive.append((delta,k,en,prefix))
    else:translated.append(line);assert line==dd[k]
   full='\n'.join(translated);need=len(full.encode('utf-16le'))+4
   for delta,k,en,prefix in sorted(positive,reverse=True):
    if need<=len(aa):break
    translated[k]=prefix+en;need-=delta;fall[en]+=1
   assert dst=='\n'.join(translated) and len(bb)==len(aa) and need<=len(aa);count+=1;changed+=aa!=bb
 assert len(native)==518 and count==1396 and sum(v[2] for v in native.values())==134072 and curkeys=={k for k in result if k.startswith('files/afs1/skill_')}
 for j,((en,v),r) in enumerate(zip(native.items(),rows)):assert r['EN']==en and int(r['id'])==j and tuple(map(int,[r['member'],r['record'],r['occ']]))==tuple(v)
 print(f'SKILL HATA 0: {count} English command records, {changed} changed; 518 unique labels/134072 occurrences, {sum(fall.values())} compact-slot fallback label occurrences. Spanish records, control commands and unrelated assets unchanged.')
 return dict(records=count,changed=changed,labels=len(native),fallback=sum(fall.values()))

def verify_payload(source,result,patches,reviewed_only=False):
 assert set(result)==set(patches);f=source.open('rb');header=f.read(32768);assert header[:4]==b'AFS\0' and U(header,4)==4039
 ee=[(U(header,8+8*i),U(header,12+8*i)) for i in range(4040)];assert ee[0][0]==32768
 h=result['files/afs1/header.bin'];r=result['files/afs1/resident.bin'];o,z=ee[42];assert U(h,12+42*8)==len(r)==z+64 and o+len(r)<=ee[43][0]
 assert patches['files/afs1/header.bin']==('/wzs3eu1.afs',0,len(header)) and patches['files/afs1/resident.bin']==('/wzs3eu1.afs',o,len(r));f.seek(o);old=f.read(z);oa,a=slots(old);ob,b=slots(r);assert len(a)==len(b)==53 and old[:4]==r[:4] and old[4+53*4:oa[0]]==r[4+53*4:ob[0]]
 gl=verify_font(a[0],b[0]);warn={int(v['index']):v for v in csvrows(ROOT/'ceviri/resident.csv')};assert set(warn)==set(range(8,17));
 for i,(aa,bb) in enumerate(zip(a[1:],b[1:]),1):
  if i in warn:
   v=warn[i];assert digest(aa)==v['sha256'] and text(aa)==v['EN'] and text(bb)==v['TR'] and CTRL.findall(v['EN'])==CTRL.findall(v['TR']);assert len(aa)==len(bb)
  else:assert aa==bb
 for i in range(1,len(oa)):assert ob[i]==oa[i]+64
 o,z=ee[43];f.seek(o);raw=f.read(z);t=result['files/afs1/battle.bin'];br={int(v['index']):v for v in csvrows(ROOT/'ceviri/battle.csv')};assert len(br)==190;from gfx_dogrula import verify_battle_graphics;bc=verify_text_slots(raw,verify_battle_graphics(ROOT,raw,t),br,'little');assert bc==58 and patches['files/afs1/battle.bin']==('/wzs3eu1.afs',o,z)
 from gfx_dogrula import verify_boot
 off,z=verify_boot(ROOT,source.with_name('wzs3eu0.afs'),result['files/afs0/boot.bin']);assert patches['files/afs0/boot.bin']==('/wzs3eu0.afs',off,z)
 from menu_all_dogrula import verify_all
 expected_sizes,menu_stats=verify_all(ROOT,source,result,patches,reviewed_only)
 expect_head=bytearray(header);struct.pack_into('<I',expect_head,12+42*8,len(r))
 for m,size in expected_sizes.items():struct.pack_into('<I',expect_head,12+8*m,size)
 assert h==expect_head
 translations={};ordered=[]
 for path in sorted((ROOT/'ceviri').glob('metin.csv')):ordered.extend(csvrows(path))
 for j,v in enumerate(ordered):assert int(v['id'])==j and v['EN'] not in translations and (reviewed_only or v['TR']);translations[v['EN']]=v
 ct=collections.OrderedDict();physical=changes=0
 for i in range(655,705):
  o,z=ee[i];f.seek(o);raw=f.read(z);rel=f'files/afs1/text_{i:04}.bin';q=result.get(rel,raw);assert len(q)==z;ao,a=slots(raw);bo,b=slots(q);assert ao==bo and raw[:ao[0]]==q[:bo[0]] and len(a)==300
  if rel in result:assert patches[rel]==('/wzs3eu1.afs',o,z) and raw!=q
  for j,(aa,bb) in enumerate(zip(a,b)):
   en=text(aa);tr=text(bb)
   if not en:assert aa==bb;continue
   v=translations[en];assert tr==(v['TR'] or v['EN']) and CTRL.findall(tr)==CTRL.findall(en) and len(tr.encode('utf-16le'))<=len(aa)-4
   c=ct.setdefault(en,[i,j,0,(len(aa)-4)//2]);c[2]+=1;c[3]=min(c[3],(len(aa)-4)//2);physical+=1;changes+=en!=tr
 assert len(ct)==len(ordered)==3548 and physical==4876
 for (en,meta),v in zip(ct.items(),ordered):assert v['EN']==en and tuple(map(int,[v['member'],v['record'],v['count'],v['max_chars']]))==tuple(meta)
 skills=verify_skill(source,f,ee,result,patches)
 from home_dogrula import verify_home
 home={('/'+k):b for k,b in result.items() if k.startswith('files/HomeButton2/')};hs=verify_home(ROOT,source.parents[1],home)
 fst=(source.parents[1]/'sys/fst.bin').read_bytes();n=U(fst,8,'big');st=12*n;paths={};dirs=[('',n)]
 for i in range(1,n):
  while i>=dirs[-1][1]:dirs.pop()
  v,a,z=struct.unpack_from('>III',fst,12*i);s=st+(v&0xffffff);name=fst[s:fst.index(0,s)].decode('ascii');path=dirs[-1][0]+'/'+name
  if v>>24:dirs.append((path,z))
  else:paths[path]=z
 assert paths['/wzs3eu1.afs']==source.stat().st_size and paths['/wzs3eu0.afs']==source.with_name('wzs3eu0.afs').stat().st_size
 regions=collections.defaultdict(list)
 for rel,(disc,o,z) in patches.items():
  assert disc in paths
  if o is not None:assert o%32==z%32==0 and len(result[rel])==z and 0<=o<o+z<=paths[disc];regions[disc].append((o,o+z))
  else:assert rel.startswith('files/HomeButton2/')
 for spans in regions.values():assert all(a[1]<=b[0] for a,b in zip(sorted(spans),sorted(spans)[1:]))
 print(f'AFS HATA 0: {physical} dialogue rows, {changes} changed, 58 battle texts, 9 controller warnings, 5 genuine dual-plane font glyphs; source AFS other ranges unchanged.')
 return {'physical':physical,'reviewed':sum(bool(v['TR']) for v in ordered),'untouched_unreviewed':sum(not v['TR'] for v in ordered),'changed':changes,'battle':bc,'resident':len(warn),'new_glyphs':gl,'home':hs,'skills':skills,'menu':menu_stats,'files':len(result)}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--reviewed-only',action='store_true');args=ap.parse_args();xml=ET.parse(OUT.parent/(ID+'.xml')).getroot();assert xml.tag=='wiidisc' and xml.find('id').attrib['game']==ID[:4];result={};patches={}
 for v in xml.findall('./patch/file'):
  rel=v.attrib['external'].removeprefix(ID+'/');assert rel not in result;result[rel]=(OUT/rel).read_bytes();o=int(v.attrib['offset'],0) if 'offset' in v.attrib else None;z=int(v.attrib['length'],0) if 'length' in v.attrib else None;assert (o is None)==(z is None) and (o is None or v.attrib['resize']=='false');patches[rel]=(v.attrib['disc'],o,z)
 assert set(result)=={p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()};print(verify_payload(args.source,result,patches,args.reviewed_only))
if __name__=='__main__':main()
