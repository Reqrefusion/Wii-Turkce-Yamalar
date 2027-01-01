"""Native SEQ opcode 0x2CBE0000 fixed-slot localization, source-proven ASCII and three debug-font Turkish bytes."""
import csv,hashlib,re
from collections import defaultdict
from seq_native_font import native_encode
def rows(root):
 return list(csv.DictReader((root/'ceviri/seq_inceleme.csv').open(encoding='utf-8-sig',newline='')))
def safe(row):
 return row['kind']=='metin' and row['TR'].strip()!=row['EN'].strip() and all(32<=ord(c)<=126 or c in 'ÇÖÜ' for c in row['TR']) and len(row['TR'])<=int(row['capacity'])
def entries(root):
 d=defaultdict(list)
 for row in rows(root):
  d['fpack/'+row['fpk'],int(row['member'])].append(row)
 return d
def format_slot(row):
 en=row['EN'];tr=row['TR'];cap=int(row['capacity'])
 # Preserve alignment intent and exact following instruction address.
 width=max(len(en),len(tr));left=len(en)-len(en.lstrip());right=len(en)-len(en.rstrip())
 if left and right:tr=tr.center(width)
 elif left:tr=tr.rjust(width)
 elif right:tr=tr.ljust(width)
 result=native_encode(tr)+b'\0'*(cap+1-len(tr));assert len(result)==cap+1
 return result
def patch(raw,rows):
 assert all(hashlib.sha256(raw).hexdigest()==r['raw_sha256'] for r in rows)
 out=bytearray(raw);ranges=[]
 for row in rows:
  o=int(row['offset'],0);cap=int(row['capacity']);en=row['EN'].encode('ascii')
  assert raw[o-4:o]==b'\x2c\xbe\0\0' and raw[o:o+cap+1]==en+b'\0'*(cap+1-len(en))
  if not safe(row):continue
  ranges.append((o,o+cap+1));out[o:o+cap+1]=format_slot(row)
 assert all(a[1]<=b[0] for a,b in zip(sorted(ranges),sorted(ranges)[1:]))
 return bytes(out)
