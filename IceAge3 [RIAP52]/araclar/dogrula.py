"""Independent structural/byte validation of RIAP52 native patch."""
from edb_codec import *
from font_native import verify_font,table,FACES
from yama_uret import checked,SHA,FONTPAD,SIZE,sha,filelist,mapping,align
import json,xml.etree.ElementTree as ET
from ice_home import validate_home
from strap_dogrula import verify as verify_strap
from strap_codec import BASE as STRAP_BASE, SEC as STRAP_SEC, SEC_SIZE as STRAP_SEC_SIZE, PAD_START as STRAP_PAD_START, PAD_END as STRAP_PAD_END, PAD_SIZE as STRAP_PAD_SIZE, load_source as strap_source
def assert_fst():
 d=(S.parent/'sys/fst.bin').read_bytes()
 assert sha(d)=='ae4c373d237ba4d1a8c8c54fd5efed8dc0c3eb21bbba0448e244d0345d1106b2'
 n=u32(d,8);pool=d[12*n:];names={}
 for i in range(1,n):
  a,b,c=struct.unpack_from('>3I',d,i*12)
  if not a>>24:names[pool[a&0xffffff:].split(b'\0')[0].decode('ascii')]=c
 assert names['Filelist.000']==SIZE and names['Filelist.bin']==27264
def verify_text(old,new,m):
 ot,oa=sections(old);nt,na=sections(new);assert ot==nt and len(oa)==len(na)
 assert u32(new,0x18)==u32(old,0x18) and u32(new,0x14)==len(new)
 allowed=set()
 for off in (0x14,0x20,0x24):
  assert u32(new,off)==u32(old,off)+len(new)-len(old)
  allowed.update(range(off,off+4))
 changed=0
 for i,(a,b) in enumerate(zip(oa,na)):
  h,s,e,z=a;H,S,E,Z=b
  assert h==H and z==Z
  allowed.update(range(ot+i*16+4,ot+i*16+12))
  if i==0:
   assert s==S and e==E
   continue
  o=sec_items(old,s,e);p=sec_items(new,S,E)
  assert len(o)==len(p)
  if h>>16 in LANGS:
   assert [(k,m[t],tag) for k,t,tag in o]==p
   assert all(re.findall(r'\\+[nrt]',t)==re.findall(r'\\+[nrt]',T) and CTR.findall(t)==CTR.findall(T) for (_,t,_),(_,T,_) in zip(o,p)), 'native control sequence changed'
   changed+=sum(a[1]!=b[1] for a,b in zip(o,p))
   assert old[s+4:s+24]==new[S+4:S+24]
  else:
   assert old[s+4:e]==new[S+4:E] and o==p
 rc,_,rr=struct.unpack_from('>hhi',old,0x48);rt=0x4c+rr
 for j in range(rc):
  p=rt+j*16;h,sec,dbg,a,ptr=struct.unpack_from('>IHHII',old,p)
  H,Sec,Dbg,A,Ptr=struct.unpack_from('>IHHII',new,p)
  assert (h,sec,dbg,ptr)==(H,Sec,Dbg,Ptr) and a==oa[sec][1]+16 and A==na[sec][1]+16
  allowed.update(range(p+8,p+12))
 assert all(x==y or i in allowed for i,(x,y) in enumerate(zip(old[:oa[0][2]],new[:na[0][2]])))
 return changed
def main():
 assert_fst()
 old=checked(TEXT_OFF,TEXT_SIZE);font=checked(FONT_OFF,FONT_SIZE);fp=checked(FONT_OFF,FONTPAD)
 m,status,snapshot=mapping(old)
 folder=ROOT/'yama/riivolution/RIAP52/files'
 fl=(S/'Filelist.bin').read_bytes();newfl=(folder/'Filelist.bin').read_bytes()
 tab=filelist(fl);ntab=filelist(newfl)
 assert tab.keys()==ntab.keys()
 fo,fr=tab['hud_font.edb'];to,tr=tab['text.edb']
 assert ntab['text.edb'][1][5]==SIZE and ntab['hud_font.edb'][1][0]==FONT_SIZE+288
 allowed=set(range(fo,fo+4))|set(range(to+20,to+24))
 assert len(fl)==len(newfl) and all(a==b or i in allowed for i,(a,b) in enumerate(zip(fl,newfl)))
 f=(folder/'Filelist.000.font').read_bytes();t=(folder/'Filelist.000.text').read_bytes()
 assert len(f)==FONTPAD and f[FONT_SIZE+288:]==fp[FONT_SIZE+288:]
 glyphs=verify_font(font,f[:FONT_SIZE+288])
 cp=set.intersection(*[set(table(f[:FONT_SIZE+288],base)) for base,atlas in FACES])
 assert all(ord(c) in cp for tr in m.values() for c in CTR.sub('',tr)), 'missing glyph'
 assert t[:2048]==checked(SIZE-2048,2048)
 n=u32(t[2048:],0x14);new=t[2048:2048+n]
 assert len(t)==2048+align(n,2048) and not any(t[2048+n:])
 changed=verify_text(old,new,m)
 xml=ET.parse(ROOT/'yama/riivolution/RIAP52.xml').getroot()
 entries=xml.findall('./patch/file')
 assert [x.attrib for x in entries[:4]]==[
 {'disc':'/Filelist.bin','external':'RIAP52/files/Filelist.bin'},
 {'disc':'/Filelist.000','external':'RIAP52/files/Filelist.000.font','offset':hex(FONT_OFF),'length':hex(len(f)),'resize':'false'},
 {'disc':'/Filelist.000','external':'RIAP52/files/Filelist.000.text','offset':hex(SIZE-2048),'length':hex(len(t)),'resize':'true'},
 {'disc':'/Filelist.000','external':'RIAP52/files/Filelist.000.strap','offset':hex(STRAP_BASE+STRAP_PAD_START),'length':hex(STRAP_PAD_SIZE),'resize':'false'}]
 assert tab['wiistrap.edb'][1][5]==STRAP_BASE and tab['wiistrap.edb'][1][0]==STRAP_SEC
 strap=(folder/'Filelist.000.strap').read_bytes();src=strap_source();start=STRAP_SEC-STRAP_PAD_START;end=start+STRAP_SEC_SIZE
 assert len(strap)==STRAP_PAD_SIZE and strap[:start]==src[STRAP_PAD_START:STRAP_SEC] and strap[end:]==src[STRAP_SEC+STRAP_SEC_SIZE:STRAP_PAD_END]
 strap_stats=verify_strap(strap[start:end])
 homenodes={x.attrib['disc']:x.attrib['external'] for x in entries[4:]}
 assert len(entries)==7 and all(set(x.attrib)=={'disc','external'} for x in entries[4:])
 validate_home(ROOT/'yama/riivolution',homenodes)
 report=json.loads((ROOT/'raporlar/yerel_durum.json').read_text(encoding='utf-8'))
 assert report['csv_sha']==snapshot and report['status']==status and report['physical_changed']==changed and report['glyphs']==glyphs
 assert report['strap']=={'screens':2,'tiles':4,'csv_sha':sha((ROOT/'ceviri/strap.csv').read_bytes()),'blocks_by_mip':{str(k):v for k,v in strap_stats.items()}}
 assert report['patch_sha']=={p.relative_to(folder).as_posix():sha(p.read_bytes()) for p in folder.rglob('*') if p.is_file()}
 print('HATA 0',status,'physical changed',changed,'glyphs',glyphs,'bytes',sum(p.stat().st_size for p in folder.rglob('*') if p.is_file()))
if __name__=='__main__':main()

