"""Native editable HOME and safety-label masks; no original artwork copied."""
import hashlib,json,struct,sys,csv,gzip
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1];A=G/'varliklar/native_system_inputs';M=A/'manifest.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():return json.loads(M.read_text(encoding='utf8'))
def load(r):
 im=Image.open(A/r['png']);im.load();assert im.mode=='L' and list(im.size)==r['size'];return im
def save(name,im,**r):
 png=name+'.png';im.save(A/png);return dict(png=png,size=list(im.size),pixel_sha=sha(im.tobytes()),**r)
def home_mat(data,ch,gid,ng,f):
 r=manifest()['fonts'][sha(data)]['cells'][str(ord(ch))];assert r['gid']==gid and r['new_gid']==ng and list(f.metrik(gid))==r['metric'] and sha(bytes(x for row in f.matris(gid) for x in row))==r['source_mask_sha'];im=load(r);assert im.size==(f.cw,f.ch) and all(v%17==0 for v in im.tobytes());return [[v//17 for v in im.crop((0,y,f.cw,y+1)).tobytes()] for y in range(f.ch)]
def home_label(tpl,tr):
 import home
 r=manifest()['labels'][sha(tpl)+':'+tr];im=load(r);fmt=home.u32(tpl,24);assert r['format']==fmt==0 and im.size==home.decode(tpl).size and all(v%17==0 for v in im.tobytes());w,h=im.size;px=im.load();off=home.u32(tpl,28);out=bytearray(tpl[:off]);
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for v in range(8):
    for u in range(0,8,2):out.append((px[xx+u,yy+v]//17<<4)|(px[xx+u+1,yy+v]//17))
 assert len(out)==len(tpl) and im.getbbox();return bytes(out)
# Native CMPR selectors mapped to editable coverage levels; endpoints are fixed by text style.
LEVEL=(0,255,85,170)
def strap_mask(src,row):
 r=manifest()['strap'][row['path']+':'+row['member']+':'+row['x']+':'+row['y']];assert sha(src)==r['source_member'] and row['TR']==r['text'] and row['color']==r['color'] and [int(row[k]) for k in ('x','y','x2','y2')]==r['roi'];im=load(r);assert all(v in LEVEL for v in im.tobytes());return im
def strap_apply(src,dst,row):
 import strap
 x,y,x2,y2=[int(row[k]) for k in ('x','y','x2','y2')];w,h=struct.unpack_from('>II',src,40);mask=strap_mask(src,row);assert mask.size==(x2-x,y2-y);fg=0x053a if row['color']=='cyan' else 0x5aeb;rr=manifest()['strap'][row['path']+':'+row['member']+':'+row['x']+':'+row['y']];force={tuple(v) for v in rr['white_encoded_blocks']}
 for yy in range(y,y2,4):
  for xx in range(x,x2,4):
   q=strap.blockoff(w,xx,yy);v=[mask.getpixel((xx-x+dx,yy-y+dy)) for dy in range(4) for dx in range(4)];a,z,ind=struct.unpack_from('>HHI',src,q)
   if (xx,yy) not in force and not any(v) and ((a==65535 and ind==0) or (z==65535 and ind==0x55555555)):continue
   sel=0
   for i in v:sel=(sel<<2)|LEVEL.index(i)
   dst[q:q+8]=struct.pack('>HHI',65535,fg,sel)
def run(export=False):
 import home,strap,home_dogrula as hd,strap_dogrula as sd
 root=G/'yama/riivolution/RBWP01/files';m={'fonts':{},'labels':{},'strap':{},'source_archives':{}};physical=0;glyphs=0;regions=0
 if export:A.mkdir(parents=True,exist_ok=False)
 for path,digest in home.inventory().items():
  old=(home.SOURCE/path).read_bytes();new=(root/path).read_bytes();assert sha(old)==digest
  if path.endswith('.csv'):
   assert home.csv_update(path,old)==new;continue
  a,b=hd.archive(old),hd.archive(new);assert a.keys()==b.keys();labels={r['member']:r for r in home.labels() if r['path']==path};m['source_archives'][path]={'source':sha(old),'target':sha(new),'changed':{}}
  for k,v in a.items():
   n=b[k];name=k.rsplit('/',1)[-1]
   if v==n:continue
   m['source_archives'][path]['changed'][k]=[sha(v),sha(n)]
   if v[:4]==b'RFNT':
    ca,_=home.cmap_correct(v);cb,_=home.cmap_correct(n);fa,fb=home.gfx.Font(v),home.gfx.Font(n);fa.cmap=ca;fb.cmap=cb;assert all(cb[c]==i and fa.matris(i)==fb.matris(i) and fa.metrik(i)==fb.metrik(i) for c,i in ca.items());cells={}
    for c,i in cb.items():
     if c in ca:continue
     ch=chr(c);gid=fa.gid({'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch]);assert fa.metrik(gid)==fb.metrik(i);im=Image.new('L',(fb.cw,fb.ch));im.putdata([v*17 for row in fb.matris(i) for v in row]);glyphs+=1
     if export and sha(v) not in m['fonts']:cells[str(c)]=save('font_'+str(c),im,gid=gid,new_gid=i,metric=list(fa.metrik(gid)),source_mask_sha=sha(bytes(x for row in fa.matris(gid) for x in row)))
    if export and sha(v) not in m['fonts']:m['fonts'][sha(v)]={'cells':cells,'target':sha(n)}
    elif export:assert m['fonts'][sha(v)]['target']==sha(n)
   else:
    assert name in labels and sha(v)==labels[name]['sha'] and home.u32(v,24)==0 and v[:64]==n[:64];key=sha(v)+':'+labels[name]['TR'];physical+=1
    if export and key not in m['labels']:m['labels'][key]=save('label_'+str(len(m['labels'])),home.decode(n),format=0,target=sha(n),source_bbox=list(home.decode(v).getbbox()),member=name)
    elif export:assert m['labels'][key]['target']==sha(n)
  hd.restore_archive(old,new,labels)
  if not export:assert home.arc_update(path,old)==new
 rows=list(csv.DictReader((G/'ceviri/strap.csv').open(encoding='utf8',newline='')))
 for path,digest in strap.HASHES.items():
  old=(strap.S/path).read_bytes();new=(root/path).read_bytes();assert sha(old)==digest;m['source_archives'][path]={'source':sha(old),'target':sha(new)}
  for k,((w,h,c),(W,H,d)) in enumerate(zip(sd.chunks(gzip.decompress(old)),sd.chunks(gzip.decompress(new)))):
   assert (w,h)==(W,H) and c[:128]==d[:128];rest=bytearray(d)
   for r in [r for r in rows if r['path']==path and int(r['member'])==k]:
    x,y,x2,y2=[int(r[j]) for j in ('x','y','x2','y2')];fg=0x053a if r['color']=='cyan' else 0x5aeb;im=Image.new('L',(x2-x,y2-y));px=im.load();regions+=1;force=[]
    for yy in range(y,y2,4):
     for xx in range(x,x2,4):
      off=strap.blockoff(w,xx,yy);a,z,ind=struct.unpack_from('>HHI',d,off);rest[off:off+8]=c[off:off+8]
      if d[off:off+8]==c[off:off+8] and ((a==65535 and ind==0) or (z==65535 and ind==0x55555555)):continue
      assert (a,z)==(65535,fg)
      sa,sz,si=struct.unpack_from('>HHI',c,off)
      if ind==0 and c[off:off+8]!=d[off:off+8] and ((sa==65535 and si==0) or (sz==65535 and si==0x55555555)):force.append([xx,yy])
      for i in range(16):px[xx-x+i%4,yy-y+i//4]=LEVEL[(ind>>(30-2*i))&3]
    assert im.getbbox();key=r['path']+':'+r['member']+':'+r['x']+':'+r['y']
    if export:m['strap'][key]=save('strap_'+str(regions),im,source_member=sha(c),target_member=sha(d),roi=[x,y,x2,y2],text=r['TR'],color=r['color'],native_endpoints=[65535,fg],native_coverage_levels=LEVEL,white_encoded_blocks=force)
   assert bytes(rest)==c
 if export:M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 else:
  assert m['source_archives']==manifest()['source_archives']
  assert all((root/p).read_bytes()==b for p,b in strap.build_strap().items())
 print('SYSTEM INPUT HATA 0:',glyphs,'HOME RFNT glyph physical,',physical,'I4 labels,',regions,'native CMPR regions; exact prior source-bound outputs')
if __name__=='__main__':run('--export' in sys.argv)
