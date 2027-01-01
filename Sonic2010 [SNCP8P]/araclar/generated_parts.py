"""Track generated CPK segments; never delete unrecognized or user-edited stale files."""
import hashlib,json,re,xml.etree.ElementTree as ET,os
from pathlib import Path

def digest(data):return hashlib.sha256(data).hexdigest()
# Git/Windows may alter XML line endings without changing any references.
def xml_digest(raw):return digest(raw.replace(b'\r\n',b'\n'))
def inventory(root):
    root=root.resolve();base=(root/'SNCP8P/files').resolve();xml=root/'SNCP8P.xml';raw=xml.read_bytes();files={}
    for x in ET.fromstring(raw).findall('.//file'):
        external=x.get('external');p=(root/external).resolve()
        assert x.get('disc')=='/sonic2010_0.cpk' and p.parent==base and external=='SNCP8P/files/'+p.name and re.fullmatch(r'cpk_(?:[0-9]{4}|index|append)\.bin',p.name)
        b=p.read_bytes();assert len(b)==int(x.get('length'),0) and p.name not in files
        files[p.name]={'size':len(b),'sha256':digest(b)}
    return {'xml_sha256':xml_digest(raw),'files':files}

def manifest(root):return root/'SNCP8P/generated_manifest.json'

def previous_generated(root):
    # Only a prior manifest associated with the exact prior XML authorizes cleanup.
    m=manifest(root);xml=root/'SNCP8P.xml'
    if not m.is_file() or not xml.is_file():return {}
    old=json.loads(m.read_text('utf-8'));b=xml.read_bytes()
    if old['xml_sha256']!=xml_digest(b):return {}
    base=(root/'SNCP8P/files').resolve();refs={}
    for x in ET.fromstring(b).findall('.//file'):
        p=(root/x.get('external')).resolve()
        assert x.get('disc')=='/sonic2010_0.cpk' and p.parent==base and x.get('external')=='SNCP8P/files/'+p.name and re.fullmatch(r'cpk_(?:[0-9]{4}|index|append)\.bin',p.name)
        refs[p.name]=int(x.get('length'),0)
    assert set(refs)==set(old['files']) and all(refs[n]==v['size'] for n,v in old['files'].items())
    return old['files']

def finish(root,old):
    new=inventory(root);base=(root/'SNCP8P/files').resolve()
    for name,v in old.items():
        if name in new['files']:continue
        p=(base/name).resolve();assert p.parent==base and re.fullmatch(r'cpk_(?:[0-9]{4}|index|append)\.bin',name)
        if not p.exists():continue
        b=p.read_bytes()
        if len(b)==v['size'] and digest(b)==v['sha256']:p.unlink();print('Removed stale generated part',name)
        else:print('Preserved modified unreferenced part; review manually:',name)
    verify_files(root,new)
    m=manifest(root);m.parent.mkdir(parents=True,exist_ok=True);tmp=m.with_suffix('.tmp');tmp.write_text(json.dumps(new,sort_keys=True,indent=2)+'\n',encoding='utf-8');os.replace(tmp,m)

def verify_files(root,expected=None):
    expected=expected or inventory(root);base=(root/'SNCP8P/files').resolve();actual={x.name for x in base.iterdir() if x.is_file() and re.fullmatch(r'cpk_(?:[0-9]{4}|index|append)\.bin',x.name)}
    assert actual==set(expected['files']),('Unreferenced/missing generated segments: inspect without deleting user edits',actual.symmetric_difference(expected['files']))
    print('CPK GENERATED FILE SET HATA 0',len(actual),'parts')
