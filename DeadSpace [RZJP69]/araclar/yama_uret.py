"""Dead Space Extraction RZJP69 native GEOM tools (original local game data only)."""

from pathlib import Path

import os,struct,csv,re,hashlib,collections,xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]

SRC=Path(os.environ['LOCALAPPDATA'])/'Temp/opencode/wii/RZJP69/kaynak/DATA/files'

WORK=Path(os.environ['LOCALAPPDATA'])/'Temp/opencode/wii/RZJP69'

CSV=ROOT/'ceviri/strings.csv'


OUT=ROOT/'yama/riivolution'

DISCFILE=SRC/'Filelist.000'

LIST=SRC/'Filelist.bin'


TOKENS=re.compile(r'\((?:SELECT|BACK|Back|DPAD|A|B|C|Z|TWO|ONE|PLUS|MINUS|CS|AB|CONTEXT|P2|MISSINGPAD|MV24|mc[A-Za-z0-9]+)\)|%(?:[0-9]+\$)?[-+#0]*\d*(?:\.\d+)?[a-zA-Z%]|\\n|▫|[\r\n]|[\ue000-\uf8ff]')

def sha(b):return hashlib.sha256(b).hexdigest()

def u32(d,o):return struct.unpack_from('>I',d,o)[0]

def put(d,o,v):struct.pack_into('>I',d,o,v)

def align(v,n=32):return (v+n-1)//n*n

def entries(d):

    a,size,n,b,pt=struct.unpack_from('>5I',d)

    base=16+pt;result={}

    for j in range(n):

        off=20+j*28; rec=struct.unpack_from('>7I',d,off)

        p=base+j*4;start=p+u32(d,p);chars=bytearray();k=0

        while start+k<len(d):

            c=(d[start+k]+22-j-k)&255

            if not c:break

            chars.append(c);k+=1

        name=chars.decode('latin1').replace('\\','/')
        if name.rsplit('/',1)[-1] in ('i_text.edb','i_fonts.edb'):name=name.rsplit('/',1)[-1]

        assert name not in result

        result[name]=(off,rec)

    return result

def read_geom(name,table):

    _,r=table[name];offset=r[5]

    with DISCFILE.open('rb') as f:

        f.seek(offset);head=f.read(24);assert head[:4]==b'GEOM'

        if len(head)!=24 or head[:4]!=b'GEOM':raise ValueError(f"GEOM başlık hatası: {name}")
        size=u32(head,0x14)
        if not 24<=size<=DISCFILE.stat().st_size-offset:raise ValueError(f"GEOM boyutu: {name}")
        f.seek(offset);data=f.read(size)

    assert len(data)==size

    return data

def sections(d):

    count,_,rel=struct.unpack_from('>hhi',d,0x40);start=0x44+rel

    arr=[struct.unpack_from('>4I',d,start+i*16) for i in range(count)]

    assert arr[0][0]==0x08000000 and arr[-1][2]==len(d)

    assert all(a[2]==b[1] for a,b in zip(arr,arr[1:]))

    assert all(u32(d,s)==e and z==0 for _,s,e,z in arr)

    return start,arr

def sec_items(d,s,e):

    n=u32(d,s+20);start=s+24;items=[]

    end=start+16*n

    for i in range(n):

        p=start+16*i;h,strref,nxtref,tag=struct.unpack_from('>IiiI',d,p)

        a=p+4+strref;b=p+8+nxtref

        assert end<=a<b<=e and a%4==0 and b%4==0

        q=a

        while q+1<b and d[q:q+2]!=b'\x00\x00':q+=2

        assert q+1<b and not any(d[q:b])

        items.append((h,d[a:q].decode('utf-16-be'),tag))

        end=b

    assert not any(d[end:e])

    return items,end

def source_rows(d):

    _,arr=sections(d);by={h:(s,e) for h,s,e,z in arr}

    out=[]

    for h in sorted(h for h in by if h>>16==0x0801):

        a,_=sec_items(d,*by[h]);b,_=sec_items(d,*by[h+0x20000]);assert a==b

        for i,(key,en,tag) in enumerate(a):out.append((f'{h&65535:04x}',str(i),f'{key:08x}',en))

    return out

def rebuild_text(data,translated):

    st,arr=sections(data);head=arr[0][2];out=bytearray(data[:head]);loc={}

    for idx,(h,s,e,z) in enumerate(arr):

        if idx==0:loc[idx]=(s,e,None,None);continue

        old,oldend=sec_items(data,s,e)

        ns=len(out);assert ns%32==0

        if h>>16 in (0x0801,0x0803):

            if not old:

                body=bytearray(data[s:e]);put(body,0,ns+len(body));out.extend(body);ne=len(out);pe=ns+24

            else:

                tab=bytearray();pool=bytearray();n=len(old)

                start=ns+24+n*16

                for j,(key,en,tag) in enumerate(old):

                    tr=translated[en]

                    a=start+len(pool);raw=tr.encode('utf-16-be')+b'\x00\x00'

                    pool.extend(raw);pool.extend(b'\x00'*(align(len(pool),4)-len(pool)))

                    b=start+len(pool);o=ns+24+j*16

                    tab.extend(struct.pack('>IiiI',key,a-(o+4),b-(o+8),tag))

                pe=start+len(pool);ne=ns+align(pe-ns+8)

                body=bytearray(data[s:s+24]);put(body,0,ne)

                body.extend(tab);body.extend(pool);body.extend(b'\x00'*(ne-ns-len(body)));out.extend(body)

        else:

            body=bytearray(data[s:e]);put(body,0,ns+len(body));out.extend(body);ne=len(out);pe=ns+(oldend-s)

        loc[idx]=(ns,ne,oldend,pe)

        struct.pack_into('>4I',out,st+idx*16,h,ns,ne,z)

    rc,_,rr=struct.unpack_from('>hhi',data,0x48);rt=0x4c+rr

    for j in range(rc):

        p=rt+j*16;h,sec,dbg,a,ptr=struct.unpack_from('>IHHII',data,p)

        _,s,e,_=arr[sec];ns,ne,oldend,pe=loc[sec]

        if a==s+0x10:new=ns+0x10

        elif a==oldend:new=pe

        else:raise ValueError(('unexpected reference',j,sec,a))

        put(out,p+8,new)

    for off in (0x14,0x20,0x24):put(out,off,u32(data,off)+len(out)-len(data))

    return bytes(out)

FONT_BASE=0xc84

ATLAS=0x2e140

W,H=512,128

def glyph_pos(d,ch):

    cp=ord(ch);page=FONT_BASE+4+4*(cp>>8);rel=u32(d,page)

    if not rel:return None

    entry=page+rel+4*(cp&255);rel=u32(d,entry)

    if not rel:return None

    pos=entry+rel;u,v,u2,v2=struct.unpack_from('>4f',d,pos);w,h=struct.unpack_from('>2H',d,pos+16)

    return (pos,round(u*511),round(v*127),w,h)

def atlas_index(x,y):

    assert 0<=x<W and 0<=y<H

    return ATLAS+((y//4)*(W//4)+(x//4))*32+((y%4)*4+x%4)*2

def alpha(d,x,y):return d[atlas_index(x,y)]

def glyph_alpha(d,ch):

    pos,x,y,w,h=glyph_pos(d,ch)

    return [[alpha(d,x+i,y+j) for i in range(w)] for j in range(h)]

def font_patch(original,masks=None,generated=False):

    assert sha(original)=='47f6c3899e800b366603cc3109fe21f622cae91b3a4efc5d4080edf931b3fa07'

    assert original[0x2e100:0x2e104]==b'\x00\x20\xaf\x30'

    assert struct.unpack_from('>HHII',original,0x2e114)==(128,512,3,64)

    if not generated and masks is None:
        from geom_font_assets import load_masks
        masks=load_masks(original)
    assert generated or set(masks)==set("ĞğİıŞş")
    d=bytearray(original);records=[];x=1;y=101

    for target,source in [('Ğ','G'),('ğ','g'),('İ','I'),('ı','i'),('Ş','S'),('ş','s')]:

        assert glyph_pos(original,target) is None

        _,sx,sy,w,h=glyph_pos(original,source);assert h==24

        if masks is not None:
            a=masks[target];assert len(a)==h and all(len(row)==w for row in a)
        else:
            a=glyph_alpha(original,source)

            if target in 'Ğğ':

                # Breve: a concave short stroke matching the font's 2px accents.

                start=(w-7)//2; top=1 if target=='Ğ' else 5

                for yy,pattern in enumerate(('##   ##','##   ##',' ##### ','  ###  ')):

                    for xx,c in enumerate(pattern):

                        if c=='#':a[top+yy][start+xx]=255

            elif target=='İ':

                dot=glyph_alpha(original,'i')

                a[2]=dot[6][:];a[3]=dot[7][:]

            elif target=='ı':

                a[6]=[0]*w;a[7]=[0]*w

            elif target in 'Şş':

                ced=glyph_alpha(original,'Ç' if target=='Ş' else 'ç');cw=len(ced[0])

                start=(w-cw)//2

                for yy in range(19,24):

                    for xx,c in enumerate(ced[yy]):

                        if 0<=start+xx<w and c:a[yy][start+xx]=max(a[yy][start+xx],c)

        assert any(any(row) for row in a)

        for yy in range(h):

            for xx in range(w):

                dst=atlas_index(x+xx,y+yy);assert d[dst]==0 and d[dst+1]==128

                d[dst]=a[yy][xx]

        page=FONT_BASE+4+4*(ord(target)>>8);entry=page+u32(d,page)+4*(ord(target)&255)

        assert u32(d,entry)==0

        pos=0x33a0+24*len(records);put(d,entry,pos-entry)

        records.append(struct.pack('>4fHHI',x/511,y/127,(x+w)/511,(y+h)/127,w,h,0))

        x+=w+1

    extension=b''.join(records);extension+=b'\x00'*(align(len(extension))-len(extension));delta=len(extension);assert delta==160

    d[0x33a0:0x33a0]=extension

    for field in (0x14,0x18,0x20,0x24,0x108,0x118,0x128,0x13c,0x158,0x174,0x190,0x1a0):

        put(d,field,u32(original,field)+delta)

    assert len(d)==len(original)+delta

    assert all(glyph_pos(d,c) for c in 'çÇğĞıİöÖşŞüÜ')

    return bytes(d)

def build(mapping,table,source_list,src_text,src_font,write=True):

    text=rebuild_text(src_text,mapping);font=font_patch(src_font)

    off_text=DISCFILE.stat().st_size

    assert off_text%2048==0

    text+=b'\x00'*(align(len(text),2048)-len(text))
    with DISCFILE.open('rb') as f:
        f.seek(off_text-2048); tail=f.read(2048)
    assert len(tail)==2048
    text=tail+text

    fo,fr=table['i_fonts.edb'];to,tr=table['i_text.edb'];font_off=fr[5]

    other_offsets=sorted(v[1][5] for v in table.values() if v[1][5]>font_off)

    font_gap=other_offsets[0]-font_off

    assert len(font)<=font_gap

    with DISCFILE.open('rb') as f:

        f.seek(font_off+len(font));fontpad=f.read(font_gap-len(font))

    fontout=font+fontpad

    lst=bytearray(source_list)

    assert fr[0]==len(src_font) and tr[0]==u32(src_text,0x18)

    put(lst,fo,len(font));put(lst,to+20,off_text)

    result={'Filelist.bin':bytes(lst),'Filelist.000.font':fontout,'Filelist.000.text':text}

    if write:

        folder=OUT/'RZJP69/files';folder.mkdir(parents=True,exist_ok=True)

        for name,data in result.items():(folder/name).write_bytes(data)

        xml=ET.Element('wiidisc',{'version':'1'})

        ET.SubElement(xml,'id',{'game':'RZJP','developer':'69'})

        options=ET.SubElement(xml,'options')

        section=ET.SubElement(options,'section',{'name':'Dead Space Extraction'})

        option=ET.SubElement(section,'option',{'name':'Türkçe (İngilizce metin)','default':'1'})

        choice=ET.SubElement(option,'choice',{'name':'Açık'})

        ET.SubElement(choice,'patch',{'id':'turkce'})

        patch=ET.SubElement(xml,'patch',{'id':'turkce'})

        ET.SubElement(patch,'file',{'disc':'/Filelist.bin','external':'RZJP69/files/Filelist.bin'})

        ET.SubElement(patch,'file',{'disc':'/Filelist.000','external':'RZJP69/files/Filelist.000.font','offset':hex(font_off),'length':hex(len(fontout)),'resize':'false'})

        ET.SubElement(patch,'file',{'disc':'/Filelist.000','external':'RZJP69/files/Filelist.000.text','offset':hex(off_text-2048),'length':hex(len(text)),'resize':'true'})

        ET.indent(xml)

        ET.ElementTree(xml).write(OUT/'RZJP69.xml',encoding='utf-8',xml_declaration=True)

        import kayis

        kayis.yaz(LIST.read_bytes(),DISCFILE,OUT)

    return result

def main():
    src=LIST.read_bytes();table=entries(src);text=read_geom('i_text.edb',table);font=read_geom('i_fonts.edb',table)
    assert sha(text)=='956087d10b1af84f6dd9f8b871f4509965fbf6410ac613c5c8e75e2694fefb2d'
    raw=CSV.read_bytes()
    original=list(csv.DictReader(CSV.open(encoding='utf-8-sig',newline='')))
    assert source_rows(text)==[(x['BOLUM'],x['SIRA'],x['HASH'],x['EN']) for x in original]
    mapping={}
    for row in original:
        en=row['EN'];tr=row['TR']
        assert tr or not en, ('missing TR',row['BOLUM'],row['SIRA'])
        assert TOKENS.findall(en)==TOKENS.findall(tr), ('control mismatch',row['BOLUM'],row['SIRA'])
        assert en not in mapping or mapping[en]==tr, ('duplicate EN has conflicting TR',row['BOLUM'],row['SIRA'])
        mapping[en]=tr
    assert CSV.read_bytes()==raw, 'master changed during read'
    result=build(mapping,table,src,text,font)
    print('unique',len(mapping),'rows',len(original))
    for name,d in result.items():print(name,len(d),sha(d))

if __name__=='__main__':main()

