import csv,re
from pathlib import Path
from london_codec import cpk,read,xtb
GAME=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SIIP8P/source/files/William.cpk'
CONTROL=re.compile(r'@@c#[0-9a-fA-F]{6}\||@@|<[^>]+>|\r|\n')
def tokens(s):return CONTROL.findall(s)
def load():
    unique={};total=0
    with SOURCE.open('rb') as f:
        h,rows=cpk(f);idx={(r['DirName'],r['FileName']):r for r in rows}
        enrows=[r for r in rows if r['DirName']=='Text/English']
        enrows.sort(key=lambda r:(r['FileName'] not in ('title_menu.xtb','game_control.xtb','stationary_list.xtb','record_list.xtb','challenge_list.xtb'),r['FileName']))
        for r in enrows:
            name=r['FileName'];alt={}
            for lang,code in [('German','DE'),('French','FR'),('Italian','IT'),('Spanish','ES'),('Dutch','NL')]:
                rr=xtb(read(f,idx[('Text/'+lang,name)]));alt[code]={(x[0],x[1],x[2]):x[4] for x in rr}
            for group,i,key,style,en,*_ in xtb(read(f,r)):
                total+=1
                if en in unique:unique[en]['adet']+=1;continue
                invariant=not re.search('[A-Za-z]',CONTROL.sub('',en))
                unique[en]=dict(dosya=name,grup=group,key=key,adet=1,EN=en,**{k:v.get((group,i,key),'') for k,v in alt.items()},scope='original' if invariant else 'TR',TR=en if invariant else '')
    print('unique',len(unique),'runtime',total)
    return list(unique.values())
def export():
    rows=load();out=GAME/'ceviri';out.mkdir(exist_ok=True)
    p=out/'metin.csv';assert not p.exists()
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id',*rows[0]]);w.writeheader();w.writerows({'id':j,**r} for j,r in enumerate(rows))
    print(p.name,len(rows),sum(r['scope']=='TR' for r in rows))
if __name__=='__main__':export()
