"""Native alpha masks and exact bitmap metrics from the twelve historical alias cells."""
from pathlib import Path
from PIL import Image
import json,hashlib,numpy as np,io,sys
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'varliklar'/'bitmap_font'
def sha(data):return hashlib.sha256(data).hexdigest()
def info():return json.loads((BASE/'plan.json').read_text(encoding='utf-8'))
def capture():
    import yama_uret as y
    BASE.mkdir(parents=True,exist_ok=True);result={}
    src=y.KAYNAK/'DATA'/y.DISC_FONT;dst=y.YAMA/'riivolution'/y.ID6/y.DISC_FONT
    for name,a in y.FONTLAR.items():
        x=src/a['tga'];z=src/a['bmp'];xt=dst/a['tga'];zt=dst/a['bmp']
        old=np.array(Image.open(x).convert('RGBA'));new=np.array(Image.open(xt).convert('RGBA'))
        b0=np.array(Image.open(z).convert('RGB'));b1=np.array(Image.open(zt).convert('RGB'))
        mask_out=np.zeros(old.shape[:2],bool);rows=[]
        for tr,alias in y.ALIAS.items():
            l,t,r,b=a['kutular'][alias];roi=new[t:b+1,l:r+1];metrics=b1[t:b+1,l:r+1]
            assert not mask_out[t:b+1,l:r+1].any()
            mask_out[t:b+1,l:r+1]=True
            green=np.all(metrics==(0,255,0),axis=2);ys,xs=np.where(green);w=int(xs.max())+1
            assert ys.min()==xs.min()==0 and ys.max()==b-t and np.all(roi[:,:,:3]==a['rgb'])
            im=Image.fromarray(roi[:,:,3],'L');fn=f'{name}_{ord(tr):04x}.png';im.save(BASE/fn)
            assert im.getbbox()
            rows.append({'text':tr,'native_alias':alias,'roi':[l,t,r,b],'source_pixel_sha256':sha(old[t:b+1,l:r+1].tobytes()),'source_metric_sha256':sha(b0[t:b+1,l:r+1].tobytes()),'metric_width':w,'png':fn,'target_alpha_sha256':sha(roi[:,:,3].tobytes())})
        assert np.array_equal(old[~mask_out],new[~mask_out]) and np.array_equal(b0[~mask_out],b1[~mask_out])
        result[name]={'tga':a['tga'],'bmp':a['bmp'],'rgb':list(a['rgb']),'source_tga':sha(x.read_bytes()),'source_bmp':sha(z.read_bytes()),'target_tga':sha(xt.read_bytes()),'target_bmp':sha(zt.read_bytes()),'glyphs':rows}
    (BASE/'plan.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def glyph(name,tr):
    q=next(g for g in info()[name]['glyphs'] if g['text']==tr)
    l,t,r,b=q['roi']
    with Image.open(BASE/q['png']) as im:
        assert im.mode=='L' and im.size==(r-l+1,b-t+1) and im.getbbox()
        return q,np.array(im)
def apply(name,tga,bmp,ta,ba):
    p=info()[name]
    assert sha(tga)==p['source_tga'] and sha(bmp)==p['source_bmp']
    for g in p['glyphs']:
        q,m=glyph(name,g['text']);l,t,r,b=q['roi'];w=q['metric_width']
        assert sha(ta[t:b+1,l:r+1].tobytes())==q['source_pixel_sha256'] and sha(ba[t:b+1,l:r+1].tobytes())==q['source_metric_sha256']
        ta[t:b+1,l:r+1,:3]=p['rgb'];ta[t:b+1,l:r+1,3]=m
        ba[t:b+1,l:r+1]=0
        ba[t,l:l+w]=ba[b,l:l+w]=(0,255,0)
        ba[t:b+1,l]=ba[t:b+1,l+w-1]=(0,255,0)
    return ta,ba
def verify():
    import yama_uret as y
    src=y.KAYNAK/'DATA'/y.DISC_FONT;dst=y.YAMA/'riivolution'/y.ID6/y.DISC_FONT
    for name,a in y.FONTLAR.items():
        raw=(src/a['tga']).read_bytes();bm=(src/a['bmp']).read_bytes()
        ta=np.array(Image.open(io.BytesIO(raw)).convert('RGBA'));ba=np.array(Image.open(io.BytesIO(bm)).convert('RGB'))
        ta,ba=apply(name,raw,bm,ta,ba)
        for ar,mode,file,fmt in [(ta,'RGBA',a['tga'],'TGA'),(ba,'RGB',a['bmp'],'BMP')]:
            f=io.BytesIO();Image.fromarray(ar,mode).save(f,format=fmt);assert f.getvalue()==(dst/file).read_bytes(),file
    print('SFIP01 4 native font files byte-exact,12 editable cells HATA0')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    else:verify()
