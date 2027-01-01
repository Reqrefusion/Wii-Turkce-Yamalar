"""MadWorld per-package MSD/MTD glyph-coded messages. Native sources only."""
from pathlib import Path
import struct,re,collections,csv,hashlib,math
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RZZP8P/kaynak'
MAPS={"nl_us":["I","m","p","o","r","t","a","n","N","i","c","e","B","f","P","l","y","g","M","u","T","h","s","d",".","W","J","'","k","b","x","C","w",",","E","v","A","O","F","D","\"","!","G","j","/","R","-",";","V"],"subscr002_us":["S","a","v","i","n","g","t","o","h","e","D","C","r","d",".","u","c","P","w","B","N","f","U","l","k","p","s","T","b","m","q","y",":","R","x","A","M","W","G","O","E","j",",","F","?","'","(",")","Y","/","T","H","E","W","i","C","O","N","S","L","U","D","T","G","W","A",".","O","K","?"],"subscr003_us":["T","h","e","g","a","m","f","i","l","w","s","d","t","."],"subscr100_us":["S","I","G","N","M","P","A","L","O","D","R","U","B","H","E","F","T","-","K","V","W","J","C","&","Y","X","Z"],"subscr200_us":["[","L","I","V","E","F","D",",","X","C","T","]","A","s","y","o","u","c","a","n","e","l","i","g","h","t","b","r","d","J","f","v",".","R","N","G","O","M","P","W","m","k","w","Y","'","p","B",":","-","1","0","S","K","H","z","(",")","U","?","!","j","Z","q","3","\"","Q","2","x",";","'","9","7","=","5","$","8","4","%","6","}"],"c103":["B","I","G","U","L","C","R","O","K","E","'","S","N","T","H","!","M","P","X",":","D","A","Y","W","V","!","-",",","i","n","d","t","h","e","m","l","J","a","c","k",".","o","v","r","b","y","s","u","g","w","f","p","+","?","H","I","T","B","U","L","W","E","R","A","N","!","G","3","M","S","K","O","V","F","Y","5","0","P","D","6","C","1",".","2","'","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c104":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","R","A","K","D","G","C","M","W","!","!","X",":","u","m","y","'","H","\"","F","&","J","Y","Q","i","I","e","k","s","-","o","d","t","g","c","h","w","f",".","p","b","v","?","q","$","x","z","j","Z","+","'","H","I","T","B","U","L","W","E","R","A","N","!","G","3","M","S","K","O","V","F","Y","5","0","P","D","6","C","1",".","2","'","E","A","T","H","W","C","L","N","G","O","M","P","D","F"],"c105":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","K","A","D","H","R","J","C","G","M","Y","W","!","X",":","Q","'","あ","と","、","ポ","イ","ン","ト","で","e","s","t","h","u","o","b","I","d","w","i","g","m","f","p","c","k",".","y","v","?","G","E","T","3","B","U","L","M","A","S","K","!","I","H","O","N","1","5","C","R",".","P","0","F","W","D","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c201":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","W","A","G","D","R","M","Y","H","!","C","X",":","F","'","K",".","c","e","d","o","f","h","i","g","t","s","J","k","?","y","u","p","v","w","m","l","b","G","E","T","3","O","R","B","S","!","K","I","L","H","N","1","5","M","U","C","4","P","A","0","F","W","D","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c202":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","A","R","M","X","J","C","K","H","G","W","!",":","'","Y","D","F","o","u","h","v","e","t","f","s","m","i","c","k","j","b","p","l","d","w","g",".","y","?","R","E","S","C","U","T","H","3","L","A","D","I","O","F","N","G","!","V","Y","5","0","K","P","B","1","M","W","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c301":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","G","F","C","H","A","Y","M","R","D","'","!","X",":","W","u","m","y","K",".","h","l","i","t","e","o","d","b","s","p","g","f","k","?","c","w","v","z","J","S","P","I","K","E","6","A","T","H","F","O","U","N","!","L","D","B","1","5","M","C","R","G","0","W","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c302":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","G","D","R","K","A","H","Y","F","M","W","!","C","X",":","'",".","J","c","k","y","t","o","e","p","h","s","l","i","d","u","f","v","空","き","S","T","I","C","K","H","E","L","P","A","N","W","5","D","!","R","G","B","O","1","M","U","3","2","0","F","'","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c401":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","R","A","D","M","G","K","J","C","W","!","X",":","H","'","!","K","I","L","T","H","E","B","O","S","N","1","0","M","U","!","C","R","5",".","6","P","A","G","F","W","D","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c402":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","M","A","G","F","C","Y","R","-","H","D","J","K","!","W",":","X","!","'","+","+",",","o","I","d","t","h","e","u","p","b","j","c","s","i","f","m",".","w","y","?","E","L","I","M","N","A","T","H","S","C","P","G","R","Y","!","U","W","K","B","O","1","5",".","8","0","F","D","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c404":["K","I","L","T","H","E","B","O","S","N","1","5","M","U","!","C","R","3","P","A","G","0","F","W","D","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c405":["K","I","L","T","H","E","B","O","S","N","1","0","M","U","!","C","R","5",".","6","P","A","G","F","W","D","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c406":["T","I","M","E","L",":","N","U","S","R","A","G","'","p","!","K","I","L","T","H","E","B","O","S","N","1","0","M","U","!","C","R","5",".","6","P","A","G","F","W","D","'","2","E","A","T","H","C","L","N","G","O","M","P","D","F"],"c501":["P","O","I","N","T","L","E","V","B","U","S","a","r","n",",","K","A","D","G","R","F","C","H","Y","M","W","!","X",":","'","\"","!","e","s","t","y","o","u","i","d","c","h","k","f","m","g","w","b","p",".","J","l","v","D","E","A","T","H","W","C","L","N","G","O","M","P","D","!","F","I"],"ce00":["I","s","d","a","t","c","h","n","g","e","?"],"ce01":["V","a","r","i","g","n","C","e","t","l","S","o","w","c","m","s","y","u","!","E","j","H","W","b",":","P","'","h",",","/",".","d","p","f","J","?","R","T","L","k","M","B","N","v","z","-","F","A","Z","x","G","I","O","Q","Y","D","q","(",")","U"],"ce03":["O","r","i","g","n","a","l","S","c","o","e","d","B","t","P","u","N","T","k","\"","C","m","s","R","L","y","f","b",".","W","(","x",")","-","M","h","w","D","j","z","G","I","U","p","'","A","Y","/","J","E","!","&","H","v","K",",","V","F","Z","X","Q","'",":"],"core":["0","1","2","3","4","5","0","2","3","4"]}
CTR=re.compile(r'\[\[(?:[0-9a-f]{4}|F[01])\]\]|\n')
def u32(d,o):return struct.unpack_from('>I',d,o)[0]
def mtd(d):
 uvend,tex,n=struct.unpack_from('>3I',d);assert uvend==12+20*n
 assert u32(d,uvend)==n
 rows=[struct.unpack_from('>HH4f',d,12+20*i) for i in range(n)]
 met=[struct.unpack_from('>HH2f',d,uvend+12+12*i) for i in range(n)]
 assert [r[0] for r in rows]==[r[0] for r in met]==list(range(n))
 t=d[tex:];assert t[:4]==bytes.fromhex('0020af30')
 h,pal=struct.unpack_from('>2I',t,12);height,width,fmt,off=struct.unpack_from('>HHII',t,h)
 assert fmt==8
 ncol,_,pfmt,pp=struct.unpack_from('>HHII',t,pal);assert ncol==16 and pfmt==0
 palette=[t[pp+i*2+1] for i in range(ncol)]
 assert all(a<=b for a,b in zip(palette,palette[1:]))
 # Preserve exact palette indices, not merely rendered grayscale.
 pix=bytearray(width*height);o=off
 for y in range(0,height,8):
  for x in range(0,width,8):
   for yy in range(y,y+8):
    for xx in range(x,x+8,2):
     v=t[o];o+=1;pix[yy*width+xx]=v>>4;pix[yy*width+xx+1]=v&15
 assert o<=len(t)
 im=Image.frombytes('L',(width,height),bytes(pix));crops=[]
 for i,_,u,v,U,V in rows:
  x,y,X,Y=round(u*width),round(v*height),round(U*width),round(V*height)
  assert 0<=x<X<=width and 0<=y<Y<=height
  crops.append((i,im.crop((x,y,X,Y)),(x,y,X,Y)))
 return rows,met,im,crops,(tex,h,pal,off,palette,o)
def idpac(d):
 n=d[0];off=32 if d[1:32]==bytes(31) else 1;header=off if off==32 else 8;res=[]
 for _ in range(n):
  tag=d[off:off+4];size=u32(d,off+4);a=off+header;z=a+size
  assert z<=len(d);res.append((tag,a,z));off=z
 assert off==len(d), (off,len(d))
 return res
def msd(d):
 n=u32(d,0);assert d[4:8]==bytes.fromhex('ffffffff')
 rows=[];last=8+12*n
 for i in range(n):
  k,o,l=struct.unpack_from('>3I',d,8+i*12)
  assert o==last and 0<=l<=len(d)-o and not l%2
  q=struct.unpack_from('>'+str(l//2)+'H',d,o);rows.append((k,q));last=o+l
 assert not any(d[last:])
 return rows
def styles(mt):return next((i for i,r in enumerate(mt) if r[3]==24),len(mt))
def decode(q,chars,bold):
 out=[];style=None
 for v in q:
  if 0x1000<=v<0x1000+len(chars):
   i=v-0x1000;s=int(i>=bold)
   if s!=style:out.append(f'[[F{s}]]');style=s
   out.append(chars[i])
  elif v==0x8000:out.append('\n')
  elif v==0x8001:out.append(' ')
  else:out.append(f'[[{v:04x}]]')
 return ''.join(out)
def packs():
 # 5 standalone English MSD/MTD pairs, then IDPAC English records.
 pairs={'Messnl_us':'nl_us','MessSubscr002_us':'subscr002_us','MessSubscr003_us':'subscr003_us','MessSubscr100_us':'subscr100_us','MessSubscr200_us':'subscr200_us'}
 for a,b in pairs.items():
  ms=SOURCE/'files/subscr'/f'{a}.msd';mt=SOURCE/'files/subscr'/f'{b}.mtd';yield b,ms,mt,ms.read_bytes(),mt.read_bytes(),None
 for f in sorted(SOURCE.glob('files/case*/idpac*_us.dat'))+list((SOURCE/'files/etc').glob('idpac*_us.dat')):
  d=f.read_bytes()
  if len(d)<32:continue
  parts=idpac(d);p={t:d[a:z] for t,a,z in parts}
  if b'MSD\0' not in p or b'MTD\0' not in p:continue
  name=f.stem.replace('idpac_','').replace('_us','')
  yield name,f,f,p[b'MSD\0'],p[b'MTD\0'],parts
def export_rows():
 rows=[]
 for name,ms,mt,db,fb,parts in packs():
  chars=MAPS.get(name,[]);r,m,im,c,_=mtd(fb);assert len(chars)==len(r)
  bold=styles(m)
  for j,(k,q) in enumerate(msd(db)):
   if not any(0x1000<=v<0x1000+len(chars) for v in q):continue
   en=decode(q,chars,bold)
   rows.append(dict(id=len(rows),pack=name,member=ms.relative_to(SOURCE).as_posix(),row=j,key=k,EN=en,TR=''))
 return rows
def export():
 rows=export_rows();out=ROOT/'ceviri';out.mkdir(exist_ok=True)
 path=out/'metin.csv';assert not path.exists()
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 print('rows',len(rows))
if __name__=='__main__':export()

