"""English screen_engine SEC native escaped text & font fixed-offset patches."""
import csv,hashlib,re,collections
import xml.etree.ElementTree as ET
from ssf_codec import ROOT,S,entries
from font_native import apply_face
SOURCE=S.parent.parent.parent/'dot_menu/files/art/screen_engine.ssf'
SHA='57da8549f36a7a88643fe565b6348855d4b1f5b02c76632e41c84718ae75a934'
DISC='/art/screen_engine.ssf'
def sha(b):return hashlib.sha256(b).hexdigest()
def inventory(file):
 with (ROOT/'ceviri'/file).open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
LINE=re.compile(rb'(Strings/English-US/([^/]+)/)((?:\\u[0-9a-fA-F]{4})+)')
def read_line(raw):
 m=LINE.fullmatch(raw);assert m
 ss=''.join(chr(int(x,16)) for x in re.findall(rb'\\u([0-9a-fA-F]{4})',m.group(3)))
 assert ss.endswith('\0') and '\0' not in ss.rstrip('\0')
 return m,ss.rstrip('\0'),len(ss)-len(ss.rstrip('\0'))
def escape_tr(tr):
 return ''.join('\\u%04X'%c for c in tr.encode('cp1254')).encode('ascii')
def archive_items(b,i):
 _,o,l,_=entries(b)[i];q=b[o:o+l];ee=entries(q);base=28+len(ee)*16
 return o,q,ee,{q[base+m:].split(b'\0',1)[0].decode('ascii'):j for j,(t,p,n,m) in enumerate(ee)}
def build(patchroot,patch_node):
 b=SOURCE.read_bytes();assert sha(b)==SHA and len(entries(b))==440
 rows=inventory('screen_menu.csv');fonts=inventory('screen_fonts.csv')
 groups=collections.defaultdict(list)
 for r in rows:groups[int(r['outer']),int(r['inner'])].append(r)
 payloads={}
 for (i,j),rr in groups.items():
  abs_,q,ee,names=archive_items(b,i);t,o,n,m=ee[j];assert t==7 and names['STRINGS']==j
  old=q[o:o+n];assert old.startswith(b'NumImages');lines=old.split(b'\r\n');expected={int(r['line']):r for r in rr};assert len(expected)==len(rr)
  count=0
  for k,raw in enumerate(lines):
   if LINE.fullmatch(raw):
    match,s,nul=read_line(raw);count+=1
    assert not set(s)&set('ÐÝÞðýþ')
    if k in expected:
     r=expected[k];assert sha(old)==r['sha256'] and r['key']==match.group(2).decode() and r['EN']==s
     assert not set(r['TR'])&set('ÐÝÞðýþ')
     lines[k]=match.group(1)+escape_tr(r['TR'])+b'\\u0000'*nul
   else:assert k not in expected
  assert int(re.search(rb'NumStrings (\d+)',old).group(1))==count
  out=b'\r\n'.join(lines);assert len(out)==len(old) and out!=old
  payloads[(i,j)]=(abs_+o,out)
 for r in fonts:
  i,j,k=map(int,(r['outer'],r['metric'],r['texture']));abs_,q,ee,names=archive_items(b,i)
  assert names[r['name']+'_MET']==j and names[r['name']]==k
  t,o,n,m=ee[j];tt,p,l,mm=ee[k];assert t==7 and n==8116 and tt==2
  oldm,tile=q[o:o+n],q[p:p+l];assert sha(oldm)==r['metric_sha256'] and sha(tile)==r['texture_sha256']
  nm,nt,ch=apply_face(oldm,tile);assert len(nm)==n and len(nt)==l and nm!=oldm and nt!=tile
  payloads[(i,j)]=(abs_+o,nm);payloads[(i,k)]=(abs_+p,nt)
 path=patchroot/'RKMP5D/parts';path.mkdir(parents=True,exist_ok=True)
 shared={}
 for (i,j),(o,out) in sorted(payloads.items(),key=lambda item:item[1][0]):
  name=f'screen_{i}_{j}.bin'
  if i>=135 and sha(out) in shared:name=shared[sha(out)]
  else:
   (path/name).write_bytes(out)
   if i>=135:shared[sha(out)]=name
  ET.SubElement(patch_node,'file',disc=DISC,external='RKMP5D/parts/'+name,offset=f'0x{o:x}',length=f'0x{len(out):x}',resize='false')
 print('SCREEN native',len(rows),'translated labels',len(fonts),'font faces',len(payloads),'fixed parts',sum(len(x[1]) for x in payloads.values()),'bytes')
