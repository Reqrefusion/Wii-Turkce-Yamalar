"""Editable source-bound painted name and safety CMPR regions, no original art."""
import csv,hashlib,json,struct,sys,zlib,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
import numpy as np
import painted_menu as pm
import yama_uret as YAMA
G=Path(__file__).resolve().parents[1];A=G/'varliklar/painted_regions';M=A/'manifest.json';OUT=G/'yama/riivolution'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():return json.loads(M.read_text(encoding='utf8'))
def identity(r):return ':'.join(r[k] for k in ('chunk','texture','x','y','X','Y'))
def load(record):
 im=Image.open(A/record['png']);im.load();assert im.mode=='RGBA' and list(im.size)==record['size'];return np.asarray(im)
def render(row,source_roi):
 r=manifest()['regions'][identity(row)];assert r['row']==row and sha(source_roi.tobytes())==r['source_roi_sha'];im=load(r);assert tuple(im.shape)==tuple(source_roi.shape);return im

def pairs(wanted):
 ranges=[]
 for x in ET.parse(OUT/'RQNPWR.xml').findall('.//patch/file'):
  a=int(x.get('offset'),0);ranges.append((a,a+int(x.get('length'),0),OUT/x.get('external')))
 ranges.sort();nh=ranges[0][2].read_bytes()
 with YAMA.SOURCE.open('rb') as fp:
  oh,es=YAMA.header(fp)
  for i in sorted(wanted):
   k,o,l=es[i];assert nh[8+12*i:20+12*i]!=oh[8+12*i:20+12*i];raw,b,comp=YAMA.unpack(fp,k,o,l);nk,no,nl=struct.unpack_from('>III',nh,8+i*12);assert nk==k;a,_,p=next(x for x in ranges[1:] if x[0]<=no and no+nl<=x[1]);
   with p.open('rb') as f:f.seek(no-a);nr=f.read(nl)
   c=zlib.decompress(nr[8:]) if comp else nr;assert len(b)==len(c);yield i,(k,o,l),(nk,no,nl),raw,b,c,nr,comp

def run(export=False):
 import painted_dogrula as pd
 rs=list(csv.DictReader((G/'ceviri/painted_labels.csv').open(encoding='utf8')));wanted={int(r['chunk']) for r in rs};assert len(rs)==20 and len(wanted)==5
 m={'regions':{},'chunks':{},'textures':{}};unique={};physical=0;changed=0
 if export:
  assert not M.exists(),'Existing manifest: do not overwrite working assets'
  A.mkdir(parents=True,exist_ok=True)
 for i,srcid,dstid,raw,b,c,nr,comp in pairs(wanted):
  local=[r for r in rs if int(r['chunk'])==i];targets={t[0]:t for t in pm.find_texture(b,i)};targets_new={t[0]:t for t in pm.find_texture(c,i)};assert targets==targets_new;m['chunks'][str(i)]={'source_id':list(srcid),'target_id':list(dstid),'source_native_sha':sha(b),'target_native_sha':sha(c),'source_packed_sha':sha(raw),'target_packed_sha':sha(nr),'compressed':comp}
  for j in sorted({int(r['texture']) for r in local}):
   _,tex,fmt,w,h,start,size=targets[j];assert fmt==14;rows=[r for r in local if int(r['texture'])==j];levels=3 if rows[0]['style']=='name' else 1;oldtop=pm.decode_texture(b[start:start+w*h//2],w,h);newtop=pm.decode_texture(c[start:start+w*h//2],w,h);mips=[];pos=start
   for r in rows:
    x,y,X,Y=pm.region_level(r,0);oldroi=oldtop[y:Y,x:X];newroi=newtop[y:Y,x:X];assert sha(oldroi.tobytes())==r['source_sha256'];physical+=1
    if export:
     img=pm.render_name(oldroi,r['TR']) if r['style']=='name' else pm.render_strap(oldroi,r['TR'],r['style']);key=(r['style'],r['TR'],sha(oldroi.tobytes()),sha(newroi.tobytes()),sha(img.tobytes()),img.shape)
     if key not in unique:
      im=Image.fromarray(img);name='text_'+str(len(unique))+'.png';dest=A/name
      if dest.exists():assert Image.open(dest).tobytes()==im.tobytes()
      else:im.save(dest)
      unique[key]={'png':name,'size':list(im.size),'pixel_sha':sha(img.tobytes())}
     m['regions'][identity(r)]=dict(unique[key],row=r,source_roi_sha=sha(oldroi.tobytes()),target_roi_sha=sha(newroi.tobytes()),mip_rois=[list(pm.region_level(r,lv)) for lv in range(levels)])
   for lv in range(levels):
    W,H=w>>lv,h>>lv;length=W*H//2;source=b[pos:pos+length];target=c[pos:pos+length];blocks=sum(source[q:q+8]!=target[q:q+8] for q in range(0,length,8));changed+=blocks;mips.append(dict(lv=lv,source_sha=sha(source),target_sha=sha(target),dimensions=[W,H],offset=pos,changed_blocks=blocks));pos+=length
   assert b[pos:start+size]==c[pos:start+size];m['textures'][str(i)+':'+str(j)]={'name':tex.decode('ascii'),'format':fmt,'size':[w,h],'offset':start,'native_size':size,'source_sha':sha(b[start:start+size]),'target_sha':sha(c[start:start+size]),'mips':mips,'unchanged_small_mips_sha':sha(b[pos:start+size])}
  assert pm.apply_graphics(G,i,b,use_assets=not export)==c and YAMA.pack_chunk(c,comp)==nr;pd.verify_graphics(G,i,b,c)
 if export:M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 else:assert m['chunks']==manifest()['chunks'] and m['textures']==manifest()['textures']
 assert physical==20 and changed==21582
 print('PAINTED INPUT HATA 0:',physical,'physical regions,',len(wanted),'native chunks,',changed,'changed CMPR blocks, exact compressed payloads; small mips untouched')
if __name__=='__main__':run('--export' in sys.argv)
