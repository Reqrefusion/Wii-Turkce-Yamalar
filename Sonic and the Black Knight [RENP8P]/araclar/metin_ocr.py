"""Native glyph visual decoding; manually verified atlas seeds."""
from knight_codec import *
import csv,json,re,hashlib,numpy as np
from PIL import ImageDraw
LABELS=json.loads(r'''{"adv_battle_text":["?","B","A","T","L","E","S","U","R","V","I"," ","N","G","O","P","D","H","1","0","M","i","s","t","y","a","k","e","C","m","l","o","h","r","u","d","F","n","c","v","w","f","p","!","g","b","-","W",".","G","O","B","L","E","T"," ","A","P","H","N","M","S","a","t","l","e","i","n","C","m","o","s","'","r","f","p","g","d","!"],"adv_resident":["P","l","a","y"," ","t","h","r","o","u","g","s","i","n","e","-","p","m","d",".","M","b","C","w","k","V","c","v","f","S","R","z","O","I","T","?","L","A","K","U","B","H","x","D",",","'","G","E","q","N","F","W","5","1","0","Q","2","3","4","J","Y","j",";","ñ","\"","/"," ","M","I","S","T","Y"," ","L","A","K","E","C","O","D","P","W","N","R","V","F","G","H","'","U"," ","Q","u","i","c","k"," ","S","t","e","p","+","1","2","3","d","-","U","C","r","s","o","f","W","n","L","a","g","D","h","G","A","l","J","m","T","b","R","E","x","H","F","y","O","z","B","w","4","v","M","P","K"],"soft_keyboard_ascii":["!","\"","#","$","%","&","'","(",")","*","+",",","-",".","/","0","1","2","3","4","5","6","7","8","9",":",";","<","=",">","?","@","A","B","C","D","E","F","G","H","I","J","K","L","M","N","O","P","Q","R","S","T","U","V","W","X","Y","Z","[","\\","]","^","_","`","a","b","c","d","e","f","g","h","i","j","k","l","m","n","o","p","q","r","s","t","u","v","w","x","y","z","{","|","}","~"],"event_eng":["*","P","a","n","t"," ","I","f","r","s","z","y","e",".","i","k","O","b","v","g","h",",","w","d","!","H","m","c","l","W","o","?","B","F","u","p","N","'","S","L","M","R","T","K","G","Y","A","E","x","U","j","-","C","q","D","\"","V","J"," ","Q","Z","え","ず","め","丘","龍","ぽ","ね","ラ","ピ","ス","デ","コ","ロ","ー","ル","楠","チ","ェ","リ","ガ","ナ","ッ","シ","ュ","ミ","ャ","マ","カ","こ","ろ","ん","砂","糖","三","杯","ダ","ク","ま","國","立","光","を","ノ","青","し","ょ","つ","ぱ","あ","お","ば"],"treasury_text":["G","e","t"," ","4","5","S","i","l","v","r","M","d","a","s",".","2","3","9","6","0","7","1","8","[","H","I","T","O","R","Y","]","o","y","f","n","c","-",",","\"","h","g","w","'","m","k","b","u","!","j","x","C","D","A","&","p",";","K","B","E","F","q","J","V","W","P","N","G","a","i","n"," ","f","v","e","M","s","t","r","y","S","p","c","u","l","m","o",".","[","T","O","W","N","P","E","R","]","Y","0","1","2","3","L","A","D","U","Q","X","C","I","B","-","'","V","F","h","w","d","g","b","k",",","x","K","!","?","H","z","J","j","q",";","#","\"",":","4","5","6","é","8","(",")","Z","H","e","r"," ","y","o","u","c","a","n","v","i","w","l","k","b","s","d","t","h","g","m","p","."]}''')
T=DEFAULT.parents[2]/'sample'
def features(img):
 if img is None:return None
 a=np.asarray(img.resize((24,24),Image.Resampling.BILINEAR),dtype=np.float32).flatten()/255
 return np.concatenate((a,np.array([math.log(img.width/img.height)*3,math.log(img.height)*1.8,math.log(img.width)*1.3],dtype=np.float32)))
def sheet_list():
 for p in sorted(DEFAULT.rglob('*.one')):
  entries,data=parse_text(p)
  for n,d in data.items():
   if not n.endswith('.fco'):continue
   fn='event_eng' if p.parent.name=='event' else n[:-4]
   tex,r=fte(data[fn+'.fte']);imgs=glyph_images(tex,r,data)
   yield p,n,fn,tex,r,imgs,fco_full(d),len(d),hashlib.sha256(p.read_bytes()).hexdigest()
def run():
 templates=[];tags=[];cache={}
 for p,n,fn,t,r,imgs,g,ln,sha in sheet_list():
  if fn not in LABELS or fn in cache:continue
  labels=LABELS[fn];assert len(imgs)==len(labels),(fn,len(imgs),len(labels))
  cache[fn]=True
  for im,ch in zip(imgs,labels):
   if im is not None:templates.append(features(im));tags.append(ch)
 f=np.stack(templates);glyphcache={};out=[];stats=collections.Counter();ambig={}
 for p,n,fn,t,r,imgs,g,ln,sha in sheet_list():
  tag=(str(p),fn)
  if tag not in glyphcache:
   if fn in LABELS:L=LABELS[fn]
   else:
    L=[]
    for im in imgs:
     if im is None:L.append(' ');continue
     dist=np.sum((f-features(im))**2,axis=1);sort=np.argsort(dist);j=sort[0];o=next((i for i in sort if tags[i]!=tags[j]),sort[-1]);L.append(tags[j])
     if float(dist[j])>6 or float(dist[o]-dist[j])<.6:
      key=hashlib.sha1(im.resize((16,16)).tobytes()+bytes([min(im.width,255),min(im.height,255)])).hexdigest()[:12]
      if key not in ambig:ambig[key]=[im,tags[j],float(dist[j]),float(dist[o]-dist[j]),0]
      ambig[key][4]+=1
   glyphcache[tag]=L
  L=glyphcache[tag]
  for gi,(gn,cs) in enumerate(g):
   for ci,(cn,ids,st,aux,ruby) in enumerate(cs):
    s=''.join(L[x-10] if x>=10 else '\n' if x==0 else f'[{x}]' for x in ids)
    sty=bool(ids) and bool(st) and all(z==len(ids)-1 and a==0 for a,z,k,v in st) and any(k==1 for a,z,k,v in st)
    if not sty:stats['nonuniform']+=1
    if aux:stats['aux']+=1
    if ruby:stats['ruby']+=1
    if any(x<10 and x!=0 for x in ids):stats['special']+=1
    scope='original' if not ids or p.name=='adv_staffroll.one' or fn=='soft_keyboard_ascii' or not sty or aux or ruby else 'TR'
    # Japanese developer placeholders, which are not part of English dialogue.
    if re.search(r'[\u3000-\u9fff]',s):scope='original'
    out.append([p.relative_to(DEFAULT).as_posix(),n,fn,gi,ci,gn,cn,s,','.join(map(str,ids)),sha,scope])
  stats['sheets']+=1
 print('stats',stats,'records',len(out),'distinct',len(set(x[7] for x in out)),'TR distinct',len(set(x[7] for x in out if x[-1]=='TR')),'ambig',len(ambig))
 with (T/'knight_index.csv').open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp);w.writerow(['file','fco','fte','gi','ci','group','cell','EN','ids','sha256','scope']);w.writerows(out)
 rank=sorted(ambig.items(),key=lambda kv:(-kv[1][4],-kv[1][2]))
 for batch in range(min(4,math.ceil(len(rank)/100))):
  a=rank[batch*100:batch*100+100];grid=Image.new('RGB',(1000,75*math.ceil(len(a)/10)),'white');dr=ImageDraw.Draw(grid)
  for i,(key,(im,c,dist,margin,count)) in enumerate(a):
   x=i%10*100;y=i//10*75;dr.rectangle((x,y,x+99,y+74),outline='#ddd');dr.text((x+2,y+2),f'{batch*100+i}: {c} {count}',fill='black')
   z=im.resize((im.width*2,im.height*2));grid.paste((0,0,0),(x+50-z.width//2,y+35-z.height//2,x+50-z.width//2+z.width,y+35-z.height//2+z.height),z)
  grid.save(T/f'uncertain_{batch}.png')
if __name__=='__main__':run()

