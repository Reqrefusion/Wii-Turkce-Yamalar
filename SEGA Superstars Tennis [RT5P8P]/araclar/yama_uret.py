"""Produce a compact two-region PAC patch with source and translation hash guards."""
from format import *
import font,home_native,native_extra,scene_ui
from itertools import chain
import hashlib,io,json,os,tempfile,argparse,xml.etree.ElementTree as ET
EXPECTED='2e2cdfae2f413425516adf3d58a8d88fcdb0124bb7994f64ea74ad303fb1b026'
TOK=re.compile(r'\{[^}]+\}|%[a-zA-Z][a-zA-Z0-9]*|[\r\n¶\xa0\ue000-\uf8ff]|<[A-Z]>')
def sha(d):return hashlib.sha256(d).hexdigest()
def lookup():
    m={};hashes={}
    for f in [GAME/'ceviri/metin.csv']:
        raw=f.read_bytes();hashes[f.name]=sha(raw)
        for a in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            en,tr=a['EN'],a['TR'];assert en not in m
            assert not en or tr
            assert a['scope']!='original' or en==tr
            assert TOK.findall(en)==TOK.findall(tr),(a['id'],en,tr)
            m[en]=tr
    return m,hashes
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix='rt5p8p-',suffix='.tmp',delete=False) as f:
        f.write(data);tmp=Path(f.name)
    try:os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--out',type=Path,default=GAME/'yama');ap.add_argument('--test',action='store_true');ap.add_argument('--native-extra-only',action='store_true');ap.add_argument('--scene-ui-only',action='store_true')
    a=ap.parse_args();m,hashes=lookup();homehashes=home_native.csv_hashes(GAME);needed=''.join(set(''.join(m.values())))
    if a.scene_ui_only:
        append_scene(a,hashes,homehashes)
        return
    if a.native_extra_only:
        append_native(a,m,hashes,homehashes,needed)
        return
    with a.source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        assert sha(b)==EXPECTED
        head,rec=entries(b);index=bytearray(b[:head]);size=len(b);start=(size-1)//2048*2048
        tail=bytearray(b[start:]);lib=font.Library(b,rec);manifest=[];runtime=0;changed=0;glyphcount=0
        for h in sorted(TARGETS|FONT_ONLY):
            o,s,z,i=rec[h];raw=b[o:o+s];cs=list(chunks(raw));dd={mag:d for mag,pos,d in cs}
            n=0;total=delta=0
            if b'FONT' in dd:
                pt,fo,n=font.patch(h,dd[b'PTEX'],dd[b'FONT'],lib,needed)
                dd[b'PTEX']=pt;dd[b'FONT']=fo
            if h in TARGETS:
                ts=texts(dd[b'TEXT']);total=len(ts);delta=sum(m[v]!=v for k,v,x in ts)
                dd[b'TEXT']=textpack(dd[b'TEXT'],m)
            cooked=b''.join(dd[mag] for mag,pos,d in cs)
            runtime+=total;changed+=delta;glyphcount+=n
            if cooked==raw:continue
            tail+=b'\0'*((-len(tail))%2048);new_o=start+len(tail)
            assert new_o%2048==0
            tail+=cooked
            struct.pack_into('>III',index,i+4,new_o,len(cooked),len(cooked))
            manifest.append({'hash':f'{h:08x}','old_offset':o,'new_offset':new_o,'size':len(cooked),'sha256':sha(cooked),'runtime':total,'changed':delta,'glyphs':n})
            print(f'{h:08x} text {total}/{delta} glyph {n} bytes {len(cooked)}',flush=True)
            # Limited cache; decoded pages can be re-created from read-only source.
            if len(lib.pages)>100:lib.pages.clear()
        for h in sorted(home_native.HOME_IDS):
            assert h not in TARGETS|FONT_ONLY
            o,s,z,i=rec[h];raw=b[o:o+s];cooked=home_native.patch_entry(h,raw,GAME)
            assert cooked!=raw
            tail+=b'\0'*((-len(tail))%2048);new_o=start+len(tail);tail+=cooked
            struct.pack_into('>III',index,i+4,new_o,len(cooked),len(cooked))
            manifest.append({'hash':f'{h:08x}','old_offset':o,'new_offset':new_o,'size':len(cooked),'sha256':sha(cooked),'runtime':0,'changed':0,'glyphs':0,'home':True})
            print(f'HOME {h:08x} {len(cooked)} bytes',flush=True)
        for h,cooked,total,delta,ng,flags in chain(native_extra.generate(b,rec,m,lib,needed),scene_ui.generate(b,rec)):
            o,s,z,i=rec[h];tail+=b'\0'*((-len(tail))%2048);new_o=start+len(tail);tail+=cooked
            struct.pack_into('>III',index,i+4,new_o,len(cooked),len(cooked))
            manifest.append({'hash':f'{h:08x}','old_offset':o,'new_offset':new_o,'size':len(cooked),'sha256':sha(cooked),'runtime':total,'changed':delta,'glyphs':ng,**flags})
            runtime+=total;changed+=delta;glyphcount+=ng
        tail+=b'\0'*((-len(tail))%2048)
    print('runtime',runtime,'changed',changed,'added glyphs',glyphcount,'entries',len(manifest),'tail',len(tail))
    if a.test:return
    assert hashes==lookup()[1] and homehashes==home_native.csv_hashes(GAME)
    files=a.out/'riivolution'/'RT5P8P'/'files';target=files/'RESOURCE.PAC.tail';idx=files/'RESOURCE.PAC.index'
    mf=a.out/'manifest.json';xml=a.out/'riivolution/RT5P8P.xml'
    if target.exists() or idx.exists():
        old=json.loads(mf.read_text(encoding='utf8'))
        assert sha(target.read_bytes())==old['tail_sha'] and sha(idx.read_bytes())==old['index_sha']
    atomic(idx,index);atomic(target,tail)
    root=ET.Element('wiidisc',{'version':'1','root':'/riivolution'})
    ET.SubElement(root,'id',{'game':'RT5P','developer':'8P'})
    sec=ET.SubElement(ET.SubElement(root,'options'),'section',{'name':'SEGA Superstars Tennis'})
    opt=ET.SubElement(sec,'option',{'name':'Türkçe metinler','id':'tr','default':'1'})
    ET.SubElement(ET.SubElement(opt,'choice',{'name':'Açık'}),'patch',{'id':'tr_patch'})
    patch=ET.SubElement(root,'patch',{'id':'tr_patch'})
    ET.SubElement(patch,'file',{'disc':'/RESOURCE.PAC','external':'RT5P8P/files/RESOURCE.PAC.index','offset':'0x0','length':hex(len(index)),'resize':'false'})
    ET.SubElement(patch,'file',{'disc':'/RESOURCE.PAC','external':'RT5P8P/files/RESOURCE.PAC.tail','offset':hex(start),'length':hex(len(tail)),'resize':'true'})
    ET.indent(root);atomic(xml,ET.tostring(root,encoding='utf-8',xml_declaration=True))
    atomic(mf,json.dumps({'source_sha':EXPECTED,'source_size':size,'index_sha':sha(index),'tail_offset':start,'tail_size':len(tail),'tail_sha':sha(tail),'csv_sha':hashes,'home_csv_sha':homehashes,'native_warning_csv_sha':native_extra.csvhash(),'scene_ui_csv_sha':scene_ui.csvhash(),'runtime':runtime,'changed':changed,'glyphs':glyphcount,'entries':manifest},ensure_ascii=False,indent=2).encode('utf8'))
def append_native(a,m,hashes,homehashes,needed):
    files=a.out/'riivolution'/'RT5P8P'/'files';target=files/'RESOURCE.PAC.tail';idx=files/'RESOURCE.PAC.index'
    mf=a.out/'manifest.json';xml=a.out/'riivolution/RT5P8P.xml'
    old=json.loads(mf.read_text(encoding='utf8'));index=bytearray(idx.read_bytes());tail=bytearray(target.read_bytes())
    assert sha(index)==old['index_sha'] and sha(tail)==old['tail_sha'] and old['source_sha']==EXPECTED
    oldentries={int(x['hash'],16) for x in old['entries']}
    assert not oldentries & (native_extra.WARN_IDS|{native_extra.EXTRA_TEXT}|scene_ui.IDS)
    assert old['home_csv_sha']==homehashes
    start=old['tail_offset']
    with a.source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        assert sha(b)==EXPECTED
        _,rec=entries(b);lib=font.Library(b,rec)
        # Incremental mode is only valid if every previously produced text
        # is unchanged; source physical counts may be updated in CSVs.
        prior={int(x['hash'],16):x for x in old['entries']}
        for h in TARGETS:
            r=prior.get(h);o,s,*_=rec[h]
            existing=tail[r['new_offset']-start:r['new_offset']-start+r['size']] if r else b[o:o+s]
            original=next(d for tag,p,d in chunks(b[o:o+s]) if tag==b'TEXT')
            target_text=next(d for tag,p,d in chunks(existing) if tag==b'TEXT')
            assert [(k,m[v]) for k,v,x in texts(original)]==[(k,v) for k,v,x in texts(target_text)]
        for h,cooked,total,delta,ng,flags in chain(native_extra.generate(b,rec,m,lib,needed),scene_ui.generate(b,rec)):
            o,s,z,i=rec[h];tail+=b'\0'*((-len(tail))%2048);new_o=start+len(tail);tail+=cooked
            struct.pack_into('>III',index,i+4,new_o,len(cooked),len(cooked))
            old['entries'].append({'hash':f'{h:08x}','old_offset':o,'new_offset':new_o,'size':len(cooked),'sha256':sha(cooked),'runtime':total,'changed':delta,'glyphs':ng,**flags})
            old['runtime']+=total;old['changed']+=delta;old['glyphs']+=ng
            print('Native',f'{h:08x}',len(cooked),flags,flush=True)
    tail+=b'\0'*((-len(tail))%2048)
    tree=ET.parse(xml);nodes=tree.getroot().findall('./patch/file');assert len(nodes)==2
    nodes[1].set('length',hex(len(tail)));ET.indent(tree.getroot())
    old.update(index_sha=sha(index),tail_sha=sha(tail),tail_size=len(tail),csv_sha=hashes,native_warning_csv_sha=native_extra.csvhash(),scene_ui_csv_sha=scene_ui.csvhash())
    if a.test:return
    atomic(idx,index);atomic(target,tail);atomic(xml,ET.tostring(tree.getroot(),encoding='utf-8',xml_declaration=True));atomic(mf,json.dumps(old,ensure_ascii=False,indent=2).encode('utf8'))
def append_scene(a,hashes,homehashes):
    files=a.out/'riivolution'/'RT5P8P'/'files';target=files/'RESOURCE.PAC.tail';idx=files/'RESOURCE.PAC.index';mf=a.out/'manifest.json';xml=a.out/'riivolution/RT5P8P.xml'
    old=json.loads(mf.read_text(encoding='utf8'));index=bytearray(idx.read_bytes());tail=bytearray(target.read_bytes())
    assert sha(index)==old['index_sha'] and sha(tail)==old['tail_sha'] and old['source_sha']==EXPECTED
    assert old['csv_sha']==hashes and old['home_csv_sha']==homehashes and old['native_warning_csv_sha']==native_extra.csvhash()
    assert not {int(x['hash'],16) for x in old['entries']} & scene_ui.IDS
    start=old['tail_offset'];previous_tail=bytes(tail)
    with a.source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        assert sha(b)==EXPECTED;_,rec=entries(b)
        for h,cooked,total,delta,ng,flags in scene_ui.generate(b,rec):
            o,s,z,i=rec[h];assert s==len(cooked);tail+=b'\0'*((-len(tail))%2048);new_o=start+len(tail);tail+=cooked
            struct.pack_into('>III',index,i+4,new_o,s,s)
            old['entries'].append({'hash':f'{h:08x}','old_offset':o,'new_offset':new_o,'size':s,'sha256':sha(cooked),'runtime':0,'changed':0,'glyphs':0,**flags})
    tail+=b'\0'*((-len(tail))%2048);assert tail[:len(previous_tail)]==previous_tail
    tree=ET.parse(xml);nodes=tree.getroot().findall('./patch/file');assert len(nodes)==2;nodes[1].set('length',hex(len(tail)));ET.indent(tree.getroot())
    old.update(index_sha=sha(index),tail_sha=sha(tail),tail_size=len(tail),scene_ui_csv_sha=scene_ui.csvhash())
    if a.test:return
    atomic(idx,index);atomic(target,tail);atomic(xml,ET.tostring(tree.getroot(),encoding='utf-8',xml_declaration=True));atomic(mf,json.dumps(old,ensure_ascii=False,indent=2).encode('utf8'))
if __name__=='__main__':main()
