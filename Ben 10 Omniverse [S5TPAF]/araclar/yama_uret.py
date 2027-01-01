"""Rebuild English LOCs only from verified source CSVs; preserve binary slots."""
from loc_codec import *
import json
from ben_home import build_home
from warning import payloads as warning_payloads
import loading_font as LF
from font_tr import FONT_REL,TURKISH,alias_evidence,table,patch
sys.path.insert(0,str(GAME.parent/'araclar'))
from riivolution_xml import uret
ID='S5TPAF';OUT=GAME/'yama/riivolution'/ID
def rows():
 original=export_rows()
 csvrows=[]
 for p in ((GAME/'ceviri')/'metin.csv',):
  with p.open(encoding='utf-8-sig',newline='') as f:csvrows+=list(csv.DictReader(f))
 assert len(csvrows)==len(original)
 for a,b in zip(csvrows,original):
  assert {k:str(v) for k,v in b.items() if k!='TR'}=={k:v for k,v in a.items() if k!='TR'}
  s=a['TR'] or a['EN'];assert CONTROL.findall(s)==CONTROL.findall(a['EN'])
  assert len(s.encode('utf-16be'))//2<=int(a['max_chars'])+1
 return csvrows
def main():
 rr=rows();mapping={r['EN']:r['TR'] for r in rr if r['TR'] and r['TR']!=r['EN']}
 alias_evidence()
 native=(ROOT/FONT_REL).read_bytes();font=patch(native)
 glyphs=set(table(unpack(font)))|{10,13}
 assert TURKISH<=glyphs
 for r in rr:
  assert all(ord(c) in glyphs for c in CONTROL.sub('',r['TR'] or r['EN'])),r['id']
 targets={FONT_REL:font,LF.REL:LF.payload(font)};physical=0
 for file in files():
  b=file.read_bytes();d=unpack(b);new=bytearray(d)
  for a,z,s in records(d):
   t=mapping.get(s)
   if t is None or t==s:continue
   enc=t.encode('utf-16be')
   if len(enc)==z-a+2:
    assert pad_proven(file,d,a,z,t),(file,s,t)
    end,meta,pad=tail_record(d,a,z)
    # Keep the absolute record end and all surrounding offsets; consume only
    # the native 2-byte alignment pad. Native metadata stays byte-identical.
    struct.pack_into(">I",new,a-4,len(enc)//2+1)
    new[a:end]=enc+b"\0\0"+meta
   else:
    assert len(enc)<=z-a and (z-a-len(enc))%2==0
    new[a:z]=enc+b'\0\x20'*((z-a-len(enc))//2)
   physical+=1
  if new!=d:targets[file.relative_to(ROOT).as_posix()]=pack(b,new)
 targets.update(warning_payloads())
 assert len(targets)>1
 OUT.mkdir(parents=True,exist_ok=True)
 # No stale files may survive a changed translation database.
 for old in OUT.rglob('*.loc'):
  if old.relative_to(OUT).as_posix() not in targets:old.unlink()
 for rel,b in targets.items():
  out=OUT/rel;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(b)
 for rel in build_home(OUT.parent):targets[rel]=(OUT/rel).read_bytes()
 xml=uret(ID,GAME/'yama','Ben 10: Omniverse Türkçe yama')
 print('Benzersiz',len(rr),'Dolu',sum(bool(r['TR']) for r in rr),'Farklı',sum(bool(r['TR']) and r['TR']!=r['EN'] for r in rr),'Fiziksel',physical,'Dosya',len(targets),'Bayt',sum(map(len,targets.values())))
if __name__=='__main__':main()

