from pathlib import Path
import csv,struct,re,hashlib,collections
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RSWE08/kaynak'
BANKS=('american.lcl','english.lcl')
TOKEN=re.compile(r'\{#([0-9a-f]+)\}')
CONTROL=re.compile(r'\{#[0-9a-f]+\}|\{[^{}]*\}|<[^<>]*>|\[[^\[\]]*\]|[\r\n\t]')
def signature(text):return CONTROL.findall(text)+['percent:'+m.group().replace('%','') for m in re.finditer(r'\d+%|%\d+',text)]
def human(raw):
 out=[];pos=0
 for m in re.finditer(rb'[\x80-\xff]+',raw):
  if b'\xee\xb8' not in m.group():continue
  out.append(raw[pos:m.start()].decode('utf-8'));out.append('{#'+m.group().hex()+'}');pos=m.end()
 out.append(raw[pos:].decode('utf-8'));return ''.join(out)
def native(text):
 out=bytearray();pos=0
 for m in TOKEN.finditer(text):
  out+=text[pos:m.start()].encode('utf-8');out+=bytes.fromhex(m.group(1));pos=m.end()
 out+=text[pos:].encode('utf-8');return bytes(out)
def read_bank(b):
 n=struct.unpack_from('>I',b)[0];head=4+16*n
 rows=[struct.unpack_from('>4I',b,4+16*i) for i in range(n)]
 assert n==1696 and rows[0][1]==head and len({r[0] for r in rows})==n
 offsets=sorted({r[1] for r in rows});assert offsets[0]==head
 texts={o:b[o:b.index(0,o)] for o in offsets};assert all(native(human(v))==v for v in texts.values())
 return rows,texts
def export_rows(source=SOURCE):
 allrows=collections.OrderedDict()
 for f in BANKS:
  raw=(source/'files'/f).read_bytes();rows,texts=read_bank(raw)
  for h,o,a,c in rows:
   en=human(texts[o])
   if not en:continue
   ref=allrows.setdefault(en,[]);ref.append((f,h))
 return [{'id':i,'adet':len(ref),'ornek':f'{ref[0][0]}:{ref[0][1]:08x}','EN':en,'TR':''} for i,(en,ref) in enumerate(allrows.items())]
def export():
 rows=export_rows()
 p=ROOT/'ceviri'/'metin.csv';assert not p.exists()
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 print('unique',len(rows),'physical',sum(r['adet'] for r in rows))
if __name__=='__main__':export()


def patch_bank(raw,translations):
 rows,texts=read_bank(raw);n=len(rows);head=4+16*n;offsets=sorted(texts);ends=dict(zip(offsets,offsets[1:]+[len(raw)]))
 out=bytearray(raw[:head]);ptr={}
 for o in offsets:
  old=texts[o];end=o+len(old)+1
  en=human(old);new=native(translations.get(en,en));assert signature(en)==signature(human(new)) and b'\0' not in new
  ptr[o]=len(out);out+=new+b'\0'
  # Secondary audio filename pointers target either an existing primary string or a suffix string after its primary.
  for _,_,a,c in rows:
   if a==0 and end<=c<ends[o]:ptr[c]=len(out)+(c-end)
  out+=raw[end:ends[o]]
 for i,(h,o,a,c) in enumerate(rows):
  assert o in ptr
  if a==0:assert c in ptr;newc=ptr[c]
  else:newc=c
  struct.pack_into('>4I',out,4+16*i,h,ptr[o],a,newc)
 return bytes(out)
