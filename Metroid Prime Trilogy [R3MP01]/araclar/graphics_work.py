"""Native text-only I4 and CMPR editable inputs for current patch."""
from pathlib import Path
from PIL import Image
import json,hashlib,csv,struct,sys
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar'/'graphics_native'
def sha(b):return hashlib.sha256(b).hexdigest()
def plan():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def mask_for(raw,text):
    p=plan()['home'][sha(raw)+'|'+text]
    with Image.open(BASE/p['png']) as m:
        assert m.mode=='L' and list(m.size)==p['size'] and all(v%17==0 for v in m.getdata())
        return m.copy()
def apply_home(raw,text):
    import home_menu as h
    im,off,w,hh=h.padded(raw);mask=mask_for(raw,text);assert mask.size==(w,hh)
    im.paste(mask,(0,0));W,H=im.size;out=bytearray(raw[:off])
    for y in range(0,H,8):
        for x in range(0,W,8):
            for yy in range(y,y+8):
                for xx in range(x,x+8,2):
                    out.append(im.getpixel((xx,yy))//17*16+im.getpixel((xx+1,yy))//17)
    assert len(out)==len(raw);return bytes(out)
def title_mask(row):
    p=plan()['title'];assert row['source_sha256']==p['source_sha256'] and row['TR']==p['TR']
    with Image.open(BASE/p['png']) as im:
        assert im.mode=='L' and im.size==(160,32)
        canvas=Image.new('L',(256,32));canvas.paste(im,(48,0));return canvas
def capture():
    import home_menu as h,title_native as tn,title_dogrula as td
    from pak_codec import S,package,extract_member
    BASE.mkdir(parents=True,exist_ok=True);outdir=ROOT/'yama/riivolution/R3MP01/files'
    outputs=h.build_home();assert all((outdir/path).read_bytes()==data for path,data in outputs.items())
    raw=(h.SOURCE/h.PATHS[0]).read_bytes();target=outputs[h.PATHS[0]];ent=h.u8_entries(raw);rows=list(csv.DictReader((ROOT/'ceviri/home_labels.csv').open(encoding='utf-8-sig')))
    proof={}
    for r in rows:
        if r['EN']==r['TR']:continue
        _,o,n=ent[r['member']];a,b=raw[o:o+n],target[o:o+n]
        assert sha(a)==r['source_sha256']
        key=sha(a)+'|'+r['TR']
        if key in proof:
            assert proof[key]['target_sha256']==sha(b)
            proof[key]['members'].append(r['member']);continue
        im,off,w,hh=h.padded(b);fn=f'home_{len(proof):02d}.png';vis=im.crop((0,0,w,hh));vis.save(BASE/fn)
        icons=[]
        if r['TR']=='Aynı anda ① ve ②':
            old,_,_,_=h.padded(a);t0=h.serif_mask('Aynı anda',26);t1=h.serif_mask('ve',26);left=(w-t0.width-24-t1.width-24-36)//2;i0=left+t0.width+12;i2=i0+24+12+t1.width+12
            for x,y in [(284,i0),(380,i2)]:
                assert old.crop((x,0,x+24,hh)).tobytes()==vis.crop((y,0,y+24,hh)).tobytes()
                icons.append([x,y,24])
        proof[sha(a)+'|'+r['TR']]={'png':fn,'size':[w,hh],'members':[r['member']],'source_sha256':sha(a),'target_sha256':sha(b),'source_archive_sha256':sha(raw),'offset':off,'icons':icons}
    assert len(proof)==23 and sum(len(p["members"]) for p in proof.values())==24
    title_rows=tn.rows();rr=title_rows[0];m=tn.mask(rr);fn='title_roi.png';m.crop((48,0,208,32)).save(BASE/fn)
    actual={}
    for r in title_rows:
        path,i=r['pak'],int(r['member']);a=(S/path).read_bytes();b=(outdir/path).read_bytes();src=extract_member(a,package(a),i);dst=extract_member(b,package(b),i);assert tn.patch(src,r)==dst[:4108];actual[path,i]=dst
    td.verify(patched=actual)
    (BASE/'plan.json').write_text(json.dumps({'home':proof,'title':{'png':fn,'source_sha256':rr['source_sha256'],'TR':rr['TR'],'native_ROI':[48,0,208,32],'members':[[r['pak'],r['member']] for r in title_rows]}},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def verify():
    import home_menu as h,home_dogrula as d,title_native as tn,title_dogrula as td
    from pak_codec import S,package,extract_member
    outdir=ROOT/'yama/riivolution/R3MP01/files';home=h.build_home()
    assert all((outdir/k).read_bytes()==v for k,v in home.items());print('HOME',d.verify_home(ROOT,h.SOURCE,home))
    actual={}
    for r in tn.rows():
        path,i=r['pak'],int(r['member']);a=(S/path).read_bytes();b=(outdir/path).read_bytes();src=extract_member(a,package(a),i);dst=extract_member(b,package(b),i);assert tn.patch(src,r)==dst[:4108];actual[path,i]=dst
    print('TITLE',td.verify(patched=actual),'HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
