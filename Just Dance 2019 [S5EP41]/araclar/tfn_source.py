"""Original unchanged TFN font tables, exact native record bytes and archive provenance."""
from __future__ import annotations
import csv,hashlib,struct,zlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ID=ROOT.name[-7:-1];DEST=ROOT/'varliklar'/'tfn_source'
DAT=Path.home()/'AppData/Local/Temp/opencode/wii'/ID/'kaynak/DATA/files'
ARCHIVE='BundleLogic_WII.ipk' if ID=='SE3P41' else 'bundlelogic_wii.ipk'
FONTS={'ui_font_regular.tfn.ckd':(244,322),'ui_font_fat.tfn.ckd':(227,378)} if ID=='SE3P41' else {'ui_font_regular.tfn.ckd':(236,322),'fat.tfn.ckd':(264,443)}
def sha(x):return hashlib.sha256(x).hexdigest()
def ipk(b):
    magic,ver,plat,base,n=struct.unpack_from('>5I',b);assert magic==0x50EC12BA;p=48
    result={}
    for _ in range(n):
        flag,size,zsize,ts,off=struct.unpack_from('>IIIQQ',b,p);p+=28
        if flag==2:p+=8
        n=struct.unpack_from('>I',b,p)[0];p+=4;name=b[p:p+n].decode('utf-8');p+=n
        n=struct.unpack_from('>I',b,p)[0];p+=4;path=b[p:p+n].decode('utf-8');p+=n;crc,u2=struct.unpack_from('>II',b,p);p+=8
        if name in FONTS:
            raw=b[base+off:base+off+(zsize or size)];t=zlib.decompress(raw) if zsize else raw
            assert len(t)==size and name not in result
            result[name]=(t,{'path':path+name,'member_offset':base+off,'source_member_sha256':sha(t),'physical_member_sha256':sha(raw),'source_member_size':size,'physical_size':len(raw),'source_crc_field':crc})
    assert p==base and set(result)==set(FONTS)
    return result
def build():
    b=(DAT/ARCHIVE).read_bytes();m=ipk(b);data=[];p={'game':ID,'source_archive':ARCHIVE,'source_archive_sha256':sha(b),'note':'Unmodified native TFN records; no synthetic mask or generated font. Original IPK retained outside repository.','fonts':{}}
    for name,(st,count) in FONTS.items():
        raw,meta=m[name]
        assert raw[st:st+8]==bytes.fromhex('00000f0000002800') and st+44*count<=len(raw)<st+44*(count+1)
        codes=set()
        for i in range(count):
            off=st+44*i;r=raw[off:off+44];cp=struct.unpack_from('>I',r,8)[0]//256
            assert cp<=0x10ffff;codes.add(cp);data.append([name,i,off,f'U+{cp:04X}',r.hex()])
        assert set(map(ord,'ğĞıİşŞçÇöÖüÜ'))<=codes
        p['fonts'][name]={**meta,'table_offset':st,'record_bytes':44,'record_count':count,'header_hex':raw[:st].hex(),'tail_hex':raw[st+44*count:].hex(),'turkish_codepoints':[f'U+{ord(c):04X}' for c in 'ğĞıİşŞçÇöÖüÜ']}
    if ID=='S5EP41':
        patch=ROOT/'yama/riivolution'/ID/'files'/ARCHIVE
        other=ipk(patch.read_bytes());assert all(other[k][0]==v[0] for k,v in m.items())
        p['unchanged_in_patch']=True
    else:p['unchanged_in_patch']='separate unpatched source archive'
    return p,data
def main():
    p,d=build();header=['font','ordinal','native_offset','codepoint','raw_record_hex']
    if '--export' in sys.argv:
        DEST.mkdir(parents=True,exist_ok=True)
        (DEST/'manifest.json').write_text(json.dumps(p,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        with (DEST/'records.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(header);w.writerows(d)
    assert json.loads((DEST/'manifest.json').read_text(encoding='utf-8'))==p
    with (DEST/'records.csv').open(encoding='utf-8',newline='') as f:r=list(csv.reader(f))
    assert r==[header]+[[str(v) for v in line] for line in d]
    m=ipk((DAT/ARCHIVE).read_bytes())
    for n,f in p['fonts'].items():
        rebuilt=bytes.fromhex(f['header_hex'])+b''.join(bytes.fromhex(r[4]) for r in d if r[0]==n)+bytes.fromhex(f['tail_hex'])
        assert rebuilt==m[n][0] and sha(rebuilt)==f['source_member_sha256']
    print(ID,'TFN SOURCE HATA0',len(p['fonts']),'fonts',len(d),'native records; original Turkish glyph code coverage')
if __name__=='__main__':main()
