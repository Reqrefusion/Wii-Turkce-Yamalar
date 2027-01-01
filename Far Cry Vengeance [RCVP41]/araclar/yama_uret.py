"""Generate compact Far Cry Vengeance English-locale Riivolution patch.
Original FAT records are sorted by hash; redirected ranges append to archive,
leaving all original bytes (including audio, textures and other languages) intact.
"""
from __future__ import annotations
from pathlib import Path
import csv, re, struct, io, argparse, xml.etree.ElementTree as ET, os, hashlib, tempfile
ALIASES=dict(zip('ĞğİıŞş','GgIiSs'))
from farcry_home import BASE as HOME_SOURCE,build_home,PATHS as HOME_PATHS
ROOT=Path(__file__).resolve().parents[1]
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RCVP41/kaynak/files'
PREFIX=b'<stringtable language="english">'; SKIP=0x34cd9437
RX=re.compile(rb'<section\s+name="([^"]+)"|<string\s+[^>]*?\benum="([^"]*)"[^>]*?\bvalue="([^"]*)"',re.S)
CTRL=re.compile(r'\\[a-zA-Z]|\{[^}]*\}|%(?:0?\d*[diusf]|\d+)|[\r\n\t]|&[^;\s]+;|\*+')
DECL=b''
def read_source(source):
    fat=(source/'common.fat').read_bytes();dat=(source/'common.dat').read_bytes();assert fat[:4]==b'DAT2';count=struct.unpack_from('<I',fat,4)[0];assert len(fat)==8+12*count
    recs=list(struct.iter_unpack('<III',fat[8:]));assert count==574 and sorted(r[2] for r in recs)==[r[2] for r in recs] and len({r[2] for r in recs})==count
    so=sorted(recs);assert so[0][0]==0 and so[-1][0]+so[-1][1]==len(dat) and all(o+n==o2 for (o,n,h),(o2,n2,h2) in zip(so,so[1:])); resources={h:dat[o:o+n] for o,n,h in recs};return fat,dat,recs,resources

def inventory(recs,res):
    expected={}
    for o,n,h in sorted(recs):
        blob=res[h]
        if not blob.startswith(PREFIX) or h==SKIP:continue
        sec=''
        for m in RX.finditer(blob):
            if m[1]:sec=m[1].decode('ascii');continue
            val=m[3].decode('cp1252');key=m[2].decode('ascii')
            if val.strip():expected.setdefault(val,[]).append(f'{h:08x}/{sec}/{key}')
    assert len(expected)==2085
    return expected

def translations(root,recs,res):
    expected=inventory(recs,res);ids={en:(i,' | '.join(v)) for i,(en,v) in enumerate(expected.items())}; result={}
    for p in sorted((root/'ceviri').glob('*.csv')):
        if p.name in ('home.csv','home_grafik.csv','safety.csv'):continue
        with p.open(encoding='utf-8-sig',newline='') as f:
            for row in csv.DictReader(f):
                en,tr=row['EN'],row['TR'];assert en in ids and (int(row['id']),row['context'])==ids[en] and en not in result,(p,row['id'],'source/id/context')
                assert tr.strip(),(p,row['id'],'missing TR');assert CTRL.findall(en)==CTRL.findall(tr),(p,row['id'],'controls',CTRL.findall(en),CTRL.findall(tr))
                assert not any(ord(c) in range(0xe000,0xe006) for c in tr);result[en]=tr
    assert result.keys()==expected.keys(),(len(result),len(expected));return result

def xml_value(tr):
    text=tr.translate(str.maketrans(ALIASES));return text.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;').encode('cp1252')

def patch_text(resources,tr):
    changes={}
    for h,blob in resources.items():
        if not blob.startswith(PREFIX) or h==SKIP:continue
        chunks=[];last=0
        for m in RX.finditer(blob):
            if m[1]:continue
            start,end=m.span(3);val=m[3].decode('cp1252');chunks.extend((blob[last:start],xml_value(tr[val]) if val.strip() else m[3]));last=end
        chunks.append(blob[last:]);new=DECL+b''.join(chunks);ET.fromstring(new.decode('cp1252'))
        changes[h]=new
    assert len(changes)==23
    return changes

def build(source,root,home_source=HOME_SOURCE):
    fat,dat,recs,res=read_source(source);tr=translations(root,recs,res);changed=patch_text(res,tr)
    # Wii sürümünde atlası büyütmek menü yazılarını bozuyor.
    from safety import build_safety
    safe=build_safety(root,res);assert not set(safe)&set(changed);changed.update(safe)
    # Native record order and hashes preserved. Append alignment only at external
    # patch's start, preserving tail of final source sector in the patch payload.
    offset=len(dat)//32*32;payload=bytearray(dat[offset:]);newrecs=[]
    for o,n,h in recs:
        if h in changed:
            v=changed[h];o=offset+len(payload);n=len(v);payload+=v
        newrecs.append((o,n,h))
    newfat=fat[:8]+b''.join(struct.pack('<III',*r) for r in newrecs);assert len(newfat)==len(fat)
    newdat=dat[:offset]+payload
    for o,n,h in newrecs:assert newdat[o:o+n]==changed.get(h,res[h])
    home=build_home(home_source)
    home_nodes="\n".join(f'    <file disc="/{path}" external="RCVP41/files/{path}" resize="true"/>' for path in sorted(HOME_PATHS))
    doc=f"""<?xml version="1.0" encoding="UTF-8"?>
<wiidisc version="1" root="/riivolution">
  <id game="RCVP" developer="41"/>
  <options><section name="Far Cry Vengeance"><option name="Turkce Yama" id="tr" default="1"><choice name="Etkin"><patch id="tr"/></choice></option></section></options>
  <patch id="tr">
    <file disc="/common.fat" external="RCVP41/common.fat" resize="false"/>
    <file disc="/common.dat" external="RCVP41/common.dat.tail" offset="{offset}" length="{len(payload)}" resize="true"/>
{home_nodes}
  </patch>
</wiidisc>
""".encode('utf-8')
    return {'RCVP41/common.fat':newfat,'RCVP41/common.dat.tail':bytes(payload),'RCVP41.xml':doc,**home},len(changed),len(tr)

def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True); fd,tmp=tempfile.mkstemp(prefix=p.name+'.',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SRC);ap.add_argument('--out',type=Path,default=ROOT/'yama/riivolution');ap.add_argument('--home-source',type=Path,default=HOME_SOURCE);ap.add_argument('--check',action='store_true');args=ap.parse_args()
    files,changed,rows=build(args.source,ROOT,args.home_source)
    for name,data in files.items():
        path=args.out/name
        if args.check:
            actual=path.read_bytes()
            if name.endswith('.xml') and b'\r\n' in actual:data=data.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
            assert actual==data,name
        else:atomic(path,data)
        print(name,len(data),hashlib.sha256(data).hexdigest())
    if args.check:print('URETIM HATA 0',len(files)-1,'payloads and XML byte exact')
    print(f'HATA 0: {rows} unique translations, {changed} native resources replaced')
if __name__=='__main__':main()
