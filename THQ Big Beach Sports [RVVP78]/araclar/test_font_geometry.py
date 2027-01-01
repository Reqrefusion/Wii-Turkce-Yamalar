"""Native Turkish glyph geometry regression tests (no file writes)."""
import hashlib,struct,traceback,sys
import yama_uret as y
import dogrula as d
import font_work as f

def main():
    source=(y.K/'fontimages/fontimages.asset').read_bytes()
    patched=(y.YAMA/'riivolution/RVVP78/files/locale/en/fontimages/fontimages.asset').read_bytes()
    _,tr,extra=y.stringtable_yaz()
    assert y.dogrula_fontimages(patched,tr,extra)
    assert d.font_check(source,patched)==84
    plan=f.info()
    a,b=plan['glyphs'][:2]
    assert a['font']==b['font']==0
    p=a['metric_offset']
    def reject(name,blob,expected):
        # Temporarily bypass only the fixed output SHA guard so malformed in-memory
        # target metrics actually exercise the independent geometric assertions.
        old=d.FONT_SHA
        d.FONT_SHA=hashlib.sha256(blob).hexdigest()
        try:
            for check in (lambda:y.dogrula_fontimages(bytes(blob),tr,extra),
                          lambda:d.font_check(source,bytes(blob))):
                try:
                    check()
                except AssertionError:
                    line=traceback.extract_tb(sys.exc_info()[2])[-1]
                    assert expected in line.line.replace(' ',''),(name,line.line)
                    print(name,line.name,'rejected')
                else:
                    raise AssertionError((name,'malformed target accepted'))
        finally:
            d.FONT_SHA=old
    bad=bytearray(patched)
    struct.pack_into('>H',bad,p+18,a['target_metric'][9]+1)
    reject('target_width',bad,'x1-x+1')
    bad=bytearray(patched)
    for k in (4,5,6,9,10):
        struct.pack_into('>H',bad,p+k*2,b['target_metric'][k])
    reject('target_overlap',bad,'intersection')
    bad=bytearray(patched)
    x,y0,w,x1,y1=(a['target_metric'][k] for k in (4,5,6,9,10))
    for yy in range(y0,y1+1):
        for xx in range(x,x+w):
            off=a['native_atlas_offset']+2*(((yy//4)*64+xx//4)*16+(yy%4)*4+xx%4)
            bad[off:off+2]=b'\0\0'
    reject('empty_target_ink',bad,'any(')
    print('HATA 0 | positive 84 target cells; 3 invalid cases rejected by both validators')

if __name__=='__main__':main()
