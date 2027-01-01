"""Compile translated Virtua Tennis 4 STO/XML + SFO and a compact resource tail."""
from format import *
from font import ACTIVE,add
import grafik,home,strap_native as strap
import hashlib,io,json,os, tempfile,xml.etree.ElementTree as ET
from collections import Counter
def sha(data):return hashlib.sha256(data).hexdigest()
def uv(v):
    out=bytearray()
    while v>=128:out.append((v&127)|128);v>>=7
    out.append(v);return bytes(out)
def inline(text):
    b=text.encode('utf-8');n=len(b)+1
    return bytes([128|(n&63)|(64 if n>=64 else 0)])+(uv(n>>6) if n>=64 else b'')+b
def literal(data):
    # Valid archive LZ streams; no search required. Independent decoder verifies.
    c=b''.join(bytes([len(data[i:i+128])-1])+data[i:i+128] for i in range(0,len(data),128))
    return struct.pack('>II',len(data),len(c))+c
def wrappers(raw):
    n=0;sizes=[]
    while len(raw)>8 and struct.unpack_from('>I',raw,4)[0]==len(raw)-8:
        size,z=struct.unpack_from('>II',raw);raw=dec(raw[8:],size);n+=1;sizes.append(size)
    return n,raw
def compile_sto(data,lookup,common=False):
    parsed=xml2(data);spans=[];count=0;delta=0
    for path,t,attrs,_ in parsed:
        if t!='L' and not(common and t=='D'):continue
        if 'v' not in attrs:continue
        en,st,end,n=attrs['v'];assert en in lookup,(path,en)
        tr=lookup[en]
        if tr!=en:
            x=inline(tr);spans.append((st,end,x));delta+=len(tr.encode('utf8'))+1-n;count+=1
    out=bytearray(data)
    for st,end,x in reversed(spans):out[st:end]=x
    extra=struct.unpack_from('>I',data,16)[0];struct.pack_into('>I',out,16,extra+delta)
    out=bytes(out)
    after=xml2(out)
    assert len(parsed)==len(after)
    for old,new in zip(parsed,after):
        assert old[:2]==new[:2] and old[3]==new[3] and old[2].keys()==new[2].keys()
        for k,v in old[2].items():
            expected=lookup[v[0]] if k=='v' and (old[1]=='L' or common and old[1]=='D') else v[0]
            assert new[2][k][0]==expected,(old,new)
    return out,count
def compile_xml(data,lookup):
    # These source XML files use literal ampersands in attributes, so avoid normalizing XML.
    def sub(m):
        en=m[2].decode('utf8')
        assert en in lookup,en
        return m[1]+lookup[en].encode('utf8')+m[3]
    return re.sub(rb'(<L v=")([^"]*)(")',sub,data)
def load_lookup(complete=True):
    lookup={};files={}
    for file in sorted((GAME/'ceviri').glob('metin.csv')):
        raw=file.read_bytes();files[file.name]=sha(raw)
        for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))):
            en=r['EN'];tr=r['TR']
            if complete and en and not tr:raise ValueError(('empty translation',file,r['id']))
            if not complete and not tr:tr=en
            assert en not in lookup
            if r['scope']=='original':assert en==tr
            lookup[en]=tr
    return lookup,files
def main():
    import motionplus
    import sys
    if "--motionplus-only" in sys.argv:
        motionplus.run();return
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SOURCE);ap.add_argument('--test-current',action='store_true',help='Verify current translations in memory without creating a final patch')
    ap.add_argument('--out',type=Path,default=GAME/'yama');a=ap.parse_args()
    lookup,hashes=load_lookup(not a.test_current)
    home_hashes={n:sha((GAME/"ceviri"/n).read_bytes()) for n in ("home.csv","home_grafik.csv")}
    strap_hash=sha((GAME/"ceviri/strap.csv").read_bytes())
    with a.source.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as b:
        source_sha=sha(b);assert source_sha=="4904788218a54fcf063939168a47ddbb6aa3ede489f601a15dfc73863484e011","Wrong source revision";off,index,rec=entries(b)
        raster_font=add(payload(b,rec["font/NewRodin_DB_29_MI.sfo"]))
        start=off//0x8000*0x8000
        tail=bytearray(b[start:off]);newindex=bytearray(index);manifest=[]
        for name,record in rec.items():
            common=name=='Frontend/text/ENG/TR_COMMON.sto'
            is_sto=name.startswith('Frontend/text/ENG/') and name.endswith('.sto')
            is_xml=name.startswith('Frontend/text/ENG/') and name.endswith('.xml')
            is_font=name.startswith('font/') and name.split('/')[-1] in ACTIVE
            is_raster=name in grafik.PATHS
            is_home_csv=name in ("Wii/HomeButton2/home.csv","Wii/HomeButton2/home_nosave.csv")
            is_home_arc=name=="Wii/HomeButton2/homeBtn_ENG.arc"
            if not(is_sto or is_xml or is_font or is_raster or is_home_csv or is_home_arc):continue
            o,s,z,fl,pos=record;raw=b[o:o+(s&0x7fffffff)]
            depth,original=wrappers(raw)
            if is_sto:changed,num=compile_sto(original,lookup,common)
            elif is_xml:changed=compile_xml(original,lookup);num=0
            elif is_font:changed=add(original);num=6
            elif is_raster:changed=grafik.replace(name,original,lookup,raster_font);num=1
            elif is_home_csv:changed=home.csv_patch(name,original);num=4
            elif is_home_arc:changed=home.archive(original,raster_font);num=14
            if changed==original:continue
            cooked=changed
            sizes=[]
            for _ in range(depth):
                sizes.append(len(cooked));cooked=literal(cooked)
            outer_z=sizes[-1] if s&0x80000000 else len(cooked)
            assert not(s&0x80000000) or depth>=1
            newoff=start+len(tail);tail+=cooked
            struct.pack_into('>III',newindex,pos,newoff,len(cooked)|(s&0x80000000),outer_z)
            assert unpack(cooked)==changed
            manifest.append({'path':name,'old_offset':o,'new_offset':newoff,'packed_size':len(cooked),'runtime_size':len(changed),'sha256':sha(changed),'changed':num})
        # Append native strap resources after every original translated record, so
        # earlier record offsets and packed payloads stay unchanged.
        for name in strap.PATHS:
            o,s,z,fl,pos=rec[name];depth,original=wrappers(b[o:o+(s&0x7fffffff)]);changed=strap.patch(name,original);cooked=changed;sizes=[]
            for _ in range(depth):sizes.append(len(cooked));cooked=literal(cooked)
            outer_z=sizes[-1] if s&0x80000000 else len(cooked)
            assert not(s&0x80000000) or depth>=1
            newoff=start+len(tail);tail+=cooked
            struct.pack_into('>III',newindex,pos,newoff,len(cooked)|(s&0x80000000),outer_z)
            assert unpack(cooked)==changed
            manifest.append({'path':name,'old_offset':o,'new_offset':newoff,'packed_size':len(cooked),'runtime_size':len(changed),'sha256':sha(changed),'changed':4})
        indexdata=literal(newindex);tail+=b"\0"*((-len(tail)-len(indexdata)-4)%32)
        idxoff=start+len(tail);tail+=indexdata+struct.pack('>I',idxoff)
        assert len(tail)%32==0
        assert unpack(tail[idxoff-start:-4])==newindex
        source_size=len(b)
    print('source',source_sha,'entries',len(manifest),'changed runtime',sum(r['changed'] for r in manifest),'tail bytes',len(tail))
    if a.test_current:return
    # Verify translation tables have not been concurrently replaced before write.
    assert hashes==load_lookup(True)[1]
    assert home_hashes=={n:sha((GAME/"ceviri"/n).read_bytes()) for n in home_hashes}
    assert strap_hash==sha((GAME/"ceviri/strap.csv").read_bytes())
    out=a.out.resolve();files=out/'riivolution'/'SV4E8P'/'files';files.mkdir(parents=True,exist_ok=True)
    target=files/'resource.bin.tail'
    if target.exists():
        previous=out/"manifest.json"
        assert previous.is_file() and sha(target.read_bytes())==json.loads(previous.read_text(encoding="utf8"))["tail_sha"],"Output changed since last build"
    def atomic(path,data):
        with tempfile.NamedTemporaryFile(dir=path.parent,prefix="sv4e8p-",suffix=".tmp",delete=False) as f:
            f.write(data);temp=Path(f.name)
        try:os.replace(temp,path)
        finally:temp.unlink(missing_ok=True)
    atomic(target,tail)
    root=ET.Element('wiidisc',{'version':'1','root':'/riivolution'})
    ET.SubElement(root,'id',{'game':'SV4E','developer':'8P'})
    sec=ET.SubElement(ET.SubElement(root,'options'),'section',{'name':'Virtua Tennis 4'})
    opt=ET.SubElement(sec,'option',{'name':'Türkçe metin yaması','id':'tr','default':'1'})
    ET.SubElement(ET.SubElement(opt,'choice',{'name':'Açık'}),'patch',{'id':'tr_patch'})
    patch=ET.SubElement(root,'patch',{'id':'tr_patch'})
    ET.SubElement(patch,'file',{'disc':'/resource.bin','external':'SV4E8P/files/resource.bin.tail','offset':hex(start),'length':hex(len(tail)),'resize':'true'})
    motionplus.attach(out,root)
    ET.indent(root)
    xml=out/'riivolution'/'SV4E8P.xml';xml_data=ET.tostring(root,encoding='utf-8',xml_declaration=True)
    atomic(xml,xml_data)
    manifest_file=out/'manifest.json';atomic(manifest_file,json.dumps({'source_sha':source_sha,'source_size':source_size,'tail_offset':start,'tail_size':len(tail),'tail_sha':sha(tail),'index_offset':idxoff,'csv_sha':hashes,'home_csv_sha':home_hashes,'strap_csv_sha':strap_hash,'entries':manifest},ensure_ascii=False,indent=2).encode('utf8'))
    print('tail',sha(tail))
# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "SV4E8P")

if __name__=='__main__':main()
