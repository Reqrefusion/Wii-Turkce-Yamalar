"""Independent native CVM overlay validation; no full game archive copied."""
import csv,re,hashlib,json,struct as s,xml.etree.ElementTree as ET
from pathlib import Path
from riders_codec import BASE,SECTOR,walk,read
from font_native import Font,TR
import strap_dogrula as STRAP
import home_dogrula as HOME
import ui_dogrula as UI
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RS9P8P\source\files\Image1.cvm')
class Overlay:
 def __init__(self,f,patches):
  self.f=f;self.patches=patches;self.pos=0;self.size=max(f.seek(0,2),max(a+len(d) for a,d in patches))
 def seek(self,p,whence=0):
  self.pos=p if whence==0 else self.pos+p if whence==1 else self.size+p;return self.pos
 def read(self,n):
  n=max(0,min(n,self.size-self.pos));p=self.pos;self.f.seek(p);v=bytearray(self.f.read(n));v+=bytes(n-len(v))
  for a,d in self.patches:
   lo=max(p,a);hi=min(p+n,a+len(d))
   if lo<hi:v[lo-p:hi-p]=d[lo-a:hi-a]
  self.pos+=n;return bytes(v)
def main():
 root=ROOT/'yama'/'riivolution';xml=ET.parse(root/'RS9P8P.xml')
 assert xml.getroot().find('id').attrib=={'game':'RS9P','developer':'8P'}
 patches=[]
 for item in xml.findall('.//file'):
  assert item.get('disc')=='/Image1.cvm';p=(root/item.get('external')).resolve();assert p.is_relative_to(root.resolve())
  data=p.read_bytes();off=int(item.get('offset'),0);assert len(data)==int(item.get('length'),0) and off%SECTOR==0
  patches.append((off,data))
 patches.sort();assert all(a+len(d)<=b for (a,d),(b,e) in zip(patches,patches[1:]))
 tr={}
 for path in sorted((ROOT/'ceviri').glob('*.csv')):
  if path.name in ('strap.csv','home.csv','home_labels.csv','ui_labels.csv'):continue
  for row in csv.DictReader(path.open(encoding='utf-8-sig',newline='')):
   assert row['EN'] not in tr and (row['TR'] or not row['EN']);tr[row['EN']]=row['TR']
 manifest=json.loads((ROOT/'ceviri/mission_sources.json').read_text(encoding='utf-8'));assert len(manifest['baseline'])==20 and len(manifest['new_source'])==4
 used=set();physical=changed=fonts=0;changed_files=0;ui_count=ui_indices=0
 with SOURCE.open('rb') as f:
  old=walk(f);total=f.seek(0,2);ov=Overlay(f,patches);new=walk(ov)
  assert len(old)==len(new)==1629
  start=min(x[1] for x in old);f.seek(0);original_meta=f.read(start);ov.seek(0);new_meta=ov.read(start);expected=bytearray(original_meta)
  if total!=ov.size:
   for a,n in ((0x20,4),(0x808,4),(0x834,4),(0x101c,4),(BASE+16*SECTOR+80,8)):expected[a:a+n]=new_meta[a:a+n]
   assert s.unpack_from('>I',new_meta,0x20)[0]==ov.size
   assert s.unpack_from('>I',new_meta,0x808)[0]==ov.size-0x80c
   assert s.unpack_from('>I',new_meta,0x834)[0]==ov.size-BASE
   assert s.unpack_from('<I',new_meta,BASE+16*SECTOR+80)[0]*SECTOR==ov.size-BASE
   assert s.unpack_from('>I',new_meta,BASE+16*SECTOR+84)[0]*SECTOR==ov.size-BASE
   def ubcd(x):return (x>>4)*10+(x&15)
   m,sec,frame=map(ubcd,new_meta[0x101d:0x1020]);assert (m*60+sec)*75+frame==(ov.size-BASE)//SECTOR+150
  for a,b in zip(old,new):
   assert a[0]==b[0] and a[3]==b[3]
   name=a[0]
   if name==STRAP.NAME:
    assert a==b
    f.seek(a[1]);ov.seek(b[1]);d=f.read(a[2]);m=ov.read(b[2])
    strap_regions,strap_blocks,strap_bytes=STRAP.check(d,m,STRAP.rows(ROOT))
    assert all(x>=a[1] and x+len(z)<=a[1]+a[2] for x,z in patches if x<a[1]+a[2] and x+len(z)>a[1])
    continue
   if name==HOME.DATA:
    assert a==b
    f.seek(a[1]);ov.seek(b[1]);org=f.read(2720);newp=ov.read(2720)
    home_texts=HOME.verify_messages(org,newp,ROOT)
    # All original audio, MIDI and trailing data are beyond the allowed prefix.
    assert [(x,len(z)) for x,z in patches if x<a[1]+a[2] and x+len(z)>a[1]]==[(a[1],2720)]
    continue
   if name==HOME.ARC:
    assert b[1]>=total and (b[1]-BASE)%SECTOR==0
    expected[a[3]+2:a[3]+18]=new_meta[a[3]+2:a[3]+18]
    home_labels,home_icons,home_glyphs=HOME.verify_archive(read(f,a),read(ov,b),ROOT)
    continue
   selected=[r for r in UI.rows(ROOT) if r['PACK']==name]
   if selected:
    assert b[1]>=total and (b[1]-BASE)%SECTOR==0
    expected[a[3]+2:a[3]+18]=new_meta[a[3]+2:a[3]+18]
    c,k=UI.check(read(f,a),read(ov,b),selected);ui_count+=c;ui_indices+=k
    continue
   if not re.fullmatch(r'/E\d+LE\.;1|/FNTE(?:0|2|3|4|MN|UK2|NM)\.P;1|/FNTPEC(?:E|EUK)\.P;1|/FNT_ME\.P;1',name):
    assert a==b
    assert all(x+len(d)<=a[1] or x>=a[1]+a[2] for x,d in patches),name
    continue
   changed_files+=1;expected[a[3]+2:a[3]+18]=new_meta[a[3]+2:a[3]+18]
   original=Font(read(f,a));modified=Font(read(ov,b));fonts+=1
   if name in manifest['baseline']:assert hashlib.sha256(modified.raw).hexdigest()==manifest['baseline'][name]
   else:
    x=manifest['new_source'][name];assert (a[1],a[2],a[3])==(x['offset'],x['size'],x['entry']);f.seek(a[1]);assert hashlib.sha256(f.read(a[2])).hexdigest()==x['sha256']
    if name=='/FNTENM.P;1':
     en=original.lines[0][0];tr_name=modified.lines[0][0];assert [len(v) for v in en.split('\n')]==[len(v) for v in tr_name.split('\n')]==[100,100,9] and set(en)<=set(tr_name) and set(TR)<=set(tr_name)
    else:
     def widest(font):return max(sum(sum(font.records[ch][:3]) for ch in re.sub(r'\[[A-F0-9]{8}\]','',line)) for text,_ in font.lines for line in text.split('\n'))
     assert widest(modified)<=widest(original),(name,widest(modified),widest(original))
   # Existing glyph IDs, metric triples, palette and pixels are immutable.
   assert original.texhdr[-32:]==modified.texhdr[-32:]
   for c,record in original.records.items():
    assert modified.records[c]==record
    assert original.cell(record[3])==modified.cell(record[3]),(name,c)
   from native_work import font_lookup
   saved=font_lookup(original,sorted(set(modified.records)-set(original.records)))
   for c,(m,mask,gid) in saved.items():assert modified.records[c]==(*m,gid) and modified.cell(gid)==mask
   for c in TR:
    assert c in modified.records and any(modified.cell(modified.records[c][3])),(name,c)
   assert len(original.lines)==len(modified.lines)
   for (en,ctrl),(actual,ctrl2) in zip(original.lines,modified.lines):
    assert actual==tr.get(en,en),(name,en,actual)
    assert ctrl2==ctrl
    if en:used.add(en)
    physical+=1;changed+=actual!=en
   assert b[1]+b[2]<=ov.size
  assert bytes(expected)==new_meta
  ordered=sorted(new,key=lambda r:r[1]);assert all(a[1]+a[2]<=b[1] for a,b in zip(ordered,ordered[1:]))
 assert set(tr)-{''}==used
 assert ui_count==len(UI.rows(ROOT))
 print('HATA 0','distinct',len(used),'physical',physical,'changed',changed,'packs',changed_files,'fonts',fonts,'strap_regions',strap_regions,'strap_blocks',strap_blocks,'strap_changed_bytes',strap_bytes,'HOME_texts',home_texts,'HOME_labels',home_labels,'HOME_icons',home_icons,'HOME_glyphs',home_glyphs,'UI_labels',ui_count,'UI_pixels_or_indices',ui_indices,'patches',len(patches),'bytes',sum(len(d) for a,d in patches))
if __name__=='__main__':main()
