"""S5TPAF native BadaBoom font. Local ELF evidence: eFont::Read v10/11, 13-byte wire glyph, binary search in ePrinter::PrintChar.
Texture: dual 512x512 CMPR (color and green-channel alpha), native 17-byte header.
Do not modify executable, other fonts, or old atlas pixels.
"""
from loc_codec import *
FONT_REL='files/Games/0000000100000001.gam'
GLYPH=0x47a20;COUNT=196;WIRE=13
ALPHA=0x27991;PLANE=0x20000;WIDTH=HEIGHT=512
ALIASES={0x80:0x20ac,0x85:0x2026,0x8a:0x160,0x8c:0x152,0x8e:0x17d,0x99:0x2122}
TURKISH=set(map(ord,'çÇğĞıİöÖşŞüÜ'))
ADDED=set(map(ord,'ğĞıİşŞ'))
def table(d):
 assert d[GLYPH-4:GLYPH]==struct.pack('>I',COUNT)
 rows=[struct.unpack_from('>3H7B',d,GLYPH+i*WIRE) for i in range(COUNT)]
 assert all(a[0]<b[0] for a,b in zip(rows,rows[1:]))
 assert all(r[1]+r[3]<=WIDTH and r[2]+r[4]<=HEIGHT for r in rows)
 return {r[0]:r for r in rows}
def green(c):return ((c>>5)&63)*255//63
def tile_offset(x,y):
 # The GX CMPR texture is 8x8 macrotiles, each with four 4x4 DXT1 sub-blocks.
 return (y//8*(WIDTH//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8
def pixel(data,x,y):
 k=tile_offset(x,y);c0,c1,bits=struct.unpack_from('>HHI',data,k)
 a,b=green(c0),green(c1)
 pal=[a,b,(2*a+b)//3,(a+2*b)//3] if c0>c1 else [a,b,(a+b)//2,0]
 return pal[(bits>>(30-2*((y%4)*4+x%4)))&3]
def crop(plane,r):
 x,y,w,h=r[1:5]
 return [[pixel(plane,x+i,y+j) for i in range(w)] for j in range(h)]
def encode_block(vals):
 # Native alpha plane uses green-channel DXT1, endpoints 07e0/0000.
 pal=[255,0,170,85];bits=0
 for v in vals:bits=(bits<<2)|min(range(4),key=lambda k:abs(pal[k]-v))
 return struct.pack('>HHI',0x07e0,0,bits)
def alias_evidence():
 count=0;allfiles=list(ROOT.glob('files/**/*.loc'));assert len(allfiles)==975
 for p in allfiles:
  for a,z,s in records(unpack(p.read_bytes())):
   assert not any(ord(c) in ALIASES for c in s);count+=1
 assert count==23630 # All nonempty UTF16 text records across five languages.
 return count
def _plan_reference(d):
 assert d[0x7980:0x7991]==bytes.fromhex('0100000200000002000000000100040000')
 old=table(d);assert set(ALIASES)<=old.keys() and not (ADDED&old.keys())
 for a,b in ALIASES.items():assert old[a][1:]==old[b][1:]
 plane=d[ALPHA:ALPHA+PLANE];changed=bytearray(plane);new=dict(old)
 for a in ALIASES:del new[a]
 # Native typeface maps lower-case to the same capital-style glyphs.
 assert old[ord('G')][1:]==old[ord('g')][1:]
 assert old[ord('S')][1:]==old[ord('s')][1:]
 assert old[ord('I')][1:]==old[ord('i')][1:]
 def place(codes,base,bitmap,x,y,bottom):
  w,h=len(bitmap[0]),len(bitmap);assert all(len(row)==w for row in bitmap)
  # Tile-aligned new allocation, originally transparent, no old glyph overlap.
  assert x%8==y%8==0
  assert all(y>=r[2]+r[4] or x>=r[1]+r[3] or y+h<=r[2] or x+w<=r[1] for r in old.values())
  for yy in range(y,y+(h+7)//8*8):
   for xx in range(x,x+(w+7)//8*8):assert pixel(plane,xx,yy)==0
  for yy in range(y,y+(h+7)//8*8,4):
   for xx in range(x,x+(w+7)//8*8,4):
    vals=[bitmap[yy-y+j][xx-x+i] if yy-y+j<h and xx-x+i<w else 0 for j in range(4) for i in range(4)]
    if any(vals):
     k=tile_offset(xx,yy);changed[k:k+8]=encode_block(vals)
  for c in codes:new[ord(c)]=(ord(c),x,y,w,h,bottom,*base[6:])
 # Breve: use lower open arc of the native Å ring, with matching antialiasing.
 g=old[ord('G')];gb=crop(plane,g);w=g[3]
 ring=crop(plane,old[ord('Å')])
 breve=[[0]*w for _ in range(5)]
 for j in range(3):
  for i in range(6):breve[j][(w-6)//2+i]=ring[j+1][5+i]
 place('Ğğ',g,breve+gb,0,128,g[5])
 # Dotted capital I: single dot from native Ï. Native I/i glyph is dotless.
 ii=old[ord('I')];ib=crop(plane,ii);w=ii[3]
 dots=crop(plane,old[ord('Ï')]);dot=[[0]*w for _ in range(5)]
 for j in range(5):
  for i in range(4):dot[j][1+i]=dots[j][i]
 place('İ',ii,dot+ib,32,128,ii[5])
 new[ord('ı')]=(ord('ı'),*ii[1:])
 # Cedilla: native Ç descender aligned beneath native S.
 ss=old[ord('S')];sb=crop(plane,ss);w=ss[3]
 ced=crop(plane,old[ord('Ç')])
 tail=[[0]*w for _ in range(5)]
 for j in range(5):
  for i in range(6):tail[j][(w-6)//2+i]=ced[len(ced)-5+j][5+i]
 place('Şş',ss,sb+tail,64,128,old[ord('Ç')][5])
 assert len(new)==COUNT and TURKISH<=new.keys()
 for k,r in old.items():
  if k not in ALIASES:assert new[k]==r
 assert set(new)==(old.keys()-ALIASES.keys())|ADDED
 out=bytearray(d);out[ALPHA:ALPHA+PLANE]=changed
 out[GLYPH:GLYPH+COUNT*WIRE]=b''.join(struct.pack('>3H7B',*r) for _,r in sorted(new.items()))
 assert table(out)==new and len(out)==len(d)
 return bytes(out)
def plan(d):
 from native_work import gam_apply
 return gam_apply(d)

def patch(original):
 d=unpack(original);new=plan(d);return pack(original,new)

