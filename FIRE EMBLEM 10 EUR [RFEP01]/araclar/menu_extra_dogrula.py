"""Independent texture addressing, archive reconstruction and paired locale checks."""
import csv,hashlib,struct,collections
from PIL import Image
from font_tr import lz10
import graphics_dogrula as GD
import menu_extra as M

def sha(b):return hashlib.sha256(b).hexdigest()
def pixel_offsets(x,y,w,fmt):
 tile=(y//4)*(w//4)+x//4;idx=(y%4)*4+x%4
 if fmt==5:return (tile*32+idx*2,tile*32+idx*2+1)
 base=tile*64;return (base+idx*2,base+idx*2+1,base+32+idx*2,base+33+idx*2)
def alpha_at(raw,x,y,w,fmt):
 off=pixel_offsets(x,y,w,fmt)
 if fmt==6:return raw[off[0]]
 v=(raw[off[0]]<<8)|raw[off[1]];return 255 if v&0x8000 else round((v>>12)*255/7)

def verify(root,source,outputs):
 from menu_rows import read_menu
 rr=read_menu(root,'extra1');assert len(rr)==40
 groups=collections.defaultdict(list);pairs=collections.defaultdict(list)
 for r in rr:groups[r['path']].append(r)
 assert len(groups)==10 and set(groups)==set(outputs);records=0;changed=0;texturebytes=0
 for path,rs in groups.items():
  packed=(source/path).read_bytes();old=lz10(packed);new=lz10(outputs[path]);assert len(old)==len(new)
  oa=GD.records(old);na=GD.records(new);assert oa==na
  expected=bytearray(old);spans=[]
  for r in rs:
   assert sha(packed)==r['source_sha256'] and r['EN']!=r['TR'] and r['TR'];i=int(r['index']);w,h,fmt,o,pal,hdr=oa[i];z=w*h*(2 if fmt==5 else 4)
   assert fmt in (5,6) and pal==0 and (w,h,fmt,o,z)==tuple(int(r[k]) for k in ('width','height','format','offset','length'))
   a=old[o:o+z];b=new[o:o+z];assert sha(a)==r['texture_sha256'] and a!=b
   src=M.decode(a,w,h,fmt);dst=M.decode(b,w,h,fmt);assert src.getchannel('A').getbbox() and dst.getchannel('A').getbbox()
   assert b==M.encode(M.draw(src,r['TR'],r['style']),a,fmt)
   # No changes to alpha-zero pixels in either image, including original hidden RGB.
   for y in range(h):
    for x in range(w):
     if alpha_at(a,x,y,w,fmt)==alpha_at(b,x,y,w,fmt)==0:
      assert all(a[k]==b[k] for k in pixel_offsets(x,y,w,fmt))
   expected[o:o+z]=b;spans.append((o,o+z));records+=1;texturebytes+=z;changed+=sum(x!=y for x,y in zip(a,b));pairs[(path.replace('_w.cms','.cms'),i)].append((sha(a),sha(b),r['EN'],r['TR']))
  assert all(a[1]<=b[0] for a,b in zip(sorted(spans),sorted(spans)[1:])) and bytes(expected)==new
  print('MENU EXTRA HATA 0',path,len(rs),'textures, all outside texture bytes exact')
 assert len(pairs)==20 and all(len(v)==2 and v[0]==v[1] for v in pairs.values()) and records==40
 return dict(physical_labels=records,unique_labels=len(pairs),files=len(groups),native_texture_bytes=texturebytes,changed_bytes=changed)
