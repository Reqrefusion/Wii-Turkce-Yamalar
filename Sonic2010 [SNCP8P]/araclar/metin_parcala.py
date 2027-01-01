import csv,re,sys
from pathlib import Path
from colours_codec import *
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\SNCP8P\source\files\sonic2010_0.cpk')
def scan():
 with SOURCE.open('rb') as f:
  h,rows=cpk(f);seen=set();records=[]
  for r in rows:
   n=r['FileName']
   if n in seen or not re.fullmatch(r'ev\d+_seq\.arc|warning\.arc|hint_stg_e\.arc',n):continue
   seen.add(n);d=read(f,r)
   for a,o,l,_ in u8(d):
    if a.endswith('_e.xtb') or n=='hint_stg_e.arc' and a.endswith('.xtb'):
     for group,i,key,style,en,at,end in xtb(d[o:o+l]):
      records.append((n,a,group,i,key,style,en))
 return records
def main():
 rec=scan();uniq={};tot=0
 for a,b,g,i,k,s,t in rec:
  if not t:continue
  if t in uniq:continue
  uniq[t]=(a,b,g,i,k,s,t)
 print(len(rec),'physical',len(uniq),'unique nonempty')
 out=ROOT/'ceviri';out.mkdir(exist_ok=True)
 vals=list(uniq.values())
 p=out/'metin.csv';assert not p.exists()
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(('ID','ARCHIVE','MEMBER','GROUP','INDEX','KEY','STYLE','EN','TR'))
  for j,(a,b,g,i,k,s,t) in enumerate(vals):w.writerow((j,a,b,g,i,k,s,t,''))
if __name__=='__main__':main()
