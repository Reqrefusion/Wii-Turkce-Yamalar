"""Editable six native 24-row GX I4 glyph masks and independent FNT stream verification."""
from pathlib import Path
import json,struct,hashlib
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
def plan():return json.loads((BASE/'plan.json').read_text(encoding='utf8'))
def pgm(path,w,h):
 t=' '.join(line.split('#',1)[0] for line in path.read_text(encoding='ascii').splitlines()).split();assert t[:4]==['P2',str(w),str(h),'15'];pixels=bytes(map(int,t[4:]));assert len(pixels)==w*h and max(pixels)<=15 and any(pixels);return pixels

def load(source,index,old,new,donor,source_metric,used):
 import numpy as np
 p=plan();assert sha(source)==p['source_sha256'];r=next(r for r in p['glyphs'] if r['index']==index);assert (r['source_codepoint'],r['codepoint'],r['donor_codepoint'],r['source_metric'])==(old,new,donor,list(source_metric)) and old not in used
 m=tuple(r['metrics']);assert len(m)==2 and all(0<=x<=255 for x in m) and ((m[1]+7)//8)*8==r['width'] and r['height']==24
 assert r['mask']==f'U+{new:04X}.pgm';pix=pgm(BASE/r['mask'],r['width'],r['height']);return m,(np.frombuffer(pix,dtype=np.uint8).reshape(24,r['width'])*17)

def read(raw):
 n=struct.unpack_from('>H',raw,0)[0];assert n==455;codes=struct.unpack_from('>455H',raw,64);assert len(set(codes))==455
 metrics=[tuple(raw[0x3ce+2*i:0x3d0+2*i]) for i in range(456)];pos=0x760;glyphs=[]
 for i,cp in enumerate(codes):
  m=metrics[i+1];size=((m[1]+7)//8)*96;assert pos+size<=len(raw);glyphs.append((cp,m,pos,raw[pos:pos+size]));pos+=size
 assert pos==len(raw);return raw[:64],metrics[0],raw[0x75e:0x760],glyphs

def verify(source,output,used):
 p=plan();assert sha(source)==p['source_sha256'] and len(source)==p['source_bytes'];*a,old=read(source);*b,new=read(output);assert a==b
 records={r['index']:r for r in p['glyphs']};assert len(records)==6
 for i,(s,t) in enumerate(zip(old,new)):
  cp,m,offset,raw=s;np,nm,no,nt=t
  if i not in records:assert (cp,m,raw)==(np,nm,nt);continue
  r=records[i];assert cp==r['source_codepoint'] and cp not in used and np==r['codepoint'] and m==tuple(r['source_metric']) and nm==tuple(r['metrics']) and offset==r['source_stream_offset'] and no==r['output_stream_offset'] and len(raw)==r['source_tile_bytes'] and len(nt)==r['output_tile_bytes']
  w,h=r['width'],r['height'];assert h==24 and w%8==0 and w==((nm[1]+7)//8)*8 and r['mask']==f'U+{np:04X}.pgm';pix=pgm(BASE/r['mask'],w,h)
  # Independent GX I4 tile encoder, including padding nibbles in full glyph tile span.
  expected=bytearray()
  for ty in range(3):
   for tx in range(w//8):
    for yy in range(8):
     for xx in range(0,8,2):
      k=(ty*8+yy)*w+tx*8+xx;expected.append((pix[k]<<4)|pix[k+1])
  assert bytes(expected)==nt
 return 6
