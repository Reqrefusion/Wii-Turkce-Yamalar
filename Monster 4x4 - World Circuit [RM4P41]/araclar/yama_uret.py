#!/usr/bin/env python3
"""Monster 4x4 native dictionary patch; fully offline edited CSV workflow."""
from __future__ import annotations
import argparse,csv,hashlib,re
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RM4P41\kaynak\files\data")
OUT=ROOT/'yama/riivolution'
ID='RM4P41'
ALIAS={'ğ':'ƒ','Ğ':'ˆ','ı':'Š','İ':'‹','ş':'Œ','Ş':'Ž'}
FONT_SHA='97dd84dadea01dc2ba74053156500ceb90c89fb985db3228ef623f3343efd5b4'
PATCH_FONT_SHA='5fa307983130d19a5fa260d419a1e86d037d000cf2c0f5f51ca8516b30a4a483'
CTRL=re.compile(r'%[-+0# .\d]*[sdifuxXc%]|<-|->|\+|\*|×|Ø|\[.*?\]|\{.*?\}')
def sha(b):return hashlib.sha256(b).hexdigest()
def table(name):
 with (ROOT/'ceviri'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def encode_native(s):
 assert not any(c in s for c in ('\r','\n','\0')),repr(s)
 return ''.join(ALIAS.get(c,c) for c in s).encode('cp1252')
def build_dicts(source):
 manifest=table('kaynaklar.csv');rows=table('sozluk.csv')
 assert len(manifest)==16 and len(rows)==2727
 assert {r['path'] for r in manifest}=={f.relative_to(source).as_posix() for f in (source/'others/dict').rglob('*.txt')}
 cursor=0;result={}
 for entry in manifest:
  rel=entry['path'];p=(source/rel).resolve();assert p.is_relative_to(source.resolve())
  data=p.read_bytes();assert sha(data)==entry['sha256'] and len(data)==int(entry['bytes'])
  lines=data.decode('cp1252').splitlines();assert len(lines)==int(entry['rows'])
  out=[]
  for i,line in enumerate(lines):
   r=rows[cursor];cursor+=1;assert r['file']==rel and int(r['line'])==i
   if ' ' not in line:
    assert r['kind']=='literal' and r['id']=='' and r['SRC']==r['TR']==line
    out.append(line.encode('cp1252'));continue
   ident,text=line.split(' ',1)
   assert ident.isdecimal() and r['kind']=='text' and r['id']==ident and r['SRC']==text
   tr=r['TR'];assert bool(tr.strip())==bool(text.strip()) and (text.strip() or tr==text)
   assert CTRL.findall(text)==CTRL.findall(tr),(rel,i,text,tr)
   out.append(ident.encode('ascii')+b' '+encode_native(tr))
  result[rel]=b'\r\n'.join(out)+b'\r\n'
 assert cursor==len(rows)
 return result
def _font_reference(source):
 data=(source/'font2.raw').read_bytes();assert len(data)==65536 and sha(data)==FONT_SHA
 image=Image.frombytes('L',(256,256),data);font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',17)
 for ch,alias in ALIAS.items():
  code=alias.encode('cp1252')[0];row,col=divmod(code-0x20,16);x,y=col*16,row*32
  cell=Image.new('L',(16,32),255);ImageDraw.Draw(cell).text((1,22),ch,font=font,fill=0,anchor='ls');image.paste(cell,(x,y))
 out=image.tobytes();assert sha(out)==PATCH_FONT_SHA
 return out
def font_patch(source):
 from font_work import apply
 return apply(source)

def xml_bytes(paths):
 lines=['<?xml version="1.0" encoding="UTF-8"?>','<wiidisc version="1" root="/riivolution">','  <id game="RM4P" />','  <options>','    <section name="Monster 4x4: World Circuit Türkçe Yama">','      <option name="Türkçe yama" id="tr_yama" default="1">','        <choice name="Açık"><patch id="tr_patch" /></choice>','      </option>','    </section>','  </options>','  <patch id="tr_patch">','    <!-- araclar/yama_uret.py tarafından üretildi -->']
 for r in sorted(paths,key=str.casefold):lines.append(f'    <file disc="/data/{escape(r)}" external="RM4P41/files/data/{escape(r)}" />')
 lines+=['  </patch>','</wiidisc>']
 return ('\r\n'.join(lines)+'\r\n').encode('utf-8')
def write(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists() or p.read_bytes()!=data:p.write_bytes(data)
def build(source=SOURCE):
 source=source.resolve();data=build_dicts(source);data['font2.raw']=font_patch(source)
 target=OUT/ID/'files/data';expected=set(data)
 if target.exists():assert {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}<=expected
 for rel,blob in data.items():
  dst=(target/rel).resolve();assert dst.is_relative_to(target.resolve());write(dst,blob)
 write(OUT/(ID+'.xml'),xml_bytes(data))
 print('Produced',len(data),'files',sum(len(x) for x in data.values()),'bytes; all source control markers matched')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);args=ap.parse_args()
 build(args.source)
if __name__=='__main__':main()
