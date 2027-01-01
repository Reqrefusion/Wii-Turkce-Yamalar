#!/usr/bin/env python3
"""Native BMG/Yaz0/U8/FST verifier, independent of the producer."""
import csv,hashlib,re,struct,xml.etree.ElementTree as ET
from pathlib import Path
from font_dogrula import node_paths, font, verify
ROOT=Path(__file__).resolve().parent.parent
SRC=Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\RSPP01\kaynak")
OUT=ROOT/"yama/riivolution"
LOCS=("EN","FR","GE","IT","SP")
REL="SportsStatic/local.carc"
FST_SHA="6008c355d0b59e04fb9a4e6b6c832574e1fcca4e0a0ef10678c4eab50b7e6a4d"
SOURCE_SHA={"EN":"36733e35a8e44ce9f665b02fda7c257f883f909b1f97d224be8b453c04755051","FR":"9de0dc8176ebe0b3c93292643a812dbae6ca492e162e3724e3d2f2081f1fdddb","GE":"9dd5bda0c9a495ad1c9c04296a8d37a1606c338d0912d527e39d18e3367183d3","IT":"eab0b920be3697169190775cde63550c4a6482b237bbf6b33173cd36bbc39198","SP":"1093d4516b9db55a738a850e15767a59fb56971ab9ef6a14fae2a5d23f92658f"}
FONT_SHA={"pac_nRodDb_32_I4.brfnt":"0623f01710e158924874a3b8de4bcb7ddd51c8d96718cff54a026d9152f58a5b","pac_nRodDb_32_IA4.brfnt":"1d46da2dd776c778558a85607bf553fd33a50ffed37347252365e9719c9a472e","pac_nRodDb_62_IA4.brfnt":"633e303e223cb93efa47416d30684177ae0e415b788c2c9bbd1983245388d99c","pac_nRodEb_32_I4.brfnt":"1d2b6782e0e56fff002609bd75f474c39a13760d1802de99070ca022300a354f","pac_nRodEb_70_IA4.brfnt":"70114a0126fc86233a9ace515a9cf5f9b731d4a1e3f0cf373bb9c53a49daa7cc"}
SIGN=re.compile(r"\[\[\d+\]\]|[\ue000-\uf8ff㌍㍗㌦㌣㌃㌶㍑+⇒×]")
def sha(b):return hashlib.sha256(b).hexdigest()
def u32(b,p):return int.from_bytes(b[p:p+4],"big")
def yaz(b):
    assert b[:4]==b"Yaz0"; n=u32(b,4); out=bytearray(); at=16
    while len(out)<n:
        mask=b[at];at+=1
        for bit in range(7,-1,-1):
            if len(out)==n:break
            if mask&(1<<bit):out.append(b[at]);at+=1
            else:
                a,z=b[at:at+2]; at+=2; dist=((a&15)<<8)+z+1; ln=a>>4
                if ln:ln+=2
                else:ln=b[at]+18;at+=1
                assert dist<=len(out) and len(out)+ln<=n
                for _ in range(ln):out.append(out[-dist])
    assert len(out)==n;return bytes(out)
def bmg(b):
    assert b[:8]==b"MESGbmg1" and u32(b,8)==len(b) and u32(b,12)==3 and b[16]==2
    sections={}; at=32
    for name in (b"INF1",b"DAT1",b"MID1"):
        assert b[at:at+4]==name; size=u32(b,at+4);assert size>=8 and size%32==0
        sections[name]=b[at:at+size];at+=size
    assert at==len(b)
    inf=sections[b"INF1"];dat=sections[b"DAT1"][8:];mid=sections[b"MID1"]
    count,entry=struct.unpack_from(">HH",inf,8); assert entry==12 and count in (133,1200)
    m=[]; esc=[]; offsets=[]; masked=bytearray(inf)
    for i in range(count):
        at=16+i*entry; off=u32(inf,at); masked[at:at+4]=bytes(4);offsets.append(off)
        assert off%2==0 and off<len(dat);parts=[];raw=[];pos=off
        while True:
            c=dat[pos:pos+2];assert len(c)==2
            if c==bytes(2):break
            if c==b"\x00\x1a":
                size=dat[pos+2];assert size>=4 and pos+size<=len(dat);raw.append(dat[pos:pos+size]);parts.append(f"[[{len(raw)-1}]]");pos+=size
            else:parts.append(c.decode("utf-16-be"));pos+=2
        m.append("".join(parts));esc.append(raw)
    return m,esc,bytes(masked),mid,b[:8]+b[12:32],offsets

def fpaths(b):
    n=u32(b,8); names=12*n; stack=[("",n)];out={}
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        t,o,z=struct.unpack_from(">III",b,12*i);p=names+(t&0xffffff);name=b[p:b.index(0,p)].decode("latin1");path=stack[-1][0]+"/"+name
        if t>>24:stack.append((path,z))
        else:out[path]=z
    return out

def main():
    rows=list(csv.DictReader((ROOT/"ceviri/msbt/RSPP01.csv").open(encoding="utf-8-sig",newline="")))
    variants=list(csv.DictReader((ROOT/"ceviri/msbt/locale_overrides.csv").open(encoding="utf-8-sig",newline="")))
    canon={r["anahtar"]:r for r in rows};variant={(r["locale"],r["anahtar"]):r for r in variants};assert len(rows)==len(canon)==1333 and len(variant)==len(variants)
    used=set("".join(r["TR"] for r in rows+variants))-set("\n\r\t")
    fs=(SRC/"sys/fst.bin").read_bytes(); assert sha(fs)==FST_SHA;paths=fpaths(fs)
    xml=ET.parse(OUT/"RSPP01.xml");nodes=xml.findall(".//file");expected={f"/{l}/{REL}" for l in LOCS}; assert len(nodes)==5 and {n.attrib["disc"] for n in nodes}==expected and expected<=paths.keys()
    all_orig={};all_patch={};total=0;esccount=0;nrows=0;filled=0;unchanged=0;changed_members=0;seen=set();diff_meta=0
    for l in LOCS:
        b=(SRC/"files"/l/REL).read_bytes();assert sha(b)==SOURCE_SHA[l]; all_orig[l]=node_paths(yaz(b))
        p=OUT/"RSPP01/files"/l/REL; out=p.read_bytes();total+=len(out);all_patch[l]=node_paths(yaz(out));assert all_orig[l].keys()==all_patch[l].keys()
    en=all_orig["EN"]
    for l in LOCS:
        a,b=all_orig[l],all_patch[l]
        for path,orig in a.items():
            if orig is None:assert b[path] is None;continue
            name=path.rsplit("/",1)[-1];new=b[path]
            if name in FONT_SHA:
                import os
                if os.environ.get("RSPP01_FONT_MODE")=="generated":assert sha(new)==FONT_SHA[name]
                else:
                    from font_work import validate
                    validate(name,en[path],new)
                    assert new==all_patch["EN"][path]
                if l=="EN":verify(en[path],new,used)
                changed_members+=1
            elif name in ("common_message.bmg","sports_message.bmg"):
                msgs,esc,inf,mid,hdr,off=bmg(orig); trans,tesc,tinf,tmid,thdr,toff=bmg(new); em,ee,*_=bmg(en[path]); assert inf==tinf and mid==tmid and hdr==thdr and esc==tesc
                keys=[f"{name.split('_')[0]}_{i}" for i in range(len(em))]
                for i,k in enumerate(keys):
                    r=canon[k];assert r["EN"]==em[i]
                    key=(l,k);sd=esc[i]!=ee[i] or SIGN.findall(msgs[i])!=SIGN.findall(em[i]) or bool(msgs[i])!=bool(em[i])
                    if sd:
                        v=variant[key];assert v["SRC"]==msgs[i];expected=v["TR"];seen.add(key)
                    else:expected=r["TR"]
                    assert expected==trans[i] and bool(msgs[i])==bool(expected) and SIGN.findall(msgs[i])==SIGN.findall(expected),(l,k)
                    if l=="EN":assert em[i].count("\n")==expected.count("\n")
                    nrows+=1;filled+=bool(expected);esccount+=len(esc[i])
                changed_members+=1
            else:assert new==orig,(l,path);unchanged+=1
    assert seen==set(variant)
    assert all(n.attrib["external"]=="RSPP01/files"+n.attrib["disc"] for n in nodes)
    assert {str(p.relative_to(OUT)).replace("\\","/") for p in (OUT/"RSPP01").rglob("*") if p.is_file()}=={n.attrib["external"] for n in nodes}
    print(f"HATA 0 | {nrows} native messages, {filled} nonempty, {esccount} escape sequences, {len(variant)} locale overrides | {unchanged} original non-text members exact | 5 FST files, {total} bytes")
if __name__=="__main__":main()
