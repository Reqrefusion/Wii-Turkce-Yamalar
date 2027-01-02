"""Compact patches for the encrypted native CPK index and relocated English XTBs."""
import csv,sys,re,os,hashlib,xml.etree.ElementTree as ET,struct as s
from pathlib import Path
from london_codec import cpk,read,xtb,layla,layla_pack
from metin_parcala import GAME,SOURCE,load,tokens
sys.path.insert(0,str(GAME.parent/'araclar'))
import brfnt_tr as BT
import home
import surfride_ci8 as surf
import kayis
ID='SIIP8P';DISC='/William.cpk';FONT='font.brfnt'
def align(n,a=32):return (n+a-1)//a*a
def translation():
    src=load();rows=[]
    for p in [GAME/'ceviri/metin.csv']:
        with p.open(encoding='utf-8-sig',newline='') as f:rows+=list(csv.DictReader(f))
    assert len(src)==len(rows)
    tr={}
    for i,(a,b) in enumerate(zip(src,rows)):
        assert int(b['id'])==i
        assert all(str(v)==b[k] for k,v in a.items() if k!='TR'),(i,'source mismatch')
        en=b['EN'];val=b['TR'];assert val or not en,(i,'empty')
        assert tokens(en)==tokens(val),(i,en,val)
        assert '\0' not in val and (a['scope']!='original' or val==en)
        tr[en]=val
    return tr
def patch_xtb(d,tr):
    result=bytearray();last=0;changed=0
    for g,i,k,style,en,at,end in xtb(d):
        result+=d[last:at];v=tr[en];b=v.encode('utf-16le')
        result+=s.pack('<II',len(b),len(b)//2)+b;last=end;changed+=v!=en
    result+=d[last:]
    assert [(x[:4],x[4]) for x in xtb(result)]==[(x[:4],tr[x[4]]) for x in xtb(d)]
    return bytes(result),changed
def xor_utf(buf,start):
    size=s.unpack_from('<Q',buf,start+8)[0];key=0x655f
    for i in range(start+16,start+16+size):
        buf[i]^=key&255;key=(key*0x4115)&0xffffffff
def setfield(buf,row,key,val):
    off,t=row['_offsets'][key];s.pack_into('>Q' if t==6 else '>I',buf,off,val)
def main(tr=None,outroot=None,check=False):
    tr=translation() if tr is None else tr;graphics=surf.table();graphics_seen=set();labels=0;outroot=GAME/'yama'/'riivolution' if outroot is None else outroot;dest=outroot/ID/'files';
    if not check:dest.mkdir(parents=True,exist_ok=True)
    with SOURCE.open('rb') as f:
        h,rows=cpk(f);f.seek(0,2);size=f.tell();f.seek(0)
        meta=bytearray(f.read(h['ContentOffset']))
        # Both original CPK and TOC metadata @UTF tables are XOR-obfuscated.
        for off in (0,h['TocOffset']):xor_utf(meta,off);assert meta[off+16:off+20]==b'@UTF'
        append_start=align(size,2048);append=bytearray();deltaP=deltaE=0;changed=physical=targets=0
        for r in rows:
            n=r['FileName'];isfont=r['DirName']=='Font' and n==FONT
            ishome=r['DirName']=='hbm' and n in ('home.csv','homeBtn_ENG.arc')
            k=r['DirName']+'/'+n;isgraphics=k in graphics;isstrap=k in kayis.ARSIVLER
            if not (isfont or ishome or isgraphics or isstrap or (r['DirName']=='Text/English' and n.endswith('.xtb'))):continue
            original=read(f,r);targets+=1
            if isfont:
                font=BT.Font(original);new,rep=BT.font_isle(original,{chr(k) for k in font.cmap})
                if os.environ.get("SIIP8P_FONT_MODE")!="generated":
                    from font_home_work import apply
                    new=apply(original,new,"game")
                nf=BT.Font(new)
                assert all(nf.cmap[k]==v for k,v in font.cmap.items()) and all(ord(c) in nf.cmap for c in 'ÇĞİÖŞÜçğıöşü')
                print('FONT',rep)
            elif isstrap:
                new=kayis.uygula(k,original)
            elif isgraphics:
                new,count=surf.archive(original,graphics[k]);graphics_seen.add(k);labels+=count
            elif ishome:
                new=home.csv_patch(n,original) if n=='home.csv' else home.archive(original)
            else:
                new,c=patch_xtb(original,tr);changed+=c;physical+=len(xtb(original))
            if new==original:continue
            # Native CPK supports raw payload where FileSize equals ExtractSize. This
            # avoids compression regressions and preserves every original disk byte.
            append+=bytes(align(len(append))-len(append));off=append_start+len(append)
            append+=new;deltaP+=len(new)-r['FileSize'];deltaE+=len(new)-r['ExtractSize']
            setfield(meta,r,'FileSize',len(new));setfield(meta,r,'ExtractSize',len(new));setfield(meta,r,'FileOffset',off-min(h['TocOffset'],h['ContentOffset']))
        assert graphics_seen==set(graphics)
        append+=bytes(align(len(append),2048)-len(append))
        setfield(meta,h,'ContentSize',append_start+len(append)-h['ContentOffset'])
        setfield(meta,h,'EnabledPackedSize',h['EnabledPackedSize']+deltaP);setfield(meta,h,'EnabledDataSize',h['EnabledDataSize']+deltaE)
        for off in (0,h['TocOffset']):xor_utf(meta,off)
        part=[(0,'cpk_index.bin',bytes(meta),False),(append_start,'cpk_append.bin',bytes(append),True)]
        assert append_start>=size and len(meta)<append_start
    for offset,name,b,resize in part:
        p=dest/name
        if check:assert p.read_bytes()==b,name
        else:
            tmp=p.with_suffix('.tmp');tmp.write_bytes(b);os.replace(tmp,p)
    tree=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(tree,'id',game='SIIP',developer='8P')
    section=ET.SubElement(ET.SubElement(tree,'options'),'section',name='Mario & Sonic London 2012')
    opt=ET.SubElement(section,'option',name='Türkçe oyun metinleri',id='tr',default='1');ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
    patch=ET.SubElement(tree,'patch',id='tr_patch')
    for offset,name,b,resize in part:ET.SubElement(patch,'file',disc=DISC,external=f'{ID}/files/{name}',offset=hex(offset),length=hex(len(b)),resize='true' if resize else 'false')
    import io
    ET.indent(tree);p=outroot/(ID+'.xml');buffer=io.BytesIO();ET.ElementTree(tree).write(buffer,encoding='utf-8',xml_declaration=True);data=buffer.getvalue()
    if p.exists() and b'\r\n' in p.read_bytes():data=data.replace(b'\n',b'\r\n')
    if check:assert p.read_bytes()==data
    else:
        tmp=p.with_suffix('.tmp');tmp.write_bytes(data);ET.parse(tmp);os.replace(tmp,p)
    print('DISTINCT',len(tr),'PHYSICAL',physical,'CHANGED',changed,'GRAPHIC_LABELS',labels,'GRAPHIC_ARCHIVES',len(graphics_seen),'TARGETS',targets,'PATCHES',len(part),'BYTES',sum(len(b) for _,_,b,_ in part))
# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "SIIP8P")

if __name__=='__main__':main(check='--check' in sys.argv)
