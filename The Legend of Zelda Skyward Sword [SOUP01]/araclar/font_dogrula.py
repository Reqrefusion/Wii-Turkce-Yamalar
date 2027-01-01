from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as B
ID6=ROOT.name.rsplit('[',1)[-1].rstrip(']')
SRC=Path.home()/'AppData/Local/Temp/opencode/wii'/ID6/'kaynak/DATA/files'
DST=ROOT/'yama/riivolution'/ID6/'files'
def check_fonts():
    paths=sorted(DST.rglob('*.brfnt')); assert paths
    for dst in paths:
        src=SRC/dst.relative_to(DST)
        if dst.name == 'special_00.brfnt':
            import zelda_ui
            zelda_ui.verify_special(src.read_bytes(),dst.read_bytes())
            print(dst.name,'12 Türkçe harf, 56 eski karakter ve metrikler doğrulandı')
            continue
        from font_assets_dogrula import verify
        verify(dst.name,src.read_bytes(),dst.read_bytes())
        a,b=B.Font(src.read_bytes()),B.Font(dst.read_bytes())
        assert all(ord(c) in b.cmap for c in 'çÇğĞıİöÖşŞüÜ')
        new=0
        for c in 'ğĞıİşŞ':
            if ord(c) not in a.cmap:
                assert B.glyph_planes(b,b.gid(c))!=B.glyph_planes(a,a.gid(B.KAYNAK[c]));new+=1
        for c in range(32,127):
            if c in a.cmap:
                gid=a.cmap[c];assert b.cmap[c]==gid and a.metrik(gid)==b.metrik(gid) and B.glyph_planes(a,gid)==B.glyph_planes(b,gid), (dst,c)
        print(dst.name,new,'yeni glif; 12 TR harfi, ASCII glif/piksel/metrik OK')
    print('FONT HATA 0')
if __name__=='__main__':check_fonts()
