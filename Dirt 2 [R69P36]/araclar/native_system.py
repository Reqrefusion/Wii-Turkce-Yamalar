"""Editable local PTEX/HOME masks tied to real source and existing native output."""
import json,hashlib,struct,csv,sys,tempfile
from PIL import Image
from dirt_codec import ROOT,SOURCE,chunks
A=ROOT/'varliklar/native_system';M=A/'manifest.json';PATCH=ROOT/'yama/riivolution/R69P36/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():return json.loads(M.read_text(encoding='utf8'))
def load(row,mode):
 im=Image.open(A/row['png']);im.load();assert im.mode==mode and list(im.size)==row['size'];return im
def saved(name,im,**fields):
 png=name+'.png';im.save(A/png);return dict(png=png,size=list(im.size),pixel_sha=sha(im.tobytes()),**fields)
def planes(name,row,desc,c,a):
 r=manifest()['raster'][name+':'+row['hash']];assert row['TR']==r['text'] and sha(c+a)==r['source_sha'] and list(desc[:6])+list(desc[7:])==r['descriptor'];im=load(r,'LA');return im.getchannel('L'),im.getchannel('A')
def cmpr_image(kind,row,desc,source):
 key=kind+':'+row['texture']+':'+row['x0']+':'+row['y0'];r=manifest()[kind][key];assert r['text']==row['TR'] and list(desc)==r['descriptor'] and sha(source)==r['source_sha'] and [int(row[k]) for k in ('x0','y0','x1','y1')]==r['roi'];return load(r,'RGB')
def home_mat(data,ch,gid,ng,f):
 r=manifest()['home_font'][sha(data)]['cells'][str(ord(ch))];assert r['gid']==gid and r['new_gid']==ng and list(f.metrik(gid))==r['metric'] and sha(bytes(v for row in f.matris(gid) for v in row))==r['source_pixel_sha'];im=load(r,'L');assert im.size==(f.cw,f.ch) and all(v%17==0 for v in im.tobytes());return [[v//17 for v in im.crop((0,y,f.cw,y+1)).tobytes()] for y in range(f.ch)]
def home_label(tpl,tr):
 import home
 r=manifest()['home_labels'][sha(tpl)+':'+tr];im=load(r,'L');assert im.size==home.decode(tpl).size and all(v%17==0 for v in im.tobytes());w,h=im.size;px=im.load();off=home.u32(tpl,28);out=bytearray(tpl[:off]);
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for v in range(8):
    for u in range(0,8,2):out.append((px[xx+u,yy+v]//17<<4)|(px[xx+u+1,yy+v]//17))
 assert len(out)==len(tpl) and im.getbbox();return bytes(out)
def ptex(raw):return next(b for tag,b,pad in chunks(raw) if tag==b'PTEX')
def desc(b,i):return struct.unpack_from('>II4H4I',b,12+32*i)
def selected(b,wanted):
 out={}
 for i in range(struct.unpack_from('>I',b,8)[0]):
  d=desc(b,i);k,fmt,w,h,pw,ph,o,fx,fy,z=d
  if k in wanted:assert k not in out;out[k]=(12+32*i,d,b[o:o+z],b[o+z:o+2*z])
 assert out.keys()==wanted;return out
def u8(b):
 off=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,off+8)[0];pool=off+n*12;out={}
 for i in range(1,n):
  t,o,z=struct.unpack_from('>III',b,off+12*i)
  if not t>>24:
   k=pool+(t&0xffffff);out[b[k:b.index(0,k)].decode('ascii')]=b[o:o+z]
 return out
def run(export=False):
 import raster,strap,licence,home,home_source,font_native as f,raster_dogrula as rd
 m={'raster':{},'strap':{},'licence':{},'home_font':{},'home_labels':{},'source_files':{}};unique={};physical=0;tiles=0
 if export:A.mkdir(parents=True,exist_ok=False)
 names={r['file'] for r in csv.DictReader((ROOT/'ceviri/raster.csv').open(encoding='utf-8-sig'))}
 for name in sorted(names):
  old=(SOURCE/name).read_bytes();new=(PATCH/'UI'/name).read_bytes();m['source_files']['UI/'+name]=[sha(old),sha(new)];rs=raster.rows(name);want={int(r['hash'],16) for r in rs};a=selected(ptex(old),want);b=selected(ptex(new),want)
  for row in rs:
   key=int(row['hash'],16);_,d,c,al=a[key];_,dt,ct,at=b[key];_,_,w,h,pw,ph,o,fx,fy,z=d;assert list(d[:6])+list(d[7:])==list(dt[:6])+list(dt[7:]);tiles+=rd.verify_label(name,key,a[key],b[key]);physical+=1
   if export:
    col,alpha=raster.render(f.i4_decode(al,pw,ph),w,h,pw,ph,row['TR']);image=Image.merge('LA',(col,alpha));u=(sha(c+al),row['TR'],tuple(d[:6])+tuple(d[7:]),sha(ct+at),sha(image.tobytes()))
    if u not in unique:unique[u]=saved('raster_'+str(len(unique)),image)
    r=dict(unique[u],text=row['TR'],source_sha=sha(c+al),target_sha=sha(ct+at),descriptor=list(d[:6])+list(d[7:]),source_offset=o,target_offset=dt[6],source_bbox=list(f.i4_decode(al,pw,ph).getbbox()));m['raster'][name+':'+row['hash']]=r
   else:col,alpha=planes(name,row,d,c,al)
   nc,na=f.cmpr_encode(col),f.i4_encode(alpha);outc,outa=bytearray(c),bytearray(al)
   for q in range(0,z,32):
    if any(al[q:q+32]) or any(na[q:q+32]):outc[q:q+32]=nc[q:q+32];outa[q:q+32]=na[q:q+32]
   assert bytes(outc)==ct and bytes(outa)==at,(name,row['hash'])
 for kind,filename,rs in [('strap','wiistrap_EN.dat',strap.rowlist()),('licence','licence_EN.dat',licence.rows())]:
  old=(SOURCE/filename).read_bytes();new=(PATCH/'UI'/filename).read_bytes();m['source_files']['UI/'+filename]=[sha(old),sha(new)];a,b=ptex(old),ptex(new);restore=bytearray(b)
  for i,row in enumerate(rs):
   d=desc(a,int(row['texture']));assert d==desc(b,int(row['texture']));_,fmt,w,h,pw,ph,o,fx,fy,z=d;assert fmt==0;x,y,x2,y2=[int(row[k]) for k in ('x0','y0','x1','y1')];fg=(0,0,0) if kind=='licence' else ((90,90,90) if row['kind']=='grey' else (0,167,215));key=kind+':'+row['texture']+':'+row['x0']+':'+row['y0']
   if export:
    if kind=='licence':im=licence.render(x2-x,y2-y,row['TR'])
    else:
     im=Image.new('RGB',(x2-x,y2-y));
     for yy in range(y,y2,8):
      for xx in range(x,x2,8):q=o+32*((yy//8)*(w//8)+xx//8);im.paste(strap.tiledecode(b[q:q+32]),(xx-x,yy-y))
    m[kind][key]=saved(kind+'_'+str(i),im,text=row['TR'],source_sha=sha(a[o:o+z]),target_sha=sha(b[o:o+z]),descriptor=list(d),roi=[x,y,x2,y2],endpoint=strap.word(fg))
   else:im=cmpr_image(kind,row,d,a[o:o+z])
   for yy in range(y,y2,8):
    for xx in range(x,x2,8):
     q=o+32*((yy//8)*(w//8)+xx//8);crop=im.crop((xx-x,yy-y,xx-x+8,yy-y+8));src=a[q:q+32];expected=src if kind=='licence' and strap.tiledecode(src).convert('L').getextrema()[1]<=30 and crop.convert('L').getextrema()[1]<=10 else strap.tileencode(crop,fg);assert expected==b[q:q+32],(kind,i,xx,yy);restore[q:q+32]=src
  assert bytes(restore)==a
 old=home_source.source('homeBtn_ENG.arc');new=(PATCH/home_source.PREFIX/'homeBtn_ENG.arc').read_bytes();m['source_files'][home_source.PREFIX+'homeBtn_ENG.arc']=[sha(old),sha(new)];a,b=u8(old),u8(new);labels={r['dosya']:r['TR'] for r in csv.DictReader((ROOT/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))};glyph_count=0;label_count=0
 for k,o in a.items():
  n=b[k]
  if o==n:continue
  if o[:4]==b'RFNT':
   ca,_=home.cmap_correct(o);cb,_=home.cmap_correct(n);fa=home.gfx.Font(o);fb=home.gfx.Font(n);fa.cmap=ca;fb.cmap=cb;assert all(cb[c]==i and fa.matris(i)==fb.matris(i) and fa.metrik(i)==fb.metrik(i) for c,i in ca.items());cells={}
   for code,i in cb.items():
    if code in ca:continue
    gid=fa.gid({'ö':'o','ğ':'g','ı':'i','ş':'s'}[chr(code)]);assert fa.metrik(gid)==fb.metrik(i);im=Image.new('L',(fb.cw,fb.ch));im.putdata([v*17 for r in fb.matris(i) for v in r]);glyph_count+=1
    if export:cells[str(code)]=saved('home_font_'+str(code),im,gid=gid,new_gid=i,metric=list(fa.metrik(gid)),source_pixel_sha=sha(bytes(v for r in fa.matris(gid) for v in r)))
   if export:m['home_font'][sha(o)]={'target_sha':sha(n),'cells':cells}
  else:
   assert k in labels and n[:64]==o[:64];label_count+=1
   if export:m['home_labels'][sha(o)+':'+labels[k]]=saved('home_label_'+str(label_count),home.decode(n),target_sha=sha(n),member=k,source_bbox=list(home.decode(o).getbbox()))
 if export:M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 else:assert m['source_files']==manifest()['source_files'] and home.archive(old)==new
 print('NATIVE SYSTEM HATA 0:',physical,'PTEX records',tiles,'native changed tiles; 2 licence and 4 strap ROI;',glyph_count,'HOME RFNT glyph',label_count,'I4 label. Exact prior native payloads')
if __name__=='__main__':run('--export' in sys.argv)
