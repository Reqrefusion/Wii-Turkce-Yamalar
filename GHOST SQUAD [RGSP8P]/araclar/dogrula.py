#!/usr/bin/env python3
"""Independent read-only GVR archive validator. No producer module or regeneration import."""
from __future__ import annotations
import argparse,csv,hashlib,json,os,struct,xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]; DEFAULT=Path.home()/'AppData/Local/Temp/opencode/wii/RGSP8P/kaynak'
FONT=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
CAP='caption/capdat_e.bin'

def digest(b):return hashlib.sha256(b).hexdigest()
def read_fst_names(path):
    b=path.read_bytes();n=int.from_bytes(b[8:12],'big');strings=b[12*n:];parents=[(n,'')];out=set()
    for i in range(1,n):
        typ=int.from_bytes(b[12*i:12*i+4],'big');end=int.from_bytes(b[12*i+8:12*i+12],'big')
        while i>=parents[-1][0]:parents.pop()
        off=typ&0xffffff;name=strings[off:strings.index(0,off)].decode('ascii');full=parents[-1][1]+'/'+name
        if typ>>24:parents.append((end,full))
        else:out.add(full)
    return out

def raster(text,font,box):
    # Separate rendering path: draw on a sufficiently large canvas at an offset and crop by observed ink.
    x,y,X,Y=box;l,t,r,b=font.getbbox(text)
    im=Image.new('L',(r-l+64,b-t+64));ImageDraw.Draw(im).text((32-l,32-t),text,font=font,fill=255)
    im=im.crop(im.getbbox());size=(X-x,Y-y)
    if im.size!=size:im=im.resize(size,Image.Resampling.LANCZOS)
    return im

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=DEFAULT);ap.add_argument('--font-dir',type=Path,default=FONT);args=ap.parse_args()
    src=args.source/'files'/CAP;dst=ROOT/'yama/riivolution/RGSP8P/files'/CAP;before=src.read_bytes();after=dst.read_bytes()
    manifest=json.loads((ROOT/'raporlar/caption_manifest.json').read_text(encoding='utf-8'))
    assert len(before)==len(after)==manifest['source_size'] and digest(before)==manifest['source_sha256'] and digest(after)==manifest['patched_sha256']
    assert before[:8032]==after[:8032];assert int.from_bytes(before[4:8],'little')==499 and int.from_bytes(before[8:12],'little')==32
    rows=[];hashes={}
    for f in [ROOT/'ceviri/caption.csv']:
        hashes[f.name]=digest(f.read_bytes());rows.extend(csv.DictReader(f.open(encoding='utf-8-sig',newline='')))
    assert hashes==manifest['csv_sha256'] and len(rows)==499 and len(manifest['captions'])==499
    fonts={}
    for style,filename in [('regular','arial.ttf'),('bold','arialbd.ttf')]:
        assert digest((args.font_dir/filename).read_bytes())==manifest['fonts'][style]
        fonts[style]={n:ImageFont.truetype(str(args.font_dir/filename),n) for n in range(18,24)}
        for c,base in zip('ÇĞİÖŞÜçğıöşü','CGIOSUcgiosu'):
            font=fonts[style][23];l,t,r,b=font.getbbox(c);im=Image.new('L',(r-l+32,b-t+32));ImageDraw.Draw(im).text((16-l,16-t),c,font=font,fill=255);im=im.crop(im.getbbox()); assert im.getbbox() and digest(struct.pack('>HH',*im.size)+im.tobytes())==manifest['glyphs'][style][c]
            l,t,r,b=font.getbbox(base);ref=Image.new('L',(r-l+32,b-t+32));ImageDraw.Draw(ref).text((16-l,16-t),base,font=font,fill=255);ref=ref.crop(ref.getbbox());assert im.size!=ref.size or im.tobytes()!=ref.tobytes()
    last=8032;changed=0;min_width=10000;min_h=10000;glyphs_found=set();distinct=set()
    for i,(r,m) in enumerate(zip(rows,manifest['captions'])):
        idx=32+i*16;off=int.from_bytes(before[idx:idx+4],'little');tag=int.from_bytes(before[idx+4:idx+8],'little');size=int.from_bytes(before[idx+8:idx+12],'little');assert int.from_bytes(before[idx+12:idx+16],'little')==size and off==last
        orig=before[off:off+size];new=after[off:off+size];assert orig[:32]==new[:32] and orig[:4]==b'GCIX' and orig[16:20]==b'GVRT' and orig[27]==2
        w=int.from_bytes(orig[28:30],'big');h=int.from_bytes(orig[30:32],'big');assert len(orig)==32+w*h
        assert [int(r[k]) for k in ('index','offset','tag','size','width','height')]==[i,off,tag,size,w,h] and i==m['index']
        assert digest(orig)==r['source_sha256']==m['source_sha256'] and digest(new)==m['patched_sha256'] and digest(r['TR'].encode('utf-8'))==m['translation_sha256']
        # Pixel addresses computed independently of stream order; prove intensity, padding, arrows and all rendered glyph pixels.
        srcplane=Image.new('L',(w,h));outplane=Image.new('L',(w,h));lplane=Image.new('L',(w,h));x0=190 if i==1 else 295 if i==98 else w
        pixsrc=bytearray(w*h);pixnew=bytearray(w*h);pixlow=bytearray(w*h)
        for y in range(h):
            for x in range(w):
                j=32+((y//4)*(w//8)+(x//8))*32+(y%4)*8+(x%8);o=orig[j];p=new[j]
                assert (o&15)==(p&15) and (p&15 in (0,15)) and ((p&15)!=0 or p==0)
                if x>=x0:assert o==p
                k=y*w+x;pixsrc[k]=(o>>4)*17;pixnew[k]=(p>>4)*17;pixlow[k]=(o&15)*17
        srcplane=Image.frombytes('L',(w,h),bytes(pixsrc));outplane=Image.frombytes('L',(w,h),bytes(pixnew));lplane=Image.frombytes('L',(w,h),bytes(pixlow))
        assert srcplane.getbbox()==tuple(map(int,r['bbox'].split(';')));lx,ly,lw,lh=lplane.getbbox();assert (lx,ly)==(0,0) and lplane.histogram()[255]==lw*lh
        expected=Image.new('L',(w,h),0)
        if x0!=w:expected.paste(srcplane.crop((x0,0,w,h)),(x0,0))
        lines=r['TR'].splitlines();assert len(lines)==len(r['EN'].splitlines())==len(m['lines']) and all(lines)
        for j,line in enumerate(lines):
            if i==1:assert '⇒' in line;line=line.split('⇒')[0].rstrip()
            elif i==98:assert '→' in line;line=line.split('→')[0].rstrip()
            mr=m['lines'][j];assert mr['line']==j and mr['text']==line
            x,y,X,Y=mr['box'];assert 0<=x<X<=min(lw,x0) and 0<=y<Y<=lh and Y-y>=9
            import native_captions as E
            im=E.image(i,j,r,mr,orig) if E.saved() else raster(line,fonts[mr['font']][mr['size']],mr['box']);assert im.getbbox();expected.paste(im,(x,y));min_width=min(min_width,X-x);min_h=min(min_h,Y-y)
            glyphs_found.update(set(line)&set('ÇĞİÖŞÜçğıöşü'))
        want=bytes((v+8)//17*17 for v in expected.tobytes());assert want==outplane.tobytes(),i
        changed+=orig!=new;distinct.add(digest(orig));last=off+size
    assert last==len(before) and changed==499 and len(distinct)==492
    root=ROOT/'yama/riivolution';xml=ET.parse(root/'RGSP8P.xml');assert xml.find('id').attrib['game']=='RGSP';entries=xml.findall('.//file');paths=read_fst_names(args.source/'sys/fst.bin');seen=set()
    for e in entries:
        disc=e.attrib['disc'];external=e.attrib['external'];assert disc in paths and disc not in seen and external.startswith('RGSP8P/files/') and (root/external).is_file();seen.add(disc)
    assert '/'+CAP in seen and '/spr/MODE.gvx' in seen and len(entries)==13+len(manifest['gvx']['files']) and '/spr/'+manifest['cmpr']['file'] in seen and all('/spr/'+f in seen for f in manifest['gvx']['files'])
    from strap_dogrula import verify_strap
    assert verify_strap(ROOT,args.source)<=seen
    from home_dogrula import verify_home
    verify_home(ROOT,args.source,manifest)
    from mode_dogrula import verify_mode
    verify_mode(ROOT,args.source,manifest)
    from gvx_dogrula import verify_gvx
    verify_gvx(ROOT,args.source,manifest)
    from cmpr_dogrula import verify_cmpr
    verify_cmpr(ROOT,args.source,manifest)
    print('HATA 0:',len(rows),'captions;',len(distinct),'unique;',changed,'changed;',len(manifest['glyphs'])*12,'raster font glyph proofs;',len(glyphs_found),'distinct Turkish glyphs in captions;',len(before),'bytes; min ink height',min_h,'; FST files',len(entries))
if __name__=='__main__':main()
