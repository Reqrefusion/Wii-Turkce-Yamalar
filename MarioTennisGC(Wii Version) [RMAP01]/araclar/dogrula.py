"""Independent RMAP01 raster patch validator: disk FST, byte ranges, source hashes."""
import csv, hashlib, struct, os, subprocess, xml.etree.ElementTree as ET
from pathlib import Path
import home_dogrula
import strap_dogrula
import caution_dogrula
import menu_icon_dogrula
import regional_alias_dogrula
import raster_assets
import stpl
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
BASE=Path(os.environ['LOCALAPPDATA'])/'Temp/opencode/wii/RMAP01/kaynak/files'
PATCH=ROOT/'yama/riivolution'
DISC=Path(r'E:\wbfs\MarioTennisGC(Wii Version) [RMAP01]\RMAP01.wbfs')
WIT=ROOT.parent/'araclar/wit/wit.exe'
def _source_files():
    import os
    if os.environ.get("WII_RECORDED_FST") != "1":
        return subprocess.check_output([str(WIT),'FILES',str(DISC)]).decode('utf-8','replace').splitlines()
    path = ROOT.parent / "raporlar/dosya-listeleri/RMAP01.txt"
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    files = [s.replace("DATA/files/", "./files/", 1) if s.startswith("DATA/files/") else s
             for s in lines if s.startswith(("DATA/files/", "./files/")) and not s.endswith("/")]
    if not files:
        raise ValueError(f"Missing DATA entries in {path}")
    print("Recorded FST only, no live disc check:", path.name)
    return files

def unpack(block):
    size=int.from_bytes(block[:4],'big')&0xffffff
    assert block[0]==1
    stream=iter(block[4:]);out=bytearray();read=0
    while True:
        mask=next(stream);read+=1
        for shift in range(8):
            a=next(stream);read+=1
            if mask&(128>>shift):
                b=next(stream);read+=1
                off=(a//16)*256+b;n=a%16+1
                if not off:
                    assert len(out)==size and read+4==len(block)
                    return bytes(out)
                if n==1:n=next(stream)+17;read+=1
                assert 0<off<=len(out)
                for i in range(n):out.append(out[len(out)-off])
            else:out.append(a)
            assert len(out)<=size
def tex(data):
    magic,n,t=struct.unpack_from('>III',data)
    assert magic==0x20af30
    result=[]
    for k in range(n):
        p,pal=struct.unpack_from('>II',data,t+8*k);assert pal==0
        h,w,fmt,start=struct.unpack_from('>HHII',data,p)
        # Untouched textures can have any native format; only selected text uses CMPR.
        tile={0:(8,8,32),1:(8,4,32),2:(8,4,32),3:(4,4,32),4:(4,4,32),5:(4,4,32),6:(4,4,64),14:(8,8,32)}
        tw,th,bs=tile[fmt]
        length=((w+tw-1)//tw)*((h+th-1)//th)*bs
        assert start+length<=len(data)
        result.append((w,h,fmt,start,length))
    return result
def main():
    rows=list(csv.DictReader((ROOT/'ceviri/raster.csv').open(encoding='utf-8-sig',newline='')))
    by={}
    for row in rows:by.setdefault(row['bank'],{})[int(row['texture'])]=row
    manifest=raster_assets.load_manifest();inventory=raster_assets.load_inventory()
    assert set(manifest)=={(n,k) for n,rs in by.items() for k in rs}
    assert {p.resolve() for p in raster_assets.MODIFIED.rglob('*.png')}=={raster_assets.raster_png(r).resolve() for r in manifest.values()}
    xml=ET.parse(PATCH/'RMAP01.xml')
    xfiles=xml.findall('.//file')
    home=home_dogrula.verify_home(ROOT,BASE.parent)
    hpaths=set(home['paths'])
    straps=strap_dogrula.verify_strap(ROOT,BASE,PATCH/'RMAP01/files',unpack,tex)
    spaths=set(straps['paths'])
    caution=caution_dogrula.verify_caution(ROOT,BASE,PATCH/'RMAP01/files',unpack,tex)
    cpaths=set(caution['paths'])
    ipaths=menu_icon_dogrula.verify_icons(ROOT,BASE,PATCH/'RMAP01/files',unpack,tex)
    regional=regional_alias_dogrula.verify(ROOT,BASE,PATCH/"RMAP01/files",unpack,tex)
    apaths=regional["paths"]
    assert len(xfiles)==len(by)+len(hpaths)+len(spaths)+len(cpaths)+len(ipaths)+len(apaths)
    assert {x.attrib['disc'] for x in xfiles}=={'/'+n for n in by}|hpaths|spaths|cpaths|ipaths|apaths
    assert xml.find('id').attrib=={'game':'RMAP','developer':'01'}
    # WIT's "./files/" is a host extraction directory, not a disc-root path.
    fst=_source_files()
    fst={s[len('./files'):].strip() for s in fst if s.startswith('./files/') and not s.endswith('/')}
    h=hashlib.sha256()
    for x in xfiles:
        name=x.attrib['disc'][1:];assert x.attrib['disc'] in fst
        assert x.attrib['external']=='RMAP01/files/'+name
        if x.attrib['disc'] in hpaths|spaths|cpaths|ipaths|apaths:
            assert (BASE/name).is_file() and (PATCH/x.attrib['external']).is_file()
            h.update(name.encode()+b'\x00'+(PATCH/x.attrib['external']).read_bytes());continue
        source=unpack((BASE/name).read_bytes());out=unpack((PATCH/x.attrib['external']).read_bytes())
        assert len(source)==len(out)
        a,b=tex(source),tex(out);assert a==b
        mask=bytearray(out)
        for k,row in by[name].items():
            assert row['EN'] and row['TR']
            w,hh,fmt,start,n=a[k]
            p=manifest[name,k];inv=inventory[name,k];asset=raster_assets.ROOT/p['png']
            assert asset.resolve()==raster_assets.raster_png(row).resolve() and asset.is_file()
            assert p['EN']==row['EN'] and p['TR']==row['TR'] and p['original_sha256']==row['original_sha256']
            assert tuple(int(p[x]) for x in ('width','height','format','offset','size'))==(w,hh,fmt,start,n)
            assert tuple(int(inv[x]) for x in ('width','height','format','offset','size'))==(w,hh,fmt,start,n) and inv['original_sha256']==row['original_sha256']
            assert hashlib.sha256(asset.read_bytes()).hexdigest()==p['png_sha256']
            with Image.open(asset) as im:assert im.size==(w,hh);native=stpl.cmpr_encode(im)
            assert hashlib.sha256(native).hexdigest()==p['native_sha256'] and native==out[start:start+n]
            box,opaque=raster_assets.source_region(source,(k,w,hh,fmt,start,n));assert tuple(int(p[x]) for x in ('source_x0','source_y0','source_x1','source_y1'))==box and p['style']==('opaque_black' if opaque else 'transparent')
            assert fmt==14
            assert hashlib.sha256(source[start:start+n]).hexdigest()==row['original_sha256']
            assert source[start:start+n]!=out[start:start+n]
            mask[start:start+n]=source[start:start+n]
        assert bytes(mask)==source, 'unexpected pixel or header changes'
        h.update(name.encode()+b'\x00'+(PATCH/x.attrib['external']).read_bytes())
    files={p.relative_to(PATCH).as_posix() for p in (PATCH/'RMAP01').rglob('*') if p.is_file()}
    assert files=={x.attrib['external'] for x in xfiles}
    print(f'HATA 0 | {len(rows)} raster text | {len(by)} STPL + {len(hpaths)} HOME + {len(spaths)} STRAP + {len(cpaths)} CAUTION + {len(ipaths)} ICON + {len(apaths)} regional ({regional["labels"]} etiket) | FST yolları doğrulandı | SHA256 {h.hexdigest()}')
if __name__=='__main__':main()
