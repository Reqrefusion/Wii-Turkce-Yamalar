"""Editable source-bound native HOME and safety text masks, no artwork copy."""
import json,hashlib,struct,sys
from PIL import Image
import ui_native as u
G=u.ROOT;A=G/'varliklar/native_system';M=A/'manifest.json';PATCH=G/'yama/riivolution/SMNP01/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():return json.loads(M.read_text(encoding='utf8'))
def load(r,mode):
 im=Image.open(A/r['png']);im.load();assert im.mode==mode and list(im.size)==r['size'];return im
def save(name,im,**fields):
 png=name+'.png';im.save(A/png);return dict(png=png,size=list(im.size),pixel_sha=sha(im.tobytes()),**fields)
def home_glyph(f,code,gid,info):
 r=manifest()['font'][sha(f)];assert list(info)==r['source_geometry'] and sha(f[info[-1]:info[-1]+info[4]*info[5]])==r['source_atlas_sha'];c=r['cells'][str(code)];assert c['gid']==gid;im=load(c,'L');assert im.size==tuple(info[:2]) and all(v%17==0 for v in im.tobytes());return im,tuple(c['metric'])
def label(q,text):
 r=manifest()['labels'][sha(q)+':'+text];src,off=u.tpl_mask(q);im=load(r,'L');assert im.size==src.size and all(v%17==0 for v in im.tobytes());w,h=im.size;out=bytearray(q[:off]);px=im.load()
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for v in range(8):
    for z in range(0,8,2):out.append((px[xx+z,yy+v]//17<<4)|(px[xx+z+1,yy+v]//17))
 assert len(out)==len(q) and im.getbbox();return bytes(out)
def strap(q,row):
 r=manifest()['strap'][row['member']];assert sha(q)==r['source_sha'] and row['TR']==r['text'] and row['style']==r['style'] and [int(row[k]) for k in ('x0','y0','x1','y1')]==r['roi'];im=load(r,'RGB');x,y,X,Y=r['roi'];assert im.size==(X-x,Y-y);return im
def glyph(f,gid,info):
 cw,ch,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,ptr=info;sh,cell=divmod(gid,rows*cols);x0=1+(cell%rows)*(cw+1);y0=1+(cell//rows)*(ch+1);im=Image.new('L',(cw,ch));px=im.load()
 for y in range(ch):
  for x in range(cw):
   xx=x0+x;yy=y0+y;off=ptr+sh*ss+((yy//8)*(tw//8)+xx//8)*32+(yy%8)*4+(xx%8)//2;v=f[off]
   px[x,y]=((v&15) if xx%2 else v>>4)*17
 return im,[sh,x0,y0,x0+cw,y0+ch]
def member(raw,path):
 _,o,n=u.u8_entries(raw)[path];return raw[o:o+n]
def run(export=False):
 import ui_dogrula as ud
 m={'font':{},'labels':{},'strap':{},'source_files':{}};labels=0;ng=0
 if export:A.mkdir(parents=True,exist_ok=False)
 for path in u.CSV_PATHS:
  a=u.source(path);b=(PATCH/path).read_bytes();assert u.patch_csv(path,a)==b;m['source_files'][path]=[sha(a),sha(b)]
 a=u.source(u.HOME);b=(PATCH/u.HOME).read_bytes();m['source_files'][u.HOME]=[sha(a),sha(b)];aa,bb=u.u8_entries(a),u.u8_entries(b);assert aa.keys()==bb.keys();spec={r['member']:r for r in u.specs('home_labels.csv')}
 for k in aa:
  o,n=member(a,k),member(b,k)
  if o==n:continue
  name=k.rsplit('/',1)[-1]
  if o[:4]==b'RFNT':
   _,ca,ma,ia=u.parse_font(o);_,cb,mb,ib=u.parse_font(n);assert all(cb[c]==gid and ma[gid]==mb[gid] and glyph(o,gid,ia)[0].tobytes()==glyph(n,gid,ib)[0].tobytes() for c,gid in ca.items());cells={}
   for code,gid in cb.items():
    if code in ca:continue
    im,roi=glyph(n,gid,ib);assert im.getbbox();ng+=1
    if export:cells[str(code)]=save('home_font_'+str(code),im,gid=gid,metric=list(mb[gid]),roi=roi)
   if export:m['font'][sha(o)]={'target_sha':sha(n),'source_geometry':list(ia),'target_geometry':list(ib),'source_atlas_sha':sha(o[ia[-1]:ia[-1]+ia[4]*ia[5]]),'cells':cells}
  else:
   r=spec[name];assert sha(o)==r['source_sha256'] and r['EN']!=r['TR'];im,start=u.tpl_mask(n);src,off=u.tpl_mask(o);assert start==off and n[:off]==o[:off];labels+=1
   if export:m['labels'][sha(o)+':'+r['TR']]=save('home_label_'+str(labels),im,target_sha=sha(n),member=k,source_bbox=list(src.getbbox()))
 if not export:assert u.home_patch(a)==b
 a=u.source(u.STRAP);b=(PATCH/u.STRAP).read_bytes();m['source_files'][u.STRAP]=[sha(a),sha(b)];aa,bb=u.u8_entries(a),u.u8_entries(b);assert aa==bb;spec={r['member']:r for r in u.specs('strap.csv')};count=0
 for k in aa:
  o,n=member(a,k),member(b,k)
  if o==n:continue
  name=k.rsplit('/',1)[-1];r=spec[name];assert sha(o)==r['source_sha256'];hp=struct.unpack_from('>I',o,12)[0];h,w,fmt,off=struct.unpack_from('>HHII',o,hp);x,y,X,Y=[int(r[k]) for k in ('x0','y0','x1','y1')];assert o[:off]==n[:off];count+=1
  if export:
   im=u.render_safety(r['TR'],X-x,Y-y,r['style']);m['strap'][name]=save('strap_'+str(count),im,member=k,source_sha=sha(o),target_sha=sha(n),format=fmt,texture=[w,h],roi=[x,y,X,Y],text=r['TR'],style=r['style'])
  else:assert u.strap_member(o,r)==n
 if export:M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 else:assert m['source_files']==manifest()['source_files'] and u.strap_patch(a)==b
 ud.validate_ui(PATCH)
 assert (ng,labels,count)==(13,14,3)
 print('NATIVE SYSTEM HATA0:',ng,'I4 RFNT glyphs,',labels,'I4 labels,',count,'strap RGB5A3/CMPR ROIs; four previous FST files exact')
if __name__=='__main__':run('--export' in sys.argv)
