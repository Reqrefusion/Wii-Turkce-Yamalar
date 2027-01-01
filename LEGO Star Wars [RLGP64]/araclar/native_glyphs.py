"""Editable C8 Turkish glyph crops, original RGB5A3 palette and source-proof metadata."""
import json,hashlib,struct,os
from pathlib import Path
from PIL import Image
import numpy as np
G=Path(__file__).resolve().parents[1];BASE=G/'varliklar/native_glyphs'
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest():return json.loads((BASE/'manifest.json').read_text(encoding='utf8'))
def load(source,code,gid,w,box):
    if os.environ.get('RLGP64_GLYPH_MODE','saved')=='generated':return box
    m=manifest();assert sha(source)==m['source_sha256'] and sha(source[0x40bc0:0x40dc0])==m['palette_sha256']
    e=m['glyphs'][str(code)];assert (e['gid'],e['new_width'])==(gid,w)
    with Image.open(BASE/e['file']) as im:
        assert im.mode=='P' and im.size==(w,48) and im.getpalette()==m['rgb_palette'] and list(im.info['transparency'])==m['alpha_palette']
        return np.array(im,dtype=np.uint8)
def extract(data,gid,width=None):
    x,y,w=struct.unpack_from('>3f',data,0x60+12*gid);x,y,w=int(x),int(y),int(w)
    if width is not None:w=width
    return bytes(data[0xbc0+32*((yy//4)*64+xx//8)+8*(yy%4)+xx%8] for yy in range(y,y+48) for xx in range(x,x+w))
def export():
    import yama_uret as Y
    src=(Y.TEXT_DIR/'STARWARS_FONT_NGC.FNT').read_bytes();out=(Y.FILES/'STARWARS_FONT_NGC.FNT').read_bytes()
    pal=Y.pal_oku(src[0x40bc0:0x40dc0]);rgb=pal[:,:3].flatten().tolist();alpha=pal[:,3].tolist()
    doc={'source_sha256':sha(src),'verified_existing_font_sha256':sha(out),'native_format':'C8 GX 8x4 tile 512x512; palette RGB5A3','palette_sha256':sha(src[0x40bc0:0x40dc0]),'rgb_palette':rgb,'alpha_palette':alpha,'transparent_native_index':3,'glyphs':{}}
    codes={c:g for c,g in Y.font_coz(src)[1] if c}
    for (ch,code,gid,w),old,donors in zip(Y.TR_ATAMA,Y.ESKI_ERMENI,('g','G','i','Ii','sç','SÇ')):
        raw=extract(out,gid,w);name=f'gid_{gid}_U{code:04X}.png'
        im=Image.frombytes('P',(w,48),raw);im.putpalette(rgb);im.info['transparency']=bytes(alpha);im.save(BASE/name)
        doc['glyphs'][str(code)]={'file':name,'codepoint':code,'old_codepoint':old,'gid':gid,'source_metrics':list(struct.unpack_from('>3f',src,0x60+12*gid)),'new_metrics':list(struct.unpack_from('>3f',out,0x60+12*gid)),'new_width':w,'donors':[{'codepoint':ord(c),'gid':codes[ord(c)],'source_sha256':sha(extract(src,codes[ord(c)]))} for c in donors],'png_sha256':sha((BASE/name).read_bytes())}
    assert len(doc['glyphs'])==6 and not (BASE/'manifest.json').exists()
    (BASE/'manifest.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def check(source_file=None,output_file=None):
    # Independent byte-offset native ROI, header/mapping and palette verification.
    import dogrula as V
    a=(source_file or V.SRC/'STARWARS_FONT_NGC.FNT').read_bytes();b=(output_file or V.OUT/'STARWARS_FONT_NGC.FNT').read_bytes()
    m=manifest();assert sha(a)==m['source_sha256'] and sha(a[0x40bc0:0x40dc0])==m['palette_sha256'] and a[0x40bc0:]==b[0x40bc0:]
    for code,e in m['glyphs'].items():
        gid=e['gid'];assert list(struct.unpack_from('>3f',a,0x60+12*gid))==e['source_metrics'];assert list(struct.unpack_from('>3f',b,0x60+12*gid))==e['new_metrics']
        for d in e['donors']:assert sha(extract(a,d['gid']))==d['source_sha256']
        with Image.open(BASE/e['file']) as im:assert im.mode=='P' and im.size==(e['new_width'],48) and im.getpalette()==m['rgb_palette'] and list(im.info['transparency'])==m['alpha_palette'] and im.tobytes()==extract(b,gid,e['new_width'])
    print('EDITABLE C8 HATA 0: 6 exact native indexed masks, source palette and donor hashes verified')
if __name__=='__main__':check()
