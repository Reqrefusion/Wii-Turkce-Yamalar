"""Extra local English UI/doc sheets, separately indexed from simple story."""
from story_ocr import *
from sonic_fco_full import fco_full
def main():
 tags=[];featurebank=[]
 for p in sorted(DEFAULT.rglob('*.onz')):
  if p.stem not in SELECT and p.stem not in NPC:continue
  labels=NPC.get(p.stem,LABELS.get(p.stem))
  for pre,n,g,t,r,imgs in get_sheet(p):
   assert len(imgs)==len(labels)
   for img,c in zip(imgs,labels):
    if img is not None:tags.append(c);featurebank.append(features(img))
 f=np.stack(featurebank);out=[]
 for p in sorted(DEFAULT.rglob('*.onz')):
  rel=p.relative_to(DEFAULT)
  choose=rel.parts[0]=='gallery' and not p.stem.startswith('Gallery_bgm_') or p.name=='startup_save.onz' or p.name in ('sonic_always.onz','ssonic_always.onz','cmn_sv_entrance.onz','cmn_sv_evil.onz','cmn_sv_sonic.onz','cmn_sv_super.onz')
  if not choose:continue
  for pre,n,b,ft,it in walk_sheets(lz11dec(p.read_bytes())):
   if n=='loading_text.fco':continue
   if rel.parts[0] not in ('gallery',) and n not in ('pause_text.fco','CautionMessage_Caution.fco'):continue
   g=fco_full(b);tex,gl=fte(ft)
   try:imgs=glyph_images(tex,gl,it)
   except Exception as e:print('skipped',p.name,n,e);continue
   L=[]
   for im in imgs:
    if im is None:L.append(' ');continue
    ds=np.sum((f-features(im))**2,axis=1)
    L.append(tags[int(ds.argmin())])
   for gi,(gn,cells) in enumerate(g):
    if p.name=='startup_save.onz' and not gn.endswith(('_eng','_uk')):continue
    for ci,(cn,ids,st,aux,ruby) in enumerate(cells):
     if not ids:continue
     en=''.join(L[x-10] if x>=10 else '\n' if x==0 else f'[{x}]' for x in ids)
     out.append([rel.as_posix(),'/'.join(pre),n,gi,ci,gn,cn,en,','.join(map(str,ids)),json.dumps(aux),json.dumps(ruby)])
 print('extra rows',len(out),'unique',len(set(x[7] for x in out)))
 with (T/'extras_ocr.csv').open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp);w.writerow(['file','inner','fco','group_idx','cell_idx','group','cell','EN','ids','aux','ruby']);w.writerows(out)
if __name__=='__main__':main()

