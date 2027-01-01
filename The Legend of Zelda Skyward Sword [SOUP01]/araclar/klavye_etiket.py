"""PAL SOUP01: rels.arc içindeki klavye metinleri. Yalnız dizelerin baytları değişir."""
import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = 11088768
HASH = 'd273ab64c94701da9d40401ec24b74aad9a6e84e06be349ee47a0e0e04361585'
TEXT = [(309240,'Quit','Çık'), (309376,'Dictionary','Sözlük'), (309400,'Language','Dil'),
        (309584,'Close','Kapat'), (309704,'More','Diğer'), (309776,'Space','Boşluk'), (309800,'Back','Geri')]

def parts(src):
    module = (src/'arayuz/d_SoftwareKeyboardNP.rel').read_bytes()
    if hashlib.sha256(module).hexdigest()!=HASH:
        raise ValueError('SOUP01 klavye modülü farklı')
    for at,old,new in TEXT:
        target = (new+'\0').encode('utf-16be')
        size = max(2*(len(old)+1),len(target))
        data = target.ljust(size,b'\0')
        if module[at:at+size]!=old.encode('utf-16be').ljust(size,b'\0'):
            raise ValueError(old)
        yield 'klavye/'+old+'.bin', data, dict(disc='/rels.arc',external='SOUP01/klavye/'+old+'.bin',offset=hex(BASE+at),length=hex(size),resize='false')

def xml_write(yama):
    folder = yama/'riivolution'
    xml = folder/'SOUP01.xml'
    if xml.exists():
        tree = ET.parse(xml)
    else:
        tree = ET.ElementTree(ET.fromstring('<wiidisc version="1" root="/riivolution"><id game="SOUP"/><options><section name="Skyward Sword"><option id="tr_yama" name="Türkçe yama" default="1"><choice name="Açık"><patch id="tr_patch"/></choice></option></section></options><patch id="tr_patch"/></wiidisc>'))
    root = tree.getroot()
    patch = root.find('patch')
    if root.find('id').get('game')!='SOUP' or len(root.findall('patch'))!=1 or patch.get('id')!='tr_patch':
        raise ValueError('Özel XML korunuyor')
    base = Path.home()/'AppData/Local/Temp/opencode/wii/SOUP01'
    changes = [args for _,_,args in parts(base)]
    existing = [e for e in patch if e.get('disc')=='/rels.arc']
    if existing and [e.attrib for e in existing]!=changes:
        raise ValueError('Beklenmeyen REL yaması')
    for e in existing:patch.remove(e)
    for e in list(patch):
        if e.tag!='file' or set(e.attrib)!={'disc','external'} or e.get('external')!='SOUP01/files'+e.get('disc'):
            raise ValueError('Özel XML dosya eşlemesi korunuyor')
        patch.remove(e)
    for f in sorted((folder/'SOUP01/files').rglob('*')):
        if not f.is_file():continue
        path=f.relative_to(folder/'SOUP01/files').as_posix()
        ET.SubElement(patch,'file',disc='/'+path,external='SOUP01/files/'+path)
    for args in changes:ET.SubElement(patch,'file',args)
    ET.indent(tree,space='  ')
    tmp = xml.with_suffix('.xml.tmp')
    tree.write(tmp,encoding='utf-8',xml_declaration=True)
    tmp.replace(xml)
    return xml

