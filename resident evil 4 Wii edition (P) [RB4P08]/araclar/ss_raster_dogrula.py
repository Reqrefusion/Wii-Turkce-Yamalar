"""Validate exact source-bound native TPL pixel spans and reconstruct complete untouched archives."""
import csv,hashlib,struct,xml.etree.ElementTree as ET
from collections import defaultdict
import ss_raster as S

def sha(b):return hashlib.sha256(b).hexdigest()
def locate(b,r):
 n=int.from_bytes(b[:4],'big');i=int(r['member']);offs=struct.unpack_from('>'+str(n)+'I',b,16);assert 0<=i<n
 o=offs[i]+int(r['tpl_offset'],16);e=offs[i+1] if i+1<n else len(b);assert b[o:o+12]==bytes.fromhex('0020af30000000010000000c')
 h=o+int.from_bytes(b[o+12:o+16],'big');hh,ww,fmt,rel=struct.unpack_from('>HHII',b,h);p=o+rel;assert fmt in (8,2)
 bw,bh=8,(8 if fmt==8 else 4);z=((ww+bw-1)//bw)*((hh+bh-1)//bh)*32
 assert (ww,hh,fmt,p,z)==tuple(int(r[k]) for k in ('w','h','fmt','absolute','length')) and p+z<=e and sha(b[o:p])==r['header_sha256']
 return o,p,z

def verify(Y,kay,root):
 rr=list(csv.DictReader((root/'ceviri/ss_ui.csv').open(encoding='utf-8-sig',newline='')));assert len(rr)==136
 xml=ET.parse(Y.YAMA.parent/(Y.ID6+'.xml'));nodes=[n for n in xml.iter('file') if '/overlays/ssui_' in n.get('external','')];assert len(nodes)==len(rr)
 byext={n.get('external'):n.attrib for n in nodes};assert len(byext)==len(nodes)
 groups=defaultdict(list)
 for r in rr:groups[r['file']].append(r)
 assert set(groups)=={'title.dat','ada_ttl.dat','option.dat','chapter.dat','ss_map.dat','ada_res.dat','ss_shop.dat','omk_t0.dat','omk_t1.dat','id400.dat'}|{f'ada_c0{i}.dat' for i in range(1,5)}|{f'chap0{i}.dat' for i in range(1,8)};total=0;changed=0;rendered={};env=Y.riivolution_xml.disk_envanteri(Y.ID6)
 for name,rows in groups.items():
  b=(kay/'files/SS/eng'/name).read_bytes();merged=bytearray(b);spans=[]
  for r in rows:
   assert sha(b)==r['source_sha256'] and r['EN']!=r['TR'] and r['TR']
   o,p,z=locate(b,r);old=b[p:p+z];assert sha(old)==r['payload_sha256'];path=S.filename(r);data=(Y.YAMA/'overlays'/path).read_bytes();assert len(data)==z and data!=old
   d=byext[Y.ID6+'/overlays/'+path];assert d=={'disc':'/SS/eng/'+name,'external':Y.ID6+'/overlays/'+path,'offset':hex(p),'length':hex(z),'resize':'false'}
   assert env[d['disc'].casefold()]==d['disc']
   t=S.parse(b,int(r['member']),int(r['tpl_offset'],16));key=(r['header_sha256'],r['payload_sha256'],r['TR'],r['style'])
   if key not in rendered:rendered[key]=S.render(t,r['TR'],r['style'])
   assert data==rendered[key]
   oldix=S.indices(t);t2=dict(t,payload=data);newix=S.indices(t2)
   assert all(oldix[y*t['pw']+x]==newix[y*t['pw']+x] for y in range(t['ph']) for x in range(t['pw']) if x>=t['w'] or y>=t['h'])
   im=S.image(t2);assert im.getchannel('A').getbbox() and len(set(newix))>=3
   if r['style']=='legend':
    assert r['file']=='ss_map.dat' and r['tpl_offset']=='13400' and len(r['TR'].split('|'))==8
    for k in range(8):
     y=k*18;Y0=min(y+18,t['h'])
     boxes=[(x,j) for j in range(y,Y0) for x in range(t['w']) if t['palette'][newix[j*t['pw']+x]][3]>40]
     assert boxes and min(x for x,j in boxes)>=(0 if k in (0,4) else 21)
     assert any(oldix[j*t['pw']+x]!=newix[j*t['pw']+x] for j in range(y,Y0) for x in range(t['w']))
   spans.append((p,p+z,o,data));total+=z;changed+=sum(x!=y for x,y in zip(old,data))
  cursor=0
  for p,e,o,data in sorted(spans):
   assert cursor<=o<=p<e<=len(b);merged[p:e]=data;cursor=e
  cursor=0
  for p,e,o,data in sorted(spans):
   assert merged[cursor:p]==b[cursor:p] and merged[p:e]==data and sha(merged[o:p])==sha(b[o:p]);cursor=e
  assert merged[cursor:]==b[cursor:] and len(merged)==len(b)
  print('SS raster HATA 0',name,len(rows),'labels, all outside bytes/palettes/headers exact')
 print('SS raster HATA 0:',len(rr),'labels,',total,'overlay bytes,',changed,'changed bytes')
