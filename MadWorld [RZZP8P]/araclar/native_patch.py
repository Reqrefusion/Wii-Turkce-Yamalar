"""MadWorld native MSD and IDPAC rebuild; no source writes."""
from madworld_codec import *
from font_native import template_bank,expand,style_list,TURKISH,requested
def read_csv():
 original=export_rows();rows=[]
 for p in [ROOT/'ceviri/metin.csv']:
  with p.open(encoding='utf-8-sig',newline='') as f:rows.extend(csv.DictReader(f))
 assert len(rows)==len(original)
 for r,s in zip(rows,original):
  assert {k:v for k,v in r.items() if k!='TR'}=={k:str(v) for k,v in s.items() if k!='TR'}
  assert not r['TR'] or CTR.findall(r['TR'])==CTR.findall(r['EN']),r['id']
 return rows
def encode(t,lookup):
 out=[];st=None;at=0
 def text(s):
  for c in s:
   if c==' ':out.append(0x8001)
   else:
    assert st in (0,1) and (st,c) in lookup,(st,c,t)
    out.append(0x1000+lookup[(st,c)])
 for m in CTR.finditer(t):
  text(t[at:m.start()]);tag=m.group()
  if tag=='\n':out.append(0x8000)
  elif tag.startswith('[[F'):st=int(tag[3])
  else:out.append(int(tag[2:-2],16))
  at=m.end()
 text(t[at:])
 return tuple(out)
def decode_new(q,chars,ss):
 out=[];style=None
 for v in q:
  if 0x1000<=v<0x1000+len(chars):
   i=v-0x1000;s=ss[i]
   if s!=style:out.append(f'[[F{s}]]');style=s
   out.append(chars[i])
  elif v==0x8000:out.append('\n')
  elif v==0x8001:out.append(' ')
  else:out.append(f'[[{v:04x}]]')
 return ''.join(out)
def control_words(q,n):
 return tuple(v for v in q if not(0x1000<=v<0x1000+n) and v!=0x8001)
def msd_rebuild(original,rows,align32):
 n=len(rows);off=8+12*n;head=bytearray(struct.pack('>I',n)+original[4:8]);tail=bytearray()
 for k,q in rows:
  data=struct.pack('>'+str(len(q))+'H',*q);head+=struct.pack('>3I',k,off,len(data));tail+=data;off+=len(data)
 b=head+tail
 if align32:b+=bytes((-len(b))%32)
 assert msd(b)==rows
 return bytes(b)
def idpac_rebuild(original,parts,changes):
 # English case IDPAC has a 32-byte top header and 32-byte per-section headers.
 assert original[1:32]==bytes(31)
 out=bytearray(original[:32]);offset=32
 for tag,a,z in parts:
  assert a==offset+32
  q=changes.get(tag,original[a:z]);assert len(q)%32==0
  hdr=bytearray(original[offset:a]);struct.pack_into('>I',hdr,4,len(q))
  out+=hdr+q;offset=z
 assert offset==len(original)
 parsed=idpac(bytes(out))
 for tag,a,z in parsed:assert bytes(out[a:z])==changes.get(tag,next(original[x:y] for t,x,y in parts if t==tag))
 return bytes(out)
def prepare():
 rows=read_csv();bank=template_bank();result={};stats={'unique':len(rows),'filled':sum(bool(r['TR']) for r in rows),'translated':sum(bool(r['TR']) and r['TR']!=r['EN'] for r in rows),'fonts':0,'glyphs':0,'physical':0,'idd':0}
 for name,ms,mt,db,fb,parts in packs():
  rs=[r for r in rows if r['pack']==name and r['TR'] and r['TR']!=r['EN']]
  if not rs:continue
  old=msd(db);oldn=len(MAPS[name]);newfb,chars,ss,lookup=expand(name,fb,[r['TR'] for r in rs],bank)
  stats['fonts']+=newfb!=fb;stats['glyphs']+=len(chars)-oldn
  new=list(old)
  for r in rs:
   j=int(r['row']);k,q=old[j];t=r['TR'];qq=encode(t,lookup)
   if control_words(q,oldn)!=control_words(qq,len(chars)):raise AssertionError(('control words',r['id']))
   if decode_new(qq,chars,ss)!=t:raise AssertionError(('roundtrip',r['id'],repr(t),repr(decode_new(qq,chars,ss))))
   new[j]=(k,qq);stats['physical']+=1
  newdb=msd_rebuild(db,new,parts is not None)
  if parts is None:
   result[ms.relative_to(SOURCE).as_posix()]=newdb
   if newfb!=fb:result[mt.relative_to(SOURCE).as_posix()]=newfb
  else:
   original=ms.read_bytes()
   result[ms.relative_to(SOURCE).as_posix()]=idpac_rebuild(original,parts,{b'MSD\0':newdb,b'MTD\0':newfb})
   stats['idd']+=sum(t==b'IDD\0' for t,a,z in parts)
 return result,stats

