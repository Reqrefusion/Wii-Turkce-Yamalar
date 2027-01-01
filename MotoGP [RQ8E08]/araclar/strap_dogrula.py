"""Independent original MIX directory, sparse offsets and native texel verification."""
import csv,hashlib,struct,collections,json
from format import ROOT,S
from PIL import Image,ImageDraw,ImageFont
def hash_(b):return hashlib.sha256(b).hexdigest()
def validate_strap(xml):
 source=(S.parent/'dot_gfxpak/files/GFXPAK.MIX').read_bytes()
 assert len(source)==117700717 and hash_(source)=='e9229fc74fd82f117d37d6114b11b0ed8a6754acb2ec971bc550816180e667e3'
 assets=ROOT/'varliklar/gfxpak_strap';plan=json.loads((assets/'strap_plan.json').read_text(encoding='utf8'));assert plan['version']==1 and plan['source_gfxpak_sha256']==hash_(source) and len(plan['regions'])==3
 assert {p.name for p in assets.glob('*.png')}=={g['mask'] for g in plan['regions'].values()}
 count,cursor=struct.unpack_from('>II',source,4);assert count==1301
 entries=[]
 for i in range(count):
  name_length=int.from_bytes(source[cursor:cursor+4],'big');base=cursor+4+name_length
  off,size,raw=struct.unpack_from('>III',source,base);assert raw==size and off+size<=117636992
  entries.append((off,size));cursor=base+21
 assert cursor==len(source)
 expected={'space':([3,31],(272,223,601,274)),'connector':([15,55],(294,223,601,323)),'bottom':([3,15,31,55],(40,362,603,438))}
 hashes={3:'d09c1a7d87e34b35e858052750663faa0d530ab9aef7f33681cff81d507f051e',31:'d09c1a7d87e34b35e858052750663faa0d530ab9aef7f33681cff81d507f051e',15:'bd21779eb6220447ab720caba0470da23d507ea6420172cdc4175960f6450a3c',55:'bd21779eb6220447ab720caba0470da23d507ea6420172cdc4175960f6450a3c'}
 for i,h in hashes.items():
  off,size=entries[i];assert size==1228908 and hash_(source[off:off+size])==h
 rows=list(csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8')));assert len(rows)==3 and {r['group'] for r in rows}==set(expected)
 specs={}
 for r in rows:
  ids,box=expected[r['group']];assert ids==[int(x) for x in r['targets'].split(';')] and box==tuple(map(int,r['bbox'].split(',')))
  x0,y0,x1,y1=box;start=y0//4*4;end=(y1+3)//4*4
  assert r['EN']!=r['TR'] and len(r['EN'].splitlines())==len(r['TR'].splitlines())
  for i in ids:
   off,size=entries[i];target=off+108+start*2560
   specs[target]=(r,box,start,end,i)
 patch=ROOT/'yama/riivolution';nodes=xml.findall('.//file[@disc="/GFXPAK.MIX"]');assert len(nodes)==len(specs)==8
 changed=0;physical=0;seen=set();intervals=[]
 for node in nodes:
  target=int(node.get('offset'),0);assert target in specs and target not in seen;seen.add(target);r,box,start,end,i=specs[target]
  assert node.get('resize')=='false' and node.get('external')=='RQ8E08/parts/gfxpak_'+r['group']+'.bin'
  length=int(node.get('length'),0);assert length==(end-start)*2560
  new=(patch/node.get('external')).read_bytes();assert len(new)==length
  old=source[target:target+length];x0,y0,x1,y1=box;count=0
  image=Image.new('RGBA',(x1-x0,y1-y0));old_image=Image.new('RGBA',image.size)
  for ty in range(start,end,4):
   for tx in range(0,640,4):
    block=((ty-start)//4*160+tx//4)*64
    for k in range(16):
     x=tx+k%4;y=ty+k//4;p=block+k*2
     a=old[p:p+2]+old[p+32:p+34];b=new[p:p+2]+new[p+32:p+34]
     if x0<=x<x1 and y0<=y<y1:
      assert len(a)==len(b)==4 and a[0]==b[0]==255
      image.putpixel((x-x0,y-y0),(b[1],b[2],b[3],b[0]));old_image.putpixel((x-x0,y-y0),(a[1],a[2],a[3],a[0]))
      count+=a!=b
     else:assert a==b,(i,x,y)
  g=plan['regions'][r['group']];p=next(x for x in g['inputs'] if x['id']==i);member_off,member_size=entries[i]
  assert g['row']=={k:r[k] for k in ('group','targets','bbox','EN','TR','font','size','line_height','color','left','top')} and g['mask']==r['group']+'.png' and g['size']==list(image.size)
  assert p['member_offset']==member_off and p['member_size']==member_size and p['member_sha256']==hashes[i] and p['sparse_offset']==target and p['sparse_length']==length and p['source_roi_sha256']==hash_(old_image.tobytes())
  with Image.open(assets/g['mask']) as mask:
   assert mask.format=='PNG' and mask.mode=='RGBA' and mask.size==image.size and mask.tobytes()==image.tobytes() and count>0
  changed+=count;physical+=length;intervals.append((target,target+length))
 assert seen==set(specs)
 intervals.sort();assert all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:]))
 print('STRAP HATA 0:',len(hashes),'native RGBA8 screens;',len(rows),'logical regions;',len(nodes),'physical regions;',changed,'changed pixels;',physical,'sparse physical bytes; non-target pixels, archive index, all other members exact')
