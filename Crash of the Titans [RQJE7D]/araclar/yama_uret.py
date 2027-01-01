"""Build sparse real RCF overlay; no source changes or large full archive copy."""
from rcf_codec import *
from crash_home import build_home
from font_native import font_patch,packchunk
from strap_native import patch as strap_patch
from legal_native import patch as legal_patch
import xml.etree.ElementTree as ET
import hashlib,os,tempfile
ROOT=G/'yama/riivolution'; OUT=ROOT/'RQJE7D/files';XML=ROOT/'RQJE7D.xml'
CTL=re.compile(r'[±²³´µ¶·¸¹º»¼½¾®†\r\n]|\([Pp][12]\)')
def load(b,allow_incomplete=False):
 expected,occ,mem=all_text(b);actual=[]
 for f in sorted((G/'ceviri').glob('metin.csv')):
  with f.open(encoding='utf-8-sig',newline='') as h:actual+=list(csv.DictReader(h))
 assert len(expected)==len(actual)
 mapping={}
 for a,e in zip(actual,expected):
  assert all(a[k]==e[k] for k in e if k!='TR'),a['key']
  en=a['EN'];tr=a['TR'];assert tr or not en or allow_incomplete,a['key'];tr=tr or en
  assert CTL.findall(en)==CTL.findall(tr),(a['key'],en,tr)
  mapping[en]=tr
 return mapping,occ,mem

def language_patch(b,p,s,mapping,member,us):
 nm,lg,hs,offsets,txt,r,z=language(b,p,s)
 if lg not in ('E','U'):return b[p:p+s]
 if lg=='U':
  updates=[]
  for i,t in enumerate(txt):
   orig,tr=us[(member,nm,i)];assert orig==t;updates.append(tr)
 else:updates=[mapping[t] for t in txt]
 if updates==txt:return b[p:p+s]
 data=bytearray();offset=[]
 for t in updates:offset.append(len(data));data+=t.encode('utf-16-le')+b'\0\0'
 q=r-8*len(txt);meta=bytearray(b[p+12:q+4*len(txt)]);struct.pack_into('<I',meta,q-p-12-4,len(data))
 return packchunk(0x1800e,meta+struct.pack('<%dI'%len(txt),*offset)+data)

def rebuild(b,o,end,mapping,member,us):
 out=[]
 for cid,p,s,t in chunks(b,o,end):
  if cid==0x1800e:out.append(language_patch(b,p,s,mapping,member,us))
  elif cid==0x22000:out.append(font_patch(b[p:p+t]))
  elif cid==0x19005 and (sp:=strap_patch(b,p,s,t)) is not None:out.append(sp)
  elif cid==0x19005 and (lp:=legal_patch(b,p,s,t)) is not None:out.append(lp)
  elif t==s:out.append(b[p:p+t])
  else:out.append(packchunk(cid,b[p+12:p+s],rebuild(b,p+s,p+t,mapping,member,us)))
 return b''.join(out)

def build():
 snapshots={p:hashlib.sha256(p.read_bytes()).digest() for p in (G/'ceviri').glob('*.csv')}
 with SRC.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
  mapping,occ,mem=load(b); from locale_u import u_mapping
  us,unames,ucount,uchanged=u_mapping(b,mapping,CTL);names={name for name,*_ in mem}|unames;index=bytearray(b[:struct.unpack_from('>I',b,44)[0]]); base=(len(b)+2047)//2048*2048;payload=bytearray();updated=[]
  for name,o,z,k,t in entries(b):
   if name not in names:continue
   old=b[o:o+z];new=rebuild(old,0,len(old),mapping,name,us)
   if new==old:continue
   offset=base+len(payload);assert offset%2048==0;struct.pack_into('>II',index,t+4,offset,len(new));payload+=new;payload+=bytes((-len(payload))%2048);updated.append((name,o,z,offset,len(new)))
 assert updated and len(payload)<100*1024*1024
 assert all(hashlib.sha256(p.read_bytes()).digest()==v for p,v in snapshots.items()),'CSV changed during build'
 OUT.mkdir(parents=True,exist_ok=True)
 # One verified metadata block; new P3D extents after the original EOF.
 files=[('rcf_index.bin',0,index,False),('rcf_append.bin',base,payload,True)]
 root=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(root,'id',game='RQJE',developer='7D');opts=ET.SubElement(root,'options');sect=ET.SubElement(opts,'section',name='Türkçe Yama');opt=ET.SubElement(sect,'option',name='Türkçe',id='tr',default='1');ch=ET.SubElement(opt,'choice',name='Etkin');ET.SubElement(ch,'patch',id='tr');pg=ET.SubElement(root,'patch',id='tr')
 for name,offset,data,resize in files:
  tmp=OUT/(name+'.tmp');tmp.write_bytes(data);os.replace(tmp,OUT/name)
  ET.SubElement(pg,'file',disc='/default.rcf',external=f'RQJE7D/files/{name}',offset=hex(offset),length=hex(len(data)),resize='true' if resize else 'false')
 for path in build_home(ROOT):ET.SubElement(pg,'file',disc='/'+path,external='RQJE7D/files/'+path)
 ET.indent(root);tmp=XML.with_suffix('.tmp');tmp.write_bytes(ET.tostring(root,encoding='utf-8',xml_declaration=True));os.replace(tmp,XML)
 print('CHANGED',sum(a!=c for a,c in mapping.items()),'UNIQUE',len(mapping),'PHYSICAL E',len(occ),'PHYSICAL U',ucount,'U CHANGED',uchanged,'RELOCATED',updated,'BYTES',sum(len(i[2]) for i in files))
if __name__=='__main__':build()
