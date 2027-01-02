"""RBBP99 ana/ek glif-kodlu mesajlar ve fontlar; EN disk kümesi.
Yalnız çeviri tablosundaki doğrulanmış kaynak kayıtlarını değiştirir.
Büyüyen DIG grupları dosya sonuna taşınır; offset XML ile küçük yama üretir.
"""
from pathlib import Path
import argparse,csv,json,re,struct,hashlib,collections,xml.etree.ElementTree as ET
import mesaj_arac as ma
import glif_yamala as gy
import home_yama_uret as home
import grafik_yama as graphics
import kayis
import coffee_cp932 as coffee
import ui_raster as ui
from ui_dogrula import verify_item as verify_ui
ROOT=Path(__file__).resolve().parents[1]
NAMES=('cddata.dig','cddata1.dig','cddata2.dig')
SOURCE_HASHES=('eb7f046589f68151a623c773f5155595545da493dc1c645ae060f3d307bc4d74','46b59162d168b33a22d74d7821d431b7ce308694de5e0e18b117a02b7cdc9961','e9f750353fd469f01c73b9d8924eecd36aa41288e0be8e741854fad78e5eebde')
TAG=re.compile(r'\[\[([0-9A-F]{4})\]\]')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def align(n,a=32):return (n+a-1)//a*a
def input_rows():
    out={};hashes={}
    for p in (ROOT/'ceviri/ana.csv', ROOT/'ceviri/ek.csv'):
        family=p.stem
        hashes[p]=sha(p.read_bytes())
        with p.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):
                key=(family,int(r['anahtar']));need(key not in out,'CSV anahtar tekrarı')
                out[key]=r
    return out,hashes
def encode(text,mp):
    inverse={}
    for i,ch in mp.items():inverse.setdefault(chr(ch),i)
    output=[];pos=0
    for token in TAG.finditer(text):
        for c in text[pos:token.start()]:
            need(c in inverse,f'Glif yok: {c!r}');output.append(inverse[c])
        output.append(int(token.group(1),16));pos=token.end()
    for c in text[pos:]:
        need(c in inverse,f'Glif yok: {c!r}');output.append(inverse[c])
    return tuple(output)
def pack_message(rows):
    off=4+4*len(rows);head=bytearray(struct.pack('>I',len(rows)));data=bytearray()
    for row in rows:
        need(row and row[-1]==0x8000,'Mesaj son işareti')
        head+=struct.pack('>I',off+len(data));data+=struct.pack(f'>{len(row)}H',*row)
    result=bytes(head+data);need(ma.msg(result)==rows,'Mesaj yeniden okuma hatası');return result
def repack_wrapper(data,changes):
    if () in changes:
        need(len(changes)==1,'Çakışan wrapper hedefi')
        return changes[()]
    children=ma.children(data);need(children is not None,'Wrapper yapısı')
    n=len(children);entries=[struct.unpack_from('>II',data,4+i*8) for i in range(n)]
    out=bytearray(data[:entries[0][0]])
    previous=entries[0][0]
    for i,(off,ln) in enumerate(entries):
        if i:
            gap=data[previous:off];out+=gap
            # Kaynak ofset hizalamasını koru, özgün padding baytlarını kaybetme.
            alignment=32 if all(o%32==0 for o,l in entries) else 4
            out+=b'\0'*(align(len(out),alignment)-len(out))
        sub={k[1:]:v for k,v in changes.items() if k[0]==i}
        b=repack_wrapper(children[i],sub) if sub else children[i]
        newoff=len(out);out+=b;struct.pack_into('>II',out,4+i*8,newoff,len(b));previous=off+ln
    out+=data[previous:]
    actual=ma.children(out);need(actual is not None and len(actual)==n,'Wrapper doğrulama')
    for i,old in enumerate(children):
        if not any(k and k[0]==i for k in changes):need(actual[i]==old,'Wrapper diğer girdi değişti')
    return bytes(out)
def parse_groups(data):
    count=struct.unpack_from('>I',data)[0]*128;out={}
    for i in range(count):
        off,n,c,z=struct.unpack_from('>4I',data,i*16)
        if not off:continue
        need(off*2048+n*2048<=len(data),'DIG grup sınırı')
        out[i]=(off,n,c,z)
    return out
def group_pack(src,count,changes):
    entries=[struct.unpack_from('>4I',src,j*16) for j in range(count)]
    first=entries[0][2];out=bytearray(src[:first]);prev=first
    for j,(typ,n,off,z) in enumerate(entries):
        need(off>=prev and off+n<=len(src),'DIG iç sınır')
        if j:
            gap=src[prev:off]
            # Mevcut sıfır hizalama dolgusunu yeni uzunluğa göre yeniden üret.
            if any(gap):out+=gap
            out+=b'\0'*(align(len(out))-len(out))
        b=repack_wrapper(src[off:off+n],changes[j]) if j in changes else src[off:off+n]
        newoff=len(out);out+=b;struct.pack_into('>II',out,j*16+4,len(b),newoff);prev=off+n
    tail=src[prev:]
    need(not any(tail),'DIG grup son boşluğu')
    out+=b'\0'*(align(len(out),2048)-len(out))
    return bytes(out)
def make_patch(data,changes,home_group=None):
    groups=parse_groups(data);header=bytearray(data[:struct.unpack_from('>I',data)[0]*2048])
    result=bytearray(data);patches=[]
    if home_group is not None:
        g,n,c,z=groups[16];need(len(home_group)==n*2048,'HOME grup boyutu')
        off=g*2048;result[off:off+len(home_group)]=home_group;patches.append((off,home_group,False,'g16'))
    payloads={}
    for gid,sub in sorted(changes.items()):
        g,n,c,z=groups[gid];off=g*2048
        payloads[gid]=group_pack(data[off:off+n*2048],c,sub)
    relocate=set()
    # İlk kayıt aynı zamanda sektör tablosunun sınırını verir. Grup 0
    # büyürse başlangıç ofseti değişmez, üzeriyle çakışan fiziksel gruplar taşınır.
    if 0 in payloads:
        g,n,c,z=groups[0];off=g*2048;new=payloads[0]
        if len(new)>n*2048:
            end=off+len(new)
            for gid,(other,sz,_,_) in groups.items():
                if gid!=0 and other*2048<end and (other+sz)*2048>off:
                    relocate.add(gid)
                    if gid not in payloads:payloads[gid]=data[other*2048:(other+sz)*2048]
            if end>len(result):result+=b'\0'*(end-len(result))
            result[off:end]=new
            struct.pack_into('>I',header,4,len(new)//2048)
            patches.append((off,new,False,'g0'))
            del payloads[0]
    for gid,new in sorted(payloads.items()):
        g,n,c,z=groups[gid];off=g*2048;raw=data[off:off+n*2048]
        if len(new)<=len(raw) and gid not in relocate:
            new+=b'\0'*(len(raw)-len(new));result[off:off+len(new)]=new
            patches.append((off,new,False,f'g{gid}'))
        else:
            start=len(result);need(start%2048==0,'DIG son sektör hizası')
            result+=new
            struct.pack_into('>II',header,gid*16,start//2048,len(new)//2048)
            patches.append((start,new,True,f'g{gid}_append'))
    if header!=data[:len(header)]:
        result[:len(header)]=header;patches.insert(0,(0,bytes(header),False,'index'))
    # Replay exact Riivolution semantics to verify source archive is reproduced.
    replay=bytearray(data)
    for off,b,resize,_ in patches:
        if off>len(replay):replay+=b'\0'*(off-len(replay))
        if off+len(b)>len(replay):replay+=b'\0'*(off+len(b)-len(replay))
        replay[off:off+len(b)]=b
        if resize:del replay[off+len(b):]
    need(replay==result,'Offset uygulama doğrulaması')
    return bytes(result),patches
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--hedef',type=Path,default=ROOT/'yama/riivolution');ap.add_argument('--kismi',action='store_true',help='Boş TR ve çözülmemiş fontları açıkça atlar');a=ap.parse_args()
    rows,hashes=input_rows();graphic_hash=sha((ROOT/'ceviri/home_grafik.csv').read_bytes());strap_hash=sha((ROOT/'ceviri/strap.csv').read_bytes());home_hash=sha((ROOT/'ceviri/home.csv').read_bytes());meta_path=ROOT/'ceviri/runtime_map.json';meta_hash=sha(meta_path.read_bytes());meta=json.loads(meta_path.read_text(encoding='utf-8'))
    need(all(sha((ma.SOURCE/name).read_bytes())==h for name,h in zip(NAMES,SOURCE_HASHES)),'Kaynak DIG SHA farkı')
    packs=[ma.archive(name) for name in NAMES]
    changes=[collections.defaultdict(lambda:collections.defaultdict(dict)) for _ in NAMES]
    font_updates={};covered=0;changed=0;skipped=[];font_uses=collections.defaultdict(set)
    for rec in meta['runtime']:
        ai=rec['archive'];k=tuple(rec['key']);fi=rec['font_archive'];fp=tuple(rec['font'])
        raw=packs[ai][2][k]
        font_uses[(fi,fp)].update(v for row in raw for v in row)
    def add_change(i,k,data):
        g,it,*path=k
        changes[i][g][it][tuple(path)]=data
    def font_updated(fi,fp):
        if (fi,fp) in font_updates:return font_updates[(fi,fp)]
        alln,fonts,_,_=packs[fi]
        if len(fp)==2:
            texk=(fp[0],fp[1]-1)
        else:texk=fp[:-1]+(0,)
        if (fi,fp)==(1,(0,22)):
            raise ValueError('Doğrudan 0/22 fontunun atlas bağlantısı doğrulanmadı')
        new,tex=gy.add_glyphs(alln[fp],alln[texk],used=font_uses[(fi,fp)])
        add_change(fi,fp,new);add_change(fi,texk,tex)
        mp=ma.font(new);font_updates[(fi,fp)]=mp;return mp
    for rec in meta['runtime']:
        ai=rec['archive'];k=tuple(rec['key']);fi=rec['font_archive'];fp=tuple(rec['font'])
        alln,_,messages,_=packs[ai];raw=messages[k];oldmap=packs[fi][1][fp]
        need(sha(alln[k])==rec['sha'],'Kaynak tablo SHA farkı')
        refs=rec['refs']
        # Ana hikâyedeki tekrar eden metinler kendi satır kimliğiyle işlenir.
        if ai==0 and k==(639,0,2):refs=[['ana',j] for j in range(len(raw))]
        need(len(refs)==len(raw),'Runtime kayıt sayısı')
        new=[];dirty=False
        for j,(orig,ref) in enumerate(zip(raw,refs)):
            row=rows[tuple(ref)];en=ma.decoded(orig,oldmap)
            need(row['EN']==en,f'Kaynak EN farkı {ai}/{k}/{j}')
            tr=row['TR']
            if not tr:
                if not a.kismi:raise ValueError(f'Boş TR {ref}')
                skipped.append((ref,'Boş TR'));new.append(orig);continue
            need(TAG.findall(en)==TAG.findall(tr),f'Kontrol farkı {ref}')
            if en==tr:new.append(orig);covered+=1;continue
            try:
                required=set(TAG.sub('',tr))-set(map(chr,oldmap.values()))
                mp=font_updated(fi,fp) if required else oldmap
                encoded=encode(tr,mp)
                need(ma.decoded(encoded,mp)==tr,'Türkçe metin yeniden okuma')
            except (ValueError,KeyError,IndexError) as error:
                if not a.kismi:raise ValueError(f'{ref}: {error}') from error
                skipped.append((ref,str(error)));new.append(orig);continue
            new.append(encoded);covered+=1;changed+=1;dirty=True
        if dirty:add_change(ai,k,pack_message(new))
    coffee_hash=sha((ROOT/'ceviri/coffee_cp932.csv').read_bytes());coffee_payload,coffee_stats=coffee.coffee_changes(packs[0])
    for key,payload in coffee_payload.items():add_change(0,key,payload)
    covered+=coffee_stats['text'];changed+=coffee_stats['changed']
    add_change(0,(637,1),graphics.patch_title(packs[0][0][(637,1)]))
    ui_csv=sha((ROOT/'ceviri/ui_raster.csv').read_bytes());ui_stats=collections.Counter()
    for key,labels in ui.read_rows().items():
        g,j=key;need(j not in changes[0].get(g,{}),'UI girdi çakışması')
        original=packs[0][0][key];payload,_=ui.replace(original,labels);ui_stats.update(verify_ui(original,payload,labels));add_change(0,key,payload)
    ui_stats['items']=len(ui.read_rows())
    import ui_ci8 as ci8
    from ui_ci8_dogrula import verify_ci8
    ci8_csv=sha((ROOT/'ceviri/ui_ci8.csv').read_bytes())
    ci8_stats=collections.Counter()
    for (i,key),rr in ci8.rows().items():
        g,j=key;old=packs[i][0][key];existing=changes[i].get(g,{}).get(j,{})
        need(not existing or set(existing)=={()},'CI8 nested input conflict')
        previous=existing.get((),old);composed=ci8.patch(old,previous,rr)
        restored,stats=verify_ci8(old,composed,rr);ci8_stats.update(stats)
        need(restored==previous,'CI8 outside existing composition changed');add_change(i,key,composed)

    need(all(sha(p.read_bytes())==h for p,h in hashes.items()) and sha(meta_path.read_bytes())==meta_hash,'İşlem sırasında CSV değişti; yeniden çalıştır')
    outspec=[];full_hashes={}
    # Preserve verified HOME group; only English archive is selected.
    for i,name in enumerate(NAMES):
        orig=(ma.SOURCE/name).read_bytes();need(sha(orig)==SOURCE_HASHES[i],'DIG kaynak değişti');hg=None
        if i==0:
            out=home.archive_patch(orig,home.source_rows(),graphics=True);g,n,c,z=parse_groups(orig)[16];hg=out[g*2048:(g+n)*2048]
        full,patches=make_patch(orig,changes[i],hg);full_hashes[name]=sha(full)
        for off,b,resize,label in patches:
            # output staged only after all archive generation succeeded
            outspec.append((name,off,b,resize,label))
        print(name,len(orig),'->',len(full),sha(full),'patch bytes',sum(len(x[1]) for x in patches),'groups',len(patches))
    need(all(sha(p.read_bytes())==h for p,h in hashes.items()),'Yazmadan önce CSV değişti');need(sha((ROOT/'ceviri/coffee_cp932.csv').read_bytes())==coffee_hash,'CP932 CSV değişti');need(sha((ROOT/'ceviri/ui_raster.csv').read_bytes())==ui_csv,'UI CSV değişti')
    xml=ET.Element('wiidisc',{'version':'1','root':'/riivolution'});ET.SubElement(xml,'id',{'game':'RBBP','developer':'99'})
    op=ET.SubElement(ET.SubElement(ET.SubElement(xml,'options'),'section',{'name':'Bomberman Land Wii'}),'option',{'name':'Türkçe metin yaması (kısmi)','id':'tr','default':'1'})
    ET.SubElement(ET.SubElement(op,'choice',{'name':'Açık'}),'patch',{'id':'tr_patch'})
    patch=ET.SubElement(xml,'patch',{'id':'tr_patch'})
    dig=(ma.SOURCE/'cddata.dig').read_bytes()
    outspec.append(('cddata.dig',kayis.GRUP,kayis.yamala(dig[kayis.GRUP:kayis.GRUP+kayis.BOY]),False,'g17'))
    for name,off,b,resize,label in outspec:
        rel=f'RBBP99/files/{name}.{label}';home.atomic(a.hedef/rel,b)
        ET.SubElement(patch,'file',{'disc':'/'+name,'external':rel,'offset':hex(off),'length':hex(len(b)),'resize':'true' if resize else 'false'})
    ET.indent(xml);home.atomic(a.hedef/'RBBP99.xml',ET.tostring(xml,encoding='utf-8',xml_declaration=True))
    print('Kapsanan runtime',covered,'değişen',changed,'fontlar',len(font_updates),'atlanan',len(skipped),'çözümsüz',sum(x[2] for x in meta['unresolved']))
    if skipped:print('İlk 20 atlanan:',skipped[:20])
    report=a.hedef.parent/'metin_atlanan.json';home.atomic(report,json.dumps(skipped,ensure_ascii=False,indent=1).encode('utf-8'))
    need(sha((ROOT/'ceviri/ui_ci8.csv').read_bytes())==ci8_csv,'CI8 CSV changed')
    manifest={'ci8_csv':ci8_csv,'ci8':ci8_stats,'ui_csv':ui_csv,'ui':dict(ui_stats),'coffee_csv':coffee_hash,'coffee':coffee_stats,'graphics_csv':graphic_hash,'strap_csv':strap_hash,'home_csv':home_hash,'sources':dict(zip(NAMES,SOURCE_HASHES)),'full':full_hashes,'csv':{p.name:h for p,h in hashes.items()},'runtime_map':meta_hash,'covered':covered,'changed':changed,'font_updates':[[fi,list(fp)] for fi,fp in font_updates],'skipped':skipped}
    home.atomic(a.hedef.parent/'metin_manifest.json',json.dumps(manifest,ensure_ascii=False,indent=1).encode('utf-8'))
def check_exact():
    import sys
    from unittest.mock import patch
    seen=set()
    def compare(path,data):
        current=path.read_bytes()
        if path.suffix=='.xml' and b'\r\n' in current:data=data.replace(b'\n',b'\r\n')
        if path.suffix=='.json':assert json.loads(current)==json.loads(data),path
        else:assert current==data,path
        seen.add(path)
    with patch.object(home,'atomic',compare),patch.object(sys,'argv',[a for a in sys.argv if a!='--check']):main()
    assert len([p for p in seen if p.is_relative_to(ROOT/'yama/riivolution/RBBP99/files')])==93
    print('URETIM HATA 0 93 payloads, XML and manifests exact')
if __name__=='__main__':main()

