"""Independent native proof: mask only documented CMPR text columns."""
import csv,collections,hashlib

def verify_icons(root,base,patch,unpack,tex):
    grouped=collections.defaultdict(list)
    with (root/'ceviri/menu_icon_labels.csv').open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):grouped[row['bank']].append(row)
    changed=0;labels=0
    for bank,rows in grouped.items():
        old=unpack((base/bank).read_bytes());new=unpack((patch/bank).read_bytes())
        assert len(old)==len(new) and tex(old)==tex(new);masked=bytearray(new);infos=tex(old);seen=set()
        for r in rows:
            idx=int(r['texture']);assert idx not in seen;seen.add(idx)
            w,h,fmt,o,n=infos[idx];x0,y0,x1,y1=(int(r[k]) for k in ('x0','y0','x1','y1'))
            press=r['style']=='press'
            if press:
                assert (x0,y0,x1,y1)==(0,0,240,32) and (w,h,fmt)==(240,32,14)
                # The original button texture must remain outside these selected bytes.
                assert infos[4][:3]==(32,32,14)
                # Left segment must use only the precise native transparent donor.
                for j in range(4):
                    a=o+j*30*32
                    donor=old[a+12*32:a+13*32]
                    assert new[a:a+11*32]==donor*11
                    assert new[a+11*32:a+16*32]==old[a+11*32:a+16*32]
            else:
                assert (x0,y0,x1,y1)==(32,0,w,h) and fmt==14 and w%8==0 and h==32
            assert hashlib.sha256(old[o:o+n]).hexdigest()==r['source_sha256'] and r['EN']!=r['TR']
            local=0
            for j in range(h//8):
                for i in range(w//8):
                    a=o+(j*(w//8)+i)*32;b=a+32
                    if old[a:b]!=new[a:b]:
                        assert (i<11 or i>=16) if press else i>=4,(bank,idx,i,j);masked[a:b]=old[a:b];local+=1
            assert local>0;changed+=local;labels+=1
        assert bytes(masked)==old,(bank,'other artwork or metadata changed')
    print('ICON HATA 0:',labels,'labels;',changed,'changed CMPR blocks; all icon and other bank bytes exact')
    return set('/'+x for x in grouped)
