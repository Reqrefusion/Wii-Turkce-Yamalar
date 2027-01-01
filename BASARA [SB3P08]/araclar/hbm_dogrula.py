"""Independent native HBM verification: preserve wrapper, all sound and config segments."""
import csv,io,struct,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from hbm_verify_util import u8,parse_rfnt,verify_label
from hbm_menu import PATH,SOURCE
from format import GAME

def sha(b):return hashlib.sha256(b).hexdigest()
def parts(b):
 assert b[:8]==b'\0MBH'+bytes((0,0,0,4));oo=list(struct.unpack_from('>5I',b,8))+[len(b)];assert oo[0]==32 and all(a%32==0 and a<z for a,z in zip(oo,oo[1:]));return [b[a:z] for a,z in zip(oo,oo[1:])]

def verify(after):
 raw=(SOURCE/PATH).read_bytes();a,s,c,config,music=parts(raw);A,S,C,Config,Music=parts(after);assert raw[:8]==after[:8] and raw[28:32]==after[28:32] and (s,config,music)==(S,Config,Music)
 assert c[4528:]==bytes(16);old=c[:4528];end=C.rfind(b'\0\r\0\n')+4;assert end>0 and C[end:]==bytes(len(C)-end);new=C[:end];assert old[:2]==new[:2]==b'\xfe\xff'
 o=list(csv.reader(io.StringIO(old[2:].decode('utf-16-be'),newline=''),delimiter='\t'));n=list(csv.reader(io.StringIO(new[2:].decode('utf-16-be'),newline=''),delimiter='\t'));assert len(o)==len(n)==4
 rows=list(csv.DictReader((GAME/'ceviri/home.csv').open(encoding='utf8',newline='')));assert len(rows)==4
 for r in rows:
  i=int(r['row']);assert int(r['member'])==0 and r['source_sha256']==sha(old) and o[i][1]==r['EN'] and n[i][1]==r['TR'] and o[i][:1]+o[i][2:]==n[i][:1]+n[i][2:] and r['EN'].count('\r\n')==r['TR'].count('\r\n')
 required={ord(c) for r in rows for c in r['TR'] if c not in '\r\n'}|set(map(ord,'çÇöÖüÜğĞıİşŞ'));labels=list(csv.DictReader((GAME/'ceviri/home_labels.csv').open(encoding='utf8')));assert len(labels)==18;targets={r['member']:r for r in labels};oi=u8(a);ni=u8(A);assert oi.keys()==ni.keys();exp=bytearray(a);count=icons=fonts=0
 for key,(idx,off,size) in oi.items():
  i,no,ns=ni[key];assert i==idx;orig=a[off:off+size];new=A[no:no+ns]
  if key.endswith('.brfnt'):
   om,omt,oinf,og=parse_rfnt(orig);nm,nmt,ninf,ng=parse_rfnt(new);assert len(omt)==108 and len(nmt)==121 and all(om[c]==nm[c] for c in om) and required<=set(nm) and omt==nmt[:108] and oinf[:5]==ninf[:5] and oinf[5:6]==(14,) and ninf[5:6]==(16,) and oinf[6:]==ninf[6:] and all(og(i)==ng(i) for i in range(108));assert len(set(nm)-set(om))==13
   cw,ch,baseline=oinf[:3];font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',26)
   for k in set(nm)-set(om):
    g=nm[k];left,top,right,bottom=font.getbbox(chr(k),anchor='ls');im=Image.new('L',(cw,ch));ImageDraw.Draw(im).text((-left,baseline),chr(k),font=font,fill=255,anchor='ls');assert nmt[g]==(left,right-left,round(font.getlength(chr(k)))) and ng(g)==bytes(round(v/17) for v in im.tobytes()) and any(ng(g))
   assert no>=len(a) and no%32==0 and A[len(a):no]==bytes(no-len(a)) and A[no+ns:]==bytes(len(A)-no-ns);struct.pack_into('>II',exp,idx+4,no,ns);fonts+=1
  elif key in targets:
   r=targets[key];assert r['archive']==PATH and sha(orig)==r['source_sha256'] and (off,size)==(no,ns)
   if r['EN']!=r['TR']:verify_label(orig,new,r['TR']);exp[off:off+size]=new;count+=1
   else:assert orig==new;icons+=1
  else:assert (off,size)==(no,ns) and orig==new
 assert bytes(exp)==A[:len(a)] and (count,icons,fonts)==(14,4,1)
 print('HBM HATA 0: 4 English fields,14 native I4 labels,13 added RFNT glyphs,4 icons, other language/2 sound U8/config exact.')
