"""Independent CMPR subblock bounds, source hash, untouched art and readable native output."""
import hashlib,struct,csv
from pathlib import Path
from PIL import Image
import home_menu,wpad

def verify(dest):
 a=(home_menu.source_dir()/'wpad_eng.tpl').read_bytes();b=(dest/wpad.PATH).read_bytes();assert len(a)==len(b)==86080 and hashlib.sha256(a).hexdigest()==wpad.SOURCE_SHA
 rows=list(csv.DictReader((Path(__file__).resolve().parent.parent/"ceviri/wpad.csv").open(encoding="utf-8-sig",newline="")));assert len(rows)==1 and rows[0]["source_sha256"]==hashlib.sha256(a).hexdigest() and rows[0]["EN"]=="Connect the Nunchuk to the Wii Remote." and rows[0]["TR"]
 allowed=set();changed=0;colored=0
 for y in range(0,336,8):
  for x in range(0,512,8):
   for k,(dx,dy) in enumerate(((0,0),(4,0),(0,4),(4,4))):
    off=64+32*((y//8)*64+x//8)+8*k;old=a[off:off+8];new=b[off:off+8]
    if old!=new:
     assert 284<=y+dy<308;changed+=1;allowed.update(range(off,off+8))
    if 284<=y+dy<308:
     colored+=sum(max(c)-min(c)>40 for c in wpad.decode(new))
 assert a[:64]==b[:64] and all(i in allowed for i,(u,v) in enumerate(zip(a,b)) if u!=v) and changed>100 and colored>300
 assert b==wpad.build(a)
 print('WPAD HATA 0:',changed,'subblocks; original controller art/pixels outside label byte exact')
