"""Build compact native RS9P8P English language replacement patches."""
import csv,re,os,struct as s,xml.etree.ElementTree as ET
from pathlib import Path
from riders_codec import BASE,SECTOR,walk,read,ooch,ooch_pack
from font_native import Font,TR,align
import strap_native as STRAP
import home_native as HOME
import ui_native as UI
ROOT=Path(__file__).resolve().parent.parent
SOURCE=Path(r'C:\Users\furka\AppData\Local\Temp\opencode\wii\RS9P8P\source\files\Image1.cvm')
EXTRA={'/FNTE0.P;1','/FNTE2.P;1','/FNTE3.P;1','/FNTE4.P;1','/FNTEMN.P;1','/FNTEUK2.P;1'}
NEW={'/FNTENM.P;1','/FNTPECE.P;1','/FNTPECEUK.P;1','/FNT_ME.P;1'}
def baseline(n):return re.fullmatch(r'/E\d+LE\.;1',n) is not None or n in EXTRA
def wanted(n): return baseline(n) or n in NEW
def source_groups():
 with SOURCE.open('rb') as f:
  groups={}
  for r in walk(f):
   if wanted(r[0]):groups[r[0]]=Font(read(f,r))
  return groups
def translation(groups):
    out={};source={}
    for n,fon in groups.items():
        if n in EXTRA or n in NEW:continue
        for i,(en,c) in enumerate(fon.lines):source.setdefault(en,(n,str(i)))
    for n,fon in groups.items():
        if n not in EXTRA:continue
        for i,(en,c) in enumerate(fon.lines):
            if en:source.setdefault(en,(n,str(i)))
    for glob in ('metin.csv','ek.csv'):
        index=0
        for path in sorted((ROOT/'ceviri').glob(glob)):
            for row in csv.DictReader(path.open(encoding='utf-8-sig',newline='')):
                en,tr=row['EN'],row['TR'];assert en in source and en not in out and (tr or not en)
                assert (row['FILE'],row['INDEX'])==source[en] and int(row['ID'])==index
                assert re.findall(r'\n|\[[A-F0-9]{8}\]',en)==re.findall(r'\n|\[[A-F0-9]{8}\]',tr),(path.name,row['ID'])
                assert '\0' not in tr
                out[en]=tr;index+=1
    assert set(out)==set(source)
    pending={}
    for n,fon in groups.items():
        if n not in NEW:continue
        for i,(en,c) in enumerate(fon.lines):
            if en not in source:pending.setdefault(en,(n,str(i)))
    rr=list(csv.DictReader((ROOT/'ceviri/mission_yeni.csv').open(encoding='utf-8',newline='')))
    assert len(rr)==len(pending)==825
    for i,row in enumerate(rr):
        en,tr=row['EN'],row['TR'];assert int(row['ID'])==i and en in pending and (row['FILE'],row['INDEX'])==pending[en] and en not in out and tr
        assert re.findall(r'\n|\[[A-F0-9]{8}\]',en)==re.findall(r'\n|\[[A-F0-9]{8}\]',tr)
        out[en]=tr
    assert set(out)==set(source)|set(pending)
    return out
def main():
    groups=source_groups();tr=translation(groups)
    library={}
    for n,font in groups.items():
        if n in NEW:continue
        for c,(x,w,z,gid) in font.records.items():
            library.setdefault((font.pw,font.ph,c),((x,w,z),font.cell(gid)))
    root=ROOT/'yama'/'riivolution';dest=root/'RS9P8P'/'files';dest.mkdir(parents=True,exist_ok=True)
    patches=[];append=bytearray();inplace=relocated=rendered=copied=physical=changed=0
    with SOURCE.open('rb') as f:
        rows=walk(f);size=f.seek(0,2);assert size%SECTOR==0
        data_start=min(r[1] for r in rows);f.seek(0);meta=bytearray(f.read(data_start))
        ordered=sorted(rows,key=lambda r:r[1]);limits={r[0]:ordered[i+1][1] if i+1<len(ordered) else size for i,r in enumerate(ordered)}
        for i,r in sorted(enumerate(rows),key=lambda x:x[1][0] in NEW):
            name,offset,n,entry=r
            if name==STRAP.NAME:
                f.seek(offset);raw=f.read(n);assert len(raw)==n and not raw.startswith(b'OOCH')
                modified,blocks=STRAP.build(raw,STRAP.rows(ROOT))
                parts=STRAP.sectors(raw,modified)
                for k,(rel,blob) in enumerate(parts):patches.append((offset+rel,f'strap_{k:03}.bin',blob,False))
                print('STRAP',blocks,'native blocks',len(parts),'ranges',sum(len(blob) for _,blob in parts),flush=True)
                continue
            if not wanted(name):continue
            font=groups[name];physical+=len(font.lines);changed+=sum(tr.get(en,en)!=en for en,c in font.lines)
            new,gr,gc=font.build(tr,library);rendered+=gr;copied+=gc
            f.seek(offset);orig=f.read(n);packed=ooch_pack(new,orig)
            if len(packed)<=limits[name]-offset:
                partname=f'cvm_{i:04}.bin';patches.append((offset,partname,packed,False));inplace+=1
            else:
                offset=size+len(append);append+=packed;append+=bytes(align(len(append),SECTOR)-len(append));relocated+=1
            sector=(offset-BASE)//SECTOR;assert offset==BASE+sector*SECTOR
            s.pack_into('<I',meta,entry+2,sector);s.pack_into('>I',meta,entry+6,sector)
            s.pack_into('<I',meta,entry+10,len(packed));s.pack_into('>I',meta,entry+14,len(packed))
            print(name,n,'->',len(packed),flush=True)
        # HOME text prefix ends before audio U8; never include any audio in an overlay.
        home={r[0]:r for r in rows if r[0] in (HOME.DATA,HOME.ARC)}
        data=home[HOME.DATA];f.seek(data[1]);prefix=f.read(2720);newmsg=HOME.build_messages(prefix)
        patches.append((data[1],'home_messages.bin',newmsg,False))
        arc=home[HOME.ARC];f.seek(arc[1]);old=f.read(arc[2]);raw=ooch(old);new=HOME.build_archive(raw)
        packed=ooch_pack(new,old);offset=size+len(append);assert (offset-BASE)%SECTOR==0
        append+=packed;append+=bytes(align(len(append),SECTOR)-len(append))
        sector=(offset-BASE)//SECTOR;entry=arc[3]
        s.pack_into('<I',meta,entry+2,sector);s.pack_into('>I',meta,entry+6,sector)
        s.pack_into('<I',meta,entry+10,len(packed));s.pack_into('>I',meta,entry+14,len(packed))
        print('HOME',len(newmsg),len(packed),flush=True)
        for name in sorted({r['PACK'] for r in UI.rows(ROOT)},key=lambda name:({'/SAVE2DE.P;1':0,'/SHOPE.P;1':1,'/MISSION_E.P;1':2,'/NRNK_E.P;1':3,'/WINLOSE_E.P;1':4,'/SURVIVALMESSAGE_E.P;1':5,'/TATKT_E.P;1':6,'/KBD_E.P;1':8,'/MMSEA.P;1':9,'/MMSEA_GS.P;1':10}.get(name,7),name)):
            r=next(r for r in rows if r[0]==name);f.seek(r[1]);old=f.read(r[2]);raw=ooch(old)
            modified,count=UI.build(raw,[x for x in UI.rows(ROOT) if x['PACK']==name])
            packed=ooch_pack(modified,old);offset=size+len(append);append+=packed;append+=bytes(align(len(append),SECTOR)-len(append))
            sector=(offset-BASE)//SECTOR;entry=r[3]
            s.pack_into('<I',meta,entry+2,sector);s.pack_into('>I',meta,entry+6,sector)
            s.pack_into('<I',meta,entry+10,len(packed));s.pack_into('>I',meta,entry+14,len(packed))
            print('UI',name,count,'pixels/indices',len(packed),flush=True)
        if append:
            newsize=size+len(append);sectors=(newsize-BASE)//SECTOR
            assert s.unpack_from('>I',meta,0x20)[0]==size and s.unpack_from('>I',meta,0x808)[0]==size-0x80c and s.unpack_from('>I',meta,0x834)[0]==size-BASE
            s.pack_into('>I',meta,0x20,newsize);s.pack_into('>I',meta,0x808,newsize-0x80c);s.pack_into('>I',meta,0x834,newsize-BASE)
            minutes,rem=divmod(sectors+150,75*60);sec,frame=divmod(rem,75)
            assert minutes<100
            bcd=lambda a:(a//10)*16+a%10
            meta[0x101c:0x1020]=bytes([0,bcd(minutes),bcd(sec),bcd(frame)])
            s.pack_into('<I',meta,BASE+16*SECTOR+80,sectors);s.pack_into('>I',meta,BASE+16*SECTOR+84,sectors)
            patches.append((size,'cvm_append.bin',bytes(append),True))
        patches.insert(0,(0,'cvm_index.bin',bytes(meta),False))
    intervals=sorted((a,a+len(b)) for a,n,b,r in patches);assert all(a[1]<=b[0] for a,b in zip(intervals,intervals[1:]))
    tree=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(tree,'id',game='RS9P',developer='8P')
    section=ET.SubElement(ET.SubElement(tree,'options'),'section',name='Sonic Riders Zero Gravity')
    opt=ET.SubElement(section,'option',id='tr',name='Türkçe metin',default='1');ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
    patch=ET.SubElement(tree,'patch',id='tr_patch')
    for a,n,b,res in patches:
        p=dest/n;tmp=p.with_suffix('.tmp');tmp.write_bytes(b);os.replace(tmp,p)
        ET.SubElement(patch,'file',disc='/Image1.cvm',external='RS9P8P/files/'+n,offset=hex(a),length=hex(len(b)),resize='true' if res else 'false')
    ET.indent(tree);target=root/'RS9P8P.xml';tmp=target.with_suffix('.tmp')
    xml_data=ET.tostring(tree,encoding='utf-8',xml_declaration=True)
    if target.is_file() and b'\r\n' in target.read_bytes():xml_data=xml_data.replace(b'\n',b'\r\n')
    tmp.write_bytes(xml_data);ET.parse(tmp);os.replace(tmp,target)
    print('DISTINCT',len(tr),'PHYSICAL',physical,'CHANGED',changed,'PACKS',len(groups),'INPLACE',inplace,'RELOCATED',relocated,'RENDERED',rendered,'COPIED',copied,'PATCHES',len(patches),'BYTES',sum(len(b) for a,n,b,r in patches))
if __name__=='__main__':main()
