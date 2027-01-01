"""Skyward Sword MOC5 PAL. Source frames are decoded in memory, not dumped."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import av,struct,subprocess,sys,hashlib,time,concurrent.futures as cf
CAP={
1:[(0,115,'Wii MotionPlus™\nBağlama'),(115,300,'Wii MotionPlus          Wii kumandası'),(553,845,'Bilekliği delikten geçirin.'),(910,1141,'Kılıfın sıkışmadığından emin olun.'),(1141,1253,'Mandalın iki yanına bastırın.'),(1253,1384,'Wii kumandasına takın.'),(1384,1527,'Bilekliği serbest kalana kadar çekin.'),(1527,1723,'LOCK düğmesini kilit konumuna kaydırın.'),(1774,1860,'Bilekliği sıkın.'),(1888,2005,'Kilidi kapatın.')],
2:[(0,125,'Wii MotionPlus™\nÇıkarma'),(125,284,'LOCK düğmesini açık konuma kaydırın.'),(284,355,'Mandalın iki yanına bastırın.'),(355,433,'Çekerek Wii kumandasından ayırın.'),(433,510,'Kılıfı kumandanın altına kaydırın.'),(840,1080,'Wii MotionPlus aksesuarını çıkardıktan sonra\nkoruyucu kılıfı Wii kumandasına takın.')],
3:[(0,105,'Wii MotionPlus™\nNunchuk™ bağlama'),(105,326,'Nunchuk                 Wii MotionPlus takılı\n                                  Wii kumandası'),(326,488,'Kapağı iki yanından tutup çıkarın.'),(488,660,'Fişi takın.'),(660,874,'Kabloyu kancadan geçirin.'),(874,1071,'Bağlantı kapağını yerine bastırın.')],
4:[(0,215,'Wii MotionPlus™\nKontrol bozulursa'),(393,513,'Birkaç saniye bekleyin.'),(600,920,'Kontrol hâlâ düzelmediyse\nWii kullanım kılavuzuna bakın\nveya support.nintendo.com\nadresini ziyaret edin.')]}
def label(im,rect,text,bg='#143d54',fg='white',size=27):
 d=ImageDraw.Draw(im);d.rectangle(rect,fill=bg)
 x,y,r,b=rect
 for n in range(size,10,-1):
  ft=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',n)
  l,t,w,h=d.multiline_textbbox((0,0),text,font=ft,align='center')
  if w-l<=r-x-12 and h-t<=b-y-6:break
 d.multiline_text(((x+r-w-l)//2,(y+b-h-t)//2),text,font=ft,align='center',fill=fg)
def draw(im,k,i):
 for start,end,text in CAP[k]:
  if start<=i<end:
   if k==1 and i==0:im.paste('white',(0,0,640,464))
   elif start==0:label(im,(0,150,639,309),text,'white','#13759e',37)
   elif k==4 and start==600:label(im,(0,70,639,380),text,'white','#13759e',30)
   elif k==2 and start==840:label(im,(0,238,639,440),text,'white','#13759e',26)
   elif k==3 and start==105:label(im,(0,285,639,424),text)
   else:
    label(im,(0,334,639,435),text)
    if k==3 and start==326:label(im,(160,280,480,349),'Bağlantı kapağı',size=23)
    if k==3 and start==660:label(im,(114,128,328,182),'Bağlantı kancası',size=20)
   break
def chunks(b):
 u=lambda i:struct.unpack_from('<I',b,i)[0]
 assert b[:4]==b'MOC5' and (u(28),u(32))==(640,464)
 p=u(4)+8;g=[];groups={}
 for i in range(u(16)):
  if u(p)&1:
   assert struct.unpack_from('<II',b,216+8*len(groups))==(p,i)
   groups[i]=g=[]
  n=u(p)&~1;l=u(p+4);assert n-l in (1588,1852)
  g.append((p,b[p+8:p+8+l],b[p+8+l:p+4+n]));p+=n+4
 assert p==len(b)-4
 return groups
def decoder():
 c=av.CodecContext.create('mobiclip','r');c.width=640;c.height=464
 return c
def encode(k,start,g,q,exe):
 c=decoder();r=[];t=time.time()
 with subprocess.Popen([exe,str(q)],stdin=-1,stdout=-1) as proc:
  try:
   for i,(_,packet,aud) in enumerate(g,start):
    im=c.decode(av.Packet(packet))[0].to_image()
    draw(im,k,i)
    proc.stdin.write(im.tobytes('raw','BGRX'));proc.stdin.flush()
    length=struct.unpack('<I',proc.stdout.read(4))[0]
    v=proc.stdout.read(length)
    assert len(v)==length
    r.append(v.ljust((length+3)&~3,b'\0'))
  finally:proc.stdin.close()
 total=sum(len(a) for _,a,_ in g);used=sum(map(len,r))
 print(k,start,q,used,total,max(map(len,r)),round(time.time()-t,1),flush=True)
 return r

def group(k,start,g,limit,exe):
 if not any(start<end and start+len(g)>begin for begin,end,_ in CAP[k]):return
 total=sum(len(a) for _,a,_ in g)
 for q in (30,33,36,39,42,46,50):
  r=encode(k,start,g,q,exe)
  diff=total-sum(map(len,r))
  if diff<0 or any(len(v)+len(a)+4>limit for v,(_,_,a) in zip(r,g)):continue
  out=bytearray()
  for j,(v,(_,_,audio)) in enumerate(zip(r,g)):
   pad=min((diff//(len(g)-j))&~3,limit-len(audio)-4-len(v))
   v+=bytes(pad);diff-=pad
   out+=struct.pack('<II',4+len(v)+len(audio)+(j==0),len(v))+v+audio
  if diff:continue
  c=decoder()
  for v in r:assert len(c.decode(av.Packet(v)))==1
  return bytes(out)
 raise ValueError((k,start,'size'))
def build(src,out,exe,jobs=5):
 out.mkdir(exist_ok=True,parents=True)
 with cf.ThreadPoolExecutor(jobs) as pool:
  tasks={}
  for k in CAP:
   f,=src.rglob('movie%d_en.dat'%k);b=f.read_bytes()
   for i,g in chunks(b).items():
    path=out/('%d-%04d.part'%(k,i))
    if path.exists():continue
    tasks[pool.submit(group,k,i,g,struct.unpack_from('<I',b,20)[0],exe)]=path
  for t in cf.as_completed(tasks):
   try:r=t.result()
   except Exception as e: print('FAILED',tasks[t],repr(e),flush=True);continue
   if r:tasks[t].write_bytes(r)
HASHES={'movie2_en.dat': '381d78bd77d18243e8cd233482f91ce9b9f2148c15d4c00599a9242f30739cf6', 'movie3_en.dat': 'c0e4418f23ed89349e438050451c6f0cfc835a833978ee5f9b3993b53dd13024', 'movie4_en.dat': '054f40195d458f2167b8ca97f972afa62b424a107aea6ff44aa915f1c44c64ee', 'movie1_en.dat': '4c2a15c84c4a405409da66809b9f9aae7841a63915fd5042b1805167a27abbd3'}

def verify(src,parts):
 records=[]
 for k in CAP:
  f,=src.rglob('movie%d_en.dat'%k)
  b=f.read_bytes()
  if hashlib.sha256(b).hexdigest()!=HASHES[f.name]:raise ValueError(f)
  orig=chunks(b);out=bytearray(b)
  for start,g in orig.items():
   if not any(start<e and start+len(g)>a for a,e,_ in CAP[k]):continue
   name='%d-%04d.part'%(k,start)
   patch=(parts/name).read_bytes()
   pos=g[0][0]
   assert len(patch)==sum(8+len(v)+len(a) for _,v,a in g)
   out[pos:pos+len(patch)]=patch
   records.append((f.name,name,pos,len(patch),hashlib.sha256(patch).hexdigest()))
  result=chunks(bytes(out));assert list(result)==list(orig)
  c=decoder();frames=0
  for i,g in result.items():
   assert g[0][0]==orig[i][0][0] and len(g)==len(orig[i])
   for j,(_,v,a) in enumerate(g):
    assert a==orig[i][j][2] and len(v)+4+len(a)<=struct.unpack_from('<I',b,20)[0]
    frame,=c.decode(av.Packet(v))
    assert (frame.width,frame.height)==(640,464)
    frames+=1
  assert frames==struct.unpack_from('<I',b,16)[0]
  print(f.name,frames,'frames, audio exact, index OK',flush=True)
 assert {p.name for p in parts.glob('*.part')}=={x[1] for x in records}
 return records
if __name__=='__main__':
 import tempfile,json,argparse
 if not __debug__:raise RuntimeError('Python -O kullanmayın')
 p=argparse.ArgumentParser()
 p.add_argument('source',type=Path)
 p.add_argument('parts',type=Path)
 p.add_argument('--encoder-zip',type=Path)
 p.add_argument('--manifest',type=Path)
 args=p.parse_args()
 if args.encoder_zip:
  from zelda_moc5_derle import compile_encoder
  if any(args.parts.glob('*.part')):raise ValueError('Yeni üretim için boş bir klasör kullanın')
  with tempfile.TemporaryDirectory() as tmp:
   d=Path(tmp)
   compile_encoder(args.encoder_zip,d)
   build(args.source,args.parts,d/'codec.exe')
 result=verify(args.source,args.parts)
 if args.manifest:args.manifest.write_text(json.dumps(result,indent=1),'utf8')
