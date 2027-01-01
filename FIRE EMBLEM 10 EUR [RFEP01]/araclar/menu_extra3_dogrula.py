'''Validate native faction textures and remove only their spans for first-group verification.'''
import csv,collections
from font_tr import lz10,compress
import graphics_dogrula as GD
import menu_extra2 as N
import menu_extra2_dogrula as V
import menu_extra3 as M

def verify(root,source,outputs):
 from menu_rows import read_menu
 rr=read_menu(root,'extra3')
 assert len(rr)==8
 groups=collections.defaultdict(list);pairs=collections.defaultdict(list)
 for r in rr:groups[r['path']].append(r)
 assert len(groups)==2 and set(groups)<=set(outputs)
 restored=dict(outputs);records=texturebytes=changed=0
 for path,rs in groups.items():
  packed=(source/path).read_bytes();original=lz10(packed);final=lz10(outputs[path]);assert len(original)==len(final)
  oa=GD.records(original);na=GD.records(final);assert oa==na
  previous=bytearray(final);spans=[]
  for r in rs:
   assert N.sha(packed)==r['source_sha256'] and r['EN']!=r['TR'] and r['TR']
   i=int(r['index']);w,h,fmt,o,pal,hdr=oa[i];assert fmt==14 and pal==0 and w%8==h%8==0
   z=w//8*h//8*32;assert (w,h,fmt,o,z)==tuple(int(r[k]) for k in ('width','height','format','offset','length'))
   a=original[o:o+z];b=final[o:o+z];assert N.sha(a)==r['texture_sha256'] and a!=b
   src=N.decode(a,w,h,fmt);dst=N.decode(b,w,h,fmt);assert src.getchannel('A').getbbox() and dst.getchannel('A').getbbox()
   assert b==N.encode(M.draw(src,r['TR']),a,fmt)
   for j in range(0,z,8):
    if V.cmpr_empty(a[j:j+8]) and V.cmpr_empty(b[j:j+8]):assert a[j:j+8]==b[j:j+8]
   previous[o:o+z]=a;spans.append((o,o+z));records+=1;texturebytes+=z;changed+=sum(x!=y for x,y in zip(a,b))
   pairs[(path.replace('_w.cms','.cms'),i)].append((N.sha(a),N.sha(b),r['EN'],r['TR']))
  assert all(a[1]<=b[0] for a,b in zip(sorted(spans),sorted(spans)[1:]))
  restored[path]=compress(bytes(previous));assert lz10(restored[path])==bytes(previous)
  print('MENU EXTRA3 HATA 0',path,len(rs),'native faction textures verified')
 assert records==8 and len(pairs)==4 and all(len(v)==2 and v[0]==v[1] for v in pairs.values())
 # Calling first-group verifier on restored proves all previous translated and
 # nontext bytes, including unrelated textures, survived composition.
 return restored,dict(physical_labels=records,unique_labels=len(pairs),files=len(groups),native_texture_bytes=texturebytes,changed_bytes=changed)
