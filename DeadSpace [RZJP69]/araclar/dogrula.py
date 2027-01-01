"""Independent byte-level verification of the RZJP69 localized archive."""
from pathlib import Path
import os,struct,csv,re,hashlib,xml.etree.ElementTree as ET,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(os.environ['LOCALAPPDATA'])/'Temp/opencode/wii/RZJP69/kaynak/DATA/files'
PATCH=ROOT/'yama/riivolution'
TOKENS=re.compile(r'\((?:SELECT|BACK|Back|DPAD|A|B|C|Z|TWO|ONE|PLUS|MINUS|CS|AB|CONTEXT|P2|MISSINGPAD|MV24|mc[A-Za-z0-9]+)\)|%(?:[0-9]+\$)?[-+#0]*\d*(?:\.\d+)?[a-zA-Z%]|\\n|▫|[\r\n]|[\ue000-\uf8ff]')
def four(b,p):return int.from_bytes(b[p:p+4],'big')
def two(b,p):return int.from_bytes(b[p:p+2],'big')
def native(blob):
 if blob[:4]!=b'GEOM' or not 24<=four(blob,20)<=len(blob):
  raise ValueError("GEOM başlık veya uzunluk hatası")
 return blob[:four(blob,20)]
def parse(blob):
 assert len(blob)==four(blob,20)
 count=two(blob,64);base=68+four(blob,68)
 out={};pool={}
 refs=two(blob,72);rp=76+four(blob,76)
 old=0
 for i in range(count):
  p=base+16*i;id,lo,hi,z=[four(blob,p+4*j) for j in range(4)]
  assert four(blob,lo)==hi and not z and (i==0 or lo==old)
  old=hi
  if not i:continue
  n=four(blob,lo+20);rows=[];last=lo+24+n*16
  for j in range(n):
   a=lo+24+j*16;begin=a+4+int.from_bytes(blob[a+4:a+8],'big',signed=True);end=a+8+int.from_bytes(blob[a+8:a+12],'big',signed=True)
   assert begin>=last and end<=hi and end>begin and begin%4==end%4==0
   val=blob[begin:end].decode('utf-16-be');assert '\0' in val
   val,tail=val.split('\0',1);assert not tail.strip('\0')
   rows.append((four(blob,a),val,four(blob,a+12)));last=end
  assert not any(blob[last:hi])
  if id in out:raise ValueError(f"Yinelenen GEOM bölümü {id:#x}")
  out[id]=(lo,hi,rows);pool[i]=(lo,last)
 assert old==len(blob)
 assert refs==2*len(pool)
 for i in range(refs):
  p=rp+i*16;sec=two(blob,p+4);pos=four(blob,p+8);assert sec in pool
  lo,end=pool[sec];assert pos in (lo+16,end)
 return out
def fonts(src,new):
 delta=len(new)-len(src);assert delta==160
 def glyphs(blob,shift):
  b=0xc84;ans={}
  for page in (0,1,32,33,37):
   pp=b+4+page*4;a=pp+four(blob,pp)
   for k in range(256):
    ptr=a+k*4;r=four(blob,ptr)
    if not r:continue
    rec=ptr+r;u,v,u2,v2,w,h,z=struct.unpack_from('>4fHHI',blob,rec)
    x=round(u*511);y=round(v*127);assert x>=0 and y>=0 and x+w<=512 and y+h<=128
    pix=bytes(blob[0x2e140+shift+((yy//4)*128+xx//4)*32+((yy%4)*4+xx%4)*2] for yy in range(y,y+h) for xx in range(x,x+w))
    ans[chr(page*256+k)]=(blob[rec:rec+24],pix)
  return ans
 a,b=glyphs(src,0),glyphs(new,delta)
 assert all(b[c]==v for c,v in a.items())
 assert set(b)-set(a)==set('ĞğİıŞş')
 assert all(any(b[c][1]) for c in 'çÇğĞıİöÖşŞüÜ')
 assert new[0x2e100+delta:0x2e140+delta]==src[0x2e100:0x2e140]
 # Independently compare exact native IA8 ROI pixels and preserve all other atlas bytes.
 sha=lambda v:hashlib.sha256(v).hexdigest();assets=ROOT/'varliklar/geom_font';plan=json.loads((assets/'font_plan.json').read_text(encoding='utf8'))
 assert plan['version']==1 and plan['source_sha256']==sha(src) and plan['delta']==delta
 oldatlas=src[0x2e140:0x2e140+512*128*2];newatlas=new[0x2e140+delta:0x2e140+delta+512*128*2]
 assert len(oldatlas)==len(newatlas)==512*128*2 and sha(oldatlas)==plan['source_atlas_sha256'];allowed=set()
 def location(raw,ch):
  cp=ord(ch);p=0xc84+4+4*(cp>>8);q=p+four(raw,p)+4*(cp&255);o=q+four(raw,q);return o,raw[o:o+24]
 def roi(record):
  u,v,U,V,w,h,z=struct.unpack('>4fHHI',record);return [round(u*511),round(v*127),w,h]
 def ix(x,y):return ((y//4)*128+x//4)*32+((y%4)*4+x%4)*2
 def pixels(a,r):
  x,y,w,h=r;return b''.join(a[ix(xx,yy):ix(xx,yy)+2] for yy in range(y,y+h) for xx in range(x,x+w))
 assert [(g['char'],g['donor']) for g in plan['glyphs']]==list(zip('ĞğİıŞş','GgIiSs'))
 assert {p.name for p in assets.glob('*.png')}=={g['mask'] for g in plan['glyphs']}
 for g in plan['glyphs']:
  sp,sr=location(src,g['donor']);tp,tr=location(new,g['char']);assert sp==g['source_record_offset'] and tp==g['target_record_offset'] and sr.hex()==g['source_record_hex'] and tr.hex()==g['target_record_hex']
  r=roi(tr);assert roi(sr)==g['source_roi'] and r==g['target_roi'] and sha(pixels(oldatlas,g['source_roi']))==g['source_crop_sha256'] and sha(pixels(oldatlas,r))==g['source_blank_roi_sha256']
  x,y,w,h=r;assert g['mask']==f"{ord(g['char']):04x}.png" and pixels(oldatlas,r)==bytes([0,128])*(w*h)
  with Image.open(assets/g['mask']) as im:
   assert im.format=='PNG' and im.mode=='L' and im.size==(w,h) and any(im.tobytes())
   for yy in range(y,y+h):
    for xx in range(x,x+w):
     k=ix(xx,yy);assert k not in allowed and newatlas[k]==im.getpixel((xx-x,yy-y));allowed.add(k)
 assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(oldatlas,newatlas)))
 print('GEOM editable IA8 alpha masks:',len(plan['glyphs']),'native source+target ROI and untouched intensity/atlas exact')
 print('font original glyphs',len(a),'added',len(b)-len(a),'Turkish 12/12')
 return set(b)
def verify(lst,font,text,src_list,src_font,src_text,eof,tail):
 assert len(lst)==len(src_list)
 assert len(font)==364544 and len(text)%2048==0
 with (SOURCE/'Filelist.000').open('rb') as original:
  original.seek(262144+len(native(font)));assert original.read(len(font)-len(native(font)))==font[len(native(font)):]
 off_font,off_text=20+2*28,20+13*28
 permitted=set(range(off_font,off_font+4))|set(range(off_text+20,off_text+24))
 assert all(x==y or i in permitted for i,(x,y) in enumerate(zip(lst,src_list)))
 assert four(lst,off_font)==len(native(font));assert four(lst,off_text+20)==eof
 assert text[:2048]==tail
 newtxt=native(text[2048:]);newfont=native(font)
 assert not any(text[2048+len(newtxt):])
 old=parse(src_text);new=parse(newtxt);assert old.keys()==new.keys()
 assert four(src_text,24)==four(newtxt,24)
 count=two(src_text,72);rp=76+four(src_text,76)
 assert (count,rp)==(two(newtxt,72),76+four(newtxt,76))
 for i in range(count):
  p=rp+i*16;assert src_text[p:p+8]==newtxt[p:p+8] and src_text[p+12:p+16]==newtxt[p+12:p+16]
 rows=list(csv.DictReader((ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='')))
 m={(int(r['BOLUM'],16),int(r['SIRA'])):(int(r['HASH'],16),r['EN'],r['TR']) for r in rows}
 n=0;other=0
 for id,(lo,hi,oldrows) in old.items():
  nl,nh,newrows=new[id];assert len(oldrows)==len(newrows)
  if id>>16 not in (0x0801,0x0803):
   assert src_text[lo+4:hi]==newtxt[nl+4:nh];other+=len(oldrows);continue
  for j,(a,b) in enumerate(zip(oldrows,newrows)):
   h,en,tr=m[(id&65535,j)]
   assert a==(h,en,a[2]);assert b==(h,tr,a[2])
   assert TOKENS.findall(en)==TOKENS.findall(tr)
   n+=1
 assert n==2*len(rows)
 chars=fonts(src_font,newfont)
 # Native font has additional separate font families; report remaining codepoints
 missing=sorted({c for _,_,tr in m.values() for c in tr if ord(c)>=32 and c not in chars})
 print('font absent codepoints used in TR:',[(c,hex(ord(c))) for c in missing])
 assert not missing
 print('English slots',n,'untouched other-language slots',other)
def main():
 with (SOURCE/'Filelist.000').open('rb') as f:
  f.seek(262144);sf=f.read(363552)
  f.seek(31447040);st=f.read(3621952)
  f.seek(-2048,2);tail=f.read(2048);eof=f.tell()
 folder=PATCH/'RZJP69/files'
 lst,font,text=[(folder/n).read_bytes() for n in ('Filelist.bin','Filelist.000.font','Filelist.000.text')]
 xml=ET.parse(PATCH/'RZJP69.xml').getroot()
 files=xml.findall('./patch/file');assert len(files)==3
 assert files[0].attrib=={'disc':'/Filelist.bin','external':'RZJP69/files/Filelist.bin'}
 assert files[1].attrib=={'disc':'/Filelist.000','external':'RZJP69/files/Filelist.000.font','offset':hex(262144),'length':hex(len(font)),'resize':'false'}
 assert files[2].attrib=={'disc':'/Filelist.000','external':'RZJP69/files/Filelist.000.text','offset':hex(eof-2048),'length':hex(len(text)),'resize':'true'}
 verify(lst,font,text,(SOURCE/'Filelist.bin').read_bytes(),sf,st,eof,tail)
 print('HATA0')
if __name__=='__main__':main()
