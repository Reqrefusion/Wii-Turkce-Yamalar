"""Standalone English SD/Wii strap TPLs, native RGB5A3 text pixels only."""
import csv,hashlib,os,struct
from collections import defaultdict
from PIL import Image,ImageDraw,ImageFont
from motionplus import ROOT,TEMP
PREFIX='logos/strap/'
SOURCE=TEMP/'strap/DATA/files'
def sha(b):return hashlib.sha256(b).hexdigest()
def info(b):
    assert struct.unpack_from('>III',b)==(0x20af30,1,12)
    assert struct.unpack_from('>II',b,12)==(20,0)
    h,w,fmt,o=struct.unpack_from('>HHII',b,20);assert (h,fmt,o)==(480,5,64) and w in (640,854)
    assert len(b)==o+32*((w+3)//4)*(h//4)
    return w,h,o
def pos(w,o,x,y):return o+32*((y//4)*((w+3)//4)+x//4)+2*((y%4)*4+x%4)
def color(v):
    if v&0x8000:return ((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,255)
    return ((v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12&7)*255//7)
def word(c):
    r,g,b=c;return 0x8000|(round(r*31/255)<<10)|(round(g*31/255)<<5)|round(b*31/255)
def patch(raw,rows):
    from sdk_assets import strap_apply
    return strap_apply(raw,rows)

def patch_procedural(raw,rows):
    w,h,o=info(raw);out=bytearray(raw)
    for r in rows:
        x0,y0,x1,y1=map(int,(r['x0'],r['y0'],r['x1'],r['y1']))
        assert 0<=x0<x1<=w and 0<=y0<y1<=h
        cyan=r['style']=='cyan';assert r['style'] in ('gray','cyan')
        old={(x,y):color(struct.unpack_from('>H',raw,pos(w,o,x,y))[0]) for y in range(y0,y1) for x in range(x0,x1)}
        assert sum(c==(255,255,255,255) for c in old.values())>len(old)*.65
        assert all(a==255 and (max(red,g,b)-min(red,g,b)<=12 if not cyan else (red<=g+8<=b+16 or red>=g>=b and min(red,g,b)>=222)) for red,g,b,a in old.values())
        im=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0));d=ImageDraw.Draw(im)
        lines=r['TR'].splitlines();fontpath=os.path.join(os.environ['WINDIR'],'Fonts','arialbd.ttf' if cyan else 'arial.ttf')
        for size in range(23 if cyan else 22,15,-1):
            font=ImageFont.truetype(fontpath,size);lh=size+2
            if max(font.getlength(t) for t in lines)<=im.width-4 and lh*len(lines)<=im.height:break
        assert size>=18
        yy=(im.height-lh*len(lines))//2;ink=(0,166,216,255) if cyan else (95,95,95,255)
        for line in lines:d.text((2,yy-font.getbbox(line)[1]),line,font=font,fill=ink);yy+=lh
        for (x,y),c in old.items():
            red,g,b,a=c;ink=im.getpixel((x-x0,y-y0))
            # Preserve warm, near-white controller artwork/fade pixels exactly.
            protected=cyan and red>b
            if protected:assert not ink[3];continue
            # Remove old text (cyan or grayscale), leave true blank source words intact.
            if c==(255,255,255,255) and not ink[3]:continue
            alpha=ink[3]
            rgb=tuple(round((v*alpha+255*(255-alpha))/255) for v in ink[:3])
            struct.pack_into('>H',out,pos(w,o,x,y),word(rgb))
    return bytes(out)
def payloads():
    groups=defaultdict(list)
    for r in csv.DictReader((ROOT/'ceviri/strap.csv').open(encoding='utf-8-sig',newline='')):groups[r['file']].append(r)
    assert len(groups)==8 and all(len(v)==2 for v in groups.values())
    result={}
    for name,rows in groups.items():
        p=PREFIX+'noa/'+name;alias=PREFIX+'noe/'+name
        raw=(SOURCE/p).read_bytes();assert all(sha(raw)==r['sha'] for r in rows)
        assert (SOURCE/alias).read_bytes()==raw
        result[p]=result[alias]=patch(raw,rows)
    return result

BASELINE_SHA={'abe_dir.bin': 'b4578d15ce99782620128aad099670821bd9c3f991276ff9e71e4d09084a36b9', 'abe_tail.bin': 'e10f5ffc5f9d6f306e700f43d6f01df80e8db9eeaf24ca2cfb1b6a9e470a0336', 'HomeButton2/home.csv': '13378e07c5f7f0534156bb018db665c4aa73dbece5b46c0c91e29a6dddcd98ae', 'HomeButton2/home_nosave.csv': '429379b390634659a5a571d406e263a6e0b93493d7e5a8dee16a350632d896d4', 'HomeButton2/homeBtn_ENG.arc': '49b5b13c9d2b515124466720175bc7272162ec9fadc202b5c79856aeb132f0c7', 'motionplus_bmg.bin': '9df6629357f0a508cdceaa2a5169fb51ead1dc4aaea73e2a7fa18a60b19764c8', 'wbf1_mp.brfnt': 'b167a3e77a632a004d79dca5b23e235c1f0b39a9df3cf0a69266e2a1a63fd68f', 'wbf2_mp.brfnt': 'bec9c0ac7419899715da2b04cab23bf191f86768f0800ac429159a5ccd400846'}
BASELINE_XML="e1044f04f47793aec18e56d13d10817d5ea5e0f85b196593caeceeaf2d6a7d0f"

def baseline(patchroot):
    import xml.etree.ElementTree as ET
    folder=patchroot/'RD2X41/files'
    assert all(sha((folder/n).read_bytes())==h for n,h in BASELINE_SHA.items())
    xml=ET.parse(patchroot/'RD2X41.xml').getroot();patch=xml.find('patch')
    for e in list(patch):
        if e.get('disc','').startswith('/'+PREFIX):patch.remove(e)
    assert len(patch)==8
    ET.indent(xml,space='  ')
    assert sha(ET.tostring(xml,encoding='utf-8',xml_declaration=True))==BASELINE_XML
    return xml

def system_only(patchroot):
    import xml.etree.ElementTree as ET
    xml=baseline(patchroot);pa=xml.find('patch')
    data=payloads()
    for name,b in sorted(data.items()):
        dst=patchroot/'RD2X41/files'/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
        ET.SubElement(pa,'file',disc='/'+name,external='RD2X41/files/'+name,resize='true')
    ET.indent(xml,space='  ');(patchroot/'RD2X41.xml').write_bytes(ET.tostring(xml,encoding='utf-8',xml_declaration=True))

def verify_system(patchroot):
    import xml.etree.ElementTree as ET
    from strap_dogrula import verify_strap
    import red_home
    baseline(patchroot)
    nodes={e.attrib['disc']:e.attrib['external'] for e in ET.parse(patchroot/'RD2X41.xml').getroot().findall('./patch/file') if e.attrib['disc'].startswith('/'+PREFIX)}
    assert len(nodes)==16
    verify_strap(patchroot,nodes)
    red_home.verify_home_only(patchroot)
    folder=patchroot/'RD2X41/files'
    assert {q.relative_to(folder).as_posix() for q in folder.rglob('*') if q.is_file()}==set(BASELINE_SHA)|{n.removeprefix('/') for n in nodes}
    print('SYSTEM-ONLY HATA 0: all 8 pre-existing payload hashes and XML nodes exact; ABE source not re-extracted')
