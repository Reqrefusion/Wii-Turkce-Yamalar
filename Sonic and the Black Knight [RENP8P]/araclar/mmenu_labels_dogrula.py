"""Independent source/patched TXAG directory and native texel checks."""
import csv,struct,hashlib
from pathlib import Path
from knight_codec import B,DEFAULT
def verify_mmenu(source,patched,one,prs):
 path='adv_main_menu_eng.one';name='MAIN_MENU.TXD'
 original=(source/path).read_bytes()
 a,ao=one(original);b,bo=one(patched);assert ao==bo
 assert all(a[k]==b[k] for k in ao if k!=name)
 d=prs(*a[name]);q=prs(*b[name],strict=True)
 assert len(d)==len(q) and d[:4]==b'TXAG'
 j=168;o,l=struct.unpack_from('>II',d,j)
 assert d[j+8:j+40].split(b'\0')[0]==b'MMENU_TEXT'
 assert d[:o+544]==q[:o+544] and d[o+l:]==q[o+l:]
 assert hashlib.sha256(d[o:o+l]).hexdigest()=='e0820dc8f9fd5860bdb4c037a11f4d3fb6db744b203c842b446a63a71264a9fa'
 rows=list(csv.DictReader((B/'ceviri/mmenu_labels.csv').open(encoding='utf8',newline='')))
 boxes=[tuple(map(int,r['roi'].split(','))) for r in rows]
 counts=[0]*len(boxes);visible=[0]*len(boxes)
 for y in range(512):
  for x in range(512):
   i=o+544+(y//4*64+x//8)*32+(y%4)*8+x%8
   br=next((k for k,(u,v,U,V) in enumerate(boxes) if u<=x<U and v<=y<V),None)
   if d[i]!=q[i]:
    assert br is not None and 239<=d[i]<=255 and q[i] in (239,241,243,245,247,249,251,255)
    counts[br]+=1
   if br is not None and q[i]>240:visible[br]+=1
 assert len(rows)==6 and all(v>100 for v in counts) and all(v>100 for v in visible)
 print('MMENU HATA 0',len(rows),'native CI8 labels',sum(counts),'changed pixel indices; art and all unrelated data unchanged')
