from rcf_codec import *
from PIL import Image,ImageDraw
import io
TARGETS='ÇĞİÖŞÜçğıöşü'
NEW='ĞİŞğış'
def packchunk(cid,payload,children=b''):
 return struct.pack('<III',cid,12+len(payload),12+len(payload)+len(children))+payload+children

def glyphs(font):
 _,s,t=struct.unpack_from('<III',font,0); atlas=[]; gl=None; children=list(chunks(font,s,t))
 for ci,p,ss,tt in children:
  if ci==0x19000:
   for ii,q,ms,mt in walk(font,p+ss,p+tt):
    if ii==0x19002:
     assert U(font,q+12)==ms-16; atlas.append((p,ss,tt,q,ms,Image.open(io.BytesIO(font[q+16:q+ms]))))
  if ci==0x22001:
   n=U(font,p+12);assert ss==16+40*n
   gl=(p,ss,[struct.unpack_from('<I8fI',font,p+16+j*40) for j in range(n)])
 assert gl and len(atlas)==U(font,s-4)
 return children,atlas,gl

def rect(g,im):
 w,h=im.size;x0,y0,x1,y1=[round(x) for x in (g[1]*w,g[2]*h,g[3]*w,g[4]*h)]; return x0,h-y1,x1,h-y0

def font_patch(font,use_saved=True):
 child,at,(gp,gs,records)=glyphs(font); by={g[-1]:g for g in records}; assert all(ord(c) in by for c in 'ÇÖÜçöü')
 def crop(c):
  g=by[ord(c)];im=at[g[0]][-1];return im.convert('RGBA').getchannel('A').crop(rect(g,im))
 large=at[1][-1].height==256; page=3 if large else 1
 texture,ts,tt,dp,ds,old=at[page]; w,h=old.size; newh=h if large else 256; dest=Image.new('P',(w,newh),0);dest.putpalette(old.getpalette());dest.info['transparency']=old.info['transparency'];dest.paste(old,(0,0))
 # Choose palette index by alpha for white glyphs. Preserve original palette indices exactly.
 table=Image.new('P',(256,1)); table.putpalette(old.getpalette());table.info['transparency']=old.info['transparency'];table.putdata(range(256)); al=[x[3] for x in table.convert('RGBA').getdata()]; ix=[min(range(256),key=lambda j:abs(al[j]-v)) for v in range(256)]
 if use_saved:
  from native_work import font_fill
  nr=font_fill(font,dest,page,newh,records)
 else:
  nr=[]; x=1;y=155 if large else 133
  for c,base in zip(NEW,'GISgis'):
   g=by[ord(base)]; a=crop(base); box=a.getbbox(); assert box
   if c in 'Ğğ':
    # Native glyph body plus compact antialiased breve in its existing accent space.
    markw=max(5,a.width//2); markh=max(3,a.height//10); scale=4
    mark=Image.new('L',(markw*scale,markh*scale)); d=ImageDraw.Draw(mark); d.arc((0,-markh*scale//2,markw*scale-1,markh*scale-1),0,180,fill=255,width=scale*max(1,markh//3));mark=mark.resize((markw,markh),Image.Resampling.LANCZOS)
    yy=max(0,box[1]-markh-1); a.paste(mark,((a.width-markw)//2,yy),mark)
   elif c=='İ':
    ii=crop('i'); ib=ii.getbbox(); # dot above natural i body, extract first alpha component vertically
    k=ib[1]
    while k<ib[3] and max(ii.crop((0,k,ii.width,k+1)).getdata())<200:k+=1
    while k<ib[3] and max(ii.crop((0,k,ii.width,k+1)).getdata())>=180:k+=1
    dot=ii.crop((ib[0],ib[1],ib[2],k)); dot=dot.crop(dot.getbbox()); a.paste(dot,((a.width-dot.width)//2,max(0,box[1]-dot.height-1)),dot)
   elif c in 'Şş':
    donor=crop('Ç' if c=='Ş' else 'ç'); body=crop('C' if c=='Ş' else 'c'); cut=body.getbbox()[3]; ced=donor.crop((0,cut,donor.width,donor.height));ced=ced.crop(ced.getbbox()); a.paste(ced,((a.width-ced.width)//2,min(a.height-ced.height,box[3])),ced)
   elif c=='ı':
    k=box[1]
    while k<box[3] and max(a.crop((0,k,a.width,k+1)).getdata())<200:k+=1
    while k<box[3] and max(a.crop((0,k,a.width,k+1)).getdata())>=180:k+=1
    assert k<box[3]; a.paste(0,(0,0,a.width,k+1))
   assert a.getbbox() and x+a.width<w and y+a.height<newh
   assert not dest.convert('RGBA').getchannel('A').crop((x,y,x+a.width,y+a.height)).getbbox()
   indexed=Image.new('P',a.size);indexed.putdata([ix[v] for v in a.getdata()]);dest.paste(indexed,(x,y));nr.append((page,x/w,(newh-y-a.height)/newh,(x+a.width)/w,(newh-y)/newh,*g[5:9],ord(c))); x+=a.width+2
 # Original pixel positions and metrics remain: scaled V coordinates only if atlas height grew.
 if newh!=h:records=[(g[0],g[1],(g[2]*h+newh-h)/newh,g[3],(g[4]*h+newh-h)/newh,*g[5:]) if g[0]==page else g for g in records]
 records=sorted(records+nr,key=lambda g:g[-1]); assert len({g[-1] for g in records})==len(records)
 f=io.BytesIO();dest.save(f,format='PNG',transparency=dest.info['transparency']); png=f.getvalue()
 def tex_rebuild(p,ss,tt):
  ci=U(font,p); payload=bytearray(font[p+12:p+ss]);ch=b''
  if ci==0x19002:return packchunk(ci,struct.pack('<I',len(png))+png)
  if ci in (0x19000,0x19001):
   po=1+payload[0]+8; assert U(payload,po)==h; struct.pack_into('<I',payload,po,newh)
  for sub,q,cs,ct in chunks(font,p+ss,p+tt):ch+=tex_rebuild(q,cs,ct)
  return packchunk(ci,payload,ch)
 ch=b''
 for ci,p,ss,tt in child:
  if p==texture:ch+=tex_rebuild(p,ss,tt)
  elif p==gp:ch+=packchunk(ci,struct.pack('<I',len(records))+b''.join(struct.pack('<I8fI',*g) for g in records))
  else:ch+=font[p:p+tt]
 return packchunk(U(font,0),font[12:U(font,4)],ch)

def _font_reference(font):
 return font_patch(font,use_saved=False)

def validate_font(old,new):
 _,a,(_,_,g)=glyphs(old);_,b,(_,_,ng)=glyphs(new); m={x[-1]:x for x in g}; n={x[-1]:x for x in ng}; assert set(n)==set(m)|set(map(ord,NEW))
 for j,(p,q) in enumerate(zip(a,b)):
  x,y=p[-1],q[-1];assert y.size[0]==x.size[0] and y.size[1]>=x.size[1]
  ox=x.convert('RGBA'); ny=y.convert('RGBA').crop((0,0,*x.size))
  for c in NEW:
   v=n[ord(c)]
   if v[0]!=j:continue
   r=rect(v,y); assert not ox.getchannel('A').crop(r).getbbox();ny.paste(ox.crop(r),r)
  assert ox.tobytes()==ny.tobytes()
 for k,v in m.items():
  w=n[k];assert v[0]==w[0] and v[5:]==w[5:]
  if v[0]&0x80000000:assert v==w;continue
  im=a[v[0]][-1];nm=b[w[0]][-1];assert rect(v,im)==rect(w,nm)
 for c in TARGETS:
  z=n[ord(c)];im=b[z[0]][-1].convert('RGBA').getchannel('A');assert im.crop(rect(z,im)).getbbox()
 from native_work import font_meta,font_fill
 meta=font_meta(old);page=meta['target_page'];orig=a[page][-1];actual=b[page][-1]
 expected=Image.new('P',actual.size,0);expected.putpalette(orig.getpalette());expected.info['transparency']=orig.info['transparency'];expected.paste(orig,(0,0))
 added=font_fill(old,expected,page,actual.height,g)
 assert all(n[r[-1]]==r for r in added) and actual.tobytes()==expected.tobytes()
 for i,(oo,nn) in enumerate(zip(a,b)):
  assert oo[-1].getpalette()==nn[-1].getpalette() and oo[-1].info.get('transparency')==nn[-1].info.get('transparency')
  if i!=page:assert oo[-1].tobytes()==nn[-1].tobytes()
 return len(TARGETS)
