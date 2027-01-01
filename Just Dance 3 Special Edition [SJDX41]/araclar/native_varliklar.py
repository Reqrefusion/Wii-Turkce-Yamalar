"""Native editable glyph/ROI records, with original source hashes; no source atlas copied."""
from pathlib import Path
import hashlib,json,struct
from PIL import Image
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'varliklar/native'
PLAN=DIR/'plan.json'
OUT=ROOT/'yama/riivolution/SJDX41/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def load():return json.loads(PLAN.read_text(encoding='utf8'))
def key(b,k):return sha(b)+':'+str(k)
def asset(kind,b,k,mode):
 r=load()[kind][key(b,k)]
 with Image.open(DIR/r['file']) as im:
  assert im.mode==mode and list(im.size)==r['size'];return im.copy(),r
def lyn(FFF,FEF,offset,tid,ch,base,extra,box,donorrow):
 im,r=asset('lyn',FFF+FEF,f'{offset}:{tid}:{ord(ch)}','RGB')
 assert r['source_fff']==sha(FFF) and r['source_fef']==sha(FEF) and r['donor']==ord(base) and r['extra']==extra and r['box']==list(box) and r['donor_row']==list(donorrow)
 return im
def rfnt(b,ch):
 im,r=asset('rfnt',b,ord(ch),'L');a=np.asarray(im);assert a.max()<=15
 return a.tolist(),r
def label(b,text):
 im,r=asset('label',b,text,'L');assert max(im.getdata())<=15
 return im,r
def strap(b,kind):
 im,r=asset('strap',b,kind,'RGB');a=np.asarray(im,dtype=np.uint16);assert a.max()<=31
 return (0x8000|(a[:,:,0]<<10)|(a[:,:,1]<<5)|a[:,:,2]).astype('>u2'),r
def font_source(archives=False):
 import ui_native as U,font_dogrula as D
 from yama_uret import BigFile
 data=(OUT/'JD3.bf').read_bytes();base=U.recover(data,BigFile);n=D.META['size'];old=bytearray(base[:n])
 for nm,m in D.META['entries'].items():
  o=m['meta']['rec'];old[o:o+200]=bytes.fromhex(m['record'])
 assert sha(old)==D.META['sha']
 def selected(b):
  bf=BigFile(b);e={x['nm']:x for x in bf.files}
  return [bf.read(e[n]) for n in ('fff19953.bin','fef19953.bin')]
 if archives:return bytes(old),base,data
 return selected(bytes(old)),selected(base)
def export():
 import font_native as F,font_dogrula as D,home_extra as H,home_extra_dogrula as HD,strap as S
 data={k:{} for k in ('lyn','rfnt','label','strap')};DIR.mkdir(parents=True,exist_ok=True)
 def save(kind,b,k,im,**meta):
  idx=key(b,k);assert idx not in data[kind];fn=f'{kind}_{len(data[kind]):03d}.png';im.save(DIR/fn)
  data[kind][idx]={'file':fn,'source_sha256':sha(b),'size':list(im.size),'pixels_sha256':sha(im.tobytes()),**meta}
 (a,b),(A,B)=font_source();D.verify_pair(a,b,A,B)
 captures=[];compose=F.compose
 def cap(*args,**kw):
  im=compose(*args,**kw);captures.append(im.copy());return im
 F.compose=cap
 try:
  aa,bb,_=F.build(a,b,generated=True)
 finally:F.compose=compose
 assert (aa,bb)==(A,B)
 oldtex=F.parse_tex(b);newtex=F.parse_tex(B);i=0
 for (off,ids),(fid,_) in zip(F.FONTS,D.FACES.items()):
  fw,fh,pairs,rows=F.parse_font(a,off);mp=dict(pairs);newrec=D.font(next(raw for k,raw in D.records(A) if k==fid));w,h=oldtex[ids[0]][1:3]
  for j,(ch,base) in enumerate(zip(F.NEW,'GgIiSs')):
   x=8+j%3*80;y=8+j//3*80
   for tid in ids:
    im=captures[i];i+=1;row=rows[mp[ord(base)]];extra=im.height-F.crop(F.decode(oldtex[tid][4],w,h),row).height
    save('lyn',a+b,f'{off}:{tid}:{ord(ch)}',im,source_fff=sha(a),source_fef=sha(b),source_atlas_sha256=sha(oldtex[tid][4]),font_id=fid,offset=off,texture_id=tid,codepoint=ord(ch),donor=ord(base),donor_row=list(row),new_row=list(newrec[3][200+j]),extra=extra,box=[x,y,x+im.width,y+im.height],atlas=[w,h],orientation='upright before native vertical flip')
 assert i==len(captures)==18
 pairs=[]
 for name in ('WiiFontEU.brfnt','WiiBitmapFontType1.brfnt'):
  pairs.append((name,(H.SOURCE/name).read_bytes(),(OUT/name).read_bytes()))
 name='HomeButton2/homeBtn_ENG.arc';a,b=[HD.archive((base/name).read_bytes()) for base in (H.SOURCE,OUT)];fkey=next(k for k in a if a[k][:4]==b'RFNT');pairs.append((name+':'+fkey,a[fkey],b[fkey]))
 for name,a,b in pairs:
  f,F2=H.gfx.Font(a),H.gfx.Font(b)
  if 'HomeButton' in name:f.cmap=H.cmap_correct(a)[0];F2.cmap=H.cmap_correct(b)[0]
  for c,g in F2.cmap.items():
   if c in f.cmap:continue
   ch=chr(c);donor=H.gfx.TAM_KAYNAK.get(ch,{'ö':'o','ğ':'g','ı':'i','ş':'s'}.get(ch));dg=f.gid(donor)
   im=Image.fromarray(np.array(F2.matris(g),dtype=np.uint8),'L');assert im.getextrema()[1]<=15
   save('rfnt',a,c,im,member=name,gid=g,cell=list(F2.hucre(g)),metric=list(F2.metrik(g)),donor=ord(donor),donor_gid=dg,donor_metric=list(f.metrik(dg)),donor_mask_sha256=sha(np.array(f.matris(dg),dtype=np.uint8).tobytes()),geometry=[F2.cw,F2.ch,F2.baseline,F2.tw,F2.th,F2.sheets],max=15)
 a,b=[HD.archive((base/'HomeButton2/homeBtn_ENG.arc').read_bytes()) for base in (H.SOURCE,OUT)]
 specs={r['member']:r for r in H.labels()}
 for k,q in a.items():
  name=k.rsplit('/',1)[-1]
  if name not in specs:continue
  r=specs[name];s=np.array(H.decode(q))//17;t=np.array(H.decode(b[k]))//17;yy,xx=np.where(s!=t);x,y,X,Y=int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)
  save('label',q,r['TR'],Image.fromarray(t[y:Y,x:X].astype('uint8'),'L'),member=k,box=[x,y,X,Y],text=r['TR'],max=15)
 for name in S.NAMES:
  a=(S.SOURCE/name).read_bytes();b=(OUT/S.PREFIX/name).read_bytes();v=S.words(b)
  for kind,(x,y,X,Y) in S.regions(name).items():
   t=v[y:Y,x:X];assert np.all(t&0x8000)
   im=Image.fromarray(np.stack(((t>>10)&31,(t>>5)&31,t&31),axis=-1).astype('uint8'),'RGB')
   save('strap',a,kind,im,member=name,box=[x,y,X,Y],native_opaque=True,max=31)
 PLAN.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({k:len(v) for k,v in data.items()})
def strict_rfnt(b):
 assert b[:4]==b'RFNT' and int.from_bytes(b[8:12],'big')==len(b)
 p=16;arr={}
 while p<len(b):
  tag=b[p:p+4];n=int.from_bytes(b[p+4:p+8],'big');assert n>=8 and p+n<=len(b);arr[p+8]=(tag,b[p:p+n]);p+=n
 assert p==len(b) and len(arr)==int.from_bytes(b[14:16],'big')
 finf=next(q for t,q in arr.values() if t==b'FINF');offsets=struct.unpack_from('>III',finf,16)
 assert arr[offsets[0]][0]==b'TGLP' and arr[offsets[1]][0]==b'CWDH'
 p=offsets[2];seen=set()
 while p:
  assert p not in seen and arr[p][0]==b'CMAP';seen.add(p);p=int.from_bytes(arr[p][1][16:20],'big')
 assert seen=={p for p,(t,q) in arr.items() if t==b'CMAP'}
def check():
 import font_native as F, font_dogrula as D,home_extra as H,home_extra_dogrula as HD,strap as S,ui_native as U
 from yama_uret import BigFile,loc_sec_parse,loc_strings,loc_rebuild
 data=load();assert {k:len(v) for k,v in data.items()}=={'lyn':18,'rfnt':16,'label':14,'strap':8}
 old,base,previous=font_source(archives=True)
 regenerated=F.patch_archive(old,BigFile);assert regenerated==base
 generated=U.patch(regenerated,BigFile,loc_sec_parse,loc_strings,loc_rebuild);assert generated==previous
 for p,d in H.build().items():assert d==(OUT/p).read_bytes(),p
 for n in S.NAMES:assert S.patch(n,(S.SOURCE/n).read_bytes())==(OUT/S.PREFIX/n).read_bytes()
 pair=[]
 for name in ('WiiFontEU.brfnt','WiiBitmapFontType1.brfnt'):pair.append(((H.SOURCE/name).read_bytes(),(OUT/name).read_bytes()))
 a,b=[HD.archive((base/'HomeButton2/homeBtn_ENG.arc').read_bytes()) for base in (H.SOURCE,OUT)];k=next(k for k in a if a[k][:4]==b'RFNT');pair.append((a[k],b[k]))
 for a,b in pair:
  strict_rfnt(a);strict_rfnt(b);f,F2=H.gfx.Font(a),H.gfx.Font(b)
  if sha(a)==H.FONT_HASH:f.cmap=H.cmap_correct(a)[0];F2.cmap=H.cmap_correct(b)[0]
  for c,g in F2.cmap.items():
   if c in f.cmap:continue
   mask,r=rfnt(a,chr(c));assert r['gid']==g and r['metric']==list(F2.metrik(g)) and r['cell']==list(F2.hucre(g))
   assert mask==F2.matris(g) and r['donor_gid']==f.gid(chr(r['donor'])) and r['donor_metric']==list(f.metrik(r['donor_gid'])) and r['donor_mask_sha256']==sha(np.array(f.matris(r['donor_gid']),dtype=np.uint8).tobytes())
 print('EDITABLE HATA 0 56 native masks, strict three RFNTs and 10 previous payloads byte exact',sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()))
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--check']:check()
 elif sys.argv[1:]==['--export']:export()
 else:raise SystemExit('Use --check or explicit --export (overwrites masks).')
