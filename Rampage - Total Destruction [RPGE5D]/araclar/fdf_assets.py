"""Editable cropped native FDF masks; PNG stores exact I8 / raw RGB5A3 words."""
from pathlib import Path
import argparse,hashlib,json,struct,io,re
from PIL import Image
import pipeworks as p
ASSET='varliklar/fdf_glyphs';MANIFEST='font_plan.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def raw_pixels(im,kind):return b''.join(int(v).to_bytes(1 if kind==1 else 2,'big') for v in im.getdata())
def png(im,kind):
 vals=list(im.getdata());assert all(0<=v<=(255 if kind==1 else 65535) for v in vals)
 if kind==1:q=Image.frombytes('L',im.size,bytes(vals))
 else:q=Image.frombytes('I;16',im.size,b''.join(int(v).to_bytes(2,'little') for v in vals))
 buf=io.BytesIO();q.save(buf,format='PNG',optimize=True);return buf.getvalue()
def read_png(b,kind,size):
 with Image.open(io.BytesIO(b)) as q:
  assert q.format=='PNG' and q.mode==('L' if kind==1 else 'I;16') and q.size==tuple(size)
  a=q.convert('I');assert all(0<=x<=(255 if kind==1 else 65535) for x in a.getdata());return a

def chunk(b,i):
 a,t,rr=p.bdg(b);o,s,to,ts=rr[i];return b[a+o:a+o+s],b[t+to:t+to+ts]
def key(bundle,ti,fi):return f'{bundle}#{ti}:{fi}'
def crop(im,r):
 x0,x1,y0,y1=r;return im.crop((x0,y0,x1,y1))
def fingerprint(m,x,d):return {'meta':sha(m),'atlas':sha(x),'descriptor':sha(d)}
def donor(c):return dict(zip('ÇçĞğİıÖöŞşÜü','CcGgIiOoSsUu'))[bytes([c]).decode('cp1254')]

def export(root=p.ROOT,source=p.SOURCE):
 spec={'version':1,'fonts':{}};blobs={}
 for bundle,pairs in p.FONTS.items():
  src=(source/'files'/bundle).read_bytes();dst=(root/'yama/riivolution/RPGE5D/files'/bundle).read_bytes()
  for ti,fi in pairs:
   d,x=chunk(src,ti);m,_=chunk(src,fi);D,X=chunk(dst,ti);M,_=chunk(dst,fi);assert p.patch_font(m,x,d)==(M,X,D)
   w,h=struct.unpack_from('>HH',d,8);W,H=struct.unpack_from('>HH',D,8);kind=p.u32(d,4);assert W==w and kind in (1,5)
   chars,aliases,rows=p.fdf_parse(m);nchars,naliases,nrows=p.fdf_parse(M);src_img=p.gx_decode(x,w,h,kind);out_img=p.gx_decode(X,W,H,kind);mapping={row[32]:row for row in reversed(rows)}
   name=re.search(rb'_([A-Z0-9]+)\0',m[:0x308])[1].decode('ascii');items=[]
   for row in nrows[len(rows):]:
    c=row[32];base=donor(c);dr=mapping[ord(base)];roi=p.coords(row,W,H);oldroi=p.coords(dr,w,h);image=crop(out_img,roi);old=crop(src_img,oldroi);assert image.size==old.size
    filename=f'{name}/{c:02x}.png';raw=png(image,kind);assert raw_pixels(read_png(raw,kind,image.size),kind)==raw_pixels(image,kind);blobs[filename]=raw
    items.append({'code':c,'char':bytes([c]).decode('cp1254'),'donor':base,'donor_record_hex':dr.hex(),'output_record_hex':row.hex(),'source_roi':list(oldroi),'output_roi':list(roi),'size':list(image.size),'mask':filename,'source_crop_sha256':sha(raw_pixels(old,kind)),'baseline_crop_sha256':sha(raw_pixels(image,kind))})
   spec['fonts'][key(bundle,ti,fi)]={'name':name,'kind':kind,'source':fingerprint(m,x,d),'baseline':fingerprint(M,X,D),'source_size':[w,h],'output_size':[W,H],'source_characters_hex':chars.hex(),'output_characters_hex':nchars.hex(),'source_alias_hex':aliases.hex(),'output_alias_hex':naliases.hex(),'source_records_sha256':sha(b''.join(rows)),'glyphs':items}
 assert len(spec['fonts'])==4 and sum(len(x['glyphs']) for x in spec['fonts'].values())==24
 return spec,blobs
class Plan:
 def __init__(self,spec,read):self.spec=spec;self.read=read;assert spec['version']==1 and set(spec['fonts'])=={key(b,t,f) for b,pairs in p.FONTS.items() for t,f in pairs}
 def masks(self,bundle,ti,fi,m,x,d):
  f=self.spec['fonts'][key(bundle,ti,fi)];assert fingerprint(m,x,d)==f['source'];w,h=struct.unpack_from('>HH',d,8);kind=p.u32(d,4);assert [w,h]==f['source_size'] and kind==f['kind'];chars,aliases,rows=p.fdf_parse(m);assert chars.hex()==f['source_characters_hex'] and aliases.hex()==f['source_alias_hex'] and sha(b''.join(rows))==f['source_records_sha256']
  mapping={row[32]:row for row in reversed(rows)};src=p.gx_decode(x,w,h,kind);out={}
  for g in f['glyphs']:
   c=g['code'];base=donor(c);assert c not in out and base==g['donor'] and bytes([c]).decode('cp1254')==g['char'];dr=mapping[ord(base)];roi=p.coords(dr,w,h);assert dr.hex()==g['donor_record_hex'] and list(roi)==g['source_roi'] and sha(raw_pixels(crop(src,roi),kind))==g['source_crop_sha256'];assert g['mask']==f"{f['name']}/{c:02x}.png";out[c]=read_png(self.read(g['mask']),kind,g['size'])
  return out

def load(root=p.ROOT):
 folder=root/ASSET;spec=json.loads((folder/MANIFEST).read_text(encoding='utf8'))
 def read(name):
  path=(folder/name).resolve();assert folder.resolve() in path.parents;return path.read_bytes()
 assert {x.relative_to(folder).as_posix() for x in folder.rglob('*.png')}=={g['mask'] for f in spec['fonts'].values() for g in f['glyphs']}
 return Plan(spec,read)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true');ap.add_argument('--source',type=Path,default=p.SOURCE);a=ap.parse_args();root=p.ROOT
 if a.bootstrap:
  folder=root/ASSET;assert not (folder/MANIFEST).exists(),'editable source exists; do not reset';spec,blobs=export(root,a.source);plan=Plan(spec,lambda n:blobs[n]);folder.mkdir(parents=True,exist_ok=True)
  for n,b in blobs.items():f=folder/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  (folder/MANIFEST).write_text(json.dumps(spec,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 plan=load(root)
 for bundle,pairs in p.FONTS.items():
  src=(a.source/'files'/bundle).read_bytes();dst=(root/'yama/riivolution/RPGE5D/files'/bundle).read_bytes()
  for ti,fi in pairs:
   d,x=chunk(src,ti);m,_=chunk(src,fi);D,X=chunk(dst,ti);M,_=chunk(dst,fi);new=p.patch_font(m,x,d,plan.masks(bundle,ti,fi,m,x,d));assert new==(M,X,D)
 print('FDF masks HATA 0: 4 native fonts, 24 editable exact crops')
if __name__=='__main__':main()
