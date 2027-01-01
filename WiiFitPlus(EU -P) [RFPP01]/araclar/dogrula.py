#!/usr/bin/env python3
"""Native Wii Fit Plus EN-template BMG, U8, font and FST checks (without producer)."""
import csv,re,struct,argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from font_dogrula import compare, node_paths
ROOT=Path(__file__).resolve().parent.parent
TEMP=Path.home()/'AppData/Local/Temp/opencode/wii/RFPP01'
LANGS=('EN','FR','GE','IT','SP')
TOK=re.compile(r'\[\[(\d+)\]\]')
def u16(b,o):return int.from_bytes(b[o:o+2],'big')
def u32(b,o):return int.from_bytes(b[o:o+4],'big')
def yaz(raw):
    assert raw[:4]==b'Yaz0'; n=u32(raw,4); p=16; out=bytearray()
    while len(out)<n:
        m=raw[p];p+=1
        for bit in range(7,-1,-1):
            if len(out)==n:break
            if m&(1<<bit):
                out.append(raw[p]);p+=1
            else:
                a,b=raw[p:p+2];p+=2
                dist=(a&15)*256+b+1;cnt=(a>>4)+2
                if cnt==2:cnt=raw[p]+18;p+=1
                assert 0<dist<=len(out) and len(out)+cnt<=n
                for _ in range(cnt):out.append(out[-dist])
    return bytes(out)

def text_archive(raw,strict=True):
    data=yaz(raw)
    assert data[:4]==b'U\xaa8-'
    root=u32(data,4); assert u32(data,root+8)==2
    end=u32(data,12); size=u32(data,root+20); start=u32(data,root+16)
    assert start==end and start%32==0 and start+size<=len(data)
    assert data[root+12]==0 and data[root+25:root+43].split(b'\0')[0]==b'health_message.bmg'
    if strict: assert root+u32(data,8)<=start
    meta=bytearray(data[:start]);meta[root+20:root+24]=b'\0'*4
    return bytes(meta),data[start:start+size]

def bmg(b,strict=True):
    assert b[:8]==b'MESGbmg1' and len(b)+32==u32(b,8) and b[32:36]==b'INF1'
    n=u16(b,40);assert n==6089 and u16(b,42)==12
    dat=32+u32(b,36);assert b[dat:dat+4]==b'DAT1'
    start=dat+8;end=dat+u32(b,dat+4)
    assert end<=len(b) and b[end:end+4]==b'MID1'
    if strict:assert end%32==0
    meta=bytearray(b[:dat]);meta[8:12]=bytes(4)
    msgs=[]
    for i in range(n):
        pos=48+i*12; off=u32(b,pos); meta[pos:pos+4]=bytes(4)
        assert off%2==0 and start+off<end
        a=start+off;p=a;parts=[];esc=[];literal=bytearray()
        while True:
            assert p+2<=end
            c=u16(b,p)
            if c==0:break
            if c==26:
                parts.append(literal.decode('utf-16-be'));literal.clear()
                size=b[p+2]; assert size>=4 and size%2==0 and p+size<=end
                parts.append(f'[[{len(esc)}]]');esc.append(b[p:p+size]);p+=size
            else:
                literal.extend(b[p:p+2]);p+=2
        parts.append(literal.decode('utf-16-be'))
        msgs.append((off,''.join(parts),esc,b[a:p+2]))
    return bytes(meta),b[end:],msgs

def encode(s,esc):
    ids=[int(x) for x in TOK.findall(s)];assert sorted(ids)==list(range(len(esc)))
    assert '\0' not in s and '\x1a' not in s
    buf=bytearray();p=0
    for m in TOK.finditer(s):
        buf.extend(s[p:m.start()].encode('utf-16-be'));buf.extend(esc[int(m.group(1))]);p=m.end()
    buf.extend(s[p:].encode('utf-16-be'));buf.extend(b'\0\0');return bytes(buf)

def fst(raw):
    n=u32(raw,8); names=12*n
    out=set();stack=[('',n)]
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        q=12*i;off=int.from_bytes(raw[q+1:q+4],'big')+names
        name=raw[off:raw.index(0,off)].decode('latin1');path=stack[-1][0]+'/'+name
        if raw[q]:stack.append((path,u32(raw,q+8)))
        else:out.add(path)
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source-en',type=Path,default=TEMP/'kaynak/DATA/files/EN')
    ap.add_argument('--locale-source',type=Path,default=TEMP/'redaksiyon-source/DATA')
    a=ap.parse_args()
    patch=ROOT/'yama/riivolution/RFPP01/files'
    with (ROOT/'ceviri/msbt/RFPP01.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    orig_meta,orig_b=text_archive((a.source_en/'Message/message.carc').read_bytes())
    bm,tail,orig=bmg(orig_b)
    assert len(rows)==len(orig)==6089
    expected=[]
    for i,(r,(off,en,esc,raw)) in enumerate(zip(rows,orig)):
        assert r['anahtar']==f'health_{i}' and r['EN']==en and r['TR'].count('\n')==en.count('\n')
        assert bool(r['TR'])==bool(en)
        expected.append(encode(r['TR'],esc))
    used=set(''.join(TOK.sub('',r['TR']) for r in rows))-set('\r\n\t')
    original_font=yaz((a.source_en/'Font/font.carc').read_bytes())
    paths=set()
    for l in LANGS:
        # Existing patch deliberately substitutes the entire EN grammar/template and fonts.
        # Original local message tables are inspected separately, never mixed with EN controls.
        native=a.source_en if l=='EN' else a.locale_source/'files'/l
        local_meta,local=text_archive((native/'Message/message.carc').read_bytes())
        local_info,local_tail,local_rows=bmg(local)
        assert len(local_rows)==len(orig) and local_meta==orig_meta and local_tail==tail
        escapes=sum(x[2]!=y[2] for x,y in zip(local_rows,orig))
        metadata=sum(local_info[48+12*i+4:48+12*i+12]!=bm[48+12*i+4:48+12*i+12] for i in range(len(orig)))
        blank=sum(bool(x[1])!=bool(y[1]) for x,y in zip(local_rows,orig))
        incompatible=sum(local_info[48+12*i+4:48+12*i+12]!=bm[48+12*i+4:48+12*i+12] or x[2]!=y[2] or (x[0]==0)!=(y[0]==0) for i,(x,y) in enumerate(zip(local_rows,orig)))
        assert (escapes, metadata, blank, incompatible)=={'EN':(0,0,0,0),'FR':(738,359,12,1080),'GE':(457,317,6,753),'IT':(439,405,10,822),'SP':(487,301,3,768)}[l]
        print(l,'özgün ortak U8/MID1 aynı; yerel farklar:',escapes,metadata,blank,incompatible)
        meta,d=text_archive((patch/l/'Message/message.carc').read_bytes())
        assert meta==orig_meta
        m,t,actual=bmg(d);assert m==bm and t==tail
        for i,(ex,old,new) in enumerate(zip(expected,orig,actual)):
            assert ex==new[3] and (old[0]==0)==(new[0]==0),(l,i)
        compare(original_font,yaz((patch/l/'Font/font.carc').read_bytes()),used,('fit_kakouG5_52_I4.brfnt','pac_nRodDb_200_IA4.brfnt'))
        paths.update({f'{l}/Message/message.carc',f'{l}/Font/font.carc'})
        print(l,'6089 mesaj,',sum(len(x[2]) for x in orig),'kontrol, 68 özgün sıfır ofset, MID1/INF1 korunuyor')
    tree=ET.parse(ROOT/'yama/riivolution/RFPP01.xml').getroot()
    entries=tree.findall('.//file')
    assert tree.find('id').attrib['game']=='RFPP'
    assert {x.attrib['disc'].removeprefix('/files/').lstrip('/') for x in entries}==paths
    assert all(x.attrib['external']=='RFPP01/files/'+x.attrib['disc'].removeprefix('/files/').lstrip('/') for x in entries)
    assert {x.relative_to(patch).as_posix() for x in patch.rglob('*') if x.is_file()}==paths
    original_fst=fst((a.locale_source/'sys/fst.bin').read_bytes())
    assert {'/'+x for x in paths}<=original_fst
    print('HATA 0 | 6089 CSV / 30445 fiziksel,',sum(bool(r['TR']) for r in rows),'dolu,',sum(x!=r[3] for x,r in zip(expected,orig)),'EN değişik | 10 FST',sum((patch/x).stat().st_size for x in paths),'B')
if __name__=='__main__':main()
