"""Mirror the source-identical BadaBoom font in the independent loading-screen package."""
from loc_codec import ROOT,unpack,pack
from font_tr import FONT_REL,ALPHA,PLANE,GLYPH,COUNT,WIRE
import hashlib
REL='files/LoadingScreens/0000000100000001.ls'
SHA='14f80552150cec7989df94193e7e7f64bdbdfc9149956526d68ad8e01605f3d2'
DELTA=-0x5848
def payload(gam_patch):
    source=(ROOT/REL).read_bytes();assert hashlib.sha256(source).hexdigest()==SHA
    original=unpack(source);old=unpack((ROOT/FONT_REL).read_bytes());new=unpack(gam_patch)
    for a,n in ((0x7980,17),(0x7991,2*PLANE),(GLYPH-4,4+COUNT*WIRE)):
        assert original[a+DELTA:a+DELTA+n]==old[a:a+n]
    out=bytearray(original)
    for a,n in ((ALPHA,PLANE),(GLYPH,COUNT*WIRE)):
        out[a+DELTA:a+DELTA+n]=new[a:a+n]
    assert out!=original
    return pack(source,out)
