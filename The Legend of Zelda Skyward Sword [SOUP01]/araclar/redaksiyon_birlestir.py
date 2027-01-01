"""Merge separately reviewed translation shards without modifying any source columns."""
import argparse,csv,hashlib,io,os,re,tempfile
from pathlib import Path
GAME=Path(__file__).resolve().parents[1]
MASTER=GAME/'ceviri/msbt/SOUP01.csv'
TAG=re.compile(r'⟦MSBT:[0-9A-F]+⟧')
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('shards',nargs='+',type=Path)
    parser.add_argument('--first',type=int,default=5500)
    parser.add_argument('--last',type=int,default=7706)
    parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args()
    raw=MASTER.read_bytes();rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'),newline='')))
    assert len(rows)==7707
    seen=set();patch={};hashes={}
    for p in args.shards:
        old=p.read_bytes();hashes[p]=sha(old)
        rr=list(csv.DictReader(io.StringIO(old.decode('utf-8-sig'),newline='')))
        assert rr and set(rr[0])=={'index','anahtar','EN','TR','old_tr_sha256'},p
        for r in rr:
            i=int(r['index']);assert args.first<=i<=args.last and i not in seen,(p,i)
            seen.add(i);ref=rows[i]
            assert (r['anahtar'],r['EN'])==(ref['anahtar'],ref['EN']),('source changed',i)
            assert r['old_tr_sha256'].lower()==sha(ref['TR'].encode('utf8')),('concurrent translation changed',i)
            if not r['EN']:assert not r['TR'],('original empty',i)
            elif not r['TR'].strip():assert not ref['TR'].strip(),('unexpected empty',i)
            if r['TR'].strip():
                assert TAG.findall(r['EN'])==TAG.findall(r['TR']),('tags',i)
                assert r['EN'].count('\\n')==r['TR'].count('\\n'),('LF',i)
                assert r['EN'].count('\\r')==r['TR'].count('\\r'),('CR',i)
            patch[i]=r['TR']
    expected=set(range(args.first,args.last+1))
    assert seen==expected,('missing/extra',sorted(expected-seen)[:20],sorted(seen-expected)[:20])
    changed=sum(rows[i]['TR']!=tr for i,tr in patch.items())
    for i,tr in patch.items():rows[i]['TR']=tr
    for i,r in enumerate(rows):
        if r['TR'].strip():
            assert TAG.findall(r['EN'])==TAG.findall(r['TR']) and r['EN'].count('\\n')==r['TR'].count('\\n') and r['EN'].count('\\r')==r['TR'].count('\\r'),('master controls',i)
    assert MASTER.read_bytes()==raw and all(sha(p.read_bytes())==h for p,h in hashes.items()),'concurrent input changes'
    print('HATA 0, range',args.first,args.last,'reviewed',len(seen),'changed',changed,'before',sha(raw))
    if args.check_only:return
    out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=['anahtar','EN','TR']);w.writeheader();w.writerows(rows)
    data=out.getvalue().encode('utf-8-sig')
    with tempfile.NamedTemporaryFile(dir=MASTER.parent,delete=False) as tmp:tmp.write(data);temp=Path(tmp.name)
    try:
        assert MASTER.read_bytes()==raw and all(sha(p.read_bytes())==h for p,h in hashes.items())
        os.replace(temp,MASTER)
    finally:
        if temp.exists():temp.unlink()
    print('merged SHA256',sha(data))
if __name__=='__main__':main()
