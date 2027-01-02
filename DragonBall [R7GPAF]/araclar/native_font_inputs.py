"""Editable 4-level fill masks for the added IA4 RFNA glyphs (outline is derived), with provenance."""
import hashlib,json,os,struct
from functools import lru_cache
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/native_font_inputs'
BASE={'ğ':'g','Ğ':'G','ı':'i','İ':'I','ş':'s','Ş':'S','i':'i'}
DONORS={'ş':['c','ç'],'Ş':['C','Ç'],'İ':['i'],'i':['i'],'ı':['i'],'ğ':['g'],'Ğ':['G']}
RECIPE={'ğ':'breve from source g geometry','Ğ':'breve from source G geometry','ı':'source dotless i','İ':'source I plus dot recipe','ş':'source s plus source cedilla c/ç','Ş':'source S plus source cedilla C/Ç','i':'source dotless i plus dot recipe'}
def sha(b):return hashlib.sha256(b).hexdigest()
def crop(raw,w,roi):
 x0,y0,cw,ch=roi
 return bytes(raw[((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8] for y in range(y0,y0+ch) for x in range(x0,x0+cw))
def roi(gid,rows,cols,cw,ch):
 page,rem=divmod(gid,rows*cols)
 return page,[1+(rem%rows)*(cw+1),1+(rem//rows)*(ch+1),cw,ch]
@lru_cache(maxsize=1)
def plan():
 m=json.loads((DIR/'manifest.json').read_text('utf-8'));assert m['title']=='R7GPAF' and set(m['glyphs'])==set(BASE);return m
def read_mask(r):
 p=DIR/r['png'];assert p.resolve().is_relative_to(DIR.resolve())
 with Image.open(p) as im:
  assert im.mode=='L' and list(im.size)==r['target_roi'][2:]
  b=im.tobytes()
 assert set(b)<=set([0,85,170,255]) and sum(v!=0 for v in b)>10,'4-level fill mask must remain nonblank'
 return b
def editable(f,cm,tr,gid,generated):
 if os.environ.get('R7GPAF_FONT_MODE')=='generated':return generated
 m=plan();r=m['glyphs'][tr]
 assert m['source_sha256']==sha(f.b) and m['geometry']==[f.rows,f.cols,f.cw,f.ch,f.w,f.h] and m['source_pages']==f.sheets
 pg,rect=roi(gid,f.rows,f.cols,f.cw,f.ch)
 assert r['gid']==gid and r['target_page']==pg and r['target_roi']==rect
 assert r['base_source']['gid']==cm[ord(BASE[tr])] and sha(generated)==r['baseline_pixels_sha256']
 return read_mask(r)
def source_metadata(font,cm,ch):
 gid=cm[ord(ch)];page,rect=roi(gid,font.rows,font.cols,font.cw,font.ch);raw=font.sheet_ac(page)
 met=font.b[font.cwdh+16+gid*3:font.cwdh+16+gid*3+3];assert len(met)==3
 return dict(codepoint=f'U+{ord(ch):04X}',gid=gid,page=page,roi=rect,cwdh_metric_hex=met.hex(),source_pixels_sha256=sha(crop(raw,font.w,rect)),compressed_page_sha256=sha(font.raw[page]))
def export():
 import yama_uret as y
 a=y.FONT.read_bytes();b=(ROOT/'yama/riivolution/R7GPAF/files/B_ENG/Font/Resident.brfna').read_bytes()
 f=y.RFNA(a);g=y.RFNA(b);cm0=y.BK.cmap_oku(a,f.bl);cm=y.BK.cmap_oku(b,g.bl)
 assert g.sheets==f.sheets+1 and f.raw==g.raw[:f.sheets]
 DIR.mkdir(parents=True,exist_ok=True);glyphs={};raw=g.sheet_ac(f.sheets)
 for tr,base in BASE.items():
  gid=cm[ord(tr)];page,rect=roi(gid,g.rows,g.cols,g.cw,g.ch);assert page==f.sheets
  cell=crop(raw,g.w,rect);px=bytes((v&15)*17 for v in cell);assert y.ia4_hucre(px,g.cw)==cell;png=f'U{ord(tr):04X}.png';im=Image.frombytes('L',(g.cw,g.ch),px);im.save(DIR/png)
  met=b[g.cwdh+16+gid*3:g.cwdh+16+gid*3+3]
  r=dict(codepoint=f'U+{ord(tr):04X}',gid=gid,target_page=page,target_roi=rect,cwdh_metric_hex=met.hex(),base_source=source_metadata(f,cm0,base),donor_sources=[source_metadata(f,cm0,c) for c in DONORS[tr]],recipe=RECIPE[tr],png=png,baseline_pixels_sha256=sha(px),baseline_png_sha256=sha((DIR/png).read_bytes()))
  assert read_mask(r)==px;glyphs[tr]=r
 m=dict(title='R7GPAF',source_sha256=sha(a),baseline_font_sha256=sha(b),source_pages=f.sheets,geometry=[f.rows,f.cols,f.cw,f.ch,f.w,f.h],format='GX IA4: 4-level fill, outline = 3x3 dilation',source_compressed_page_sha256=[sha(c) for c in f.raw],baseline_new_page_sha256=sha(raw),glyphs=glyphs)
 (DIR/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('EXPORTED 7 native editable glyph masks')
def verify(fs,fd,cm0,cm,decs,huff_ac):
 """Independent verifier calls with its own Huffman decoder and CMAP maps."""
 import brfnt_kapsama as BK
 m=plan();assert m['source_sha256']==sha(fs)
 def layout(b):
  bl=BK.bloklar(b);t=next(o for k,o,s in bl if k=='TGLP');cw,ch=b[t+8:t+10];n=struct.unpack_from('>H',b,t+16)[0];rows,cols,w,h=struct.unpack_from('>4H',b,t+20);size=struct.unpack_from('>I',b,t+12)[0];p=struct.unpack_from('>I',b,t+28)[0];c=[]
  for j in range(n):
   length=struct.unpack_from('>I',b,p)[0];c.append(b[p:p+4+length]);p+=4+length
  assert p==t+struct.unpack_from('>I',b,t+4)[0]
  cwdh=next(o for k,o,s in bl if k=='CWDH')
  return [rows,cols,cw,ch,w,h],size,c,cwdh
 geo,size,old,o_met=layout(fs);newgeo,newsize,new,n_met=layout(fd)
 assert geo==newgeo==m['geometry'] and size==newsize and len(old)==m['source_pages'] and new[:len(old)]==old
 assert [sha(c) for c in old]==m['source_compressed_page_sha256']
 rows,cols,cw,ch,w,h=geo;old_dec=[huff_ac(c[4:],size) for c in old];used=set()
 def source_proof(char):
  gid=cm0[ord(char)];page,rect=roi(gid,rows,cols,cw,ch);met=fs[o_met+16+3*gid:o_met+16+3*gid+3]
  return dict(codepoint=f'U+{ord(char):04X}',gid=gid,page=page,roi=rect,cwdh_metric_hex=met.hex(),source_pixels_sha256=sha(crop(old_dec[page],w,rect)),compressed_page_sha256=sha(old[page]))
 for tr,r in m['glyphs'].items():
  gid=cm[ord(tr)];page,rect=roi(gid,rows,cols,cw,ch);assert gid==r['gid'] and page==r['target_page']==len(old) and rect==r['target_roi']
  assert r['base_source']==source_proof(BASE[tr]) and r['donor_sources']==[source_proof(x) for x in DONORS[tr]]
  metric=fd[n_met+16+3*gid:n_met+16+3*gid+3].hex();assert metric==r['cwdh_metric_hex']==r['base_source']['cwdh_metric_hex']
  got=crop(decs[page],w,rect)
  fill=bytes((v&15)*17 for v in got)
  if os.environ.get('R7GPAF_FONT_MODE')=='generated':assert sha(fill)==r['baseline_pixels_sha256']
  else:
   import yama_uret as y;assert got==y.ia4_hucre(read_mask(r),cw)
  x,y,gw,gh=rect;pix={(xx,yy) for yy in range(y,y+gh) for xx in range(x,x+gw)};assert not used&pix;used|=pix
 assert all(decs[-1][((y//4)*(w//8)+x//8)*32+(y%4)*8+x%8]==0 for y in range(h) for x in range(w) if (x,y) not in used)
 print('EDITABLE RFNA HATA 0: 7 crop masks, source metrics and native Huffman page verified')
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--export',action='store_true');a=p.parse_args()
 if a.export:export()
 else:
  import yama_uret as y
  a=y.FONT.read_bytes();b=(ROOT/'yama/riivolution/R7GPAF/files/B_ENG/Font/Resident.brfna').read_bytes();f=y.RFNA(a);g=y.RFNA(b)
  verify(a,b,y.BK.cmap_oku(a,f.bl),y.BK.cmap_oku(b,g.bl),[g.sheet_ac(i) for i in range(g.sheets)],y.huff_ac)
