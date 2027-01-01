"""RJ2E52 native atlas repair: true dotted I from same-face native I and i."""
from pathlib import Path
from functools import lru_cache
import json,hashlib,numpy as np
from PIL import Image
import native_font_inputs as N
ROOT=Path(__file__).resolve().parents[1];DIR=ROOT/'varliklar/font_dot_repair'
def bands(a):
 ys=np.where((a>20).any(axis=1))[0];runs=[]
 for y in ys:
  y=int(y)
  if not runs or y!=runs[-1][-1]+1:runs.append([y])
  else:runs[-1].append(y)
 return [(r[0],r[-1]+1) for r in runs]
def bbox(a):
 y,x=np.where(a>20);return int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1
def first_nonzero(a):return int(np.where(a.any(axis=1))[0][0])
def source_ref(font,ftis,c):
 from font_patch import glyph_map
 gid=font.codes.index(ord(c));return N.glyph(font,gid),N.cell(ftis,*glyph_map(ftis)[gid])
def compose(I,i,base,target,dot):
 x,y,X,Y=target['rect'];ox,oy=target['origin'];bx,by,BX,BY=base['rect'];bo,bp=base['origin']
 dx,dy=ox-x-(bo-bx),oy-y-(bp-by);assert dx>=0 and dy>=0 and dx+I.shape[1]<=X-x and dy+I.shape[0]<=Y-y
 a=np.zeros((Y-y,X-x),np.uint8);a[dy:dy+I.shape[0],dx:dx+I.shape[1]]=I
 before=a.copy();Ibb=bbox(before);ib=bands(i);assert len(ib)==2
 # Exact native dot including one low-alpha fringe row, stopping before the next stem.
 dot_top=first_nonzero(i);dot_end=ib[0][1]+1;assert dot_end<ib[1][0]
 dot_rows=i[dot_top:dot_end];xx=np.where(dot_rows.any(axis=0))[0];left,right=int(xx.min()),int(xx.max())+1
 mark=dot_rows[:,left:right];mb=bbox(mark)
 # Horizontally align the max-alpha ink's center with the native I stem center.
 mark_x=(Ibb[0]+Ibb[2]-mb[0]-mb[2])//2
 mark_y=first_nonzero(before)-1-mark.shape[0]
 assert mark_x>=0 and mark_y>=0 and mark_x+mark.shape[1]<=a.shape[1] and mark_y+mark.shape[0]<first_nonzero(before)
 a[mark_y:mark_y+mark.shape[0], mark_x:mark_x+mark.shape[1]]=mark
 assert len(bands(a))==2 and bands(a)[1]==bands(before)[0]
 assert np.array_equal(a[first_nonzero(before):],before[first_nonzero(before):])
 assert not a[first_nonzero(before)-1].any()
 return a,dict(base_shift=[dx,dy],source_dot_roi=[left,dot_top,right,dot_end],target_dot_roi=[mark_x,mark_y,mark_x+mark.shape[1],mark_y+mark.shape[0]],source_dot_alpha_sha=N.sha(mark.tobytes()),native_base_bands=bands(before),repaired_bands=bands(a),scale=1)
def export(source,donor,fonts,fst_path):
 DIR.mkdir(parents=True,exist_ok=True);m=dict(title='RJ2E52',source_fst_sha256=N.sha(fst_path.read_bytes()),fonts={})
 for name in fonts:
  F,T=N.read_fonts(source/name);legacy=N.plan()['subset'][name]['glyphs']['196'];old=Image.open(N.DIR/legacy['png']);old=np.array(old)
  assert len(bands(old))==1
  refs={};data={}
  for c in 'Ii':
   glyph,cell=source_ref(F,T,c);p=donor/cell['page'];a=N.crop(p,cell);png=f'{Path(name).stem}_source_{ord(c):02x}.png'
   Image.fromarray(a).save(DIR/png);refs[c]=dict(glyph=glyph,cell=cell,page_sha256=N.sha(p.read_bytes()),alpha_sha256=N.sha(a.tobytes()),png=png,native_fst_path='/files/scaleform/'+cell['page'])
   data[c]=a
  a,proof=compose(data['I'],data['i'],refs['I']['cell'],legacy['target_cell'],refs['i']['cell'])
  png=f'{Path(name).stem}_C4_repaired.png';Image.fromarray(a).save(DIR/png)
  m['fonts'][name]=dict(source_gfx_sha256=N.sha((source/name).read_bytes()),legacy_alpha_sha256=N.sha(old.tobytes()),target_cell=legacy['target_cell'],source=refs,geometry=proof,repaired_alpha_sha256=N.sha(a.tobytes()),png=png)
 (DIR/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+chr(10),encoding='utf8')
 print('Three source-proven dotted I atlas repair masks emitted')
@lru_cache(maxsize=1)
def plan():return json.loads((DIR/'manifest.json').read_text(encoding='utf8'))
def load_mask(path):
 with Image.open(path) as im:
  assert im.mode=='L';return np.array(im)
def repaired(name,legacy,source_gfx=None,donor=None):
 r=plan()['fonts'][name];assert N.sha(legacy.tobytes())==r['legacy_alpha_sha256'] and len(bands(legacy))==1
 if source_gfx is not None:
  assert N.sha(Path(source_gfx).read_bytes())==r['source_gfx_sha256'];f,t=N.read_fonts(source_gfx)
  for c,ref in r['source'].items():
   glyph,cell=source_ref(f,t,c);assert glyph==ref['glyph'] and cell==ref['cell']
 refs=r['source'];a={c:load_mask(DIR/v['png']) for c,v in refs.items()}
 for c,v in refs.items():
  assert N.sha(a[c].tobytes())==v['alpha_sha256']
  if donor is not None:
   p=Path(donor)/v['cell']['page'];assert N.sha(p.read_bytes())==v['page_sha256'] and np.array_equal(a[c],N.crop(p,v['cell']))
 expected,proof=compose(a['I'],a['i'],refs['I']['cell'],r['target_cell'],refs['i']['cell'])
 assert N.norm(proof)==N.norm(r['geometry']) and N.sha(expected.tobytes())==r['repaired_alpha_sha256']
 edited=load_mask(DIR/r['png']);assert np.array_equal(edited,expected)
 return edited
def verify(source,out,donor=None):
 from font_patch import glyph_map
 for name,r in plan()['fonts'].items():
  old=N.plan()['subset'][name]['glyphs']['196'];legacy=load_mask(N.DIR/old['png']);expected=repaired(name,legacy,source/name,donor)
  f,t=N.read_fonts(out/name);m=glyph_map(t);bc=f.codes.index(196);u=f.codes.index(0x130);assert m[bc]==m[u]
  target=N.cell(t,*m[bc]);assert target==r['target_cell'] and np.array_equal(N.crop(out/target['page'],target),expected)
  assert len(bands(expected))==2
  assert N.sha((out/target['page']).read_bytes())==r['repaired_page_sha256'] if 'repaired_page_sha256' in r else True
  assert int(np.count_nonzero(legacy!=expected))==r['changed_alpha_pixels'] if 'changed_alpha_pixels' in r else True
 print('Verified three native C4/U+0130 atlas cells: source I stem preserved + separate native i dot, no vector mapping change')
def runtime_counts(Y):
 import csv
 with Y.CSV.open(encoding='utf-8-sig',newline='') as fh:
  rows={r['KEY']:r['TR'] for r in csv.DictReader(fh)}
 assert Y.tr_bayt('İ')==b'\xc4'
 count=physical=total=0
 for name in Y.FF_DOSYALAR:
  _,original,_=Y.ff_coz((Y.KAYNAK/'english'/name).read_bytes())
  _,raw,_=Y.ff_coz((Y.FILES/'english'/name).read_bytes())
  # Search only English. The candidate heuristic rejects dense non-ASCII Turkish.
  records=Y._adaylar(original)
  assert len(records)==Y._localize_sayisi(original)
  end=-1
  for start,inline,old,key,_ in records:
   if start!=end:pos=start
   end=start+8+(len(old)+1 if inline else 0)+len(key)+1
   pos+=8
   if inline:
    stop=raw.index(b'\0',pos)
    value=raw[pos:stop];pos=stop+1
    tr=rows[key.decode('latin1')]
    assert value.rstrip(b' ')==Y.tr_bayt(tr).rstrip(b' ')
    n=tr.count('İ');assert value.count(b'\xc4')==n
    count+=n;physical+=bool(n);total+=1
   assert raw[pos:pos+len(key)+1]==key+b'\0'
   pos+=len(key)+1
 assert total==6149
 return dict(canonical_rows=sum('İ' in v for v in rows.values()),
             canonical_occurrences=sum(v.count('İ') for v in rows.values()),
             physical_records=physical,physical_occurrences=count)

def verify_runtime(Y):
 actual=runtime_counts(Y)
 proof=plan()['runtime_byte_proof']
 for k,v in actual.items():assert proof[k]==v,(k,proof[k],v)
 print('Runtime byte route:',actual)
if __name__=='__main__':
 import yama_uret as Y
 base=Path.home()/'AppData/Local/Temp/opencode/wii/RJ2E52/font-dot-source/DATA'
 assert (DIR/'manifest.json').is_file(), 'Repair plan missing; call export explicitly to reconstruct own proof'
 for name,r in plan()['fonts'].items():
  old=N.plan()['subset'][name]['glyphs']['196'];a=repaired(name,load_mask(N.DIR/old['png']),Y.KAYNAK/'scaleform'/name,base/'files/scaleform')
  print(name, r['geometry'])
  for row in a:print(''.join('#' if v>160 else '+' if v>60 else '.' if v else ' ' for v in row))
