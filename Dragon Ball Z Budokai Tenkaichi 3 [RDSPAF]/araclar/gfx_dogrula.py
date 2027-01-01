"""Independent native texture overlay verifier; geometry, palettes and untouched pixels exact."""
import csv,collections,hashlib,struct
def U(b,i):return int.from_bytes(b[i:i+4],'big')
def verify_battle_graphics(root,orig,new):
 rs=list(csv.DictReader((root/'ceviri/grafik_battle.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rs)==22 and all(r['EN'] and r['TR'] and r['EN']!=r['TR'] for r in rs)
 n=int.from_bytes(orig[:4],'little');off=[int.from_bytes(orig[i*4+4:i*4+8],'little') for i in range(n)]+[len(orig)]
 assert len(orig)==len(new) and orig[:off[0]]==new[:off[0]];groups=collections.defaultdict(lambda:collections.defaultdict(list))
 for r in rs:groups[int(r['slot'])][int(r['texture'])].append(r)
 reverted=bytearray(new);changed=0
 for j,tex in groups.items():
  a,z=off[j:j+2];aa=orig[a:z];bb=new[a:z];n,t=struct.unpack_from('>II',aa);assert 0<n and t==8
  audit=bytearray(bb)
  for k,labels in tex.items():
   q=32+k*96;px=U(aa,q)*4;pal=U(aa,q+4)*4;sz=U(aa,q+8);palbytes=U(aa,q+12);h,w,pf,fmt=aa[q+40:q+44];w=2**w;h=2**h
   assert k<n and fmt in (8,9) and pf==0 and sz==w*h//(2 if fmt==8 else 1) and aa[pal:pal+palbytes]==bb[pal:pal+palbytes]
   rects=[tuple(int(r[x]) for x in ('x0','y0','x1','y1')) for r in labels];counts=[0]*len(rects);assert all(r['sha256']==hashlib.sha256(aa).hexdigest() for r in labels)
   tw,th=8,8 if fmt==8 else 4;idx=0
   for ty in range(0,h,th):
    for tx in range(0,w,tw):
     for y in range(ty,ty+th):
      for x in range(tx,tx+tw):
       i=px+idx//2 if fmt==8 else px+idx;shift=4 if idx%2==0 else 0
       v=(aa[i]>>shift)&15 if fmt==8 else aa[i];nv=(bb[i]>>shift)&15 if fmt==8 else bb[i];idx+=1
       if v==nv:continue
       rr=[z for z,(x0,y0,x1,y1) in enumerate(rects) if x0<=x<x1 and y0<=y<y1];assert len(rr)==1;counts[rr[0]]+=1;changed+=1
   assert all(v>0 for v in counts)
   audit[px:px+sz]=aa[px:px+sz]
  assert audit==aa;reverted[a:z]=aa
 print(f'GRAFIK HATA 0: {len(rs)} battle labels, {sum(map(len,groups.values()))} native textures, {len(groups)} slots, {changed} modified pixel indices; dual palettes, nontext and outside label rects exact.')
 return bytes(reverted)

def independent_bpe(b):
 n,l=struct.unpack_from('>II',b);end=8+l;assert end<=len(b);p=8;total=0;parts=[]
 while p<end:
  start=p;pairs={};i=0
  while i<256:
   d=b[p];p+=1
   if d>=128:i+=d-127;d=0
   if i==256:break
   for k in range(d+1):
    j=b[p];p+=1
    if j!=i:pairs[i]=(j,b[p]);p+=1
    i+=1
  count=int.from_bytes(b[p:p+2],'big');p+=2;compressed=b[p:p+count];p+=count
  raw=bytearray()
  for c in compressed:
   stack=[c];steps=0
   while stack:
    v=stack.pop();steps+=1;assert steps<=2*n
    if v in pairs:stack.extend(reversed(pairs[v]))
    else:raw.append(v)
  total+=len(raw);parts.append((b[start:p],bytes(raw)))
 assert p==end and total==n
 return parts,end
def verify_boot(root,source,patched):
 r=list(csv.DictReader((root/'ceviri/grafik_boot.csv').open(encoding='utf-8-sig',newline='')));assert len(r)==5
 raw=source.read_bytes();assert raw[:4]==b'AFS\0';off,z=struct.unpack_from('<II',raw,8+4*8);assert len(patched)==z;orig=raw[off:off+z]
 a,ae=independent_bpe(orig);b,be=independent_bpe(patched);assert len(a)==len(b) and not any(patched[be:]) and be<=z
 assert all(len(q[1])==len(w[1]) and (q[0]==w[0] if q[1]==w[1] else q[0]!=w[0]) for q,w in zip(a,b))
 aa=b''.join(q[1] for q in a);bb=b''.join(q[1] for q in b);assert len(aa)==len(bb);n=U(aa,0);assert n==3
 ofs=[U(aa,4+4*i) for i in range(n)]+[len(aa)];assert aa[:ofs[0]]==bb[:ofs[0]]
 changed=0;tilecount=0
 for i,(x,z) in enumerate(zip(ofs,ofs[1:])):
  old=aa[x:z];new=bb[x:z];rest=bytearray(new);assert U(old,0)==8 and U(old,4)==8
  rr=[q for q in r if int(q['screen'])==i];rects=[tuple(int(q[k]) for k in ('x0','y0','x1','y1')) for q in rr];counts=[0]*len(rr);assert all(q['sha256']==hashlib.sha256(old).hexdigest() and q['TR'] and q['TR']!=q['EN'] for q in rr)
  for k in range(8):
   offd=32+96*k;po=U(old,offd)*4;pa=U(old,offd+4)*4;sz=U(old,offd+8);pz=U(old,offd+12);h,w,pf,fmt=old[offd+40:offd+44];w=2**w;h=2**h;assert (w,h)==(128,256) and fmt in (8,9) and pf==0 and old[pa:pa+pz]==new[pa:pa+pz]
   idx=0;dx=k%4*128;dy=k//4*256;tw,th=8,8 if fmt==8 else 4
   for ty in range(0,h,th):
    for tx in range(0,w,tw):
     for y in range(ty,ty+th):
      for x in range(tx,tx+tw):
       j=po+idx//2 if fmt==8 else po+idx;s=4 if idx%2==0 else 0
       u=(old[j]>>s)&15 if fmt==8 else old[j];v=(new[j]>>s)&15 if fmt==8 else new[j];idx+=1
       if u==v:continue
       cells=[j for j,(x0,y0,x1,y1) in enumerate(rects) if x0<=x+dx<x1 and y0<=y+dy<y1];assert len(cells)==1;counts[cells[0]]+=1;changed+=1
   if old[po:po+sz]!=new[po:po+sz]:tilecount+=1
   rest[po:po+sz]=old[po:po+sz]
  assert all(counts) and rest==old
 print(f'BOOT HATA 0: 3 English screens / 5 text areas / {tilecount} native tiles / {changed} indices, {sum(x[1]!=y[1] for x,y in zip(a,b))} BPE blocks changed; unchanged blocks, illustrations, palettes and AFS ranges exact.')
 return off,len(patched)

def big_slots(a):
 n=U(a,0);assert 0<n<=4096
 o=[U(a,4+i*4) for i in range(n)]+[len(a)];assert 4+4*n<=o[0] and all(x<=z for x,z in zip(o,o[1:]))
 return o
def verify_menu(root,source,result,patches):
 rows=list(csv.DictReader((root/'ceviri/grafik_menu.csv').open(encoding='utf-8-sig',newline='')));assert rows and all(r['EN'] and r['TR'] and r['EN']!=r['TR'] for r in rows)
 groups=collections.defaultdict(lambda:collections.defaultdict(lambda:collections.defaultdict(lambda:collections.defaultdict(list))))
 for r in rows:groups[int(r['member'])][int(r['child'])][int(r['slot'])][int(r['texture'])].append(r)
 count=changed=tiles=blocks_changed=0;expected=set()
 with source.open('rb') as f:
  assert f.read(4)==b'AFS\0'
  for m,children in groups.items():
   assert 450<=m<=480;rel=f'files/afs1/menu_{m:04}.bin';expected.add(rel);f.seek(8+8*m);o,z=struct.unpack('<II',f.read(8));f.seek(o);orig=f.read(z);new=result[rel];pad=(-z)%32;assert len(new)==z+pad and patches[rel]==('/wzs3eu1.afs',o,z+pad)
   if pad:
    f.seek(o+z);assert f.read(pad)==new[z:];f.seek(8+8*(m+1));assert o+z+pad<=struct.unpack('<I',f.read(4))[0]
   new=new[:z]
   if -1 in children:
    assert set(children)=={-1};prefix=struct.pack('>II',1,8);orig=prefix+orig;new=prefix+new;children={0:children[-1]}
   offsets=big_slots(orig);assert offsets==big_slots(new) and orig[:offsets[0]]==new[:offsets[0]]
   for c,(a,z) in enumerate(zip(offsets,offsets[1:])):
    if c not in children:assert orig[a:z]==new[a:z];continue
    cb,ce=independent_bpe(orig[a:z]);db,de=independent_bpe(new[a:z]);assert len(cb)==len(db) and not any(new[a+de:z])
    assert all(len(x[1])==len(y[1]) and (x[0]==y[0] if x[1]==y[1] else x[0]!=y[0]) for x,y in zip(cb,db))
    blocks_changed+=sum(x[1]!=y[1] for x,y in zip(cb,db))
    aa=b''.join(x[1] for x in cb);bb=b''.join(x[1] for x in db);off=big_slots(aa);assert off==big_slots(bb) and aa[:off[0]]==bb[:off[0]]
    for s,(u,v) in enumerate(zip(off,off[1:])):
     if s not in children[c]:assert aa[u:v]==bb[u:v];continue
     old=aa[u:v];nxt=bb[u:v];rev=bytearray(nxt);assert U(old,4)==8
     for k,labels in children[c][s].items():
      desc=32+k*96;assert k<U(old,0)
      po=U(old,desc)*4;pa=U(old,desc+4)*4;size=U(old,desc+8);ps=U(old,desc+12);h,w,pf,fmt=old[desc+40:desc+44];w=2**w;h=2**h;assert fmt in (8,9) and pf==0 and old[pa:pa+ps]==nxt[pa:pa+ps] and size==w*h//(2 if fmt==8 else 1)
      rects=[tuple(int(r[key]) for key in ('x0','y0','x1','y1')) for r in labels];hits=[0]*len(rects)
      assert all(r['sha256']==hashlib.sha256(old).hexdigest() for r in labels) and all(0<=x<X<=w and 0<=y<Y<=h for x,y,X,Y in rects)
      idx=0;tw,th=8,8 if fmt==8 else 4
      for ty in range(0,h,th):
       for tx in range(0,w,tw):
        for y in range(ty,ty+th):
         for x in range(tx,tx+tw):
          i=po+idx//2 if fmt==8 else po+idx;shift=4 if idx%2==0 else 0
          q=(old[i]>>shift)&15 if fmt==8 else old[i];r=(nxt[i]>>shift)&15 if fmt==8 else nxt[i];idx+=1
          if q==r:continue
          rect=[j for j,(x0,y0,x1,y1) in enumerate(rects) if x0<=x<x1 and y0<=y<y1];assert len(rect)==1;hits[rect[0]]+=1;changed+=1
      assert all(hits);count+=len(labels);tiles+=1;rev[po:po+size]=old[po:po+size]
     assert rev==old
 assert count==len(rows) and expected=={k for k in result if k.startswith('files/afs1/menu_') and not k.startswith('files/afs1/menu_text_')}
 print(f'MENU HATA 0: {count} English menu labels, {tiles} native textures, {changed} changed indices, {blocks_changed} BPE blocks; untouched compressed blocks, palettes, song titles, other assets and AFS ranges exact.')
 return count

def verify_duplicate_boot(source,result,patches):
 def decode(raw):return b''.join(x[1] for x in independent_bpe(raw)[0])
 src0=source.with_name('wzs3eu0.afs').read_bytes();off,z=struct.unpack_from('<II',src0,8+4*8)
 boot0=decode(src0[off:off+z]);boot1=decode(result['files/afs0/boot.bin']);bo=big_slots(boot0);assert bo==big_slots(boot1) and len(bo)==4
 with source.open('rb') as f:
  f.seek(8+475*8);o,z=struct.unpack('<II',f.read(8));f.seek(o);raw=f.read(z)
 rel='files/afs1/boot_help_0475.bin';new=result[rel];assert len(new)==z and patches[rel]==('/wzs3eu1.afs',o,z)
 offsets=big_slots(raw);assert offsets==big_slots(new) and raw[:offsets[0]]==new[:offsets[0]] and raw[offsets[1]:]==new[offsets[1]:]
 a,b=offsets[:2];cb,ce=independent_bpe(raw[a:b]);db,de=independent_bpe(new[a:b]);assert len(cb)==len(db) and not any(new[a+de:b])
 assert all(len(x[1])==len(y[1]) and (x[0]==y[0] if x[1]==y[1] else x[0]!=y[0]) for x,y in zip(cb,db))
 old=b''.join(x[1] for x in cb);patched=b''.join(x[1] for x in db);q=big_slots(old);assert q==big_slots(patched) and old[:q[0]]==patched[:q[0]]
 for i,(a,b) in enumerate(zip(q,q[1:])):
  if i not in (1,2,3):assert old[a:b]==patched[a:b]
  else:
   u,v=bo[i-1:i+1];assert old[a:b]==boot0[u:v] and patched[a:b]==boot1[u:v]
 print('BOOT COPY HATA 0: 3 byte-identical English warning screens/24 textures reused; all untranslated language screens, manufacturer logos and other BPE data unchanged.')
