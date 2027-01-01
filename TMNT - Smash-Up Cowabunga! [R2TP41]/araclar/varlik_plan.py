"""Editable native Turkish-only graphics/font cells. Source-bound, no original atlas copies."""
from pathlib import Path
import csv,hashlib,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
G=ROOT/'varliklar/gorsel';F=ROOT/'varliklar/fontlar'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def key(row):return sha(json.dumps(row,sort_keys=True,ensure_ascii=False).encode())
def title_image(src,row):
    import metal_title as M
    p=read(G/'title_plan.json')[key(row)]
    w,h,o=M.geometry(src);assert sha(src)==p['source_sha']==row['source_tpl_sha']
    assert p['row']==row and p['geometry']==[w,h,o,6] and p['header_sha']==sha(src[:o])
    im=Image.open(G/p['png']);assert im.mode=='RGBA' and list(im.size)==p['size']
    assert im.getchannel('A').getbbox()
    return im.copy()
def font_source(name,src):
    import native as N
    p=read(F/'glyph_plan.json')[name];f=N.Font(src)
    assert p['source_sha']==sha(src)
    assert p['geometry']==[f.cw,f.ch,f.fmt,f.sheets,f.rows,f.cols,f.tw,f.th]
    im=Image.open(F/p['png']);mode='LA' if f.fmt==2 else 'L'
    assert im.mode==mode and im.size==(f.cw*len(N.TR_LETTERS),f.ch)
    planes={}
    for i,ch in enumerate(N.TR_LETTERS):
        crop=im.crop((i*f.cw,0,(i+1)*f.cw,f.ch))
        pp=[]
        for band in crop.split():
            vals=list(band.getdata());assert all(v%17==0 for v in vals) and any(vals)
            pp.append([[vals[y*f.cw+x]//17 for x in range(f.cw)] for y in range(f.ch)])
        r=p['glyphs'][ch];assert r['roi']==[i*f.cw,0,(i+1)*f.cw,f.ch]
        assert r['metric']==list(f.metrik(f.gid(N.TAM_KAYNAK[ch])))
        planes[ch]=pp
    return p,planes
def install_name(src,built):
    import native as N
    p,planes=font_source('name',src);g=N.Font(built)
    for ch in N.TR_LETTERS:
        gid=g.gid(ch);assert gid==p['glyphs'][ch]['gid'] and list(g.metrik(gid))==p['glyphs'][ch]['metric']
        N.write_planes(g,gid,planes[ch])
    g.f[g.ptr:g.ptr+len(g.tex)]=g.tex
    g.arc[g.off:g.off+g.font_boyutu]=g.f
    return bytes(g.arc)
def verify_font_input(name,src,actual):
    import native as N
    p,planes=font_source(name,src);g=N.Font(actual)
    for ch in N.TR_LETTERS:
        gid=g.gid(ch);r=p['glyphs'][ch]
        assert gid==r['gid'] and list(g.metrik(gid))==r['metric'] and list(g.hucre(gid))==r['native_cell']
        assert N.glyph_planes(g,gid)==planes[ch]
def export():
    import metal_title as M
    import native as N
    from strap_dogrula import lzh,filesystem
    G.mkdir(parents=True,exist_ok=True);F.mkdir(parents=True,exist_ok=True)
    out=ROOT/'yama/riivolution/R2TP41/files';plan={}
    for source,table,counts in [(M.SOURCE,'menu_titles.csv',M.COUNTS),(M.SECOND_SOURCE,'menu_titles_ek.csv',M.SECOND_COUNTS),(M.THIRD_SOURCE,'menu_titles_uc.csv',M.THIRD_COUNTS)]:
        for pac,rs in M.rows(table=table,counts=counts).items():
            a=(source/'menu/0'/pac).read_bytes();b=(out/'menu/0'/pac).read_bytes()
            assert a==(source/'menu/1'/pac).read_bytes() and b==(out/'menu/1'/pac).read_bytes()
            orig,_=lzh(a);actual,_=lzh(b);fs=filesystem(orig)
            for r in rs:
                o,n=fs[r['archive']];old=orig[o:o+n];q,z=filesystem(old)[r['member']]
                src=old[q:q+z];new=actual[o+q:o+q+z]
                assert M.patch_tpl(src,r,editable=False)[0]==new
                L,T,R,B=map(int,r['roi'].split(','));im=M.metallic(r['TR'],R-L,B-T)
                k=key(r);name=f'{len(plan):02d}_{k[:10]}.png';im.save(G/name)
                w,h,base=M.geometry(src)
                plan[k]={'row':r,'source_sha':sha(src),'header_sha':sha(src[:base]),'geometry':[w,h,base,6],
                    'palette':None,'png':name,'size':list(im.size),'destination':[(L+R-im.width)//2,(T+B-im.height)//2],
                    'baseline_render_sha':sha(im.tobytes()),'baseline_tpl_sha':sha(new)}
    save(G/'title_plan.json',plan)
    old_d=N.dol_font((N.SOURCE/'sys/main.dol').read_bytes())[1];new_d=N.dol_font((out/'main.dol').read_bytes())[1]
    def name_font(p):
        arc=N.member(N.decode(p.read_bytes()),N.NAME_MEMBER)
        return N.member(arc,next(iter(N.u8(arc))))
    fontplan={}
    for name,src,actual in [('dol',old_d,new_d),('name',name_font(N.SOURCE/'files/COMMON.PAC'),name_font(out/'COMMON.PAC'))]:
        f,g=N.Font(src),N.Font(actual);mode='LA' if f.fmt==2 else 'L';im=Image.new(mode,(f.cw*len(N.TR_LETTERS),f.ch));records={}
        for i,ch in enumerate(N.TR_LETTERS):
            gid=g.gid(ch);planes=N.glyph_planes(g,gid);bands=[]
            for p in planes:
                band=Image.new('L',(f.cw,f.ch));band.putdata([v*17 for row in p for v in row]);bands.append(band)
            crop=Image.merge(mode,bands) if len(bands)>1 else bands[0]
            im.paste(crop,(i*f.cw,0))
            records[ch]={'gid':gid,'roi':[i*f.cw,0,(i+1)*f.cw,f.ch],'native_cell':list(g.hucre(gid)),
                'metric':list(g.metrik(gid)),'metric_donor':N.TAM_KAYNAK[ch]}
        png=name+'_tr.png';im.save(F/png)
        fontplan[name]={'source_sha':sha(src),'baseline_font_sha':sha(actual),'baseline_render_sha':sha(im.tobytes()),
            'geometry':[f.cw,f.ch,f.fmt,f.sheets,f.rows,f.cols,f.tw,f.th],'png':png,'glyphs':records}
    save(F/'glyph_plan.json',fontplan)
    for name,src,actual in [('dol',old_d,new_d),('name',name_font(N.SOURCE/'files/COMMON.PAC'),name_font(out/'COMMON.PAC'))]:
        verify_font_input(name,src,actual)
    print('EDITABLE EXPORT',len(plan),'title masks,',sum(len(x['glyphs']) for x in fontplan.values()),'glyphs')
if __name__=='__main__':export()
