from res_font import patch_res,patch_interface
from cfx_font import build_cfx
def build_fonts(root,source):
 out,proof=build_cfx(source)
 # The full Hayate/Adams library already contains genuine Turkish glyphs; leave it byte-identical.
 out={k:v for k,v in out.items() if v!=(source/k).read_bytes()}
 out['fonts_embedded.res']=patch_res((source/'fonts_embedded.res').read_bytes())[0]
 out['interface.res']=patch_interface((source/'interface.res').read_bytes())[0]
 return out
