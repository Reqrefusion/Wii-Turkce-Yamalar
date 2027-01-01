import sys,json,csv,re,hashlib
from pathlib import Path
from sonic_one import *
from PIL import ImageDraw,ImageFont
import native_visual_inputs as NI
REPORTS=B/"raporlar"
# Hand-labelled native atlas glyphs from actual local source.
LABELS=json.loads(r'''{"continue":["R","e","t","r","y"," ","?","R","e","t","u","r","n"," ","o","h","i","l","s","c","?"],"mission_title":["U","s","e"," ","j","u","m","p","t","o","r","a","c","h","g","l","i","n","!","S","D","f","C","H","A","k","B","w","ゴ","ー","ル","を","目","指","せ","d","b","y","G","R","T",",","L","W","-","I",":","M","'","v","P","E","F","Q","J"],"save_main":["S","a","v","e"," ","D","t","1","2","3","4","5","6","P","l","y","u","s","i","n","g","h","d","?","C","r","m","o","c","M","I","'","N","U","/","A","w","p","T","h","e","r"," ","i","s","a","l","d","y","g","m","t","n","v","o",".","D","u","w","c","p","M","1","?","2","3","4","5","6"],"stage_select":["U","s","e"," ","j","u","m","p","t","o","r","a","c","h","g","l","i","n","!","S","D","f","C","H","A","k","B","w","d","b","y","1","2","G","R","T",",","L","W","-","I",":","M","'","v","P","E","O","[","]","F","J","q","x","V","N","Z","?","D","o","d","g","e"," ","n","a","i","m","w","t","h","Q","u","c","k","S","p","!","R","l","r"],"info":["A","p","o","t","s"," ","c","a","n","w","b","e","l","d",".","S","g","i","M","z","u","r","H","k","C","h","-","m","E","T","f","x","Y","y","!","v","O","I","1","2","3","4","5","6","7","8","9","0","D","G","W","'","U","N","j","P"],"caution_message_ps2":["N","o","w"," ","s","a","v","i","n","g",".","D","t","r","e","m","h","y","c","d","(","P","S","2",")","M","E","O","R","Y","C","A","l","1",",","/","f","U","F","p","L","G","b","u","k"],"evil_result":["T","h","i","s"," ","e","m","r","g","n","c","y","v","a","o","t","w","l","p","u","b","k","f",".","P","d","q","H","j",",","z","!","D","G","'","S","U","L","2","3","W","E","4","N","5","-","C","B","E","N","G","S"," ","w","i","n","g"," ","b","o","t","h","a","r","m","s","l","e","d","f","L","-","R","c","u","y"],"evil_result_cla":["T","h","i","s"," ","e","m","r","g","n","c","y","v","a","o","t","w","l","p","u","b","k","f",".","P","d","q","H","j",",","z","!","D","G","'","S","U","L","2","3","W","E","4","N","5","-","C","B","E","N","G","P"," ","r","e","s"," ","t","h","a","B","u","o","n","x","y","w","i","l","d","g",".","f","2","c","m","b","G","R",",","p","4"],"evil_result_cube":["T","h","i","s"," ","e","m","r","g","n","c","y","v","a","o","t","w","l","p","u","b","k","f",".","P","d","q","H","j",",","z","!","D","G","'","S","U","L","2","3","W","E","4","N","5","-","C","B","E","N","G","P"," ","r","e","s"," ","t","h","a","B","u","o","n","a","d","R","m","i","w","l","g",".","f","2","l","c","b","G","X",",","p","4"],"save_main_ps2":["G","a","m","e"," ","D","t","1","2","3","4","5","6","P","l","a","y"," ","u","s","i","n","g","t","h","m","e","d","?","D","o","w","c","r","f","v","x","p","A","S","M","E","O","R","Y","C",".","1","2","3","4","5","6","b","N","(",")","6","7","K","B",",","8","T","U","I","L","H","k","'","G","W","S","a","v","e"," ","f","i","l","d","L","o",".","F","r","m","t","D"],"stage_call":["t","e","s","U"," ","j","u","m","p","o","a","k","y","r","w","h","g","l","i","n","!","S","c","D","f","b","z","H","A","B","-","d","C","1","0","R","G","W","v","I","'","M","x","P","5",",","F","Q","J","2","L","7","3","8"],"stage_next":["C","o","n","t","i","u","e"," ","p","l","a","y","g","?"],"telop":["A","r","i","v","e","d"," ","n","p","o","t","s","!","S","l","c","f","a",".","H","h","g","k","b","u","N",",","m","y","T","C","M","z","O","w","G","E","F","-","V","x","U","?","D","(","P","2",")","j","'",":","W","R","+","\""]}''')
FONT=Path(r'C:\Windows\Fonts\arial.ttf')
SELECT=['continue','stage_next','save_main','mission_title','stage_call','stage_select','info','telop']
def norm(s):return re.sub(r' +',' ',s).strip()
def decode(ids,l):return ''.join(l[i-10] if i>=10 else '\n' if i==0 else f'[{i}]' for i in ids)
def rows(src):
 for stem in SELECT:
  path=src/'font'/f'{stem}.onz';data=path.read_bytes();p,n,b,ft,it=next(walk_sheets(lz11dec(data)));g=fco(b);tex,gl=fte(ft);L=LABELS[stem];assert len(gl)==len(L)
  for gi,(group,cells) in enumerate(g):
   for ci,(cell,ids,st) in enumerate(cells):
    yield stem,gi,ci,group,cell,decode(ids,L),','.join(map(str,ids)),hashlib.sha256(data).hexdigest()
def textwrap_lines(s,old):
 # Preserve blank prefix lines and actual content line count; distribute words without breaking words.
 lead=len(old)-len(old.lstrip('\n'));tail=len(old)-len(old.rstrip('\n'))
 if not old.strip():return old
 count=max(1,old.count('\n')+1-lead-tail)
 if '\n' in s:return '\n'*lead+s+'\n'*tail
 words=s.split();parts=[]
 for k in range(count-1):
  if not words:parts.append('');continue
  target=len(' '.join(words))/(count-k);j=1
  while j<len(words)-count+k+1 and abs(len(' '.join(words[:j+1]))-target)<abs(len(' '.join(words[:j]))-target):j+=1
  parts.append(' '.join(words[:j]));words=words[j:]
 parts.append(' '.join(words));return '\n'*lead+'\n'.join(parts)+'\n'*tail
def translations():
 p=B/'ceviri'/'core.csv'
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def cellfont(st):
 return next(v for a,b,t,v in st if t==1)
def newid(fontsize,c,tex,gl,labels,items,cache,atlas_state,asset=None):
 key=(fontsize,c)
 if key in cache:return cache[key]
 H=fontsize*1.125
 candidates=[]
 for i,ch in enumerate(labels):
  if ch!=c:continue
  ix,u0,v0,u1,v1=gl[i];w,h=tex[ix][1:]
  if c==' ':
   dist=abs((u1-u0)*w-fontsize*.5)
  else:dist=abs((v1-v0)*h-H)
  candidates.append((dist,i+10))
 if candidates and min(candidates)[0]<0.2:
  result=min(candidates)[1];cache[key]=result;return result
 if asset is not None:
  result=NI.core_record(asset,fontsize,c,tex,gl,atlas_state);cache[key]=result;return result
 f=ImageFont.truetype(str(FONT),fontsize)
 wid=fontsize*.5 if c==' ' else math.ceil(f.getlength(c)+fontsize*.4)
 hi=math.ceil(H)
 if not atlas_state or atlas_state[-1][3]+hi>256:
  im=Image.new('L',(256,256),0);name=f'tr_atlas_{len(atlas_state):03}'
  tex.append((name,256,256));atlas_state.append([im,len(tex)-1,0,0,0])
 a=atlas_state[-1]
 if a[2]+wid+2>256:
  a[3]+=a[4]+2;a[2]=0;a[4]=0
 if a[3]+hi>256:
  im=Image.new('L',(256,256),0);name=f'tr_atlas_{len(atlas_state):03}'
  tex.append((name,256,256));a=[im,len(tex)-1,0,0,0];atlas_state.append(a)
 x,y=a[2],a[3]
 if c==' ':gl.append((a[1],0.0,0.0,wid/256,0.0))
 else:
  draw=ImageDraw.Draw(a[0]);draw.text((x+fontsize*.2,y+fontsize*.86),c,font=f,fill=255,anchor='ls')
  gl.append((a[1],x/256,y/256,(x+wid)/256,(y+H)/256))
  a[2]+=wid+2;a[4]=max(a[4],hi)
 result=len(gl)+9;cache[key]=result;return result
def build(src,out):
 vals=translations();fields=['file','group_index','cell_index','group','cell','EN','ids','sha256']
 expected=list(rows(src));assert len(vals)==len(expected)
 by=collections.defaultdict(list)
 for r,e in zip(vals,expected):
  assert tuple(r[k] for k in fields)==tuple(map(str,e)),(r,e)
  if r['TR'] and r['TR']!=r['EN']:by[r['file']].append(r)
 for stem,changed in by.items():
  path=src/'font'/f'{stem}.onz';_,n,b,ft,it=next(walk_sheets(lz11dec(path.read_bytes())))
  groups=fco(b);tex,gl=fte(ft);labels=LABELS[stem];cache={};atlases=[];asset=NI.core_plan(stem,it,n)
  for r in changed:
   cell=groups[int(r['group_index'])][1][int(r['cell_index'])];old=cell[1];styles=cell[2];size=cellfont(styles)
   tr=r['TR'];assert tr.count('\n')==r['EN'].count('\n'),r
   ids=[0 if c=='\n' else newid(size,c,tex,gl,labels,it,cache,atlases,asset) for c in tr]
   assert all(x[0]==0 and x[1]==len(old)-1 for x in styles),r
   cell[1]=ids
   for st in styles:st[1]=len(ids)-1
  # Include all Turkish alphabet-specific glyphs, even when some are not used in this sheet.
  for c in 'ÇĞİÖŞÜçğıöşü':newid(size,c,tex,gl,labels,it,cache,atlases,asset)
  from core_glyph_repair import repair
  for atlas in atlases:atlas[0]=repair(stem,atlas[1],atlas[0])
  repl={n:pack_fco(groups),n[:-4]+'.fte':pack_fte(tex,gl)}
  data=pack_one([(name,repl.get(name,d)) for name,d in it]+[(tex[a[1]][0]+'.gvr',pack_gvr(a[0])) for a in atlases])
  outpath=out/'font'/f'{stem}.onz';outpath.parent.mkdir(parents=True,exist_ok=True);outpath.write_bytes(lz11enc(data))
  manifest=REPORTS/'glyph_map.json';manifest.parent.mkdir(exist_ok=True)
  glyphmap=json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else {}
  glyphmap[stem]={str(i):c for (fs,c),i in cache.items() if i>=len(labels)+10}
  manifest.write_text(json.dumps(glyphmap,ensure_ascii=False,indent=2),encoding='utf-8')
  print(stem,len(changed),len(gl)-len(labels),len(atlases),outpath.stat().st_size)
  # Independently parse the packed bytes and verify text tables, original atlas data and exact untouched entries.
  actual=one(lz11dec(outpath.read_bytes()))
  assert dict(actual)[n]==repl[n] and dict(actual)[n[:-4]+'.fte']==repl[n[:-4]+'.fte']
  assert all(dict(actual)[k]==v for k,v in it if k not in repl)
  assert fco(dict(actual)[n])==groups
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser();a.add_argument('--source',type=Path,default=DEFAULT);a.add_argument('--out',type=Path,default=B/'yama'/'riivolution'/'RSVP8P'/'files'/'one_wii_lUS');args=a.parse_args();build(args.source,args.out)

