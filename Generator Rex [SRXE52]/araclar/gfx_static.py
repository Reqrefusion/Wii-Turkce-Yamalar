"""Source-bound static DefineText upgrade quantity label, preserve layout and every other tag."""
import csv,struct
from gfxfont import tags,font,Writer
from gfx_ui_codec import sha
from format import GAME
def row():
    with (GAME/'ceviri/gfx_static.csv').open(encoding='utf-8-sig',newline='') as f:rs=list(csv.DictReader(f))
    assert len(rs)==1
    return rs[0]
def patch(raw,r):
    result=bytearray(raw);tt=list(tags(raw))
    fid=int(r['font']);fm=next(font(b)[4] for t,_,_,b in tt if t==75 and font(b)[0]==fid)
    codes=list(fm);x=next((s,p,b) for t,s,p,b in tt if t==11 and int.from_bytes(b[:2],'little')==int(r['id']))
    st,p,b=x
    from native_inputs import guard_static
    guard_static(r,b)
    assert sha(b)==r['source_sha'] and b[11:13]==bytes([6,10]) and b[13]==143 and int.from_bytes(b[14:16],'little')==fid
    assert b[25]==len(r['EN'])==8 and b[-1]==0
    # Existing layout is one record with 6-bit glyph index, signed 10-bit native advance.
    old=int.from_bytes(b[26:-1],'big')
    pairs=[((old>>(16*(7-i)+10))&63,(old>>(16*(7-i)))&1023) for i in range(8)]
    assert ''.join(chr(codes[i]) for i,_ in pairs)==r['EN']
    native={chr(codes[i]):a for i,a in pairs}
    native['İ']=native['I']
    for c in r['TR']:assert ord(c) in fm
    advances=[native.get(c,round(fm[ord(c)][1]*480/20480)) for c in r['TR']]
    assert all(0<a<512 for a in advances) and sum(advances)<=sum(a for _,a in pairs)
    gb=max(6,max(codes.index(ord(c)) for c in r['TR']).bit_length())
    w=Writer()
    for c,a in zip(r['TR'],advances):w.write(codes.index(ord(c)),gb);w.signed(a,10)
    body=b[:11]+bytes([gb,10])+b[13:25]+bytes([len(r['TR'])])+bytes(w.b)+b'\0'
    result[st:p+len(b)]=struct.pack('<HI',(11<<6)|63,len(body))+body
    struct.pack_into('<I',result,4,len(result))
    assert [t for t,*_ in tags(result)]==[t for t,*_ in tt]
    return bytes(result)
