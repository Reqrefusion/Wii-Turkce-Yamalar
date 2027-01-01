"""RQNPWR native CI8 and HOME I4 editable source-proven glyph inputs."""
import argparse,hashlib,io,json,struct,xml.etree.ElementTree as ET,zlib
from pathlib import Path
from PIL import Image
import yama_uret as y
import home_menu as hm
import home_dogrula as hd
G=Path(__file__).resolve().parents[1];V=G/'varliklar/glifler'
OUT=G/'yama/riivolution'
TARGETS='ĞğİıŞş';BASES='GgIiSs';DONORS={'ui':'ÂåÏðÕý','subtitle':'ÂåÎðÝý'}
def sha(b):return hashlib.sha256(b).hexdigest()
def png(im):
 f=io.BytesIO();im.save(f,format='PNG',compress_level=9);return f.getvalue()
def psig(b,typ):
 fo,fs,so,ss,at,pa=y.font_parts(b,typ)
 return sha(b[fo:fo+fs]+b[so:so+ss]+b[at:at+65536]+b[pa:pa+512])
def pairs():
 ranges=[]
 for x in ET.parse(OUT/'RQNPWR.xml').findall('.//patch/file'):
  a=int(x.get('offset'),0);ranges.append((a,a+int(x.get('length'),0),OUT/x.get('external')))
 ranges.sort();nh=ranges[0][2].read_bytes()
 with y.SOURCE.open('rb') as fp:
  oh,es=y.header(fp)
  for i,(k,o,l) in enumerate(es):
   if nh[8+12*i:20+12*i]==oh[8+12*i:20+12*i]:continue
   raw,b,comp=y.unpack(fp,k,o,l)
   found=[t for t in DONORS if y.font_parts(b,t)]
   if not found and i!=502:continue
   _,no,nl=struct.unpack_from('>III',nh,8+i*12);a,_,p=next(x for x in ranges[1:] if x[0]<=no and no+nl<=x[1])
   with p.open('rb') as f:f.seek(no-a);nr=f.read(nl)
   c=zlib.decompress(nr[8:]) if comp else nr
   yield i,(k,o,l),(no,nl),b,c,found,nr,comp
def rgba(v):
 if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
 return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def palette(pal):
 rr=[rgba(x) for x, in struct.iter_unpack('>H',pal)]
 return [v for px in rr for v in px[:3]],bytes(px[3] for px in rr)
def ui_spec(src,dst,typ):
 of,ofs,os,oss,oa,op=y.font_parts(src,typ);nf,nfs,ns,nss,na,np=y.font_parts(dst,typ)
 oldpal=src[op:op+512];assert oldpal==dst[np:np+512]
 # Native CI8 palette format RGB5A3 is declared as 2 in texture entry.
 r=y.re.search(b'RenderTextureSet\x00',src);n=src.index(0,r.end());to=n+9;meta=y.u32(src,to+8);names=src[to+24:to+meta].split(b'\0');q=to+meta+names.index(('Font_'+{'ui':'UI','subtitle':'Subtitle'}[typ]+'0').encode())*92
 assert y.u16(src,q+64)==9 and y.u16(src,q+66)==2
 items=[];imgs=[];allowed=set()
 for c,base,donor in zip(TARGETS,BASES,DONORS[typ]):
  si,sfr,sframe,sbox,sflag,simage,smet=y.glyph(src,of,os,oa,base)
  di,dfr,dframe,dbox,dflag,dimage,dmet=y.glyph(src,of,os,oa,donor)
  ni,nfr,nframe,nbox,nflag,nimage,nmet=y.glyph(dst,nf,ns,na,c)
  assert nbox==dbox and nfr==dfr and nflag==dflag==0
  x,z,X,Z=nbox;w=X-x;h=Z-z;raw=bytes(v for row in nimage for v in row);assert any(raw)
  for yy in range(z,Z):
   for xx in range(x,X):
    p=y.pixpos(xx,yy);assert p not in allowed;allowed.add(p)
  def spec(b,fo,so,at,char):
   slot,fr,frame,box,flag,image,metrics=y.glyph(b,fo,so,at,char);mo=y.u32(b,fo+28)
   return dict(character=char,native_slot=slot,frame=fr,atlas_xyxy=list(box),rotation=flag,metrics=list(metrics),descriptor_record=b[fo+32+slot*8:fo+40+slot*8].hex(),mapping=b[fo+mo+slot*4:fo+mo+slot*4+4].hex(),frame_record=b[frame:frame+60].hex(),mask_sha256=sha(bytes(v for row in image for v in row)))
  items.append(dict(target=c,source_base=spec(src,of,os,oa,base),source_donor=spec(src,of,os,oa,donor),target_native=spec(dst,nf,ns,na,c),native_mask_sha256=sha(raw)))
  imgs.append(Image.frombytes('P',(w,h),raw))
 assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(src[oa:oa+65536],dst[na:na+65536])))
 W=sum(z.width for z in imgs)+len(imgs)-1;H=max(z.height for z in imgs);im=Image.new('P',(W,H),0);pal,alpha=palette(oldpal);im.putpalette(pal);im.info['transparency']=alpha
 x=0
 for z,m in zip(imgs,items):
  z.putpalette(pal);im.paste(z,(x,0));m['sheet_xywh']=[x,0,z.width,z.height];x+=z.width+1
 return dict(font_type=typ,source_font_signature=psig(src,typ),baseline_font_signature=psig(dst,typ),source_descriptor_sha=sha(src[of:of+ofs]),source_sprite_sha=sha(src[os:os+oss]),source_atlas_sha=sha(src[oa:oa+65536]),source_palette_sha=sha(oldpal),palette_RGB5A3_hex=oldpal.hex(),allowed_indices=sorted(set(src[oa:oa+65536])),sheet_size=list(im.size),glyphs=items),im
def home_fonts(src,dst):
 a=hm.home_members(src)['homebtn_eng'];b=hm.home_members(dst)['homebtn_eng'];aa=hm.u8_entries(a);bb=hm.u8_entries(b)
 k=next(x for x in aa if x.endswith('.brfnt'));_,o,n=aa[k];_,p,q=bb[k];return k,a[o:o+n],b[p:p+q]
def home_spec(src,dst):
 om,omt,oi,og=hd.parse_rfnt(src);nm,nmt,ni,ng=hd.parse_rfnt(dst)
 assert len(omt)==108 and len(nmt)==121 and all(nm[c]==g for c,g in om.items()) and omt==nmt[:108]
 assert all(og(i)==ng(i) for i in range(108))
 cw,ch=oi[:2];missing=sorted(set(nm)-set(om));assert len(missing)==13
 im=Image.new('L',(len(missing)*(cw+1)-1,ch),0);items=[]
 for i,c in enumerate(missing):
  gid=nm[c];raw=ng(gid);assert any(raw);x=i*(cw+1);im.paste(Image.frombytes('L',(cw,ch),bytes(v*17 for v in raw)),(x,0))
  sh,slot=divmod(gid,oi[6]*oi[7]);items.append(dict(codepoint=c,gid=gid,target_metrics=list(nmt[gid]),native_cell=[sh,1+slot%oi[6]*(cw+1),1+slot//oi[6]*(ch+1)],sheet_xywh=[x,0,cw,ch],native_mask_sha256=sha(raw)))
 return dict(source_font_sha256=sha(src),baseline_font_sha256=sha(dst),source_cmap_sha=sha(json.dumps(sorted(om.items()),separators=(',',':')).encode()),old_metrics_count=108,target_metrics_count=121,source_geometry=list(oi),target_geometry=list(ni),sheet_size=list(im.size),glyphs=items,png='HOME_RFNT_calisma.png'),im
def export():
 groups={};out={};home=None
 for i,srcid,dstid,b,c,types,nr,comp in pairs():
  for typ in types:
   sig=psig(b,typ)
   if sig not in groups:
    baseline=y.font_patch(b,typ,use_assets=False);assert psig(baseline,typ)==psig(c,typ)
    m,im=ui_spec(b,c,typ);m['png']=typ+'_CI8_calisma.png';m['identities']=[];groups[sig]=m;out[m['png']]=png(im)
   else:assert psig(c,typ)==groups[sig]['baseline_font_signature']
   groups[sig]['identities'].append(dict(chunk=i,source_key=srcid[0],source_offset=srcid[1],source_length=srcid[2],target_offset=dstid[0],target_length=dstid[1]))
  if i==502:
   path,f,z=home_fonts(b,c);home,im=home_spec(f,z);home['member']=path;out[home['png']]=png(im)
 assert len(groups)==2 and sum(len(m['identities']) for m in groups.values())==56 and home
 manifest=dict(source_pack_sha256=y.file_hash(y.SOURCE),ci8_unique_cells=12,ci8_physical_cells=336,groups=list(groups.values()),home=home)
 out['glif_manifest.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode('utf8')
 V.mkdir(parents=True,exist_ok=True)
 assert all(not(V/n).exists() or (V/n).read_bytes()==b for n,b in out.items()),'Existing glyph assets differ; preserve user edits'
 for n,b in out.items():(V/n).write_bytes(b)
 print('GLIF EXPORT HATA 0: 12 unique CI8/336 physical and 13 HOME I4')
def load():
 return json.loads((V/'glif_manifest.json').read_text(encoding='utf8'))
def apply_ci8(src,baseline,typ):
 m=next(x for x in load()['groups'] if x['source_font_signature']==psig(src,typ));assert sha(src[y.font_parts(src,typ)[5]:y.font_parts(src,typ)[5]+512])==m['source_palette_sha']
 assert psig(baseline,typ)==m['baseline_font_signature']
 proof,_=ui_spec(src,baseline,typ);assert all(m[k]==v for k,v in json.loads(json.dumps(proof)).items())
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:
  assert f.mode=='P' and list(f.size)==m['sheet_size'];im=f.copy()
 pal,alpha=palette(bytes.fromhex(m['palette_RGB5A3_hex']));assert im.getpalette()==pal and im.info.get('transparency')==alpha
 fo,fs,so,ss,at,pa=y.font_parts(baseline,typ);b=bytearray(baseline);allowed=set();cells=set()
 for c in m['glyphs']:
  x,z,X,Z=c['target_native']['atlas_xyxy'];sx,sy,w,h=c['sheet_xywh'];assert (X-x,Z-z)==(w,h)
  pix=im.crop((sx,sy,sx+w,sy+h)).tobytes();assert any(pix) and set(pix)<=set(m['allowed_indices'])
  for j in range(h):
   for i in range(w):
    assert (sx+i,sy+j) not in cells;cells.add((sx+i,sy+j))
    o=at+y.pixpos(x+i,z+j);assert o not in allowed;allowed.add(o);b[o]=pix[j*w+i]
  assert y.glyph(b,fo,so,at,c['target'])[5]==[list(pix[j*w:(j+1)*w]) for j in range(h)]
 assert all(im.getpixel((x,y))==0 for y in range(im.height) for x in range(im.width) if (x,y) not in cells),'edited outside permitted cell'
 assert all(a==z or i in allowed for i,(a,z) in enumerate(zip(baseline,b)))
 return bytes(b)
def home_inputs(src,missing):
 m=load()['home'];assert sha(src)==m['source_font_sha256']
 om,omt,oi,og=hd.parse_rfnt(src);assert len(omt)==m['old_metrics_count'] and list(oi)==m['source_geometry'] and sha(json.dumps(sorted(om.items()),separators=(',',':')).encode())==m['source_cmap_sha']
 assert list(missing)==[x['codepoint'] for x in m['glyphs']]
 p=V/m['png'];assert p.resolve().parent==V.resolve()
 with Image.open(p) as f:assert f.mode=='L' and list(f.size)==m['sheet_size'];im=f.copy()
 out={};cells=set()
 for c in m['glyphs']:
  x,y,w,h=c['sheet_xywh'];assert (w,h)==tuple(oi[:2])
  for yy in range(y,y+h):
   for xx in range(x,x+w):assert (xx,yy) not in cells;cells.add((xx,yy))
  raw=im.crop((x,y,x+w,y+h)).tobytes();assert any(raw) and all(v%17==0 for v in raw)
  out[c['codepoint']]=(c['gid'],tuple(c['target_metrics']),bytes(v//17 for v in raw))
 assert all(im.getpixel((x,y))==0 for y in range(im.height) for x in range(im.width) if (x,y) not in cells)
 return out
def verify_home_masks(src,target):
 om,omt,oi,og=hd.parse_rfnt(src);nm,nmt,ni,ng=hd.parse_rfnt(target);m=load()['home']
 masks=home_inputs(src,sorted(set(nm)-set(om)));assert all(nm[c]==g and nmt[g]==metric and ng(g)==mask for c,(g,metric,mask) in masks.items())
 # Exact outside all edited native I4 nibble slots in original and extended pages.
 _,_,_,info=hm.parse_font(src);_,_,_,ni2=hm.parse_font(target)
 cw,ch,_,_,ss,sheets,_,rows,cols,tw,th,ptr=info;newptr=ni2[-1]
 prior=src[ptr:ptr+sheets*ss]+bytes((ni2[5]-sheets)*ss);new=target[newptr:newptr+ni2[5]*ss];allowed={}
 for c,(gid,metric,mask) in masks.items():
  sh,cell=divmod(gid,rows*cols);ox=1+cell%rows*(cw+1);oy=1+cell//rows*(ch+1)
  for y0 in range(oy,oy+ch):
   for x0 in range(ox,ox+cw):
    o=sh*ss+((y0//8)*(tw//8)+x0//8)*32+(y0%8)*4+x0%8//2;allowed[o]=allowed.get(o,0)|(15 if x0%2 else 240)
 assert all(not((a^b)&~allowed.get(i,0)) for i,(a,b) in enumerate(zip(prior,new)))
def check():
 m=load();assert y.file_hash(y.SOURCE)==m['source_pack_sha256'];count=0
 trans=y.read_csv()
 for i,sid,did,b,c,types,nr,comp in pairs():
  work=y.patch_text(b,trans) if any(n.endswith("_en_GB") for n,_,_ in y.tables(b)) else b
  for typ in types:
   group=next(z for z in m['groups'] if z['source_font_signature']==psig(b,typ))
   assert dict(chunk=i,source_key=sid[0],source_offset=sid[1],source_length=sid[2],target_offset=did[0],target_length=did[1]) in group['identities']
   work=y.font_patch(work,typ);assert psig(work,typ)==psig(c,typ);count+=1
  if i==502:
   path,src,dst=home_fonts(b,c);assert path==m['home']['member'];verify_home_masks(src,dst)
   # Actual generator consumes saved inputs and reproduces entire HOME native member.
   req=set(hd.parse_rfnt(dst)[0]);assert hm.expand_font(src,req)==dst
   work=hm.patch_home(G,work)
  if i==21:
   from clubhouse_graphics import apply_clubhouse
   work=apply_clubhouse(G,work)
  assert work==c and y.pack_chunk(work,comp)==nr,i
 assert count==56
 print('GLIF GIRDI HATA 0: 56 native CI8 font copies /336 new cells, 13 HOME RFNT I4 exact')
if __name__=='__main__':
 ap=argparse.ArgumentParser();m=ap.add_mutually_exclusive_group(required=True);m.add_argument('--export',action='store_true');m.add_argument('--check',action='store_true');a=ap.parse_args()
 if a.export:export()
 else:check()
