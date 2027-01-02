"""Build compact RIIVOLUTION patches of the local original CPK; original audio untouched."""
import csv,re,sys,struct as s,hashlib,xml.etree.ElementTree as ET,os
from pathlib import Path
from colours_codec import *
from metin_parcala import ROOT,SOURCE,scan
sys.path.insert(0,str(ROOT.parent/'araclar'))
import brfnt_tr as BT
import font_arama_dogrula
import sonic_ui as UI
import kayis
def align(n,a=32):return (n+a-1)//a*a
def translation():
    tabs=sorted((ROOT/'ceviri').glob('metin.csv'));rows=[]
    for p in tabs:
        with p.open(encoding='utf-8-sig',newline='') as f:rows+=list(csv.DictReader(f))
    source=scan();unique={}
    for a,b,g,i,k,style,en in source:
        if en and en not in unique:unique[en]=(a,b,g,str(i),k,style)
    assert len(rows)==len(unique)
    tr={}
    for idx,(r,(en,meta)) in enumerate(zip(rows,unique.items())):
        assert (r['ARCHIVE'],r['MEMBER'],r['GROUP'],r['INDEX'],r['KEY'],r['STYLE'])==meta and r['EN']==en and int(r['ID'])==idx
        val=r['TR'];assert val
        assert re.findall(r'[\r\n]',val)==re.findall(r'[\r\n]',en),(idx,en,val)
        assert re.findall(r'@@c#[0-9A-Fa-f]+\||@@',val)==re.findall(r'@@c#[0-9A-Fa-f]+\||@@',en),(idx,en,val)
        assert '\0' not in val
        tr[en]=val
    return tr
def xtb_patch(d,tr,variant=None):
    result=bytearray();last=0;count=0
    for g,i,k,style,en,at,end in xtb(d):
        result+=d[last:at];v=variant[g,i,k] if variant is not None else tr.get(en,en);b=v.encode('utf-16le')
        result+=s.pack('<II',len(b),len(b)//2)+b;last=end;count+=v!=en
    result+=d[last:]
    q=xtb(result);assert [r[:4] for r in q]==[r[:4] for r in xtb(d)]
    return bytes(result),count
def rebuild_u8(d,tr,variant_rows=None):
    members=sorted(u8(d),key=lambda x:x[1]);out=bytearray(d[:members[0][1]]);count=0
    oldend=members[0][1]
    for a,o,n,node in members:
        assert o%32==0 and not any(d[oldend:o])
        oldend=o+n;v=d[o:o+n]
        if a.endswith('_e.xtb') or a=='/arc/hint_stg.xtb':
            variant=None
            if variant_rows is not None:
                assert a=='/arc/hint_stg.xtb'
                from hint_variant import translations
                variant=translations(v,variant_rows)
            v,c=xtb_patch(v,tr,variant);count+=c
        out+=bytes(align(len(out))-len(out));s.pack_into('>II',out,node+4,len(out),len(v));out+=v
    assert not any(d[oldend:])
    out+=d[oldend:]
    return bytes(out),count
def setfield(buf,row,key,val):
    off,t=row['_offsets'][key];s.pack_into('>Q' if t==6 else '>I',buf,off,val)
def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--hedef',type=Path,default=ROOT/'yama/riivolution');outroot=ap.parse_args().hedef
    from generated_parts import previous_generated,finish
    previous=previous_generated(outroot)
    tr=translation();ui=UI.read_rows(ROOT)
    from hint_variant import load as load_variant
    variant_rows=load_variant(ROOT,tr)
    dest=outroot/'SNCP8P'/'files';dest.mkdir(parents=True,exist_ok=True)
    f=SOURCE.open('rb');h,rows=cpk(f);f.seek(0,2);size=f.tell()
    f.seek(0);meta=bytearray(f.read(h['ContentOffset']));source_meta=bytes(meta)
    bypos=sorted(rows,key=lambda r:r['offset']);limits={r['index']: (bypos[i+1]['offset'] if i+1<len(bypos) else size) for i,r in enumerate(bypos)}
    part=[];append_start=align(size,2048);append=bytearray();cache={};deltaP=deltaE=0
    count=0;arc_count=0;inplace=0;relocated=0;ui_count=ui_arcs=0
    variant_started=False
    ordered_rows=[r for r in rows if r['FileName']!='hint_stg_x.arc']+[r for r in rows if r['FileName']=='hint_stg_x.arc']
    for r in ordered_rows:
        n=r['FileName']
        if n=='hint_stg_x.arc' and not variant_started:
            # Preserve prior appended CPK overlay bytes, including its final padding.
            append+=bytes(align(len(append),2048)-len(append));variant_started=True
        if not re.fullmatch(r'ev\d+_seq\.arc|warning\.arc|hint_stg_[ex]\.arc|font\.brfnt|strap_e\.arc',n) and n not in ui: continue
        original=read(f,r)
        if n=='hint_stg_e.arc':
            from hint_variant import verify_e
            member=[original[o:o+l] for name,o,l,_ in u8(original) if name=='/arc/hint_stg.xtb'];assert len(member)==1
            verify_e(member[0],variant_rows)
        digest=(n,hashlib.sha256(original).digest()) if n in ui or n=='hint_stg_x.arc' else hashlib.sha256(original).digest()
        if digest not in cache:
            if n=='font.brfnt':
                font=BT.Font(original);new,rep=BT.font_isle(original,{chr(k) for k in font.cmap})
                # oyun koda uyan ilk CMAP bloğuna bakar; ek blok gölgede kalmasın
                if font_arama_dogrula.golgede(new):new=font_arama_dogrula.onar(new)
                newfont=BT.Font(new)
                assert all(newfont.cmap[k]==v for k,v in font.cmap.items()) and all(ord(c) in newfont.cmap for c in 'ÇçĞğİıÖöŞşÜü')
                print('FONT',rep,flush=True);changed=0
            elif n in ui:new,changed=UI.patch_archive(original,n,ui)
            elif n==kayis.ARSIV:new,changed=kayis.uygula(original),0
            else:new,changed=rebuild_u8(original,tr,variant_rows if n=='hint_stg_x.arc' else None)
            compressed=layla_pack(new,128)
            if len(compressed)>=len(new):compressed=new
            cache[digest]=(new,compressed,changed)
        new,compressed,changed=cache[digest]
        assert layla(compressed)==new
        if n in ui:ui_count+=changed;ui_arcs+=1
        else:count+=changed;arc_count+=n not in ('font.brfnt',kayis.ARSIV)
        deltaP+=len(compressed)-r['FileSize'];deltaE+=len(new)-r['ExtractSize']
        if len(compressed)<=limits[r['index']]-r['offset']:
            offset=r['offset'];name=f'cpk_{r["index"]:04}.bin';part.append((offset,name,compressed,False));inplace+=1
        else:
            append+=bytes(align(len(append))-len(append));offset=append_start+len(append);append+=compressed;relocated+=1
        setfield(meta,r,'FileSize',len(compressed));setfield(meta,r,'ExtractSize',len(new));setfield(meta,r,'FileOffset',offset-min(h['TocOffset'],h['ContentOffset']))
    if append:
        append+=bytes(align(len(append),2048)-len(append));part.append((append_start,'cpk_append.bin',bytes(append),True))
        setfield(meta,h,'ContentSize',append_start+len(append)-h['ContentOffset'])
    setfield(meta,h,'EnabledPackedSize',h['EnabledPackedSize']+deltaP);setfield(meta,h,'EnabledDataSize',h['EnabledDataSize']+deltaE)
    part.insert(0,(0,'cpk_index.bin',bytes(meta),False))
    # No output part can overlap an unrelated member or another patch.
    ranges=sorted((o,o+len(b)) for o,n,b,r in part)
    assert all(a[1]<=b[0] for a,b in zip(ranges,ranges[1:]))
    for o,n,b,res in part:
        target=dest/n;tmp=target.with_suffix('.tmp');tmp.write_bytes(b);os.replace(tmp,target)
    tree=ET.Element('wiidisc',version='1',root='/riivolution');ET.SubElement(tree,'id',game='SNCP',developer='8P')
    section=ET.SubElement(ET.SubElement(tree,'options'),'section',name='Sonic Colours')
    opt=ET.SubElement(section,'option',name='Türkçe hikâye ve ipuçları',id='tr',default='1');ET.SubElement(ET.SubElement(opt,'choice',name='Açık'),'patch',id='tr_patch')
    patch=ET.SubElement(tree,'patch',id='tr_patch')
    for o,n,b,res in part:ET.SubElement(patch,'file',disc='/sonic2010_0.cpk',external='SNCP8P/files/'+n,offset=hex(o),length=hex(len(b)),resize='true' if res else 'false')
    ET.indent(tree);p=outroot/'SNCP8P.xml';tmp=p.with_suffix('.tmp');ET.ElementTree(tree).write(tmp,encoding='utf-8',xml_declaration=True);ET.parse(tmp);os.replace(tmp,p)
    finish(outroot,previous)
    print('DISTINCT',len(tr),'PHYSICAL_CHANGED',count,'ARCS',arc_count,'INPLACE',inplace,'RELOCATED',relocated,'UI_LABELS',ui_count,'UI_ARCS',ui_arcs,'PATCHES',len(part),'BYTES',sum(len(b) for o,n,b,res in part))
if __name__=='__main__':main()
