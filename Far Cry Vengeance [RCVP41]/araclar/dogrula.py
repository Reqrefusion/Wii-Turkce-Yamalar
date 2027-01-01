"""Independent DAT2/Riivolution/XML/DDS validation; no producer import."""
from pathlib import Path
import argparse,csv,xml.etree.ElementTree as ET,struct,io,re,math,hashlib
from PIL import Image
from farcry_home import BASE as HOME_SOURCE,validate_home,PATHS as HOME_PATHS
ROOT=Path(__file__).resolve().parents[1]
SRC=Path.home()/'AppData/Local/Temp/opencode/wii/RCVP41/kaynak/files'
TR='ÇçĞğİıÖöŞşÜü';AL=dict(zip('ĞğİıŞş',map(chr,range(0xe000,0xe006))));REV=str.maketrans({v:k for k,v in AL.items()})
FONT={0xf4544db5:[0xa094b6f6,0x9df49f46,0xda54e596],0x9c3a56e2:[0xdf0bdce7,0xe26bf557],0xc820c1ac:[0xdf9aec91]}
CTRL=re.compile(r'\\[a-zA-Z]|\{[^}]*\}|%(?:0?\d*[diusf]|\d+)|[\r\n\t]|&[^;\s]+;|\*+')
def index(data,archive):
    assert data[:4]==b'DAT2';n=int.from_bytes(data[4:8],'little');assert len(data)==n*12+8
    order=[];entries={}
    for i in range(n):
        row=data[8+12*i:20+12*i];o,s,h=(int.from_bytes(row[j:j+4],'little') for j in (0,4,8));assert h not in entries and 0<=o<=len(archive)-s
        order.append(h);entries[h]=(o,s,archive[o:o+s]);
    assert order==sorted(order);return order,entries

def font_read(b):
    assert b[:11]==b'Magma Font\0';ln=int.from_bytes(b[79:83],'little');k=83+ln;num=int.from_bytes(b[k+10:k+12],'little');pos=k+12
    records=[]
    for i in range(num):
        r=b[pos+23*i:pos+23*(i+1)];code=int.from_bytes(r[:2],'little');metrics=tuple(int.from_bytes(bytes((x,)),'little',signed=True) for x in r[2:7]);uv=struct.unpack('<4f',r[7:]);records.append((code,metrics,uv))
    pos+=num*23;map_={}
    for page in range(256):
        flag=b[pos];pos+=1;assert flag in (0,1)
        if flag:
            for c in range(256):
                idx=int.from_bytes(b[pos+2*c:pos+2*c+2],'little');assert idx<num;map_[page*256+c]=idx
            pos+=512
    count=b[pos+8]; dims=[struct.unpack_from('<HH',b,pos+9+4*i) for i in range(count)];assert b[pos+9+4*count:pos+13+4*count]==b'DXT3'
    for i,(c,m,uv) in enumerate(records):assert map_[c]==i
    return records,map_,dims

def get_bitmap(record,images):
    c,m,uv=record;page=int(uv[0]);im=images[page];w,h=im.size;u,v,U,V=(f-page for f in uv);x,y,X,Y=math.floor(u*w),math.floor(v*h),math.ceil(U*w),math.ceil(V*h);assert (X-x,Y-y)==(m[0]+2,m[1]+2)
    return im.crop((x+1,y+1,X-1,Y-1))

def protect_tabs(s):
    return re.sub(r'value="([^"]*)"',lambda m:'value="'+m[1].replace('\t','&#9;')+'"',s)

def original_tree(data):
    # Original credits XML was non-UTF8 and includes bare ampersands.
    s=data.decode('cp1252');s=re.sub(r'&(?!#\d+;|#x[0-9a-fA-F]+;|amp;|lt;|gt;|quot;|apos;)','&amp;',s);return ET.fromstring(protect_tabs(s))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=SRC);ap.add_argument('--out',type=Path,default=ROOT/'yama/riivolution');ap.add_argument('--home-source',type=Path,default=HOME_SOURCE);args=ap.parse_args();out=args.out
    source_fat=(args.source/'common.fat').read_bytes();ori=(args.source/'common.dat').read_bytes();oo,old=index(source_fat,ori)
    xm=ET.parse(out/'RCVP41.xml').getroot();assert xm.tag=='wiidisc' and xm.get('root')=='/riivolution' and xm.find('id').attrib=={'game':'RCVP','developer':'41'}
    patch=xm.find('patch');assert len(patch)==8;fatnode,datnode,*home_nodes=list(patch);assert all(n.get('resize')=='true' and n.get('offset') is None and n.get('length') is None for n in home_nodes);assert len({n.get('disc') for n in home_nodes})==6;home_paths={n.get('disc'):n.get('external') for n in home_nodes};assert fatnode.get('disc')=='/common.fat' and datnode.get('disc')=='/common.dat';assert fatnode.get('resize')=='false' and datnode.get('resize')=='true'
    fat=(out/fatnode.get('external')).read_bytes();payload=(out/datnode.get('external')).read_bytes();off=int(datnode.get('offset'),0);assert off%32==0 and off<=len(ori) and int(datnode.get('length'),0)==len(payload) and payload[:len(ori)-off]==ori[off:]
    archive=ori[:off]+payload;assert archive[:len(ori)]==ori;no,new=index(fat,archive);assert no==oo and len(no)==574 and len(fat)==len(source_fat)
    trans={};context={};ids={}
    for p in sorted((ROOT/'ceviri').glob('*.csv')):
        if p.name in ('home.csv','home_grafik.csv','safety.csv'):continue
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                assert r['EN'] not in trans and r['TR'].strip() and CTRL.findall(r['EN'])==CTRL.findall(r['TR']);trans[r['EN']]=r['TR'];context[r['EN']]=r['context'];ids[r['EN']]=int(r['id'])
    from safety_dogrula import verify_safety
    safe=verify_safety(ROOT,old,new)
    expect={};seen=0;tables=0;changed=set(safe);unique={}
    for h in sorted(oo,key=lambda h:old[h][0]):
        a=old[h][2];b=new[h][2]
        if a.startswith(b'<stringtable language="english">') and h!=0x34cd9437:
            tables+=1;changed.add(h);assert b.startswith(b'<stringtable language="english">');s=original_tree(a);t=ET.fromstring(protect_tabs(b.decode('cp1252')))
            ss=list(s.iter());tt=list(t.iter());assert len(ss)==len(tt) and s.attrib==t.attrib
            sec=''
            for x,y in zip(ss,tt):
                assert x.tag==y.tag and x.text==y.text and x.tail==y.tail
                if x.tag=='section':sec=x.get('name')
                if x.tag!='string':assert x.attrib==y.attrib;continue
                seen+=1;aa=x.attrib.copy();bb=y.attrib.copy();en=aa.pop('value');native=bb.pop('value');assert aa==bb
                if en.strip():
                    unique.setdefault(en,[]).append(f'{h:08x}/{sec}/{aa["enum"]}')
                    assert native==trans[en].translate(str.maketrans('ĞğİıŞş','GgIiSs')),(h,aa['enum'])
                    assert CTRL.findall(en)==CTRL.findall(native.translate(REV))
                else:assert native==en
        elif h not in set(FONT)|{a[-1] for a in FONT.values()}|safe:assert old[h]==new[h],hex(h)
    assert seen==2755 and tables==23 and len(unique)==2085 and unique.keys()==trans.keys()
    for i,(en,v) in enumerate(unique.items()):assert ids[en]==i and context[en]==' | '.join(v)
    glyphs=0;previous=0
    for h,dds in FONT.items():
        assert old[h]==new[h] and all(old[x]==new[x] for x in dds)
        previous+=len(font_read(old[h][2])[0])
    assert changed=={h for h in oo if old[h]!=new[h]}
    ranges=sorted((new[h][0],new[h][1]) for h in changed);assert ranges[0][0]==len(ori) and all(o+n==p for (o,n),(p,q) in zip(ranges,ranges[1:])) and sum(n for o,n in ranges)+len(ori)==len(archive)
    print(f'HATA 0: {tables} EN XML, {seen} physical records / {len(trans)} unique TR, {glyphs} Turkish glyphs, {previous} old glyphs preserved, {len(changed)} updated/{len(old)-len(changed)} untouched native resources; virtual overlay exact; {len(payload)+len(fat)} patch bytes')
    validate_home(out,home_paths,args.home_source)
    for path in [out/'RCVP41.xml',out/fatnode.get('external'),out/datnode.get('external')]:print(path.name,hashlib.sha256(path.read_bytes()).hexdigest())
if __name__=='__main__':main()
