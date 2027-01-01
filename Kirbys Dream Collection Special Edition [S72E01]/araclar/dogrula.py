#!/usr/bin/env python3
"""Validate generated files against read-only original files and translations."""
from pathlib import Path
import csv, os, sys, re, struct, xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(P.parent/"araclar"))
sys.path.insert(0,str(P.parent/"araclar/msbt"))
import brfnt_tr as B
import riivolution_xml as R
import yama_uret as Y
from font_dogrula import verify as native_font
ID=Y.ID6
S=Y.KAYNAK
O=P/"yama/riivolution"/ID
rows={}
used=set(map(chr,range(32,127))) | set(B.TAM_HEDEFLER)
for f in (P/"ceviri/msbt").glob("*.csv"):
    rows[f.stem]={r["anahtar"]:r for r in csv.DictReader(f.open(encoding="utf-8-sig",newline=""))}
    for r in rows[f.stem].values():
        for k,v in r.items():
            if k!="anahtar" and v: used.update(v)
SIG=re.compile(r"⟦MSBT:[^⟧]+⟧")
def native_msbt(path):
    import msbt_arac as M
    data=path.read_bytes();assert data[:10]==b'MsgStdBn\xfe\xff' and data[12]==1
    assert struct.unpack_from('>I',data,18)[0]==len(data) and struct.unpack_from('>H',data,14)[0]==3
    pos=32;blocks={}
    for _ in range(3):
        tag=data[pos:pos+4];size=struct.unpack_from('>I',data,pos+4)[0];end=pos+16+size;aligned=(end+15)//16*16
        assert tag not in blocks and end<=len(data) and aligned<=len(data)
        blocks[tag]=(data[pos:pos+16],data[pos+16:end],data[end:aligned]);pos=aligned
    assert pos==len(data) and set(blocks)=={b'LBL1',b'ATR1',b'TXT2'}
    txt=blocks[b'TXT2'][1];n=struct.unpack_from('>I',txt)[0];offsets=list(struct.unpack_from('>'+str(n)+'I',txt,4));assert offsets==sorted(offsets) and all(4+4*n<=o<len(txt) and o%2==0 for o in offsets)
    assert all(txt[o-2:o]==b'\0\0' for o in offsets[1:]) and (not n or txt[-2:]==b'\0\0')
    m,sik=M.dosya_oku(path);assert not sik and m.endian=='>' and m.kodlama==1 and len(m.etiketler)==len(m.metinler_ham)==n
    rows={k:M.ham_metin(h,m.endian,m.kodlama) for k,h in zip(m.etiketler,m.metinler_ham)};assert len(rows)==n
    return data,blocks,rows
def paths():
    env=R.disk_envanteri(ID)
    files=ET.parse(O.with_suffix(".xml")).findall(".//file")
    found=set()
    for f in files:
        rel=f.attrib["external"]
        assert rel.startswith(ID+"/")
        p=O.parent/rel
        assert p.is_file()
        if "/vc_system/" in rel or "/n64_vc/" in rel:
            assert f.attrib["disc"] in env.values() and f.get("offset") is not None
        else:
            assert f.attrib["disc"]==R.disc_yolu(p.relative_to(O).as_posix(),env)
        assert rel not in found
        found.add(rel)
    assert found=={ID+"/"+p.relative_to(O).as_posix() for p in O.rglob("*") if p.is_file()}
    return len(found)

def main():
    n=controls=changed=translated=sources=0
    for stem,table in rows.items():
        dst=O/"files/msg/US_English"/(stem+".msbt");src=S/"files/msg/US_English"/dst.name
        a,ab,arows=native_msbt(src);sources+=1
        assert set(arows)==set(table) and all(arows[k]==r['EN'] for k,r in table.items())
        expected={k:(r['TR'] if r['TR'].strip() else r['EN']) for k,r in table.items()}
        for k,r in table.items():
            assert SIG.findall(expected[k])==SIG.findall(r['EN']),(stem,k)
            controls+=len(SIG.findall(r['EN']));changed+=r['EN']!=expected[k];translated+=bool(r['TR'].strip());n+=1
        if not dst.exists():
            assert not any(r['TR'].strip() for r in table.values());continue
        b,bb,brows=native_msbt(dst)
        assert list(arows)==list(brows) and brows==expected and a[:18]==b[:18] and a[22:32]==b[22:32]
        assert all(ab[k]==bb[k] for k in (b'LBL1',b'ATR1')),(stem,'metadata')
    gl=sum(native_font(name,(S/'files/font/jp'/name).read_bytes(),(O/'files/font/jp'/name).read_bytes(),used) for name in Y.FONTLAR)
    from vc_st10_dogrula import verify as verify_st10
    vc_count,vc_bytes=verify_st10(O)
    from native_home_dogrula import verify as verify_home
    home_count=verify_home(O)
    from native_strap_dogrula import verify as verify_strap
    strap_count=verify_strap(O)
    from vc_system_dogrula import verify as verify_vc_system
    vc_system_count=verify_vc_system(O.parent)
    from n64_vc_dogrula import verify as verify_n64_vc
    n64_count,n64_fallbacks=verify_n64_vc(O.parent)
    from vc_manual_dogrula import verify as verify_manual
    manual_count=verify_manual(O)
    size=sum(p.stat().st_size for p in O.rglob('*') if p.is_file());count=paths();assert count==48 and manual_count==6 and n64_count==2 and vc_system_count==6 and vc_count==12 and home_count==6 and strap_count==1
    print(f'HATA 0; {sources} source MSBT, {n} records, {translated} nonblank TR, {changed} EN-different, {controls} exact control tokens, 17 output MSBT, 8 fonts ({gl} new glyphs), {count} XML entries, {size} bytes')
if __name__=="__main__":main()
