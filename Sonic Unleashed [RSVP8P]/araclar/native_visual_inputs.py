"""RSVP8P native source-proven CI labels and FCO generated IA4 font masks."""
from pathlib import Path
from functools import lru_cache
import hashlib,json,math,os,struct,collections
import numpy as np
from PIL import Image
from sonic_one import B,DEFAULT,lz11dec,one,fte
DIR=B/'varliklar/native_visual_inputs';OUT=B/'yama/riivolution/RSVP8P/files/one_wii_lUS'
def sha(v):return hashlib.sha256(v).hexdigest()
def generated():return os.environ.get('RSVP8P_ASSET_MODE')=='generated'
def key(size,c):return str(size)+':'+str(ord(c))
def gkey(r):return '|'.join(r[c] for c in ('archive','member','x','y'))
def read(r):
 p=DIR/r['png'];assert p.resolve().is_relative_to(DIR.resolve())
 with Image.open(p) as im:
  assert im.mode==r['mode'] and list(im.size)==r['size'];return im.copy()
def save(im,prefix):
 digest=sha(im.tobytes()+bytes(im.getpalette() or [])+bytes(im.info.get('transparency',b'')))
 p=DIR/f'{prefix}_{im.width}x{im.height}_{digest[:22]}.png'
 if not p.exists():im.save(p)
 return {'png':p.name,'mode':im.mode,'size':list(im.size),'pixel_sha256':sha(im.tobytes())}
@lru_cache(maxsize=1)
def plan():return json.loads((DIR/'manifest.json').read_text(encoding='utf8'))
def source_sheet(path,inner,name,items):
 ft=name[:-4]+'.fte';return {'source_fco_sha256':sha(items[name]),'source_fte_sha256':sha(items[ft]),'source_glyph_count':len(fte(items[ft])[1])}
def fast_alpha(b):
 assert b[:4]==b'GCIX' and b[16:20]==b'GVRT' and b[27]==2
 w,h=struct.unpack_from('>HH',b,28);q=np.frombuffer(b[32:],np.uint8);assert q.size==w*h and np.all(q&15==15)
 return ((q.reshape(h//4,w//8,4,8).transpose(0,2,1,3).reshape(h,w)>>4)*17).copy()
def rect(row):
 i,u,v,U,V=row
 return i,math.floor(u*256+1e-5),math.floor(v*256+1e-5),math.ceil(U*256-1e-5),math.ceil(V*256-1e-5)
def glyph_bytes(row):return struct.pack('>I4f',*row).hex()
def inner(d,pre=()):
 items=dict(one(d))
 for n,v in items.items():
  if v[:4]==b'one.':yield from inner(v,pre+(n,))
 yield pre,items
def export():
 import gvr_grafik as G
 from sonic_one import pack_gvr
 DIR.mkdir(parents=True,exist_ok=True);m={'title':'RSVP8P','gvr':{},'font_masks':{},'core':{},'story':{},'extra':{}}
 for path,rs in G.catalog().items():
  old=(DEFAULT/path).read_bytes();new=(OUT/path).read_bytes();a=dict(one(lz11dec(old)));b=dict(one(lz11dec(new)))
  for member,rr in rs.items():
   orig,target=a[member],b[member];P=G.palette(orig);aa=G.decode(orig);bb=G.decode(target);w,h,fmt,N,th,at=G.layout(orig)
   for r in rr:
    x,y,X,Y=G.roi(r);q=bb[y:Y,x:X];o=aa[y:Y,x:X]
    check=G.quantize(G.draw_label(r,X-x,Y-y),P);clear=(P[o][:,:,3]==0)&(P[check][:,:,3]==0);check[clear]=o[clear]
    assert np.array_equal(q,check) and sha(orig)==r['sha256']
    im=Image.fromarray(q,mode='P');im.putpalette(P[:,:3].flatten().tolist());im.info['transparency']=P[:,3].tobytes()
    native=dict(row={k:v for k,v in r.items() if k!='TR'},TR=r['TR'],source_archive_sha256=sha(old),source_texture_sha256=sha(orig),target_texture_sha256=sha(target),source_roi_sha256=sha(o.tobytes()),target_roi_sha256=sha(q.tobytes()),palette_sha256=sha(orig[32:at]),palette_rgba=P.tolist(),geometry=[w,h,fmt,N,th,at,x,y,X,Y])
    native.update(save(im,'ci_roi'));m['gvr'][gkey(r)]=native
 print('GVR',len(m['gvr']),flush=True)
 maps=json.loads((B/'raporlar/glyph_map.json').read_text(encoding='utf8'))
 for stem,mp in maps.items():
  p='font/'+stem+'.onz';a=dict(one(lz11dec((DEFAULT/p).read_bytes())));b=dict(one(lz11dec((OUT/p).read_bytes())))
  fn=next(n for n in a if n.endswith('.fte'));tx,gl=fte(a[fn]);TX,GL=fte(b[fn]);assert TX[:len(tx)]==tx and GL[:len(gl)]==gl
  fco=fn[:-4]+'.fco';r=source_sheet(p,(),fco,a);r.update(source_archive_sha256=sha((DEFAULT/p).read_bytes()),target_fte_sha256=sha(b[fn]),pages=[],glyphs={})
  mask={i:np.zeros((256,256),bool) for i in range(len(tx),len(TX))}
  for gid,c in mp.items():
   gid=int(gid);row=GL[gid-10];i,x,y,X,Y=rect(row);size=round((row[4]-row[2])*256/1.125) if c!=' ' else round((row[3]-row[1])*256*2)
   q=key(size,c);assert q not in r['glyphs'];r['glyphs'][q]={'gid':gid,'native_row_hex':glyph_bytes(row),'rect':[i,x,y,X,Y]}
   if c!=' ':assert not mask[i][y:Y,x:X].any();mask[i][y:Y,x:X]=True
  for i,(name,w,h) in enumerate(TX[len(tx):],len(tx)):
   q=b[name+'.gvr'];im=Image.fromarray(fast_alpha(q));assert im.size==(w,h) and pack_gvr(im)==q
   pix=np.array(im);outside=int(np.count_nonzero(pix[~mask[i]]))
   r['pages'].append(dict(texture_index=i,name=name,dimensions=[w,h],native_sha256=sha(q),outside_ink_pixels=outside,outside_roi_sha256=sha(pix[~mask[i]].tobytes()),outside_roi_nonzero=[[int(x),int(y),int(pix[y,x])] for y,x in np.argwhere((pix!=0)&~mask[i])],**save(im,'core_ia4')))
  m['core'][stem]=r
 print('Core',len(m['core']),sum(len(r['glyphs']) for r in m['core'].values()),sum(z['outside_ink_pixels'] for r in m['core'].values() for z in r['pages']),flush=True)
 for kind in ['story','extra']:
  maps=json.loads((B/'raporlar'/f'{kind}_glyph_map.json').read_text(encoding='utf8'))
  stats=collections.Counter()
  for path,manifest in maps.items():
   old=(DEFAULT/path).read_bytes();new=(OUT/path).read_bytes();assert sha(old)==manifest['source_sha256'] and sha(new)==manifest['patch_sha256']
   sources=dict(inner(lz11dec(old)));targets=dict(inner(lz11dec(new)))
   rec={'source_archive_sha256':sha(old),'sheets':{}}
   for nm,proof in manifest['sheets'].items():
    pre=tuple(nm.split('/')[:-1]);fn=nm.split('/')[-1];a=sources[pre];b=targets[pre];ft=fn[:-4]+'.fte';tx,gl=fte(a[ft]);TX,GL=fte(b[ft]);assert TX[:len(tx)]==tx and GL[:len(gl)]==gl
    sr=source_sheet(path,pre,fn,a);sr.update(target_fte_sha256=sha(b[ft]),glyphs=[],pages=[])
    atlas={i:fast_alpha(b[name+'.gvr']) for i,(name,w,h) in enumerate(TX[len(tx):],len(tx))};used={i:np.zeros(a.shape,bool) for i,a in atlas.items()}
    for gid,(size,c) in proof['glyphs'].items():
     gid=int(gid);row=GL[gid-10];i,x,y,X,Y=rect(row);k=key(size,c);sr['glyphs'].append([gid,k,glyph_bytes(row)])
     if c==' ':assert y==Y;stats['spaces']+=1;continue
     q=atlas[i][y:Y,x:X];assert q.any() and not used[i][y:Y,x:X].any();used[i][y:Y,x:X]=True;stats['glyphs']+=1
     if k not in m['font_masks']:
      m['font_masks'][k]=dict(size_native=size,codepoint=ord(c),native_height=size*1.125,**save(Image.fromarray(q),'glyph_ia4'))
     else:assert m['font_masks'][k]['pixel_sha256']==sha(q.tobytes()) and m['font_masks'][k]['size']==[X-x,Y-y]
    for i,im in atlas.items():
     assert not im[~used[i]].any();name,w,h=TX[i];q=b[name+'.gvr'];assert pack_gvr(Image.fromarray(im))==q
     sr['pages'].append([i,name,w,h,sha(q)]);stats['pages']+=1
    rec['sheets'][nm]=sr;stats['sheets']+=1
   m[kind][path]=rec
  print(kind,dict(stats),'global masks',len(m['font_masks']),flush=True)
 assert len(m['gvr'])==94 and len(m['core'])==8 and len(m['font_masks'])==402
 (DIR/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,separators=(',',':'))+chr(10),encoding='utf8')
def ci_mask(r,b,orig_indices,P,geometry):
 if generated():return None
 v=plan()['gvr'][gkey(r)];assert {k:w for k,w in r.items() if k!='TR'}==v['row'] and sha(b)==v['source_texture_sha256'] and sha(orig_indices.tobytes())==v['source_roi_sha256']
 assert list(geometry)==v['geometry'] and P.tolist()==v['palette_rgba'] and sha(b[32:geometry[5]])==v['palette_sha256']
 if r['TR']!=v['TR']:return None
 im=read(v);assert im.getpalette()[:len(P)*3]==P[:,:3].flatten().tolist() and bytes(im.info['transparency'])==P[:,3].tobytes()
 q=np.array(im);assert q.max()<len(P) and q.shape==orig_indices.shape and P[q][:,:,3].any();return q
@lru_cache(maxsize=1024)
def story_mask(size,c):
 if generated():return None
 r=plan()['font_masks'].get(key(size,c))
 if r is None:return None
 im=read(r);assert r['size_native']==size and r['codepoint']==ord(c) and all(v%17==0 for v in im.tobytes()) and im.getbbox()
 return im
def core_plan(stem,source_items,fco):
 if generated():return None
 r=plan()['core'][stem];src=source_sheet('',(),fco,dict(source_items))
 assert all(src[k]==r[k] for k in src)
 return r
def check_core_page(r,p,im):
 a=np.array(im);mask=np.zeros(a.shape,bool)
 for rec in r['glyphs'].values():
  i,x,y,X,Y=rec['rect']
  if i==p['texture_index'] and y!=Y:mask[y:Y,x:X]=True
 assert sha(a[~mask].tobytes())==p['outside_roi_sha256']
 assert [[int(x),int(y),int(a[y,x])] for y,x in np.argwhere((a!=0)&~mask)]==p['outside_roi_nonzero']
def core_record(r,size,c,tex,gl,atlases):
 rec=r['glyphs'][key(size,c)];assert rec['gid']==len(gl)+10
 row=struct.unpack('>I4f',bytes.fromhex(rec['native_row_hex']));i=row[0]
 while len(tex)<=i:
  p=next(p for p in r['pages'] if p['texture_index']==len(tex));im=read(p);assert im.size==tuple(p['dimensions']) and all(v%17==0 for v in im.tobytes())
  check_core_page(r,p,im)
  from sonic_one import pack_gvr
  # Legacy page's ink beyond glyph row is preserved; editable inputs include only generated pages.
  if sha(im.tobytes())==p['pixel_sha256']:assert sha(pack_gvr(im))==p['native_sha256']
  tex.append((p['name'],*p['dimensions']));atlases.append([im,len(tex)-1,0,0,0])
 gl.append(row);return rec['gid']
def verify_fonts(out=OUT):
 from dogrula import glyphs,archive
 from sonic_one import pack_gvr
 m=plan();stats=collections.Counter()
 for stem,r in m['core'].items():
  path='font/'+stem+'.onz';a=archive(lz11dec((DEFAULT/path).read_bytes()));b=archive(lz11dec((out/path).read_bytes()));assert sha((DEFAULT/path).read_bytes())==r['source_archive_sha256']
  f=next(n for n in a if n.endswith('.fte'));name=f[:-4]+'.fco';assert all(r[k]==v for k,v in source_sheet(path,(),name,a).items())
  t0,g0=glyphs(a[f]);t1,g1=glyphs(b[f]);assert t0==t1[:len(t0)] and g0==g1[:len(g0)] and sha(b[f])==r['target_fte_sha256']
  for rec in r['glyphs'].values():assert glyph_bytes(g1[rec['gid']-10])==rec['native_row_hex']
  for p in r['pages']:
   i=p['texture_index'];assert list(t1[i])==[p['name'],*p['dimensions']]
   native=b[p['name']+'.gvr'];im=read(p);check_core_page(r,p,im)
   from core_glyph_repair import verify as verify_core
   verify_core(stem,i,im,native)
  stats['core_pages']+=len(r['pages']);stats['core_glyphs']+=len(r['glyphs'])
 for kind in ['story','extra']:
  for path,rec in m[kind].items():
   old=(DEFAULT/path).read_bytes();assert sha(old)==rec['source_archive_sha256']
   source=dict(inner(lz11dec(old)));target=dict(inner(lz11dec((out/path).read_bytes())))
   for nm,sr in rec['sheets'].items():
    pre=tuple(nm.split('/')[:-1]);fn=nm.split('/')[-1];a=source[pre];b=target[pre];ft=fn[:-4]+'.fte'
    assert all(sr[k]==v for k,v in source_sheet(path,pre,fn,a).items())
    t0,g0=glyphs(a[ft]);t1,g1=glyphs(b[ft]);assert t0==t1[:len(t0)] and g0==g1[:len(g0)] and sha(b[ft])==sr['target_fte_sha256']
    expected={i:np.zeros((h,w),np.uint8) for i,name,w,h,_ in sr['pages']}
    for gid,k,z in sr['glyphs']:
     row=g1[gid-10];assert glyph_bytes(row)==z;i,x,y,X,Y=rect(row)
     if y==Y:stats['spaces']+=1;continue
     mask=read(m['font_masks'][k]);assert mask.size==(X-x,Y-y) and not expected[i][y:Y,x:X].any();expected[i][y:Y,x:X]=np.array(mask);stats['glyphs']+=1
    for i,name,w,h,hash0 in sr['pages']:
     assert tuple(t1[i])==(name,w,h);native=b[name+'.gvr'];im=Image.fromarray(expected[i]);assert np.array_equal(fast_alpha(native),expected[i]) and pack_gvr(im)==native
     stats['pages']+=1
    stats['sheets']+=1
 from core_glyph_repair import plan as repair_plan
 fixed=repair_plan()['pages'];print('Core clipped glyph repair HATA 0',len(fixed),'pages',sum(len(r['glyphs']) for r in fixed.values()),'complete glyphs',sum(r['changed_pixels'] for r in fixed.values()),'native pixels')
 print('Native editable FCO IA4 HATA 0',dict(stats),'unique masks',len(m['font_masks']),flush=True)
if __name__=='__main__':
 export()
 verify_fonts()
