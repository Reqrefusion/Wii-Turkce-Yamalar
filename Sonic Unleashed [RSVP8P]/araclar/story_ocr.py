import csv,json,sys,collections,hashlib,math
import numpy as np
from sonic_one import *
from yama_uret import LABELS,SELECT
from PIL import ImageDraw
T=DEFAULT.parents[3]/'sample'
NPC={
'npctalk_talk_Mykonos_Day_20':list("Oh, elo.Sayd iuftrm?GngskcqwpHDIb'v!TMNALFxAlexisLambroChpGgEc".replace('d i','di')),
'npctalk_talk_Eu_Day_100':list("Hm? You'relkingfsabtyG,Ihvc.DwSd\"-!BpRTWOAxFPNLLucialpoItAsnDeOPrf kTChmy")
}
NPC['npctalk_talk_Mykonos_Day_20']=["O","h",","," ","e","l","o",".","S","a","y","d","i","u","f","t","r","m","?","G","n","g","s","k","c","q","w","p","H","D","I","b","'","v","!","T","M","N","A","L","F","x","A","l","e","x","i","s","L","a","m","b","r","o","C","h","p","G","g","E","c"]
NPC['npctalk_talk_Eu_Day_100']=["H","m","?"," ","Y","o","u","'","r","e","l","k","i","n","g","f","s","a","b","t","y","G",",","I","h","v","c",".","D","w","S","d",'"',"-","!","B","p","R","T","W","O","A","x","F","P","N","L","L","u","c","i","a","l","p","o","I","t","A","s","n","D","e","O","P","r","f"," ","k","T","C","h","m","y"]
def features(img):
 if img is None:return None
 a=np.asarray(img.resize((24,24),Image.Resampling.BILINEAR),dtype=np.float32)/255
 a=a.flatten()
 # Weight aspect-ratio and glyph height in ink px; characters with similar
 # shape but different dimensions (l, I, i) otherwise confuse.
 return np.concatenate((a,np.array([math.log(img.width/img.height)*3,math.log(img.height)*1.8,math.log(img.width)*1.3],dtype=np.float32)))
def get_sheet(path):
 for pre,n,b,ft,it in walk_sheets(lz11dec(path.read_bytes())):
  try:
   g=fco(b);t,r=fte(ft);imgs=glyph_images(t,r,it)
  except Exception:continue
  yield pre,n,g,t,r,imgs
def run():
 tags=[];featureset=[]
 for p in sorted(DEFAULT.rglob('*.onz')):
  if p.stem not in SELECT and p.stem not in NPC:continue
  l=NPC.get(p.stem,LABELS.get(p.stem))
  for pre,n,g,t,r,imgs in get_sheet(p):
   assert len(imgs)==len(l),(p,len(imgs),len(l))
   for img,c in zip(imgs,l):
    if img is not None:
     tags.append(c);featureset.append(features(img))
 f=np.stack(featureset)
 # classify and report all inferred glyphs; low-confidence distinct images for manual review.
 allrows=[];uncertain={};stats=collections.Counter()
 for p in sorted(DEFAULT.rglob('*.onz')):
  if p.parent.name=='font':continue
  for pre,n,g,t,r,imgs in get_sheet(p):
   L=[];conf=[]
   for idx,img in enumerate(imgs):
    if img is None:L.append(' ');conf.append(0);continue
    feat=features(img);dist=np.sum((f-feat)**2,axis=1)
    order=np.argsort(dist);j=order[0];other=next((k for k in order if tags[k]!=tags[j]),order[-1])
    best=float(dist[j]);margin=float(dist[other]-best);c=tags[j]
    # ambiguous l/I and punctuation are manually checked after lexical decode.
    conf.append(round(best,3));L.append(c)
    if best>6 or margin<0.5:
     im=img.resize((16,16));key=hashlib.sha1(im.tobytes()+bytes([min(img.width,255),min(img.height,255)])).hexdigest()[:10]
     if key not in uncertain:uncertain[key]=[img,c,best,margin,0]
     uncertain[key][4]+=1
   for gi,(group,cells) in enumerate(g):
    for ci,(cell,ids,st) in enumerate(cells):
     s=''.join(L[i-10] if i>=10 else '\n' if i==0 else f'[{i}]' for i in ids)
     allrows.append([str(p.relative_to(DEFAULT)).replace('\\','/'),'/'.join(pre),n,gi,ci,group,cell,s,','.join(map(str,ids))])
   stats['sheets']+=1;stats['glyphs']+=len(r)
 print('stats',stats,'rows',len(allrows),'distinct',len(set(x[7] for x in allrows)),'uncertain',len(uncertain))
 out=T/'story_ocr.csv'
 with out.open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp);w.writerow(['file','inner','fco','group_idx','cell_idx','group','cell','EN','ids']);w.writerows(allrows)
 rank=sorted(uncertain.items(),key=lambda kv:(-kv[1][4],-kv[1][2]))
 for batch in range(min(6,math.ceil(len(rank)/100))):
  a=rank[batch*100:batch*100+100];grid=Image.new('RGB',(1000,75*math.ceil(len(a)/10)),'white');dr=ImageDraw.Draw(grid)
  for i,(key,(img,c,dist,margin,count)) in enumerate(a):
   x=i%10*100;y=i//10*75;dr.rectangle((x,y,x+99,y+74),outline='#ddd');dr.text((x+2,y+2),f'{batch*100+i}: {c} {count}',fill='black')
   z=img.resize((img.width*2,img.height*2));grid.paste((0,0,0),(x+50-z.width//2,y+35-z.height//2,x+50-z.width//2+z.width,y+35-z.height//2+z.height),z)
  grid.save(T/f'uncertain_{batch}.png')
 (T/'uncertain_keys.json').write_text(json.dumps([k for k,v in rank]),encoding='utf8')
if __name__=='__main__':run()

