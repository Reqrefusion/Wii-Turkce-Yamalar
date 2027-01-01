"""Build compact Riivolution patches for local Eurocom Ice Age 3 GEOM."""
import csv,struct,hashlib,json,xml.etree.ElementTree as ET
from edb_codec import *
from font_native import patch_font,verify_font
from pathlib import Path
from ice_home import build_home
from strap_native import build as build_strap
from strap_codec import BASE as STRAP_BASE, SEC as STRAP_SEC, SEC_SIZE as STRAP_SEC_SIZE, PAD_START as STRAP_PAD_START, PAD_END as STRAP_PAD_END, PAD_SIZE as STRAP_PAD_SIZE, load_source as strap_source
OUT=ROOT/'yama/riivolution'
FONTPAD=856064
SIZE=520794112
SHA={
 (TEXT_OFF,TEXT_SIZE):'5690186512e1d919b83afb246e6cd44bd696e37c43c3b5052c4ffc2e9100c3a5',
 (FONT_OFF,FONT_SIZE):'e176804f1f6a3d2f020ae16071498355044a1057330af3ee14d3361a8c42a8dd',
 (FONT_OFF,FONTPAD):'460fd497a775e20a69fb6b24bd79196b245fb06ade09e2020633d7f155634575',
 (SIZE-2048,2048):'2c66ba3de3a725ded941a24e21dd929edb7e61bf33fea6cbaf76b6cad4acd018'}
def sha(b):return hashlib.sha256(b).hexdigest()
def checked(o,n):
 d=source(o,n);assert sha(d)==SHA[o,n];return d
def put(d,o,v):struct.pack_into('>I',d,o,v)
def align(n,a):return (n+a-1)//a*a
def filelist(d):
 a,size,n,b,pt=struct.unpack_from('>5I',d)
 assert a==7 and size==len(d);base=16+pt;out={}
 for j in range(n):
  off=20+j*28;r=struct.unpack_from('>7I',d,off);p=base+j*4;start=p+u32(d,p);chars=bytearray()
  for k in range(len(d)-start):
   c=(d[start+k]+22-j-k)&255
   if not c:break
   chars.append(c)
  name=chars.decode('latin1').replace('\\','/').rsplit('/',1)[-1]
  assert name not in out;out[name]=(off,r)
 return out
def mapping(d,strict=False):
 src=rows(d);fns=[ROOT/'ceviri/metin.csv'];snapshot={p.name:sha(p.read_bytes()) for p in fns}
 r=[r for p in fns for r in csv.DictReader(p.open(encoding='utf-8-sig',newline=''))]
 assert len(r)==len(src)
 result={};status=collections.Counter()
 for x,y in zip(r,src):
  assert all(x[k]==str(y[k]) for k in ('id','sec','key','occ','EN'))
  en=x['EN'];tr=x['TR']
  assert not strict or tr or not en,('unreviewed',x['id'])
  assert not tr or CTR.findall(tr)==CTR.findall(en),x['id']
  status['translated' if tr and tr!=en else 'reviewed_original' if tr or not en else 'pending']+=1
  result[en]=tr or en
 return result,dict(status),snapshot
def rebuild_text(d,m):
 st,arr=sections(d);out=bytearray(d[:arr[0][2]]);loc={0:arr[0][1]}
 for i,(h,s,e,z) in enumerate(arr[1:],1):
  ns=len(out);loc[i]=ns
  if h>>16 in LANGS and (old:=sec_items(d,s,e)):
   tab=bytearray();pool=bytearray();base=ns+24+16*len(old)
   for j,(key,en,tag) in enumerate(old):
    a=base+len(pool);raw=m[en].encode('utf-16be')+b'\0\0'
    pool.extend(raw);pool.extend(b'\0'*(align(len(pool),4)-len(pool)))
    b=base+len(pool);o=ns+24+j*16
    tab.extend(struct.pack('>IiiI',key,a-o-4,b-o-8,tag))
   ne=align(base+len(pool)+8,32);body=bytearray(d[s:s+24]);put(body,0,ne)
   body.extend(tab);body.extend(pool);body.extend(b'\0'*(ne-ns-len(body)))
  else:
   body=bytearray(d[s:e]);ne=ns+len(body);put(body,0,ne)
  out.extend(body);assert len(out)==ne
  struct.pack_into('>4I',out,st+i*16,h,ns,ne,z)
 rc,_,rr=struct.unpack_from('>hhi',d,0x48);rt=0x4c+rr
 for j in range(rc):
  p=rt+j*16;h,sec,dbg,a,ptr=struct.unpack_from('>IHHII',d,p)
  assert a==arr[sec][1]+16
  put(out,p+8,loc[sec]+16)
 delta=len(out)-len(d)
 for off in (0x14,0x20,0x24):put(out,off,u32(d,off)+delta)
 return bytes(out)
def make(strict=False):
 d=checked(TEXT_OFF,TEXT_SIZE);font=checked(FONT_OFF,FONT_SIZE);fp=checked(FONT_OFF,FONTPAD)
 m,status,snapshot=mapping(d,strict);text=rebuild_text(d,m);nfont=patch_font(font)
 assert len(nfont)<=FONTPAD and fp[:len(font)]==font
 fpart=nfont+fp[len(nfont):]
 tail=checked(SIZE-2048,2048);textpart=tail+text+b'\0'*(align(len(text),2048)-len(text))
 fl=(S/'Filelist.bin').read_bytes();assert sha(fl)=='c9db384c8412fe1b7a4d9b10d08a79cfc700bd720506777be8739b48b3d65491'
 table=filelist(fl);fo,fr=table['hud_font.edb'];to,tr=table['text.edb']
 assert fr[5]==FONT_OFF and fr[0]==FONT_SIZE and tr[5]==TEXT_OFF and tr[0]==u32(d,0x18)
 l=bytearray(fl);put(l,fo,len(nfont));put(l,to+20,SIZE)
 strap_csv_sha=sha((ROOT/'ceviri/strap.csv').read_bytes());strap,strap_stats=build_strap();assert len(strap)==STRAP_SEC_SIZE and sha((ROOT/'ceviri/strap.csv').read_bytes())==strap_csv_sha
 assert table['wiistrap.edb'][1][5]==STRAP_BASE and table['wiistrap.edb'][1][0]==STRAP_SEC
 strap_original=strap_source();strap_patch=strap_original[STRAP_PAD_START:STRAP_SEC]+strap+strap_original[STRAP_SEC+STRAP_SEC_SIZE:STRAP_PAD_END];assert len(strap_patch)==STRAP_PAD_SIZE
 parts={'Filelist.bin':bytes(l),'Filelist.000.font':fpart,'Filelist.000.text':textpart,'Filelist.000.strap':strap_patch}
 assert snapshot=={p.name:sha(p.read_bytes()) for p in [ROOT/'ceviri/metin.csv']},'CSV changed'
 folder=OUT/'RIAP52/files';folder.mkdir(parents=True,exist_ok=True)
 for n,b in parts.items():(folder/n).write_bytes(b)
 homepaths=build_home(OUT)
 xml=ET.Element('wiidisc',{'version':'1'})
 ET.SubElement(xml,'id',{'game':'RIAP','developer':'52'})
 options=ET.SubElement(xml,'options')
 section=ET.SubElement(options,'section',{'name':'Ice Age 3'})
 option=ET.SubElement(section,'option',{'name':'Türkçe','default':'1'})
 choice=ET.SubElement(option,'choice',{'name':'Açık'})
 ET.SubElement(choice,'patch',{'id':'turkce'})
 patch=ET.SubElement(xml,'patch',{'id':'turkce'})
 ET.SubElement(patch,'file',{'disc':'/Filelist.bin','external':'RIAP52/files/Filelist.bin'})
 ET.SubElement(patch,'file',{'disc':'/Filelist.000','external':'RIAP52/files/Filelist.000.font','offset':hex(FONT_OFF),'length':hex(len(fpart)),'resize':'false'})
 ET.SubElement(patch,'file',{'disc':'/Filelist.000','external':'RIAP52/files/Filelist.000.text','offset':hex(SIZE-2048),'length':hex(len(textpart)),'resize':'true'})
 ET.SubElement(patch,'file',{"disc":"/Filelist.000","external":"RIAP52/files/Filelist.000.strap","offset":hex(STRAP_BASE+STRAP_PAD_START),"length":hex(len(strap_patch)),"resize":"false"})
 for path in homepaths:ET.SubElement(patch,'file',{'disc':'/'+path,'external':'RIAP52/files/'+path})
 ET.indent(xml);ET.ElementTree(xml).write(OUT/'RIAP52.xml',encoding='utf-8',xml_declaration=True)
 local=ROOT/'raporlar';local.mkdir(exist_ok=True)
 phys=sum(r['occ'] for r in rows(d) if m[r['EN']]!=r['EN'])
 report={'status':status,'physical_changed':phys,'glyphs':verify_font(font,nfont),'bytes':sum(f.stat().st_size for f in folder.rglob('*') if f.is_file()),'csv_sha':snapshot,'patch_sha':{f.relative_to(folder).as_posix():sha(f.read_bytes()) for f in folder.rglob('*') if f.is_file()},'home':{'prompts':8,'labels':14,'paths':homepaths},'strap':{'screens':2,'tiles':4,'csv_sha':strap_csv_sha,'blocks_by_mip':strap_stats}}
 (local/'yerel_durum.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 print(report)
if __name__=='__main__':
 import sys
 make('--strict' in sys.argv)

