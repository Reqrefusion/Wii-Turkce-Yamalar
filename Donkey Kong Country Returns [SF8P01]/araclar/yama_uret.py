"""Compact SF8P01 Riivolution overlays: native PAK headers/MD5 and appended changed resources."""
from pathlib import Path
import sys,struct,zlib,hashlib,collections,csv,json,io,os,tempfile,re
import xml.etree.ElementTree as ET
import cikar,font_tr as ft
GAME=cikar.GAME
def sha(b):return hashlib.sha256(b).hexdigest()
def align(n,a=64):return (n+a-1)//a*a
def atomic(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists() and p.read_bytes()==data:return
 with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as h:h.write(data);name=h.name
 try:os.replace(name,p)
 finally:
  if Path(name).exists():Path(name).unlink()
def controls(s):return re.findall(r'&&|&[^;]+;|\$\d+|\n',s)
def rows():
 allrows={};hashes={}
 for p in [GAME/'ceviri/text.csv']:
  b=p.read_bytes();hashes[p.name]=sha(b)
  for r in csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')):
   assert r['id'] not in allrows and r['TR'].strip() and controls(r['TR'])==controls(r['ENGL']),r
   vals={k:v for k,v in r.items() if k not in ('TR','id','context')}
   assert sha(json.dumps(vals,ensure_ascii=False,sort_keys=True).encode('utf8'))[:24]==r['id']
   allrows[r['id']]=r
 assert len(allrows)==679
 return allrows,hashes
UK_LINES={
'Remove unsupported W** Remote extension controller':'Lütfen desteklenmeyen\nek kumandayı çıkar.',
'©2010 Nintendo':'© 2010 Nintendo',
'The file cannot be used because the data is corrupted. Would you like to delete the file?':'Veriler bozuk olduğundan dosya kullanılamıyor.\nDosyayı silmek ister misin?',
'Do you want to spend one balloon to add a player?':'Oyuncu eklemek için\nbir balon harcamak ister misin?',
'Do you want to spend one balloon to revive Diddy Kong?':"Diddy Kong'u canlandırmak için\nbir balon harcamak ister misin?",
'Do you want to spend one balloon to revive Donkey Kong?':"Donkey Kong'u canlandırmak için\nbir balon harcamak ister misin?",
'Add/Drop':'Oyuncu Ekle/Çıkar',
'5-K Blast && Bounce':'5-K Patla ve Zıpla',
'4-2 Grip && Trip':'4-2 Tutun ve Takıl',
'Donkey Kong Country: Returns':'Donkey Kong Country Returns',
'Screenshot of Donkey Kong Country: Returns':'Donkey Kong Country Returns ekran görüntüsü',
}
def uk(r):
 tr=UK_LINES.get(r['ENGL'],r['TR']) if r['ENGL']!=r['UKEN'] else r['TR']
 assert controls(tr)==controls(r['UKEN']),(r['ENGL'],r['UKEN'],tr)
 return tr
def translated_strg(raw,keys,rr):
 prefix,codes,names,vals=cikar.parse(raw);assert len(keys)==len(vals[0])
 orig=[a[:] for a in vals]
 for idx,key in enumerate(keys):
  row=rr[key]
  assert {a:vals[j][idx] for j,a in enumerate(codes)}=={a:row[a] for a in codes}
  vals[0][idx]=row['TR'];vals[codes.index('UKEN')][idx]=uk(row)
 if vals==orig:return raw
 # The native loader walks the pool by string index, then by language.
 pool=bytearray();offsets=[[] for _ in vals]
 for strings in zip(*vals,strict=True):
  first=len(pool)
  for j,text in enumerate(strings):
   if j and text==strings[0]:
    offsets[j].append(first)
    continue
   offsets[j].append(len(pool))
   data=text.encode('utf8')+bytes(1)
   pool+=struct.pack('>I',len(data))+data
 table=b''.join(struct.pack(f'>{len(ls)+1}I',sum(len(t.encode('utf8'))+1 for t in ls),*off)
                for ls,off in zip(vals,offsets))
 result=prefix+table+pool;assert cikar.parse(result)[3]==vals
 return result
def native_fonts():
 fonts={};textures={};texhash={}
 for f,rel in cikar.pak_paths():
  b,r,rb,entries=cikar.header(f)
  with f.open('rb') as h:
   for c,k,aid,l,o in entries:
    if k==b'FONT' and aid not in fonts:
     h.seek(rb+o);raw=cikar.decompress(h.read(l),c);fonts[aid]=raw;textures[ft.font_parse(raw)[1]]=None
 for f,rel in cikar.pak_paths():
  b,r,rb,entries=cikar.header(f)
  with f.open('rb') as h:
   for c,k,aid,l,o in entries:
    if k==b'TXTR' and aid in textures and textures[aid] is None:
     h.seek(rb+o);textures[aid]=cikar.decompress(h.read(l),c)
  if all(v is not None for v in textures.values()):break
 patches={};n=0
 for aid,raw in fonts.items():
  tid=ft.font_parse(raw)[1];tex=textures[tid];new,newtex,count=ft.extend(raw,tex);n+=count
  if count:
   patches[(b'FONT',aid)]=(sha(raw),new);patches[(b'TXTR',tid)]=(sha(tex),newtex)
 return patches,n
def texture_cmpd(raw, template):
 # Keep the uncompressed texture header and the separate palette/pixel streams.
 assert template[:4]==b'CMPD'
 n=struct.unpack_from('>I',template,4)[0]
 assert n in (2,3)
 desc=bytearray(template[:8]);chunks=[];pos=0
 for j in range(n):
  flag,size=struct.unpack_from('>II',template,8+j*8)
  if j==n-1:size=len(raw)-pos
  chunk=raw[pos:pos+size];pos+=size
  assert len(chunk)==size
  packed=zlib.compress(chunk,9)
  if not j or len(packed)>=size:
   packed=chunk;mode=0 if not j else 0x40000000
  else:mode=0xc0000000
  desc+=struct.pack('>II',mode|len(packed),size)
  chunks.append(packed)
 assert pos==len(raw)
 b=bytes(desc)+b''.join(chunks)
 return b.ljust(align(len(b)),b'\0')

def pack_cmpd(raw):
 c=zlib.compress(raw,9)
 if len(c)>=len(raw):c=raw
 assert len(c)<(1<<24);b=b'CMPD'+struct.pack('>III',1,0xa0000000|len(c),len(raw))+c
 return b+bytes(align(len(b))-len(b))
def span(old,new):
 # Equal 64-byte resource blocks remain outside the patch. Merge small gaps.
 p=[];start=end=None
 for i in range(0,len(old),64):
  if old[i:i+64]==new[i:i+64]:
   if start is not None and i-end>256:p.append((start,end));start=end=None
   continue
  a=i;b=min(i+64,len(old))
  while a<b and old[a]==new[a]:a+=1
  a -= a % 4  # Riivolution rounds offsets down. Include unchanged leading bytes.
  while b>a and old[b-1]==new[b-1]:b-=1
  if start is not None and a-end<=256:end=b
  else:
   if start is not None:p.append((start,end))
   start,end=a,b
 if start is not None:p.append((start,end))
 if len(new)>len(old):p.append((len(old),len(new)))
 return p
def prune_removed_parts(target,previous,current):
 # Only paths owned by the previous validated manifest may be removed.
 # Never delete arbitrary unreferenced user files or paths outside the game tree.
 old={p['file']:p for a in previous.get('archives',[]) for p in a['parts']}
 keep={p['file'] for a in current['archives'] for p in a['parts']}
 root=(target/'SF8P01/files').resolve()
 removed=[]
 for rel in sorted(old.keys()-keep):
  p=target/rel
  assert re.fullmatch(r'SF8P01/files/(?:[^/]+/)*[^/]+\.pak\.part[0-9]+',rel),rel
  assert p.resolve().is_relative_to(root) and not p.is_symlink(),rel
  if not p.exists():continue
  assert p.is_file() and sha(p.read_bytes())==old[rel]['sha'],f'Eski parça değişmiş, kaldırılmadı: {rel}'
  removed.append(p)
 for p in removed:p.unlink()
 if removed:print('Kullanılmayan eski parçalar kaldırıldı:',len(removed),flush=True)
 return len(removed)
def produce():
 rr,hashes=rows();refs=json.loads((GAME/'ceviri/source_refs.json').read_text(encoding='utf8'));by={(p,i):(aid,h,keys) for p,i,aid,h,keys in refs['refs']};fpatch,n_glyph=native_fonts();touched=set();allrefs=set()
 target=GAME/'yama/riivolution'
 previous_path=target.parent/'manifest.json'
 previous=json.loads(previous_path.read_text(encoding='utf8')) if previous_path.exists() else {}
 sys.path.insert(0,str(GAME.parent/'araclar'));import riivolution_xml
 inv=riivolution_xml.disk_envanteri('SF8P01')
 expected={d[1:] for d in inv.values() if d.lower().endswith('.pak')}
 paths=list(cikar.pak_paths())
 if not expected or len(paths)!=len(expected) or {rel for _,rel in paths}!=expected:
  raise ValueError(f"PAK kaynağı eksik veya farklı ({len(paths)}/{len(expected)})")
 root=ET.Element('wiidisc',dict(version='1',root='/riivolution'));ET.SubElement(root,'id',dict(game='SF8P',developer='01',version='0'))
 opt=ET.SubElement(ET.SubElement(ET.SubElement(root,'options'),'section',dict(name='Donkey Kong Country Returns')),'option',dict(name='Türkçe yama',id='tr',default='1'));ET.SubElement(ET.SubElement(opt,'choice',dict(name='Açık')),'patch',dict(id='tr_patch'));patch=ET.SubElement(root,'patch',dict(id='tr_patch'))
 archive=[];total=0;changes=0
 for f,rel in cikar.pak_paths():
  hdr,r,rb,entries=cikar.header(f);old=f.read_bytes();assert hashlib.md5(old[64:]).digest()==old[8:24]
  new=bytearray(old);mods=[]
  for i,(c,k,aid,l,o) in enumerate(entries):
   if k not in (b'STRG',b'FONT',b'TXTR'):continue
   if k!=b'STRG' and (k,aid) not in fpatch:continue
   raw=cikar.decompress(old[rb+o:rb+o+l],c)
   if k==b'STRG':
    key=(rel,i);record=by[key];assert record[0]==f'{aid:016x}' and record[1]==sha(raw);allrefs.add(key)
    out=translated_strg(raw,record[2],rr)
   else:
    oh,out=fpatch[(k,aid)];assert sha(raw)==oh;touched.add((k,aid))
   if out==raw:continue
   b=texture_cmpd(out,old[rb+o:rb+o+l]) if k==b'TXTR' else pack_cmpd(out)
   if len(b)<=l:
    # Keep the allocation size/offset and replace only its compressed payload.
    new[rb+o:rb+o+l]=b+old[rb+o+len(b):rb+o+l];no=o;nl=l
   else:
    no=len(new)-rb;nl=len(b);new+=b
   struct.pack_into('>I4sQII',new,r+4+i*24,1,k,aid,nl,no)
   mods.append(dict(index=i,type=k.decode(),id=f'{aid:016x}',old=sha(raw),new=sha(out),offset=no,size=nl))
  if not mods:continue
  if len(new)>len(old):new+=bytes(align(len(new),0x8000)-len(new))
  struct.pack_into('>I',new,0x58,len(new)-rb);new[8:24]=hashlib.md5(new[64:]).digest()
  parts=[]
  for i,(a,b) in enumerate(span(old,new)):
   p=f'SF8P01/files/{rel}.part{i:03d}';data=bytes(new[a:b]);atomic(target/p,data);resize=b>len(old)
   parts.append(dict(file=p,offset=a,length=len(data),sha=sha(data),resize=resize));total+=len(data)
   ET.SubElement(patch,'file',dict(disc=riivolution_xml.disc_yolu('files/'+rel,inv),external=p,offset=hex(a),length=hex(len(data)),resize='true' if resize else 'false'))
  archive.append(dict(path=rel,source=sha(old),patched=sha(new),original_size=len(old),size=len(new),mods=mods,parts=parts));changes+=len(mods)
  print(rel,len(mods),len(parts),sum(x['length'] for x in parts),flush=True)
 assert allrefs==set(by) and touched==set(fpatch) and rows()[1]==hashes
 ET.indent(root);atomic(target/'SF8P01.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True))
 m=dict(csv=hashes,source_refs=sha((GAME/'ceviri/source_refs.json').read_bytes()),keys=len(rr),refs=sum(len(x[4]) for x in refs['refs']),strg_resources=len(by),glyphs=n_glyph,changes=changes,bytes=total,archives=archive)
 prune_removed_parts(target,previous,m)
 atomic(previous_path,json.dumps(m,ensure_ascii=False,indent=2).encode('utf8'));print('COMPLETE',len(archive),changes,total,n_glyph,flush=True)
if __name__=='__main__':produce()

