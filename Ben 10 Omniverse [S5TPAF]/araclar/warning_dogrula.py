"""Independent native RGB5A3 safety screen proof, including exact regional aliases."""
import csv,hashlib,struct,collections
from loc_codec import GAME,ROOT
SOURCE=ROOT.parent/'warning';PREFIX='files/Warning/'
def verify_warning(out):
    grouped=collections.defaultdict(list)
    for r in csv.DictReader((GAME/'ceviri/warning.csv').open(encoding='utf-8-sig',newline='')):grouped[r['file']].append(r)
    seen=set();paths=set();changed=protected=0
    assert set(grouped)=={'warning_eng.tpl','warningExt_eng.tpl'}
    for name,rs in grouped.items():
        p=PREFIX+name;q=p.replace('.tpl','EU.tpl')
        a=(SOURCE/p).read_bytes();b=(out/p).read_bytes()
        assert a==(SOURCE/q).read_bytes() and b==(out/q).read_bytes()
        h=hashlib.sha256(a).hexdigest();assert h not in seen;seen.add(h)
        assert len(a)==len(b)==614464 and a[:64]==b[:64]
        assert struct.unpack_from('>HHII',a,20)==(480,640,5,64)
        restored=bytearray(b);styles=set()
        for r in rs:
            assert r['sha']==h and r['style'] not in styles and r['EN'] and r['TR'];styles.add(r['style'])
            x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
            expected=(272,224,600,276) if name=='warning_eng.tpl' else (294,224,600,324)
            if r['style']=='cyan':expected=(40,360,610,438)
            assert (x0,y0,x1,y1)==expected
            count=0
            for ty in range(120):
                for tx in range(160):
                    tile=64+32*(ty*160+tx)
                    for k in range(16):
                        x,y=tx*4+k%4,ty*4+k//4
                        if not(x0<=x<x1 and y0<=y<y1):continue
                        off=tile+2*k;v=int.from_bytes(a[off:off+2],'big')
                        red,blue=((v>>10)&31,v&31) if v&0x8000 else ((v>>8)&15,v&15)
                        if r['style']=='cyan' and red>blue:
                            assert a[off:off+2]==b[off:off+2];protected+=1
                        count+=a[off:off+2]!=b[off:off+2];restored[off:off+2]=a[off:off+2]
            assert count>1000;changed+=count
        assert styles=={'gray','cyan'} and bytes(restored)==a
        from native_work import warning_apply
        assert warning_apply(a,rs)==b
        paths.update((p,q))
    # Confirm exact source FST destinations in the recorded WIT disk listing.
    inv=set((GAME.parent/'raporlar/dosya-listeleri/S5TPAF.txt').read_text(encoding='utf-8-sig').splitlines())
    assert all('./'+p in inv for p in paths)
    assert len(paths)==4
    print('WARNING HATA 0: 2 unique/4 physical TPLs, 4 unique/8 physical rectangles;',changed,'unique/',changed*2,'physical changed pixels;',protected,'warm pixels exact, all outside bytes exact')
    return paths
