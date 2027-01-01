"""HOME actual native I4/I8 text masks and shared RFNT glyph crops."""
from pathlib import Path
import argparse,json,hashlib,struct,io
from PIL import Image
import home as H
ASSETS=H.ROOT/'varliklar/home_native';MANIFEST=ASSETS/'home_plan.json';OUT=H.ROOT/'yama/riivolution/RQ8E08/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 f=io.BytesIO();im.save(f,format='PNG',optimize=True);return f.getvalue()
def read_png(data,size,fmt):
 with Image.open(io.BytesIO(data)) as im:
  assert im.format=='PNG' and im.mode=='L' and im.size==tuple(size);q=im.tobytes();assert any(q) and (fmt!=0 or all(v%17==0 for v in q));return q

def identity(r):return r['path']+'|'+r['member']
def native_label(tpl,mask):
 h,w,fmt,off=struct.unpack_from('>HHII',tpl,20);assert fmt in (0,1);out=bytearray(tpl);pos=off;assert len(mask)==w*h
 if fmt==0:
  for y in range(0,h,8):
   for x in range(0,w,8):
    for yy in range(8):
     for xx in range(0,8,2):out[pos]=(mask[(y+yy)*w+x+xx]//17<<4)|mask[(y+yy)*w+x+xx+1]//17;pos+=1
 else:
  for y in range(0,h,4):
   for x in range(0,w,8):
    for yy in range(4):
     for xx in range(8):
      if x+xx<w and y+yy<h:out[pos]=mask[(y+yy)*w+x+xx]
      pos+=1
 assert pos==len(out);return bytes(out)

def bootstrap():
 from home_dogrula import archive
 plan={'version':1,'labels':{},'images':{},'font':None};files={}
 for path,digest in H.inventory().items():
  if not path.endswith('.arc'):continue
  a=(H.SOURCE/path).read_bytes();b=(OUT/path).read_bytes();assert sha(a)==digest and H.arc_update(path,a,generated=True)==b
  src,dst=archive(a),archive(b)
  for r in [r for r in H.labels() if r['path']==path]:
   k=next(k for k in src if k.rsplit('/',1)[-1]==r['member']);raw,new=src[k],dst[k];h,w,fmt,off=struct.unpack_from('>HHII',raw,20);im=(H.decode if fmt==0 else H.decode8)(new);old=(H.decode if fmt==0 else H.decode8)(raw);assert native_label(raw,im.tobytes())==new
   # Deduplicate only identical source, TR and actual native texture.
   mid=sha(raw+new+r['TR'].encode('utf8'));filename='labels/'+mid[:24]+'.png';entry={'source_sha256':sha(raw),'baseline_output_sha256':sha(new),'format':fmt,'size':[w,h],'source_mask_sha256':sha(old.tobytes()),'baseline_mask_sha256':sha(im.tobytes()),'mask':filename,'EN':r['EN'],'TR':r['TR']}
   if mid in plan['images']:assert plan['images'][mid]==entry
   else:plan['images'][mid]=entry;files[filename]=png(im);assert read_png(files[filename],[w,h],fmt)==im.tobytes()
   plan['labels'][identity(r)]={'source_archive_sha256':sha(a),'member':k,'image':mid}
  if path.endswith('homeBtn_ENG.arc'):
   k=next(k for k,v in src.items() if v[:4]==b'RFNT');v,o=src[k],dst[k];old,_=H.cmap_correct(v);new,_=H.cmap_correct(o);fa,fb=H.gfx.Font(v),H.gfx.Font(o);fa.cmap=old;fb.cmap=new;glyphs=[]
   for c in sorted(set(new)-set(old)):
    ch=chr(c);gid=new[c];donor={'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch];dg=fa.gid(donor);mat=fb.matris(gid);assert len(mat)==fa.ch and len(mat[0])==fa.cw and fb.metrik(gid)==fa.metrik(dg);name=f'font/{c:04x}.png';raw=bytes(v*17 for row in mat for v in row);files[name]=png(Image.frombytes('L',(fa.cw,fa.ch),raw));glyphs.append({'char':ch,'gid':gid,'donor':donor,'donor_gid':dg,'metric':list(fb.metrik(gid)),'baseline_mask_sha256':sha(raw),'source_donor_sha256':sha(bytes(x for row in fa.matris(dg) for x in row)),'mask':name})
   font={'source_sha256':sha(v),'baseline_output_sha256':sha(o),'size':[fa.cw,fa.ch],'source_sheets':fa.sheets,'source_fmt':fa.fmt,'glyphs':glyphs}
   if plan['font'] is None:plan['font']=font
   else:assert plan['font']==font
 assert len(plan['labels'])==32 and len(plan['font']['glyphs'])==4;return plan,files

def build_label(raw,r):
 plan=json.loads(MANIFEST.read_text(encoding='utf8'));link=plan['labels'][identity(r)];f=plan['images'][link['image']];assert f['source_sha256']==sha(raw) and f['EN']==r['EN'] and f['TR']==r['TR'];h,w,fmt,off=struct.unpack_from('>HHII',raw,20);assert f['size']==[w,h] and f['format']==fmt and sha((H.decode if fmt==0 else H.decode8)(raw).tobytes())==f['source_mask_sha256'];return native_label(raw,read_png((ASSETS/f['mask']).read_bytes(),[w,h],fmt))
def rfnt_masks(raw,additions):
 plan=json.loads(MANIFEST.read_text(encoding='utf8'))['font'];assert plan['source_sha256']==sha(raw);old,_=H.cmap_correct(raw);f=H.gfx.Font(raw);f.cmap=old;assert plan['size']==[f.cw,f.ch] and plan['source_sheets']==f.sheets and plan['source_fmt']==f.fmt and [g['char'] for g in plan['glyphs']]==list(additions);out={}
 for g in plan['glyphs']:
  ch=g['char'];gid=f.gid(g['donor']);assert gid==g['donor_gid'] and list(f.metrik(gid))==g['metric'] and sha(bytes(x for row in f.matris(gid) for x in row))==g['source_donor_sha256'];a=read_png((ASSETS/g['mask']).read_bytes(),plan['size'],0);out[ch]=[[v//17 for v in a[y*f.cw:(y+1)*f.cw]] for y in range(f.ch)]
 return out

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true');a=ap.parse_args()
 if a.bootstrap:
  assert not MANIFEST.exists(),'editable HOME assets exist';plan,files=bootstrap();ASSETS.mkdir(parents=True,exist_ok=True)
  for n,b in files.items():p=ASSETS/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  MANIFEST.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 H.build_home(check=True);plan=json.loads(MANIFEST.read_text(encoding='utf8'));print('HOME editable masks HATA 0:',len(plan['labels']),'physical native labels;',len(plan['images']),'unique I4/I8 masks; 4 RFNT glyph crops x2; 8 prior outputs exact')
if __name__=='__main__':main()
