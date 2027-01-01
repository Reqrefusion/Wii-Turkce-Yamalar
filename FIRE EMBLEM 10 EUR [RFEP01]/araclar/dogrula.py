"""Independent native RFEP01 validation against the release snapshot, all unfilled text exact."""
import json,struct,hashlib,re,xml.etree.ElementTree as ET
import cikar,font_tr as ft,yama_uret as y,home_menu as hm,home_dogrula as hd,graphics_menu as gm,graphics_dogrula as gd,menu_extra as me,menu_extra_dogrula as md,menu_extra2 as me2,menu_extra2_dogrula as md2,menu_extra3_dogrula as md3
def sha(b):return hashlib.sha256(b).hexdigest()
def message(b):
 length,nbytes,nrel,nkeys=struct.unpack_from('>4I',b);assert length==len(b) and nrel==0
 table=32+nbytes;names=table+nkeys*8
 out=[]
 for i in range(nkeys):
  off,key=struct.unpack_from('>II',b,table+8*i);assert off<nbytes and off%4==0 and names+key<len(b)
  label=b[names+key:b.index(b'\0',names+key)];text=b[32+off:b.index(b'\0',32+off,table)]
  out.append((label,text))
 return b[32:table],b[names:],out
# Independently validate the exact two approved line edits; derive the second
# native line-wrap from its words, not from a producer's emitted manifest.
def render_expected(id,source,tr):
 tags=lambda s:re.findall(r'\[\[([0-9A-F]+)\]\]',s)
 assert tags(source)==tags(tr)
 if re.findall(r'\[\[[0-9A-F]+\]\]|\n',source)==re.findall(r'\[\[[0-9A-F]+\]\]|\n',tr):return tr
 assert sha(source.encode('utf8'))[:24]==id
 digest=sha(tr.encode('utf8'))
 if id=='977608069214572d6a39b172':
  assert digest=='ac903574f6065d7226c64ea8ddb8c99e1e5489b47a59ab777fcc7e6200a6af80' and source.count('\n')==1 and tr.count('\n')==0
  return tr
 assert id=='2b01dd3e8ecad3b44f2d98c9' and digest=='f8e0d6b2bccd430af7095323c1838f93ac85e6b5af59fa62631ce01609050e4b'
 first,second,third=tr.split('\n');second,lastword=second.rsplit(' ',1);assert lastword=='için'
 final='\n'.join((first,second,lastword+' '+third));assert final.replace('\n',' ')==tr.replace('\n',' ') and tags(final)==tags(tr)
 return final

def verify_line_widths(target,rows):
 # Font-specific advances read independently from the native 16-byte table.
 # Bounds come from the widest real source lines in the same chapter, measured
 # respectively with talk/talk_w/system/system_w (not prior Turkish text).
 limits={'977608069214572d6a39b172':(421,333,452,351),'2b01dd3e8ecad3b44f2d98c9':(422,339,458,356)}
 for j,font in enumerate(('talk','talk_w','system','system_w')):
  raw=ft.lz10((target/'RFEP01/files/Fonts'/f'{font}.cms').read_bytes());start=struct.unpack_from('>H',raw,34)[0];end=struct.unpack_from('>I',raw,36)[0];advance={}
  for off in range(start,end-15,16):
   code=struct.unpack_from('>H',raw,off)[0]
   if not code:break
   advance[code]=raw[off+12]
  for id,limit in limits.items():
   r=rows[id];rendered=render_expected(id,r['EN'],r['TR'])
   if cikar.tokens(r['EN'])==cikar.tokens(r['TR']):continue
   widths=[]
   for line in re.sub(r'\[\[[0-9A-F]+\]\]','',rendered).split('\n'):
    encoded=ft.encode_text(line);i=0;w=0
    while i<len(encoded):
     code=encoded[i];i+=1
     if code==0x81:code=code*256+encoded[i];i+=1
     assert code in advance;w+=advance[code]
    widths.append(w)
   assert max(widths)<=limit[j],(font,id,widths,limit[j]);print('LF REFLOW HATA 0',font,id,widths,limit[j])

def expect(parts,translations):
 # Native control tags serialized in source_refs; every translated segment
 # retains the original exact control sequence and physical line count.
 out=bytearray();nfill=nchg=0
 for id,source in parts:
  tr=translations.get(id,'') if id else ''
  if not tr or tr==source:out+=cikar.orig_encode(source);nfill+=bool(tr);continue
  tr=render_expected(id,source,tr);nfill+=1;nchg+=1
  pos=0
  for m in re.finditer(r'\[\[([0-9A-F]+)\]\]',tr):
   out+=ft.encode_text(tr[pos:m.start()]);out+=bytes.fromhex(m[1]);pos=m.end()
  out+=ft.encode_text(tr[pos:])
 return bytes(out),nfill,nchg
def main(target=None):
 from pathlib import Path
 target=Path(target) if target is not None else cikar.GAME/'yama/riivolution';m=json.loads((target.parent/'manifest.json').read_text(encoding='utf8'))
 refs_raw=(cikar.GAME/'ceviri/source_refs.json').read_bytes();assert sha(refs_raw)==m['source_refs'];refs=json.loads(refs_raw)
 rr,hashes=y.snapshot();assert len(rr)==m['keys']==21051;assert hashes==m['csv'], 'CSV snapshot differs: rebuild after redaction';tr=m['translations'];assert len(tr)==m['filled'] and tr=={k:r['TR'] for k,r in rr.items() if r['TR']}
 for k,t in tr.items():render_expected(k,rr[k]['EN'],t)
 assert m.get('user_csv_sha256')=={n:sha((cikar.GAME/'ceviri'/n).read_bytes()) for n in ('metin.csv','graphics_labels.csv','home.csv','menu_extra.csv','menu_extra2.csv')}
 assert m.get('native_reflow')=={k:render_expected(k,rr[k]['EN'],tr[k]) for k in ('977608069214572d6a39b172','2b01dd3e8ecad3b44f2d98c9') if k in tr and render_expected(k,rr[k]['EN'],tr[k])!=tr[k]}
 assert m['partial']==(len(tr)<len(rr))
 xml=ET.parse(target/'RFEP01.xml').getroot();assert xml.find('id').attrib==dict(game='RFEP',developer='01')
 dosyalar=[e for e in xml.findall('./patch/file') if not e.get('disc').startswith(('/Movie/Caption/','/intro/','/window/logo_en'))];paths={e.get('disc'):e.get('external') for e in dosyalar};assert len(paths)==len(dosyalar)
 entries={x['path']:x for x in m['files']};fonts=m['fonts'];home=m.get('home',{});gfx=m.get('graphics',{});menu=m.get('menu_extra',{});menu2=m.get('menu_extra2',{});assert set(paths)=={'/'+p for p in set(entries)|set(fonts)|set(home)|set(gfx)|set(menu)|set(menu2)}
 known=set();nfill=nchg=changed_entries=nontext=untouched=total=0
 for f in refs['files']:
  rel='Mess/'+f['file'];old=(cikar.SOURCE/rel).read_bytes();assert sha(old)==f['sha']
  od,on,orows=message(old);assert len(orows)==f['records'];mp={bytes.fromhex(k):(oh,parts) for k,oh,parts in f['translated']}
  if rel in entries:
   a=entries[rel];new=(target/paths['/'+rel]).read_bytes();assert sha(new)==a['output'] and sha(old)==a['source'] and len(new)==a['bytes'];total+=len(new)
  else:new=old
  nd,nn,nrows=message(new);assert od==nd[:len(od)] and on==nn and len(orows)==len(nrows)
  for (ok,ov),(nk,nv) in zip(orows,nrows):
   assert ok==nk
   if ok not in mp:assert ov==nv;nontext+=1;continue
   oh,parts=mp[ok];assert sha(ov)==oh and cikar.orig_encode(''.join(s for _,s in parts))==ov
   for id,s in parts:
    if id:known.add(id);assert rr[id]['EN']==s
   ex,fi,ch=expect(parts,tr);assert ex==nv,(rel,ok,ex,nv);nfill+=fi;nchg+=ch
   if ov==nv:untouched+=1
   else:changed_entries+=1
 assert known==set(rr);assert changed_entries==m['stats']['changed_entries'] and nfill==m['stats']['filled_refs'] and nchg==m['stats']['changed_refs']
 chars=set('ÇĞİÖŞÜçğıöşü');changed=0
 for rel,a in fonts.items():
  orig=(cikar.SOURCE/rel).read_bytes();new=(target/paths['/'+rel]).read_bytes();assert sha(orig)==a['source'] and sha(new)==a['output'] and len(new)==a['bytes'];total+=len(new)
  raw=ft.lz10(orig);nr=ft.lz10(new);assert sha(nr)==a['raw']
  from font_varliklari import verify as verify_assets
  assert verify_assets(raw,nr,rel,orig)==6
  oo,ow,oh,os,on,og=ft.parse(raw);no,nw,nh,ns,nn,ng=ft.parse(nr)
  assert (ow,oh,os)==(nw,nh,ns) and nn==on+1 and raw[oo:]==nr[no:no+len(raw)-oo]
  newcodes={ft.TR_MAP[c] for c in ft.NEW};assert {k:g for k,g in og.items() if k not in newcodes}=={k:g for k,g in ng.items() if k not in newcodes}
  for c in chars:
   code=ft.TR_MAP[c];assert code in ng and ft.clean(ft.crop(nr,ng[code]))
   if c in ft.NEW:assert ng[code][1]==on;changed+=1
  assert a['glyphs']==6
 verify_line_widths(target,rr)
 if home:
  files={}
  for rel,a in home.items():
   b=(target/paths['/'+rel]).read_bytes()
   assert sha((hm.SOURCE/rel).read_bytes())==a['source'] and sha(b)==a['output'] and len(b)==a['bytes']
   files[rel]=b;total+=len(b)
  print('HOME HATA 0',hd.verify_home(cikar.GAME,hm.SOURCE,files))
 if gfx:
  files={}
  for rel,a in gfx.items():
   b=(target/paths['/'+rel]).read_bytes()
   assert sha((gm.SOURCE/rel).read_bytes())==a['source'] and sha(b)==a['output'] and len(b)==a['bytes']
   files[rel]=b;total+=len(b)
  print('GFX HATA 0',gd.verify_graphics(cikar.GAME,gm.SOURCE,files))
 if menu:
  assert sha((cikar.GAME/'ceviri/menu_extra.csv').read_bytes())==m['menu_extra_csv_sha256'];files={}
  for rel,a in menu.items():
   b=(target/paths['/'+rel]).read_bytes();assert sha((me.SOURCE/rel).read_bytes())==a['source'] and sha(b)==a['output'] and len(b)==a['bytes'];files[rel]=b;total+=len(b)
  files,stats3=md3.verify(cikar.GAME,me.SOURCE,files);print('MENU EXTRA3 SUMMARY HATA 0',stats3)
  print('MENU EXTRA SUMMARY HATA 0',md.verify(cikar.GAME,me.SOURCE,files))
 if menu2:
  assert sha((cikar.GAME/'ceviri/menu_extra2.csv').read_bytes())==m['menu_extra2_csv_sha256'];files={}
  for rel,a in menu2.items():
   b=(target/paths['/'+rel]).read_bytes();assert sha((me2.SOURCE/rel).read_bytes())==a['source'] and sha(b)==a['output'] and len(b)==a['bytes'];files[rel]=b;total+=len(b)
  print('MENU EXTRA2 SUMMARY HATA 0',md2.verify(cikar.GAME,me2.SOURCE,files))
 import native_graphics_inputs as NI
 NI.verify(cikar.GAME,target/'RFEP01/files')
 assert total==m['bytes']
 print('HATA 0',len(tr),'/',len(rr),'filled segments',nfill,'filled uses',nchg,'changed uses',changed_entries,'native changed entries',nontext,'original nontext',untouched,'other text entries exact',changed,'Turkish font additions',total,'bytes', 'CSV advanced since snapshot' if hashes!=m['csv'] else 'snapshot current')
if __name__=='__main__':main()

