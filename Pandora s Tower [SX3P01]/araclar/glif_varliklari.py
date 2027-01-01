"""SX3P01 six editable ALFT/ALIG Shift-JIS alias glyph cells; original atlas untouched."""
import argparse,hashlib,io,json,struct
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1];V=G/'varliklar/glifler'
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SX3P01/kaynak/DATA/files/main/font.aft'
PATCH=G/'yama/riivolution/SX3P01/files/main/font.aft'
ROLES={'ğ':('〆',181,22),'Ğ':('〇',182,24),'ı':('々',180,11),'İ':('〒',258,11),'ş':('→',259,18),'Ş':('←',260,22)}
ALIG=720;PIXELS=ALIG+96;WIDTH=256;HEIGHT=18213;CW=30;CH=39;METRICS=0x160
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 f=io.BytesIO();im.save(f,format='PNG',compress_level=9);return f.getvalue()
def structure(b):
 assert b[:4]==b'ALFT' and b[ALIG:ALIG+4]==b'ALIG' and b[ALIG+8:ALIG+16]==b'PAL4RGBA'
 assert struct.unpack_from('<II',b,ALIG+16)==(WIDTH,HEIGHT)
 n=struct.unpack_from('>H',b,12)[0];assert n==56 and 14+6*n+2==METRICS
 ranges=list(struct.iter_unpack('>HHH',b[14:14+6*n]));nw=struct.unpack_from('>H',b,METRICS-2)[0];assert nw==365
 assert all(a<=z for a,z,gid in ranges)
 map_={}
 for a,z,gid in ranges:
  for c in range(a,z+1):assert c not in map_;map_[c]=gid+c-a
 return ranges,map_,nw
def position(gid):
 r,c=divmod(gid,8);return 1+c*CW,r*CH,CW,CH
def offset(x,y):return PIXELS+y*(WIDTH//2)+x//2
def readcell(b,roi):
 x,y,w,h=roi;return bytes(((b[offset(xx,yy)]>>(4 if xx%2==0 else 0))&15)*17 for yy in range(y,y+h) for xx in range(x,x+w))
def manifest(src,dst):
 ranges,m,nw=structure(src);assert structure(dst)==(ranges,m,nw)
 fst=(G.parent/'raporlar/dosya-listeleri/SX3P01.txt').read_text(encoding='utf8').splitlines()
 assert any(x.strip().removeprefix('DATA/files/').removeprefix('./files/')=='main/font.aft' for x in fst)
 im=Image.new('L',(len(ROLES)*(CW+1)-1,CH),0);cells=[]
 for i,(ch,(alias,gid,width)) in enumerate(ROLES.items()):
  code=int.from_bytes(alias.encode('shift_jis'),'big');assert m[code]==gid
  rr=next((a,z,g) for a,z,g in ranges if a<=code<=z)
  aliases=[f'{c:04x}' for c,v in m.items() if v==gid];assert aliases==[f'{code:04x}']
  roi=position(gid);old=readcell(src,roi);new=readcell(dst,roi)
  assert any(new) and old!=new and dst[METRICS+gid]==width
  x=i*(CW+1);im.paste(Image.frombytes('L',(CW,CH),new),(x,0))
  cells.append(dict(character=ch,alias=alias,shift_jis=f'{code:04x}',mapping_range=list(rr),same_gid_codes=aliases,gid=gid,source_width=src[METRICS+gid],target_width=width,metric_offset=METRICS+gid,atlas_xywh=list(roi),sheet_xywh=[x,0,CW,CH],source_native_mask_sha256=sha(old),working_native_mask_sha256=sha(new)))
 return dict(source='main/font.aft',source_sha256=sha(src),source_bytes=len(src),baseline_patch_sha256=sha(dst),native_ranges_sha256=sha(src[14:METRICS-2]),native_range_count=len(ranges),width_count=nw,atlas=[WIDTH,HEIGHT],palette_sha256=sha(src[ALIG+32:PIXELS]),native_encoding='PAL4RGBA, 4-bit linear alpha represented as 0..255 exact multiples of 17',png='glifler_calisma.png',sheet_size=list(im.size),glyphs=cells),im
def apply(src,folder=V):
 folder=Path(folder);m=json.loads((folder/'glif_manifest.json').read_text(encoding='utf8'));assert sha(src)==m['source_sha256'] and len(src)==m['source_bytes']
 ranges,mp,nw=structure(src);assert sha(src[14:METRICS-2])==m['native_ranges_sha256'] and len(ranges)==m['native_range_count'] and nw==m['width_count']
 assert sha(src[ALIG+32:PIXELS])==m['palette_sha256']
 p=folder/m['png'];assert p.resolve().parent==folder.resolve()
 with Image.open(p) as f:assert f.mode=='L' and list(f.size)==m['sheet_size'];im=f.copy()
 b=bytearray(src);allowed={};cells=set();changed=0
 assert len(m['glyphs'])==len(ROLES)
 for c in m['glyphs']:
  role=ROLES[c['character']];alias,gid,width=role
  code=int.from_bytes(alias.encode('shift_jis'),'big');assert mp[code]==gid and f'{code:04x}'==c['shift_jis'] and c['alias']==alias and c['gid']==gid
  assert c['mapping_range']==list(next((a,z,g) for a,z,g in ranges if a<=code<=z))
  assert c['same_gid_codes']==[f'{k:04x}' for k,v in mp.items() if v==gid]==[f'{code:04x}']
  assert c['metric_offset']==METRICS+gid and src[c['metric_offset']]==c['source_width'] and c['target_width']==width
  roi=position(gid);assert c['atlas_xywh']==list(roi) and sha(readcell(src,roi))==c['source_native_mask_sha256']
  sx,sy,w,h=c['sheet_xywh'];assert (w,h)==(CW,CH) and sx>=0 and sy>=0 and sx+w<=im.width and sy+h<=im.height
  raw=im.crop((sx,sy,sx+w,sy+h)).tobytes();assert any(raw) and all(v%17==0 for v in raw)
  changed+=sha(raw)!=c['working_native_mask_sha256']
  x,y,_,_=roi
  for j in range(h):
   for i in range(w):
    assert (sx+i,sy+j) not in cells;cells.add((sx+i,sy+j))
    xx=x+i;yy=y+j;o=offset(xx,yy);shift=4 if xx%2==0 else 0;mask=15<<shift
    assert not allowed.get(o,0)&mask
    allowed[o]=allowed.get(o,0)|mask;b[o]=(b[o]&~mask)|((raw[j*w+i]//17)<<shift)
  b[c['metric_offset']]=width;allowed[c['metric_offset']]=255
  assert readcell(b,roi)==raw
 assert all(im.getpixel((x,y))==0 for y in range(im.height) for x in range(im.width) if (x,y) not in cells),'edited outside glyph cells'
 assert structure(b)==(ranges,mp,nw)
 # Every bit outside the exact source-native editable nibbles and six metric bytes is immutable.
 assert all(not((a^z)&~allowed.get(i,0)) for i,(a,z) in enumerate(zip(src,b)))
 return bytes(b),changed
def export():
 src=SOURCE.read_bytes();dst=PATCH.read_bytes();assert len(src)==len(dst)
 m,im=manifest(src,dst)
 out={'glif_manifest.json':(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf8'),m['png']:png(im)}
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/n).exists() or (V/n).read_bytes()==v for n,v in out.items()),'Existing glyph inputs differ; preserve user edits'
 for n,v in out.items():(V/n).write_bytes(v)
 assert apply(src)[0]==dst
 print('GLIF EXPORT HATA 0: 6 exact ALIG cells')
def check():
 src=SOURCE.read_bytes();dst=PATCH.read_bytes();out,changed=apply(src)
 assert out==dst,'existing patch does not match editable inputs'
 print('GLIF GIRDI HATA 0: 6 source-proven aliases, native width metrics, exact exterior;',changed,'edited cells')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
