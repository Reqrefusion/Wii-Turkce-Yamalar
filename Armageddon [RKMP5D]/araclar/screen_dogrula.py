"""Independent source directory, translated screen string and original glyph/palette verification."""
import csv,hashlib,struct,re,collections
from ssf_codec import ROOT,S
from font_native import dimensions,metric,metricbox,glyph,pal,rgba,bbox
def sha(b):return hashlib.sha256(b).hexdigest()
def directory(d):
 assert d[:4]==b'SEC ' and int.from_bytes(d[4:8],'big')==4
 n=int.from_bytes(d[16:20],'big');result=[]
 for k in range(n):
  t,o,l,m=struct.unpack_from('>IIII',d,28+k*16);assert 0<=o<o+l<=len(d);result.append((t,o,l,m))
 return result
def csv_(n):return list(csv.DictReader((ROOT/'ceviri'/n).open(encoding='utf-8',newline='')))
def verify_screen(xml,out):
 d=(S.parent.parent.parent/'dot_menu/files/art/screen_engine.ssf').read_bytes()
 assert len(d)==353161216 and sha(d)=='57da8549f36a7a88643fe565b6348855d4b1f5b02c76632e41c84718ae75a934'
 outer=directory(d);assert len(outer)==440
 rr=csv_('screen_menu.csv');ff=csv_('screen_fonts.csv');assert len(rr)==649 and len(ff)==92
 expected=collections.defaultdict(list);fontmap={}
 for r in rr:expected[int(r['outer']),int(r['inner'])].append(r)
 for r in ff:
  i,j,k=map(int,(r['outer'],r['metric'],r['texture']))
  fontmap[i,j]=r; fontmap[i,k]=r
 nodes=xml.findall('.//file[@disc="/art/screen_engine.ssf"]');assert len(nodes)==len(expected)+len(fontmap)==262
 found={};intervals=[]
 offsets={}
 for i,j in set(expected)|set(fontmap):
  _,o,l,_=outer[i];q=d[o:o+l];ee=directory(q);_,p,n,_=ee[j]
  assert o+p not in offsets;offsets[o+p]=(i,j)
 for x in nodes:
  name=x.get('external');m=re.fullmatch(r'RKMP5D/parts/screen_(\d+)_(\d+)\.bin',name);assert m
  named=tuple(map(int,m.groups()));off=int(x.get('offset'),0);assert off in offsets
  i,j=offsets[off];assert (i,j) not in found
  assert named==(i,j) or (i>=135 and named[0]>=135 and named in set(expected)|set(fontmap))
  _,o,l,_=outer[i];q=d[o:o+l];ee=directory(q);t,p,n,meta=ee[j];base=28+len(ee)*16;label=q[base+meta:].split(b'\0',1)[0].decode('ascii')
  off=int(x.get('offset'),0);ln=int(x.get('length'),0)
  assert off==o+p and ln==n and x.get('resize')=='false'
  old=q[p:p+n];new=(out/name).read_bytes();assert len(new)==n and new!=old
  found[i,j]=(old,new,label,t);intervals.append((off,off+ln))
 intervals.sort();assert all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:]))
 assert set(found)==set(expected)|set(fontmap)
 changed=0
 for key,rows in expected.items():
  old,new,label,t=found[key];assert label=='STRINGS' and t==7
  aa,bb=old.split(b'\r\n'),new.split(b'\r\n');assert len(aa)==len(bb)
  selected={int(r['line']):r for r in rows};assert len(selected)==len(rows)
  for i,(a,b) in enumerate(zip(aa,bb)):
   if i not in selected:assert a==b;continue
   r=selected[i];assert sha(old)==r['sha256']
   pref=('Strings/English-US/'+r['key']+'/').encode('ascii')
   assert a.startswith(pref) and b.startswith(pref)
   def decode(line,encoding):
    seq=line[len(pref):];assert re.fullmatch(rb'(?:\\u[0-9a-fA-F]{4})+',seq)
    codes=[int(seq[j+2:j+6],16) for j in range(0,len(seq),6)];assert all(0<=c<256 for c in codes)
    val=bytes(codes);raw=val.rstrip(b'\0');assert raw and b'\0' not in raw and len(val)>len(raw)
    return raw.decode(encoding),len(val)-len(raw)
   en,nul=decode(a,'cp1252');tr,n2=decode(b,'cp1254')
   assert en==r['EN'] and tr==r['TR'] and nul==n2 and en!=tr
   def tokens(s):return re.findall(r'[\[\]{}^÷\r\n]|\+/START',s)
   assert tokens(en)==tokens(tr)
   if r['key'] in ('CHARACTER_DEL','CHARACTER_END','CHARACTER_SPC','CHARACTER_SHFT'):
    assert len(en)==len(tr)
    _,o,l,_=outer[key[0]];q=d[o:o+l];ee=directory(q);base=28+len(ee)*16
    screens=[q[p:p+n] for t,p,n,v in ee if q[base+v:].split(b'\0',1)[0]==b'SCREEN']
    assert len(screens)==1 and r['key'].encode()+b'\0' in screens[0]
   if key[0]>=135:
    assert r['key']=='LOADING___' and len(en)==len(tr)==10
    _,o,l,_=outer[key[0]];q=d[o:o+l];ee=directory(q);base=28+len(ee)*16
    screen=[q[p:p+n] for t,p,n,v in ee if q[base+v:].split(b'\0',1)[0]==b'SCREEN'];assert len(screen)==1 and re.search(rb'LOADING___\x00{1,4}loading_font\x00',screen[0])
   changed+=1
  assert changed>0
 total=0;pixel_diffs=0;metric_diffs=0
 donor=set('ĞİŞğış'.encode('cp1254'));turkish='ĞİŞğışÇÖÜçöü'
 for r in ff:
  i,j,k=map(int,(r['outer'],r['metric'],r['texture']))
  m,nm,label,t=found[i,j];tex,nt,texname,tt=found[i,k]
  assert label==r['name']+'_MET' and texname==r['name'] and t==7 and tt==2
  assert sha(m)==r['metric_sha256'] and sha(tex)==r['texture_sha256']
  w,h=dimensions(tex);assert dimensions(nt)==(w,h)
  assert tex[:0xa0]==nt[:0xa0] and tex[0xa0+w*h:]==nt[0xa0+w*h:]
  assert m[:0x34]==nm[:0x34] and len(m)==len(nm)==8116
  changed_codes={c for c in range(32,256) if metric(m,c)!=metric(nm,c)};assert changed_codes<=set(turkish.encode('cp1254'))
  pp=[rgba(v) for v in pal(tex,w,h)];allowed=set()
  for c in changed_codes:
   x0,y0,x1,y1=metricbox(nm,c,w,h)
   for yy in range(y0,y1):
    for xx in range(x0,x1):allowed.add(0xa0+((yy//4)*(w//8)+xx//8)*32+(yy%4)*8+xx%8)
  for c in range(32,256):
   box=metricbox(m,c,w,h)
   if box and c not in donor and c not in changed_codes:assert glyph(tex,w,box)==glyph(nt,w,box),(i,j,c)
  if i>=135:
   assert r['name']=='LOADING_FONT'
   assert sum(metric(nm,c)[0] for c in 'YÜKLEME...'.encode('cp1254'))<=sum(metric(m,c)[0] for c in b'LOADING...')+1
  for c in turkish.encode('cp1254'):
   box=metricbox(nm,c,w,h);assert box and bbox(glyph(nt,w,box),pp);total+=1
  for p,(a,b) in enumerate(zip(tex,nt)):
   if a!=b:assert p in allowed;pixel_diffs+=1
  for z,(a,b) in enumerate(zip(m,nm)):
   if a!=b:assert z>=0x34 and (z-0x34)//36+32 in changed_codes;metric_diffs+=1
 print('SCREEN HATA 0',changed,'native strings',len({r['EN'] for r in rr}),'unique',len(ff),'font faces',total,'Turkish glyph coverage',pixel_diffs,'CI8 indices',metric_diffs,'metric bytes',len(nodes),'sparse parts',sum(b-a for a,b in intervals),'bytes; all other source bytes untouched')
