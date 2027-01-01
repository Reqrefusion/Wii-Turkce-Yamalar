"""Validate actual U8 member offsets and source text/font data independently."""
import csv,sys,struct,re,xml.etree.ElementTree as ET
from pathlib import Path
import yama_uret as G
import brfnt_tr as B
import riivolution_xml as R
P=Path(__file__).resolve().parent.parent
S=G.KAYNAK/"DATA/files/EN/content2"
O=P/"yama/riivolution/SOME01/files/EN/content2"
def entries(path):
    d=G.yaz0_ac(path.read_bytes()); assert d[:4]==bytes.fromhex("55aa382d")
    root,head,data=struct.unpack_from(">III",d,4)
    assert root+head<=data<=len(d)
    n=struct.unpack_from(">I",d,root+8)[0]
    assert root+n*12<=root+head
    nodes=G.u8_oku(d)
    assert all(typ or 0<=off<=len(d)-size for typ,n,off,size in nodes)
    return [(typ,n,off,size,d[off:off+size] if typ==0 else None) for typ,n,off,size in nodes]
def native_bmg(b):
    assert b[:8]==b'MESGbmg1' and struct.unpack_from('>I',b,8)[0]==len(b)
    assert b[0x20:0x24]==b'INF1'
    infsz,count,esz=struct.unpack_from('>IHH',b,0x24)
    dat=0x20+infsz
    assert dat%32==0 and b[dat:dat+4]==b'DAT1'
    ds=struct.unpack_from('>I',b,dat+4)[0]
    assert ds%32==0 and dat+ds<=len(b) and b[dat+8:dat+10]==b'\0\0'
    assert b[dat+ds:dat+ds+4]==b'MID1'
    assert struct.unpack_from('>I',b,dat+ds+4)[0]==len(b)-(dat+ds)
    base=dat+8; out=[]; controls=[]; info=bytearray(b[0x20:dat])
    for i in range(count):
        t=16+i*esz
        off=struct.unpack_from('>I',info,t)[0];info[t:t+4]=b'\0'*4
        pos=base+off; assert base+2<=pos<dat+ds
        words=bytearray(); tags=[]; parts=[]
        while pos+2<=dat+ds:
            ch=b[pos:pos+2]
            if ch==b'\0\0':break
            if ch==b'\0\x1a':
                if words:parts.append(words.decode('utf-16-be'));words.clear()
                n=b[pos+2];assert n>=4 and pos+n<=dat+ds
                parts.append(f'[[{len(tags)}]]');tags.append(b[pos:pos+n]);pos+=n
            else:words+=ch;pos+=2
        assert pos+2<=dat+ds and b[pos:pos+2]==b'\0\0'
        if words:parts.append(words.decode('utf-16-be'))
        out.append(''.join(parts));controls.append(tags)
    return out,controls,bytes(info),b[dat+ds:]
def main():
    rows=list(csv.DictReader((P/"ceviri/msbt/SOME01.csv").open(encoding="utf-8-sig",newline="")))
    table={r["anahtar"]:r for r in rows}; assert len(table)==len(rows)==1817
    seen=set(); nctrl=0; diff=0
    used=set(map(chr,range(32,127)))|set(B.TAM_HEDEFLER)
    for r in rows:
        for k,v in r.items():
            if k!="anahtar" and v:used.update(v)
    n=0
    for name in ("layout_common.szs","layout_grading2P.szs","layout_receive.szs"):
        a,b=entries(S/"layout"/name),entries(O/"layout"/name)
        assert [(t,k) for t,k,*_ in a]==[(t,k) for t,k,*_ in b]
        for x,y in zip(a,b):
            typ,k,off,size,old=x; _,_,off2,size2,new=y
            if typ:
                assert (off,size)==(off2,size2)
                continue
            if not k.endswith(".brfnt"):
                assert old==new,(name,k)
                continue
            f,q=B.Font(old),B.Font(new)
            import os
            if os.environ.get("SOME01_FONT_MODE")!="generated":
                from font_work import validate_inputs
                validate_inputs(name,k,old,new)
            for ch in used:
                if ord(ch) in f.cmap:
                    i,j=f.gid(ch),q.gid(ch)
                    assert i==j and f.metrik(i)==q.metrik(j) and B.glyph_planes(f,i)==B.glyph_planes(q,j),(name,k,ch)
            for tr,base in B.TAM_KAYNAK.items():
                assert ord(tr) in q.cmap
                if ord(tr) not in f.cmap:
                    j=q.gid(tr)
                    assert j!=q.gid(base) and B.glyph_planes(q,j)!=B.glyph_planes(f,f.gid(base))
                    assert q.metrik(j)==f.metrik(f.gid(base))
            n+=1
    orig=entries(S/"message/riq_E.szs");new=entries(O/"message/riq_E.szs")
    assert [(t,k) for t,k,*_ in orig]==[(t,k) for t,k,*_ in new]
    m=0
    for x,y in zip(orig,new):
        typ,k,_,_,old=x; _,_,_,_,patched=y
        if typ:continue
        if not k.endswith(".bmg"):assert old==patched;continue
        a,at,ai,am=native_bmg(old);b,bt,bi,bm=native_bmg(patched)
        assert len(a)==len(b) and at==bt and ai==bi and am==bm,(k,'BMG native metadata')
        for i,(en,tr) in enumerate(zip(a,b)):
            key=k[:-4]+"_"+str(i); seen.add(key)
            want=table[key];assert en==want['EN']
            assert tr==(want['TR'] if want['TR'].strip() else en),(k,i)
            assert re.findall(r'\[\[\d+\]\]',en)==re.findall(r'\[\[\d+\]\]',tr)
            assert en.count('\n')==tr.count('\n')
            nctrl+=len(at[i]);diff+=en!=tr;m+=1
    assert seen==set(table)
    print('BMG native source records',m,'source-different',diff,'controls',nctrl)
    xml=P/"yama/riivolution/SOME01.xml";env=R.disk_envanteri("SOME01")
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import strap_ortak;strap_ortak.dogrula("SOME01")
    files=[e for e in ET.parse(xml).findall(".//file") if not strap_ortak.strap_mi(e.get("disc"))]
    assert len(files)==5
    for e in files:
        f=xml.parent/e.get("external");assert f.is_file() and e.get("disc")==R.disc_yolu(f.relative_to(xml.parent/"SOME01").as_posix(),env)
    print(f"HATA 0 | {n} fonts with 12 TR | {m} messages | {len(files)} XML")
if __name__=="__main__":main()
