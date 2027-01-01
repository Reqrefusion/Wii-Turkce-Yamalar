#!/usr/bin/env python3
"""Independent read-only native BMG/Yaz0/U8/Font and Riivolution validator."""
import argparse, csv, re, struct, xml.etree.ElementTree as ET
from pathlib import Path
from font_dogrula import members, verify_archive
import font_assets_dogrula

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = {"Award_E.szs": ("Common.bmg", "Menu.bmg", "Race.bmg"), "MenuOther_E.szs": ("StaffRoll.bmg",), "Race_E.szs": ("Number.bmg",)}
TOKEN = re.compile(r"⟦([0-9A-Fa-f]+)⟧")

def yaz0(raw):
    assert raw[:4] == b"Yaz0" and len(raw) >= 16
    n = int.from_bytes(raw[4:8], "big"); out = bytearray(); pos = 16
    while len(out) < n:
        flags = raw[pos]; pos += 1
        for bit in range(7,-1,-1):
            if len(out) == n: break
            if flags & (1 << bit):
                out.append(raw[pos]); pos += 1
            else:
                a,b = raw[pos:pos+2]; pos += 2
                back = ((a & 15) << 8 | b) + 1
                count = (a >> 4) + 2
                if count == 2: count = raw[pos] + 18; pos += 1
                assert back <= len(out) and len(out)+count <= n
                for _ in range(count): out.append(out[-back])
    return bytes(out)

def decode_csv(value):
    chunks=[]; pos=0
    for m in TOKEN.finditer(value):
        word=value[pos:m.start()]; assert "⟦" not in word and "⟧" not in word
        chunks.append(word.encode("utf-16be")); assert len(m[1]) % 4 == 0
        chunks.append(bytes.fromhex(m[1])); pos=m.end()
    rest=value[pos:]; assert "⟦" not in rest and "⟧" not in rest
    return b"".join(chunks)+rest.encode("utf-16be")

def controls(msg):
    result=[]; pos=0
    while pos < len(msg):
        word=msg[pos:pos+2]; assert len(word)==2 and word!=b"\0\0"
        if word == b"\0\x1a":
            length=msg[pos+2]; assert length>=4 and length%2==0 and pos+length<=len(msg)
            result.append(msg[pos:pos+length]); pos+=length
        else: pos+=2
    return result

def parse(raw):
    assert raw[:8]==b"MESGbmg1" and int.from_bytes(raw[8:12],"big")==len(raw)
    pos=32; sections={}
    for _ in range(int.from_bytes(raw[12:16],"big")):
        tag,n=struct.unpack_from(">4sI",raw,pos); assert n>=8 and pos+n<=len(raw) and tag not in sections
        sections[tag]=raw[pos:pos+n]; pos+=n
    assert pos==len(raw) and set(sections)=={b"INF1",b"DAT1",b"MID1"}
    inf,dat=sections[b"INF1"],sections[b"DAT1"]
    size,width=struct.unpack_from(">HH",inf,8); assert width==8 and 16+size*8<=len(inf)
    msgs=[]; invariant=bytearray(inf)
    for i in range(size):
        off=16+i*8; start=int.from_bytes(inf[off:off+4],"big")
        invariant[off:off+4]=b"\0"*4
        if not start: msgs.append(None); continue
        p=8+start; assert p%2==0 and p+2<=len(dat)
        q=p
        while q+2<=len(dat):
            word=dat[q:q+2]
            if word==b"\0\0": break
            if word==b"\0\x1a":
                assert q+4<=len(dat); n=dat[q+2]; assert n>=4 and n%2==0 and q+n<=len(dat); q+=n
            else: q+=2
        else: raise AssertionError("Missing message terminator")
        msg=dat[p:q]; controls(msg); msgs.append(msg)
    return raw[:8]+raw[12:32],bytes(invariant),sections[b"MID1"],msgs

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--source-ui",type=Path,default=Path.home()/"AppData/Local/Temp/opencode/wii/RMCP01/kaynak/DATA/files/Scene/UI")
    ap.add_argument("--output-dir",type=Path,default=ROOT/"yama"); args=ap.parse_args()
    with (ROOT/"ceviri/messages.csv").open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
    tr={decode_csv(r["EN"]):decode_csv(r["TR"]) if r["TR"] else decode_csv(r["EN"]) for r in rows}
    assert len(tr)==len(rows) and all(controls(k)==controls(v) for k,v in tr.items())
    expected={}; keys=set()
    for name,files in TEMPLATES.items():
        source=members(yaz0((args.source_ui/name).read_bytes()))
        for nm in files:
            hdr,inf,mid,msg=parse(source[nm]); keys.update(m for m in msg if m)
            expected[nm]=(hdr,inf,mid,[tr.get(m,m) for m in msg])
    assert keys==set(tr), (len(keys),len(tr))
    base=args.output_dir/"riivolution"; patch=base/"RMCP01/files/Scene/UI"
    xml=ET.parse(base/"RMCP01.xml").getroot(); refs={}
    for node in xml.findall("./patch/file"):
        d,e=node.get("disc"),node.get("external"); assert d not in refs and e=="RMCP01/files"+d
        assert (base/e).is_file(); refs[d]=e
    found=set(); copies=0; count=0
    for src in sorted(args.source_ui.glob("*_?.szs")):
        if src.stem[-1] not in "EFGIS": continue
        before=members(yaz0(src.read_bytes())); names=set(before)&set(expected)
        if not names: continue
        after=members(yaz0((patch/src.name).read_bytes())); assert before.keys()==after.keys()
        for nm in before:
            if nm in names:
                parsed=parse(after[nm]); assert parsed==expected[nm],(src.name,nm)
                copies+=1; count+=len(parsed[-1])
            else: assert before[nm]==after[nm],(src.name,nm)
        found.add("/Scene/UI/"+src.name)
    used={ch for r in rows for ch in TOKEN.sub("",r["TR"]) if ch not in "\r\n"}
    orig_font_arc=yaz0((args.source_ui/"Font.szs").read_bytes());final_font_arc=yaz0((patch/"Font.szs").read_bytes())
    verify_archive(orig_font_arc,final_font_arc,"kart_kanji_font.brfnt",used)
    font_assets_dogrula.verify(members(orig_font_arc)['kart_kanji_font.brfnt'],members(final_font_arc)['kart_kanji_font.brfnt'])
    found.add("/Scene/UI/Font.szs"); assert set(refs)==found and len(found)==51
    assert {p.relative_to(base).as_posix() for p in (base/"RMCP01").rglob("*") if p.is_file()}==set(refs.values())
    print(f"HATA 0: {len(rows)} unique CSV, {copies} native BMG copies, {count} physical records, {len(found)} verified FST targets")

if __name__=="__main__": main()
