"""Source-bound C8 controller-safety artwork labels only; palette, native art and other entries exact."""
import csv,struct,hashlib,os
from PIL import Image,ImageDraw,ImageFont
from collections import defaultdict
from pod_codec import G
def sha(b):return hashlib.sha256(b).hexdigest()
def rows():
 groups=defaultdict(list)
 with (G/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='') as f:
  for r in csv.DictReader(f):groups[r['asset']].append(r)
 assert len(groups)==3 and all(len(r)==2 for r in groups.values())
 return groups
def col(v):
 return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255) if v&0x8000 else ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def pos(w,x,y):return 544+32*(y//4*(w//8)+x//8)+(y%4)*8+x%8
def patch(raw,rs):
 from native_assets import strap
 return strap(raw,rs)
