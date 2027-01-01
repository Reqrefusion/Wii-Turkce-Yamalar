"""Independent ONE directory, PRS, FCO/FTE/I4 verifier for RENP8P."""
import csv,hashlib,json,re,struct,collections,xml.etree.ElementTree as ET,math
from pathlib import Path
from PIL import ImageFont
from knight_codec import B,DEFAULT
from home_dogrula import verify_home, SOURCE as HOME_SOURCE, CSV_PATHS, ARC_PATH
from yama_uret import FONT,reflow
ROOT=B/'yama/riivolution'
from native_index import INDEX_DIR as T
def norm(s):return re.sub(r'\s+',' ',s).strip()
def key(s):return hashlib.sha256(norm(s).encode()).hexdigest()[:20]
def one(d):
 cnt,head,hdr,flag=struct.unpack_from('>4I',d);assert head==16 and hdr==16+48*cnt and flag==0xffffffff
 items={};order=[]
 for i in range(cnt):
  pos=16+i*48;n=d[pos:pos+32].split(b'\0')[0].decode('ascii');j,o,l,u=struct.unpack_from('>4I',d,pos+32)
  assert j==i and o>=hdr and o+l<=len(d) and n not in items
  order.append(n);items[n]=(d[o:o+l],u)
 return items,order
def prs(stream,size,strict=False):
 p=0;ctl=0;mask=0;out=bytearray()
 def get():
  nonlocal p
  v=stream[p];p+=1;return v
 def flag():
  nonlocal ctl,mask
  if not mask:ctl=get();mask=1
  x=bool(ctl&mask);mask=(mask*2)&255;return x
 while True:
  if flag():out.append(get())
  elif flag():
   a,b=get(),get()
   if (a|b)==0:break
   length=a&7;disp=((b<<8|a)>>3)|-8192
   length=length+2 if length else get()+1
   for _ in range(length):out.append(out[disp])
  else:
   length=2+flag()*2+flag();disp=get()-256
   for _ in range(length):out.append(out[disp])
  assert len(out)<=size
  if len(out)==size and not strict:break
 assert len(out)==size
 if strict:assert all(x==0 for x in stream[p:])
 return bytes(out)
def fco(d):
 i=0
 def u():
  nonlocal i
  x=struct.unpack_from('>I',d,i)[0];i+=4;return x
 def s():
  nonlocal i
  n=u();x=d[i:i+n].decode('ascii');i+=(n+3)&~3;return x
 assert (u(),u())==(4,0);out=[]
 for _ in range(u()):
  g=s();cs=[]
  for _ in range(u()):
   n=s();ids=[u() for _ in range(u())];st=[tuple(u() for _ in range(4)) for _ in range(u())];aux=[tuple(u() for _ in range(4)) for _ in range(u())]
   ruby=[]
   for _ in range(u()):
    a,z,c=u(),u(),u();ruby.append((a,z,tuple(u() for _ in range(c))))
   cs.append((n,ids,st,aux,ruby))
  out.append((g,cs))
 assert i==len(d)
 return out
def fte(d):
 assert struct.unpack_from('>II',d)==(4,0);n=struct.unpack_from('>I',d,8)[0];o=12;t=[]
 for _ in range(n):
  k=struct.unpack_from('>I',d,o)[0];o+=4;s=d[o:o+k].decode('ascii');o+=(k+3)&~3;w,h=struct.unpack_from('>II',d,o);o+=8;t.append((s,w,h))
 n=struct.unpack_from('>I',d,o)[0];o+=4;assert len(d)==o+20*n
 return t,[struct.unpack_from('>Iffff',d,o+20*j) for j in range(n)]
def visible(gr,t,data):
 k,x,y,x1,y1=gr;s,w,h=t[k];d=data[s.lower()+'.gvr'];assert d[:4]==b'GCIX' and d[16:20]==b'GVRT' and d[27]==0 and len(d)==32+w*h//2 and struct.unpack_from('>HH',d,28)==(w,h)
 for j in range(math.floor(y*h),min(h,math.ceil(y1*h))):
  for i in range(math.floor(x*w),min(w,math.ceil(x1*w))):
   v=d[32+(j//8*(w//8)+i//8)*32+(j%8)*4+(i%8)//2]
   if (v>>4 if i%2==0 else v&15)>0:return True
 return False
def main():
 manifest=json.loads((B/'raporlar/glyph_map.json').read_text(encoding='utf8'))
 cat={}
 for p in sorted((B/'ceviri').glob('metin.csv')):
  for r in csv.DictReader(p.open(encoding='utf-8-sig',newline='')):
   assert r['id']==key(r['EN_OCR']) and r['id'] not in cat and r['TR'];assert r['scope']!='original' or r['TR']==r['EN_OCR'];cat[r['id']]=r
 idx=collections.defaultdict(lambda:collections.defaultdict(list))
 for r in csv.DictReader((T/'knight_index.csv').open(encoding='utf-8-sig',newline='')):idx[r['file']][r['fco']].append(r)
 cnt=collections.Counter()
 for path,ss in idx.items():
  raw=(DEFAULT/path).read_bytes();info=manifest.get(path);d=(ROOT/'RENP8P/files'/path).read_bytes() if info else raw
  a,ao=one(raw);b,bo=one(d);assert bo[:len(ao)]==ao
  if info:
   assert info['sha256']==hashlib.sha256(raw).hexdigest() and info['patch_sha256']==hashlib.sha256(d).hexdigest();cnt['files']+=1
  old={n.lower():prs(z,k) for n,(z,k) in a.items() if n.lower().endswith(('.fco','.fte','.gvr'))}
  new={n.lower():prs(z,k,strict=(n not in a or a[n]!=(z,k))) for n,(z,k) in b.items() if n.lower().endswith(('.fco','.fte','.gvr'))}
  atlas={};changed=set();extra=set()
  for n,rr in ss.items():
   fn=rr[0]['fte'];m=info['sheets'].get(fn) if info else None
   if fn not in atlas:
    t0,g0=fte(old[fn+'.fte']);t1,g1=fte(new[fn+'.fte']);assert t1[:len(t0)]==t0 and g1[:len(g0)]==g0
    mp={int(k):v for k,v in m['glyphs'].items()} if m else {}
    if m:
     assert m['initial']==len(g0) and set(mp)==set(range(len(g0)+10,len(g1)+10));assert all(any(ch==c and visible(g1[k-10],t1,new) for k,(_,ch) in mp.items()) for c in 'ÇĞİÖŞÜçğıöşü')
     changed.add(fn+'.fte');extra.update(x[0].lower()+'.gvr' for x in t1[len(t0):])
    atlas[fn]=(mp,0)
   mp,c=atlas[fn];g0=fco(old[n]);g1=fco(new[n]);assert len(g0)==len(g1);i=0
   for gi,((gn,c0),(gn2,c1)) in enumerate(zip(g0,g1)):
    assert gn==gn2 and len(c0)==len(c1)
    for ci,(x,y) in enumerate(zip(c0,c1)):
     cn,ids,st,aux,ruby=x;cn2,ids2,st2,aux2,ruby2=y;r=rr[i];i+=1;cnt['records']+=1
     assert r['sha256']==hashlib.sha256(raw).hexdigest() and (gn,cn,gi,ci)==(r['group'],r['cell'],int(r['gi']),int(r['ci'])) and cn==cn2 and ','.join(map(str,ids))==r['ids']
     en=norm(r['EN'])
     if r['scope']!='TR' or not en or cat[key(en)]['TR']==en:
      assert x==y;continue
     assert m and all(z>=10 or z==0 for z in ids2)
     tt,gg=fte(old[fn+'.fte']);heights=[round((gg[z-10][4]-gg[z-10][2])*tt[gg[z-10][0]][2]) for z in ids if z>=10 and gg[z-10][4]>gg[z-10][2]]
     sz=collections.Counter(heights).most_common(1)[0][0]
     expected=reflow(cat[key(en)]['TR'],r['EN'],sz,ImageFont.truetype(str(FONT),max(1,round(sz*3/4))))
     actual=''.join('\n' if z==0 else mp[z][1] for z in ids2)
     assert expected==actual and ids2.count(0)==ids.count(0) and all(mp[z][0]==sz for z in ids2 if z)
     assert aux==aux2 and ruby==ruby2 and [(a,t,v) for a,z,t,v in st]==[(a,t,v) for a,z,t,v in st2] and all(z==len(ids2)-1 for a,z,t,v in st2)
     changed.add(n);c+=1;cnt['changes']+=1
   assert i==len(rr);atlas[fn]=(mp,c)
  if info:assert all(atlas[k][1]==v['changed'] for k,v in info['sheets'].items())
  assert set(n.lower() for n in bo[len(ao):])==extra
  assert all(b[k]==v for k,v in a.items() if k.lower() not in changed)
 homepaths=set(CSV_PATHS)|{ARC_PATH}
 home={p:(ROOT/'RENP8P/files'/p).read_bytes() for p in homepaths}
 print('HOME HATA 0',verify_home(B,HOME_SOURCE,home))
 from strap_dogrula import verify_strap,P
 strap={p:(ROOT/'RENP8P/files'/p).read_bytes() for p in P}
 verify_strap(B,DEFAULT,strap,one,prs)
 from mmenu_labels_dogrula import verify_mmenu
 mp='adv_main_menu_eng.one'
 verify_mmenu(DEFAULT,(ROOT/'RENP8P/files'/mp).read_bytes(),one,prs)
 xml=ET.parse(ROOT/'RENP8P.xml').getroot();expected={'/'+p:'RENP8P/files/'+p for p in set(manifest)|homepaths|set(strap)|{mp}};actual={x.get('disc'):x.get('external') for x in xml.findall('.//file')}
 assert actual==expected and len(actual)==len(xml.findall('.//file'))
 assert {p.relative_to(ROOT).as_posix() for p in (ROOT/'RENP8P').rglob('*') if p.is_file()}==set(actual.values())
 print('HATA 0;',dict(cnt),'unique',len(cat),'native ONE/PRS, FCO/FTE and I4 glyphs, unchanged compressed members, real FST XML verified')
if __name__=='__main__':main()

