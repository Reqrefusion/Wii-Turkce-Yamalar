"""Independent text-only PTEX checks: source descriptors/hash, alpha bounds, blank tiles immutable."""
import csv,hashlib
from dirt_codec import ROOT
def selected(name):
    return {int(r['hash'],16):r for r in csv.DictReader((ROOT/'ceviri/raster.csv').open(encoding='utf-8-sig',newline='')) if r['file']==name}
def verify_label(name,key,original,new):
    r=selected(name)[key];off,d,c,a=original;off2,d2,c2,a2=new
    # Only physical offset can differ from native source after known font expansion.
    assert off==off2 and d[:6]==d2[:6] and d[7:]==d2[7:]
    assert hashlib.sha256(c+a).hexdigest()==r['source_sha256'] and r['EN'] and r['TR'] and c+a!=c2+a2
    w,h,pw,ph=d[2:6];assert (w,h)==(int(r['width']),int(r['height']))
    assert len(c)==len(c2)==len(a)==len(a2)==pw*ph//2
    changed=0;oldalpha=newalpha=0
    for i in range(0,len(a),32):
        oldalpha+=sum(bool(x) for x in a[i:i+32]);newalpha+=sum(bool(x) for x in a2[i:i+32])
        if a[i:i+32]==bytes(32) and a2[i:i+32]==bytes(32):assert c[i:i+32]==c2[i:i+32]
        changed+=c[i:i+32]!=c2[i:i+32] or a[i:i+32]!=a2[i:i+32]
    assert oldalpha>0 and newalpha>0 and changed>4
    return changed


def verify_shared(name,old,new):
    import struct
    from dirt_codec import chunks
    assert len(old)==len(new);a=chunks(old);b=chunks(new);assert [x[0] for x in a]==[x[0] for x in b]
    mask=bytearray(new);pos=0;count=tiles=0;seen=set();wanted=selected(name)
    for (tag,s,pad),(tag2,t,pad2) in zip(a,b):
        assert len(s)==len(t) and pad==pad2
        if tag==b'PTEX':
            for i in range(struct.unpack_from('>I',s,8)[0]):
                off=12+i*32;d=struct.unpack_from('>II4H4I',s,off);key,fmt,w,h,pw,ph,o,fx,fy,z=d
                if key not in wanted:continue
                assert key not in seen;seen.add(key);assert d==struct.unpack_from('>II4H4I',t,off) and fmt==2
                tiles+=verify_label(name,key,(off,d,s[o:o+z],s[o+z:o+2*z]),(off,d,t[o:o+z],t[o+z:o+2*z]));count+=1
                k=pos+16+o;mask[k:k+2*z]=old[k:k+2*z]
        pos+=16+len(s)+len(pad)
    assert seen==set(wanted) and bytes(mask)==old
    print('SHARED HATA 0:',count,'labels',tiles,'changed tiles; all other DAT bytes exact')
    return count,tiles
