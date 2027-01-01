"""Independent FCMP/LZSS, NMSB, source-control and FTEX proof."""
import csv,struct,hashlib,re,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RSFP99/kaynak/DATA/files'
PATCH=ROOT/'yama/riivolution'
ID='RSFP99'
LOCS='_UK _US _DE _ES _FR _IT _NL'.split()
NMS='scemsg.nms sysmsg.nms _itemdata.nms scename_US.nms'.split()
FONTS='font.ftx font2a.ftx font2b.ftx'.split()
CP=dict(zip(map(ord,"\u011f\u011e\u0131\u0130\u015f\u015e"),(128,129,130,131,134,135)))
ALT={0x2018:"'",0x2019:"'",0x201c:'"',0x201d:'"',0x2013:'-',0x2014:'-',0x2026:'...',0xa0:' '}
R=re.compile(r'@(?:/?[a-zA-Z#])(?:\([^)]*\)|\d+)?|%(?:\d+)?[sdf]|%%')
def decode(raw):
 assert raw[:4]==b'FCMP' and raw[8:12]==bytes.fromhex('00003412')
 n=int.from_bytes(raw[4:8],'little');ring=bytearray(4096);pos=4078;i=12;out=bytearray()
 while len(out)<n:
  flags=raw[i];i+=1
  for bit in range(8):
   if len(out)==n:break
   if flags&(1<<bit):
    values=[raw[i]];i+=1
    for c in values:out.append(c);ring[pos]=c;pos=(pos+1)%4096
   else:
    a,b=raw[i:i+2];i+=2;off=a+((b>>4)*256);count=3+(b&15);assert len(out)+count<=n
    for j in range(count):
     c=ring[(off+j)%4096];out.append(c);ring[pos]=c;pos=(pos+1)%4096
 assert len(out)==n
 return bytes(out)
def strings(d):
 assert d[:4]==b'NMSB'
 size,h,a,b,n,c,e=struct.unpack_from('<7I',d,4);assert h==32 and (a,b,c,e)==(0,0,0,0)
 assert not any(d[32:32+4*n])
 start=32+4*n;v=[]
 for _ in range(n):
  end=d.index(0,start);v.append(d[start:end]);start=end+1
 assert d[-16:]==bytes.fromhex("46454f43000000001000000000000000") and len(d)%16==0
 assert not any(d[start:-16]) and 0<=len(d)-16-start<16 and size==len(d)-48
 return v
def encode(s):
 out=bytearray()
 for c in s:
  n=ord(c)
  if n in CP:out.append(CP[n]);continue
  try:out+=c.encode('cp1252')
  except UnicodeEncodeError:out+=ALT.get(n,'?').encode('cp1252')
 return bytes(out)
def verify():
 rows=list(csv.DictReader((ROOT/'ceviri/msgsheet.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rows)==2891
 by={}
 for r in rows:
  d=by.setdefault(r['FILE'],{});i=int(r['INDEX']);assert i not in d;d[i]=r
 assert set(by)==set(NMS)
 count=changed=0;paths=set()
 for fn in NMS:
  src=strings(decode((SRC/'_US/msgsheet'/fn).read_bytes()));ds=by[fn];assert set(ds)==set(range(len(src)))
  expected=[]
  for i,b in enumerate(src):
   r=ds[i];assert b.decode('cp1252',errors='replace').replace('\r\n','\n')==r['EN']
   tr=r['TR'].strip()
   if tr:
    assert R.findall(r['EN'])==R.findall(tr)
    n=encode(tr);count+=1
   else:n=b
   changed+=b!=n;expected.append(n)
  data=None
  for loc in LOCS:
   strings(decode((SRC/loc/'msgsheet'/fn).read_bytes())) # original native footer also present in every locale
   p=f'/{loc}/msgsheet/{fn}';paths.add(p)
   out=(PATCH/(ID+'/files'+p)).read_bytes();d=decode(out);assert strings(d)==expected and int.from_bytes(d[4:8],'little')==len(d)-48
   if data is None:data=out
   else:assert out==data
  print('NMS HATA 0',fn,len(src),'source-bound rows, 7 locale outputs exact')
 # Verify original US glyph atlas and the intentional legacy mirror to root other.
 for fn in FONTS:
  a=decode((SRC/'_US/other'/fn).read_bytes());old=a
  out=(PATCH/ID/'files/_US/other'/fn).read_bytes();b=decode(out)
  assert (PATCH/ID/'files/other'/fn).read_bytes()==out and a[:4]==b[:4]==b'FTEX' and len(a)==len(b)
  start=int.from_bytes(a[8:12],'little')+64;assert a[start:start+4]==bytes.fromhex('0020af30')
  hp=int.from_bytes(a[start+12:start+16],'big');height,width,fmt,off=struct.unpack_from('>HHII',a,start+hp)
  assert (width,height,fmt)==(1024,1024,8);base=start+off;end=base+width*height//2
  assert a[:base]==b[:base] and a[end:]==b[end:]
  changedcells=set()
  for i,(u,v) in enumerate(zip(a[base:end],b[base:end])):
   if u==v:continue
   tile=i//32;x=(tile%128)*8+(i%4)*2;y=(tile//128)*8+(i%32)//4
   glyph=y//32*32+x//32+32;assert glyph in CP.values();changedcells.add(glyph)
  assert changedcells==set(CP.values())
  from font_work import verify_saved
  assert verify_saved(fn,b)==6
  paths.update(('/_US/other/'+fn,'/other/'+fn))
  print('FONT HATA 0',fn,'six glyph cells, source US atlas other bytes exact')
 xml=ET.parse(PATCH/(ID+'.xml'));entries=xml.findall('.//file')
 assert len(entries)==34 and {x.get('disc') for x in entries}==paths
 assert all(x.get('external')==ID+'/files'+x.get('disc') for x in entries)
 fst=(ROOT.parent/'raporlar/dosya-listeleri/RSFP99.txt').read_text(encoding='utf-8-sig').splitlines()
 assert all('DATA/files'+p in fst for p in paths)
 print('HATA 0',len(rows),'CSV records;',count,'nonempty TR; ',changed,'source rows changed; 34 real FST targets')
if __name__=='__main__':verify()
