"""Native translated C8/I4/CMPR input regions; no source atlas or media copy."""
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
def fnt_key(f,g):return sha(f)+':'+sha(g)
def c8_pixel(g,x,y):return g[64+((y//4)*64+x//8)*32+(y%4)*8+x%8]
def c8_pixels(g,roi):
 x,y,X,Y=roi;return bytes(c8_pixel(g,i,j) for j in range(y,Y) for i in range(x,X))
def fnt_record(f,g,c,donor,new,gid,pos,size,shift):
 from font_tr import rect
 x,y=pos;w,h=size;dr=rect(donor)
 return {'codepoint':ord(c),'cp1254_byte':c.encode('cp1254').hex(),'gid':gid,'source_fnt_sha256':sha(f),'source_gct_sha256':sha(g),'palette_sha256':sha(g[64+131072:]),'donor_row_hex':donor.hex(),'donor_roi':list(dr),'donor_mask_sha256':sha(c8_pixels(g,dr)),'output_row_hex':new.hex(),'roi':[x,y,x+w,y+h],'shift':shift}
def fnt_input(f,g,c):
 r=plans()['fnt'][fnt_key(f,g)]['glyphs'][str(ord(c))];x,y,X,Y=r['roi']
 return img(r['mask'],'L',X-x,Y-y),r['shift']
def fnt_check_record(f,g,meta):
 r=plans()['fnt'][fnt_key(f,g)]['glyphs'][str(meta['codepoint'])]
 assert {k:v for k,v in r.items() if k not in ('mask','initial_mask_sha256')}==meta
def verify_fnt(f,F,g,G):
 from dogrula import fnt,rect
 p=plans()['fnt'][fnt_key(f,g)]
 a,ar,at=fnt(f);b,br,bt=fnt(F);assert len(ar)==196 and len(br)==202 and ar==br[:196] and at==bt
 assert f[:24]==F[:24] and g[:64]==G[:64] and g[64+131072:]==G[64+131072:]
 want=dict(enumerate(a));expected=bytearray(g);touched=set()
 for cp,r in p['glyphs'].items():
  c=int(cp);gid=r['gid'];assert gid>=196 and br[gid].hex()==r['output_row_hex'] and a[c]==-1 and a[int(r['cp1254_byte'],16)]==-1
  want[c]=want[int(r['cp1254_byte'],16)]=gid;assert sha(g[64+131072:])==r['palette_sha256']
  donor=bytes.fromhex(r['donor_row_hex']);assert donor in ar and list(rect(donor))==r['donor_roi'] and sha(c8_pixels(g,r['donor_roi']))==r['donor_mask_sha256']
  x,y,X,Y=r['roi'];assert 0<=x<X<=512 and 0<=y<Y<=256
  data=img(r['mask'],'L',X-x,Y-y).tobytes()
  for k,v in enumerate(data):
   xx=x+k%(X-x);yy=y+k//(X-x);off=64+((yy//4)*64+xx//8)*32+(yy%4)*8+xx%8
   assert off not in touched and g[off]==0;touched.add(off);expected[off]=v
 assert tuple(want.values())==b and bytes(expected)==G
 return len(p['glyphs'])
def home_plan():return plans()['home_font']
def home_glyph_input(f,cp):
 p=home_plan();assert sha(f)==p['source_sha256'];r=next(r for r in p['glyphs'] if r['codepoint']==cp);g=p['output_geometry']
 data=pgm(BASE/r['mask'],g['cw'],g['ch'])
 return r['metrics'],Image.frombytes('L',(g['cw'],g['ch']),bytes(v*17 for v in data))

def verify_home_font(a0,b0):
 p=home_plan();a,b=Native(a0),Native(b0);assert sha(a0)==p['source_sha256'] and a.geometry()==p['source_geometry'] and b.geometry()==p['output_geometry']
 assert len(a.blocks)==len(b.blocks)==p['blocks'] and a.first==b.first and a.fmt==b.fmt
 target={r['codepoint']:r['gid'] for r in p['glyphs']};assert b.cmap==a.cmap|target and not a.cmap.keys()&target.keys() and len(target)==13
 assert set(target.values())==set(range(a.last+1,b.last+1));expected=bytearray(a.b[a.ptr:a.ptr+a.ss*a.sheets]);expected+=bytes(b.ss*b.sheets-len(expected));touched={}
 for r in p['glyphs']:
  gid=r['gid'];assert b.cell(gid)==r['roi'] and b.metric(gid)==tuple(r['metrics']);data=pgm(BASE/r['mask'],b.cw,b.ch)
  assert b.pixels(gid)==data
  for (o,m),v in zip(b.addresses(gid),data):
   k=o-b.ptr;assert not touched.get(k,0)&m;touched[k]=touched.get(k,0)|m
   expected[k]=(expected[k]&~m)|(v<<4 if m==240 else v)
 for gid in range(a.first,a.last+1):assert a.metric(gid)==b.metric(gid)
 assert bytes(expected)==b.b[b.ptr:b.ptr+b.ss*b.sheets]
 return len(target)
def apply_home(a0,b0):
 p=home_plan();b=Native(b0);out=bytearray(b0)
 for r in p['glyphs']:
  gid=r['gid'];m=r['metrics'];assert len(m)==3 and -128<=m[0]<=127 and 0<m[1]<=b.cw and 0<m[2]<=255
  struct.pack_into('>bBB',out,b.cwdh+16+3*(gid-b.first),*m)
  for (o,mask),v in zip(b.addresses(gid),pgm(BASE/r['mask'],b.cw,b.ch)):out[o]=(out[o]&~mask)|(v<<4 if mask==240 else v)
 result=bytes(out);assert verify_home_font(a0,result)==13;return result
def label_key(q,text):return sha(q)+':'+sha(text.encode('utf8'))
def i4_info(q):
 assert q[:4]==bytes.fromhex('0020af30') and u32(q,4)==1
 t=u32(q,8);hdr,pal=struct.unpack_from('>II',q,t);h,w,fmt,off=struct.unpack_from('>HHII',q,hdr)
 assert pal==0 and fmt==0 and w%8==h%8==0 and off+w*h//2==len(q)
 return w,h,off
def i4_addresses(w,off,roi):
 x,y,X,Y=roi
 for yy in range(y,Y):
  for xx in range(x,X):yield off+((yy//8)*(w//8)+xx//8)*32+(yy%8)*4+(xx%8)//2,240 if xx%2==0 else 15
def i4_pixels(q,roi):
 w,h,off=i4_info(q);return bytes(q[o]>>4 if m==240 else q[o]&15 for o,m in i4_addresses(w,off,roi))
def apply_label(q,text):
 p=plans()['home_labels'][label_key(q,text)]
 w,h,off=i4_info(q);assert p['geometry']==[w,h,off] and p['source_sha256']==sha(q) and p['source_roi_sha256']==sha(i4_pixels(q,p['roi']))
 x,y,X,Y=p['roi'];data=img(p['mask'],'L',X-x,Y-y).tobytes();assert any(data) and max(data)<=15
 out=bytearray(q)
 for (o,m),v in zip(i4_addresses(w,off,p['roi']),data):out[o]=(out[o]&~m)|(v<<4 if m==240 else v)
 return bytes(out)
def verify_label(q,b,text):
 assert apply_label(q,text)==b
def strap_key(raw,r):return sha(raw)+':'+r['roi']
def signature(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf8'))
def strap_input(raw,r):
 p=plans()['strap'][strap_key(raw,r)];assert p['source_sha256']==sha(raw) and p['csv_signature']==signature(r)
 x,y,X,Y=map(int,r['roi'].split(','));assert p['roi']==[x,y,X,Y]
 return img(p['mask'],'L',X-x,Y-y)
def verify_strap_input(a,b,rs):
 expected=bytearray(a);used=set()
 for r in rs:
  x,y,X,Y=map(int,r['roi'].split(','));im=strap_input(a,r)
  p=plans()['strap'][strap_key(a,r)];assert p['geometry']==[640,480,14,64]
  R,G,B=bytes.fromhex(r['rgb']);ink=(round(R*31/255)<<11)|(round(G*63/255)<<5)|round(B*31/255)
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    i=64+((yy//8)*80+xx//8)*32+((yy%8)//4*2+xx%8//4)*8
    assert i not in used;used.add(i);v=0
    for j in range(16):
     q=im.getpixel((xx-x+j%4,yy-y+j//4));v=(v<<2)|min(range(4),key=lambda k:abs((0,255,85,170)[k]-q))
    if v==0:
     c0,c1,flags=struct.unpack_from('>HHI',a,i)
     if (c0==65535 and flags==0) or (c1==65535 and flags==0x55555555) or (c0==c1==65535):continue
    expected[i:i+8]=struct.pack('>HHI',65535,ink,v)
 assert bytes(expected)==b

def export():
 import funlabs as F,dogrula as D,font_tr as T,home_menu as H,home_dogrula as HD,strap as S,zlib,csv
 src=D.Source(F.SOURCE/'files/Data/DATA.arc')
 raw=(ROOT/'yama/riivolution/SAJP52/files/data_tail.bin').read_bytes();idx,ne=D.footer(raw,src.start)
 def get(name):
  o,n,l,c,fl,_=ne[name];assert ne[name][-1]!=src.entries[name][-1]
  d=raw[o*D.SEC-src.start:o*D.SEC-src.start+c];out=zlib.decompress(d) if fl else d;assert len(out)==l
  return out
 p={'fnt':{},'home_font':{},'home_labels':{},'strap':{}}
 def save(path,im):
  dst=BASE/path;dst.parent.mkdir(parents=True,exist_ok=True);im.save(dst)
  return {'mask':path,'initial_mask_sha256':sha(im.tobytes())}
 for name in T.FONTS:
  f,g=src.read(name+'.FNT'),src.read(name+'.GCT');F0,G0=get(name+'.FNT'),get(name+'.GCT');rows={}
  def capture(meta,im):
   path=f'font/{name.rsplit(chr(92),1)[-1]}/U+{meta["codepoint"]:04X}.png'
   meta.update(save(path,im));rows[str(meta['codepoint'])]=meta
  a,b=T.modify(f,g,capture=capture);assert (a,b)==(F0,G0)
  p['fnt'][fnt_key(f,g)]={'member':name,'previous_fnt_sha256':sha(F0),'previous_gct_sha256':sha(G0),'glyphs':rows}
 # HOME: extract actual native mask values from the prior output, validate old drawing once.
 home=src.read(H.NAMES[2]);new=get(H.NAMES[2]);oi=HD.u8(home);ni=HD.u8(new);key=next(k for k in oi if k.endswith('.brfnt'))
 _,o,l=oi[key];_,no,nl=ni[key];a0,b0=home[o:o+l],new[no:no+nl];a,b=Native(a0),Native(b0)
 required={ord(c) for r in H.home_rows(ROOT) for c in r['TR'] if c not in '\r\n'}|set(map(ord,'\u00e7\u00c7\u011f\u011e\u0131\u0130\u00f6\u00d6\u015f\u015e\u00fc\u00dc'))
 assert H.expand_font(a0,required,generated=True)==b0
 rows=[]
 for cp,gid in sorted(b.cmap.items()):
  if cp in a.cmap:continue
  path=f'home_font/U+{cp:04X}.pgm';dest=BASE/path;dest.parent.mkdir(parents=True,exist_ok=True);data=b.pixels(gid)
  dest.write_text(f'P2\n{b.cw} {b.ch}\n15\n'+'\n'.join(' '.join(str(v) for v in data[i:i+b.cw]) for i in range(0,len(data),b.cw))+'\n',encoding='ascii',newline='\n')
  rows.append({'codepoint':cp,'gid':gid,'roi':b.cell(gid),'metrics':list(b.metric(gid)),'mask':path,'initial_mask_sha256':sha(data)})
 assert len(rows)==13;p['home_font']={'member':key,'source_home_sha256':sha(home),'source_sha256':sha(a0),'previous_sha256':sha(b0),'source_geometry':a.geometry(),'output_geometry':b.geometry(),'blocks':len(a.blocks),'glyphs':rows}
 for i,r in enumerate(HD.rows(ROOT/'ceviri/home_labels.csv')):
  if r['EN']==r['TR']:continue
  key=r['member'];_,o,l=oi[key];_,no,nl=ni[key];q,z=home[o:o+l],new[no:no+nl]
  assert H.render_label(q,r['TR'],generated=True)==z and sha(q)==r['source_sha256']
  w,h,off=i4_info(q);old=i4_pixels(q,(0,0,w,h));patched=i4_pixels(z,(0,0,w,h));coords=[(k%w,k//w) for k,(x,y) in enumerate(zip(old,patched)) if x!=y]
  assert coords;x=min(c[0] for c in coords);X=max(c[0] for c in coords)+1;y=min(c[1] for c in coords);Y=max(c[1] for c in coords)+1
  path=f'home_labels/{i:02d}.png';im=Image.frombytes('L',(X-x,Y-y),i4_pixels(z,(x,y,X,Y)))
  meta={'member':key,'source_sha256':sha(q),'previous_sha256':sha(z),'geometry':[w,h,off],'roi':[x,y,X,Y],'source_roi_sha256':sha(i4_pixels(q,(x,y,X,Y))),'text':r['TR']};meta.update(save(path,im));p['home_labels'][label_key(q,r['TR'])]=meta
 rr=S.rows(ROOT)
 for screen in ('A','B'):
  names=S.names(screen);a=src.read(names[0]);b=get(names[0]);assert a==src.read(names[1]) and b==get(names[1])
  def capture(r,im):
   roi=list(map(int,r['roi'].split(',')));path=f'strap/{screen}_{r["roi"].replace(",","_")}.png'
   meta={'source_sha256':sha(a),'geometry':[640,480,14,64],'roi':roi,'csv_signature':signature(r),'physical_members':names};meta.update(save(path,im));p['strap'][strap_key(a,r)]=meta
  assert S.patch(a,[r for r in rr if r['screen']==screen],capture=capture)==b
 assert len(p['fnt'])==2 and sum(len(r['glyphs']) for r in p['fnt'].values())==12 and len(p['home_labels'])==14 and len(p['strap'])==4
 (BASE/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 for name in T.FONTS:
  assert verify_fnt(src.read(name+'.FNT'),get(name+'.FNT'),src.read(name+'.GCT'),get(name+'.GCT'))==6
 assert verify_home_font(a0,b0)==13
 for r in HD.rows(ROOT/'ceviri/home_labels.csv'):
  if r['EN']==r['TR']:continue
  _,o,l=oi[r['member']];_,no,nl=ni[r['member']];verify_label(home[o:o+l],new[no:no+nl],r['TR'])
 for screen in ('A','B'):
  name=S.names(screen)[0];verify_strap_input(src.read(name),get(name),[r for r in rr if r['screen']==screen])
 print('ASSETS HATA 0: 12 FNT4, 13 HOME RFNT, 14 HOME labels, 4 STRAP masks; actual old native bytes exact')
if __name__=='__main__':export()
