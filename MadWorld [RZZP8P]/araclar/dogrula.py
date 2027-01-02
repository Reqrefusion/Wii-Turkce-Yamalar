"""Independent native MadWorld verifier: source records, font pixel preservation, IDPAC other assets, HOME, XML."""
from madworld_codec import *
from native_patch import read_csv,decode_new,control_words
from font_native import template_bank,expand,requested,TURKISH
from home_dogrula import verify_home
from strap_dogrula import verify_strap
from idd_ui_dogrula import verify_idd
from xml.etree import ElementTree as ET
import json,hashlib
ID='RZZP8P';OUT=ROOT/'yama/riivolution'/ID
def verify_mtd_masks(name,source,output,ro,mo,io,co,meta,rn,mn,ii,cn,metan,chars,ss):
 folder=ROOT/'varliklar/mtd_glyphs';plan=json.loads((folder/'font_plan.json').read_text(encoding='utf8'));assert plan['version']==1;f=plan['fonts'][name];sha=lambda b:hashlib.sha256(b).hexdigest()
 assert f['source_sha256']==sha(source) and f['source_size']==list(io.size) and f['output_size']==list(ii.size) and f['source_glyph_count']==len(ro) and f['source_indices_sha256']==sha(io.tobytes())
 def rawpal(d,info):
  t,h,p,o,pal,end=info;n,_,fmt,pp=struct.unpack_from('>HHII',d,t+p);assert (n,fmt)==(16,0);return d[t+pp:t+pp+32]
 raw=rawpal(source,meta);assert raw==rawpal(output,metan)==bytes.fromhex(f['palette_hex']);assert f['mask']==name+'.png' and len(f['glyphs'])==len(rn)-len(ro)
 with Image.open(folder/f['mask']) as png:
  assert png.format=='PNG' and png.mode=='P' and list(png.size)==f['mask_size'] and png.getpalette()[:48]==[v for i in range(16) for v in [raw[2*i+1]]*3] and bytes(png.info['transparency'])[:16]==raw[::2]
  its=ii.crop((0,io.height,ii.width,ii.height));assert png.tobytes()==its.tobytes();seen=set()
  for g,j in zip(f['glyphs'],range(len(ro),len(rn))):
   assert (g['gid'],g['style'],g['char'])==(j,ss[j],chars[j]) and g['roi']==list(cn[j][2]);u=12+20*len(rn)+12+12*j;assert output[12+20*j:12+20*(j+1)].hex()==g['uv_record_hex'] and output[u:u+12].hex()==g['metric_record_hex'];x,y,X,Y=g['roi'];assert y>=io.height and 0<=x<X<=png.width and Y-io.height<=png.height
   for yy in range(y-io.height,Y-io.height):
    for xx in range(x,X):assert (xx,yy) not in seen and png.getpixel((xx,yy))<16;seen.add((xx,yy))
  assert all(not png.getpixel((x,y)) or (x,y) in seen for y in range(png.height) for x in range(png.width))
 return len(f['glyphs'])

def main():
 rr=read_csv();bank=template_bank()
 targets=set();counts={'unique':len(rr),'filled':sum(bool(r['TR']) for r in rr),'translated':0,'fonts':0,'glyphs':0,'physical':0,'idd':0}
 for name,ms,mt,db,fb,parts in packs():
  src=msd(db);rs={int(r['row']):r for r in rr if r['pack']==name and r['TR'] and r['TR']!=r['EN']}
  if not rs:continue
  msrel=ms.relative_to(SOURCE).as_posix();mtrel=mt.relative_to(SOURCE).as_posix();targets.add(msrel)
  if parts is None:
   newdb=(OUT/msrel).read_bytes()
   newfb=(OUT/mtrel).read_bytes() if (OUT/mtrel).is_file() else fb
   if newfb!=fb:targets.add(mtrel)
  else:
   original=ms.read_bytes();out=(OUT/msrel).read_bytes();q=idpac(out)
   assert [x[0] for x in q]==[x[0] for x in parts]
   assert original[:32]==out[:32]
   pd={t:out[a:z] for t,a,z in q}
   newdb=pd[b'MSD\0'];newfb=pd[b'MTD\0']
   for (t,a,z),(tt,A,Z) in zip(parts,q):
    assert t==tt and original[a-32:a-28]==out[A-32:A-28] and original[a-24:a]==out[A-24:A]
    if t not in (b'MSD\0',b'MTD\0'):assert original[a:z]==out[A:Z];counts['idd']+=t==b'IDD\0'
  # Derive glyph codebook from translation requirements; verify actual generated font independently.
  wantfb,chars,ss,lookup=expand(name,fb,[r['TR'] for r in rs.values()],bank)
  assert newfb==wantfb
  ro,mo,io,co,meta=mtd(fb);rn,mn,ii,cn,metan=mtd(newfb);oldn=len(ro);n=len(rn)
  assert n==len(chars)==len(ss) and rn[:oldn]==[(a,b,u,v*io.height/ii.height,U,V*io.height/ii.height) for a,b,u,v,U,V in ro]
  assert mn[:oldn]==mo and metan[4]==meta[4] and ii.crop((0,0,io.width,io.height)).tobytes()==io.tobytes()
  for j in range(oldn):assert co[j][2]==cn[j][2] and co[j][1].tobytes()==cn[j][1].tobytes()
  for j in range(oldn,n):assert cn[j][1].getbbox()
  if n>oldn:assert verify_mtd_masks(name,fb,newfb,ro,mo,io,co,meta,rn,mn,ii,cn,metan,chars,ss)==n-oldn
  for st in {s for r in rs.values() for s,c in requested(r['TR'])}:assert all((st,ch) in lookup for ch in TURKISH)
  counts['fonts']+=newfb!=fb;counts['glyphs']+=n-oldn
  dst=msd(newdb);assert len(dst)==len(src)
  for j,((k,q),(K,Q)) in enumerate(zip(src,dst)):
   assert k==K
   if j not in rs:assert q==Q;continue
   r=rs[j];assert control_words(q,oldn)==control_words(Q,n)
   assert decode_new(Q,chars,ss)==r['TR'] and CTR.findall(r['EN'])==CTR.findall(r['TR'])
   counts['translated']+=1;counts['physical']+=1
 homepaths=['files/hbm/HomeButton2/home.csv','files/hbm/HomeButton2/home_nosave.csv','files/hbm/HomeButton2/homeBtn_ENG.arc']
 home={'/'+rel:(OUT/rel).read_bytes() for rel in homepaths};hs=verify_home(ROOT,SOURCE,home);targets.update(homepaths)
 targets.update(verify_strap(ROOT,SOURCE,OUT))
 targets.update(verify_idd(ROOT,SOURCE,OUT))
 assert (OUT/'files/etc/core_us.idd').stat().st_size==3050208;targets.add('files/etc/core_us.idd')  # atlas_kutu.py
 actual={p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
 # hud_yazi.py ve menu_yazi.py: dosya içine parça (disk yolu, parça, konum, boy)
 PARCALAR=[('etc/core2_us.dat','files/etc/core2_us_hud.bin',0x589840,0x100000),
           ('subscr/subscr000_us.idd','files/subscr/subscr000_us_menu.bin',0x14a0,0x80000),
           # caseE_yazi.py (konum yamalı dosyaya göre)
           ('caseE/idpac_ce00_us.dat','files/caseE/idpac_ce00_us_t0.bin',0x492a0,0x9fae0),
           ('caseE/idpac_ce01_us.dat','files/caseE/idpac_ce01_us_t0.bin',0x21240,0xef4c0),
           ('caseE/idpac_ce01_us.dat','files/caseE/idpac_ce01_us_t1.bin',0x17fc60,0x94200),
           ('caseE/idpac_ce01_us.dat','files/caseE/idpac_ce01_us_t2.bin',0x215740,0x44b80),
           ('caseE/idpac_ce02_us.dat','files/caseE/idpac_ce02_us_t0.bin',0x12e0,0xab7e0),
           ('caseE/idpac_ce03_us.dat','files/caseE/idpac_ce03_us_t0.bin',0x5f6e0,0x41c0),
           ('etc/core_us.idd','files/etc/core_us_t2.bin',0x10fea0,0xea40)]
 targets.add('files/subscr/nl_us.idd')  # menu_yazi.py
 assert (OUT/'files/subscr/nl_us.idd').stat().st_size==993344
 assert targets|{p[1] for p in PARCALAR}==actual
 xml=ET.parse(ROOT/'yama/riivolution'/f'{ID}.xml');assert xml.getroot().find('id').get('game')==ID[:4]
 entries=xml.findall('.//patch/file')
 parca=[e for e in entries if e.get('offset')];entries=[e for e in entries if not e.get('offset')]
 assert [(e.get('disc'),e.get('external'),int(e.get('offset'),16),int(e.get('length'),16)) for e in parca]==[('/'+d,ID+'/'+f,o,n) for d,f,o,n in PARCALAR]
 assert all((OUT/f).stat().st_size==n for _,f,_,n in PARCALAR)
 assert all(e.get('resize')=='false' for e in parca)  # yoksa dosya parçanın sonundan kesilir
 assert {(e.attrib['disc'],e.attrib['external']) for e in entries}=={('/'+r.removeprefix('files/'),ID+'/'+r) for r in targets}
 assert len(entries)==len(targets)
 print('HATA 0',counts,'HOME',hs,'files',len(targets),'bytes',sum((OUT/r).stat().st_size for r in targets))
if __name__=='__main__':main()

