"""Verify English safety screen texture rectangles, other languages and ARC bytes."""
import csv,struct
from format import GAME,arc,item
from strap_menu import PATH,SOURCE
from texture_dogrula import verify_texture

def verify(b):
 a=(SOURCE/PATH).read_bytes();ea=arc(a);eb=arc(b);assert len(ea)==len(eb)==14;rows=list(csv.DictReader((GAME/'ceviri/strap_labels.csv').open(encoding='utf8',newline='')));assert len(rows)==4;seen=set();pixels=0;off=8+80*len(eb)
 for e in sorted(eb,key=lambda e:e[4]):assert e[4]==off;off+=e[2]
 assert off==len(b)
 for old,new in zip(ea,eb):
  name,t,c,s,o,idx=old;N,T,C,S,O,I=new;assert (name,t,s&7,idx)==(N,T,S&7,I);rr=[r for r in rows if r['asset']==name]
  if rr:
   assert '\\eng\\' in name and t==0x241f5deb and s==S;seen.add(name);pixels+=verify_texture(item(a,old),item(b,new),rr)
  else:assert s==S and a[o:o+c]==b[O:O+C]
 assert len(seen)==2;print('STRAP HATA 0: 2 English screens,4 text rectangles,',pixels,'changed pixels; 12 other ARC members, illustration/logo and outside pixels exact.')
