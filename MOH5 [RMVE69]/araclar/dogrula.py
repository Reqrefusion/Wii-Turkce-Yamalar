"""Independent RMVE69 12-byte GFN and existing VIV payload verifier."""
from pathlib import Path
from PIL import Image
import struct,hashlib,json,xml.etree.ElementTree as ET,subprocess,argparse,csv,re
ROOT=Path(__file__).resolve().parents[1];SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RMVE69/kaynak/files/data';OUT=ROOT/'yama/riivolution/RMVE69/files/data';WORK=ROOT/'varliklar/gfn';DISC=Path(r'E:\wbfs\MOH5 [RMVE69]\RMVE69.wbfs');WIT=ROOT.parent/'araclar/wit/wit.exe';TARGET=set(map(ord,'çÇğĞıİöÖşŞüÜ'))
def _source_files():
    import os
    if os.environ.get("WII_RECORDED_FST") != "1":
        return subprocess.check_output([str(WIT),'FILES',str(DISC),'--psel','DATA']).decode('utf8','replace').splitlines()
    path = ROOT.parent / "raporlar/dosya-listeleri/RMVE69.txt"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    files = [s.replace("DATA/files/", "./files/", 1) if s.startswith("DATA/files/") else s
             for s in lines if s.startswith(("DATA/files/", "./files/")) and not s.endswith("/")]
    if not files:
        raise ValueError(f"Missing DATA entries in {path}")
    print("Recorded FST only, no live disc check:", path.name)
    return files

def sha(b):return hashlib.sha256(b).hexdigest()
def read(b):
 assert b[:4]==b'FntG' and int.from_bytes(b[4:8],'little')==len(b)
 n=int.from_bytes(b[10:12],'big');g=int.from_bytes(b[20:24],'big');k=int.from_bytes(b[24:28],'big');i=int.from_bytes(b[48:52],'big');assert g==128 and i%16==0 and int.from_bytes(b[28:32],'big')==i+32
 rows=[b[g+j*12:g+(j+1)*12] for j in range(n)];codes=[int.from_bytes(r[:2],'big') for r in rows];assert codes==sorted(set(codes));R=dict(zip(codes,rows));end=g+n*12
 if k:
  assert k==end;count=int.from_bytes(b[k:k+4],'big');pos=0
  for c,r in R.items():
   ct=r[11];assert all(b[k+4+j*4+3]==c%256 for j in range(pos,pos+ct));pos+=ct
  assert count==pos and k+4+4*count<=i
 else:assert not any(r[11] for r in rows);count=0
 head=struct.unpack_from('>12I',b,i);w,h=head[6:8];sz=w*h//2;assert head[1]==sz+64 and head[2]==48 and head[3]==sz and head[8]&0xffffff==sz+64 and head[9]==((w<<16)|h)
 assert w%8==h%8==0 and b[64:72]==struct.pack('>ff',1/w,1/h)
 atlas=b[i+48:i+48+sz];tail=b[i+48+sz:];assert len(atlas)==sz and len(tail)==192
 for r in rows:
  ww,hh,x,y=struct.unpack_from('>BBHH',r,2);assert x+ww<=w and y+hh<=h
 return n,g,k,i,w,h,R,atlas,tail,count

def pixel(a,w,x,y):
 q=((y//8)*(w//8)+x//8)*32+(y%8)*4+(x%8)//2;return ((a[q]>>4) if x%2==0 else a[q])&15

# Oyun 255'e kadar harfleri sıra numarasından bulur; Türkçe harfler bu yuvalardadır.
ESLEME=str.maketrans('ĞğİıŞş','ÃãÌìÒò');GERI=str.maketrans('ÃãÌìÒò','ĞğİıŞş')
def geri_viv(q):return q[:28]+q[28:].decode('utf-16-le').translate(GERI).encode('utf-16-le')

def kayitlar(b):
 n=int.from_bytes(b[10:12],'big');g=int.from_bytes(b[20:24],'big')
 return {int.from_bytes(b[g+j*12:g+j*12+2],'big'):b[g+j*12:g+j*12+12] for j in range(n)}

def font_denetle(kaynak,cikti,ad):
 R,Q=kayitlar(kaynak),kayitlar(cikti);yuva=set(map(ord,'ÃãÌìÒò'))
 assert yuva<=set(Q),ad
 if len(kaynak)==len(cikti):
  assert set(R)==set(Q) and all(Q[c]==R[c] for c in R if c not in yuva),ad
 else:assert ad=='comicFnt.gfn',ad
 return len(yuva)

def shape(a):
 # Do not display text; compare XML structure and all nonlocalized attributes/text.
 result=[]
 for e in a.iter():result.append((e.tag,tuple(sorted((k,v if not(e.tag=='english' and k=='value') else None) for k,v in e.attrib.items())),e.text,e.tail,len(e)))
 return result

def verify_viv(b,q,r):
 assert sha(b)==r['source_sha256'] and b[:2]==bytes.fromhex('c0fb') and q[:2]==b[:2]
 assert b[:9]+b[12:28]==q[:9]+q[12:28];assert int.from_bytes(b[9:12],'big')==len(b)-28==r['source_payload_size'];assert int.from_bytes(q[9:12],'big')==len(q)-28==r['translated_payload_size']
 assert sha(q[28:])==r['payload_sha256'];assert b[28:30]==q[28:30]==bytes.fromhex('fffe')
 a,z=ET.fromstring(b[28:]),ET.fromstring(q[28:]);assert shape(a)==shape(z)
 return len(b)!=len(q)

LOC_SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RMVE69/loc_source/files/data'
def loc_read(b):
 assert b[:4]==b'LOCH' and int.from_bytes(b[4:8],'little')==20
 end=int.from_bytes(b[16:20],'little');assert b[12:16]==b'\x01\0\0\0'
 assert b[end:end+4]==b'LOCL' and int.from_bytes(b[end+4:end+8],'little')==len(b)-end and b[end+8:end+12]==bytes(4)
 n=int.from_bytes(b[end+12:end+16],'little');assert len(b)%4==0
 if end!=20:
  assert b[8:12]==b'\x01\0\0\0' and b[20:24]==b'LOCI' and int.from_bytes(b[24:28],'little')==end-20 and int.from_bytes(b[28:32],'little')==n and b[32:36]==bytes(4)
  assert end==36+n*4 and len({b[36+4*j:38+4*j] for j in range(n)})==n and [int.from_bytes(b[38+4*j:40+4*j],'little') for j in range(n)]==list(range(n))
 else:assert b[8:12]==bytes(4)
 off=[int.from_bytes(b[end+16+4*j:end+20+4*j],'little')+end for j in range(n)];assert off==sorted(set(off)) and off[0]==end+16+4*n
 out=[]
 for idx,(a,z) in enumerate(zip(off,off[1:]+[len(b)])):
  raw=b[a:z];assert len(raw)>=2 and len(raw)%2==0
  words=[int.from_bytes(raw[i:i+2],'little') for i in range(0,len(raw),2)];k=words.index(0);assert not any(words[k:]);val=raw[:k*2].decode('utf-16-le');assert val.encode('utf-16-le')==raw[:k*2]
  need=2+2*bool(val);assert len(raw)-2*k==need+((-(a+2*k+need))%4 if idx==n-1 else 0);out.append(val)
 return b[:end],out

def verify_loc(src):
 spec=json.loads((ROOT/'ceviri/loc_guard.json').read_text(encoding='utf8'));expected=set();counts={};glyphs=None
 for p in OUT.glob('*.gfn'):
  codes=set(kayitlar(p.read_bytes()));glyphs=codes if glyphs is None else glyphs&codes
 assert len(spec['prior_payloads'])==27 and all(sha(geri_viv((OUT/name).read_bytes()))==h for name,h in spec['prior_payloads'].items() if name.endswith('.viv'))
 catalog={}
 with (ROOT/'ceviri/loc_tr.csv').open(encoding='utf-8-sig',newline='') as f:
  for x in csv.DictReader(f):
   key=(x['file'],int(x['index']));assert key not in catalog;catalog[key]=x
 for name,h in spec['sources'].items():
  b=(src/name).read_bytes();q=(OUT/name).read_bytes();assert sha(b)==h;p,a=loc_read(b);z,t=loc_read(q);assert p==z and len(a)==len(t);expected.add('/data/'+name)
  for i,(en,tr) in enumerate(zip(a,t)):
   row=catalog.pop((name,i));assert row['EN']==en and row['TR'].translate(ESLEME)==tr;status=row['status'];counts[status]=counts.get(status,0)+1
   tokens=lambda v:re.findall(r"%[0-9]+|\\n|\n|\r",v)
   assert tokens(en)==tokens(tr) and bool(en)==bool(tr)
   if status=='translated':assert en!=tr and not (set(map(ord,tr))-glyphs-{10,13})
   elif status=='timing_blank':assert en==tr==''
   else:assert status=='source_preserved' and en==tr and en
 assert len(expected)==7 and not catalog and sum(counts.values())==229
 print('LOCL independent:',counts,'7 banks; native source offsets/LOCI/LOCH/NUL/padding; glyphs and old 27 SHA exact')
 return expected

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--loc-source',type=Path,default=LOC_SOURCE);a=ap.parse_args();src=a.source;guard=json.loads((ROOT/'ceviri/viv_guard.json').read_text(encoding='utf8'));glyph=old=kerning=stale=0;expected=set()
 for name,r in guard['fonts'].items():
  b=(src/name).read_bytes();q=(OUT/name).read_bytes();assert sha(b)==r['source_sha256'];glyph+=font_denetle(b,q,name);expected.add('/data/'+name)
 for name,r in guard['viv'].items():
  stale+=verify_viv((src/name).read_bytes(),geri_viv((OUT/name).read_bytes()),r);expected.add('/data/'+name)
 assert len(guard['fonts'])==8 and len(guard['viv'])==19 and stale==13 and len(expected)==27
 expected|=verify_loc(a.loc_source)
 root=ET.parse(ROOT/'yama/riivolution/RMVE69.xml').getroot();tum=[f for f in root.iter('file') if not f.get('disc').startswith(('/data/strap/','/data/loading/'))]  # kayis_ciz.py ve yukleme_resmi.py satirlari haric
 files=[f for f in tum if f.get('offset') is None];parca=[f for f in tum if f.get('offset') is not None]
 assert {f.get('disc') for f in files}==expected and len(files)==34
 for f in files:assert f.get('external')=='RMVE69/files'+f.get('disc')
 yamali={}
 for f in parca:
  disc=f.get('disc');o=int(f.get('offset'),16);v=(ROOT/'yama/riivolution'/f.get('external')).read_bytes()
  assert o%4==0 and len(v)==int(f.get('length'),16) and f.get('resize')=='false',disc
  d=yamali.setdefault(disc,bytearray((src/disc[len('/data/'):]).read_bytes()));assert o+len(v)<=len(d);d[o:o+len(v)]=v
 fontlar=0
 for disc,d in yamali.items():
  b=(src/disc[len('/data/'):]).read_bytes();i=b.find(b'FntG')
  while i>=0:
   n=int.from_bytes(b[i+4:i+8],'little');assert d[i:i+8]==b[i:i+8];glyph+=font_denetle(b[i:i+n],bytes(d[i:i+n]),disc);fontlar+=1;i=b.find(b'FntG',i+4)
 assert parca and fontlar
 actual={'/data/'+p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file() and 'strap' not in p.parts and 'loading' not in p.parts};assert actual==expected
 fst=_source_files();fst={x[len('./files'):] for x in fst if x.startswith('./files/')};assert expected|set(yamali)<=fst
 print('HATA 0:',glyph,'Türkçe yuva;',fontlar,'gömülü font kopyası;',len(parca),'parça yaması (4 bayta hizalı); 34 tam dosya')
if __name__=='__main__':main()
