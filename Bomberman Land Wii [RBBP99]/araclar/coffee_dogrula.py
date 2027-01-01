"""Independent CP932 fallback checker. Does not import the producer."""
from pathlib import Path
import csv,struct,hashlib,re
import atlas_incele as atlas
ROOT=Path(__file__).resolve().parents[1]
def sha(x):return hashlib.sha256(x).hexdigest()
def parse_font(b):
 assert b[:4]==bytes.fromhex('00010000');n,w,h,cw,ch=struct.unpack_from('>5H',b,4);rows=[struct.unpack_from('>HHHH',b,16+i*8) for i in range(n)];assert all(x[0]==i for i,x in enumerate(rows));return rows,(w,h,cw,ch),b[16+n*8:]
def parse_msg(b):
 assert len(b)>=10 and b[:8]==bytes.fromhex('0000000100000008') and len(b)%2==0
 row=struct.unpack_from('>'+str((len(b)-8)//2)+'H',b,8);assert row[-1]==0x8000;return row

def cptext(row,ft):
 out=[];widths=[];w=0
 for v in row:
  if v>=0x8000:out.append(f'[[{v:04X}]]');widths.append(w);w=0
  else:
   x=ft[v];out.append(x[1].to_bytes(2,'little').rstrip(b'\0').decode('cp932'));w+=x[2]
 return ''.join(out),widths

def pixels(tex):
 # Native CI4 index values, not decoded RGBA, so even color-equivalent changes are caught.
 _,_,w,h,fmt,off,raw,pal,pt=tex;assert fmt==8 and pt==2 and w%8==h%8==0
 return [[(raw[(y//8*w//8+x//8)*32+y%8*4+x%8//2]>>(0 if x%2 else 4))&15 for x in range(w)] for y in range(h)]

def verify(root,old_leaf,new_leaf,expected_csv_sha):
 csvpath=root/'ceviri/coffee_cp932.csv';assert sha(csvpath.read_bytes())==expected_csv_sha
 rows=list(csv.DictReader(csvpath.open(encoding='utf-8-sig',newline=''))); assert len(rows)==9
 key=lambda s:tuple(map(int,s.split('/')));actual={(183,0),(668,1,2)}|{(j,0,2) for j in range(671,678)};assert {key(x['message']) for x in rows}==actual
 df,dt=(668,1,1),(668,1,0);donor=old_leaf(0,df);dtex=old_leaf(0,dt);assert donor==new_leaf(0,df) and dtex==new_leaf(0,dt)
 don,dgeo,_=parse_font(donor);dm={}
 for x in don:dm.setdefault(x[1],x)
 dpages=list(atlas.tpl(dtex));dpi=[pixels(t) for t in dpages];touched=set();stats={'text':0,'changed':0,'fonts':0,'glyphs':0}
 for r in rows:
  mk,fk,tk=map(key,(r['message'],r['font'],r['atlas']));assert int(r['archive'])==0
  assert (fk,tk)==(((183,2),(183,1)) if mk==(183,0) else (mk[:-1]+(1,),mk[:-1]+(0,)))
  orig,of,ot=old_leaf(0,mk),old_leaf(0,fk),old_leaf(0,tk);new,nf,nt=new_leaf(0,mk),new_leaf(0,fk),new_leaf(0,tk)
  assert [sha(x) for x in (orig,of,ot,donor,dtex)]==[r[k] for k in ('message_sha256','font_sha256','atlas_sha256','donor_font_sha256','donor_atlas_sha256')]
  old,geo,tail=parse_font(of);newf,geo2,tail2=parse_font(nf);assert geo==geo2==dgeo==(240,240,24,24) and tail==tail2 and newf[:len(old)]==old
  w,h,cw,ch=geo;per=(w//cw)*(h//ch);cols=w//cw
  def cell(p,gid):
   page,s=divmod(gid,per);x=s%cols*cw;y=s//cols*ch;return [line[x:x+cw] for line in p[page][y:y+ch]]
  a,b=parse_msg(orig),parse_msg(new);s,wa=cptext(a,old);t,wb=cptext(b,newf);assert s==r['JP'] and t==r['TR_CP932_ASCII'] and [x for x in a if x>=0x8000]==[x for x in b if x>=0x8000] and max(wb)<=max(wa)
  assert new!=orig;touched.add(mk);stats['text']+=1;stats['changed']+=1
  if len(newf)==len(old):assert nf==of and nt==ot;continue
  oa=list(atlas.tpl(ot));na=list(atlas.tpl(nt));op=[pixels(x) for x in oa];np=[pixels(x) for x in na];assert len(op)==len(np) and all(x[2]==y[2] and x[3]<=y[3] and x[4]==y[4] and x[7]==y[7] and x[8]==y[8] for x,y in zip(oa,na))
  # All old raw CI4 indices preserved, except the formerly blank appended cells.
  expected=[[[0]*w for _ in p] for p in np]
  for i,p in enumerate(op):
   for j,line in enumerate(p):expected[i][j]=list(line)
  new_codes=set()
  for gid,code,width,flags in newf[len(old):]:
   assert code not in {x[1] for x in old} and code not in new_codes;new_codes.add(code);d=dm[code];assert (width,flags)==d[2:];assert code.to_bytes(2,'little').rstrip(b'\0').decode('cp932') in 'ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ'
   pg,slot=divmod(gid,per);x=slot%cols*cw;y=slot//cols*ch;mp=cell(dpi,d[0]);assert any(map(any,mp)) and all(not any(l[x:x+cw]) for l in expected[pg][y:y+ch]);assert cell(np,gid)==mp
   for yy,line in enumerate(mp):expected[pg][y+yy][x:x+cw]=line
  assert expected==np and all(cell(op,i)==cell(np,i) for i in range(len(old)))
  touched.update((fk,tk));stats['fonts']+=1;stats['glyphs']+=len(newf)-len(old)
 assert stats=={'text':9,'changed':9,'fonts':8,'glyphs':56};print('CP932 HATA 0:',stats,'all source glyphs, duplicate code metadata, donor, palette and padding pixel indices preserved')
 return touched,stats
