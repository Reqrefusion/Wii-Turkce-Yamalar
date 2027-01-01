"""Independent Wii GX CMPR block bounding validation; 4 unique + 2 proven aliases."""
import csv,hashlib,struct,collections,json,io
from PIL import Image
def verify_strap(root,source,out):
    grouped=collections.defaultdict(list)
    for r in csv.DictReader((root/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')):grouped[r['file']].append(r)
    folder=root/'varliklar/ui_native';plan=json.loads((folder/'ui_plan.json').read_text(encoding='utf8'));assert len(plan['strap'])==16
    paths=set();unique=total=0;seen=set()
    for name,rs in grouped.items():
        path='files/strap/'+name;a=(source/path).read_bytes();b=(out/path).read_bytes()
        h=hashlib.sha256(a).hexdigest();assert h not in seen;seen.add(h)
        assert len(a)==len(b) and a[:128]==b[:128]
        restored=bytearray(b);changes=0;rows=set()
        for r in rs:
            idx=int(r['texture']);ptr=struct.unpack_from('>I',a,12+8*idx)[0];height,width,fmt,offset=struct.unpack_from('>HHII',a,ptr)
            x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
            wide=width==853;style=r['style'];gray=style=='gray'
            expected=((376 if wide else 272,224,708 if wide else 600,276) if idx==0 else (400 if wide else 296,224,708 if wide else 600,324)) if gray else (144 if wide else 40,360,716 if wide else 608,440)
            assert (x0,y0,x1,y1)==expected and (idx,style) not in rows and h==r['sha'] and fmt==14
            rows.add((idx,style));assert r['EN'] and r['TR']
            count=0
            for ty in range((height+7)//8):
                for tx in range((width+7)//8):
                    for k in range(4):
                        x,y=tx*8+k%2*4,ty*8+k//2*4
                        if x0<=x<x1 and y0<=y<y1:
                            off=offset+(ty*((width+7)//8)+tx)*32+8*k
                            count+=a[off:off+8]!=b[off:off+8]
                            restored[off:off+8]=a[off:off+8]
            g=plan['strap']['|'.join(r[k] for k in ('file','texture','x0','y0','x1','y1'))];assert g['source_sha256']==h and g['roi']==list(expected) and g['texture']==[width,height,offset] and g['labels']=={k:r[k] for k in ('EN','TR','style')}
            def ordered(data):
                return b''.join(data[k:k+8] for yy in range(y0,y1,4) for xx in range(x0,x1,4) for k in [offset+((yy//8)*((width+7)//8)+xx//8)*32+((yy%8)//4*2+(xx%8)//4)*8])
            assert hashlib.sha256(ordered(a)).hexdigest()==g['source_blocks_sha256'];base=(folder/g['native']).read_bytes();assert hashlib.sha256(base).hexdigest()==g['baseline_cmpr_sha256']
            with Image.open(folder/g['mask']) as im:
                assert im.format=='PNG' and im.mode=='RGBA' and im.size==(x1-x0,y1-y0)
                if hashlib.sha256(im.tobytes()).hexdigest()==g['baseline_rgba_sha256']:expected_blocks=base
                else:
                    bio=io.BytesIO();im.save(bio,format='DDS',pixel_format='DXT1');dds=bio.getvalue();assert dds[84:88]==b'DXT1';q=bytearray()
                    for j in range(128,len(dds),8):
                        c,z,ix=struct.unpack_from('<HHI',dds,j);rev=0
                        for k in range(16):rev=(rev<<2)|((ix>>(2*k))&3)
                        q.extend(struct.pack('>HHI',c,z,rev))
                    expected_blocks=bytes(q)
            assert ordered(b)==expected_blocks
            assert count>0;changes+=count
        assert len(rows)==4 and bytes(restored)==a
        paths.add(path);unique+=changes;total+=changes
        if '_us' not in name:
            alias=path.replace('.tpl','_eu.tpl');assert (source/alias).read_bytes()==a and (out/alias).read_bytes()==b
            paths.add(alias);total+=changes
    assert len(paths)==6 and len(seen)==4
    print('STRAP HATA 0: 4 native unique TPLs, 2 exact aliases; 16 unique/24 physical rectangles,',unique,'unique/',total,'physical CMPR blocks; all outside bytes exact')
    return paths
