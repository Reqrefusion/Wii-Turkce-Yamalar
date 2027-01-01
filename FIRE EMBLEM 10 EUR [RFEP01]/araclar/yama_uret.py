"""RFEP01 partial/full native text patch producer. Unfilled strings remain original."""
from pathlib import Path
import collections,csv,hashlib,io,json,os,re,struct,sys,tempfile
import xml.etree.ElementTree as ET
import cikar,font_tr as ft,home_menu as hm,graphics_menu as gm,menu_extra as me,menu_extra2 as me2,menu_extra3 as me3
GAME=cikar.GAME
def sha(b):return hashlib.sha256(b).hexdigest()
def atomic(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists() and p.read_bytes()==b:return
 with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(b);name=f.name
 try:os.replace(name,p)
 finally:
  if Path(name).exists():Path(name).unlink()
# Two reviewed, exact user-edit exceptions. All other translations retain the
# original LF and native opcode sequence. These records only move visible LF.
LF_EXCEPTIONS={
 '977608069214572d6a39b172':'ac903574f6065d7226c64ea8ddb8c99e1e5489b47a59ab777fcc7e6200a6af80',
 '2b01dd3e8ecad3b44f2d98c9':'f8e0d6b2bccd430af7095323c1838f93ac85e6b5af59fa62631ce01609050e4b'}
USER_CSV=('metin.csv','graphics_labels.csv','home.csv','menu_extra.csv','menu_extra2.csv')
def user_csv_hashes():return {n:sha((GAME/'ceviri'/n).read_bytes()) for n in USER_CSV}
def render_translation(id,source,tr):
 if cikar.tokens(source)==cikar.tokens(tr):return tr
 assert id in LF_EXCEPTIONS and sha(source.encode('utf8'))[:24]==id and sha(tr.encode('utf8'))==LF_EXCEPTIONS[id],(id,'unreviewed LF difference')
 assert cikar.TAG.findall(source)==cikar.TAG.findall(tr),(id,'opcode change')
 if id=='2b01dd3e8ecad3b44f2d98c9':
  assert tr.count(' için\nmükemmel')==1
  out=tr.replace(' için\nmükemmel','\niçin mükemmel',1)
  assert out.replace('\n',' ')==tr.replace('\n',' ') and cikar.TAG.findall(out)==cikar.TAG.findall(tr)
  return out
 return tr
def snapshot():
 rr={};hashes={}
 for p in [GAME/'ceviri/metin.csv']:
  b=p.read_bytes();hashes[p.name]=sha(b)
  for r in csv.DictReader(io.StringIO(b.decode('utf-8-sig'),newline='')):
   assert r['id'] not in rr
   if r['TR']:render_translation(r['id'],r['EN'],r['TR'])
   rr[r['id']]=r
 assert len(rr)==21051
 return rr,hashes
def encode_new(txt):
 out=bytearray();last=0
 for m in cikar.TAG.finditer(txt):out+=ft.encode_text(txt[last:m.start()])+bytes.fromhex(m[1]);last=m.end()
 out+=ft.encode_text(txt[last:]);return bytes(out)
def materialize(parts,rr):
 out=bytearray();changed=0;filled=0
 for id,s in parts:
  if id is None:out+=cikar.orig_encode(s);continue
  row=rr[id];assert row['EN']==s
  tr=row['TR']
  if tr:filled+=1
  if tr and tr!=s:
   out+=encode_new(render_translation(id,s,tr));changed+=1
  else:out+=cikar.orig_encode(s)
 return bytes(out),changed,filled
def build_message(b,ref,rr):
 assert sha(b)==ref['sha']
 records=cikar.parse(b);assert len(records)==ref['records'];recs={bytes.fromhex(key):(oh,parts) for key,oh,parts in ref['translated']}
 size,ds,fix,n=struct.unpack_from('>4I',b);pos=32+ds;names=pos+8*n;data=bytearray(b[32:pos]);table=bytearray();pool={}
 counts=collections.Counter()
 for key,raw,d,x in records:
  dst=d
  if key in recs:
   oh,parts=recs[key];assert sha(raw)==oh and cikar.orig_encode(''.join(s for id,s in parts))==raw
   out,nchg,nfilled=materialize(parts,rr);counts['filled_refs']+=nfilled;counts['changed_refs']+=nchg
   if out!=raw:
    if out not in pool:
     dst=len(data);assert dst%4==0;data+=out+b'\0';data+=bytes(-len(data)%4);pool[out]=dst
    else:dst=pool[out]
    counts['changed_entries']+=1
  table+=struct.pack('>II',dst,x)
 if not counts['changed_entries']:return b,dict(counts)
 hdr=bytearray(b[:32]);struct.pack_into('>II',hdr,0,32+len(data)+len(table)+len(b[names:]),len(data))
 result=bytes(hdr)+data+table+b[names:];assert len(cikar.parse(result))==len(records)
 return result,dict(counts)
FONTNAMES=('talk','talk_w','system','system_w','alpha','alpha_w','fe_font','fe_font_w','ruby','debug')
def fonts(target):
 output={}
 for name in FONTNAMES:
  rel=f'Fonts/{name}.cms';src=(cikar.SOURCE/rel).read_bytes();raw=ft.lz10(src);new,added=ft.extend(raw,rel);dst=target/f'RFEP01/files/{rel}'
  # Reuse already byte-verified output after first native generation.
  if dst.exists():
   b=dst.read_bytes()
   try:match=ft.lz10(b)==new
   except Exception:match=False
  else:match=False
  if not match:b=ft.compress(new);atomic(dst,b)
  output[rel]=dict(source=sha(src),output=sha(b),raw=sha(new),glyphs=len(added),bytes=len(b))
 return output
def release(full=False,target=None):
 user_hashes=user_csv_hashes();rr,hashes=snapshot();filled=sum(bool(r['TR']) for r in rr.values());assert filled and (not full or filled==len(rr))
 refs_raw=(GAME/'ceviri/source_refs.json').read_bytes();refs=json.loads(refs_raw);target=Path(target) if target is not None else GAME/'yama/riivolution'
 sys.path.insert(0,str(GAME.parent/'araclar'));import riivolution_xml
 env=riivolution_xml.disk_envanteri('RFEP01')
 root=ET.Element('wiidisc',dict(version='1',root='/riivolution'));ET.SubElement(root,'id',dict(game='RFEP',developer='01'))
 op=ET.SubElement(ET.SubElement(ET.SubElement(root,'options'),'section',dict(name='Fire Emblem: Radiant Dawn')),'option',dict(name='Türkçe yama' if filled==len(rr) else 'Türkçe yama (kısmi)',id='tr',default='1'))
 ET.SubElement(ET.SubElement(op,'choice',dict(name='Açık')),'patch',dict(id='tr_patch'));patch=ET.SubElement(root,'patch',dict(id='tr_patch'))
 entries=[];allkeys=set();counts=collections.Counter()
 for f in refs['files']:
  rel='Mess/'+f['file'];b=(cikar.SOURCE/rel).read_bytes();a,stat=build_message(b,f,rr);counts.update(stat)
  for key,oh,parts in f['translated']:
   allkeys.update(id for id,_ in parts if id is not None)
  if a==b:continue
  external='RFEP01/files/'+rel;atomic(target/external,a);ET.SubElement(patch,'file',dict(disc=riivolution_xml.disc_yolu('files/'+rel,env),external=external))
  entries.append(dict(path=rel,source=sha(b),output=sha(a),bytes=len(a),**stat));print(rel,stat,flush=True)
 assert allkeys==set(rr)
 fs=fonts(target)
 for rel,info in fs.items():ET.SubElement(patch,'file',dict(disc=riivolution_xml.disc_yolu('files/'+rel,env),external='RFEP01/files/'+rel))
 home=hm.build_home(root=GAME,source=hm.SOURCE);home_meta={}
 for rel,b in sorted(home.items()):
  external='RFEP01/files/'+rel;atomic(target/external,b)
  ET.SubElement(patch,'file',dict(disc=riivolution_xml.disc_yolu('files/'+rel,env),external=external,resize='true'))
  home_meta[rel]=dict(source=sha((hm.SOURCE/rel).read_bytes()),output=sha(b),bytes=len(b))
 gfx=gm.build_graphics(root=GAME,source=gm.SOURCE);gfx_meta={}
 for rel,b in sorted(gfx.items()):
  external='RFEP01/files/'+rel;atomic(target/external,b)
  ET.SubElement(patch,'file',dict(disc=riivolution_xml.disc_yolu('files/'+rel,env),external=external,resize='true'))
  gfx_meta[rel]=dict(source=sha((gm.SOURCE/rel).read_bytes()),output=sha(b),bytes=len(b))
 menu=me3.apply(me.build(root=GAME,source=me.SOURCE),root=GAME,source=me.SOURCE);menu_meta={}
 for rel,b in sorted(menu.items()):
  assert rel not in gfx_meta and rel not in home_meta
  external='RFEP01/files/'+rel;atomic(target/external,b)
  ET.SubElement(patch,'file',dict(disc=riivolution_xml.disc_yolu('files/'+rel,env),external=external,resize='true'))
  menu_meta[rel]=dict(source=sha((me.SOURCE/rel).read_bytes()),output=sha(b),bytes=len(b))
 menu2=me2.build(root=GAME,source=me2.SOURCE);menu2_meta={}
 for rel,b in sorted(menu2.items()):
  assert rel not in gfx_meta and rel not in home_meta and rel not in menu_meta
  external='RFEP01/files/'+rel;atomic(target/external,b)
  ET.SubElement(patch,'file',dict(disc=riivolution_xml.disc_yolu('files/'+rel,env),external=external,resize='true'))
  menu2_meta[rel]=dict(source=sha((me2.SOURCE/rel).read_bytes()),output=sha(b),bytes=len(b))
 assert snapshot()[1]==hashes and user_csv_hashes()==user_hashes,'CSV changed during native build; regenerate after freeze'
 m=dict(csv=hashes,user_csv_sha256=user_hashes,native_reflow={k:render_translation(k,r['EN'],r['TR']) for k,r in rr.items() if k in LF_EXCEPTIONS and r['TR'] and render_translation(k,r['EN'],r['TR'])!=r['TR']},source_refs=sha(refs_raw),keys=len(rr),filled=filled,changed=sum(bool(r['TR'] and r['TR']!=r['EN']) for r in rr.values()),partial=filled<len(rr),translations={k:r['TR'] for k,r in rr.items() if r['TR']},stats=dict(counts),files=entries,fonts=fs,home=home_meta,graphics=gfx_meta,menu_extra=menu_meta,menu_extra_csv_sha256=sha((GAME/'ceviri/menu_extra.csv').read_bytes()),menu_extra2=menu2_meta,menu_extra2_csv_sha256=sha((GAME/'ceviri/menu_extra2.csv').read_bytes()),bytes=sum(a['bytes'] for a in entries)+sum(a['bytes'] for a in fs.values())+sum(a['bytes'] for a in home_meta.values())+sum(a['bytes'] for a in gfx_meta.values())+sum(a['bytes'] for a in menu_meta.values())+sum(a['bytes'] for a in menu2_meta.values()))
 import altyazi  # ara video altyazıları (manifest dışı)
 for ad,b in altyazi.uret(cikar.SOURCE)[0].items():
  rel='Movie/Caption/'+ad;atomic(target/('RFEP01/files/'+rel),b);ET.SubElement(patch,'file',dict(disc='/'+rel,external='RFEP01/files/'+rel))
 import sinif_adlari  # sınıf tanıtım resimleri (manifest dışı)
 for rel,b in sinif_adlari.uret(cikar.SOURCE)[0].items():
  atomic(target/('RFEP01/files/'+rel),b);ET.SubElement(patch,'file',dict(disc='/'+rel,external='RFEP01/files/'+rel))
 for rel in ('window/logo_en.cms','window/logo_en_w.cms'):  # açılış ekranı: araclar/strap_ortak.py üretir
  if (target/('RFEP01/files/'+rel)).is_file():ET.SubElement(patch,'file',dict(disc='/'+rel,external='RFEP01/files/'+rel))
 ET.indent(root);atomic(target.parent/'manifest.json',json.dumps(m,ensure_ascii=False,indent=2).encode('utf8'));atomic(target/'RFEP01.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True))
 print('PRODUCED',filled,'/',len(rr),'segments',counts,len(entries),'message files',len(fs),'fonts',m['bytes'],'bytes',flush=True)
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--full',action='store_true');a=ap.parse_args();release(a.full)

