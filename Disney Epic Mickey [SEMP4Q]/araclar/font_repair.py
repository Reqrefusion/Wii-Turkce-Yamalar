"""Source-proven SEMP4Q Turkish outline repair, retain legacy archive separately."""
import copy,hashlib,json,struct,zlib
from pathlib import Path
from functools import lru_cache
from font_native import tags,font,packfont,donor_font,CHARS,EN,LIB
from native_inputs import shape,encode,bounds,norm,tuple_meta
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/font_repair'
TARGET={'Ğ':'G','ğ':'g','İ':'I','Ş':'S','ş':'s'}
def sha(b):return hashlib.sha256(b).hexdigest()
def contours(cmd):
 out=[];cur=[]
 for q in cmd:
  if q[0]=='style' and q[2] is not None:
   if cur:out.append(cur)
   cur=[q]
  else:cur.append(q)
 if cur:out.append(cur)
 return out
def translated(cmd,dx,dy):
 r=copy.deepcopy(cmd)
 for q in r:
  if q[0]=='style' and q[2] is not None:q[2][0]+=dx;q[2][1]+=dy
 return r
def move_record(x,y):return ['style',1,[x,y],None,None]
def breve(cx,top,width,height,th):
 half=width//2;bottom=top+height;left=cx-half;right=cx+half
 assert half>th and height>2*th
 # A closed curved bowl: two quadratic outer arcs plus two inside arcs.
 # Coordinates are native DefineFont3 units; thickness/width/height derive from that face's source mark geometry.
 points=[('q',(left,bottom),(cx,bottom)),('q',(right,bottom),(right,top)),('l',(right-th,top)),('q',(right-th,bottom-th),(cx,bottom-th)),('q',(left+th,bottom-th),(left+th,top)),('l',(left,top))]
 out=[move_record(left,top)];x,y=left,top
 for p in points:
  if p[0]=='q':
   _,(u,v),(X,Y)=p;out.append(['q',u-x,v-y,X-u,Y-v]);x,y=X,Y
  else:
   _,(X,Y)=p;out.append(['l',X-x,Y-y]);x,y=X,Y
 assert (x,y)==(left,top)
 return out
def recipe(d,code):
 char=chr(code);base=TARGET[char];v=d[ord(base)];cmd=shape(v[0]);bb=bounds(cmd);cx=(bb[0]+bb[2])//2;mark=None
 source_base=dict(code=ord(base),native=tuple_meta(v),bounds=list(bb))
 if char=='İ':
  donor=d[ord('Ï')];parts=contours(shape(donor[0]));assert len(parts)==3
  p=parts[1];r=bounds(p);dx=cx-(r[0]+r[2])//2;dy=0;mark=translated(p,dx,dy)
  proof=dict(type='native_dot',code=ord('Ï'),native=tuple_meta(donor),contour_index=1,source_bounds=list(r),shift=[dx,dy])
 elif char in 'Şş':
  donor=d[0x00b8];p=shape(donor[0]);assert len(contours(p))==1;r=bounds(p)
  dx=cx-(r[0]+r[2])//2;dy=bb[3]-100-r[1];mark=translated(p,dx,dy)
  proof=dict(type='native_cedilla',code=0x00b8,native=tuple_meta(donor),contour_index=0,source_bounds=list(r),shift=[dx,dy])
 else:
  dc='Š' if char.isupper() else 'š';caron=d[ord(dc)];r=bounds(contours(shape(caron[0]))[-1]);reference=d[ord('S' if char.isupper() else 's')];rb=bounds(shape(reference[0]))
  dot=d[ord('Ï')];db=bounds(contours(shape(dot[0]))[1])
  gap=max(600,rb[1]-r[3]);width=min(r[2]-r[0],max(4000,round((bb[2]-bb[0])*(.50 if char.isupper() else .60))))
  height=min(r[3]-r[1],round(width*.45));th=max(500,round((db[2]-db[0])*.4));top=bb[1]-gap-height
  mark=breve(cx,top,width,height,th)
  proof=dict(type='synthetic_curved_breve',native_breve_absent=True,caron_measure_code=ord(dc),caron_native=tuple_meta(caron),caron_bounds=list(r),cap_reference_code=ord('S' if char.isupper() else 's'),cap_reference_native=tuple_meta(reference),dot_measure_code=ord('Ï'),dot_native=tuple_meta(dot),dot_bounds=list(db),geometry=dict(cx=cx,top=top,width=width,height=height,thickness=th,gap=gap))
 assert mark and len(mark)>3
 result=cmd+mark;rb=bounds(result);mb=bounds(mark)
 if char in 'Ğğİ':assert mb[3]<bb[1] and mb[0]<cx<mb[2]
 else:assert mb[1]>=bb[3]-100 and mb[3]>bb[3]
 enc=encode(result);assert norm(shape(enc))==norm(result) and enc!=d[code][0] and enc!=v[0]
 return result,(enc,v[1],v[2]),dict(base=source_base,mark=proof,combined_bounds=list(rb),mark_bounds=list(mb),source_base_command_count=len(cmd))
@lru_cache(maxsize=1)
def load_plan():
 m=json.loads((DIR/'repair_plan.json').read_text('utf-8'));assert m['title']=='SEMP4Q';return m
def export(en,legacy):
 D=donor_font(en);faces={}
 for name,f in D.items():
  d=f[3];placeholder=d[ord('Ğ')][0]
  assert all(d[ord(c)][0]==placeholder for c in TARGET) and d[ord('ı')][0]!=placeholder
  rr={}
  for ch in TARGET:
   code=ord(ch);cmd,v,proof=recipe(d,code)
   rr[str(code)]=dict(codepoint=f'U+{code:04X}',commands=cmd,native_shape_hex=v[0].hex(),metric=tuple_meta(v),source_proof=proof,legacy_placeholder=tuple_meta(d[code]))
  assert len({r['metric']['shape_sha256'] for r in rr.values()})==5
  faces[name.hex()]=dict(name=name.decode('latin1'),glyphs=rr)
 DIR.mkdir(parents=True,exist_ok=True)
 (DIR/'repair_plan.json').write_text(json.dumps(dict(title='SEMP4Q',source_en_sha256=sha(en),legacy_library_sha256=sha(legacy),faces=faces),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('Generated 10 native repair vectors, source-proven base/dots/cedillas and clearly synthetic curved breve')
def checked_tuples(en,legacy):
 m=load_plan();assert sha(en)==m['source_en_sha256'] and sha(legacy)==m['legacy_library_sha256'];D=donor_font(en);result={}
 for name,f in D.items():
  face=m['faces'][name.hex()];rr={}
  for ch in TARGET:
   code=ord(ch);r=face['glyphs'][str(code)];cmd,v,proof=recipe(f[3],code)
   assert r['source_proof']==proof and r['legacy_placeholder']==tuple_meta(f[3][code])
   assert r['metric']==tuple_meta(v) and r['native_shape_hex']==v[0].hex()
   # Editable repaired commands are permitted only inside established repaired geometry, with exact base commands.
   saved=r['commands'];n=proof['source_base_command_count'];assert norm(saved[:n])==norm(cmd[:n])
   if norm(saved)!=norm(cmd):
    a,b,c,d=proof['combined_bounds'];x,y,X,Y=bounds(saved);assert a<=x<=X<=c and b<=y<=Y<=d
    v=(encode(saved),v[1],v[2])
   rr[code]=v
  assert len({v[0] for v in rr.values()})==5
  result[name]=rr
 return result
def patch_file(data,repaired):
 # Retain exact non-font frames, only rewrite two native DefineFont3 payloads.
 from gfx_labels_dogrula import frame
 header,frames=frame(data);raw=bytearray(header);changed=0
 for t,q,fr in frames:
  if t!=75:raw+=fr;continue
  hd,name,m,g,k=font(q);assert name in repaired and set(repaired[name])<=set(g)
  copyg=dict(g);copyg.update(repaired[name]);new=packfont(hd,m,copyg,k)
  assert list(copyg)==list(g) and all(copyg[c]==v for c,v in g.items() if c not in repaired[name])
  wide=(int.from_bytes(fr[:2],'little')&63)==63 or len(new)>=63
  raw+=struct.pack('<H',(75<<6)|(63 if wide else len(new)))
  if wide:raw+=struct.pack('<I',len(new))
  raw+=new;changed+=1
 assert changed==2
 return data[:4]+struct.pack('<I',len(raw)+8)+zlib.compress(raw,9)
def build(en,legacy):
 r=checked_tuples(en,legacy)
 return patch_file(en,r),patch_file(legacy,r)
def parse_independent(raw):
 # Independent offset/code/shape/advance/bounds/kerning decoder; preserve exact native records.
 assert raw[2]&0x8c==0x8c
 name=raw[5:5+raw[4]];at=5+raw[4];count=int.from_bytes(raw[at:at+2],'little');base=at+2
 off=[base+int.from_bytes(raw[base+4*i:base+4*i+4],'little') for i in range(count+1)]
 assert off[0]==base+4*(count+1) and all(x<y for x,y in zip(off,off[1:]))
 pos=off[-1];codes=[int.from_bytes(raw[pos+2*i:pos+2*i+2],'little') for i in range(count)];assert len(set(codes))==count
 pos+=2*count;metrics=raw[pos:pos+6];pos+=6
 adv=[raw[pos+2*i:pos+2*i+2] for i in range(count)];pos+=2*count;bb=[]
 for i in range(count):
  length=(5+4*(raw[pos]>>3)+7)//8;bb.append(raw[pos:pos+length]);pos+=length
 nk=int.from_bytes(raw[pos:pos+2],'little');pos+=2;assert len(raw)==pos+6*nk
 kern=tuple((int.from_bytes(raw[p:p+2],'little'),int.from_bytes(raw[p+2:p+4],'little'),int.from_bytes(raw[p+4:p+6],'little',signed=True)) for p in range(pos,len(raw),6))
 assert len({(a,b) for a,b,v in kern})==nk
 glyphs={c:(raw[off[i]:off[i+1]],adv[i],bb[i]) for i,c in enumerate(codes)}
 return raw[:at],name,metrics,glyphs,kern
def verify(en,legacy,ne,nl):
 from gfx_labels_dogrula import frame
 expected=checked_tuples(en,legacy);count=0;native={}
 for label,old,new in [('donor',en,ne),('library',legacy,nl)]:
  h,a=frame(old);H,b=frame(new);assert h==H and len(a)==len(b)
  for (t,q,fr),(T,w,Fr) in zip(a,b):
   assert t==T
   if t!=75:assert fr==Fr;continue
   hd,name,m,g,k=parse_independent(q);HD,N,M,G,K=parse_independent(w)
   assert (hd,name,m,k)==(HD,N,M,K) and list(g)==list(G)
   assert all(G[c]==v for c,v in g.items() if c not in expected[name])
   assert all(G[c]==v and G[c][0]!=g[c][0] and G[c][0]!=g[ord('ı')][0] for c,v in expected[name].items())
   assert len({G[c][0] for c in map(ord,TARGET)})==5 and G[ord('ı')]==g[ord('ı')]
   assert all(ord(c) in G for c in CHARS)
   if label=='donor':native[name]={c:G[c] for c in expected[name]}
   else:assert native[name]=={c:G[c] for c in expected[name]}
   count+=len(expected[name])
 assert count==20
 print('FONT REPAIR HATA 0: 10 distinct real repaired glyphs, donor+library 20 native copies; all legacy non-target glyphs/metrics, kerning and other raw frames exact')
 return count
def preview(en,legacy):
 import numpy as np
 from PIL import Image,ImageDraw,ImageFont
 D=donor_font(en);r=checked_tuples(en,legacy);chars=list('ĞğİŞşı')
 # Native quadratic contours, high resolution winding fill preview; not a rebuilt raster font.
 def draw_outline(img,cmd,ox,oy,scale):
  polys=[];x=y=0;points=[]
  for kind,*ds in cmd:
   if kind=='style':
    if ds[1] is not None:
     if points:polys.append(points)
     x,y=ds[1];points=[(x,y)]
   elif kind=='l':
    if not points:points=[(x,y)]
    x+=ds[0];y+=ds[1];points.append((x,y))
   else:
    if not points:points=[(x,y)]
    u,v=x+ds[0],y+ds[1];X,Y=u+ds[2],v+ds[3]
    for j in range(1,17):
     t=j/16;z=1-t;points.append((z*z*x+2*z*t*u+t*t*X,z*z*y+2*z*t*v+t*t*Y))
    x,y=X,Y
  if points:polys.append(points)
  acc=np.zeros((img.height,img.width),dtype=np.int16)
  for p in polys:
   if len(p)<3:continue
   area=sum(x*Y-X*y for (x,y),(X,Y) in zip(p,p[1:]+p[:1]));mask=Image.new('L',img.size);ImageDraw.Draw(mask).polygon([(ox+x*scale,oy+y*scale) for x,y in p],fill=1);acc+=(1 if area>=0 else -1)*np.asarray(mask,dtype=np.int16)
  mask=Image.fromarray(np.where(acc!=0,255,0).astype('uint8'),'L');img.paste((32,40,57),(0,0,img.width,img.height),mask)
 im=Image.new('RGB',(1080,800),'white');dr=ImageDraw.Draw(im);ft=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',20)
 for i,(name,face) in enumerate(D.items()):
  y=i*400;dr.text((20,y+5),name.decode('latin1').rstrip('\0'),font=ft,fill='black')
  for j,kind in enumerate(('Legacy source','Repaired')):
   yy=y+35+j*180;dr.text((10,yy),kind,font=ft,fill='black')
   for k,ch in enumerate(chars):
    code=ord(ch);v=face[3][code] if j==0 or ch=='ı' else r[name][code]
    x=156+k*150;dr.line((x,yy+128,x+136,yy+128),fill=(225,225,225))
    cell=Image.new('RGB',(140,130),'white');draw_outline(cell,shape(v[0]),15,100,0.005);im.paste(cell,(x,yy+28));dr.text((x+52,yy+157),ch,font=ft,fill='black')
 p=DIR/'preview_native_outlines.png';im.save(p);print(p)
if __name__=='__main__':
 import argparse
 from dict_codec import S
 from font_native import patch
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');p.add_argument('--preview',action='store_true');a=p.parse_args()
 en=(S/EN).read_bytes();lib=(S/LIB).read_bytes();legacy=patch(en,lib)
 if a.export:export(en,legacy)
 if a.preview:preview(en,legacy)
 ne,nl=build(en,legacy);verify(en,legacy,ne,nl)
