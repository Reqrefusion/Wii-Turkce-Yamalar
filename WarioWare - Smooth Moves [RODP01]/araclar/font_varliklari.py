"""Native fixed-grid I4 Turkish glyph masks, no source atlas."""
import hashlib,struct,json
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]/'varliklar/font'
sha=lambda b:hashlib.sha256(b).hexdigest()
DONORS={247:[229],248:[242],249:[246],250:[194],252:[168],253:[196],254:[237],255:[206,251],256:[180,229]}
def lz(d):
 assert d[0]==16;n=int.from_bytes(d[1:4],'little');out=bytearray();i=4
 while len(out)<n:
  flags=d[i];i+=1
  for bit in range(8):
   if len(out)==n:break
   if flags&(128>>bit):
    v=int.from_bytes(d[i:i+2],'big');i+=2;length=(v>>12)+3;dist=(v&4095)+1
    assert dist<=len(out) and len(out)+length<=n
    pattern=out[-dist:];out.extend((pattern*((length+dist-1)//dist))[:length])
   else:out.append(d[i]);i+=1
 assert len(out)==n
 return bytes(out)
def geometry(d):
 magic,n,table=struct.unpack_from('>III',d);assert magic==0x20af30 and n==8
 out=[]
 for j in range(n):
  hdr,pal=struct.unpack_from('>II',d,table+j*8);h,w,fmt,start=struct.unpack_from('>HHII',d,hdr)
  assert fmt==0 and h%8==w%8==0 and pal==0 and start+w*h//2<=len(d)
  out.append({'image':j,'header_offset':hdr,'height':h,'width':w,'format':fmt,'texture_offset':start,'texture_bytes':w*h//2})
 assert (out[7]['width'],out[7]['height'])==(1024,320)
 return out
def roi(cell):
 r,c=divmod(cell,32);return [32*c,32*r,32*(c+1),32*(r+1)]
def offsets(cell,g):
 x,y,X,Y=roi(cell)
 for yy in range(y,Y):
  for xx in range(x,X):
   # Existing native packing order is low nibble then high nibble.
   yield g['texture_offset']+((yy//8)*(g['width']//8)+xx//8)*32+(yy%8)*4+(xx%8)//2,15 if xx%2==0 else 240
def pixels(d,cell,g):return bytes(d[o]&15 if m==15 else d[o]>>4 for o,m in offsets(cell,g))
def bbox(p):
 xs=[i%32 for i,v in enumerate(p) if v];ys=[i//32 for i,v in enumerate(p) if v]
 return [min(xs),min(ys),max(xs)+1,max(ys)+1] if xs else None
def pgm(path):
 t=' '.join(s.split('#',1)[0] for s in path.read_text(encoding='ascii').splitlines()).split()
 assert t[:4]==['P2','32','32','15'];b=bytes(map(int,t[4:]));assert len(b)==1024 and any(b) and max(b)<=15;return b
def plan():return json.loads((BASE/'plan.json').read_text(encoding='utf8'))
def verify(packed,a,b):
 p=plan();assert sha(packed)==p['source_tplp_sha256'] and sha(a)==p['source_decoded_sha256'] and geometry(a)==geometry(b)==p['geometry']
 g=p['geometry'][7];assert len(a)==len(b)==1441024
 touched=set()
 for r in p['glyphs']:
  cell=r['cell'];assert r['roi']==roi(cell) and r['code']==cell-0x37 and r['source_cell_sha256']==sha(pixels(a,cell,g))
  assert [v['cell'] for v in r['source_donors']]==DONORS[cell]
  for v in r['source_donors']:
   q=pixels(a,v['cell'],g);assert sha(q)==v['source_mask_sha256'] and bbox(q)==v['source_ink_bbox']
  assert r['mask']==f'U+{r["codepoint"]:04X}.pgm'
  assert pixels(b,cell,g)==pgm(BASE/r['mask'])
  touched.update(o for o,m in offsets(cell,g))
 assert {r['cell'] for r in p['glyphs']}==DONORS.keys()
 assert all(x==y or i in touched for i,(x,y) in enumerate(zip(a,b)))
 return 9
def apply(packed,d):
 p=plan();g=geometry(d)[7];out=bytearray(d)
 for r in p['glyphs']:
  for (o,m),v in zip(offsets(r['cell'],g),pgm(BASE/r['mask'])):
   out[o]=(out[o]&~m)|(v if m==15 else v<<4)
 result=bytes(out);verify(packed,d,result);return result
def export():
 import yama_uret as Y
 packed=Y.FONT_KAYNAK.read_bytes();previous=(Y.FILES/'Common/Font.tplp').read_bytes()
 assert Y.font_legacy_payload()==previous
 a,b=lz(packed),lz(previous);g=geometry(a)[7];rows=[]
 for ch,code in Y.TR_KOD.items():
  c=int(code,16);cell=c+0x37
  if cell not in DONORS:continue
  data=pixels(b,cell,g);old=pixels(a,cell,g);assert data!=old and any(data)
  path=f'U+{ord(ch):04X}.pgm';BASE.mkdir(parents=True,exist_ok=True);(BASE/path).write_text('P2\n32 32\n15\n'+'\n'.join(' '.join(str(v) for v in data[i:i+32]) for i in range(0,1024,32))+'\n',encoding='ascii',newline='\n')
  ds=[]
  for donor in DONORS[cell]:
   q=pixels(a,donor,g);ds.append({'cell':donor,'source_mask_sha256':sha(q),'source_ink_bbox':bbox(q)})
  rows.append({'codepoint':ord(ch),'code':c,'cell':cell,'roi':roi(cell),'fixed_metrics':[32,32],'source_cell_sha256':sha(old),'source_donors':ds,'original_ink_bbox':bbox(old),'initial_ink_bbox':bbox(data),'mask':path,'initial_mask_sha256':sha(data)})
 p={'source_tplp_sha256':sha(packed),'source_decoded_sha256':sha(a),'previous_tplp_sha256':sha(previous),'previous_decoded_sha256':sha(b),'geometry':geometry(a),'glyphs':rows}
 (BASE/'plan.json').write_text(json.dumps(p,indent=2)+'\n',encoding='utf8')
 assert verify(packed,a,b)==9 and Y.font_payload()==previous
 print('Font asset HATA0, 9 masks, packed byte-exact',len(previous),sha(previous))
if __name__=='__main__':export()
