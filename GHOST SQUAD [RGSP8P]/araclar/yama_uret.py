#!/usr/bin/env python3
"""Ghost Squad: render the English GVR caption bank into Turkish, preserving the native index and texture geometry."""
from __future__ import annotations
import argparse,csv,hashlib,json,os,struct,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RGSP8P/kaynak'
FONT=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
CAPTION='caption/capdat_e.bin'
ID='RGSP8P'
PRESERVE_RIGHT={1:(190,'⇒'),98:(295,'→')}
TR_GLYPHS='ÇĞİÖŞÜçğıöşü'

def sha(b):return hashlib.sha256(b).hexdigest()
def load_rows():
    files=[ROOT/'ceviri/caption.csv']
    assert len(files)==1
    rows=[]
    for f in files:
        with f.open(encoding='utf-8-sig',newline='') as h: rows.extend(csv.DictReader(h))
    assert sorted(int(r['index']) for r in rows)==list(range(499))
    return sorted(rows,key=lambda r:int(r['index']))

def read_bank(b):
    zero,n,idx,isz,base,psz,z2,z3=struct.unpack_from('<8I',b)
    assert (zero,n,idx,isz,base,z2,z3)==(0,499,32,8000,8032,0,0)
    assert base+psz==len(b)
    last=base
    for i in range(n):
        off,tag,size,size2=struct.unpack_from('<4I',b,idx+16*i)
        assert off==last and size==size2 and off+size<=len(b)
        q=b[off:off+size]
        assert q[:4]==b'GCIX' and q[16:20]==b'GVRT' and q[24:28]==b'\0\0\0\x02'
        w,h=struct.unpack_from('>HH',q,28)
        assert w%8==0 and h%4==0 and size==32+w*h and struct.unpack_from('<I',q,20)[0]==8+w*h
        yield i,off,tag,size,w,h,q
        last=off+size
    assert last==len(b)

def plane_decode(q,w,h,alpha=True):
    out=bytearray(w*h); at=32; converter=bytes(((i>>4) if alpha else (i&15))*17 for i in range(256))
    assert all(x==0 or x&15==15 for x in q[32:])
    for y in range(0,h,4):
        for x in range(0,w,8):
            for yy in range(y,y+4):
                pos=yy*w+x;out[pos:pos+8]=q[at:at+8].translate(converter);at+=8
    return Image.frombytes('L',(w,h),bytes(out))

def alpha_decode(q,w,h):return plane_decode(q,w,h,True)

def alpha_encode(im,original):
    w,h=im.size;src=im.tobytes();out=bytearray()
    converter=bytes((((i+8)//17)<<4)|15 for i in range(256))
    for y in range(0,h,4):
        for x in range(0,w,8):
            for yy in range(y,y+4):
                pos=yy*w+x;out.extend(src[pos:pos+8].translate(converter))
    assert len(out)==len(original)
    assert all((old&15) or not (new&240) for old,new in zip(original,out)), "text outside native logical region"
    return bytes((old&15)|(new&240) for old,new in zip(original,out))

def ink(text,font):
    bb=font.getbbox(text)
    image=Image.new('L',(bb[2]-bb[0]+4,bb[3]-bb[1]+4),0)
    ImageDraw.Draw(image).text((2-bb[0],2-bb[1]),text,font=font,fill=255)
    bbox=image.getbbox(); assert bbox,text
    return image.crop(bbox)

def line_bands(original,n):
    w,h=original.size
    if n==1:return [(0,h)]
    assert n==2 and h==64
    gaps=[y for y in range(20,42) if original.crop((0,y,w,y+1)).getbbox() is None]
    assert gaps,'source line separator not proven'
    boundary=min(gaps,key=lambda x:abs(x-28))
    return [(0,boundary),(boundary,h)]

def density(im):
    return sum(im.histogram()[64:])/(im.width*im.height)

def render_caption(q,w,h,r,fonts):
    original=alpha_decode(q,w,h); assert tuple(map(int,r['bbox'].split(';')))==original.getbbox()
    src_lines=r['EN'].splitlines();texts=r['TR'].splitlines()
    assert all(texts) and len(src_lines)==len(texts)
    n=int(r['index']);keep=PRESERVE_RIGHT.get(n);new=Image.new('L',(w,h),0);detail=[]
    logical=plane_decode(q,w,h,False);lx,ly,lw,lh=logical.getbbox();assert (lx,ly)==(0,0) and logical.histogram()[255]==lw*lh
    import native_captions as E
    if E.saved():
        rec=E.entry(n,r,q)
        assert rec['preserved_right']==(keep[0] if keep else None) and len(rec['lines'])==len(texts)
        if keep:new.paste(original.crop((keep[0],0,w,h)),(keep[0],0))
        for j,line in enumerate(rec['lines']):
            d=line['detail'];x,y,X,Y=d['box'];assert d['line']==j and 0<=x<X<=min(lw,keep[0] if keep else w) and 0<=y<Y<=lh
            text=texts[j].partition(keep[1])[0].rstrip() if keep else texts[j]
            assert d['text']==text
            im=E.image(n,j,r,d,q);new.paste(im,(x,y));detail.append(d)
        return q[:32]+alpha_encode(new,q[32:]),detail

    for j,(y0,y1) in enumerate(line_bands(original,len(texts))):
        right=keep[0] if keep else lw
        y1=min(y1,lh)
        orig=original.crop((0,y0,right,y1));x,top,X,bottom=orig.getbbox();top+=y0
        en=src_lines[j];tr=texts[j]
        if keep:
            assert en.count(keep[1])==tr.count(keep[1]) and tr.count(keep[1]) in (2,3)
            en=en.partition(keep[1])[0].rstrip();tr=tr.partition(keep[1])[0].rstrip()
            new.paste(original.crop((right,0,w,h)),(right,0))
        # Match the visible source weight using coverage of the corresponding English line.
        original_density=density(orig.crop(orig.getbbox()))
        def score(style):
            candidate=ink(en,fonts[style][23]);return abs(density(candidate)-original_density)
        style=min(fonts,key=score)
        maxw=right-x-(7 if keep else 3);maxh=min(y1-top-1,max(bottom-(top-y0)+3,19),24)
        assert maxw>0 and maxh>=10
        im=ink(tr,fonts[style][23]); chosen=23
        for size in range(23,17,-1):
            trial=ink(tr,fonts[style][size])
            chosen=size;im=trial
            if trial.width<=maxw and trial.height<=maxh:break
        scale=min(1,maxh/im.height)
        tw=min(maxw,max(1,round(im.width*scale)));th=min(maxh,max(1,round(im.height*scale)))
        if (tw,th)!=im.size:im=im.resize((tw,th),Image.Resampling.LANCZOS)
        new.paste(im,(x,top)); detail.append({'line':j,'text':tr,'font':style,'size':chosen,'box':[x,top,x+tw,top+th],'compression':round(tw/max(1,ink(tr,fonts[style][chosen]).width),4)})
    packed=q[:32]+alpha_encode(new,q[32:])
    assert len(packed)==len(q)
    if keep:
        assert alpha_decode(packed,w,h).crop((keep[0],0,w,h)).tobytes()==original.crop((keep[0],0,w,h)).tobytes()
    return packed,detail

def fst_paths(p):
    b=p.read_bytes();n=struct.unpack_from('>I',b,8)[0];names=b[12*n:];dirs=[(n,'')];paths=set()
    for i in range(1,n):
        t,a,end=struct.unpack_from('>III',b,12*i)
        while i>=dirs[-1][0]:dirs.pop()
        s=t&0xffffff;z=names.index(b'\0',s);name=names[s:z].decode('ascii');path=dirs[-1][1]+'/'+name
        if t>>24:dirs.append((end,path))
        else: paths.add(path)
    return paths

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--font-dir',type=Path,default=FONT);ap.add_argument('--preview',type=Path);a=ap.parse_args()
    rows=load_rows();assert '/'+CAPTION in fst_paths(a.source/'sys/fst.bin')
    fonts={s:{i:ImageFont.truetype(str(a.font_dir/f),i) for i in range(18,24)} for s,f in [('regular','arial.ttf'),('bold','arialbd.ttf')]}
    glyphs={}
    for s in fonts:
        glyphs[s]={}
        for c,base in zip(TR_GLYPHS,'CGIOSUcgiosu'):
            im=ink(c,fonts[s][23]);ref=ink(base,fonts[s][23]);assert im.tobytes()!=ref.tobytes() or im.size!=ref.size
            glyphs[s][c]=sha(struct.pack('>HH',*im.size)+im.tobytes())
    b=(a.source/'files'/CAPTION).read_bytes();out=bytearray(b);records=[];preview=[]
    csv_before={f.name:sha(f.read_bytes()) for f in [ROOT/'ceviri/caption.csv']}
    for (i,off,tag,size,w,h,q),r in zip(read_bank(b),rows):
        assert [int(r[k]) for k in ('index','offset','tag','size','width','height')]==[i,off,tag,size,w,h]
        assert sha(q)==r['source_sha256']
        p,detail=render_caption(q,w,h,r,fonts);out[off:off+size]=p
        records.append({'index':i,'source_sha256':sha(q),'patched_sha256':sha(p),'translation_sha256':sha(r['TR'].encode('utf-8')),'lines':detail})
        if a.preview is not None:preview.append((i,alpha_decode(p,w,h)))
    assert csv_before=={f.name:sha(f.read_bytes()) for f in [ROOT/'ceviri/caption.csv']}
    assert len(out)==len(b) and out[:8032]==b[:8032]
    rel=Path('files')/CAPTION;target=ROOT/'yama/riivolution'/ID/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(out)
    manifest={'format':'GVR IA4, 8x4 tiles','title_id':ID,'source':CAPTION,'source_sha256':sha(b),'patched_sha256':sha(out),'source_size':len(b),'csv_sha256':csv_before,'fonts':{'regular':sha((a.font_dir/'arial.ttf').read_bytes()),'bold':sha((a.font_dir/'arialbd.ttf').read_bytes())},'glyphs':glyphs,'captions':records}
    from home_menu import build_home
    manifest['home']=build_home(ROOT,a.source)
    manifest['home_csv_sha256']={f:sha((ROOT/'ceviri'/f).read_bytes()) for f in ['home.csv','home_labels.csv']}
    from mode_menu import build_mode
    manifest['mode']=build_mode(ROOT,a.source,a.font_dir,a.preview/'mode' if a.preview else None)
    from gvx_menu import build_gvx
    manifest['gvx']=build_gvx(ROOT,a.source,a.font_dir,a.preview/'gvx' if a.preview else None)
    from cmpr_menu import build_cmpr
    manifest['cmpr']=build_cmpr(ROOT,a.source,a.font_dir)
    reports=ROOT/'raporlar';reports.mkdir(exist_ok=True);(reports/'caption_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if a.preview is not None:
        a.preview.mkdir(parents=True,exist_ok=True)
        for k in range(0,len(preview),20):
            sheet=Image.new('RGB',(1120,20*130),'white');d=ImageDraw.Draw(sheet)
            for j,(i,im) in enumerate(preview[k:k+20]):
                d.text((3,j*130+5),str(i),fill='black');mask=im.resize((im.width*2,im.height*2),Image.Resampling.NEAREST);sheet.paste('black',(65,j*130),mask)
            sheet.save(a.preview/f'tr_{k:04d}.png')
    from strap import build_strap
    build_strap(ROOT,a.source,a.font_dir)
    sys.path.insert(0,str(ROOT.parent/'araclar'));from riivolution_xml import uret
    uret(ID,ROOT/'yama','Ghost Squad Türkçe Yama')
    print('CAPTION',len(records),'native records',len({r['source_sha256'] for r in records}),'unique',sum(r['source_sha256']!=r['patched_sha256'] for r in records),'changed',len(out),'bytes','SHA',sha(out))
def check_exact():
    import io,tempfile
    from unittest.mock import patch
    captured=set();original=Path.read_bytes
    def save_bytes(self,data):
        old=original(self)
        if self.suffix=='.xml' and b'\r\n' in old:data=data.replace(b'\n',b'\r\n')
        assert old==data,self
        captured.add(self);return len(data)
    def save_text(self,data,*args,**kw):
        old=self.read_text(encoding='utf8')
        if self.name=='caption_manifest.json':assert json.loads(old)==json.loads(data)
        else:assert old==data
        captured.add(self);return len(data)
    class Temp(io.BytesIO):
        name=str(ROOT/'no-write-xml-check.tmp')
        def __exit__(self,*args):self.payload=self.getvalue()
    temp=Temp()
    def replace(old,new):save_bytes(Path(new),temp.payload)
    args=[v for v in sys.argv if v!='--check']
    with patch.object(sys,'argv',args),patch.object(Path,'write_bytes',save_bytes),patch.object(Path,'write_text',save_text),patch.object(Path,'mkdir',lambda *a,**kw:None),patch.object(tempfile,'NamedTemporaryFile',lambda *a,**kw:temp),patch.object(os,'replace',replace):
        main()
    assert len([p for p in captured if p.is_relative_to(ROOT/'yama/riivolution/RGSP8P')])==31
    print('URETIM HATA 0 31 payloads byte exact; manifest and XML exact')
if __name__=='__main__':
    if '--check' in sys.argv:check_exact()
    else:main()
