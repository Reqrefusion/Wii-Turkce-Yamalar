"""Native translated SFO/RFNT I4, RGB5A3 and CMPR regions; no source atlas or media copy."""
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


def img(path,mode,w,h):
 with Image.open(BASE/path) as im:
  assert im.mode==mode and im.size==(w,h);return im.copy()
def sfo_input(data,ch):
 r=plans()['sfo'][sha(data)]['glyphs'][str(ord(ch))];_,x,y,pg,w,h,ox,oy,adv=r['record']
 q=pgm(BASE/r['mask'],w,h)
 return Image.frombytes('L',(w,h),bytes(v*17 for v in q)),ox,oy,adv
def i4_addr(w,off,roi):
 x,y,X,Y=roi
 for yy in range(y,Y):
  for xx in range(x,X):yield off+((yy//8)*(w//8)+xx//8)*32+(yy%8)*4+(xx%8)//2,240 if xx%2==0 else 15
def i4_pixels(q,w,off,roi):return bytes(q[o]>>4 if m==240 else q[o]&15 for o,m in i4_addr(w,off,roi))
def verify_sfo(a,b):
 import font
 p=plans()['sfo'][sha(a)];h,g,e,pg=font.parse(a);hh,gg,ee,pp=font.parse(b);size=1<<e
 assert h==hh and e==ee and pg==pp[:len(pg)] and len(pp)==len(pg)+1 and pp[-1][:64]==pg[0][:64]
 assert all(gg[k]==v for k,v in g.items()) and set(gg)-set(g)==set(map(int,p['glyphs']))
 page=bytearray(size*size//2);used=set()
 for cp,r in p['glyphs'].items():
  z=gg[int(cp)];assert list(z)==r['record'];_,x,y,pi,w,h,ox,oy,ad=z;assert pi==len(pg)
  for donor in r['donors']:
   rec=tuple(donor['record']);assert g[rec[0]]==rec
   _,X,Y,P,W,H,*_=rec;assert sha(i4_pixels(pg[P],size,64,(X,Y,X+W,Y+H)))==donor['mask_sha256']
  assert r['roi']==[x,y,x+w,y+h]
  for (o,m),v in zip(i4_addr(size,0,r['roi']),pgm(BASE/r['mask'],w,h)):
   assert (o,m) not in used;used.add((o,m));page[o]|=v<<4 if m==240 else v
 assert pp[-1][64:]==page
 return len(p['glyphs'])
def rfnt_verify(a0,b0,name):
 p=plans()['rfnt'][name];a,b=Native(a0),Native(b0)
 assert sha(a0)==p['source_sha256'] and a.geometry()==p['source_geometry'] and b.geometry()==p['output_geometry']
 assert len(a.blocks)==p['source_blocks'] and len(b.blocks)==p['output_blocks'] and a.first==b.first and a.fmt==b.fmt
 target={r['codepoint']:r['gid'] for r in p['glyphs']};assert b.cmap==a.cmap|target and not a.cmap.keys()&target.keys()
 assert set(target.values())==set(range(a.last+1,b.last+1))
 expected=bytearray(a.b[a.ptr:a.ptr+a.ss*a.sheets]);expected+=bytes(b.ss*b.sheets-len(expected));touched={}
 for r in p['glyphs']:
  gid=r['gid'];assert b.cell(gid)==r['roi'] and b.metric(gid)==tuple(r['metrics']);data=pgm(BASE/r['mask'],b.cw,b.ch)
  assert b.pixels(gid)==data
  donor=r['donor'];source=donor['source']
  if source=='self':d=a
  else:
   import motionplus as M
   raw=(M.TEMP/source).read_bytes();assert sha(raw)==donor['sha256'];d=Native(raw)
  dg=donor['gid'];assert d.cmap[donor['codepoint']]==dg and d.metric(dg)==tuple(donor['metric']) and sha(d.pixels(dg))==donor['pixels_sha256']
  for (o,m),v in zip(b.addresses(gid),data):
   k=o-b.ptr;assert not touched.get(k,0)&m;touched[k]=touched.get(k,0)|m
   expected[k]=(expected[k]&~m)|(v<<4 if m==240 else v)
 for gid in range(a.first,a.last+1):assert a.metric(gid)==b.metric(gid)
 assert bytes(expected)==b.b[b.ptr:b.ptr+b.ss*b.sheets]
 return len(target)
def rfnt_apply(a0,b0,name):
 p=plans()['rfnt'][name];b=Native(b0);out=bytearray(b0)
 for r in p['glyphs']:
  gid=r['gid'];m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  struct.pack_into('>bBB',out,b.cwdh+16+3*(gid-b.first),*m)
  for (o,mask),v in zip(b.addresses(gid),pgm(BASE/r['mask'],b.cw,b.ch)):out[o]=(out[o]&~mask)|(v<<4 if mask==240 else v)
 result=bytes(out);assert rfnt_verify(a0,result,name)==len(p['glyphs']);return result
def apply_rgb5a3(path,data,text):
 import grafik
 p=plans()['rgb5a3'][path];assert sha(data)==p['source_sha256'] and text==p['TR']
 w,h=p['size'];x,y,X,Y=p['roi'];mask=img(p['mask'],'L',X-x,Y-y)
 a=Image.new('L',(w,h));a.paste(mask,(x,y));out=Image.new('RGBA',(w,h),(*p['color'],0));out.putalpha(a)
 return grafik.encode(data,out)
def label_key(q,text):return sha(q)+':'+sha(text.encode('utf8'))
def i4_info(q):
 assert q[:4]==bytes.fromhex('0020af30') and u32(q,4)==1
 t=u32(q,8);hdr,pal=struct.unpack_from('>II',q,t);h,w,fmt,off=struct.unpack_from('>HHII',q,hdr)
 assert pal==0 and fmt==0 and w%8==h%8==0 and off+w*h//2==len(q)
 return w,h,off
def apply_home_label(q,text):
 p=plans()['home_labels'][label_key(q,text)]
 w,h,off=i4_info(q);assert p['geometry']==[w,h,off] and p['source_sha256']==sha(q) and p['source_roi_sha256']==sha(i4_pixels(q,w,off,p['roi']))
 x,y,X,Y=p['roi'];data=img(p['mask'],'L',X-x,Y-y).tobytes();assert any(data) and max(data)<=15
 out=bytearray(q)
 for (o,m),v in zip(i4_addr(w,off,p['roi']),data):out[o]=(out[o]&~m)|(v<<4 if m==240 else v)
 return bytes(out)
def signature(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def strap_key(q,r):return sha(q)+':'+r['region']
def protected_blocks(src,roi):
 x,y,X,Y=roi
 return [(xx,yy) for yy in range(y,Y,4) for xx in range(x,X,4) if any(R>g+5 and R>b+5 for R,g,b in src.crop((xx,yy,xx+4,yy+4)).getdata())]
def strap_image(q,src,rs):
 import strap_native as S
 dst=src.copy()
 for r in rs:
  p=plans()['strap'][strap_key(q,r)];rect=S.rectangle(r);x,y,X,Y=rect
  assert p['source_sha256']==sha(q) and p['roi']==list(rect) and p['csv_signature']==signature(r)
  protected=protected_blocks(src,rect);assert p['protected_blocks']==[list(v) for v in protected]
  mask=img(p['mask'],'RGBA',X-x,Y-y);a=mask.getchannel('A')
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    vals=a.crop((xx-x,yy-y,xx-x+4,yy-y+4)).getextrema();assert vals==((0,0) if (xx,yy) in protected else (255,255))
  dst.paste(mask.convert('RGB'),(x,y),a)
 return dst

def export():
 import format as F,yama_uret as Producer,font,grafik,home,motionplus as M,strap_native as S
 import mmap,csv,collections,sys
 sys.path.insert(0,str(ROOT.parent/'araclar'));import brfnt_tr as B
 m=json.loads((ROOT/'yama/manifest.json').read_text(encoding='utf8'));tail=(ROOT/'yama/riivolution/SV4E8P/files/resource.bin.tail').read_bytes()
 assert sha(tail)==m['tail_sha'];entries={r['path']:r for r in m['entries']};p={'sfo':{},'rfnt':{},'rgb5a3':{},'home_labels':{},'strap':{}}
 def save_image(path,image):
  dest=BASE/path;dest.parent.mkdir(parents=True,exist_ok=True);image.save(dest);return {'mask':path,'initial_mask_sha256':sha(image.tobytes())}
 def save_pgm(path,w,h,data):
  d=BASE/path;d.parent.mkdir(parents=True,exist_ok=True);d.write_text(f'P2\n{w} {h}\n15\n'+'\n'.join(' '.join(str(v) for v in data[i:i+w]) for i in range(0,len(data),w))+'\n',encoding='ascii',newline='\n')
  return {'mask':path,'initial_mask_sha256':sha(data)}
 def rfnt_export(a0,b0,name,donor_of):
  a,b=Native(a0),Native(b0);rows=[]
  for cp,gid in sorted(b.cmap.items()):
   if cp in a.cmap:continue
   path=f'rfnt/{name.replace("/","_")}/U+{cp:04X}.pgm';meta={'codepoint':cp,'gid':gid,'roi':b.cell(gid),'metrics':list(b.metric(gid)),'donor':donor_of(cp,a)}
   meta.update(save_pgm(path,b.cw,b.ch,b.pixels(gid)));rows.append(meta)
  p['rfnt'][name]={'source_sha256':sha(a0),'previous_sha256':sha(b0),'source_geometry':a.geometry(),'output_geometry':b.geometry(),'source_blocks':len(a.blocks),'output_blocks':len(b.blocks),'glyphs':rows}
 def donor_meta(source,cp,d,raw):
  gid=d.cmap[cp];return {'source':source,'sha256':sha(raw),'codepoint':cp,'gid':gid,'metric':list(d.metric(gid)),'geometry':d.geometry(),'pixels_sha256':sha(d.pixels(gid))}
 with F.SOURCE.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as resource:
  _,_,rec=F.entries(resource)
  def pair(path):
   r=entries[path];a=F.payload(resource,rec[path]);o=r['new_offset']-m['tail_offset'];b=F.unpack(tail[o:o+r['packed_size']]);assert sha(b)==r['sha256'];return a,b
  fonts={}
  for name in font.ACTIVE:
   path='font/'+name;a,b=pair(path);assert font.add(a,generated=True)==b
   h,g,e,pg=font.parse(a);_,gg,_,pp=font.parse(b);size=1<<e;rows={}
   bas=dict(zip('\u011e\u0130\u015e\u011f\u0131\u015f','GISgis'))
   for cp,r in gg.items():
    if cp in g:continue
    _,x,y,P,w,hg,ox,oy,adv=r;roi=[x,y,x+w,y+hg];data=i4_pixels(pp[P],size,64,roi);ch=chr(cp)
    ds=[bas[ch]]
    if ch in ('\u015e','\u015f'):ds.append('\u00c7' if ch=='\u015e' else '\u00e7')
    elif ch=='\u0130':ds.append('i')
    donors=[]
    for c in ds:
     rr=g[ord(c)];_,X,Y,pi,W,H,*_=rr;donors.append({'record':list(rr),'mask_sha256':sha(i4_pixels(pg[pi],size,64,(X,Y,X+W,Y+H)))})
    row={'record':list(r),'roi':roi,'donors':donors};row.update(save_pgm(f'sfo/{Path(name).stem}/U+{cp:04X}.pgm',w,hg,data));rows[str(cp)]=row
   assert len(rows)==6;p['sfo'][sha(a)]={'path':path,'previous_sha256':sha(b),'glyphs':rows};fonts[name]=b
  raster_font=fonts['NewRodin_DB_29_MI.sfo'];lookup,_=Producer.load_lookup()
  for i,path in enumerate(grafik.PATHS):
   a,b=pair(path)
   def capture(out,color):
    alpha=out.getchannel('A');roi=alpha.getbbox();assert roi;meta={'source_sha256':sha(a),'previous_sha256':sha(b),'size':list(out.size),'roi':list(roi),'color':list(color),'TR':lookup[grafik.PATHS[path]]};meta.update(save_image(f'rgb5a3/{i:02d}.png',alpha.crop(roi)));p['rgb5a3'][path]=meta
   assert grafik.replace(path,a,lookup,raster_font,capture=capture)==b
  a,b=pair('Wii/HomeButton2/homeBtn_ENG.arc')
  def members(d):
   root=u32(d,4);cnt=u32(d,root+8);pool=root+12*cnt;out={}
   for i in range(1,cnt):
    t,o,n=struct.unpack_from('>III',d,root+12*i)
    if not t>>24:
     pos=pool+(t&0xffffff);k=d[pos:d.index(0,pos)].decode('ascii');assert k not in out;out[k]=d[o:o+n]
   return out
  x,y=members(a),members(b);needed=''.join(r['TR'] for r in csv.DictReader((ROOT/'ceviri/home.csv').open(encoding='utf-8-sig')))
  fn=next(k for k,v in x.items() if v[:4]==b'RFNT');a0,b0=x[fn],y[fn];assert home.font_patch(a0,needed,generated=True)==b0
  bases=dict(zip('\u00f6\u011f\u0131\u015f','ogis'))
  rfnt_export(a0,b0,'HOME',lambda cp,z:donor_meta('self',ord(bases[chr(cp)]),z,a0))
  for i,r in enumerate(csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))):
   q,z=x[r['dosya']],y[r['dosya']];text=r['TR'];assert home.render(q,text,raster_font,generated=True)==z
   w,h,off=i4_info(q);a1=i4_pixels(q,w,off,(0,0,w,h));b1=i4_pixels(z,w,off,(0,0,w,h))
   coords=[(k%w,k//w) for k,(u,v) in enumerate(zip(a1,b1)) if u!=v];assert coords
   X=min(k[0] for k in coords);Y=min(k[1] for k in coords);XX=max(k[0] for k in coords)+1;YY=max(k[1] for k in coords)+1
   roi=[X,Y,XX,YY];meta={'member':r['dosya'],'source_sha256':sha(q),'previous_sha256':sha(z),'geometry':[w,h,off],'roi':roi,'source_roi_sha256':sha(i4_pixels(q,w,off,roi))}
   meta.update(save_image(f'home_labels/{i:02d}.png',Image.frombytes('L',(XX-X,YY-Y),i4_pixels(z,w,off,roi))));p['home_labels'][label_key(q,text)]=meta
  rr=S.rows();seen={}
  for path in S.PATHS:
   old,new=pair(path)
   for i,(o,e) in enumerate(S.locations(path,old)):
    q,z=old[o:e],new[o:e];rs=[r for r in rr if int(r['texture'])==i];key=sha(q)
    if key in seen:assert seen[key]==z;continue
    def capture(src,dst,rs):
     for r in rs:
      roi=S.rectangle(r);x,y,X,Y=roi;protected=protected_blocks(src,roi);tile=dst.crop(roi).convert('RGBA')
      for xx,yy in protected:tile.paste((0,0,0,0),(xx-x,yy-y,xx-x+4,yy-y+4))
      info={'source_sha256':sha(q),'roi':list(roi),'csv_signature':signature(r),'protected_blocks':[list(v) for v in protected],'geometry':[512,512,14]};info.update(save_image(f'strap/{i}_{r["region"]}.png',tile))
      p['strap'][strap_key(q,r)]=info
    assert S.patch_texture(q,rs,capture=capture)==z;seen[key]=z
 # Standalone MotionPlus sources and all native donor profiles.
 for rel in M.PATHS[1:]:
  name=rel.removeprefix('sys/mpls_movie/font/');lang,n=name.split('/')
  src=M.FONTS/lang/n;a0=src.read_bytes();b0=(ROOT/'yama/riivolution/SV4E8P/files'/rel).read_bytes();assert M.patch_font(lang,n,generated=True)==b0
  refs=[];other=next(x for x in M.FONT_NAMES if x!=n)
  for fn in (n,other):
   for rp in sorted(M.FONTS.glob('*/'+fn)):
    raw=rp.read_bytes();assert sha(raw)==M.BASE['sources'][rp.relative_to(M.TEMP).as_posix()];refs.append((rp.relative_to(M.TEMP).as_posix(),Native(raw),raw))
  def donor_of(cp,a):
   ch=chr(cp);code=ord(B.TAM_KAYNAK[ch]) if ch in M.TARGETS else (39 if ch=='\u2019' else cp)
   if code in a.cmap:return donor_meta('self',code,a,a0)
   geom=lambda d:(d.cw,d.ch,d.b[d.tglp+10])
   source,d,raw=next((r for r in refs if code in r[1].cmap and geom(r[1])==geom(a)),None) or next(r for r in refs if code in r[1].cmap)
   return donor_meta(source,code,d,raw)
  rfnt_export(a0,b0,name,donor_of)
 assert len(p['sfo'])==5 and sum(len(r['glyphs']) for r in p['sfo'].values())==30 and len(p['rfnt'])==5 and sum(len(r['glyphs']) for r in p['rfnt'].values())==100 and len(p['rgb5a3'])==24 and len(p['home_labels'])==14 and len(p['strap'])==4
 (BASE/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('ASSETS HATA0: 30 SFO, 100 RFNT (HOME4+MotionPlus96), 24 RGB5A3, 14 HOME labels, 4 STRAP masks; old source legacy bytes exact')
if __name__=='__main__':export()
