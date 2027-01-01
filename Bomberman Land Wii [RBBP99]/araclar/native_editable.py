"""Accepted translated ROI images only; no DIG or original atlas caches."""
import hashlib,json,os,struct
from pathlib import Path
from PIL import Image
G=Path(__file__).resolve().parents[1];BASE=G/'varliklar/native_editable'
def sha(b):return hashlib.sha256(b).hexdigest()
def use_saved():return os.environ.get('RBBP99_RENDER_GENERATED')!='1'
def manifest():return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def key(r):
    return '_'.join(str(r[k]).replace('.dig','').replace(',','_') for k in ('archive','group','item','tpl_offset','texture','rect'))
def ui_img(r,kind):
    e=manifest()[kind][key(r)];assert e['row']==r
    im=Image.open(BASE/e['file']);assert im.mode=='RGBA' and list(im.size)==e['size']
    return e,im
def home_img(orig,tr):
    e=manifest()['home'][sha(orig)];assert e['TR']==tr
    im=Image.open(BASE/e['file']);assert im.mode=='L' and list(im.size)==e['size']
    return im
def title_img(orig):
    e=manifest()['title'];assert e['source_sha256']==sha(orig)
    im=Image.open(BASE/e['file']);assert im.mode=='RGBA' and list(im.size)==e['size']
    return im
def export():
    import atlas_incele as A,ui_raster as U,ui_ci8 as C,grafik_yama as H
    assert not (BASE/'manifest.json').exists(),'Refusing to overwrite existing accepted masks'
    doc={'raster':{},'ci8':{},'home':{},'title':{},'note':'Source SHA and coordinates are authoritative. PNG SHA documents the original accepted export, editable.'}
    def save(im,fn,e):
        im.save(BASE/fn);e.update(file=fn,size=list(im.size),png_sha256=sha((BASE/fn).read_bytes()));return e
    for ai,name in enumerate(C.NAMES):
        entries=A.entries(A.SOURCE/name)
        if ai==0:
            for loc,rr in U.read_rows().items():
                previous={}
                for r in rr:
                    t=U.source_tex(entries[loc],r);i=U.tex_key(r)
                    im=previous.get(i,A.decode(t));vis=U.raster(im,r);previous[i]=vis
                    rect=U.bounds(r);k=key(r)
                    doc['raster'][k]=save(vis.crop(rect),'rgba_'+k+'.png',{'row':r,'source_rect':list(rect),'native_format':6,'target_texture_sha256':A.identity(t)})
            orig=entries[637,1];out=H.patch_title(orig);t=list(A.tpl(out))[0]
            doc['title']=save(A.decode(t),'title.png',{'source_sha256':sha(orig),'tpl_offset':t[0],'texture':t[1],'native_format':t[4],'TR':'TUŞA BAS'})
            for loc in ((16,0),(16,8)):
                raw=entries[loc];root=struct.unpack_from('>I',raw,4)[0];count=struct.unpack_from('>I',raw,root+8)[0];pool=root+12*count
                for i in range(count):
                    typ,o,n=struct.unpack_from('>III',raw,root+i*12)
                    if typ>>24:continue
                    q=pool+(typ&0xffffff);nm=raw[q:raw.index(0,q)].decode('ascii')
                    if nm not in H.labels():continue
                    src=raw[o:o+n];k=sha(src);row=H.labels()[nm]
                    if k in doc['home']:
                        doc['home'][k]['copies'].append(list(loc));continue
                    out=H.render(src,row['TR']);t=list(A.tpl(out))[0]
                    doc['home'][k]=save(A.decode(t).convert('L'),'home_'+nm[:-4]+'_'+k[:8]+'.png',{'row':row,'TR':row['TR'],'source_sha256':k,'copies':[list(loc)],'native_format':t[4]})
        for (i,loc),rr in C.rows().items():
            if i!=ai:continue
            for r in rr:
                t=next(t for t in A.tpl(entries[loc]) if t[:2]==C.key(r));assert A.identity(t)==r['sha']
                ox,oy,im=C.image_mask(t,r);x,y,X,Y=C.rect(r);w=t[2];p=C.palette(t)
                allowed=sorted({t[6][C.pos(w,xx,yy)] for xx in range(x,X) for yy in range(y,Y)})
                k=key(r);doc['ci8'][k]=save(im,'ci8_'+k+'.png',{'row':r,'source_rect':[x,y,X,Y],'origin':[ox,oy],'native_format':9,'palette_type':t[8],'palette_sha256':sha(t[7]),'allowed_palette':{str(i):list(p[i]) for i in allowed},'target_texture_sha256':A.identity(t)})
        del entries
    (BASE/'manifest.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('EXPORT',len(doc['raster']),len(doc['ci8']),len(doc['home']),len(doc['title']))
if __name__=='__main__':export()
