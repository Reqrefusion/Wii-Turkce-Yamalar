"""Capcom HBM wrapper: one English U8 + one CSV, audio and config byte-exact."""
import csv,struct,hashlib
from format import BASE,GAME
from hbm_util import patch_csv,patch_font_arc,render_label,u8_entries
PATH='system/homebutton/disk_app/hbm_eng.hbm'
SOURCE=BASE/'gfxsource/files/nativeWii'
def sha(b):return hashlib.sha256(b).hexdigest()
def split(b):
 assert b[:4]==b'\0MBH' and struct.unpack_from('>I',b,4)[0]==4
 offs=list(struct.unpack_from('>5I',b,8))+[len(b)];assert offs[0]==32 and all(a<z and a%32==0 for a,z in zip(offs,offs[1:]))
 q=[b[a:z] for a,z in zip(offs,offs[1:])];assert q[0][:4]==q[1][:4]==q[4][:4]==bytes.fromhex('55aa382d') and q[2][:2]==b'\xfe\xff';return q

def build():
 raw=(SOURCE/PATH).read_bytes();a,s,c,config,music=split(raw);csvraw=c[:4528];assert c[len(csvraw):]==b'\0'*16 and csvraw.endswith(b'\0\r\0\n')
 newcsv=patch_csv(csvraw,GAME,0);newcsv+=b'\0'*((-len(newcsv))%32)
 labels=list(csv.DictReader((GAME/'ceviri/home_labels.csv').open(encoding='utf8',newline='')));assert len(labels)==18;ent=u8_entries(a);out=bytearray(a);changed=0
 for r in labels:
  assert r['archive']==PATH;i,o,n=ent[r['member']];q=a[o:o+n];assert sha(q)==r['source_sha256']
  if r['EN']!=r['TR']:out[o:o+n]=render_label(q,r['TR']);changed+=1
 assert changed==14
 a2=patch_font_arc(bytes(out),GAME);assert len(a2)%32==0
 items=[a2,s,newcsv,config,music];header=bytearray(raw[:32]);pos=32
 for i,q in enumerate(items):struct.pack_into('>I',header,8+4*i,pos);pos+=len(q)
 final=bytes(header)+b''.join(items);assert len(final)==pos;return raw,final
