"""RMVE69 native FntG 12-byte record codec; editable indexed atlas strip."""
from pathlib import Path
import struct,json,hashlib
import numpy as np
from PIL import Image
TARGETS=dict(zip('çÇğĞıİöÖşŞüÜ','cCgGiIoOsSuU'))
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(b):
 assert b[:4]==b'FntG' and int.from_bytes(b[4:8],'little')==len(b)
 n=struct.unpack_from('>H',b,10)[0];g,k,ip=struct.unpack_from('>III',b,20);i=struct.unpack_from('>I',b,48)[0]
 assert g==128 and ip==i+32 and i%16==0;R={int.from_bytes(b[g+j*12:g+j*12+2],'big'):b[g+j*12:g+(j+1)*12] for j in range(n)}
 assert len(R)==n and list(R)==sorted(R);end=g+n*12
 if k:
  assert k==end;kc=struct.unpack_from('>I',b,k)[0];pos=0
  for c,r in R.items():
   count=r[11];assert all(b[k+4+4*j+3]==c%256 for j in range(pos,pos+count));pos+=count
  assert pos==kc and k+4+4*kc<=i
 else:assert all(r[11]==0 for r in R.values());kc=0
 head=struct.unpack_from('>12I',b,i);w,h=head[6:8];size=w*h//2
 assert w%8==0 and h%8==0 and head[1]==size+64 and head[2]==48 and head[3]==size and head[8]&0xffffff==size+64 and head[9]==((w<<16)|h)
 assert b[64:72]==struct.pack('>ff',1/w,1/h);atlas=b[i+48:i+48+size];tail=b[i+48+size:];assert len(atlas)==size and len(tail)==192
 for r in R.values():
  ww,hh,x,y=struct.unpack_from('>BBHH',r,2);assert x+ww<=w and y+hh<=h
 return n,g,k,i,w,h,R,atlas,tail,kc

def pixels(a,w,h):
 t=np.frombuffer(a,dtype=np.uint8).reshape(h//8,w//8,8,4);o=np.empty((h//8,w//8,8,8),np.uint8);o[:,:,:,0::2]=t>>4;o[:,:,:,1::2]=t&15
 return o.transpose(0,2,1,3).reshape(h,w).copy()
def native(p):
 h,w=p.shape;t=p.reshape(h//8,8,w//8,8).transpose(0,2,1,3);return ((t[:,:,:,0::2]<<4)|t[:,:,:,1::2]).tobytes()
def glyph(a,r):
 w,h,x,y=struct.unpack_from('>BBHH',r,2);return a[y:y+h,x:x+w].copy()
def trim(m):
 ys,xs=np.nonzero(m);assert len(xs);return m[ys.min():ys.max()+1,xs.min():xs.max()+1]
def fit(m,w,h):
 m=trim(m);H,W=m.shape
 if W>w:m=m[:,np.floor(np.arange(w)*W/w).astype(int)]
 if H>h:m=m[np.floor(np.arange(h)*H/h).astype(int),:]
 assert np.any(m);return m

def accent_delta(R,lower,base):
 a,A=('a','á') if lower else ('A','Á')
 if ord(A) in R:
  d=R[ord(A)][3]-R[ord(a)][3]
  if d>0:return d
 return max(3,round(base.shape[0]*.29))
def dot_split(a):
 rows=np.any(a!=0,axis=1);gap=next((j for j in range(1,len(rows)-1) if not rows[j] and np.any(rows[:j]) and np.any(rows[j+1:])),None)
 if gap is None:return None,None
 stem=next(j for j in range(gap+1,len(rows)) if rows[j]);return trim(a[:gap]),stem

def new_glyph(a,R,target,source):
 d=R[ord(source)];base=glyph(a,d);h,w=base.shape;assert np.any(base);dy=0;result=base.copy();ink=int(base.max())
 if target=='ı':
  dot,cut=dot_split(base)
  # Small-cap TPro fonts already render lowercase i as an undotted serif I.
  if cut is not None:result=base[cut:].copy();dy=cut
 elif target in 'ğĞİöÖüÜ':
  delta=accent_delta(R,target.islower(),base);result=np.zeros((h+delta,w),np.uint8);result[delta:]=base;dy=-delta
  if target in 'ğĞ':
   mw=min(w,max(3,round(w*.62)));mh=max(2,delta-1);mark=np.zeros((mh,mw),np.uint8)
   for x in range(mw):
    v=x/max(1,mw-1);y=round(4*v*(1-v)*(mh-1));mark[y,x]=ink
    if mh>=3 and y+1<mh:mark[y+1,x]=max(1,ink//2)
  else:
   if ord('Ä') in R:
    cap=glyph(a,R[ord('Ä')]);raw=cap[:delta,:max(1,cap.shape[1]//2)];raw=raw if np.any(raw) else cap[:delta]
   else:
    raw,_=dot_split(glyph(a,R[ord('i')]));assert raw is not None
   if target=='İ':mark=fit(raw,w,delta)
   else:
    dot=fit(raw,max(1,(w-1)//3),max(1,delta-1));mh,dw=dot.shape;spacing=max(1,round(dw*.7));mark=np.zeros((mh,min(w,2*dw+spacing)),np.uint8);mark[:,:dw]=dot;mark[:,-dw:]=dot
  mh,mw=mark.shape;result[:mh,(w-mw)//2:(w-mw)//2+mw]=mark
 elif target in 'şŞçÇ':
  C,cc=('c','ç') if target.islower() else ('C','Ç')
  if ord(cc) in R:
   raw=glyph(a,R[ord(cc)]);plain=glyph(a,R[ord(C)]);delta=raw.shape[0]-plain.shape[0];assert delta>0;mark=fit(raw[-delta:],w,delta)
  else:
   delta=max(3,round(h*.25));mw=min(w,max(3,round(w*.32)));mark=np.zeros((delta,mw),np.uint8);center=mw//2
   for yy,xx in enumerate([center if y<delta//2 else max(0,center-1) for y in range(delta)]):mark[yy,xx:min(mw,xx+max(1,round(mw*.4)))]=ink
  result=np.zeros((h+delta,w),np.uint8);result[:h]=base;mh,mw=mark.shape;result[h:h+mh,(w-mw)//2:(w-mw)//2+mw]=mark
 assert np.any(result) and result.shape[0]<=255 and result.shape[1]<=255
 r=bytearray(d);struct.pack_into('>HBB',r,0,ord(target),result.shape[1],result.shape[0]);vy=struct.unpack('b',d[10:11])[0]+dy;assert -128<=vy<=127;struct.pack_into('b',r,10,vy);r[11]=0
 return result,bytes(r)

def prepare(source,folder):
 b=source.read_bytes();n,g,k,i,w,h,R,A,T,kc=parse(b);a=pixels(A,w,h);mats={}
 for t,c in TARGETS.items():
  if ord(t) not in R:mats[t]=new_glyph(a,R,t,c)
 assert len(mats)==(12 if source.name=='comicFnt.gfn' else 6)
 H=(max(m.shape[0] for m,r in mats.values())+7)&~7;strip=np.zeros((H,w),np.uint8);records=[];x=0
 for t,(m,r) in mats.items():
  hh,ww=m.shape;assert x+ww<=w;strip[:hh,x:x+ww]=m
  records.append({'char':t,'donor':TARGETS[t],'x':x,'y':0,'width':ww,'height':hh,'advance':r[8],'x_bearing':struct.unpack('b',r[9:10])[0],'y_bearing':struct.unpack('b',r[10:11])[0],'kerning_count':0});x+=ww+1
 folder.mkdir(parents=True,exist_ok=True);plan=folder/'plan.json';png=folder/'strip.png';assert not plan.exists() and not png.exists()
 im=Image.fromarray(strip,'P');im.putpalette([v for z in range(256) for v in [min(15,z)*17]*3]);im.save(png)
 plan.write_text(json.dumps({'source_sha256':sha(b),'native_width':w,'source_height':h,'source_records':n,'kerning_pairs':kc,'strip_height':H,'records':records},ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def load(source,folder):
 b=source.read_bytes();n,g,k,i,w,h,R,A,T,kc=parse(b);spec=json.loads((folder/'plan.json').read_text(encoding='utf8'));assert spec['source_sha256']==sha(b) and (spec['native_width'],spec['source_height'],spec['source_records'],spec['kerning_pairs'])==(w,h,n,kc)
 im=Image.open(folder/'strip.png');assert im.mode=='P' and im.size==(w,spec['strip_height']) and im.height%8==0;strip=np.asarray(im);assert strip.max()<=15
 records={};occupied=np.zeros(strip.shape,dtype=bool)
 for r in spec['records']:
  c=ord(r['char']);x,y,ww,hh=(r[k] for k in ('x','y','width','height'));assert c not in R and c not in records and r['donor']==TARGETS[r['char']] and 0<=x<x+ww<=w and 0<=y<y+hh<=strip.shape[0] and r['kerning_count']==0
  assert not occupied[y:y+hh,x:x+ww].any() and np.any(strip[y:y+hh,x:x+ww]);occupied[y:y+hh,x:x+ww]=True
  assert 0<=r['advance']<=255 and -128<=r['x_bearing']<=127 and -128<=r['y_bearing']<=127
  records[c]=struct.pack('>HBBHHBbbB',c,ww,hh,x,h+y,r['advance'],r['x_bearing'],r['y_bearing'],0)
 assert set(records)==set(map(ord,TARGETS))-set(R) and not np.any(strip[~occupied]);return b,records,strip

def assemble(b,records,strip):
 n,g,k,i,w,h,R,A,T,kc=parse(b);assert not set(R)&set(records);N=n+len(records);H=h+strip.shape[0];assert H<=1024
 # Preserve every original glyph and sequential kerning block: added glyphs have count zero.
 allr=R|records;table=b''.join(allr[c] for c in sorted(allr));suffix=b[g+n*12:i];K=g+len(table) if k else 0
 bitmaps=A+native(strip);assert len(bitmaps)==w*H//2
 head=bytearray(b[:g]);body=table+suffix;body+=bytes((-(g+len(body)))%16);I=g+len(body);img=bytearray(b[i:i+48]);size=len(bitmaps);v=struct.unpack('>12I',img)
 struct.pack_into('>I',img,4,size+64);struct.pack_into('>I',img,12,size);struct.pack_into('>I',img,28,H);struct.pack_into('>I',img,32,(v[8]&0xff000000)|(size+64));struct.pack_into('>I',img,36,(w<<16)|H)
 out=head+body+img+bitmaps+T;struct.pack_into('<I',out,4,len(out));struct.pack_into('>H',out,10,N);struct.pack_into('>I',out,24,K);struct.pack_into('>I',out,28,I+32);struct.pack_into('>I',out,48,I);struct.pack_into('>f',out,68,1/H)
 parse(bytes(out));return bytes(out)

def build(source,folder):
 if not (folder/'plan.json').exists() and not (folder/'strip.png').exists():prepare(source,folder)
 b,records,strip=load(source,folder);return assemble(b,records,strip)
