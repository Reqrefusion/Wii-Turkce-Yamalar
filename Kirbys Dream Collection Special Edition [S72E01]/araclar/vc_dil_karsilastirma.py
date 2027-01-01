#!/usr/bin/env python3
"""Native ST10 system locale archive for GB and N64 VC layers only."""
from pathlib import Path
import argparse,csv,hashlib,io,json,re,struct
import n64_vc,vc_st10
ROOT=Path(__file__).resolve().parents[1]
LANGS=('EN','EU','DE','ES','FR','IT','JP','KO','NL','ZH')
def sha(b):return hashlib.sha256(b).hexdigest()
def csvbytes(h,r):
 b=io.StringIO(newline='');w=csv.writer(b,lineterminator='\n');w.writerow(h);w.writerows(r);return b.getvalue().encode('utf8')
def block(raw,codec,game,locale,absolute,physical):
    assert raw[:4]==b'ST10';n=struct.unpack_from('>H',raw,8)[0];pos=32+16*n
    records={};tbl=bytearray();payload=bytearray()
    for i in range(n):
        key,off,dup,size,ds=struct.unpack_from('>IIIHH',raw,32+i*16)
        assert key not in records and off==dup==pos and size==ds and off%4==0
        end=off+size;value=raw[off:end];assert raw[end]==0
        p=(end+4)//4*4;assert raw[end+1:p]==b'\xbb'*(p-end-1)
        text=value.decode(codec);assert text.encode(codec)==value
        records[key]=(text,'EMPTY' if not value else 'TEXT',str(i))
        physical.append((game,locale,i,f'{key:08X}',absolute+off,off,size,codec,text,value.hex(),json.dumps(re.findall(r'%[-+0-9.#]*[A-Za-z%]|\r\n|[\n\r\t]',text),ensure_ascii=False),sha(value)))
        tbl+=struct.pack('>IIIHH',key,off,off,size,size);payload+=value+raw[end:p];pos=p
    assert raw[:32]+tbl+payload==raw[:pos]
    return records,pos
def export():
    d=(n64_vc.SOURCE/'files'/n64_vc.DISC).read_bytes();assert sha(d)==n64_vc.SHA
    phys=[];banks={};manifest=[]
    for m in re.finditer(b'ST10',d):
        a=m.start()
        if d[a+10:a+28]!=b'Japanese (Shift-JI':continue
        lang=d[a+28:a+30].decode('ascii').upper()
        assert lang in LANGS
        r,n=block(d[a:],'shift_jis','64_k64',lang,a,phys);assert len(r)==35
        banks['64_k64',lang]=r
        manifest.append(dict(game='64_k64',native_locale=lang,source_disc='/files/'+n64_vc.DISC,absolute_offset=a,length=n,sha256=sha(d[a:a+n]),header_hex=d[a:a+32].hex()))
    assert len(banks)==10
    for game in vc_st10.GAMES:
        for locale,file in [('EN',vc_st10.NAME),('JP','Errors_WTRL_Err_jp.bin')]:
            p=vc_st10.SOURCE/'files/vc'/game/file;raw=p.read_bytes();r,n=block(raw,'utf8',game,locale,0,phys)
            assert n==len(raw) and len(r)==6
            banks[game,locale]=r
            manifest.append(dict(game=game,native_locale=locale,source_disc=f'/files/vc/{game}/{file}',absolute_offset=0,length=n,sha256=sha(raw),header_hex=raw[:32].hex()))
    canon={}
    for r in csv.DictReader((ROOT/'ceviri/vc_errors/n64_st10.csv').open(encoding='utf8',newline='')):
        canon['64_k64',r['bank'].upper(),int(r['ID'],16)]=r
    for r in csv.DictReader((ROOT/'ceviri/vc_errors/st10.csv').open(encoding='utf-8-sig',newline='')):
        canon[r['game'],'EN',int(r['ID'],16)]=r
    rows=[]
    for game in ('64_k64',*vc_st10.GAMES):
        keys=list(banks[game,'EN'])
        for (g,l),r in banks.items():
            if g==game:assert list(r)==keys
        for k in keys:
            en=canon.get((game,'EN',k));eu=canon.get((game,'EU',k));row=[game,f'{k:08X}',en['TR'] if en else '',eu['TR'] if eu else '']
            if en:assert en['EN']==banks[game,'EN'][k][0]
            if eu:assert eu['EN']==banks[game,'EU'][k][0]
            for l in LANGS:row.extend(banks.get((game,l),{}).get(k,('','MISSING_LOCALE','')))
            rows.append(row)
    assert len(rows)==47 and len(phys)==374
    header=['GAME','ID','TR_EN','TR_EU']
    for l in LANGS:header.extend((l,l+'_STATE',l+'_ORDINAL'))
    print('DIL HATA 0: 47 ST10 native IDs, 374 physical source rows, 10 N64 locale IDs and 2 GB locales each. System layer only.')
    return {'dil_karsilastirma.csv':csvbytes(header,rows),'dil_karsilastirma_fiziksel.csv':csvbytes(['GAME','LOCALE','ORDINAL','ID','ABSOLUTE_OFFSET','BANK_OFFSET','BYTE_LENGTH','CODEC','TEXT','RAW_HEX','CONTROLS','SHA256'],phys),'dil_kaynaklari.json':(json.dumps(dict(scope='VC system error/notification text only; not a classic game ROM localization',n64_dol_sha=n64_vc.SHA,source_banks=manifest),indent=2)+'\n').encode('utf8')}
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
 for name,data in export().items():
  dest=ROOT/'ceviri/vc_errors'/name
  if a.check:
   if dest.suffix=='.csv':assert list(csv.reader(io.StringIO(dest.read_bytes().decode('utf-8-sig'),newline='')))==list(csv.reader(io.StringIO(data.decode('utf8'),newline='')))
   else:assert json.loads(dest.read_bytes())==json.loads(data)
  else:dest.write_bytes(data)
if __name__=='__main__':main()
