"""Official unchanged Turkish font: native PAK/GFX/DefineFont3 glyph proof."""
from pathlib import Path
import json,hashlib,struct,zlib,sys
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar'/'official_font'
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/SERP4Q/kaynak/DATA/files/packfiles/UIfont_tu.pak'
def sha(b):return hashlib.sha256(b).hexdigest()
def scan():
    raw=SRC.read_bytes();manifest=json.loads((ROOT/'araclar/native_sources.json').read_text(encoding='utf-8'))
    assert sha(raw)==manifest['packfiles/UIfont_tu.pak']['sha256']
    for name in ('UIfont_en.pak','UIfont_tu.pak'):
        from bind_font import bind_font
        assert (ROOT/'yama/riivolution/SERP4Q/files/packfiles'/name).read_bytes()==(bind_font(raw) if name=='UIfont_en.pak' else raw)
    assert raw[:4]==b' KAP' and struct.unpack_from('>I',raw,32)[0]==1
    usize,csize,span=struct.unpack_from('>III',raw,36);assert usize==95736 and 96+span==len(raw)
    data=zlib.decompress(raw[96:96+csize]);assert len(data)==usize and data[:3]==b'GFX' and struct.unpack_from('<I',data,4)[0]==len(data)
    pos=8+(5+(data[8]>>3)*4+7)//8+4;tags=[];font=None
    while pos+2<=len(data):
        h=struct.unpack_from('<H',data,pos)[0];pos+=2;tag=h>>6;n=h&63
        if n==63:n=struct.unpack_from('<I',data,pos)[0];pos+=4
        assert pos+n<=len(data);b=data[pos:pos+n]
        if tag==75:assert font is None;font=b
        tags.append([tag,pos,n,sha(b)]);pos+=n
        if tag==0:break
    assert pos==len(data) and font is not None
    x=font;n=struct.unpack_from('<H',x,5+x[4])[0];o=7+x[4]
    assert x[2]&0x8c==0x8c and n==189
    ofs=struct.unpack_from('<'+'I'*(n+1),x,o);assert ofs[0]==4*(n+1) and list(ofs)==sorted(ofs)
    cpos=o+ofs[-1];codes=struct.unpack_from('<'+'H'*n,x,cpos);assert len(set(codes))==n
    p=cpos+n*2;metric=x[p:p+6];p+=6
    adv=struct.unpack_from('<'+'h'*n,x,p);p+=2*n;bounds=[]
    for _ in range(n):s=(5+(x[p]>>3)*4+7)//8;bounds.append(x[p:p+s]);p+=s
    ker=x[p:];assert len(ker)==2+6*struct.unpack_from('<H',ker)[0]
    tr=set(map(ord,'ğĞıİşŞçÇöÖüÜ'));assert tr<=set(codes)
    rows=[]
    for i,c in enumerate(codes):
        shape=x[o+ofs[i]:o+ofs[i+1]]
        r={'codepoint':c,'gid':i,'native_shape_offset':o+ofs[i],'native_shape_bytes':len(shape),'native_shape_sha256':sha(shape),'advance':adv[i],'bounds_hex':bounds[i].hex()}
        if c in tr:r['tr_shape_native_hex']=shape.hex()
        rows.append(r)
    return {'file':'packfiles/UIfont_tu.pak','source_sha256':sha(raw),'gfx_sha256':sha(data),'definefont3_sha256':sha(x),'font_name':x[5:5+x[4]].rstrip(b'\0').decode('latin1'),'native_metrics_hex':metric.hex(),'kerning_count':struct.unpack_from('<H',ker)[0],'kerning_sha256':sha(ker),'tags':tags,'glyphs':rows,'note':'Official unchanged font; no synthetic glyph or mask. Only 12 selected native Turkish outlines and metadata archived.'}
if __name__=='__main__':
    p=scan();file=BASE/'plan.json'
    if '--export' in sys.argv:
        BASE.mkdir(parents=True,exist_ok=True);file.write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    assert json.loads(file.read_text(encoding='utf-8'))==p
    print('SERP4Q SOURCE FONT HATA0',p['font_name'],len(p['glyphs']),'native glyphs',sum('tr_shape_native_hex' in g for g in p['glyphs']),'actual Turkish outlines; native font and English binding verified')
