"""Actual editable pre-CMPR screen text pixels (SOURCE art remains uncopied)."""
from pathlib import Path
from PIL import Image,ImageChops
import json,hashlib,sys
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar'/'strap_native'
def sha(v):return hashlib.sha256(v).hexdigest()
def info():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def source_screen(tiles):
    im=Image.new('RGBA',(1024,512));im.paste(tiles[0],(0,0));im.paste(tiles[1],(512,0));return im
def capture():
    import strap_native as n,strap_codec as c
    BASE.mkdir(parents=True,exist_ok=True);b=c.load_source();plan={}
    for i,r in enumerate(n.load_rows()):
        offsets=c.TEX[i*2:i*2+2];tiles=[c.decode(b[p:p+131072],512) for p in offsets];a=source_screen(tiles);target=n.draw_screen(tiles,r)
        diff=ImageChops.difference(a.convert('RGB'),target.convert('RGB')).convert('RGB')
        rows=[]
        for j,(l,t,R,B) in enumerate([(0,0,1024,355),(0,355,1024,512)]):
            cr=diff.crop((l,t,R,B));bb=cr.getbbox();assert bb
            box=(bb[0]+l,bb[1]+t,bb[2]+l,bb[3]+t);src=a.crop(box);dst=target.crop(box)
            overlay=Image.new('RGBA',src.size);ov=overlay.load();ss=src.load();tt=dst.load()
            for y in range(src.height):
                for x in range(src.width):
                    if ss[x,y]!=tt[x,y]:assert tt[x,y][3]==255;ov[x,y]=tt[x,y]
            fn=f'{r["screen"]}_{j}.png';overlay.save(BASE/fn)
            rows.append({'png':fn,'box':list(box),'source_pixel_sha256':sha(src.tobytes()),'target_pixel_sha256':sha(dst.tobytes()),'painted_pixels':sum(v[3]!=0 for v in overlay.getdata())})
        plan[r['screen']]={'source_base_sha256':[sha(b[p:p+131072]) for p in offsets],'source_screen_sha256':sha(a.tobytes()),'target_screen_sha256':sha(target.tobytes()),'TR_gray':r['TR_gray'],'TR_blue':r['TR_blue'],'regions':rows}
    (BASE/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def render(tiles,row):
    p=info()[row['screen']];assert p['TR_gray']==row['TR_gray'] and p['TR_blue']==row['TR_blue']
    im=source_screen(tiles);assert sha(im.tobytes())==p['source_screen_sha256']
    for r in p['regions']:
        box=r['box'];old=im.crop(tuple(box));assert sha(old.tobytes())==r['source_pixel_sha256']
        with Image.open(BASE/r['png']) as asset:
            assert asset.mode=='RGBA' and asset.size==old.size and set(asset.getchannel('A').getdata())<={0,255}
            im.paste(asset,(box[0],box[1]),asset.getchannel('A'))
    return im
def verify():
    import strap_native as n,strap_dogrula as d,xml.etree.ElementTree as ET
    root=ROOT/'yama/riivolution';tree=ET.parse(root/'RIAP52.xml');old,stats=n.build()
    import strap_codec as c
    raw=c.load_source();padded=raw[c.PAD_START:c.SEC]+old+raw[c.SEC+c.SEC_SIZE:c.PAD_END]
    expected=(root/'RIAP52/files/Filelist.000.strap').read_bytes()
    assert expected==padded and len(padded)==c.PAD_SIZE
    d.verify(old);print('RIAP52 strap native HATA0',stats)
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
