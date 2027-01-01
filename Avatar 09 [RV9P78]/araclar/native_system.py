"""Editable HOME I4 and native RCB CMPR safety text masks; source-proven, no artwork copy."""
import json,hashlib,struct,csv,sys,zlib
from PIL import Image
from avatar_codec import GAME,SOURCE,pak,data,align
A=GAME/'varliklar/native_system';M=A/'manifest.json';PATCH=GAME/'yama/riivolution/RV9P78/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():return json.loads(M.read_text(encoding='utf8'))
def load(row,mode):
 im=Image.open(A/row['png']);im.load();assert im.mode==mode and list(im.size)==row['size'];return im
def save(name,im,**fields):
 png=name+'.png';im.save(A/png);return dict(png=png,size=list(im.size),pixel_sha=sha(im.tobytes()),**fields)
def home_mat(data,ch,gid,ng,f):
 r=manifest()['home_font'][sha(data)]['cells'][str(ord(ch))];assert r['gid']==gid and r['new_gid']==ng and list(f.metrik(gid))==r['metric'] and sha(bytes(v for row in f.matris(gid) for v in row))==r['base_pixel_sha'];im=load(r,'L');assert im.size==(f.cw,f.ch) and all(v%17==0 for v in im.tobytes());return [[v//17 for v in im.crop((0,y,f.cw,y+1)).tobytes()] for y in range(f.ch)]
def home_label(tpl,tr):
 import home
 r=manifest()['home_labels'][sha(tpl)+':'+tr];im=load(r,'L');assert im.size==home.decode(tpl).size and all(v%17==0 for v in im.tobytes());w,h=im.size;px=im.load();off=home.u32(tpl,28);out=bytearray(tpl[:off]);
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for v in range(8):
    for u in range(0,8,2):out.append((px[xx+u,yy+v]//17<<4)|(px[xx+u+1,yy+v]//17))
 assert len(out)==len(tpl) and im.getbbox();return bytes(out)
def strap_image(raw,row):
 r=manifest()['strap'][row['member']+':'+str(row['box'][0])+':'+str(row['box'][1])];assert r['source_member']==sha(raw)==row['source_sha'] and list(row['box'])==r['roi'] and r['text']==row['TR'] and r['style']==row['style'];return load(r,'RGB')
def u8(b):
 off=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,off+8)[0];pool=off+n*12;out={}
 for i in range(1,n):
  t,o,z=struct.unpack_from('>III',b,off+i*12)
  if not t>>24:
   k=pool+(t&0xffffff);out[b[k:b.index(0,k)].decode('ascii')]=b[o:o+z]
 return out
def run(export=False):
 import home,strap_native as sn,strap_patch as sp,strap_dogrula as sd
 m={'home_font':{},'home_labels':{},'strap':{},'sources':{},'strap_aliases':{}};rs=sn.rows();count=0;glyph_count=0;cache={};unique_proof={}
 if export:A.mkdir(parents=True,exist_ok=False)
 for path in ('home.csv','home_nosave.csv','homeBtn_ENG.arc'):
  old=(SOURCE/'Homebutton2'/path).read_bytes();new=(PATCH/'Homebutton2'/path).read_bytes();m['sources']['Homebutton2/'+path]=[sha(old),sha(new)]
  if path.endswith('.csv'):assert home.csv_patch(path,old)==new;continue
  a,b=u8(old),u8(new);assert a.keys()==b.keys();labels={r['dosya']:r['TR'] for r in csv.DictReader((GAME/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))}
  for k,o in a.items():
   n=b[k]
   if o==n:continue
   if o[:4]==b'RFNT':
    ca,_=home.cmap_correct(o);cb,_=home.cmap_correct(n);fa=home.gfx.Font(o);fb=home.gfx.Font(n);fa.cmap=ca;fb.cmap=cb;assert all(cb[c]==i and fa.matris(i)==fb.matris(i) and fa.metrik(i)==fb.metrik(i) for c,i in ca.items());cells={}
    for code,gid in cb.items():
     if code in ca:continue
     base=fa.gid({'ö':'o','ğ':'g','ı':'i','ş':'s'}[chr(code)]);assert fa.metrik(base)==fb.metrik(gid);im=Image.new('L',(fb.cw,fb.ch));im.putdata([v*17 for r in fb.matris(gid) for v in r]);glyph_count+=1
     if export:cells[str(code)]=save('home_font_'+str(code),im,gid=base,new_gid=gid,metric=list(fa.metrik(base)),base_pixel_sha=sha(bytes(v for row in fa.matris(base) for v in row)))
    if export:m['home_font'][sha(o)]={'target_sha':sha(n),'cells':cells}
   else:
    assert k in labels and n[:64]==o[:64];count+=1
    if export:m['home_labels'][sha(o)+':'+labels[k]]=save('home_label_'+str(count),home.decode(n),target_sha=sha(n),member=k,source_bbox=list(home.decode(o).getbbox()))
  if not export:assert home.archive(old)==new
 physical=regions=0
 for n,expected in sp.BASE['sources'].items():
  d=(SOURCE/'Data'/f'{n}.pak').read_bytes();assert sp.sig(d)==expected;rrs=pak(d);h,a=sp.restore(n,d,rrs);h=bytearray(h);a=bytearray(a);oldh=(sp.ROOT/sp.rel(n,'index')).read_bytes();olda=(sp.ROOT/sp.rel(n,'append')).read_bytes();m['sources']['Data/'+n+'.pak']=[sha(d),sha(oldh),sha(olda)]
  for row in rrs:
   name,at,off,raw,c,codec=row
   if name not in rs:continue
   original=data(d,row);pos,size,clen=struct.unpack_from('>3I',oldh,at);assert pos>=len(d);packed=olda[pos-len(d):pos-len(d)+clen];target=zlib.decompress(packed);assert len(target)==size and target[:80]==original[:80];physical+=1;w,hh=sn.header(original);before=sn.decode(original[80:],w,hh)
   m['strap_aliases'][n+':'+name]={'source_pak_sha':sha(d),'source_member_sha':sha(original),'target_member_sha':sha(target),'source_at':at,'source_ofs':off,'target_ofs':pos,'source_packed_sha':sha(d[off:off+c]),'target_packed_sha':sha(packed)}
   if name not in cache:
    restored=bytearray(target);rebuilt=bytearray(original)
    for r in rs[name]:
     x,y,X,Y=r['box'];k=name+':'+str(x)+':'+str(y);regions+=1
     if export:im=sn.render(r);m['strap'][k]=save('strap_'+str(regions),im,source_member=sha(original),target_member=sha(target),roi=[x,y,X,Y],text=r['TR'],style=r['style'])
     else:im=strap_image(original,r)
     coded=sn.encode(im);stride=(X-x)//8*32
     for yy in range(y,Y,8):
      for xx in range(x,X,8):
       q=80+((yy//8)*(w//8)+xx//8)*32;v=((yy-y)//8)*stride+(xx-x)//8*32;restored[q:q+32]=original[q:q+32]
       if before.crop((xx,yy,xx+8,yy+8)).getextrema()==((255,255),)*3 and im.crop((xx-x,yy-y,xx-x+8,yy-y+8)).getextrema()==((255,255),)*3:continue
       rebuilt[q:q+32]=coded[v:v+32]
    assert bytes(restored)==original and bytes(rebuilt)==target;cache[name]=target
    if not export:assert sn.patch(original,rs[name])==target
   else:assert cache[name]==target and all(r['source_sha']==sha(original) for r in rs[name])
   pack=zlib.compress(cache[name],9);assert pack==packed;a+=bytes(align(len(a))-len(a));offnew=len(d)+len(a);a+=pack;struct.pack_into('>3I',h,at,offnew,size,len(pack))
  a+=bytes(align(len(a))-len(a));assert bytes(h)==oldh and bytes(a)==olda
 if export:M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 else:assert m['sources']==manifest()['sources'] and m['strap_aliases']==manifest()['strap_aliases']
 print('NATIVE SYSTEM HATA0:',glyph_count,'HOME RFNT glyph,',count,'I4 label;',regions,'CMPR ROI /',physical,'physical RCB members; 6 sparse PAK payloads and 3 HOME files exact')
if __name__=='__main__':run('--export' in sys.argv)
