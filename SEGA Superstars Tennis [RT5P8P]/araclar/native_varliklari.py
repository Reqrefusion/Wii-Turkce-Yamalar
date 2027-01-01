"""Native translated PTEX/FONT, RFNT/I4 and CMPR/RGBA8 masks; no original atlas or media."""
import hashlib,json,struct
from pathlib import Path
from functools import lru_cache
BASE=Path(__file__).resolve().parents[1]/'varliklar/native'
from PIL import Image
ROOT=BASE.parents[1]
sha=lambda b:hashlib.sha256(b).hexdigest()
def u16(b,p):return struct.unpack_from('>H',b,p)[0]
def u32(b,p):return struct.unpack_from('>I',b,p)[0]
@lru_cache(None)
def plans():return json.loads((BASE/'plan.json').read_text(encoding='utf8'))
class Native:
 def __init__(self,d):
  self.offset=d.index(b'RFNT');length=u32(d,self.offset+8);b=d[self.offset:self.offset+length];self.b=b;self.length=length
  assert b[:8]==b'RFNT\xfe\xff\x01\x04' and len(b)==length
  p=u16(b,12);decl=u16(b,14);self.blocks={}
  while p<len(b):
   tag=b[p:p+4];n=u32(b,p+4);assert n>=8 and p+n<=len(b);self.blocks[p]=(tag,n);p+=n
  assert p==len(b) and len(self.blocks)==decl
  fin=next(p for p,(t,n) in self.blocks.items() if t==b'FINF');self.tglp=next(p for p,(t,n) in self.blocks.items() if t==b'TGLP');self.cwdh=next(p for p,(t,n) in self.blocks.items() if t==b'CWDH')
  assert u32(b,fin+16)==self.tglp+8 and u32(b,fin+20)==self.cwdh+8
  t=self.tglp;c=self.cwdh
  self.first,self.last=struct.unpack_from('>HH',b,c+8);assert u32(b,c+12)==0
  self.cw,self.ch,_,_=struct.unpack_from('>4B',b,t+8)
  self.ss=u32(b,t+12);self.sheets,self.fmt,self.rows,self.cols,self.tw,self.th,self.ptr=struct.unpack_from('>6HI',b,t+16)
  assert self.fmt==0 and self.ss==self.tw*self.th//2 and self.last<self.sheets*self.rows*self.cols and self.ptr+self.ss*self.sheets<=t+self.blocks[t][1]
  cmaps={p for p,(tag,n) in self.blocks.items() if tag==b'CMAP'};self.cmap={};seen=set();p=u32(b,fin+24)-8
  while p>=0:
   assert p in cmaps and p not in seen;seen.add(p)
   lo,hi,m=struct.unpack_from('>HHH',b,p+8);n=self.blocks[p][1]
   if m==0:
    start=u16(b,p+20);pairs=[(cp,start+cp-lo) for cp in range(lo,hi+1)]
   elif m==1:
    assert 20+2*(hi-lo+1)<=n;pairs=[(cp,u16(b,p+20+2*(cp-lo))) for cp in range(lo,hi+1)]
   else:
    assert m==2;count=u16(b,p+20);assert 22+count*4<=n
    pairs=[struct.unpack_from('>HH',b,p+22+4*i) for i in range(count)]
    assert pairs==sorted(pairs) and len({x for x,y in pairs})==count and all(lo<=cp<=hi for cp,gid in pairs)
   for cp,gid in pairs:
    if gid==65535:continue
    assert self.first<=gid<=self.last and cp not in self.cmap;self.cmap[cp]=gid
   q=u32(b,p+16);p=q-8 if q else -1
  assert seen==cmaps
 def metric(self,gid):return struct.unpack_from('>bBB',self.b,self.cwdh+16+3*(gid-self.first))
 def cell(self,gid):
  sheet,k=divmod(gid,self.rows*self.cols);return [sheet,1+k%self.rows*(self.cw+1),1+k//self.rows*(self.ch+1)]
 def addresses(self,gid):
  sheet,x,y=self.cell(gid);assert x+self.cw<=self.tw and y+self.ch<=self.th
  for yy in range(y,y+self.ch):
   for xx in range(x,x+self.cw):yield self.ptr+sheet*self.ss+((yy//8)*(self.tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2,240 if xx%2==0 else 15
 def pixels(self,gid):return bytes(self.b[o]>>4 if mask==240 else self.b[o]&15 for o,mask in self.addresses(gid))
 def geometry(self):return {k:getattr(self,k) for k in ('offset','length','first','last','cw','ch','fmt','ss','sheets','tw','th','ptr','rows','cols')}
def pgm(path,w,h):
 t=' '.join(s.split('#',1)[0] for s in path.read_text(encoding='ascii').splitlines()).split()
 assert t[:4]==['P2',str(w),str(h),'15'];v=bytes(map(int,t[4:]));assert len(v)==w*h and any(v) and max(v)<=15
 return v


def image(path,mode,w,h):
 with Image.open(BASE/path) as im:
  assert im.mode==mode and im.size==(w,h);return im.copy()
@lru_cache(maxsize=512)
def glyph_image(path,w,h):return image(path,'RGBA',w,h)
def entry_plan(entry,ptex,fonts):
 p=plans()['fonts'][f'{entry:08x}'];assert p['source_ptex_sha256']==sha(ptex) and p['source_font_sha256']==sha(fonts);return p
def glyph_input(entry,ptex,fonts,fid,cp):
 r=entry_plan(entry,ptex,fonts)['glyphs'][f'{fid:08x}:{cp:04x}'];g=r['record'];return glyph_image(r['mask'],g[4],g[5]),tuple(r['input_record'])
def glyph_check(entry,ptex,fonts,fid,cp,g):
 r=entry_plan(entry,ptex,fonts)['glyphs'][f'{fid:08x}:{cp:04x}'];assert list(g)==r['record']
def verify_game_fonts(entry,oldpt,newpt,oldft,newft):
 import font
 old=font.parse_font(oldft);new=font.parse_font(newft);a,b=font.parse_tex(oldpt),font.parse_tex(newpt)
 physical={}
 for h,(info,rows) in new.items():
  oldcodes={r[1] for r in old[h][1]}
  physical.update({(h,g[1]):g for g in rows if g[1] not in oldcodes})
 if not physical:
  assert oldpt==newpt and oldft==newft;return 0
 p=entry_plan(entry,oldpt,oldft);assert {f'{h:08x}:{cp:04x}' for h,cp in physical}==p['glyphs'].keys()
 pages={}
 for (h,cp),g in physical.items():
  r=p['glyphs'][f'{h:08x}:{cp:04x}'];assert tuple(r['record'])==g
  th,_,x,y,w,hg,*_=g;info,raw=b[th];assert th not in a and info[1]==2
  if th not in pages:pages[th]=(Image.new('RGBA',info[4:6]),[])
  page,areas=pages[th];rect=(x,y,x+w,y+hg)
  assert 0<=x<x+w<=page.width and 0<=y<y+hg<=page.height and all(rect[2]<=A or B<=rect[0] or rect[3]<=C or D<=rect[1] for A,C,B,D in areas)
  areas.append(rect);page.paste(glyph_image(r['mask'],w,hg),(x,y))
 assert set(pages)==b.keys()-a.keys()
 for th,(page,_) in pages.items():assert font.encode_atlas(page)==b[th][1]
 return len(physical)
def verify_provenance(resource,rec):
 import font
 from format import chunks
 P=plans()['provenance'];seen=set();cache={}
 for key,p in P.items():
  assert sha(json.dumps(p,sort_keys=True,separators=(',',':')).encode())==key
  entry=int(p['entry'],16);fid=int(p['font'],16);g=tuple(p['glyph']);th=g[0]
  if entry not in cache:
   o,s,*_=rec[entry];raw=resource[o:o+s];parts={m:d for m,pos,d in chunks(raw)}
   cache[entry]=(sha(raw),font.parse_font(parts[b'FONT']),font.parse_tex(parts[b'PTEX']),{})
   if len(cache)>12:
    last=cache.pop(next(iter(cache)))
  es,fonts,tex,decoded=cache[entry];info,raw=tex[th];assert es==p['source_entry_sha256'] and g in fonts[fid][1] and list(info)==p['atlas_info'] and sha(raw)==p['source_atlas_sha256']
  if th not in decoded:decoded[th]=font.decode_atlas(info,raw)
  _,cp,x,y,w,h,*_=g;crop=decoded[th].crop((x,y,x+w,y+h))
  assert sha(crop.tobytes())==p['source_crop_sha256']
  seen.add(key)
 assert seen=={k for p in plans()['fonts'].values() for r in p['glyphs'].values() for k in r['provenance']}
 return len(seen)
def home_glyph_input(f,cp):
 p=plans()['home_fonts'][sha(f)];r=next(r for r in p['glyphs'] if r['codepoint']==cp);g=p['output_geometry']
 data=pgm(BASE/r['mask'],g['cw'],g['ch'])
 return r['metrics'],Image.frombytes('L',(g['cw'],g['ch']),bytes(v*17 for v in data))
def verify_home(a0,b0):
 p=plans()['home_fonts'][sha(a0)];a,b=Native(a0),Native(b0)
 assert a.geometry()==p['source_geometry'] and b.geometry()==p['output_geometry'] and len(a.blocks)==p['source_blocks'] and len(b.blocks)==p['output_blocks']
 target={r['codepoint']:r['gid'] for r in p['glyphs']};assert b.cmap==a.cmap|target and not a.cmap.keys()&target.keys() and set(target.values())==set(range(a.last+1,b.last+1))
 expected=bytearray(a.b[a.ptr:a.ptr+a.ss*a.sheets]);expected+=bytes(b.ss*b.sheets-len(expected));touched={}
 for r in p['glyphs']:
  gid=r['gid'];assert b.cell(gid)==r['roi'] and b.metric(gid)==tuple(r['metrics'])
  data=pgm(BASE/r['mask'],b.cw,b.ch);assert b.pixels(gid)==data
  for (o,m),v in zip(b.addresses(gid),data):
   k=o-b.ptr;assert not touched.get(k,0)&m;touched[k]=touched.get(k,0)|m;expected[k]=(expected[k]&~m)|(v<<4 if m==240 else v)
 for gid in range(a.first,a.last+1):assert a.metric(gid)==b.metric(gid)
 assert bytes(expected)==b.b[b.ptr:b.ptr+b.ss*b.sheets]
 return len(target)
def label_key(q,text):return sha(q)+':'+sha(text.encode('utf8'))
def i4_info(q):
 assert q[:4]==bytes.fromhex('0020af30') and u32(q,4)==1
 t=u32(q,8);hdr,pal=struct.unpack_from('>II',q,t);h,w,fmt,off=struct.unpack_from('>HHII',q,hdr)
 assert pal==0 and fmt==0 and w%8==h%8==0 and off+w*h//2==len(q)
 return w,h,off
def i4_addr(w,off,roi):
 x,y,X,Y=roi
 for yy in range(y,Y):
  for xx in range(x,X):yield off+((yy//8)*(w//8)+xx//8)*32+(yy%8)*4+(xx%8)//2,240 if xx%2==0 else 15
def i4_pixels(q,w,off,roi):return bytes(q[o]>>4 if m==240 else q[o]&15 for o,m in i4_addr(w,off,roi))
def home_label(q,text):
 p=plans()['home_labels'][label_key(q,text)]
 w,h,off=i4_info(q);assert p['geometry']==[w,h,off] and p['source_sha256']==sha(q) and p['source_roi_sha256']==sha(i4_pixels(q,w,off,p['roi']))
 x,y,X,Y=p['roi'];data=image(p['mask'],'L',X-x,Y-y).tobytes();assert any(data) and max(data)<=15
 out=bytearray(q)
 for (o,m),v in zip(i4_addr(w,off,p['roi']),data):out[o]=(out[o]&~m)|(v<<4 if m==240 else v)
 return bytes(out)
def signature(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def warning_key(h,k,r):return f'{h:08x}:{k:08x}:'+r['style']
def warning_input(h,k,raw,info,r):
 p=plans()['warning'][warning_key(h,k,r)];assert p['source_texture_sha256']==sha(raw) and p['geometry']==list(info) and p['csv_signature']==signature(r)
 x,y,X,Y=p['roi'];return image(p['mask'],'RGBA',X-x,Y-y)
def scene_key(r):return r['entry']+':'+r['texture']
def scene_input(info,raw,r):
 p=plans()['scene'][scene_key(r)];assert p['source_texture_sha256']==sha(raw) and p['geometry']==list(info) and p['csv_signature']==signature(r)
 return image(p['mask'],'RGBA',info[2],info[3])

def export():
 import format as F,font,yama_uret as Y,home_native as H,native_extra as W,scene_ui as S,mmap,csv
 out=ROOT/'yama';files=out/'riivolution/RT5P8P/files';m=json.loads((out/'manifest.json').read_text(encoding='utf8'));tail=(files/'RESOURCE.PAC.tail').read_bytes()
 assert sha(tail)==m['tail_sha'];manifest={int(r['hash'],16):r for r in m['entries']};lookup,_=Y.lookup();needed=''.join(set(''.join(lookup.values())))
 p={'fonts':{},'provenance':{},'home_fonts':{},'home_labels':{},'warning':{},'scene':{}}
 def save_image(path,im):
  d=BASE/path;d.parent.mkdir(parents=True,exist_ok=True);im.save(d)
  return {'mask':path,'initial_mask_sha256':sha(im.tobytes())}
 def save_pgm(path,w,h,data):
  d=BASE/path;d.parent.mkdir(parents=True,exist_ok=True);d.write_text(f'P2\n{w} {h}\n15\n'+'\n'.join(' '.join(str(v) for v in data[i:i+w]) for i in range(0,len(data),w))+'\n',encoding='ascii',newline='\n')
  return {'mask':path,'initial_mask_sha256':sha(data)}
 saved=set();total=0
 with F.SOURCE.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
  assert sha(b)==m['source_sha'];head,rec=F.entries(b);lib=font.Library(b,rec)
  def pair(h):
   o,s,*_=rec[h];a=b[o:o+s];r=manifest[h];at=r['new_offset']-m['tail_offset'];z=tail[at:at+r['size']];assert sha(z)==r['sha256'];return a,z
  for h,r in manifest.items():
   if not r.get('glyphs'):continue
   a,z=pair(h);oc={m:d for m,pos,d in F.chunks(a)};nc={m:d for m,pos,d in F.chunks(z)};pt,ft=oc[b'PTEX'],oc[b'FONT']
   pending=[]
   def capture(fid,cp,rec,im,g,proof):
    pending.append((fid,cp,rec,im,g,proof))
   npt,nft,n=font.patch(h,pt,ft,lib,needed,capture=capture)
   assert n==r['glyphs']==len(pending) and npt==nc[b'PTEX'] and nft==nc[b'FONT'],(h,n,r['glyphs'])
   rows={}
   for fid,cp,g,im,g0,proof in pending:
    key=sha(struct.pack('>HH',*im.size)+im.tobytes());path=f'glyph_masks/{key}.png'
    if key not in saved:save_image(path,im);saved.add(key)
    ids=[]
    for d in proof:
     k=sha(json.dumps(d,sort_keys=True,separators=(',',':')).encode());p['provenance'][k]=d;ids.append(k)
    assert ids
    rows[f'{fid:08x}:{cp:04x}']={'record':list(g),'input_record':list(g0),'mask':path,'initial_mask_sha256':sha(im.tobytes()),'provenance':ids}
   assert len(rows)==n
   p['fonts'][f'{h:08x}']={'source_entry_sha256':sha(a),'source_ptex_sha256':sha(pt),'source_font_sha256':sha(ft),'previous_ptex_sha256':sha(npt),'previous_font_sha256':sha(nft),'glyphs':rows}
   total+=n
   if len(lib.pages)>100:lib.pages.clear()
   if len(p['fonts'])%10==0:print('Font entries',len(p['fonts']),'glyphs',total,'unique masks',len(saved),flush=True)
  assert total==5750
  # HOME actual old native RFNT and text-only labels; source font copies may be identical.
  labels=list(csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig',newline='')))
  required={ord(c) for r in H.home_rows(ROOT) for c in r['TR'] if c not in '\r\n'}|set(map(ord,'\u00e7\u00c7\u011f\u011e\u0131\u0130\u00f6\u00d6\u015f\u015e\u00fc\u00dc'))
  for h in H.ARC_HASHES:
   a,z=pair(h);oi=H.u8_entries(a);ni=H.u8_entries(z);key=next(k for k in oi if k.endswith('.brfnt'));_,o,l=oi[key];_,no,nl=ni[key];a0,b0=a[o:o+l],z[no:no+nl]
   assert H.expand_font(a0,required,generated=True)==b0;A,B=Native(a0),Native(b0);k=sha(a0)
   if k not in p['home_fonts']:
    rr=[]
    for cp,gid in sorted(B.cmap.items()):
     if cp in A.cmap:continue
     path=f'home_font/{k[:16]}/U+{cp:04X}.pgm';r={'codepoint':cp,'gid':gid,'roi':B.cell(gid),'metrics':list(B.metric(gid))}
     r.update(save_pgm(path,B.cw,B.ch,B.pixels(gid)));rr.append(r)
    assert len(rr)==13
    p['home_fonts'][k]={'source_geometry':A.geometry(),'output_geometry':B.geometry(),'source_blocks':len(A.blocks),'output_blocks':len(B.blocks),'previous_sha256':sha(b0),'glyphs':rr,'physical_archives':[]}
   assert p['home_fonts'][k]['previous_sha256']==sha(b0);p['home_fonts'][k]['physical_archives'].append(f'{h:08x}')
   for i,r in enumerate(labels):
    if int(r['archive'],16)!=h or r['EN']==r['TR']:continue
    _,o,l=oi[r['member']];_,no,nl=ni[r['member']];q,v=a[o:o+l],z[no:no+nl]
    assert H.render_label(q,r['TR'],generated=True)==v and sha(q)==r['source_sha256']
    w,hh,off=i4_info(q);old=i4_pixels(q,w,off,(0,0,w,hh));new=i4_pixels(v,w,off,(0,0,w,hh));coords=[(j%w,j//w) for j,(a1,b1) in enumerate(zip(old,new)) if a1!=b1];assert coords
    X0=min(x for x,y in coords);Y0=min(y for x,y in coords);X1=max(x for x,y in coords)+1;Y1=max(y for x,y in coords)+1;roi=[X0,Y0,X1,Y1]
    lk=label_key(q,r['TR'])
    if lk not in p['home_labels']:
     meta={'source_sha256':sha(q),'previous_sha256':sha(v),'geometry':[w,hh,off],'roi':roi,'source_roi_sha256':sha(i4_pixels(q,w,off,roi)),'physical_refs':[]}
     meta.update(save_image(f'home_labels/{i:02d}.png',Image.frombytes('L',(X1-X0,Y1-Y0),i4_pixels(v,w,off,roi))));p['home_labels'][lk]=meta
    assert p['home_labels'][lk]['previous_sha256']==sha(v);p['home_labels'][lk]['physical_refs'].append([f'{h:08x}',r['member']])
  for h in sorted(set(W.CANON.values())):
   a,z=pair(h)
   def capture(h,k,raw,info,r,im):
    meta={'source_texture_sha256':sha(raw),'geometry':list(info),'roi':list(W.region(r)),'csv_signature':signature(r)}
    meta.update(save_image(f'warning/{h:08x}_{k:08x}_{r["style"]}.png',im));p['warning'][warning_key(h,k,r)]=meta
   assert W.patch_warning(h,a,capture=capture)==z
  for h in sorted(S.IDS):
   a,z=pair(h)
   def capture(info,raw,r,im):
    meta={'source_texture_sha256':sha(raw),'geometry':list(info),'csv_signature':signature(r)}
    meta.update(save_image(f'scene/{r["entry"]}_{r["texture"]}.png',im));p['scene'][scene_key(r)]=meta
   assert S.patch(h,a,capture=capture)==z
 assert sum(len(r['glyphs'])*len(r['physical_archives']) for r in p['home_fonts'].values())==26 and sum(len(r['physical_refs']) for r in p['home_labels'].values())==29 and len(p['warning'])==16 and len(p['scene'])==3
 (BASE/'plan.json').write_text(json.dumps(p,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
 print('ASSETS exported',total,'game glyphs',len(saved),'unique RGBA masks, HOME',len(p['home_fonts']),'unique RFNT',len(p['home_labels']),'unique labels, warning16 scene3; previous source generated native output exact')
if __name__=='__main__':export()
