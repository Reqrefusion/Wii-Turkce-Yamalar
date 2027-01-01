import csv,re
from avatar_codec import *
CONTROL=re.compile(r'[\u0400-\u052f]|<[^>]+>|[\r\n]')
def tokens(s):return CONTROL.findall(s)
def extract():
    unique={};total=0
    paths=sorted((SOURCE/'Data').glob('*_en_*.pak'),key=lambda p:(not p.name.startswith(('boot','mainmenu')),p.name))
    for p in paths:
        d=p.read_bytes();alt={}
        if '_normal' in p.name:
            for lang in ('de','nl'):
                q=p.with_name(p.name.replace('_en_',f'_{lang}_'))
                if q.exists():
                    b=q.read_bytes();alt[lang]={(r[0],x[0]):x[3] for r in pak(b) if r[0].endswith('.str') for x in strtab(data(b,r))[0]}
        for row in pak(d):
            nam=row[0]
            if not nam.endswith('.str'):continue
            for key,off,flags,en,*_ in strtab(data(d,row))[0]:
                total+=1
                if en in unique:unique[en]['adet']+=1;continue
                original=not re.search('[A-Za-z]',CONTROL.sub('',en))
                unique[en]=dict(dosya=p.name,kaynak=nam,key=hex(key),adet=1,EN=en,DE=alt.get('de',{}).get((nam,key),''),NL=alt.get('nl',{}).get((nam,key),''),scope='original' if original else 'TR',TR=en if original else '')
    print('unique',len(unique),'physical',total)
    return list(unique.values())
def export():
    rows=extract();out=GAME/'ceviri';out.mkdir(exist_ok=True)
    p=out/'metin.csv';assert not p.exists()
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id',*rows[0]]);w.writeheader();w.writerows({'id':j,**r} for j,r in enumerate(rows))
    print(p.name,len(rows),sum(r['scope']=='TR' for r in rows))
if __name__=='__main__':export()
