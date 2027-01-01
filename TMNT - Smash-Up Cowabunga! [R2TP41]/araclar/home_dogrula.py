"""Independent HOME verification against actual English source U8 and patched U8 bytes."""
import csv,io,re,hashlib
from native import ROOT,SOURCE,member,Font,glyph_planes,ALL_TR
from pac_codec import u8
from home_menu import tpl_mask
def digest(x):return hashlib.sha256(x).hexdigest()
def rows(path):return list(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
def fields(raw):
 assert raw[:2]==b'\xfe\xff'
 s=raw[2:].decode('utf-16be');rr=list(csv.reader(io.StringIO(s,newline=''),delimiter='\t'));sp=[];pos=0;line=[]
 while pos<len(s):
  m=re.match(r'"(?:[^"]|"")*"',s[pos:]);assert m
  line.append((pos,pos+m.end()));pos+=m.end()
  while s[pos:pos+1]==' ':pos+=1
  if s[pos:pos+1]=='\t':pos+=1;continue
  assert s[pos:pos+2]=='\r\n' or pos==len(s)
  sp.append(line);line=[];pos+=2 if pos<len(s) else 0
 assert len(rr)==len(sp)==4 and all(len(r)==10 and len(q)==10 for r,q in zip(rr,sp))
 for a,b in reversed([q[j] for q in sp for j in (1,8)]):s=s[:a]+'""'+s[b:]
 return rr,s
def changed_members(a,b,expected):
 x,y=u8(a),u8(b);assert list(x)==list(y)
 diff={k for k in x if member(a,k)!=member(b,k)}
 assert diff==set(expected),diff
 return len(x)-len(diff)
def verify_home(root=ROOT,source=SOURCE,outputs=None):
 labels=rows(root/'ceviri/home_labels.csv');text=rows(root/'ceviri/home.csv');expected={(int(x['row']),int(x['col'])):x for x in text};assert set(expected)=={(i,j) for i in range(4) for j in (1,8)}
 aux=[]
 for idx in (0,1):
  path=f'menu/{idx}/HBM.arc';a=(source/'files'/path).read_bytes()
  b=outputs[path] if outputs is not None else (root/'yama/riivolution/R2TP41/files'/path).read_bytes()
  assert digest(a)=='49c00e4ccdc5d7a1f256fcef64fb34e55d3b3b93e835fa4502093f88d0d95cae'
  outer=changed_members(a,b,['/HBM/home.csv','/HBM/homeBtn.arc'])
  assert outer==4
  ta,tb=member(a,'/HBM/home.csv'),member(b,'/HBM/home.csv')
  x,xraw=fields(ta);y,yraw=fields(tb);assert xraw==yraw
  for i,(old,new) in enumerate(zip(x,y)):
   for j,(en,tr) in enumerate(zip(old,new)):
    if j in (1,8):
     r=expected[i,j];assert r['EN']==en and r['TR']==tr and r['source_sha256']==digest(ta)
     assert en.count('\r\n')==tr.count('\r\n') and tuple(c for c in en if c in '①②')==tuple(c for c in tr if c in '①②')
    else:assert en==tr
  aa,bb=member(a,'/HBM/homeBtn.arc'),member(b,'/HBM/homeBtn.arc')
  font=next(k for k in u8(aa) if k.endswith('.brfnt'))
  delta={r['member'] for r in labels if r['EN']!=r['TR']}
  assert len(labels)==18 and len(delta)==14
  inner=changed_members(aa,bb,delta|{font})
  for r in labels:
   k=r['member'];old,new=member(aa,k),member(bb,k)
   assert digest(old)==r['source_sha256']
   if k in delta:
    im,o=tpl_mask(old);nm,p=tpl_mask(new);assert o==p and old[:o]==new[:p] and im.size==nm.size and nm.getbbox() and old!=new
    from native_work import image
    proof={'source_sha256':digest(old),'text':r['TR'],'source_bbox':list(im.point(lambda v:255 if v>32 else 0).getbbox()),'native_size':list(im.size),'offset':o}
    bitmap,_=image('render_label',proof);assert bytes(((v+8)//17)*17 for v in bitmap.tobytes())==nm.tobytes()
   else:assert old==new
  f,g=Font(member(aa,font)),Font(member(bb,font))
  req={ord(c) for x in text for c in x['TR'] if c not in '\r\n'}|set(map(ord,ALL_TR))
  assert set(g.cmap)==set(f.cmap)|req and all(g.cmap[c]==i for c,i in f.cmap.items())
  for i in set(f.cmap.values()):
   assert g.metrik(i)==f.metrik(i) and glyph_planes(g,i)==glyph_planes(f,i),i
  from native_work import image,DIR
  import json
  stored=json.loads((DIR/'plan.json').read_text('utf-8'))['records']
  for c in req-set(f.cmap):
   gid=g.cmap[c];m=glyph_planes(g,gid);assert any(v for pp in m for row in pp for v in row),c
   rec=next(r for r in stored.values() if r['group']=='home_font' and r['proof']['source_sha256']==digest(member(aa,font)) and r['proof']['char']==chr(c))
   proof=rec['proof'];page,x,y=g.hucre(gid);assert proof['gid']==gid and proof['page']==page and proof['roi']==[x,y,x+g.cw,y+g.ch]
   bitmap,meta=image('home_font',proof);assert tuple(meta['metric'])==g.metrik(gid) and len(m)==1 and bytes(v for row in m[0] for v in row)==bytes(round(v/17) for v in bitmap.tobytes())

  aux.append({'path':path,'rows':8,'labels':14,'icons':4,'other_outer':outer,'other_inner':inner,'glyphs_added':len(g.cmap)-len(f.cmap),'size':len(b),'sha256':digest(b)})
 assert aux[0]['sha256']==aux[1]['sha256']
 print('HOME HATA 0',aux)
 return aux
if __name__=='__main__':verify_home()
