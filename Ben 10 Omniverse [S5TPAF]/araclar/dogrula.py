"""Independent verification: read original and patched LOC records and compare untouched bytes."""
from loc_codec import *
from font_tr import FONT_REL,TURKISH,ADDED,ALIASES,GLYPH,COUNT,WIRE,ALPHA,PLANE,table,crop,alias_evidence,plan
from xml.etree import ElementTree as ET
from ben_home import validate_home,PREFIX,NAMES
from warning_dogrula import verify_warning
import loading_font_dogrula as LF
ID='S5TPAF';OUT=GAME/'yama/riivolution'/ID
def main():
 rr=[]
 for f in ((GAME/'ceviri')/'metin.csv',):
  with f.open(encoding='utf-8-sig',newline='') as src:rr.extend(csv.DictReader(src))
 expected=export_rows();assert len(rr)==len(expected)
 mapping={};changed=0
 for a,b in zip(rr,expected):
  assert {k:v for k,v in a.items() if k!='TR'}=={k:str(v) for k,v in b.items() if k!='TR'}
  t=a['TR'];s=a['EN'];assert not t or (CONTROL.findall(t)==CONTROL.findall(s) and len(t.encode('utf-16be'))//2<=int(a['max_chars'])+1)
  if t and t!=s:mapping[s]=t
 # Verify native font changes independently against source table and exact old pixels.
 assert alias_evidence()==23630
 fp=OUT/FONT_REL;assert fp.is_file()
 old=unpack((ROOT/FONT_REL).read_bytes());new=unpack(fp.read_bytes())
 ot=table(old);nt=table(new);assert set(nt)==(set(ot)-set(ALIASES))|ADDED
 assert TURKISH<=set(nt) and len(new)==len(old)
 for k,r in ot.items():
  if k not in ALIASES:assert nt[k]==r
  assert crop(old[ALPHA:ALPHA+PLANE],r)==crop(new[ALPHA:ALPHA+PLANE],r)
 assert old[:ALPHA]==new[:ALPHA] and old[ALPHA+PLANE:GLYPH]==new[ALPHA+PLANE:GLYPH]
 assert old[GLYPH+COUNT*WIRE:]==new[GLYPH+COUNT*WIRE:]
 assert new==plan(old)
 for r in rr:
  assert all(ord(c) in nt or c in '\\r\\n' for c in CONTROL.sub('',r['TR'] or r['EN']))
 targetset={FONT_REL,LF.check(OUT,old,new)}
 phys=0;expanded=0;actual=fp.stat().st_size+(OUT/LF.REL).stat().st_size
 for file in files():
  rel=file.relative_to(ROOT).as_posix();target=OUT/rel;b=unpack(file.read_bytes());src=list(records(b))
  expected_text=[]
  for start,end,s in src:
   t=mapping.get(s,s);enc=t.encode('utf-16be')
   expected_text.append(t+' '*max(0,(end-start-len(enc))//2))
  need=any(s!=t for (_,_,s),t in zip(src,expected_text))
  if not need:assert not target.exists();continue
  targetset.add(rel);assert target.is_file();raw=target.read_bytes();new=unpack(raw);assert len(new)==len(b)
  for (data,original,flag),(data2,patched,flag2) in zip(chunks(file.read_bytes()),chunks(raw)):
   if data==data2:assert original==patched and flag==flag2
  parsed=list(records(new));assert len(parsed)==len(src)
  last=0
  for (a,z,s),(x,y,t),wanted in zip(src,parsed,expected_text):
   assert a==x and t==wanted
   if y==z+2:
    # Verify the actual retail record layout without invoking the producer's
    # pad_proven or metadata helper. Original absolute end remains identical.
    end=struct.unpack_from(">I",b,a-12)[0]
    assert new[a-12:a-4]==b[a-12:a-4]
    assert end==struct.unpack_from(">I",new,x-12)[0]
    oldtail=b[z+2:end];newtail=new[y+2:end]
    assert len(oldtail)==26 and len(newtail)==24 and oldtail[:24]==newtail and oldtail[-2:]==b"\0\0"
    assert newtail[4:]==bytes.fromhex("ffffffff00000000ffffffff0000000000000000")
    assert struct.unpack_from(">I",new,a-4)[0]==struct.unpack_from(">I",b,a-4)[0]+1
    assert b[last:a-4]==new[last:a-4] and new[y:y+2]==b"\0\0"
    # Real matching PAL language metadata with longer content and no pad.
    witnesses=0
    for lang in ("fre","ger","ita","spa"):
     f=file.parent.parent/lang/file.name;d=unpack(f.read_bytes())
     for aa,zz,ss in records(d):
      ee=struct.unpack_from(">I",d,aa-12)[0]
      if d[zz+2:ee]==newtail and (zz-aa)>(z-a):witnesses+=1
    assert witnesses>0
    last=end;expanded+=1
   else:
    assert y==z
    assert b[last:a]==new[last:a]
    last=z
   if s!=t:
    assert CONTROL.findall(s)==CONTROL.findall(t);phys+=1
  assert b[last:]==new[last:]
  actual+=target.stat().st_size
 for n in NAMES:
  rel="files/"+PREFIX+n;targetset.add(rel);actual+=(OUT/rel).stat().st_size
 for rel in verify_warning(OUT):targetset.add(rel);actual+=(OUT/rel).stat().st_size
 assert targetset=={p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
 xml=ET.parse(GAME/'yama/riivolution'/f'{ID}.xml')
 assert xml.getroot().find('id').get('game')==ID[:4]
 entries=xml.findall('.//patch/file')
 # FST root omits extraction wrapper files/; all exact matches.
 assert {(e.attrib['disc'],e.attrib['external']) for e in entries}=={('/'+r.removeprefix('files/'),ID+'/'+r) for r in targetset}
 assert len(entries)==len(targetset)
 validate_home(OUT.parent,{e.attrib["disc"]:e.attrib["external"] for e in entries if e.attrib["disc"].startswith("/"+PREFIX)})
 print('HATA 0; benzersiz',len(rr),'dolu',sum(bool(r['TR']) for r in rr),'değişen',len(mapping),'fiziksel',phys,'hizalama dolgusu genişletilen',expanded,'dosya',len(targetset),'bayt',actual)
if __name__=='__main__':main()

