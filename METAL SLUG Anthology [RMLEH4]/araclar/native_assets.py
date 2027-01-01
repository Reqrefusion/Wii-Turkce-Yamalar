"""Editable, source-bound native masks. No original archives or artwork retained."""
import hashlib,json,struct,sys,csv
from pathlib import Path
from PIL import Image
from pod_codec import G,ART,pod,rebuild_pod
A=G/'varliklar/native'; M=A/'manifest.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def key(*b):return ':'.join(sha(v) for v in b)
def manifest():return json.loads(M.read_text(encoding='utf8'))
def load(r,mode):
 im=Image.open(A/r['png']);im.load();assert im.mode==mode and list(im.size)==r['size'];return im
def save(name,im,**r):
 p=name+'.png';im.save(A/p);return dict(png=p,size=list(im.size),pixel_sha=sha(im.tobytes()),**r)
def font(fnt,tex):
 import font_native as f
 r=manifest()['fonts'][key(fnt,tex)];lines,lo,gs=f.parse_fnt(fnt);old,alpha=f.decode_tex(tex)
 blank=old.getpixel((255,255));assert alpha[blank]==0 and r['palette']==sha(tex[32:544]);im=Image.new('L',(256,512),blank);im.paste(old,(0,0));rows=[(*g[:6],g[6]/2,g[7],g[8]/2) for g in gs]
 for c in r['cells']:
  i=c['code']-lo;assert list(gs[i])==c['old_metric'];g=tuple(c['metric']);assert list(f.rect(g))==c['roi'];x,y,x1,y1=c['roi'];assert 256<=y<y1<=512 and 0<=x<x1<=256
  mask=load(c,'L');assert mask.size==(x1-x,y1-y) and mask.point(alpha).getbbox();im.paste(mask,(x,y));rows[i]=g
 def fmt(g):return f'{int(g[0])},{int(g[1])}, {int(g[2])},{int(g[3])}, {int(g[4])}, '+','.join(f'{x:.9g}' for x in g[5:])
 # Exact native decimal representation retained for new rows; old rows use original producer formatting.
 rr=[fmt(g) for g in rows]
 for c in r['cells']:rr[c['code']-lo]=c['native_line']
 nf=('\r\n'.join(lines[:6]+rr)+'\r\n\r\n').encode('ascii');nt=f.encode_tex(tex,im);f.validate(fnt,tex,nf,nt);return nf,nt
def strap(raw,rs):
 import strap_native as s
 r=manifest()['strap'][sha(raw)];assert r['palette']==sha(raw[32:544]);w,h=struct.unpack_from('<II',raw,8);out=bytearray(raw)
 for row,c in zip(rs,r['cells']):
  assert row['TR']==c['text'] and [int(row[k]) for k in ('x0','y0','x1','y1')]==c['roi'];x,y,x1,y1=c['roi'];im=load(c,'L');assert im.size==(x1-x,y1-y)
  for j in range(y,y1):
   for i in range(x,x1):out[s.pos(w,i,j)]=im.getpixel((i-x,j-y))
 return bytes(out)
def home_mat(data,ch,gid,ng,f):
 r=manifest()['home_font'][sha(data)][str(ord(ch))];assert r['gid']==gid and r['new_gid']==ng and list(f.metrik(gid))==r['metric'];im=load(r,'L');assert im.size==(f.cw,f.ch) and all(v%17==0 for v in im.tobytes());return [[v//17 for v in im.crop((0,y,f.cw,y+1)).getdata()] for y in range(f.ch)]
def home_label(tpl,tr):
 import home
 r=manifest()['labels'][sha(tpl)+':'+tr];im=load(r,'L');old=home.decode(tpl);assert im.size==old.size and all(v%17==0 for v in im.tobytes());w,h=im.size;px=im.load();off=struct.unpack_from('>I',tpl,28)[0];coded=bytearray(tpl[:off]);
 for yy in range(0,h,8):
  for xx in range(0,w,8):
   for v in range(8):
    for u in range(0,8,2):coded.append((px[xx+u,yy+v]//17<<4)|(px[xx+u+1,yy+v]//17))
 assert len(coded)==len(tpl) and im.getbbox();return bytes(coded)
def u8(b):
 off=struct.unpack_from('>I',b,4)[0];n=struct.unpack_from('>I',b,off+8)[0];pool=off+n*12;out={}
 for i in range(1,n):
  t,o,z=struct.unpack_from('>III',b,off+i*12)
  if not t>>24:
   k=pool+(t&0xffffff);out[b[k:b.index(0,k)].decode('ascii')]=b[o:o+z]
 return out
def run(export=False):
 import font_native as f,strap_native as s,home,home_source,yama_uret as y
 from dogrula import overlay
 import xml.etree.ElementTree as ET
 root=G/'yama/riivolution';nodes=ET.parse(root/'RMLEH4.xml').getroot().find('patch').findall('file');parts={}
 for n in nodes:
  if n.get('offset') is not None:parts.setdefault(n.get('disc'),[]).append((int(n.get('offset'),0),(root/n.get('external')).read_bytes(),n.get('resize')=='true'))
 m={'fonts':{},'strap':{},'home_font':{},'labels':{},'sources':{}};updates={};font_count=0;label_count=0;home_count=0
 if export:A.mkdir(parents=True,exist_ok=False)
 for file in ('GCBART.POD','GCBARTB.POD'):
  old=(ART/file).read_bytes();new=overlay(old,parts['/'+file]);a={r[0]:r for r in pod(old)[0]};b={r[0]:r for r in pod(new)[0]};m['sources'][file]=sha(old)
  def member(d,r,n):q=r[n];return d[q[3]:q[3]+q[2]]
  if file=='GCBART.POD':
   for name in f.FONTS:
    fn='DATA\\FPSFONT_'+name+'.FNT';tn='ART\\FPSFONT_'+name+'.TEX';of,ot,nf,nt=member(old,a,fn),member(old,a,tn),member(new,b,fn),member(new,b,tn);f.validate(of,ot,nf,nt)
    if export:
     _,lo,gs=f.parse_fnt(of);_,_,ng=f.parse_fnt(nf);dst,alpha=f.decode_tex(nt);cells=[];lines=nf.decode('ascii').splitlines();blank=dst.getpixel((255,255));rest=Image.new('L',(256,256),blank)
     for i,g in enumerate(ng):
      if g[1]<256 or i+lo not in f.CHARS.encode('cp1254'):continue
      box=f.rect(g);mask=dst.crop(box);cells.append(save(name+'_'+str(i+lo),mask,code=i+lo,roi=list(box),old_metric=list(gs[i]),metric=list(g),native_line=lines[6+i]));rest.paste(mask,(box[0],box[1]-256))
     assert rest.tobytes()==dst.crop((0,256,256,512)).tobytes();m['fonts'][key(of,ot)]=dict(cells=cells,palette=sha(ot[32:544]),target=[sha(nf),sha(nt)],members=[fn,tn]);font_count+=len(cells)
    else:assert font(of,ot)==(nf,nt);font_count+=len(manifest()['fonts'][key(of,ot)]['cells'])
    updates[fn]=nf;updates[tn]=nt
   for name,rs in s.rows().items():
    o,n=member(old,a,name),member(new,b,name);w,h=struct.unpack_from('<II',o,8);assert o[:544]==n[:544];rest=bytearray(n);cells=[]
    if export:
     for i,r in enumerate(rs):
      x,y,x1,y1=[int(r[k]) for k in ('x0','y0','x1','y1')];im=Image.new('L',(x1-x,y1-y));pix=im.load()
      for j in range(y,y1):
       for k in range(x,x1):q=s.pos(w,k,j);pix[k-x,j-y]=n[q];rest[q]=o[q]
      cells.append(save(name.split('\\')[-1]+'_'+str(i),im,roi=[x,y,x1,y1],text=r['TR']))
     assert bytes(rest)==o;m['strap'][sha(o)]=dict(cells=cells,palette=sha(o[32:544]),target=sha(n),member=name)
    else:assert strap(o,rs)==n
    updates[name]=n
  use={n:v for n,v in updates.items() if n in a};assert rebuild_pod(old,use)==sorted(parts['/'+file]);
  if file=='GCBARTB.POD':assert all(member(new,b,n)==v for n,v in use.items())
 for p in sorted(home_source.PATHS):
  if not p.endswith('.arc'):continue
  old=home_source.source(p,False);new=(root/'RMLEH4/files'/p).read_bytes();a,b=u8(old),u8(new);m['sources'][p]=sha(old);labels={r['dosya']:r['TR'] for r in csv.DictReader((G/'ceviri/home_grafik.csv').open(encoding='utf-8-sig'))};
  for k,o in a.items():
   n=b[k]
   if o==n:continue
   if o[:4]==b'RFNT':
    og,_=home.cmap_correct(o);ng,_=home.cmap_correct(n);of=home.gfx.Font(o);nf=home.gfx.Font(n);of.cmap=og;nf.cmap=ng;assert all(nf.matris(i)==of.matris(i) for i in set(og.values()));cells={}
    for code,i in ng.items():
     if code in og:continue
     ch=chr(code);gid=of.gid({'ö':'o','ğ':'g','ı':'i','ş':'s'}[ch]);mat=nf.matris(i);assert nf.metrik(i)==of.metrik(gid);im=Image.new('L',(nf.cw,nf.ch));im.putdata([v*17 for row in mat for v in row]);assert max(im.getdata())<=255
     if export:cells[str(code)]=save('HOME_'+str(code),im,gid=gid,new_gid=i,metric=list(of.metrik(gid)))
     home_count+=1
    if export:m['home_font'][sha(o)]=cells
   else:
    assert k in labels and n[:64]==o[:64];im=home.decode(n);kk=sha(o)+':'+labels[k];label_count+=1
    if export and kk not in m['labels']:m['labels'][kk]=save('label_'+str(len(m['labels'])),im,member=k,target=sha(n),source_bbox=list(home.decode(o).getbbox()))
  if not export:assert home.archive(old)==new
 if export:M.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('NATIVE INPUT HATA 0:',font_count,'CI8 new glyphs, 6 strap ROI,',home_count,'HOME I4 glyph physical,',label_count,'HOME I4 label physical; both sparse POD outputs exact')
if __name__=='__main__':run('--export' in sys.argv)
