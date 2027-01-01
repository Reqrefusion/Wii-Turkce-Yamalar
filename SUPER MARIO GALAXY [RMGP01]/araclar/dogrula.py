#!/usr/bin/env python3
"""Native archive, BMG, glyph and XML regression checks independent of the producer."""
import csv
import re
import struct
import argparse
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import Counter
import font_dogrula as font

ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RMGP01/kaynak/DATA/files'
PATCH=ROOT/'yama/riivolution/RMGP01/files'
LOCALES=('Dutch','English','French','German','Italian','Spanish')
TOKEN=re.compile(r'\[\[(\d+)\]\]')
def u16(b,o):return int.from_bytes(b[o:o+2],'big')
def u32(b,o):return int.from_bytes(b[o:o+4],'big')

def decompress(b):
    assert b[:4]==b'Yaz0'
    n=u32(b,4); p=16; output=bytearray()
    while len(output)<n:
        mask=b[p]; p+=1
        for bit in range(7,-1,-1):
            if len(output)==n:break
            if mask&(1<<bit):
                output.append(b[p]); p+=1
            else:
                a,b2=b[p:p+2];p+=2
                distance=((a&15)*256+b2)+1
                count=(a>>4)+2
                if count==2:
                    count=b[p]+18;p+=1
                assert distance<=len(output) and len(output)+count<=n
                for _ in range(count):output.append(output[-distance])
    assert len(output)==n
    return bytes(output)

def archive(raw):
    b=decompress(raw)
    assert b[:4]==b'RARC' and u32(b,4)==len(b)
    data=32+u32(b,12)
    assert data+u32(b,16)==len(b)
    entries=32+u32(b,44); strings=32+u32(b,52)
    meta=bytearray(b[:data])
    for i in (4,16,20):meta[i:i+4]=bytes(4)
    files={}
    for j in range(u32(b,40)):
        pos=entries+j*20
        if u16(b,pos)==65535:continue
        np=strings+u16(b,pos+6)
        name=b[np:b.index(b'\0',np)].decode('ascii')
        off=u32(b,pos+8); size=u32(b,pos+12)
        assert name not in files and off%32==0 and data+off+size<=len(b)
        files[name]=b[data+off:data+off+size]
        meta[pos+8:pos+16]=bytes(8)
    return files,bytes(meta)

def bmg(b):
    assert b[:8]==b'MESGbmg1' and b[32:36]==b'INF1'
    info=u32(b,36); dat=32+info
    n=u16(b,40); assert n==2464 and u16(b,42)==12
    assert dat%32==0 and b[dat:dat+4]==b'DAT1'
    end=dat+u32(b,dat+4); assert end==u32(b,8) and end%32==0 and end<=len(b)
    start=dat+8
    meta=bytearray(b[:dat]);meta[8:12]=bytes(4)
    messages=[]
    for i in range(n):
        p=64+12*i+8
        off=u32(b,p);meta[p:p+4]=bytes(4)
        if off==0:
            messages.append((False,'',(),b''));continue
        assert off%2==0 and start+off<end
        a=start+off;c=a; literal=bytearray();parts=[];esc=[]
        while True:
            assert c+2<=end
            word=u16(b,c)
            if word==0:break
            if word==26:
                parts.append(literal.decode('utf-16-be'));literal.clear()
                size=b[c+2]
                assert size>=4 and size%2==0 and c+size<=end
                parts.append(f'[[{len(esc)}]]')
                esc.append(b[c:c+size]);c+=size
            else:
                literal.extend(b[c:c+2]);c+=2
        parts.append(literal.decode('utf-16-be'))
        messages.append((True,''.join(parts),tuple(esc),b[a:c]))
    return bytes(meta),b[end:],messages

def encode(text,esc):
    ids=[int(m.group(1)) for m in TOKEN.finditer(text)]
    assert sorted(ids)==list(range(len(esc))) and not any(c in text for c in '\0\x1a')
    result=bytearray();p=0
    for m,k in zip(TOKEN.finditer(text),ids):
        result.extend(text[p:m.start()].encode('utf-16-be'));result.extend(esc[k]);p=m.end()
    result.extend(text[p:].encode('utf-16-be'))
    return bytes(result)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=SOURCE)
    ap.add_argument('--patch',type=Path,default=PATCH)
    args=ap.parse_args()
    with (ROOT/'ceviri/message_tr.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    src=args.source;pat=args.patch
    eng,_=archive((src/'EuEnglish/MessageData/Message.arc').read_bytes())
    em,ef,er=bmg(eng['message.bmg'])
    assert len(rows)==len(er)
    expected=[]
    for i,(row,(exists,en,esc,raw)) in enumerate(zip(rows,er)):
        assert row['ID']==str(i) and row['EN']==en
        assert not row['TR'] if not exists else True
        expected.append(encode(row['TR'],esc))
    changed=sum(e!=r[3] for e,r in zip(expected,er))
    used=set(''.join(TOKEN.sub('',r['TR']) for r in rows))-set('\r\n')
    for locale in LOCALES:
        relative=f'Eu{locale}/MessageData/Message.arc'
        orig,om=archive((src/relative).read_bytes())
        patched,pm=archive((pat/relative).read_bytes())
        assert om==pm and orig.keys()==patched.keys()
        assert {k:v for k,v in orig.items() if k!='message.bmg'}=={k:v for k,v in patched.items() if k!='message.bmg'}
        sm,sf,sr=bmg(orig['message.bmg']);tm,tf,tr=bmg(patched['message.bmg'])
        # Existing design uses English control grammar for every locale. All native
        # flow and metadata are still independently compared to each locale.
        assert sm==tm==em and sf==tf==ef
        for i,(exp,actual,reference) in enumerate(zip(expected,tr,er)):
            assert actual[0]==reference[0] and actual[3]==exp,(locale,i)
        print(locale, len(tr),'mesaj',changed,'değişen İngilizce kaynak kaydı')
    original_font=(src/'LayoutData/Font.arc').read_bytes()
    patched_font=(pat/'LayoutData/Font.arc').read_bytes()
    _,old_meta=archive(original_font);_,new_meta=archive(patched_font)
    assert old_meta==new_meta
    font.verify(original_font,patched_font,used)
    expected_paths={f'Eu{x}/MessageData/Message.arc' for x in LOCALES}|{'LayoutData/Font.arc'}
    xml=ET.parse(ROOT/'yama/riivolution/RMGP01.xml').getroot()
    assert xml.find('id').attrib['game']=='RMGP'
    assert {x.attrib['disc'] for x in xml.findall('.//file')}=={'/'+x for x in expected_paths}
    assert all(x.attrib['external']=='RMGP01/files'+x.attrib['disc'] for x in xml.findall('.//file'))
    assert {x.relative_to(pat).as_posix() for x in pat.rglob('*') if x.is_file()}==expected_paths
    assert all((src/x).is_file() for x in expected_paths)
    print(f'HATA 0 | {len(rows)} CSV, {len(LOCALES)*len(rows)} fiziksel kayıt ({changed*len(LOCALES)} EN kaynağa göre değişmiş) | 7 dosya, '+str(sum((pat/x).stat().st_size for x in expected_paths))+' B')
if __name__=='__main__':main()
