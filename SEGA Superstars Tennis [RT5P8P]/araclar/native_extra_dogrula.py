"""Independent verification of PTEX native English safety labels."""
from format import GAME
import csv,struct,hashlib,collections
from PIL import Image
WARN_CANON={0x1fcecf41:0x1fcecf41,0x23bff11c:0x1fcecf41,0x33d0de18:0x33d0de18,0x73275fcb:0x33d0de18,0x6fb4f370:0x6fb4f370,0x3e6070bf:0x3e6070bf}
WARN_IDS=set(WARN_CANON);EXTRA_TEXT=0x0bc4f552
def sha(b):return hashlib.sha256(b).hexdigest()
def tex(data):
 magic,size,used,mark=struct.unpack_from(">4s3I",data)
 assert magic==b"PTEX" and size==len(data) and mark==0x44332211
 n=int.from_bytes(data[24:28],"big");assert n==2
 rows=[struct.unpack_from(">IIHHHHIIII",data,28+32*i) for i in range(n)]
 result={}
 for i,r in enumerate(rows):
  key,fmt,w,h,sw,sh,off,fx,fy,no=r;assert w==sw==640 and h==sh and h in (360,480) and fmt in (0,3)
  size=(w*h//2 if fmt==0 else w*h*4)
  start=off+16;assert start+size<=used+16
  result[key]=(r,start,size)
 return result
def verify(h,src,dst):
 assert len(src)==len(dst)
 a,b=tex(src),tex(dst);assert a==b
 rows=collections.defaultdict(list)
 with (GAME/'ceviri/native_warning.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):
   if int(r['entry'],16)==WARN_CANON[h]:rows[int(r['texture'],16)].append(r)
 assert a.keys()==rows.keys()
 restored=bytearray(dst);count=0
 for i,(k,(meta,start,size)) in enumerate(a.items()):
  fmt,w,hh=meta[1],meta[4],meta[5];old=src[start:start+size];new=dst[start:start+size]
  assert len(rows[k])==2 and {r['style'] for r in rows[k]}=={'gray','cyan'}
  for r in rows[k]:
   assert sha(old)==r['source_sha'] and r['EN'] and r['TR']!=r['EN'] and r['fmt']==('rgba' if fmt==3 else 'cmpr')
   x0,y0,x1,y1=[int(r[z]) for z in ('x0','y0','x1','y1')]
   if r['style']=='gray':
    expected=((280,164,520,208) if k in (0xdfc9acf3,0xc5b249a4) else (296,164,528,248)) if hh==360 else ((272,224,576,276) if k in (0xdfc9acf3,0xc5b249a4) else (296,220,584,328))
   else:expected=(104,272,544,336) if hh==360 else (40,360,608,440)
   assert (x0,y0,x1,y1)==expected
   n=0
   if fmt==0:
    for yy in range(y0,y1,4):
     for xx in range(x0,x1,4):
      p=((yy>>3)*(w>>3)+(xx>>3))*32+(((yy&4)>>1)+((xx&4)>>2))*8
      n+=old[p:p+8]!=new[p:p+8];restored[start+p:start+p+8]=old[p:p+8]
   else:
    for yy in range(y0,y1):
     for xx in range(x0,x1):
      p=((yy//4)*(w//4)+xx//4)*64+((yy%4)*4+xx%4)*2
      assert old[p]==new[p]==255
      n+=(old[p:p+2]+old[p+32:p+34])!=(new[p:p+2]+new[p+32:p+34])
      restored[start+p:start+p+2]=old[p:p+2];restored[start+p+32:start+p+34]=old[p+32:p+34]
   assert n>20;count+=n
 assert bytes(restored)==src
 from native_extra import patch_warning
 assert patch_warning(h,src)==dst
 return fmt,count,4
