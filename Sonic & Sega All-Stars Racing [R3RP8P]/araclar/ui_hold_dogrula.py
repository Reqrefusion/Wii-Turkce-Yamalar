"""Independent native HOLD label verification; no shared renderer."""
import csv,hashlib,struct
from pathlib import Path
G=Path(__file__).resolve().parents[1]
FILES={f'Resource/SumoToolResources/Ingame/{base}_{lang}.stz' for base in ('CommonHud','CommonHud_4_3') for lang in ('EN','US')}
def rows():
    with (G/'ceviri/ui_hold.csv').open(encoding='utf-8-sig',newline='') as f:return {int(r['hash'],16):r for r in csv.DictReader(f)}
def alpha(raw,w,n,x,y):
    a=n+32*((y//8)*(w//8)+x//8)+4*(y%8)+(x%8)//2
    v=raw[a]
    return v&15 if x%2 else v>>4
def check(k,record,old,new,r):
    assert len(old)==len(new) and hashlib.sha256(old).hexdigest()==r['source_sha']
    assert record[1:6]==(2,100,100,112,104)
    w,h,n=record[4],record[5],record[9];assert n==w*h//2 and len(old)==n*2
    color=set();changedblocks=0
    for y in range(64,80,4):
        for x in range(16,84,4):
            q=((y//8)*(w//8)+x//8)*32+8*((y%8)//4*2+(x%8)//4)
            color.update(range(q,q+8));changedblocks+=old[q:q+8]!=new[q:q+8]
    assert changedblocks>0
    diff={j for j,(a,b) in enumerate(zip(old[:n],new[:n])) if a!=b}
    assert diff<=color
    alpha_hits=0;visible=0;oldvisible=0
    for y in range(h):
        for x in range(w):
            a,b=alpha(old,w,n,x,y),alpha(new,w,n,x,y)
            if 16<=x<84 and 61<=y<80:
                alpha_hits+=a!=b;visible+=b>0;oldvisible+=a>0
                if y<64:assert b==0
            else:assert a==b
    assert alpha_hits and visible and oldvisible
    return changedblocks,alpha_hits
