"""Independent changed-cell and native glyph validation for RSVP8P."""
import csv,json,hashlib,struct,xml.etree.ElementTree as ET
from pathlib import Path
from sonic_one import DEFAULT,B,lz11dec
from yama_uret import LABELS
def big(b,n):return int.from_bytes(b[n:n+4],'big')
class Archive(dict):
 pass
def archive(d):
 assert d[:4]==b'one.'
 count=int.from_bytes(d[4:8],'little');out=Archive();out.order=[]
 for i in range(count):
  p=8+i*64;n=d[p:p+56].split(b'\0')[0].decode('ascii');a,b=struct.unpack_from('<II',d,p+56)
  assert a+b<=len(d) and a>=8+count*64
  assert n not in out or out[n]==d[a:a+b]
  out.order.append(n)
  out[n]=d[a:a+b]
 return out
def sheet(d):
 i=0
 def u():
  nonlocal i
  x=big(d,i);i+=4;return x
 def s():
  nonlocal i
  n=u();v=d[i:i+n].decode('ascii');i+=(n+3)&~3;return v
 assert (u(),u())==(4,0)
 out=[]
 for _ in range(u()):
  g=s();cells=[]
  for _ in range(u()):
   c=s();ids=[u() for _ in range(u())];st=[tuple(u() for _ in range(4)) for _ in range(u())]
   assert u()==0 and u()==0;cells.append((c,ids,st))
  out.append((g,cells))
 assert i==len(d)
 return out
def glyphs(d):
 assert big(d,0)==4 and big(d,4)==0
 i=12;tex=[]
 for _ in range(big(d,8)):
  n=big(d,i);i+=4;s=d[i:i+n].decode('ascii');i+=(n+3)&~3;w,h=struct.unpack_from('>II',d,i);i+=8;tex.append((s,w,h))
 n=big(d,i);i+=4
 assert len(d)==i+20*n
 return tex,[struct.unpack_from('>Iffff',d,i+j*20) for j in range(n)]
def visible(g,tex,files):
 k,x0,y0,x1,y1=g;name,w,h=tex[k]
 d=files[name+'.gvr'];assert d[:4]==b'GCIX' and d[16:20]==b'GVRT' and d[27]==2 and struct.unpack_from('>HH',d,28)==(w,h)
 assert len(d)==32+w*h
 import math
 return any(d[32+(y//4*(w//8)+x//8)*32+(y%4)*8+x%8]>>4 for y in range(int(y0*h),min(h,math.ceil(y1*h))) for x in range(int(x0*w),min(w,math.ceil(x1*w))))
def main():
 root=B/'yama/riivolution';mapx=json.loads((B/'raporlar/glyph_map.json').read_text(encoding='utf8'))
 with (B/'ceviri/core.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 total=diff=0;expected=[]
 for name,l in LABELS.items():
  rr=[r for r in rows if r['file']==name]
  if not rr:continue
  p=DEFAULT/'font'/f'{name}.onz';data=p.read_bytes()
  src=archive(lz11dec(data));fs=next(n for n in src if n.endswith('.fco'));ft=fs[:-4]+'.fte'
  orig=sheet(src[fs]);t0,g0=glyphs(src[ft]);assert len(l)==len(g0)
  oldmap={i+10:c for i,c in enumerate(l)}
  q=root/'RSVP8P/files/one_wii_lUS/font'/p.name
  new=archive(lz11dec(q.read_bytes())) if q.exists() else src
  if q.exists():expected.append(('/one_wii_lUS/font/'+p.name,'RSVP8P/files/one_wii_lUS/font/'+p.name))
  t1,g1=glyphs(new[ft]);assert t1[:len(t0)]==t0 and g1[:len(g0)]==g0
  assert all(new[k]==v for k,v in src.items() if k not in (fs,ft))
  mp={**oldmap,**{int(k):v for k,v in mapx.get(name,{}).items()}}
  if q.exists():
   for c in 'ÇĞİÖŞÜçğıöşü':
    assert any(ch==c and visible(g1[k-10],t1,new) for k,ch in mp.items()),(name,c)
  out=sheet(new[fs])
  assert len(orig)==len(out)
  idx=0
  for gi,((gn,oc),(nn,nc)) in enumerate(zip(orig,out)):
   assert gn==nn and len(oc)==len(nc)
   for ci,((cn,ids,st),(cn2,ids2,st2)) in enumerate(zip(oc,nc)):
    r=rr[idx];idx+=1;total+=1
    assert (int(r['group_index']),int(r['cell_index']),r['group'],r['cell'])==(gi,ci,gn,cn)
    assert r['sha256']==hashlib.sha256(data).hexdigest() and cn==cn2 and r['ids']==','.join(map(str,ids))
    def decode(a,m):return ''.join(m[x] if x>=10 else '\n' if x==0 else f'[{x}]' for x in a)
    assert decode(ids,oldmap)==r['EN']
    if r['EN']==r['TR']:assert ids==ids2 and st==st2;continue
    diff+=1
    assert decode(ids2,mp)==r['TR'] and ids2.count(0)==ids.count(0)
    assert [(a,t,v) for a,b,t,v in st]==[(a,t,v) for a,b,t,v in st2] and all(b==len(ids2)-1 for a,b,t,v in st2)
    assert all(0<=x-10<len(g1) for x in ids2 if x>=10)
   assert idx<=len(rr)
  assert idx==len(rr)
 tree=ET.parse(root/'RSVP8P.xml').getroot();assert tree.find('id').get('game')=='RSVP'
 seen=sorted((x.get('disc'),x.get('external')) for x in tree.findall('.//file') if x.get('disc','').startswith('/one_wii_lUS/font/'))
 assert seen==sorted(expected)
 print(f'HATA 0; {total} kayıt; {diff} değişiklik; {len(seen)} ONZ; 12 Türkçe glif/her arşiv, özgün kaynak verileri ve XML doğrulandı.')
 return {d for d,_ in expected}

def full():
 # Keep per-format validators independent; CLI validates their complete union.
 core=main()
 from story_dogrula import main as story_main
 from extra_dogrula import main as extra_main
 from gvr_grafik import catalog
 story_main()
 extra_main() # Includes independent HOME and GVR native verification.
 def manifest(name):
  return {'/one_wii_lUS/'+p for p in json.loads((B/'raporlar'/name).read_text(encoding='utf8'))}
 expected_groups=[core,manifest('story_glyph_map.json'),manifest('extra_glyph_map.json'),
                  {'/HomeButton2/'+p for p in ('home.csv','home_nosave.csv','homeBtn_ENG.arc')},
                  {'/one_wii_lUS/'+p for p in catalog()}]
 expected=set().union(*expected_groups)
 assert sum(map(len,expected_groups))==len(expected)
 root=B/'yama/riivolution';tree=ET.parse(root/'RSVP8P.xml').getroot();nodes=tree.findall('.//file')
 paths={x.get('disc') for x in nodes};external={x.get('external') for x in nodes}
 assert len(nodes)==len(paths)==len(external)==len(expected) and paths==expected
 assert all(x.get('external')=='RSVP8P/files'+x.get('disc') and x.get('resize')=='true' for x in nodes)
 fst={x.strip() for x in (B.parent/'raporlar/dosya-listeleri/RSVP8P.txt').read_text(encoding='utf-8-sig').splitlines()}
 assert {'DATA/files'+x for x in paths}<=fst
 actual={p.relative_to(root).as_posix() for p in (root/'RSVP8P').rglob('*') if p.is_file()}
 assert actual==external
 from native_visual_inputs import verify_fonts
 verify_fonts(root/'RSVP8P/files/one_wii_lUS')
 print('TOTAL HATA 0:',len(nodes),'FST/XML payload,',sum((root/p).stat().st_size for p in actual),'bytes; groups core/story/extra/HOME/GVR:',list(map(len,expected_groups)))

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--core-only',action='store_true')
 if p.parse_args().core_only:main()
 else:full()

