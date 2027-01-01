"""Independent fixed-length menu TPL audit. Nonlabel assets and unchanged pixels remain byte-exact."""
import csv,struct,hashlib,collections
from pathlib import Path
from menu_labels import ROOT,SOURCE,TARGET
from menu_audit import decode_tpl
def verify_menu(root,source,outputs):
 d=(source/TARGET).read_bytes();q=outputs[TARGET];assert len(d)==len(q)==83384320
 rows=list(csv.DictReader((root/'ceviri/menu_labels.csv').open(encoding='utf8',newline='')))
 from grafik_varliklari import plan,key,verify_menu_asset
 assets=plan("menu");assert assets["source_archive_sha256"]==hashlib.sha256(d).hexdigest()
 refs=collections.defaultdict(list)
 selected=[]
 for r in rows:
  x=int(r['block']);assert d[x:x+4]==b'\x55\xaa\x38\x2d'
  tab=int.from_bytes(d[x+4:x+8],'big');count=int.from_bytes(d[x+tab+8:x+tab+12],'big')
  base=x+tab+count*12;dirs=[(count,'')];members={}
  for i in range(1,count):
   t,o,l=struct.unpack_from('>III',d,x+tab+12*i)
   while i>=dirs[-1][0]:dirs.pop()
   st=base+(t&0xffffff);name=dirs[-1][1]+'/'+d[st:d.index(0,st)].decode('utf8')
   if t>>24:dirs.append((l,name))
   else:members[name]=(x+o,l)
  o,l=members[r['name']];a=d[o:o+l];b=q[o:o+l]
  assert hashlib.sha256(a).hexdigest()==r['sha256'] and a!=b
  # Separate TPL header parse, all headers/palette bytes exact.
  assert a[:12]==b[:12]
  tbl=int.from_bytes(a[8:12],'big');img=int.from_bytes(a[tbl:tbl+4],'big')
  h,w,f,off=struct.unpack_from('>HHII',a,img)
  assert (w,h,f)==tuple(int(r[k]) for k in ('w','h','fmt'))
  assert a[:off]==b[:off]
  x0,y0,x1,y1=map(int,r['roi'].split(','))
  tw,th,size={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),9:(8,4,32)}[f]
  p=off
  for y in range(0,h,th):
   for x in range(0,w,tw):
    for k in range(tw*th):
     xx=x+k%tw;yy=y+k//tw
     if x0<=xx<x1 and y0<=yy<y1:continue
     if f==0:
      sh=(4 if k%2==0 else 0)
      assert (a[p+k//2]>>sh)&15==(b[p+k//2]>>sh)&15
     elif f==3:assert a[p+2*k:p+2*k+2]==b[p+2*k:p+2*k+2]
     else:assert a[p+k]==b[p+k]
    p+=size
  assert a[p:]==b[p:]
  old=decode_tpl(a);new=decode_tpl(b);assert old.size==new.size
  assert old.crop((x0,y0,x1,y1)).tobytes()!=new.crop((x0,y0,x1,y1)).tobytes()
  verify_menu_asset(a,b,r);refs[key(r)].append(o)
  selected.append((o,o+l))
 assert refs.keys()==assets["rows"].keys()
 assert all(sorted(v)==sorted(assets["rows"][k]["physical_references"]) for k,v in refs.items())
 from tutorial_dogrula import verify_tutorial
 spans,tutorial=verify_tutorial(root,source,outputs);selected.extend(spans)
 cursor=0
 for start,end in sorted(selected):
  assert cursor<=start and d[cursor:start]==q[cursor:start]
  cursor=end
 assert d[cursor:]==q[cursor:]
 return dict(labels=len(rows),bytes=len(q),sha256=hashlib.sha256(q).hexdigest(),untouched_bytes=len(d)-sum(e-s for s,e in selected),**tutorial)
if __name__=='__main__':
 from menu_labels import build_menu
 print('MENU HATA 0',verify_menu(ROOT,SOURCE,build_menu(ROOT,SOURCE)))
