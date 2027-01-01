"""Source-bound accepted LZO TPL CMPR safety text-only masks and native blocks."""
import json,struct,hashlib,lzo
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/safety_native';PLAN=BASE/'plan.json';OUT=ROOT/'yama/riivolution/RCVP41'
def sha(b):return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def read():return json.loads(PLAN.read_text(encoding='utf8'))
def decode_block(q):
 import safety
 a,b,idx=struct.unpack_from('>HHI',q);c,d=safety.rgb(a),safety.rgb(b)
 p=[(*c,255),(*d,255),(*( (2*x+y)//3 for x,y in zip(c,d)),255),(*( (x+2*y)//3 for x,y in zip(c,d)),255)] if a>b else [(*c,255),(*d,255),(*( (x+y)//2 for x,y in zip(c,d)),255),(0,0,0,0)]
 im=Image.new('RGBA',(4,4));im.putdata([p[(idx>>(30-2*j))&3] for j in range(16)]);return im
def encode_block(im):
 import safety
 colors=list(im.getdata());assert all(c[3]==255 for c in colors)
 low=min(colors,key=lambda c:sum(c[:3]));high=max(colors,key=lambda c:sum(c[:3]))
 a,b=sorted((safety.rgb565(high[:3]),safety.rgb565(low[:3])),reverse=True)
 c,d=safety.rgb(a),safety.rgb(b);p=[c,d,tuple((2*x+y)//3 for x,y in zip(c,d)),tuple((x+2*y)//3 for x,y in zip(c,d))] if a>b else [c,d,tuple((x+y)//2 for x,y in zip(c,d))]
 v=0
 for q in colors:v=v*4+min(range(len(p)),key=lambda i:sum((q[j]-p[i][j])**2 for j in range(3)))
 return struct.pack('>HHI',a,b,v)
def crop(b,w,box):
 import safety
 x,y,X,Y=box;assert all(i%4==0 for i in box)
 im=Image.new('RGBA',(X-x,Y-y));blocks=bytearray()
 for yy in range(y,Y,4):
  for xx in range(x,X,4):
   o=safety.offset(xx,yy,w);q=b[o:o+8];blocks+=q;im.paste(decode_block(q),(xx-x,yy-y))
 return im,bytes(blocks)
def export():
 import yama_uret as Y,safety
 BASE.mkdir(parents=True,exist_ok=True);fat,dat,recs,res=Y.read_source(Y.SRC)
 nf=(OUT/'common.fat').read_bytes();tail=(OUT/'common.dat.tail').read_bytes();base=len(dat)//32*32
 nr={h:(o,n) for o,n,h in struct.iter_unpack('<III',nf[8:])};or_= {h:(o,n) for o,n,h in recs}
 p=dict(source_fat_sha=sha(fat),source_dat_sha=sha(dat),output_fat_sha=sha(nf),output_tail_sha=sha(tail),tail_base=base,resources={})
 groups={}
 for r in safety.rows(ROOT):groups.setdefault(int(r['hash'],16),[]).append(r)
 for key,rr in groups.items():
  old=res[key];o,n=nr[key];new=tail[o-base:o-base+n];N=struct.unpack_from('<I',old)[0];assert struct.unpack_from('<I',new)[0]==N
  a=lzo.decompress(old[4:],False,N);b=lzo.decompress(new[4:],False,N);h,w,fmt,off=struct.unpack_from('>HHII',a,20);assert fmt==14 and off==64 and a[:64]==b[:64]
  r=dict(hash=key,source_record=list(or_[key]),target_record=list(nr[key]),source_sha=sha(old),target_sha=sha(new),source_decoded_sha=sha(a),target_decoded_sha=sha(b),header_sha=sha(a[:64]),dimensions=[w,h],regions=[])
  for j,row in enumerate(rr):
   assert sha(old)==row['source_sha'];box=list(map(int,row['roi'].split(',')));_,src=crop(a,w,box);im,blocks=crop(b,w,box)
   fn=f'{key:08x}_{j}.png';native=f'{key:08x}_{j}.cmpr';im.save(BASE/fn);(BASE/native).write_bytes(blocks)
   r['regions'].append(dict(roi=box,translation=row['TR'],style=row['style'],source_roi_sha=sha(src),native_sha=sha(blocks),pixel_sha=sha(im.tobytes()),png=fn,blocks=native))
  p['resources'][f'{key:08x}']=r
 PLAN.write_text(json.dumps(p,ensure_ascii=False,indent=1),encoding='utf8')
def patch(raw,rr,check=False):
 import safety
 r=read()['resources'][f'{int(rr[0]["hash"],16):08x}'];assert sha(raw)==r['source_sha'];n=struct.unpack_from('<I',raw)[0];b=lzo.decompress(raw[4:],False,n);h,w,fmt,off=struct.unpack_from('>HHII',b,20)
 assert [w,h]==r['dimensions'] and fmt==14 and off==64 and sha(b)==r['source_decoded_sha'] and sha(b[:64])==r['header_sha'];out=bytearray(b)
 for row,q in zip(rr,r['regions']):
  x,y,X,Y=q['roi'];assert list(map(int,row['roi'].split(',')))==q['roi'] and row['TR']==q['translation'] and row['style']==q['style'] and sha(crop(b,w,q['roi'])[1])==q['source_roi_sha']
  im=Image.open(BASE/q['png']);assert im.mode=='RGBA' and im.size==(X-x,Y-y);native=(BASE/q['blocks']).read_bytes();assert sha(native)==q['native_sha'];changed=sha(im.tobytes())!=q['pixel_sha'];k=0
  for yy in range(y,Y,4):
   for xx in range(x,X,4):
    i=safety.offset(xx,yy,w);block=native[k:k+8]
    if changed:
     desired=im.crop((xx-x,yy-y,xx-x+4,yy-y+4))
     if desired.tobytes()!=decode_block(block).tobytes():block=encode_block(desired)
    out[i:i+8]=block;k+=8
  assert k==len(native)
 result=struct.pack('<I',n)+lzo.compress(bytes(out),9,False)
 if check:assert sha(result)==r['target_sha'] and sha(out)==r['target_decoded_sha']
 return result
def verify():
 import yama_uret as Y,safety
 p=read();fat,dat,recs,res=Y.read_source(Y.SRC);nf=(OUT/'common.fat').read_bytes();tail=(OUT/'common.dat.tail').read_bytes();assert sha(fat)==p['source_fat_sha'] and sha(dat)==p['source_dat_sha'] and sha(nf)==p['output_fat_sha'] and sha(tail)==p['output_tail_sha']
 groups={}
 for r in safety.rows(ROOT):groups.setdefault(int(r['hash'],16),[]).append(r)
 for k,rr in groups.items():
  r=p['resources'][f'{k:08x}'];o,n=r['target_record'];assert patch(res[k],rr,True)==tail[o-p['tail_base']:o-p['tail_base']+n]
 print('SAFETY ASSET HATA 0',len(groups),'LZO resources',sum(len(q) for q in groups.values()),'actual text ROI')
if __name__=='__main__':
 import sys
 if '--export' in sys.argv:export()
 verify()
