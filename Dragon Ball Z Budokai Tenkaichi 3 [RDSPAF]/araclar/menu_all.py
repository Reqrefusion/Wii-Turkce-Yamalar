"""English native menu bank overlays: all 212 text banks, graphical atlases, duplicate warning screens."""
import csv,struct,collections,hashlib,re
from pathlib import Path
from gfx_boot import pak
from gfx_menu import paint
from bpe_native import compress,blocks
from menu_text import source_records,translations
CTRL=re.compile(r'<PAD=[^>]*>|[\r\n\t⇒\[\]<>★・●∞\u3000†‡＋／ＡＢＬＲ１２３□△○×↑↓←→振縦本下♂♀]')
def B(b):return b''.join(r for _,r,_,_ in blocks(b))
def load(root,source,partial=True):
 canonical=translations(root,source_records(source)[1],False)[0];rows=[]
 for p in sorted((root/'ceviri').glob('menu_extra_text.csv')):rows.extend(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
 assert len(rows)==1504 and all(r['EN'] not in canonical for r in rows)
 for i,r in enumerate(rows):
  assert int(r['id'])==i and (partial or r['TR']);tr=r['TR'] or r['EN']
  assert len(tr.encode('utf-16le'))//2<=int(r['max_chars']) and CTRL.findall(tr)==CTRL.findall(r['EN']),(i,repr(r['EN']),repr(tr),CTRL.findall(r['EN']),CTRL.findall(tr))
  canonical[r['EN']]=tr
 return canonical
def patch_leaf(raw,tr):
 out=bytearray(raw);count=0;changed=0
 for i,o,b in pak(raw):
  if not b:continue
  assert b[:2]==b'\xff\xfe';en=b[2:].decode('utf-16le').rstrip('\0');assert '\0' not in en
  if not en:continue
  target=tr[en];q=b'\xff\xfe'+target.encode('utf-16le')+b'\0\0';assert len(q)<=len(b)
  out[o:o+len(b)]=q.ljust(len(b),b'\0');count+=1;changed+=target!=en
 return bytes(out),count,changed
def patch_text(bank,rows,tr):
 out=bytearray(bank);n=c=0
 for r in rows:
  o=0;q=bank
  for j in map(int,r['bank_path'].split('.')):
   _,u,v=pak(q)[j];o+=u;q=v
  assert hashlib.sha256(q).hexdigest()==r['sha256']
  new,k,ch=patch_leaf(q,tr);assert k==int(r['nonempty']) and len(new)==len(q);out[o:o+len(q)]=new;n+=k;c+=ch
 return bytes(out),n,c
def patch_graphics(bank,rows):
 out=bytearray(bank);g=collections.defaultdict(list)
 for r in rows:g[r[2]].append(r)
 for s,a,q in pak(bank):
  if s not in g:continue
  b=bytearray(q);assert all(r[-1]==hashlib.sha256(q).hexdigest() for r in g[s])
  for r in g[s]:paint(b,r)
  out[a:a+len(q)]=b
 return bytes(out)
def patch_duplicate(bank,boot_old,boot_new):
 out=bytearray(bank)
 for i in range(3):
  s,a,q=pak(bank)[i+1];assert q==boot_old[i][2];out[a:a+len(q)]=boot_new[i][2]
 return bytes(out)
def make_member(m,raw,graphics,banks,tr,boot_old,boot_new):
 direct=any(r[1]==-1 for r in graphics) or any(int(r['child'])==-1 for r in banks)
 if direct:children=[(-1,0,raw)]
 else:children=pak(raw)
 changed={};n=c=0;oldlen={};childout={}
 for j,a,q in children:
  g=[r for r in graphics if r[1]==j];ts=[r for r in banks if int(r['child'])==j]
  if not(g or ts or (m==475 and j==0)):continue
  old=B(q);bank=old
  if g:bank=patch_graphics(bank,g)
  if ts:
   bank,k,ch=patch_text(bank,ts,tr);n+=k;c+=ch
  if m==475 and j==0:bank=patch_duplicate(bank,boot_old,boot_new)
  if bank==old:continue
  enc=compress(q,bank);changed[j]=enc;oldlen[j]=len(q)
 if not changed:return raw,n,c,False
 if direct:
  return changed[-1].ljust(max(len(raw),(len(changed[-1])+15)//16*16),b'\0'),n,c,True
 # For wrapped BPE, preserve original offsets if all children fit. Otherwise repack only within known capacity.
 if all(len(v)<=oldlen[j] for j,v in changed.items()):
  out=bytearray(raw)
  for j,a,q in children:
   if j in changed:out[a:a+len(q)]=changed[j].ljust(len(q),b'\0')
  return bytes(out),n,c,False
 header=bytearray(raw[:children[0][1]]);total=len(header)
 for j,a,q in children:
  if j in changed:childout[j]=changed[j].ljust((len(changed[j])+31)//32*32,b'\0')
  else:childout[j]=q
  total+=len(childout[j])
 # Reuse savings from other changed children first. Preserve all original unchanged child bytes.
 if total<len(raw):
  j=next(iter(changed));childout[j]+=bytes(len(raw)-total);total=len(raw)
 out=bytearray(header)
 for j,a,q in children:
  struct.pack_into('>I',out,4+4*j,len(out));out.extend(childout[j])
 assert len(out)==total
 return bytes(out),n,c,True
def groups(root):
 gr=collections.defaultdict(list);br=collections.defaultdict(list)
 for r in csv.DictReader((root/'ceviri/grafik_menu.csv').open(encoding='utf-8-sig',newline='')):
  row=[int(r[k]) if k in ('member','child','slot','texture','x0','y0','x1','y1') else r[k] for k in ('member','child','slot','texture','x0','y0','x1','y1','EN','TR','style','sha256')];gr[row[0]].append(row)
 for r in csv.DictReader((root/'ceviri/menu_banks.csv').open(encoding='utf8',newline='')):br[int(r['member'])].append(r)
 return gr,br

def route(m):
 if m==475:return 'files/afs1/boot_help_0475.bin'
 if m in (477,478,480):return f'files/afs1/menu_text_{m:04}.bin'
 return f'files/afs1/menu_{m:04}.bin'
def prepare(root,source,boot,reviewed_only=False):
 tr=load(root,source,reviewed_only);gr,br=groups(root);result={};patches={};sizes={};physical=changed=0
 assert len(tr)==3314 and sum(len(x) for x in br.values())==212
 with source.with_name('wzs3eu0.afs').open('rb') as f0:
  f0.seek(8+4*8);a,z=struct.unpack('<II',f0.read(8));f0.seek(a);boot_old=pak(B(f0.read(z)))
 boot_new=pak(B(boot))
 with source.open('rb') as f:
  assert f.read(4)==b'AFS\0'
  for m in sorted(set(gr)|set(br)|{475}):
   f.seek(8+8*m);o,z=struct.unpack('<II',f.read(8));nxt=struct.unpack('<I',f.read(4))[0]
   f.seek(o);raw=f.read(z);q,n,c,moved=make_member(m,raw,gr[m],br[m],tr,boot_old,boot_new);physical+=n;changed+=c
   if q==raw:continue
   size=len(q);pad=(-size)%32;assert size>=z and size%16==0 and o+size+pad<=nxt,(m,size,z,nxt-o)
   f.seek(o+z);gap=f.read(size+pad-z);assert not any(gap);q+=gap[-pad:] if pad else b''
   rel=route(m);result[rel]=q;patches[rel]=('/wzs3eu1.afs',o,len(q));sizes[m]=size
 print('ALL MENU NATIVE',len(tr),'unique',physical,'physical',changed,'changed','members',len(sizes));assert physical==31989
 return result,patches,sizes
