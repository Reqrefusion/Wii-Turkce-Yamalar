"""Independent on-disk patch verification: native decoded data, not producer-generated expected bytes."""
import xml.etree.ElementTree as ET
from native import *
from home_dogrula import verify_home
from collections import Counter
OUT=ROOT/'yama/riivolution';FILES=OUT/'R2TP41/files'
def assert_old_members(old,new,changed):
 a,b=u8(old),u8(new);assert list(a)==list(b)
 diff={k for k in a if member(old,k)!=member(new,k)}
 assert diff==set(changed),diff
 return len(a)-len(diff)
def verify_font(a,b,drop):
 f,g=Font(a),Font(b)
 removed=set(map(ord,drop));expected=set(f.cmap)-removed
 assert {k:v for k,v in g.cmap.items() if k in expected}=={k:v for k,v in f.cmap.items() if k in expected}
 assert set(g.cmap)==expected|set(map(ord,TR_LETTERS))
 old_ids=set(f.cmap.values())-{f.cmap[c] for c in removed}
 for i in old_ids:
  assert g.metrik(i)==f.metrik(i) and glyph_planes(g,i)==glyph_planes(f,i),i
 for ch in TR_LETTERS:
  gid=g.gid(ch);planes=glyph_planes(g,gid)
  assert any(v for p in planes for row in p for v in row),ch
  assert g.metrik(gid)==f.metrik(f.gid(TAM_KAYNAK[ch]))
  assert planes!=glyph_planes(f,f.gid(TAM_KAYNAK[ch])),ch
 assert all(ord(c) in g.cmap for c in ALL_TR)
 return len(f.cmap),len(g.cmap),len(old_ids),g.sheets
def fst_paths(d):
 n=struct.unpack_from('>I',d,8)[0];st=[(n,'')];out=[]
 for i in range(1,n):
  while i>=st[-1][0]:st.pop()
  a,o,l=struct.unpack_from('>3I',d,12*i)
  q=12*n+(a&0xffffff);name=d[q:d.index(0,q)].decode('ascii')
  name=st[-1][1]+'/'+name
  if a>>24:st.append((l,name))
  else:out.append(name)
 return out
def verify():
 original=(SOURCE/'files/COMMON.PAC').read_bytes();patched=(FILES/'COMMON.PAC').read_bytes()
 _,p=tree(original,4,9);_,p=tree(original,p,5)
 assert original[4:p]==patched[4:p]
 a,b=decode(original),decode(patched)
 other=assert_old_members(a,b,[CSV_MEMBER,NAME_MEMBER])
 x,y=parse_table(member(a,CSV_MEMBER)),parse_table(member(b,CSV_MEMBER))
 assert x[0]==y[0]
 rows=[]
 for f in sorted((ROOT/'ceviri').glob('metin.csv')):
  rows.extend(csv.DictReader(f.open(encoding='utf-8-sig',newline='')))
 assert len(rows)==1202
 changed=0;empty=0
 for i,(old,new,r) in enumerate(zip(x[1:],y[1:],rows)):
  assert int(r['id'])==i
  assert all(r[k]==v for k,v in zip(x[0],old))
  assert old[:4]+old[5:]==new[:4]+new[5:],i
  assert new[4]==r['TR'] and CTRL.findall(old[4])==CTRL.findall(new[4]),i
  assert bool(old[4].strip())==bool(new[4].strip()),i
  assert not any(c in v for c in DONORS for v in old[1:])
  changed+=old[4]!=new[4];empty+=not old[4].strip()
 name_a,name_b=member(a,NAME_MEMBER),member(b,NAME_MEMBER)
 n=next(iter(u8(name_a)));assert_old_members(name_a,name_b,[n])
 n_result=verify_font(member(name_a,n),member(name_b,n),'')
 orig_dol=(SOURCE/'sys/main.dol').read_bytes();out_dol=(FILES/'main.dol').read_bytes()
 off,old_font=dol_font(orig_dol);_,new_font=dol_font(out_dol)
 assert len(orig_dol)==len(out_dol) and orig_dol[:off]==out_dol[:off] and orig_dol[off+len(old_font):]==out_dol[off+len(old_font):]
 d_result=verify_font(old_font,new_font,DONORS)
 from varlik_plan import verify_font_input
 verify_font_input('dol',old_font,new_font)
 verify_font_input('name',member(name_a,n),member(name_b,n))
 g=Font(new_font);assert set(''.join(x['TR'] for x in rows))-set(map(chr,g.cmap))<=set('\n\r\t')
 # The DOL path is Riivolution's reserved special file, not a regular FST path.
 fst=fst_paths((SOURCE/'sys/fst.bin').read_bytes());assert '/COMMON.PAC' in fst
 t=ET.parse(OUT/'R2TP41.xml').getroot();assert t.find('id').attrib=={'game':'R2TP','developer':'41'}
 m={x.get('disc'):x.get('external') for x in t.findall('./patch/file')}
 from strap import SRC as STRAP_SRC
 from strap_dogrula import verify_strap,PATHS
 verify_strap(ROOT,STRAP_SRC,{p:(FILES/p).read_bytes() for p in PATHS},fst)
 from metal_title_dogrula import SOURCE as TITLE_SRC,COUNTS,SECOND_SOURCE,SECOND_COUNTS,THIRD_SOURCE,THIRD_COUNTS,verify_titles
 titlepaths=[f'menu/{i}/{pac}' for pac in COUNTS for i in (0,1)]
 verify_titles(ROOT,TITLE_SRC,{p:(FILES/p).read_bytes() for p in titlepaths},fst)
 secondpaths=[f"menu/{i}/{pac}" for pac in SECOND_COUNTS for i in (0,1)]
 verify_titles(ROOT,SECOND_SOURCE,{p:(FILES/p).read_bytes() for p in secondpaths},fst,"menu_titles_ek.csv",SECOND_COUNTS)
 titlepaths+=secondpaths
 thirdpaths=[f"menu/{i}/{pac}" for pac in THIRD_COUNTS for i in (0,1)]
 verify_titles(ROOT,THIRD_SOURCE,{p:(FILES/p).read_bytes() for p in thirdpaths},fst,"menu_titles_uc.csv",THIRD_COUNTS)
 titlepaths+=thirdpaths
 assert m=={'/COMMON.PAC':'R2TP41/files/COMMON.PAC','main.dol':'R2TP41/files/main.dol',**{f'/menu/{i}/HBM.arc':f'R2TP41/files/menu/{i}/HBM.arc' for i in (0,1)},**{'/'+p:'R2TP41/files/'+p for p in PATHS},**{'/'+p:'R2TP41/files/'+p for p in titlepaths}}
 assert len(m)==len(t.findall('./patch/file'))
 assert all(f'/menu/{i}/HBM.arc' in fst for i in (0,1))
 verify_home()
 for file in m.values():assert (OUT/file).is_file()
 assert {q.relative_to(OUT).as_posix() for q in FILES.rglob('*') if q.is_file()}==set(m.values())
 print('HATA 0', 'rows',len(rows),'changed',changed,'empty',empty,'unchanged_native_members',other,'name_font',n_result,'dol_font',d_result,'size',sum((OUT/f).stat().st_size for f in m.values()))
 for f in m.values():print(f,hashlib.sha256((OUT/f).read_bytes()).hexdigest())
if __name__=='__main__':verify()
