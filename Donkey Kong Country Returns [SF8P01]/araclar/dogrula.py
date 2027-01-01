"""Independent SF8P01 release validation: reconstruct every PAK, native resources and glyph planes."""
from pathlib import Path
import xml.etree.ElementTree as ET
import struct,zlib,hashlib,json,collections
import cikar,font_tr as ft,yama_uret as y
def sha(b):return hashlib.sha256(b).hexdigest()
def entries(b):
 assert b[:8]==b'\0\0\0\2\0\0\0\x40'
 assert hashlib.md5(b[64:]).digest()==b[8:24]
 s,h,d=struct.unpack_from('>I',b,0x48)[0],struct.unpack_from('>I',b,0x50)[0],struct.unpack_from('>I',b,0x58)[0]
 start=128+s;data=start+h;assert data+d==len(b)
 n=struct.unpack_from('>I',b,start)[0];out=[struct.unpack_from('>I4sQII',b,start+4+24*i) for i in range(n)]
 assert all(c in (0,1) and l%64==o%64==0 and data+o+l<=len(b) for c,k,i,l,o in out)
 return start,data,out
def payload(blob,c):
 if not c:return blob
 assert blob[:4]==b'CMPD';n=struct.unpack_from('>I',blob,4)[0];p=8+8*n;parts=[]
 for i in range(n):
  cl,dl=struct.unpack_from('>II',blob,8+8*i);cl&=0xffffff
  chunk=blob[p:p+cl];assert len(chunk)==cl;p+=cl
  if cl!=dl:chunk=zlib.decompress(chunk)
  assert len(chunk)==dl;parts.append(chunk)
 return b''.join(parts)
def strg(raw):
 assert raw[:8]==b'\x87eC!\0\0\0\3'
 n,m,nn,ns=struct.unpack_from('>4I',raw,8);head=24+ns;codes=[raw[head+i*4:head+i*4+4].decode('ascii') for i in range(n)]
 p=head+4*n;start=p+4*n*(m+1);out={}
 # Streaming loader requires all languages of index i before index i+1.
 end=0
 for i in range(m):
  offsets=[struct.unpack_from('>I',raw,p+4*(j*(m+1)+1+i))[0] for j in range(n)]
  assert min(offsets)>=end,('STRG pool order',i)
  end=max(o+4+struct.unpack_from('>I',raw,start+o)[0] for o in offsets)
 for lang in codes:
  total=struct.unpack_from('>I',raw,p)[0];p+=4;ss=[];size=0
  for i in range(m):
   o=struct.unpack_from('>I',raw,p)[0];p+=4;len_=struct.unpack_from('>I',raw,start+o)[0];s=raw[start+o+4:start+o+4+len_];assert len(s)==len_ and s[-1:]==b'\0';size+=len(s);ss.append(s[:-1].decode('utf8'))
  assert size==total;out[lang]=ss
 return raw[:head+4*n],out
def verify_font(old,new,ot,nt):
 oq,oid,fmt,og,ok=ft.font_parse(old);nq,nid,nfmt,ng,nk=ft.font_parse(new);assert oid==nid and fmt==nfmt and ok==nk
 a,w,px=ft.tex_parse(ot);b,h,npx=ft.tex_parse(nt);assert a==b and h>=w
 assert ot[:6]==nt[:6] and ot[8:532]==nt[8:532] and px==npx[:w]
 assert set(og)<=set(ng)
 count=0
 for ch,g in og.items():
  if ch in ft.TR and not ft.ink(ft.crop(g,a,w,px,fmt)):continue
  gg=ng[ch];assert g[0]==gg[0] and g[5:]==gg[5:] and ft.rect(g,a,w)==ft.rect(gg,b,h)
  assert ft.crop(g,a,w,px,fmt)==ft.crop(gg,b,h,npx,fmt)
 for ch in ft.TR:
  assert ch in ng and ft.ink(ft.crop(ng[ch],b,h,npx,fmt))
  if ch not in og or not ft.ink(ft.crop(og[ch],a,w,px,fmt)):count+=1
 return count
def main():
 rr,hashes=y.rows();target=cikar.GAME/'yama/riivolution';m=json.loads((target.parent/'manifest.json').read_text(encoding='utf8'))
 assert hashes==m['csv'] and len(rr)==m['keys']==679
 invraw=(cikar.GAME/'ceviri/source_refs.json').read_bytes();assert sha(invraw)==m['source_refs'];refs=json.loads(invraw)
 table={(p,i):(aid,oh,keys) for p,i,aid,oh,keys in refs['refs']}
 font_table={(p,i):(aid,oh) for p,i,aid,oh in refs['font_refs']}
 xml=ET.parse(target/'SF8P01.xml').getroot();assert xml.find('id').attrib==dict(game='SF8P',developer='01',version='0')
 files=collections.defaultdict(list)
 for e in xml.findall('./patch/file'):
  disc=e.get('disc');assert disc.startswith('/') and not disc.startswith('/files/');files[disc[1:]].append(e)
 am={a['path']:a for a in m['archives']}
 if len(am)!=len(m['archives']) or set(am)!=set(files):
  raise ValueError("PAK manifesti ile XML uyuşmuyor veya yinelenen yol var")
 refs_parts={p['file'] for a in m['archives'] for p in a['parts']}
 actual_parts={p.relative_to(target).as_posix() for p in (target/'SF8P01').rglob('*') if p.is_file()}
 assert refs_parts==actual_parts,(sorted(actual_parts-refs_parts),sorted(refs_parts-actual_parts))
 allkeys=set();allrefs=set();fontrefs=set();ftpair={};txpair={};mods=0;total=0;nrefs=0;count=0
 paths=list(cikar.pak_paths())
 missing=sorted(set(am)-{rel for _,rel in paths})
 if missing:
  raise FileNotFoundError(f"SF8P01: {len(missing)} gerekli PAK eksik. İlk dosya: {missing[0]}. SF8P01_FILES dizinini denetleyin.")
 for f,rel in paths:
  old=f.read_bytes();r,rb,oe=entries(old);a=am.get(rel)
  if a:
   assert sha(old)==a['source'] and len(old)==a['original_size'];new=bytearray(old)+bytearray(a['size']-len(old));end=0
   es=files[rel];assert len(es)==len(a['parts'])
   for e,part in zip(es,a['parts']):
    d=(target/e.get('external')).read_bytes();off=int(e.get('offset'),0);size=int(e.get('length'),0);assert size==len(d)==part['length'] and off==part['offset']>=end and off%4==0 and sha(d)==part['sha'] and e.get('external')==part['file']
    end=off+size;assert end<=len(new) and part['resize']==(end>len(old)) and e.get('resize')==('true' if part['resize'] else 'false');new[off:end]=d;total+=size
   new=bytes(new);assert sha(new)==a['patched'];mod={x['index']:x for x in a['mods']}
  else:new=old;mod={}
  r2,rb2,ne=entries(new);assert r==r2 and rb==rb2 and len(ne)==len(oe)
  # Archive section layout, names, padding, and all unrelated header fields exact.
  assert old[:8]==new[:8] and old[24:0x58]==new[24:0x58] and old[0x5c:r]==new[0x5c:r]
  for i,(o,n) in enumerate(zip(oe,ne)):
   c,k,aid,l,off=o;nc,nk,nid,nl,no=n;assert k==nk and aid==nid
   ob=old[rb+off:rb+off+l];nb=new[rb+no:rb+no+nl]
   if i not in mod:assert o==n and ob==nb
   else:
    modr=mod[i];assert modr['type']==k.decode() and modr['id']==f'{aid:016x}' and modr['offset']==no and modr['size']==nl
    x=payload(ob,c);z=payload(nb,nc);assert sha(x)==modr['old'] and sha(z)==modr['new'] and x!=z;mods+=1
    if k==b'FONT':
     key=(aid,sha(x));ifpair=(x,z);assert key not in ftpair or ftpair[key]==ifpair;ftpair[key]=ifpair
    elif k==b'TXTR':
     key=(aid,sha(x));ifpair=(x,z);assert key not in txpair or txpair[key]==ifpair;txpair[key]=ifpair
    else:assert k==b'STRG'
   if k==b'STRG':
    key=(rel,i);aid0,oh,keys=table[key];allrefs.add(key);x=payload(ob,c);z=payload(nb,nc);assert sha(x)==oh and aid0==f'{aid:016x}'
    hp,orig=strg(x);np,now=strg(z);assert hp==np and orig.keys()==now.keys() and len(keys)==len(orig['ENGL'])
    for j,id in enumerate(keys):
     row=rr[id];allkeys.add(id);nrefs+=1
     assert {k:orig[k][j] for k in orig}=={k:row[k] for k in orig}
     assert now['ENGL'][j]==row['TR'] and now['UKEN'][j]==y.uk(row)
     for other in orig.keys()-{'ENGL','UKEN'}:assert orig[other][j]==now[other][j]
   elif k==b'FONT':
    key=(rel,i);aid0,oh=font_table[key];assert aid0==f'{aid:016x}' and sha(payload(ob,c))==oh;fontrefs.add(key)
  count+=1
  if count%10==0:print('verified',count,flush=True)
 assert allkeys==set(rr) and allrefs==set(table) and fontrefs==set(font_table) and mods==m['changes'] and total==m['bytes'] and nrefs==m['refs']
 from font_varliklari import plans,key,verify as asset_verify
 asset_refs={(r["path"],r["index"],kind,r["old"]) for p in plans().values() for kind,k in (("FONT","font_refs"),("TXTR","texture_refs")) for r in p[k]}
 manifest_refs={(a["path"],r["index"],r["type"],r["old"]) for a in m["archives"] for r in a["mods"] if r["type"] in ("FONT","TXTR")}
 assert asset_refs==manifest_refs and len(asset_refs)==738
 glyphs=0
 asset_keys=set()
 for (aid,oldsha),(old,new) in ftpair.items():
  tid=ft.font_parse(old)[1];pairs=[p for (t,h),p in txpair.items() if t==tid];assert len(pairs)==1
  n=verify_font(old,new,*pairs[0]);asset_keys.add(key(old,pairs[0][0]));assert asset_verify(old,pairs[0][0],new,pairs[0][1])==n
  glyphs+=n
 assert glyphs==m['glyphs'] and asset_keys==plans().keys()
 print('HATA 0',len(rr),'keys',nrefs,'references',len(allrefs),'STRG resources',len(fontrefs),'FONT references',glyphs,'native glyphs',len(am),'patched PAK',mods,'modified assets',total,'patch bytes')
if __name__=='__main__':main()

