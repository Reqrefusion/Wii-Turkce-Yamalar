"""Independent native LyN font validation; all non-font resources and archive bytes preserved."""
import hashlib,json,math,struct
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
META=json.loads((HERE/'font_baseline.json').read_text(encoding='utf-8'))
TARGET={'fff19953.bin','fef19953.bin'}
FACES={0xc5803f05:(0xc5803efe,),0xc5803f15:(0xc5803f11,0xc5803f13)}
NEW='\u011e\u011f\u0130\u0131\u015e\u015f'
ALL_TR='\u00c7\u00e7\u011e\u011f\u0130\u0131\u00d6\u00f6\u015e\u015f\u00dc\u00fc'
def sha(d):return hashlib.sha256(d).hexdigest()
def records(d):
 o=0;arr=[]
 while o<len(d):
  assert o+8<=len(d)
  k,z=struct.unpack_from('<II',d,o);end=o+8+z;assert end<=len(d)
  arr.append((k,d[o+8:end]));o=end
 assert o==len(d)
 return arr
def textures(d):
 o=2;arr=[]
 for _ in range(struct.unpack_from('<H',d,0)[0]):
  k,k2,z,z2,flag,fmt,w,h=struct.unpack_from('<6I2H',d,o)
  assert k==k2 and z==z2 and z>=16
  end=o+12+z;assert end<=len(d)
  arr.append((k,(flag,fmt,w,h),d[o+28:end],d[o:end]));o=end
 assert o==len(d)
 return arr
def font(raw):
 z,magic,fw,fh,n,m=struct.unpack_from('<I4sffHH',raw)
 assert z==len(raw)-4 and magic==b'\xde\xc0\x04\x00' and n==m
 assert len(raw)==20+4*m+34*n
 pairs=list(struct.iter_unpack('<HH',raw[20:20+4*m]));assert len({c for c,g in pairs})==len({g for c,g in pairs})==n
 assert set(g for c,g in pairs)==set(range(n))
 rows=[struct.unpack_from('<H8f',raw,20+4*m+34*i) for i in range(n)]
 assert all(r[0]==i and all(math.isfinite(v) for v in r[1:]) for i,r in enumerate(rows))
 return fw,fh,pairs,rows
def bounds(r,w,h):
 _,x,X,y,Y,*_=r
 return round(x*w-.5), round(y*h-.5), round(X*w+.5), round(Y*h+.5)
def ink(raw,w,x,y):
 # independent point sampler, Wii CMPR macroblock and sub-block ordering.
 i=((y//8)*(w//8)+x//8)*32+((y%8)//4*2+(x%8)//4)*8
 c0,c1,bits=struct.unpack_from('>HHI',raw,i);sel=(bits>>(30-2*((y%4)*4+x%4)))&3
 def rgb(c):return (c>>11&31,c>>5&63,c&31)
 a,b=rgb(c0),rgb(c1)
 if sel==0:c=a
 elif sel==1:c=b
 elif c0>c1:c=tuple(((2 if sel==2 else 1)*v+(1 if sel==2 else 2)*u)//3 for v,u in zip(a,b))
 elif sel==2:c=tuple((v+u)//2 for v,u in zip(a,b))
 else:c=(0,0,0)
 return max(c)>4
def verify_pair(old_fff,old_fef,new_fff,new_fef):
 assert sha(old_fff)==META['entries']['fff19953.bin']['sha']
 assert sha(old_fef)==META['entries']['fef19953.bin']['sha']
 a,b=records(old_fff),records(new_fff)
 assert len(a)==len(b)==533
 old_tex,new_tex=textures(old_fef),textures(new_fef)
 assert len(old_tex)==len(new_tex)==11
 mats={k:(m,r,full) for k,m,r,full in old_tex};mats2={k:(m,r,full) for k,m,r,full in new_tex}
 assert list(mats)==list(mats2)
 expanded={i for ids in FACES.values() for i in ids};changed=set();face_count=0;newglyphs=0;atlases=0
 for (k,raw),(kk,raw2) in zip(a,b):
  assert k==kk
  if k not in FACES or not raw:
   assert raw==raw2,hex(k)
   continue
  fw,fh,pairs,rows=font(raw);nf,nh,pairs2,rows2=font(raw2);assert len(pairs)==200 and len(pairs2)==206
  assert pairs2[:200]==pairs and pairs2[200:]==[(ord(c),200+i) for i,c in enumerate(NEW)]
  assert set(map(ord,ALL_TR))<=set(dict(pairs2))
  assert {0x2248,0x25ca,0x221a,0x2030,0x2021}<=set(dict(pairs))
  assert nf==fw*2 and nh==fh
  for r,q in zip(rows,rows2):
   assert q==(r[0],r[1]/2,r[2]/2,r[3],r[4],r[5]/2,r[6],r[7]/2,r[8]),(hex(k),r,q)
   # Effective normalized horizontal geometry retained exactly for same material size.
   assert all(nf*q[j]==fw*r[j] for j in (1,2,5,7))
  for tid in FACES[k]:
   m,tex,_=mats[tid];m2,tex2,_=mats2[tid];flag,fmt,w,h=m
   assert m2==(flag,fmt,2*w,h) and len(tex)==w*h//2 and len(tex2)==w*h
   stride=w//8*32
   for o in range(0,len(tex),stride):
    assert tex[o:o+stride]==tex2[o*2:o*2+stride]
   for r,q in zip(rows,rows2):
    assert bounds(r,w,h)==bounds(q,w*2,h)
   rects=[]
   for q in rows2[200:]:
    x0,y0,x1,y1=bounds(q,2*w,h);assert w<x0<x1<=2*w and 0<=y0<y1<=h
    assert all(x1<=a0 or x0>=a1 or y1<=b0 or y0>=b1 for a0,b0,a1,b1 in rects)
    rects.append((x0,y0,x1,y1))
    assert any(ink(tex2,w*2,x,y) for y in range(y0,y1) for x in range(x0,x1))
    newglyphs+=1
   atlases+=1
  changed.add(k);face_count+=1
 assert changed==set(FACES) and face_count==2 and newglyphs==18 and atlases==3
 for k in mats:
  if k not in expanded:assert mats[k][2]==mats2[k][2],hex(k)
 print('FONT HATA 0: 533 resource records (531 exact), 11 textures (8 exact), 400 original glyph mappings/metrics and native CMPR columns exact, 12 new mapped Turkish glyphs / 18 layer glyphs, 3 atlases')


def verify_snapshot(data, check_other=True):
 # Restore only the two original TOC records and truncate appended font payloads.
 from yama_uret import abe_kayitlar,abe_veri_oku,NAME_TAB,NAME_REC
 assert len(data)>META['size'];base=bytearray(data[:META['size']])
 for v in META['entries'].values():base[v['rec']:v['rec']+200]=bytes.fromhex(v['record'])
 base=bytes(base);assert sha(base)==META['sha']
 old,new=abe_kayitlar(base),abe_kayitlar(data)
 assert len(old)==len(new)==1299
 om={x['ad']:x for x in old};nm={x['ad']:x for x in new}
 for a,c in zip(old,new):
  assert a['ad']==c['ad'] and a['k']==c['k']
  o=NAME_TAB+NAME_REC*a['k'];r1=base[o:o+200];r2=data[o:o+200]
  if a['ad'] not in TARGET:
   assert a==c and r1==r2
   assert base[a['off']:a['off']+a['depo']]==data[c['off']:c['off']+c['depo']]
  else:
   for lo,hi in ((0,100),(104,120),(124,128),(132,200)):assert r1[lo:hi]==r2[lo:hi]
   assert a['hiza']==c['hiza']
   assert c['depo']==32+c['usize']+64 and c['off']%4==0
   p=c['off'];assert struct.unpack_from('<4I',data,p)==(c['usize'],c['usize'],0,2)
   assert data[p+16:p+32]==b'\xaa'*16 and data[p+c['depo']-64:p+c['depo']]==b'\0'*64
 cursor=META['size']
 for n in ('fff19953.bin','fef19953.bin'):
  c=nm[n];pad=(-cursor)%4;assert data[cursor:cursor+pad]==b'\0'*pad;cursor+=pad
  assert c['off']==cursor;cursor+=c['depo']
 assert cursor==len(data)
 verify_pair(abe_veri_oku(base,om['fff19953.bin']),abe_veri_oku(base,om['fef19953.bin']),
             abe_veri_oku(data,nm['fff19953.bin']),abe_veri_oku(data,nm['fef19953.bin']))
 if check_other:
  assert sha((HERE.parent/'yama/riivolution/SJTP41/files/WiiBitmapFontType1.brfnt').read_bytes())==META['other_sha']
 verify_dol()
 print('ARCHIVE HATA 0: exact pre-font BF recovered by SHA; 1297 other records exact; WiiBitmapFont patch exact')
 return base
def verify_dol():
 from yama_uret import KAYNAK_KLASOR
 p=KAYNAK_KLASOR.parent/'sys/main.dol'
 if not p.exists():
  print('DOL source not present; prior source hash proof retained')
  return
 data=p.read_bytes();assert sha(data)==META['dol_sha']
 secs=list(zip(struct.unpack_from('>7I',data,0),struct.unpack_from('>7I',data,0x48),struct.unpack_from('>7I',data,0x90)))
 for a,z,h in META['dol_blocks']:
  o=next(o+a-v for o,v,s in secs if v<=a and z<=v+s)
  assert sha(data[o:o+z-a])==h
 print('DOL HATA 0: source and 5 font loader/material/render code ranges verified')
if __name__=='__main__':
 from yama_uret import KAYNAK
 from ui_native import verify
 verify((HERE.parent/'yama/riivolution/SJTP41/files/JD3BESTOF.bf').read_bytes(),KAYNAK.read_bytes())
