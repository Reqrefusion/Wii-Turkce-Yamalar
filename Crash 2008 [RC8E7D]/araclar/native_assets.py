"""Source-linked Pure3D TGA font and DXT1/TGA text ROI masks from existing patch."""
import json,hashlib,struct,io
from functools import lru_cache
from PIL import Image,ImageOps
from rcf_codec import G,SRC,entries,chunks,walk,mmap
BASE=G/'varliklar/native_p3d';PLAN=BASE/'plan.json'
OUT=G/'yama/riivolution/RC8E7D/files'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def texture_tiles(chunk,kind):
 import strap_native,legal_native
 _,s,t=struct.unpack_from('<III',chunk)
 if kind=='strap':
  name=strap_native.name(chunk,0,s);tiles,widths=strap_native.parse(chunk,0,s,t)
  _,_,top,bot=strap_native.geometry(name)
  for pos,raw,im,layer,start in tiles:
   rr=[]
   for l,y,r,z in (top if layer==0 else bot):
    l=max(l-start,0);r=min(r-start,im.width)
    if l<r:rr.append((l,y,r,z))
   if rr:yield pos,raw,im,rr
 else:
  start=0
  for j,(_,q,z,l) in enumerate(chunks(chunk,s,t)):
   if j>=2:break
   (_,r,v,w),=list(chunks(chunk,q+z,q+l));raw=chunk[r+16:r+v];im=Image.open(io.BytesIO(raw));im.load()
   rr=[]
   for a in legal_native.rows():
    x,y,X,Y=map(int,[a['x0'],a['y0'],a['x1'],a['y1']]);x=max(0,x-start);X=min(im.width,X-start)
    if x<X:rr.append((x,y,X,Y))
   if rr:yield r+16,raw,im,rr
   start+=im.width
def block_bytes(raw,w,h,box):
 x,y,X,Y=box;assert x%4==y%4==X%4==Y%4==0
 pitch=w//4*8;return b''.join(raw[128+j*pitch+x//4*8:128+j*pitch+X//4*8] for j in range((h-Y)//4,(h-y)//4))
def put_blocks(out,raw,w,h,box,blocks):
 x,y,X,Y=box;pitch=w//4*8;n=(X-x)//4*8
 assert len(blocks)==n*(Y-y)//4
 for k,j in enumerate(range((h-Y)//4,(h-y)//4)):out[128+j*pitch+x//4*8:128+j*pitch+X//4*8]=blocks[k*n:(k+1)*n]
def indexed(raw,im,box):
 # Palettized TGA bytes are direct top-down native indices, exact BGRA palette.
 x,y,X,Y=box;assert raw[16:18]==bytes.fromhex('0820') and raw[1042:]==im.tobytes()
 return im.crop(box)
def palette_for(raw):return [tuple((r,g,b,a)) for b,g,r,a in struct.iter_unpack('4B',raw[18:1042])]
def save_index(im,raw,fn):
 P=palette_for(raw);im.putpalette([v for p in P for v in p[:3]]);im.info['transparency']=bytes(p[3] for p in P);im.save(BASE/fn)
def alpha_bytes(im):
 a=im.info.get('transparency')
 if a is None:return bytes([255])*256
 if isinstance(a,int):return bytes(0 if i==a else 255 for i in range(256))
 return a+bytes([255])*(256-len(a))
def load_index(fn,raw,size):
 im=Image.open(BASE/fn);P=palette_for(raw)
 assert im.mode=='P' and im.size==size and im.getpalette()==[v for p in P for v in p[:3]] and alpha_bytes(im)==bytes(p[3] for p in P)
 return im
def make_tex(old,new,kind,name):
 rr=[]
 for pos,raw,im,boxes in texture_tiles(old,kind):
  nraw=new[pos:pos+len(raw)];nim=Image.open(io.BytesIO(nraw));nim.load()
  for k,box in enumerate(boxes):
   x,y,X,Y=box;fn=f'{sha(old)[:12]}_{pos}_{k}'
   if raw[:4]==b'DDS ':
    assert raw[84:88]==b'DXT1' and raw[:128]==nraw[:128]
    mask=ImageOps.flip(nim).convert('RGBA').crop(box);mask.save(BASE/(fn+'.png'));blocks=block_bytes(nraw,*im.size,box);(BASE/(fn+'.dxt1')).write_bytes(blocks)
    oldnative=block_bytes(raw,*im.size,box)
   else:
    assert raw[:1042]==nraw[:1042];mask=indexed(nraw,nim,box);save_index(mask,raw,fn+'.png');blocks=mask.tobytes();oldnative=indexed(raw,im,box).tobytes()
   rr.append(dict(position=pos,source_tile_sha=sha(raw),dimensions=list(im.size),roi=list(box),png=fn+'.png',native_file=fn+'.dxt1' if raw[:4]==b'DDS ' else '',source_roi_sha=sha(oldnative),native_sha=sha(blocks),pixel_sha=sha(mask.tobytes())))
 return dict(kind=kind,name=name,source_sha=sha(old),target_sha=sha(new),regions=rr,translations=translations(kind,name))
def translations(kind,name):
 import strap_native,legal_native
 if kind=='strap':
  row=strap_native.rows()[name];return [row['TR_gray'],row['TR_blue']]
 return [r['TR'] for r in legal_native.rows()]
def apply_tex(old,kind,name,record=None,check=False):
 r=record or read()['textures'][name];assert r['source_sha']==sha(old) and r['kind']==kind and r['translations']==translations(kind,name)
 out=bytearray(old);rr=iter(r['regions'])
 for pos,raw,im,boxes in texture_tiles(old,kind):
  new=bytearray(raw)
  for box in boxes:
   q=next(rr);x,y,X,Y=box;assert q['position']==pos and q['roi']==list(box) and q['source_tile_sha']==sha(raw) and q['dimensions']==list(im.size)
   if raw[:4]==b'DDS ':
    assert sha(block_bytes(raw,*im.size,box))==q['source_roi_sha']
    mask=Image.open(BASE/q['png']);assert mask.mode=='RGBA' and mask.size==(X-x,Y-y)
    blocks=(BASE/q['native_file']).read_bytes()
    assert sha(blocks)==q['native_sha']
    if sha(mask.tobytes())!=q['pixel_sha']:
     assert not check
     f=io.BytesIO();ImageOps.flip(mask).save(f,format='DDS',pixel_format='DXT1');blocks=f.getvalue()[128:]
    put_blocks(new,raw,*im.size,box,blocks)
   else:
    assert sha(indexed(raw,im,box).tobytes())==q['source_roi_sha']
    mask=load_index(q['png'],raw,(X-x,Y-y));pix=mask.tobytes()
    if check:assert sha(pix)==q['native_sha']
    for j in range(Y-y):
     i=1042+(y+j)*im.width+x;new[i:i+X-x]=pix[j*(X-x):(j+1)*(X-x)]
  out[pos:pos+len(raw)]=new
 assert next(rr,None) is None
 if check:assert sha(out)==r['target_sha']
 return bytes(out)
def make_font(old,new):
 import font_native as f
 _,at,(_,_,records)=f.glyphs(old);_,nat,(_,_,nr)=f.glyphs(new);a={g[-1]:g for g in records};b={g[-1]:g for g in nr}
 page=4;_,_,_,dp,ds,im=at[page];_,_,_,np,ns,nim=nat[page];raw=old[dp+16:dp+ds];nraw=new[np+16:np+ns]
 assert raw[18:1042]==nraw[18:1042] and im.tobytes()==nim.crop((0,0,*im.size)).tobytes()
 rr=[]
 for ch,base in zip(f.NEW,'GISgis'):
  g=b[ord(ch)];box=f.rect(g,nim);x,y,X,Y=box;assert g[0]==page and y>=im.height
  mask=nim.crop(box);fn=f'font_{ord(ch):04x}.png';save_index(mask,raw,fn)
  donor=a[ord(base)];dim=at[donor[0]][-1]
  rr.append(dict(code=ord(ch),donor=ord(base),donor_record=struct.pack('<I8fI',*donor).hex(),donor_roi=list(f.rect(donor,dim)),record=struct.pack('<I8fI',*g).hex(),roi=list(box),png=fn,native_sha=sha(mask.tobytes())))
 return dict(source_sha=sha(old),target_sha=sha(new),source_size=list(im.size),target_size=list(nim.size),source_palette_sha=sha(raw[18:1042]),glyphs=rr)
def font_cells(font,dest,raw,by,record=None):
 r=record or read()['font'];assert sha(font)==r['source_sha'] and sha(raw[18:1042])==r['source_palette_sha'] and list(dest.size)==r['target_size']
 rr=[]
 for q in r['glyphs']:
  g=struct.unpack('<I8fI',bytes.fromhex(q['record']));assert g[-1]==q['code'];assert struct.pack('<I8fI',*by[q['donor']]).hex()==q['donor_record']
  x,y,X,Y=q['roi'];assert not dest.crop((x,y,X,Y)).getbbox()
  mask=load_index(q['png'],raw,(X-x,Y-y));dest.paste(mask,(x,y));rr.append(g)
 return rr
def inventory():
 import strap_native,legal_native
 idx=(OUT/'rcf_index.bin').read_bytes();app=(OUT/'rcf_append.bin').read_bytes()
 def rec(a,b,oa,ea,ob,eb):
  aa=list(chunks(a,oa,ea));bb=list(chunks(b,ob,eb));assert len(aa)==len(bb)
  for (i,p,s,t),(j,q,v,w) in zip(aa,bb):
   assert i==j
   if i==0x22000:yield 'font','Titans_Large',a[p:p+t],b[q:q+w],p,q
   elif i==0x19005 and strap_native.name(a,p,s) in strap_native.rows():yield 'strap',strap_native.name(a,p,s),a[p:p+t],b[q:q+w],p,q
   elif i==0x19005 and legal_native.name(a,p,s)==legal_native.TEXTURE:yield 'legal',legal_native.TEXTURE,a[p:p+t],b[q:q+w],p,q
   else:yield from rec(a,b,p+s,p+t,q+v,q+w)
 with SRC.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
  base=(len(m)+2047)//2048*2048
  for name,o,z,key,t in entries(m):
   k,no,nz=struct.unpack_from('>III',idx,t)
   if (o,z)==(no,nz):continue
   a=m[o:o+z];b=app[no-base:no-base+nz]
   for kind,n,old,new,p,q in rec(a,b,0,len(a),0,len(b)):yield name,p,q,kind,n,old,new
def export():
 BASE.mkdir(parents=True,exist_ok=True);r=dict(textures={},physical=[])
 for member,p,q,kind,n,old,new in inventory():
  if kind=='font':
   assert 'font' not in r;r['font']=make_font(old,new)
  else:
   if n not in r['textures']:r['textures'][n]=make_tex(old,new,kind,n)
   t=r['textures'][n];assert sha(old)==t['source_sha'] and sha(new)==t['target_sha']
  r['physical'].append([member,p,q,n])
 PLAN.write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8')
def verify():
 import font_native
 r=read();seen=set();physical=[]
 for member,p,q,kind,n,old,new in inventory():
  physical.append([member,p,q,n])
  if kind=='font':assert font_native.font_patch(old)==new and sha(new)==r['font']['target_sha']
  elif n not in seen:assert apply_tex(old,kind,n,check=True)==new;seen.add(n)
  else:assert sha(old)==r['textures'][n]['source_sha'] and sha(new)==r['textures'][n]['target_sha']
 assert physical==r['physical'] and seen==r['textures'].keys()
 print('PURE3D ASSET HATA 0',len(r['font']['glyphs']),'glyphs',len(seen),'textures',len(physical),'physical chunks',sum(len(t['regions']) for t in r['textures'].values()),'tile ROI')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 else:verify()
