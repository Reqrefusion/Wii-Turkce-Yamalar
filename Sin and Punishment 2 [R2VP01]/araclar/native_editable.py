"""Editable final native ROI and glyph inputs; only translated regions, no source atlases."""
import csv,hashlib,json,os,struct
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1]
BASE=G/'varliklar/native_editable'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():
    return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def use_saved():return os.environ.get('R2VP01_RENDER_GENERATED')!='1'
def pos(w,fmt,x,y):return ((y//4)*(w//4)+x//4)*(64 if fmt==6 else 32)+(y%4*4+x%4)*2
def mode(n,fmt):return 'L' if n in ('MSICON04EEN','M_ICON03EEN') else ('LA' if fmt==3 else 'RGBA')
def key(r,i):return f"{r['member'].lower()}_{r['frame']}_mip{i}"
def roi_img(part,w,fmt,roi,n):
    x,y,X,Y=roi; m=mode(n,fmt);im=Image.new(m,(X-x,Y-y))
    for yy in range(y,Y):
        for xx in range(x,X):
            p=pos(w,fmt,xx,yy)
            v=part[p] if m=='L' else ((part[p+1],part[p]) if m=='LA' else (part[p+1],part[p+32],part[p+33],part[p]))
            im.putpixel((xx-x,yy-y),v)
    return im
def apply_ui(part,w,h,fmt,roi,r,i):
    e=manifest()['ui'][key(r,i)]
    assert e['row']==r and e['mip']==i and e['texture']==[w,h,fmt] and e['roi']==list(roi)
    im=Image.open(BASE/e['file']);x,y,X,Y=roi;m=mode(r['member'],fmt)
    assert im.mode==m and im.size==(X-x,Y-y)
    for yy in range(y,Y):
        for xx in range(x,X):
            p=pos(w,fmt,xx,yy);v=im.getpixel((xx-x,yy-y))
            if m=='L':
                assert v<=110;part[p]=v
            elif m=='LA':
                lum,alpha=v;part[p:p+2]=bytes((alpha,lum))
            else:
                red,green,blue,alpha=v;part[p:p+2]=bytes((alpha,red));part[p+32:p+34]=bytes((green,blue))
def glyphs(font_bytes,f,matrisler,i_noktali,metrics):
    e=manifest()['font'];assert sha(font_bytes)==e['source_sha256'] and (f.cw,f.ch)==tuple(e['cell'])
    mats=[]
    for j,r in enumerate(e['glyphs']):
        im=Image.open(BASE/r['file']);assert im.mode=='L' and im.size==(f.cw,f.ch)
        values=list(im.getdata());assert all(v%17==0 for v in values)
        mat=[ [v//17 for v in values[k:k+f.cw]] for k in range(0,len(values),f.cw)]
        if j<6:
            assert r['gid']==165+j and r['metrics']==list(metrics[j]);mats.append(mat)
        else:
            assert r['gid']==f.gid('i');i_noktali=mat
    return mats,i_noktali
def export():
    import ui_labels as U, opening_subtitles as O, yama_uret as Y
    base=G/'yama/riivolution/R2VP01/files'
    assert not (BASE/'manifest.json').exists(), 'Use a fresh directory; do not overwrite edited PNGs.'
    doc={'ui':{},'font':{},'note':'SHA values document accepted initial PNGs; edits intentional, source SHA still checked.'}
    with (Y.KAYNAK/'files/texture_eu.arc').open('rb') as f:
        ix=O.index(f)
        for r in U.rows():
            n=r['member'];_,b=O.member(f,ix,n);assert sha(b)==r['source_sha256']
            w,h,fmt,l=struct.unpack_from('>HHII',b,156);raw=(base/U.filename(n)).read_bytes();p=0
            for i in range(l):
                W,H=w>>i,h>>i;size=W*H*(2 if fmt==3 else 4)
                roi=tuple(map(int,r['mip_roi' if i else 'roi'].split()));k=key(r,i);fn='ui_'+k+'.png'
                im=roi_img(raw[p:p+size],W,fmt,roi,n);im.save(BASE/fn)
                doc['ui'][k]={'file':fn,'row':r,'mip':i,'texture':[W,H,fmt],'roi':list(roi),'png_sha256':sha((BASE/fn).read_bytes())};p+=size
    raw=Y.FONT.read_bytes();f=Y.brfnt_tr.Font(raw);f2=Y.brfnt_tr.Font((base/'MsgFont_eu.brfnt').read_bytes())
    entries=[]
    for gid,ch in [(165,'g_breve'),(166,'G_breve'),(167,'i_dotless'),(168,'I_dotted'),(169,'s_cedilla'),(170,'S_cedilla'),(f.gid('i'),'i_ascii')]:
        fn=f'font_{gid}_{ch}.png';im=Image.new('L',(f.cw,f.ch));im.putdata([v*17 for row in f2.matris(gid) for v in row]);im.save(BASE/fn)
        entries.append({'file':fn,'gid':gid,'glyph':ch,'metrics':list(f2.metrik(gid)),'png_sha256':sha((BASE/fn).read_bytes())})
    doc['font']={'source_sha256':sha(raw),'cell':[f.cw,f.ch],'native_format':'IA4 32x32, 30x29 inset','glyphs':entries}
    (BASE/'manifest.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('EXPORTED',len(doc['ui']),len(entries))
if __name__=='__main__':export()
