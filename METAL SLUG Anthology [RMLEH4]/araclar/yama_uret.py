from pod_codec import *
from metal_home import build_home
from font_native import patch_font,FONTS
import strap_native
import csv,re,xml.etree.ElementTree as ET,os
ROOT=G/'yama/riivolution'; OUT=ROOT/'RMLEH4/files';XML=ROOT/'RMLEH4.xml'
def csvrows(name):
 with (G/'ceviri'/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def menu():
 rows=csvrows('menu.csv'); main=MAIN.read_bytes(); assert main==(ART/'emu.dol').read_bytes(); ms=(SRC/'ms6.dol').read_bytes();src={'main.dol':main,'ms6.dol':ms}; data={k:[] for k in src};seen=set()
 for r in rows:
  name=r['file'];o=int(r['offset'],16);a=r['EN'].encode('utf-8');z=int(r['max_bytes']);assert len(a)==z and src[name][o:o+z+1]==a+b'\0';t=r['TR'].encode('cp1254');assert len(t)<=z and t and '\0' not in r['TR'];assert re.findall(r'%[a-z]|\n|WII:',r['EN'])==re.findall(r'%[a-z]|\n|WII:',r['TR']);assert (name,o) not in seen;seen.add((name,o)); val=t+bytes(z+1-len(t));data[name].append((o,a+b'\0',val));
 return src,data

def textfiles():
 # Keep paragraph separator bytes and row order; use same single byte FNT code page.
 b=(SRC/'interview_EN.txt').read_bytes(); parts=re.split(rb'((?:\r\n){2,})',b);it=iter(csvrows('interview.csv'));out=[]
 for j,p in enumerate(parts):
  if j%2 or not p.strip():out.append(p);continue
  r=next(it);assert int(r['key'])==j//2 and p.decode('ascii')==r['EN'];t=r['TR'];assert t and t.count('\r\n')==r['EN'].count('\r\n');out.append(t.encode('cp1254'))
 assert next(it,None) is None
 interview=b''.join(out);b=(SRC/'unlockable.tbl').read_bytes();lines=b.split(b'\r\n');out=[lines[0]];rs=iter(csvrows('galeri.csv'))
 for i,l in enumerate(lines[1:]):
  if not l:out.append(l);continue
  cols=l.split(b'\t');r=next(rs);assert int(r['index'])==i and r['EN'].encode('ascii')==cols[1] and len(cols)==6;cols[1]=r['TR'].encode('cp1254');out.append(b'\t'.join(cols))
 assert next(rs,None) is None
 return {'interview_EN.txt':interview,'unlockable.tbl':b'\r\n'.join(out)}

def font_updates():
 with (ART/'GCBART.POD').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
  rows,*_=pod(b);old={n:b[o:o+z] for n,k,z,o,t,c,p in rows if 'FPSFONT' in n};out={}
  for k in FONTS:
   fn='DATA\\FPSFONT_'+k+'.FNT';tn='ART\\FPSFONT_'+k+'.TEX';out[fn],out[tn]=patch_font(old[fn],old[tn])
  for name,rs in strap_native.rows().items():
   row=next(r for r in rows if r[0]==name);out[name]=strap_native.patch(b[row[3]:row[3]+row[2]],rs)
 return out

def build():
 OUT.mkdir(parents=True,exist_ok=True);src,rows=menu(); files=textfiles();font=font_updates();root=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(root,'id',game='RMLE',developer='H4');options=ET.SubElement(root,'options');s=ET.SubElement(options,'section',name='Metal Slug Anthology Türkçe');opt=ET.SubElement(s,'option',name='Türkçe',id='tr',default='1');choice=ET.SubElement(opt,'choice',name='Açık');ET.SubElement(choice,'patch',id='tr_patch');pg=ET.SubElement(root,'patch',id='tr_patch');size=0
 def emit(disc,name,data,offset=None,resize=False):
  nonlocal size
  q=OUT/name;tmp=q.with_suffix(q.suffix+'.tmp');tmp.write_bytes(data);os.replace(tmp,q);args={'disc':disc,'external':f'RMLEH4/files/{name}'}
  if offset is not None:args.update(offset=hex(offset),length=hex(len(data)),resize='true' if resize else 'false')
  ET.SubElement(pg,'file',args);size+=len(data)
 # Main DOL system partition is not FST: guarded RAM string patch and separate actual /emu.dol.
 for o,old,new in rows['main.dol']:
  ET.SubElement(pg,'memory',offset=hex(memory(src['main.dol'],o,len(old))),original=old.hex(),value=new.hex())
 for name,disc in [('main.dol','emu.dol'),('ms6.dol','ms6.dol')]:
  b=src[name];entries=sorted(rows[name]);buf=bytearray(b);runs=[]
  for o,old,new in entries:
   assert bytes(buf[o:o+len(old)])==old;buf[o:o+len(new)]=new;start=o//4*4;end=(o+len(new)+3)//4*4
   if runs and start<=runs[-1][1]+512:runs[-1]=(runs[-1][0],max(end,runs[-1][1]))
   else:runs.append((start,end))
  for i,(a,z) in enumerate(runs):emit('/'+disc,f'{disc}_part{i:02}.bin',buf[a:z],a)
 for name,data in files.items():emit('/'+name,name,data)
 for file in ('GCBART.POD','GCBARTB.POD'):
  with (ART/file).open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
   rr,*_=pod(b);names={x[0] for x in rr}; updates={n:v for n,v in font.items() if n in names};assert len(updates)==(13 if file=='GCBART.POD' else 5)
   for j,(o,d,res) in enumerate(rebuild_pod(b,updates)):emit('/'+file,f'{file}_part{j:02}.bin',d,o,res)
 for path in build_home(ROOT):
  ET.SubElement(pg,'file',disc='/'+path,external='RMLEH4/files/'+path);size+=(OUT/path).stat().st_size
 ET.indent(root);tmp=XML.with_suffix('.tmp');tmp.write_bytes(ET.tostring(root,encoding='utf-8',xml_declaration=True));os.replace(tmp,XML);print('menu',sum(map(len,rows.values())),'interview',len(csvrows('interview.csv')),'gallery',len(csvrows('galeri.csv')),'parts',len(pg.findall('file')),'memory',len(pg.findall('memory')),'bytes',size)
if __name__=='__main__':build()
