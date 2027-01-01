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

def verify_font(source,out,folder):
 n,g,k,i,w,h,R,A,T,kc=read(source);N,G,K,I,W,H,Q,B,U,KC=read(out);assert g==G and w==W and H>h and kc==KC and T==U and B[:len(A)]==A
 missing=TARGET-set(R);assert set(Q)==set(R)|TARGET and N==n+len(missing);assert all(Q[c]==r for c,r in R.items());assert K==(g+N*12 if k else 0)
 old=source[g+n*12:i];new=out[G+N*12:I];assert new[:len(old)]==old and len(new)-len(old)<16 and not any(new[len(old):])
 header=bytearray(source[:g]);struct.pack_into('<I',header,4,len(out));struct.pack_into('>H',header,10,N);struct.pack_into('>I',header,24,K);struct.pack_into('>I',header,28,I+32);struct.pack_into('>I',header,48,I);struct.pack_into('>f',header,68,1/H);assert header==out[:G]
 img=bytearray(source[i:i+48]);sz=w*H//2;v=struct.unpack('>12I',img);struct.pack_into('>I',img,4,sz+64);struct.pack_into('>I',img,12,sz);struct.pack_into('>I',img,28,H);struct.pack_into('>I',img,32,(v[8]&0xff000000)|(sz+64));struct.pack_into('>I',img,36,(W<<16)|H);assert img==out[I:I+48]
 spec=json.loads((folder/'plan.json').read_text(encoding='utf8'));assert spec['source_sha256']==sha(source) and (spec['native_width'],spec['source_height'],spec['source_records'],spec['kerning_pairs'],spec['strip_height'])==(w,h,n,kc,H-h)
 im=Image.open(folder/'strip.png');assert im.mode=='P' and im.size==(w,H-h) and im.getextrema()[1]<=15
 for yy in range(H-h):
  for xx in range(w):assert pixel(B,w,xx,h+yy)==im.getpixel((xx,yy))
 seen=set()
 for r in spec['records']:
  c=ord(r['char']);x,y,ww,hh=(r[q] for q in ('x','y','width','height'));assert c not in seen;seen.add(c);assert c in missing and r['kerning_count']==0 and Q[c]==struct.pack('>HBBHHBbbB',c,ww,hh,x,h+y,r['advance'],r['x_bearing'],r['y_bearing'],0)
  assert any(pixel(B,w,xx,yy) for yy in range(h+y,h+y+hh) for xx in range(x,x+ww))
 assert seen==missing
 for c in TARGET:
  ww,hh,x,y=struct.unpack_from('>BBHH',Q[c],2);assert any(pixel(B,w,xx,yy) for yy in range(y,y+hh) for xx in range(x,x+ww))
 return len(missing),n,kc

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
  codes=set(read(p.read_bytes())[6]);glyphs=codes if glyphs is None else glyphs&codes
 assert len(spec['prior_payloads'])==27 and all(sha((OUT/name).read_bytes())==h for name,h in spec['prior_payloads'].items())
 catalog={}
 with (ROOT/'ceviri/loc_tr.csv').open(encoding='utf-8-sig',newline='') as f:
  for x in csv.DictReader(f):
   key=(x['file'],int(x['index']));assert key not in catalog;catalog[key]=x
 for name,h in spec['sources'].items():
  b=(src/name).read_bytes();q=(OUT/name).read_bytes();assert sha(b)==h;p,a=loc_read(b);z,t=loc_read(q);assert p==z and len(a)==len(t);expected.add('/data/'+name)
  for i,(en,tr) in enumerate(zip(a,t)):
   row=catalog.pop((name,i));assert row['EN']==en and row['TR']==tr;status=row['status'];counts[status]=counts.get(status,0)+1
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
  b=(src/name).read_bytes();q=(OUT/name).read_bytes();assert sha(b)==r['source_sha256'];c,n,k=verify_font(b,q,WORK/Path(name).stem);glyph+=c;old+=n;kerning+=k;expected.add('/data/'+name);print(name,'declared targets 12/12; added',c,'source glyphs',n,'kerning pairs',k)
 for name,r in guard['viv'].items():
  stale+=verify_viv((src/name).read_bytes(),(OUT/name).read_bytes(),r);expected.add('/data/'+name)
 assert glyph==54 and len(guard['fonts'])==8 and len(guard['viv'])==19 and stale==13 and len(expected)==27
 expected|=verify_loc(a.loc_source)
 root=ET.parse(ROOT/'yama/riivolution/RMVE69.xml').getroot();files=list(root.iter('file'));assert {f.get('disc') for f in files}==expected and len(files)==34
 for f in files:assert f.get('external')=='RMVE69/files'+f.get('disc')
 actual={'/data/'+p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()};assert actual==expected
 fst=_source_files();fst={x[len('./files'):] for x in fst if x.startswith('./files/')};assert expected<=fst
 total=sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file());print('HATA 0:',glyph,'native added glyphs;',old,'original glyph records;',kerning,'original kerning pairs; 19 identical localized VIV payload hashes; 13 corrected container lengths; 34 FST paths;',total,'bytes')
if __name__=='__main__':main()
