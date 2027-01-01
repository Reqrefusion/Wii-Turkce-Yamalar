#!/usr/bin/env python3
"""Rebuild SGHE41 text and edited native font plan without deleting other payloads."""
import csv,struct
from pathlib import Path
import xml.etree.ElementTree as ET
from font_uret import build_fonts
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/SGHE41/kaynak/DATA/files/art/FE'
YAMA=ROOT/'yama/riivolution'
OUT=YAMA/'SGHE41/files'

def loc_build(b,rows):
    assert b[:4]==b'NLOC'
    n=int.from_bytes(b[12:16],'big');base=20+8*n
    assert n==len(rows)==771
    mapping={r['EN']:r['TR'] for r in rows if r['TR'].strip()}
    tab=[bytearray(b[20+8*i:28+8*i]) for i in range(n)]
    offsets=[int.from_bytes(t[4:8],'big') for t in tab]
    def get(off):
        pos=base+2*off;assert pos+2<=len(b);q=pos
        while q+2<=len(b) and b[q:q+2]!=b'\0\0':q+=2
        assert q+2<=len(b);return b[pos:q].decode('utf-16-be')
    assert [get(x) for x in offsets]==[r['EN'] for r in rows]
    pool=bytearray();refs={}
    for off in sorted(set(offsets)):
        s=get(off);refs[off]=len(pool)//2
        pool+=mapping.get(s,s).encode('utf-16-be')+b'\0\0'
    out=bytearray(b[:20])
    for t,off in zip(tab,offsets):t[4:8]=refs[off].to_bytes(4,'big');out+=t
    out+=pool
    return bytes(out)

def xml_bytes(paths):
    root=ET.Element('wiidisc',version='1',root='/riivolution')
    ET.SubElement(root,'id',game='SGHE')
    sec=ET.SubElement(ET.SubElement(root,'options'),'section',name="Tom Clancy's Ghost Recon Türkçe Yama")
    opt=ET.SubElement(sec,'option',name='Türkçe yama',id='tr_yama',default='1')
    ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
    p=ET.SubElement(root,'patch',id='tr_patch')
    for rel in sorted(paths):ET.SubElement(p,'file',disc='/'+rel,external='SGHE41/files/'+rel)
    ET.indent(root)
    import io
    buf=io.BytesIO();ET.ElementTree(root).write(buf,encoding='utf-8',xml_declaration=True)
    return buf.getvalue()

def build():
    rows=list(csv.DictReader((ROOT/'ceviri/strings.csv').open(encoding='utf-8-sig',newline='')))
    outputs={'art/FE/english.loc':loc_build((SOURCE/'english.loc').read_bytes(),rows)}
    for name,b in build_fonts(SOURCE/'fonts').items():outputs['art/FE/fonts/'+name]=b
    assert len(outputs)==4
    old={p.relative_to(OUT).as_posix() for p in OUT.rglob('*') if p.is_file()}
    assert old<=set(outputs),'unexpected patch files: no automatic deletion'
    for rel,b in outputs.items():
        p=OUT/rel;assert OUT.resolve() in p.resolve().parents;p.parent.mkdir(parents=True,exist_ok=True)
        if not p.is_file() or p.read_bytes()!=b:p.write_bytes(b)
    xml=YAMA/'SGHE41.xml';xml.write_bytes(xml_bytes(outputs))
    print(len(outputs),'native patch files',sum(map(len,outputs.values())),'bytes')
if __name__=='__main__':build()
