"""Independent all-bank menu verifier, matching original BPE blocks, text records and native GX pixels."""
import csv,struct,re,collections,hashlib
from gfx_dogrula import independent_bpe,big_slots,U
CTRL=re.compile(r'<PAD=[^>]*>|[\r\n\t⇒\[\]<>★・●∞\u3000†‡＋／ＡＢＬＲ１２３□△○×↑↓←→振縦本下♂♀]')
def digest(b):return hashlib.sha256(b).hexdigest()
def read(root,pattern):
 out=[]
 for f in sorted((root/'ceviri').glob(pattern)):out.extend(csv.DictReader(f.open(encoding='utf-8-sig',newline='')))
 return out
def is_dbt(b):
 if len(b)<128:return False
 n,t=U(b,0),U(b,4)
 if not (0<n<=1000 and t==8 and 32+96*n<=len(b)):return False
 valid=0
 for i in range(n):
  a=32+96*i;po,pa,sz,pz=struct.unpack_from('>IIII',b,a);po*=4;pa*=4
  if not sz:continue
  h,w,pf,fmt=b[a+40:a+44]
  if not (0<h<=10 and 0<w<=10 and fmt in (0,1,2,3,4,5,6,8,9,10,14) and po>=32+96*n and po+sz<=len(b) and (not pa or pa+pz<=len(b))):return False
  valid+=1
 return valid>0
def discover(b,path=(),depth=0):
 if depth>5 or len(b)<8 or b[:2]==b'\xff\xfe' or is_dbt(b):return
 try:o=big_slots(b)
 except Exception:return
 non=[b[a:z] for a,z in zip(o,o[1:]) if z>a]
 if non and all(x[:2]==b'\xff\xfe' for x in non):
  yield '.'.join(map(str,path));return
 for i,(a,z) in enumerate(zip(o,o[1:])):
  if z>a:yield from discover(b[a:z],path+(i,),depth+1)
def follow(b,path):
 base=0
 for i in map(int,path.split('.')):
  o=big_slots(b);a,z=o[i:i+2];base+=a;b=b[a:z]
 return base,b
def verify_text_leaf(old,new,r,lookup,allmeta,canonical,reviewed_only):
 assert digest(old)==r['sha256'] and len(old)==len(new)
 off=big_slots(old);assert off==big_slots(new) and len(off)-1==int(r['slots']) and old[:off[0]]==new[:off[0]]
 n=c=e=0;m=int(r['member']);child=int(r['child']);path=r['bank_path']
 for j,(a,z) in enumerate(zip(off,off[1:])):
  aa=old[a:z];bb=new[a:z]
  if not aa:assert aa==bb;e+=1;continue
  assert aa[:2]==bb[:2]==b'\xff\xfe' and len(aa)%2==0
  en=aa[2:].decode('utf-16le').rstrip('\0');tr=bb[2:].decode('utf-16le').rstrip('\0');assert '\0' not in en+tr
  if not en:assert aa==bb;e+=1;continue
  v=lookup[en];assert v['TR'] or reviewed_only;target=v['TR'] or en
  assert tr==target and CTRL.findall(en)==CTRL.findall(tr) and len(target.encode('utf-16le'))//2<=len(aa)//2-2
  assert bb==(b'\xff\xfe'+target.encode('utf-16le')+b'\0\0').ljust(len(aa),b'\0')
  meta=allmeta.setdefault(en,[m,child,path,j,0,len(aa)//2-2]);meta[4]+=1;meta[5]=min(meta[5],len(aa)//2-2)
  if m==477 and path=='13' or m==478 and path=='9' or m==480:
   v=canonical.setdefault(en,[m,int(path),j,0,len(aa)//2-2]);v[3]+=1;v[4]=min(v[4],len(aa)//2-2)
  n+=1;c+=tr!=en
 assert n==int(r['nonempty'])
 return n,c,e
def verify_graphic_slot(old,new,labels):
 assert U(old,4)==8;rev=bytearray(new);g=collections.defaultdict(list);changed=0
 for r in labels:g[int(r['texture'])].append(r)
 for k,rs in g.items():
  q=32+k*96;assert k<U(old,0)
  po,pa,size,ps=struct.unpack_from('>IIII',old,q);po*=4;pa*=4
  h,w,pf,fmt=old[q+40:q+44];w=2**w;h=2**h
  assert fmt in (8,9) and pf==0 and size==w*h//(2 if fmt==8 else 1) and old[pa:pa+ps]==new[pa:pa+ps]
  rects=[tuple(int(r[k]) for k in ('x0','y0','x1','y1')) for r in rs];hits=[0]*len(rs)
  assert all(digest(old)==r['sha256'] for r in rs) and all(0<=x<X<=w and 0<=y<Y<=h for x,y,X,Y in rects)
  idx=0;tw,th=8,8 if fmt==8 else 4
  for ty in range(0,h,th):
   for tx in range(0,w,tw):
    for y in range(ty,ty+th):
     for x in range(tx,tx+tw):
      i=po+idx//2 if fmt==8 else po+idx;shift=4 if idx%2==0 else 0
      v=(old[i]>>shift)&15 if fmt==8 else old[i];nv=(new[i]>>shift)&15 if fmt==8 else new[i];idx+=1
      if v==nv:continue
      hit=[j for j,(x0,y0,x1,y1) in enumerate(rects) if x0<=x<x1 and y0<=y<y1];assert len(hit)==1;hits[hit[0]]+=1;changed+=1
  assert all(hits);rev[po:po+size]=old[po:po+size]
 assert rev==old
 return len(g),changed
def unpack(raw):return b''.join(x[1] for x in independent_bpe(raw)[0])
def route(m):
 if m==475:return 'files/afs1/boot_help_0475.bin'
 if m in (477,478,480):return f'files/afs1/menu_text_{m:04}.bin'
 return f'files/afs1/menu_{m:04}.bin'
def verify_all(root,source,result,patches,reviewed_only=False):
 canon=read(root,'menu_text.csv');extras=read(root,'menu_extra_text.csv');assert len(canon)==1810 and len(extras)==1504
 lookup={r['EN']:r for r in canon+extras};assert len(lookup)==3314
 manifest=read(root,'menu_banks.csv');grows=read(root,'grafik_menu.csv');assert len(manifest)==212 and len(grows)==658
 bgroup=collections.defaultdict(lambda:collections.defaultdict(list));ggroup=collections.defaultdict(lambda:collections.defaultdict(lambda:collections.defaultdict(list)))
 for r in manifest:bgroup[int(r['member'])][int(r['child'])].append(r)
 for r in grows:ggroup[int(r['member'])][int(r['child'])][int(r['slot'])].append(r)
 h=source.open('rb');src_head=h.read(32768);newhead=result['files/afs1/header.bin'];expected={};allmeta=collections.OrderedDict();canonical=collections.OrderedDict()
 f0=source.with_name('wzs3eu0.afs').open('rb');f0.seek(8+4*8);a,z=struct.unpack('<II',f0.read(8));f0.seek(a);oldboot=unpack(f0.read(z));newboot=unpack(result['files/afs0/boot.bin']);bo=big_slots(oldboot);assert bo==big_slots(newboot)
 physical=changed=empty=labels=tiles=pixels=blocks_changed=bootcount=0;seen_files=set();moved=0
 for m in sorted(set(bgroup)|set(ggroup)|{475}):
  o,z=struct.unpack_from('<II',src_head,8+8*m);oo,size=struct.unpack_from('<II',newhead,8+8*m);assert o==oo and size>=z and size%16==0
  rel=route(m);h.seek(o);orig=h.read(z);new=result.get(rel,orig);pad=(-size)%32
  if rel in result:
   seen_files.add(rel);assert len(new)==size+pad and patches[rel]==('/wzs3eu1.afs',o,size+pad)
   assert o+size+pad<=struct.unpack_from('<I',src_head,8+8*(m+1))[0]
   h.seek(o+z);gap=h.read(size+pad-z);assert not any(gap) and (new[size:]==gap[-pad:] if pad else len(new)==size)
   expected[m]=size
  else:assert size==z
  new=new[:size]
  direct=-1 in bgroup[m] or -1 in ggroup[m]
  if direct:pairs=[(-1,orig,new)]
  else:
   oo=big_slots(orig);nn=big_slots(new);assert len(oo)==len(nn) and oo[0]==nn[0] and orig[:4]==new[:4] and orig[4+4*(len(oo)-1):oo[0]]==new[4+4*(len(nn)-1):nn[0]]
   if oo!=nn:
    assert all(x%32==0 for x in nn[:-1]);moved+=1
   pairs=[(i,orig[a:z],new[b:d]) for i,((a,z),(b,d)) in enumerate(zip(zip(oo,oo[1:]),zip(nn,nn[1:])))]
  for child,raw,rawnew in pairs:
   br=bgroup[m][child];gr=ggroup[m][child];dup=m==475 and child==0
   if not(br or gr or dup):
    assert raw==rawnew and not list(discover(unpack(raw)))
    continue
   ob,oe=independent_bpe(raw);nb,ne=independent_bpe(rawnew);assert len(ob)==len(nb)
   assert all(len(x[1])==len(y[1]) and (x[0]==y[0] if x[1]==y[1] else x[0]!=y[0]) for x,y in zip(ob,nb))
   blocks_changed+=sum(x[1]!=y[1] for x,y in zip(ob,nb))
   if raw!=rawnew:assert not any(rawnew[ne:])
   old=b''.join(x[1] for x in ob);newb=b''.join(x[1] for x in nb);assert len(old)==len(newb)
   # Independently enumerate every BOM text bank, even those not translated yet.
   assert list(discover(old))==[r['bank_path'] for r in br],(m,child,list(discover(old)),[r['bank_path'] for r in br])
   rev=bytearray(newb)
   for r in br:
    a,x=follow(old,r['bank_path']);b,y=follow(newb,r['bank_path']);assert a==b
    n,c,e=verify_text_leaf(x,y,r,lookup,allmeta,canonical,reviewed_only);physical+=n;changed+=c;empty+=e;rev[a:a+len(x)]=x
   off=big_slots(old);no=big_slots(newb);assert off==no
   for s,rs in gr.items():
    a,z=off[s:s+2];t,px=verify_graphic_slot(old[a:z],newb[a:z],rs);labels+=len(rs);tiles+=t;pixels+=px;rev[a:z]=old[a:z]
   if dup:
    for i in (1,2,3):
     a,z=off[i:i+2];u,v=bo[i-1:i+1];assert old[a:z]==oldboot[u:v] and newb[a:z]==newboot[u:v];rev[a:z]=old[a:z];bootcount+=1
   assert rev==old,(m,child)
 # Member 479 is a non-text SaveLoad binary in the English group.
 a,z=struct.unpack_from('<II',src_head,8+8*479);h.seek(a);assert not list(discover(unpack(h.read(z))))
 assert physical==31989 and len(allmeta)==3314 and len(canonical)==1810 and labels==len(grows) and bootcount==3
 for i,((en,meta),r) in enumerate(zip(canonical.items(),canon)):
  assert int(r['id'])==i and r['EN']==en and [int(r[k]) for k in ('member','bank','record','count','max_chars')]==meta
 new_unique=[(en,meta) for en,meta in allmeta.items() if en not in canonical]
 assert len(new_unique)==len(extras)==1504
 for i,((en,meta),r) in enumerate(zip(new_unique,extras)):
  assert r['EN']==en and int(r['id'])==i and [int(r['member']),int(r['child']),r['bank_path'],int(r['record']),int(r['count']),int(r['max_chars'])]==meta
 assert seen_files=={r for r in result if re.fullmatch(r'files/afs1/(?:menu_(?:text_)?\d{4}|boot_help_0475)\.bin',r)}
 print(f'ALL MENU HATA 0: {len(allmeta)} unique/{physical} physical native text records, {changed} changed, {empty} empty; {labels} graphic labels/{tiles} textures/{pixels} indices, {bootcount} duplicate warning DBTs, {blocks_changed} BPE blocks, {moved} relocated wrapper tables, all nontext/languages exact.')
 return expected,dict(unique=len(allmeta),physical=physical,changed=changed,empty=empty,graphics=labels,tiles=tiles,pixels=pixels,blocks=blocks_changed,moved=moved)
