"""RQ8E08 native GFXPAK strap text ROI masks only; no source artwork/whole archive copies."""
from pathlib import Path
import argparse,csv,json,hashlib,io
from PIL import Image
import strap_native as S
ROOT=S.ROOT;ASSETS=ROOT/'varliklar/gfxpak_strap';MANIFEST=ASSETS/'strap_plan.json';PARTS=ROOT/'yama/riivolution/RQ8E08/parts'
def sha(b):return hashlib.sha256(b).hexdigest()
def box(r):return tuple(map(int,r['bbox'].split(',')))
def img_bytes(d,b):
 x,y,X,Y=b;result=bytearray()
 for yy in range(y,Y):
  for xx in range(x,X):
   p=S.offset(xx,yy);a,r=d[p:p+2];g,b0=d[p+32:p+34];result+=bytes((r,g,b0,a))
 return bytes(result)
def metadata(r):return {k:r[k] for k in ('group','targets','bbox','EN','TR','font','size','line_height','color','left','top')}
def read_png(data,size):
 with Image.open(io.BytesIO(data)) as im:
  assert im.format=='PNG' and im.mode=='RGBA' and im.size==tuple(size);assert all(x==255 for x in im.tobytes()[3::4]);return im.copy()
def bootstrap():
 raw=S.SOURCE.read_bytes();assert sha(raw)==S.SHA;entries=list(S.directory(raw));plan={'version':1,'source_gfxpak_sha256':S.SHA,'regions':{},'format':'GX RGBA8 split-plane; cropped opaque text region RGBA PNG'};files={}
 with (ROOT/'ceviri/strap.csv').open(encoding='utf8') as f:rows=list(csv.DictReader(f))
 for r in rows:
  x,y,X,Y=box(r);ids=[int(i) for i in r['targets'].split(';')];prior=(PARTS/('gfxpak_'+r['group']+'.bin')).read_bytes();inputs=[];out=None
  for i in ids:
   pos,n=entries[i];d=raw[pos:pos+n];assert sha(d)==S.SCREENS[i];off,span=S.render(d,r,generated=True);assert span==prior;new=d[:off]+prior+d[off+len(prior):];roi=img_bytes(new,box(r));assert out is None or roi==out;out=roi
   inputs.append({'id':i,'member_sha256':sha(d),'member_offset':pos,'member_size':n,'sparse_offset':pos+off,'sparse_length':len(prior),'source_roi_sha256':sha(img_bytes(d,box(r)))})
  path=r['group']+'.png';im=Image.frombytes('RGBA',(X-x,Y-y),out);bio=io.BytesIO();im.save(bio,format='PNG',optimize=True);files[path]=bio.getvalue();assert read_png(files[path],(X-x,Y-y)).tobytes()==out
  plan['regions'][r['group']]={'row':metadata(r),'size':[X-x,Y-y],'inputs':inputs,'mask':path,'baseline_rgba_sha256':sha(out),'baseline_sparse_sha256':sha(prior)}
 assert len(files)==3 and sum(len(v['inputs']) for v in plan['regions'].values())==8;return plan,files

def load_mask(d,r):
 plan=json.loads(MANIFEST.read_text(encoding='utf8'));assert plan['version']==1 and plan['source_gfxpak_sha256']==S.SHA;g=plan['regions'][r['group']];assert g['row']==metadata(r) and g['mask']==r['group']+'.png';h=sha(d);matches=[x for x in g['inputs'] if x['member_sha256']==h];assert matches and all(x['source_roi_sha256']==sha(img_bytes(d,box(r))) for x in matches);x,y,X,Y=box(r);assert g['size']==[X-x,Y-y];return read_png((ASSETS/g['mask']).read_bytes(),g['size'])
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--bootstrap',action='store_true');a=ap.parse_args()
 if a.bootstrap:
  assert not MANIFEST.exists(),'editable strap assets already exist';plan,files=bootstrap();ASSETS.mkdir(parents=True,exist_ok=True)
  for n,b in files.items():(ASSETS/n).write_bytes(b)
  MANIFEST.write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 S.write_xml(S.build_strap(check=True),check=True);print('GFXPAK editable masks HATA 0: 3 logical RGBA8 ROI, 8 physical sparse intervals; 3 payloads/XML exact')
if __name__=='__main__':main()
