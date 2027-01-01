from sxcodec import *
import csv,sys,subprocess
import numpy as np
def font(y,b,loose):
 name,x,z,h=next(members(b));assert name=='font/font.aft'
 t=bytearray(b[x:x+z]);assert t[10736:10740]==b'ALIG'
 ranges=[struct.unpack_from('>HHH',t,i) for i in range(14,8708,6)]
 img=np.frombuffer(t,dtype=np.uint8,count=128*9906,offset=10832).reshape(-1,128)
 canvas=np.stack([img>>4,img&15],axis=2).reshape(-1,256)
 reference=y.alig_coz(loose)
 alternate=[a for a in ranges if a[0]==a[1] and a[0]>0x9000]
 for ch,source in y.GID.items():
  c=ord(y.ALIAS[ch])
  existing=next((a for a in ranges if a[0]<=c<=a[1]),None)
  if existing is None:
   old=alternate.pop();ranges.remove(old);gid=old[2];ranges.append((c,c,gid))
  else:gid=existing[2]+c-existing[0]
  def cell(a,k):
   i,j=divmod(k,8);return a[i*39:i*39+39,j*30+1:j*30+30]
  cell(canvas,gid)[:]=cell(reference,source)
  t[8710+gid]=y.GENISLIK[ch]
 for j,a in enumerate(sorted(ranges)):struct.pack_into('>HHH',t,14+6*j,*a)
 img[:]=(canvas[:,::2]<<4)|canvas[:,1::2]
 return b[:x]+bytes(t)+b[x+z:]
def groups(source):
 for fname,index in [('pac_base.aar',4),('pac_base_lang.aar',1)]:
  raw=(source/fname).read_bytes();data=unpack(inner(raw,index))
  yield fname,index,raw,data
def items(y,data):
 for path,x,z,h in members(data):
  if not path.endswith('.msbt'):continue
  assert '/eng/' in path
  m=y.msbt_arac.ayristir(data[x:x+z])
  txt=[y.msbt_arac.ham_metin(v,m.endian,m.kodlama) for v in m.metinler_ham]
  yield path,x,z,h,m,txt
def update(y,data,rows):
 buf=bytearray(data)
 for path,x,z,h,m,txt in items(y,data):
  new=[]
  for k,en in zip(m.etiketler,txt):
   original,tr=rows.pop((path,k))
   assert en==original,(path,k)
   if tr:
    sig=lambda v:re.findall(r'%[a-z]+(?:\[[^]]+\])?',v)
    assert sig(en)==sig(tr),(en,tr)
    new.append(''.join(y.ALIAS.get(c,c) for c in tr))
   else:new.append(en)
  if new==txt:continue
  dst=y.msbt_arac.kur(m,new)
  if len(dst)>z:
   off=(len(buf)+31)//32*32;buf.extend(bytes(off-len(buf))+dst);struct.pack_into('>II',buf,h+4,off,len(dst))
  else:
   buf[x:x+len(dst)]=dst;struct.pack_into('>I',buf,h+8,len(dst))
  check=y.msbt_arac.ayristir(dst)
  assert check.etiketler==m.etiketler and [y.msbt_arac.ham_metin(v,check.endian,check.kodlama) for v in check.metinler_ham]==new
 return bytes(buf)
def build(y,source,out,csvfile,check=False):
 with csvfile.open(encoding='utf-8-sig',newline='') as fp:
  lines=list(csv.DictReader(fp));rows={(r['dosya'],r['anahtar']):(r['EN'],r['TR']) for r in lines}
 assert len(rows)==len(lines)
 for name,j,raw,data in groups(source):
  target=out/name;new=update(y,data,rows)
  changes={j:new}
  if j==4:
   loose=(out.parent/'main/font.aft').read_bytes()
   changes[2]=font(y,unpack(inner(raw,2)),loose)
  if not check:
   updated=raw
   for i,v in changes.items():
    old=inner(raw,i)
    updated=replace_entry(updated,i,pack(v,old[5:8]) if old.startswith(b'ALLZ') else v)
   out.mkdir(parents=True,exist_ok=True);target.write_bytes(updated)
  b=target.read_bytes()
  for i in range(int.from_bytes(raw[6:8],'big')):
   if i in changes:assert unpack(inner(b,i))==changes[i]
   else:assert inner(b,i)==inner(raw,i)
  print(name,len(raw),len(b),flush=True)
 assert not rows
 print('PAC',len(lines),'TR',sum(bool(r['TR']) for r in lines))

