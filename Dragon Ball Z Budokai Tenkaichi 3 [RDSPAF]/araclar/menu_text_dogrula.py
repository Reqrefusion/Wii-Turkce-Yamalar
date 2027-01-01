"""Independent verification of canonical direct BPE text overlay: exact nested PAK slots."""
import csv,struct,re,collections
from gfx_dogrula import independent_bpe,big_slots
CTRL=re.compile(r'<PAD=[^>]*>|[\r\n\t⇒\[\]]')
BANKS={477:{13},478:{9},480:set(range(23))}
def verify_menu_text(root,source,result,patches,reviewed_only=False):
 rows=[]
 for p in sorted((root/'ceviri').glob('menu_text.csv')):rows.extend(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
 assert len(rows)==1810;lookup={r['EN']:r for r in rows};assert len(lookup)==1810
 source_rows=collections.OrderedDict();physical=changed=empty=0;expect={};expected_files=set()
 with source.open('rb') as f:
  h=f.read(32768);assert h[:4]==b'AFS\0';newh=result['files/afs1/header.bin']
  for m,bankids in BANKS.items():
   a,z=struct.unpack_from('<II',h,8+m*8);aa,zz=struct.unpack_from('<II',newh,8+m*8);assert aa==a and zz>=z and zz%16==0
   f.seek(a);old=f.read(z);rel=f'files/afs1/menu_text_{m:04}.bin';new=result.get(rel,old);pad=(-zz)%32
   if rel in result:
    expected_files.add(rel);assert len(new)==zz+pad and patches[rel]==('/wzs3eu1.afs',a,zz+pad)
    assert a+zz+pad<=struct.unpack_from('<I',h,8+(m+1)*8)[0]
    f.seek(a+z);gap=f.read(zz+pad-z);assert not any(gap) and (new[zz:]==gap[-pad:] if pad else len(new)==zz)
    expect[m]=zz
   else:assert z==zz
   ob,oe=independent_bpe(old);nb,ne=independent_bpe(new[:zz]);assert len(ob)==len(nb) and not any(new[ne:zz])
   assert all(len(u[1])==len(v[1]) and (u[0]==v[0] if u[1]==v[1] else u[0]!=v[0]) for u,v in zip(ob,nb))
   x=b''.join(t[1] for t in ob);y=b''.join(t[1] for t in nb);top=big_slots(x);assert top==big_slots(y) and x[:top[0]]==y[:top[0]]
   for s,(u,v) in enumerate(zip(top,top[1:])):
    oldbank=x[u:v];newbank=y[u:v]
    if s not in bankids:assert oldbank==newbank;continue
    off=big_slots(oldbank);assert off==big_slots(newbank) and oldbank[:off[0]]==newbank[:off[0]]
    for j,(u,v) in enumerate(zip(off,off[1:])):
     a=oldbank[u:v];b=newbank[u:v]
     if not a:assert b==a;empty+=1;continue
     assert a[:2]==b[:2]==b'\xff\xfe' and len(a)==len(b) and len(a)%2==0
     en=a[2:].decode('utf-16le').rstrip('\0');tr=b[2:].decode('utf-16le').rstrip('\0');assert '\0' not in en+tr
     if not en:assert a==b;empty+=1;continue
     r=lookup[en];assert r['TR'] or reviewed_only;target=r['TR'] or en
     assert tr==target and CTRL.findall(tr)==CTRL.findall(en) and b==(b'\xff\xfe'+target.encode('utf-16le')+b'\0\0').ljust(len(a),b'\0')
     rec=source_rows.setdefault(en,[m,s,j,0,len(a)//2-2]);rec[3]+=1;rec[4]=min(rec[4],len(a)//2-2);physical+=1;changed+=tr!=en
 assert physical==1882 and len(source_rows)==1810 and expected_files=={r for r in result if r.startswith('files/afs1/menu_text_')}
 for i,((en,meta),r) in enumerate(zip(source_rows.items(),rows)):assert r['EN']==en and int(r['id'])==i and [int(r[k]) for k in ('member','bank','record','count','max_chars')]==meta
 print(f'MENU TEXT HATA 0: {len(source_rows)} unique canonical records, {physical} physical, {changed} changed; {empty} empty slots, untouched nontext assets and BPE blocks exact.')
 return expect
