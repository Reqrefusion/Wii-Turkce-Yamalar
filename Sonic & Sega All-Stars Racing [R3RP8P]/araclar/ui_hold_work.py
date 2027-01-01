"""Editable target-only native HUD text mask; source and locale proof."""
from pathlib import Path
import hashlib,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/ui_hold'
PLAN=DIR/'plan.json'
OUT=ROOT/'yama/riivolution/R3RP8P/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan():return json.loads(PLAN.read_text(encoding='utf8'))
def mask(k,info,raw,r):
 a=plan();rec=a['textures'][str(k)];assert rec['source_sha256']==sha(raw) and rec['native_info'][:6]==list(info[:6]) and rec['native_info'][7:]==list(info[7:]) and rec['text']==r['TR']
 assert rec['FR_sha']==r['FR_sha'] and rec['IT_sha']==r['IT_sha']
 m=a['masks'][rec['mask']]
 with Image.open(DIR/m['file']) as im:
  assert im.mode=='RGBA' and list(im.size)==m['size'];im=im.copy()
 x,y,X,Y=rec['alpha_roi'];assert im.size==(X-x,Y-y)
 assert not im.getchannel('A').crop((0,0,im.width,64-y)).getbbox()
 assert not im.crop((0,0,im.width,64-y)).getbbox()
 canvas=Image.new('RGBA',(info[4],info[5]),(0,0,0,0));canvas.paste(im,(x,y));return canvas
def export():
 import ui_hold as U,ui_hold_dogrula as D,font as F
 from format import SOURCE,unpack,chunks
 DIR.mkdir(parents=True,exist_ok=True);a={'masks':{},'textures':{}}
 rows=U.rows()
 for path in sorted(U.FILES):
  old=(SOURCE/path).read_bytes();new=(OUT/'Resource/SumoToolResources'/path).read_bytes();ob,nb=unpack(old),unpack(new);assert len(ob)==len(nb)
  got=set()
  for j,(bo,bn) in enumerate(zip(ob,nb)):
   src=next((d for m,o,d in chunks(bo) if m==b'PTEX'),None);dst=next((d for m,o,d in chunks(bn) if m==b'PTEX'),None)
   if src is None:continue
   mp,nm=F.parse_tex(src),F.parse_tex(dst)
   for k in set(rows)&set(mp):
    r=rows[k];info,raw=mp[k];_,actual=nm[k];im=U.make_label(r,info[4],info[5]);roi=im.crop((16,61,84,80));h=sha(roi.tobytes())
    if h not in a['masks']:
     name=f'mask_{len(a["masks"]):02d}.png';roi.save(DIR/name);a['masks'][h]={'file':name,'size':list(roi.size),'rgba_sha256':h}
    assert U.patch_raw(k,info,raw,r,generated=True)==actual
    counts=D.check(k,info,raw,actual,r);rec={'mask':h,'source_sha256':sha(raw),'FR_sha':r['FR_sha'],'IT_sha':r['IT_sha'],'text':r['TR'],'native_info':list(info),'color_roi':[16,64,84,80],'alpha_roi':[16,61,84,80],'source_color_sha256':sha(raw[:info[9]]),'source_alpha_sha256':sha(raw[info[9]:]),'output_sha256':sha(actual),'changed_blocks':counts[0],'changed_alpha_pixels':counts[1],'references':[{'path':path,'source_stz_sha256':sha(old),'block':j}]}
    idx=str(k)
    if idx in a['textures']:
     prev=a['textures'][idx]
     # PTEX byte offsets can differ in other physical archive copies; native geometry is otherwise identical.
     assert all(prev[key]==v for key,v in rec.items() if key not in ('references','native_info'))
     assert prev['native_info'][:6]==rec['native_info'][:6] and prev['native_info'][7:]==rec['native_info'][7:]
     rec['references'][0]['native_info']=list(info);prev['references']+=rec['references']
    else:
     rec['references'][0]['native_info']=list(info);a['textures'][idx]=rec
    got.add(k)
  assert got==set(rows)
 PLAN.write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(len(a['masks']),'mask(s)',len(a['textures']),'textures',sum(len(x['references']) for x in a['textures'].values()),'physical')
def check():
 import ui_hold as U,ui_hold_dogrula as D,font as F,yama_uret as Y
 from format import SOURCE,unpack,chunks
 a=plan();assert len(a['masks'])==1 and len(a['textures'])==2 and sum(len(r['references']) for r in a['textures'].values())==8
 manifest=json.loads((ROOT/'yama/manifest.json').read_text(encoding='utf8'));files={r['path']:r for r in manifest['files']+manifest['system']}
 # Regenerate the exact four affected STZs with the normal producer in memory.
 lookup,_=Y.load();needed=''.join(set(''.join(lookup.values())))+F.TURKISH;lib=F.Library(sorted(SOURCE.rglob('*.stz')))
 changed=alpha=0;count=0
 for path in sorted(U.FILES):
  p=SOURCE/path;old=p.read_bytes();q=OUT/'Resource/SumoToolResources'/path;new=q.read_bytes()
  rec=files['Resource/SumoToolResources/'+path];assert sha(old)==rec['source'] and sha(new)==rec['output']
  result,*_=Y.patchfile(p,old,lookup,lib,needed);assert result==new,path
  for j,(bo,bn) in enumerate(zip(unpack(old),unpack(new))):
   src=next((d for m,o,d in chunks(bo) if m==b'PTEX'),None);dst=next((d for m,o,d in chunks(bn) if m==b'PTEX'),None)
   if src is None:continue
   mp,nm=F.parse_tex(src),F.parse_tex(dst)
   for k in set(U.rows())&set(mp):
    r=U.rows()[k];info,raw=mp[k];_,actual=nm[k];rec=a['textures'][str(k)];ref=next(x for x in rec['references'] if x['path']==path and x['block']==j)
    assert ref['source_stz_sha256']==sha(old) and ref['native_info']==list(info) and rec['source_color_sha256']==sha(raw[:info[9]]) and rec['source_alpha_sha256']==sha(raw[info[9]:])
    n,m=D.check(k,info,raw,actual,r);assert (n,m)==(rec['changed_blocks'],rec['changed_alpha_pixels']);changed+=n;alpha+=m;count+=1
 assert count==8
 # All existing files retain the established manifest SHA, without rewriting any.
 expected={p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()};assert expected==set(files)
 for path,r in files.items():
  q=OUT/path;assert q.stat().st_size==r['size'] and sha(q.read_bytes())==r['output']
 print('HOLD MASK HATA 0',count,'physical labels',changed,'CMPR blocks',alpha,'I4 pixels; four normal STZ outputs exact;',len(files),'all manifest hashes',sum(r['size'] for r in files.values()))
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--check']:check()
 elif sys.argv[1:]==['--export']:export()
 else:raise SystemExit('Use --check or explicit --export (overwrites saved mask).')
