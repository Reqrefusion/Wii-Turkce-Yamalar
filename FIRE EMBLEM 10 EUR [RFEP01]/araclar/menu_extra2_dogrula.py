"""Independent native block/texture bounds; archive reconstruction and locale pairing."""
import csv,hashlib,struct,collections
from font_tr import lz10
import graphics_dogrula as GD
import menu_extra2 as M

def sha(b):return hashlib.sha256(b).hexdigest()
def ia_pos(x,y,w,fmt):
 bw,bh={2:(8,4),3:(4,4)}[fmt];tile=(y//bh)*(w//bw)+x//bw;idx=(y%bh)*bw+x%bw;return tile*32+idx*(1 if fmt==2 else 2)
def alpha(q,x,y,w,fmt):
 a=q[ia_pos(x,y,w,fmt)];return (a>>4)*17 if fmt==2 else a

def cmpr_empty(q):
 a,b,z=struct.unpack('>HHI',q);return a<=b and z==0xffffffff

def verify(root,source,outputs):
 rr=list(csv.DictReader((root/'ceviri/menu_extra2.csv').open(encoding='utf-8-sig',newline='')));assert len(rr)==16
 groups=collections.defaultdict(list);pairs=collections.defaultdict(list)
 for r in rr:groups[r['path']].append(r)
 assert len(groups)==7 and set(groups)==set(outputs);records=total=changed=0
 for path,rs in groups.items():
  packed=(source/path).read_bytes();old=lz10(packed);new=lz10(outputs[path]);assert len(old)==len(new)
  oa=GD.records(old);na=GD.records(new);assert oa==na;expected=bytearray(old);spans=[]
  for r in rs:
   assert sha(packed)==r['source_sha256'] and r['EN']!=r['TR'] and r['TR'];i=int(r['index']);w,h,fmt,o,pal,hdr=oa[i];bw,bh={2:(8,4),3:(4,4),14:(8,8)}[fmt];assert w%bw==h%bh==0 and pal==0;z=w//bw*h//bh*32
   assert (w,h,fmt,o,z)==tuple(int(r[k]) for k in ('width','height','format','offset','length'));a=old[o:o+z];b=new[o:o+z];assert sha(a)==r['texture_sha256'] and a!=b
   src=M.decode(a,w,h,fmt);dst=M.decode(b,w,h,fmt);assert src.getchannel('A').getbbox() and dst.getchannel('A').getbbox() and b==M.encode(M.draw(src,r['TR'],r['style']),a,fmt)
   if fmt in (2,3):
    for y in range(h):
     for x in range(w):
      if alpha(a,x,y,w,fmt)==alpha(b,x,y,w,fmt)==0:
       j=ia_pos(x,y,w,fmt);q=1 if fmt==2 else 2;assert a[j:j+q]==b[j:j+q]
   else:
    for j in range(0,z,8):
     if cmpr_empty(a[j:j+8]) and cmpr_empty(b[j:j+8]):assert a[j:j+8]==b[j:j+8]
   expected[o:o+z]=b;spans.append((o,o+z));records+=1;total+=z;changed+=sum(x!=y for x,y in zip(a,b));pairs[(path.replace('_w.cms','.cms'),i)].append((sha(a),sha(b),r['EN'],r['TR']))
  assert all(a[1]<=b[0] for a,b in zip(sorted(spans),sorted(spans)[1:])) and bytes(expected)==new
  print('MENU EXTRA2 HATA 0',path,len(rs),'textures, all outside texture bytes exact')
 assert records==16 and len(pairs)==9
 for (path,i),v in pairs.items():
  assert len(v)==(1 if 'onbtlwin_en.cms' in path else 2)
  if len(v)==2:
   assert v[0][2:]==v[1][2:]
   if v[0][0]==v[1][0]:assert v[0][1]==v[1][1]
 return dict(physical_labels=records,unique_labels=len(pairs),files=len(groups),native_texture_bytes=total,changed_bytes=changed)
