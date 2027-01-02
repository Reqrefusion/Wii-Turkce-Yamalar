"""Independent source/CRLF, native control/line budget, font and FST validation."""
import csv,re,struct,xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import yama_uret as y

def source_text(b):
 assert b.count(b'\r\n')==b.count(b'\n')==b.count(b'\r') and b.rstrip(b'\r\n').endswith(b'<end>')
 try:t=b.decode('utf-8')
 except UnicodeDecodeError:t=b.decode('cp932')
 return re.sub(r'<[^>]*>|\s+','',t)

def msg_text(b):
 assert b.count(b'\r\n')==b.count(b'\n')==b.count(b'\r') and b.endswith(b'\r\n') and b.isascii()
 lines=b.decode('ascii').split('\r\n');assert lines[:2]==['<speed cost=0>','<wait v=210>'] and lines[-3:]==['<wait v=120>','<end>','']
 reverse={int(v,16):k for k,v in y.TR_KOD.items()};paras=[];display=[];cur='';max_width=0;words=0
 for row in lines[2:-3]:
  if row=='<br>':
   assert not cur and display;paras.append(' '.join(display));display=[];continue
  m=re.fullmatch(r'(.+?)<wait v=(\d+)>(<br>)?',row);assert m,row
  token,wait,br=m.groups();token=re.sub(r'<code v=0x([0-9a-f]{2})>',lambda q:reverse[int(q.group(1),16)],token)
  assert not any(c in token for c in '<>') and token.strip() and 8<=int(wait)<=80
  cur+=token;words+=1
  if br:
   assert cur.strip()==cur and len(cur)<=32,(cur,len(cur));max_width=max(max_width,len(cur));display.append(cur);cur=''
  else:assert token.endswith(' ')
 assert not cur and display;paras.append(' '.join(display));assert len(paras)==2
 return paras,max_width,words

def independent_font(a,b):
 def unpack(d):
  assert d[0]==16;n=int.from_bytes(d[1:4],'little');out=bytearray();i=4
  while len(out)<n:
   flags=d[i];i+=1
   for bit in range(8):
    if len(out)==n:break
    if flags&(128>>bit):
     v=int.from_bytes(d[i:i+2],'big');i+=2;length=(v>>12)+3;dist=(v&4095)+1
     assert dist<=len(out) and len(out)+length<=n
     for _ in range(length):out.append(out[-dist])
    else:out.append(d[i]);i+=1
  assert len(out)==n;return bytes(out)
 packed=a
 a,b=unpack(a),unpack(b);assert len(a)==len(b)==1441024 and a[:4]==b'\x00\x20\xaf\x30'
 n,table=struct.unpack_from('>II',a,4);assert n==8
 # 0-4. sayfalar font_sayfalar.py çıktısıyla birebir; aşağıdaki denetim 7. sayfayı tek başına sınar
 from font_varliklari import apply
 import font_sayfalar
 assert font_sayfalar.yamala(apply(packed,a))==b
 b=bytearray(b)
 for j in (0,1,2,3,4):
  q=struct.unpack_from('>I',a,table+j*8)[0];qh,qw,_,qs=struct.unpack_from('>HHII',a,q);b[qs:qs+qw*qh//2]=a[qs:qs+qw*qh//2]
 b=bytes(b)
 hdr,pal=struct.unpack_from('>II',a,table+7*8);h,w,fmt,start=struct.unpack_from('>HHII',a,hdr);assert (h,w,fmt)==(320,1024,0)
 assert a[:start]==b[:start] and a[start+w*h//2:]==b[start+w*h//2:]
 allowed={247,248,249,250,252,253,254,255,256};changes=set();ink=set()
 for i,(v,z) in enumerate(zip(a[start:start+w*h//2],b[start:start+w*h//2])):
  tile,inside=divmod(i,32);ty,tx=divmod(tile,w//8);dy,dx=divmod(inside,4);cell=(ty*8+dy)//32*32+(tx*8+dx*2)//32
  if v!=z:assert cell in allowed;changes.add(cell)
  if z:ink.add(cell)
 assert changes==allowed and allowed|{251,264,268}<=ink
 from font_varliklari import verify as editable_verify
 assert editable_verify(packed,a,b)==len(changes)
 return len(changes)

def program_denetle(xml):
 """RAM yamaları, diskteki main.dol üzerine uygulanınca program_metni.py'nin çıktısını vermeli."""
 import program_metni as pm
 ham=pm.dol_bul();dol,yeni=pm.yamala(ham);sonuc=bytearray(ham)
 for m in xml.findall('./patch/memory'):
  if not m.get('valuefile','').startswith(pm.KLASOR+'/'):continue
  k=dol.dosya(int(m.get('offset'),16));v=(pm.RIIVO/m.get('valuefile')).read_bytes()
  assert ham[k:k+len(v)]==bytes.fromhex(m.get('original'));sonuc[k:k+len(v)]=v
 assert bytes(sonuc)==yeni,'program içi metin yaması güncel değil'

def main():
 with y.CSV.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 assert len(rows)==26;mapping={};source_count=0
 for row in rows:
  assert source_text((y.MSG_KAYNAK/row['FILE']).read_bytes())==re.sub(r'\s+','',row['EN']),row['FILE']
  k=Path(row['FILE']).stem.rsplit('_',1)[0];assert k not in mapping
  # The existing game's ASCII fallback intentionally reduces circumflexes and curly quotes; no unknown symbols are allowed.
  clean=[]
  for ch in row['TR']:
   if ch in y.TR_KOD or ord(ch)<128:clean.append(ch)
   else:assert ch in y.FALLBACK,ch;clean.append(y.FALLBACK[ch])
  mapping[k]=[' '.join(q.split()) for q in ''.join(clean).split('\n\n')];assert len(mapping[k])==2
 src=sorted(y.MSG_KAYNAK.glob('*.msg'));assert len(src)==150;targets=set();maxwidth=words=0;seen={}
 for f in src:
  source_text(f.read_bytes());rel='Stage/Msg/'+f.name;k=f.stem.rsplit('_',1)[0];assert k in mapping
  data=(y.FILES/rel).read_bytes();paras,width,count=msg_text(data);assert paras==mapping[k],rel
  assert k not in seen or seen[k]==data;seen[k]=data;targets.add(rel);maxwidth=max(maxwidth,width);words+=count
 assert set(seen)==set(mapping)
 fonts=independent_font(y.FONT_KAYNAK.read_bytes(),(y.FILES/'Common/Font.tplp').read_bytes());targets.add('Common/Font.tplp')
 xml=ET.parse(y.YAMA/'riivolution/RODP01.xml').getroot();program_denetle(xml);assert xml.find('id').get('game')=='RODP';nodes=xml.findall('./patch/file');env=y.riivolution_xml.disk_envanteri(y.ID6,y.REPO)
 # HOME menüsü ve kayış ekranı dosyaları başka araçlardan gelir; onlar da XML'de olmalı
 assert len(targets)==151 and {'RODP01/files/'+t for t in targets}<={n.get('external') for n in nodes}
 assert all(n.get('disc')==y.riivolution_xml.disc_yolu(n.get('external').removeprefix('RODP01/'),env) for n in nodes)
 assert {'RODP01/files/'+f.relative_to(y.FILES).as_posix() for f in y.FILES.rglob('*') if f.is_file()}=={n.get('external') for n in nodes}
 print(f'HATA 0: {len(src)} source/target CRLF MSG, {len(rows)} bilingual topics, {words} native word/timing tokens, max {maxwidth} columns; {fonts} native glyph cells; {len(targets)} FST targets')
if __name__=='__main__':main()
