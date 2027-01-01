"""Native TMNT PAL source/translation/font logic. Never reads WBFS directly."""
import csv,re,hashlib,sys
from pathlib import Path
from pac_codec import *
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/R2TP41/kaynak/DATA'
sys.path.insert(0,str(ROOT.parent/'araclar'))
from brfnt_tr import Font,font_isle,turkce_glif_planes,write_planes,glyph_planes,TAM_KAYNAK
CTRL=re.compile(r'%d|\n|\r|\t')
RECORD=re.compile(r'(?m)^"[A-Za-z0-9_]+",')
DONORS='¢£¤¥¦§'
TR_LETTERS='ğĞıİşŞ'
ALL_TR='çğıİöşüÇĞÖŞÜ'
CSV_MEMBER='/COMMON/sprinter_text.csv'
NAME_MEMBER='/COMMON/name.arc'
def member(d,name):
 o,l=u8(d)[name];return d[o:o+l]
def parse_table(raw):
 assert raw.startswith(b'\xef\xbb\xbf')
 s=raw.decode('utf-8-sig')
 starts=[m.start() for m in RECORD.finditer(s)]+[len(s)]
 assert starts[0]==0
 rows=[]
 for a,b in zip(starts,starts[1:]):
  rec=s[a:b];assert rec.startswith('"') and rec.endswith('"\n')
  fields=rec[1:-2].split('","')
  assert len(fields)==10,fields[0]
  rows.append(fields)
 assert rows[0]==['ID','US_ENG','US_FRA','US_SPA','EU_ENG','EU_FRA','EU_ITA','EU_GER','EU_SPA','EU_NED']
 assert len(rows)==1203  # Native duplicate IDs retain positional order.
 assert serialize_table(rows)==raw
 return rows
def serialize_table(rows):
 return b'\xef\xbb\xbf'+(''.join('"'+('","'.join(r))+'"\n' for r in rows)).encode('utf-8')
def translations(raw):
 base=parse_table(raw);table=[]
 for fn in sorted((ROOT/'ceviri').glob('metin.csv')):
  with fn.open(encoding='utf-8-sig',newline='') as ff:table.extend(csv.DictReader(ff))
 assert len(table)==len(base)-1
 after=[base[0].copy()]
 for j,(a,r) in enumerate(zip(base[1:],table)):
  assert str(j)==r['id']
  assert all(r[k]==v for k,v in zip(base[0],a))
  s=r['TR']; en=r['EU_ENG']
  assert bool(s.strip())==bool(en.strip()) and CTRL.findall(s)==CTRL.findall(en),(j,en,s)
  assert '","' not in s and not any(c in s for c in DONORS)
  assert s.count('XX%')==en.count('XX%') and s.count('#')==en.count('#'),(j,en,s)
  a=a.copy();a[4]=s;after.append(a)
 return serialize_table(after),table
def dol_font(d):
 off=d.index(b'RFNT');assert off==0x5f6f00
 n=struct.unpack_from('>I',d,off+8)[0];assert n==0x34320
 return off,d[off:off+n]
def patch_dol(d,table):
 off,old=dol_font(d);f=Font(old)
 assert set(TR_LETTERS)=={c for c in ALL_TR if ord(c) not in f.cmap}
 # Reuse six native scan entries not referenced by any source language field.
 for x in table:
  assert not any(c in x[k] for c in DONORS for k in x if k not in ('id','ID','TR'))
 from varlik_plan import font_source
 plan,planes=font_source("dol",old)
 pairs={}
 for c,dn in zip(TR_LETTERS,DONORS):
  gid=f.gid(dn);assert gid==plan["glyphs"][c]["gid"];pairs[ord(dn)]=(ord(c),gid)
  write_planes(f,gid,planes[c]);f.metrik_yaz(gid,f.metrik(f.gid(TAM_KAYNAK[c])))
 scan=[(o,n) for o,n in f.cmap_bloklari if struct.unpack_from('>H',f.f,o+12)[0]==2];assert len(scan)==1
 o,n=scan[0];cnt=struct.unpack_from('>H',f.f,o+20)[0];rr=[]
 for j in range(cnt):
  c,g=struct.unpack_from('>HH',f.f,o+22+j*4);rr.append(pairs.get(c,(c,g)))
 for j,(c,g) in enumerate(sorted(rr)):struct.pack_into('>HH',f.f,o+22+j*4,c,g)
 f.f[f.ptr:f.ptr+len(f.tex)]=f.tex
 out=bytearray(d);out[off:off+len(old)]=f.f;assert len(out)==len(d)
 return bytes(out)
def patch_common(raw,table_data):
 d=decode(raw);arc=member(d,NAME_MEMBER);name=next(iter(u8(arc)))
 old=member(arc,name);f=Font(old)
 new,_=font_isle(old,set(map(chr,f.cmap)))
 from varlik_plan import install_name
 new=install_name(old,new)
 arc2=rebuild_u8(arc,{name:new})
 rep=rebuild_u8(d,{CSV_MEMBER:table_data,NAME_MEMBER:arc2})
 enc=encode(rep,raw)
 assert decode(enc)==rep
 return enc
