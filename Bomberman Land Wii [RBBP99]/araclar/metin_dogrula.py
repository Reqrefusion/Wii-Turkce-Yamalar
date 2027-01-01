"""Bağımsız XML→DIG→wrapper→glif mesajı doğrulama.
Üreticiyi çağırmaz; kaynak/çıktı parse ederek tüm metinleri, fontları ve
değişmemesi gereken girdileri denetler.
"""
from pathlib import Path
import argparse,csv,hashlib,json,struct,re,collections,xml.etree.ElementTree as ET
import atlas_incele as atlas
import home_dogrula as home
import grafik_yama as graphics
import coffee_dogrula as coffee
import ui_raster as ui
from ui_dogrula import verify_item as verify_ui
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RBBP99/digscan/DATA/files'
def sha(x):return hashlib.sha256(x).hexdigest()
def need(c,m):
    if not c:raise ValueError(m)
def num(d,p,n=4):return int.from_bytes(d[p:p+n],'big')
def tables(d):
    out={};regions=[]
    for i in range(num(d,0)*128):
        off,n,c,z=[num(d,i*16+k) for k in (0,4,8,12)]
        if not off:continue
        a,b=off*2048,(off+n)*2048
        need(b<=len(d) and a>=num(d,0)*2048,'DIG group')
        regions.append((a,b));g=bytes(d[a:b]);items={};last=16*c
        for j in range(c):
            t,l,p,q=[num(g,j*16+k) for k in (0,4,8,12)]
            need(p>=last and p+l<=len(g),'DIG entry bound')
            items[j]=(t,q,g[p:p+l]);last=p+l
        out[i]=items
    regions.sort();need(all(a[1]<=b[0] for a,b in zip(regions,regions[1:])),'DIG group overlap')
    return out
def wrap(d):
    if len(d)<12:return None
    n=num(d,0)
    if not 1<=n<=512 or 4+8*n>len(d):return None
    out=[];last=4+8*n
    for i in range(n):
        p,l=num(d,4+i*8),num(d,8+i*8)
        if p<last or p+l>len(d):return None
        out.append(d[p:p+l]);last=p+l
    return out
def flatten(d,path):
    yield path,d
    children=wrap(d)
    if children is not None and len(path)<8:
        for i,b in enumerate(children):yield from flatten(b,path+(i,))
def decode_msg(d):
    n=num(d,0);need(4+4*n<=len(d) and n>0,'Mesaj başlığı')
    offsets=[num(d,4+i*4) for i in range(n)]+[len(d)]
    need(offsets[0]==4+4*n,'Mesaj ilk ofset')
    rows=[]
    for a,b in zip(offsets,offsets[1:]):
        need(a+2<=b<=len(d) and not (a%2 or b%2),'Mesaj ofset sınırı')
        row=[num(d,q,2) for q in range(a,b,2)]
        need(row[-1]==0x8000,'Mesaj sonu');rows.append(row)
    return rows
def font(d):
    need(d[:4]==bytes.fromhex('00010000'),'Glif başlığı')
    n,w,h,cw,ch=[num(d,p,2) for p in (4,6,8,10,12)]
    need(16+n*8<=len(d),'Glif haritası boyutu')
    rec=[]
    for i in range(n):
        row=tuple(num(d,16+i*8+k,2) for k in (0,2,4,6));need(row[0]==i,'Glif kimliği')
        rec.append(row)
    return rec,(w,h,cw,ch),d[16+n*8:]
def decode_text(row,rec):
    out=[]
    for v in row:
        c=rec[v][1] if v<len(rec) else None
        if c is None or c<32 or c==127 or 0xd800<=c<=0xdfff or c==0xfffd:out.append(f'[[{v:04X}]]')
        else:out.append(chr(c))
    return ''.join(out)
def compare_font(old,new,oldtex,newtex):
    o,geo,tail=font(old);n,g2,t2=font(new)
    need(geo==g2 and tail==t2 and n[:len(o)]==o,'Eski glif/metrik/kontrol değişti')
    w,h,cw,ch=geo;cols=w//cw;per=cols*(h//ch)
    a=[atlas.decode(t) for t in atlas.tpl(oldtex)];b=[atlas.decode(t) for t in atlas.tpl(newtex)]
    need(a and len(b)>=len(a),'Atlas sayfa eksik')
    def cell(p,g):
        page,k=divmod(g,per);x=(k%cols)*cw;y=(k//cols)*ch
        return p[page].crop((x,y,x+cw,y+ch))
    for gid,_,_,_ in o:need(cell(a,gid).tobytes()==cell(b,gid).tobytes(),f'Eski atlas glifi değişti: {gid}')
    for gid,ch2,_,_ in n[len(o):]:need(cell(b,gid).getbbox() is not None,f'Yeni glif boş: {chr(ch2)}')
    need(set(map(ord,'ğĞıİşŞ'))<=set(row[1] for row in n),'Türkçe glif yok')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--hedef',type=Path,default=ROOT/'yama/riivolution');ap.add_argument('--kismi',action='store_true');a=ap.parse_args()
    manifest=json.loads((a.hedef.parent/'metin_manifest.json').read_text(encoding='utf-8'))
    need(sha((ROOT/'ceviri/home_grafik.csv').read_bytes())==manifest['graphics_csv'] and sha((ROOT/'ceviri/home.csv').read_bytes())==manifest['home_csv'],'HOME CSV hash değişti')
    meta=(ROOT/'ceviri/runtime_map.json').read_bytes();need(sha(meta)==manifest['runtime_map'],'Runtime map SHA')
    meta=json.loads(meta);rows={}
    for file,h in manifest['csv'].items():
        path=ROOT/'ceviri'/file;need(sha(path.read_bytes())==h,'CSV build sonrası değişti: '+file)
        family=Path(file).stem;need(family in ('ana','ek'),'CSV kaynak grubu')
        with path.open(encoding='utf-8-sig',newline='') as f:
            for r in csv.DictReader(f):rows[family,int(r['anahtar'])]=r
    skipped={tuple(r[0]) for r in manifest['skipped']}
    need(a.kismi or not skipped,'Atlanan kayıtlar var; tam doğrulama reddedildi')
    xml=ET.parse(a.hedef/'RBBP99.xml').getroot();need(xml.find('id').attrib=={'game':'RBBP','developer':'99'},'Title ID')
    names=('cddata.dig','cddata1.dig','cddata2.dig');original=[];patched=[]
    for name in names:
        src=(SOURCE/name).read_bytes();need(sha(src)==manifest['sources'][name],'Kaynak SHA')
        result=bytearray(src)
        for node in xml.findall('./patch/file'):
            if node.get('disc')!='/'+name:continue
            rel=node.get('external');p=(a.hedef/rel).resolve();need(p.is_relative_to(a.hedef.resolve()),'XML dış yol')
            payload=p.read_bytes();off=int(node.get('offset'),0);size=int(node.get('length'),0)
            need(len(payload)==size and off%4==0 and off<=len(result),'XML offset/length')
            if off+size>len(result):result+=b'\0'*(off+size-len(result))
            result[off:off+size]=payload
            if node.get('resize')=='true':del result[off+size:]
        need(sha(result)==manifest['full'][name],'Tam DIG SHA farklı: '+name)
        original.append(tables(src));patched.append(tables(result))
        print(name,sha(result))
    known_changes=[set() for _ in names];fcount=0
    def leaf(tree,i,key):
        g,j,*sub=key;x=tree[i][g][j][2]
        for idx in sub:
            parts=wrap(x);need(parts is not None and idx<len(parts),'Wrapper path');x=parts[idx]
        return x
    for fi,fp in manifest['font_updates']:
        fp=tuple(fp);tex=fp[:-1]+(fp[-1]-1,) if len(fp)==2 else fp[:-1]+(0,)
        compare_font(leaf(original,fi,fp),leaf(patched,fi,fp),leaf(original,fi,tex),leaf(patched,fi,tex))
        known_changes[fi].update((fp,tex));fcount+=1
    count=changed=0
    for rec in meta['runtime']:
        ai=rec['archive'];k=tuple(rec['key']);fi=rec['font_archive'];fp=tuple(rec['font'])
        orig=leaf(original,ai,k);new=leaf(patched,ai,k)
        oldf=font(leaf(original,fi,fp))[0];newf=font(leaf(patched,fi,fp))[0]
        old=decode_msg(orig);newrows=decode_msg(new)
        refs=rec['refs'] if not(ai==0 and k==(639,0,2)) else [['ana',j] for j in range(len(old))]
        need(len(old)==len(newrows)==len(refs),'Mesaj kayıt sayısı')
        for i,(o,n,ref) in enumerate(zip(old,newrows,refs)):
            r=rows[tuple(ref)];need(decode_text(o,oldf)==r['EN'],'Kaynak EN')
            if tuple(ref) in skipped:need(n==o,'Atlanan mesaj değişti');continue
            need(decode_text(n,newf)==r['TR'],f'TR metin farkı {ref}')
            need([x for x in o if x>=0x8000]==[x for x in n if x>=0x8000],'Kontrol kodu farkı')
            count+=1;changed+=int(n!=o)
        if new!=orig:known_changes[ai].add(k)
    coffee_touched,coffee_stats=coffee.verify(ROOT,lambda i,k:leaf(original,i,k),lambda i,k:leaf(patched,i,k),manifest['coffee_csv']);need(coffee_stats==manifest['coffee'],'CP932 kapsam farkı');known_changes[0].update(coffee_touched);count+=coffee_stats['text'];changed+=coffee_stats['changed']
    # HOME grupa ait yalnız doğrulanmış metin ve font alt girdileri.
    for j in (0,8):
        prev=home.files(original[0][16][j][2]);now=home.files(patched[0][16][j][2]);need(prev.keys()==now.keys(),'HOME U8 girdileri')
        for p,b in prev.items():
            if b[:4]==b'RFNT':
                om,omt,op=home.font(b);nm,nmt,np=home.font(now[p])
                need(all(nm[k]==v and omt[v]==nmt[v] and op(v)==np(v) for k,v in om.items()),'HOME eski font farkı')
            elif p.split('/')[-1] in graphics.labels():
                need(now[p]==graphics.render(b,graphics.labels()[p.split('/')[-1]]['TR']),'HOME etiket farkı')
            else:need(b==now[p],'HOME başka girdi değişti')
        known_changes[0].add((16,j))
    old=home.texts(original[0][16][3][2]);new=home.texts(patched[0][16][3][2])
    with (ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='') as f:hrows=list(csv.DictReader(f))
    need(old==[[r[k] for k in ('JA','EN','DE','FR','ES','IT','NL')] for r in hrows],'HOME EN')
    need(new==[[r[k] for k in ('JA','TR','DE','FR','ES','IT','NL')] for r in hrows],'HOME TR')
    known_changes[0].add((16,3))
    import strap_dogrula
    need(sha((ROOT/'ceviri/strap.csv').read_bytes())==manifest['strap_csv'],'STRAP CSV hash')
    strap_dogrula.verify_strap(leaf(original,0,(16,5)),leaf(patched,0,(16,5)))
    known_changes[0].add((16,5))
    need(leaf(patched,0,(637,1))==graphics.patch_title(leaf(original,0,(637,1))),'Başlık grafik farkı')
    known_changes[0].add((637,1))
    need(sha((ROOT/'ceviri/ui_raster.csv').read_bytes())==manifest['ui_csv'],'UI CSV hash')
    import ui_ci8 as ci8
    from ui_ci8_dogrula import verify_ci8
    need(sha((ROOT/'ceviri/ui_ci8.csv').read_bytes())==manifest['ci8_csv'],'CI8 CSV hash')
    ci8_old={};ci8_stats=collections.Counter();rgba_keys=ui.read_rows()
    for (i,key),rr in ci8.rows().items():
        old=leaf(original,i,key);current=leaf(patched,i,key)
        restored,stats=verify_ci8(old,current,rr);ci8_old[i,key]=restored;ci8_stats.update(stats)
        if i!=0 or key not in rgba_keys:need(restored==old,'CI8 unrelated leaf bytes changed')
        known_changes[i].add(key)
    need(dict(ci8_stats)==manifest['ci8'],'CI8 manifest source mask coverage');print('CI8 HATA 0',dict(ci8_stats))
    ui_stats=collections.Counter()
    for key,rr in ui.read_rows().items():
        current=ci8_old.get((0,key),leaf(patched,0,key))
        ui_stats.update(verify_ui(leaf(original,0,key),current,rr));known_changes[0].add(key)
    ui_stats['items']=len(ui.read_rows());need(dict(ui_stats)==manifest['ui'],'UI raster kapsamı');print('UI HATA 0',dict(ui_stats))
    # Her DIG girdisindeki diğer dallar, bir wrapper taşınsa bile byte-byte aynı olmalı.
    def compare(o,n,k,touched):
        if k in touched:return
        if not any(t[:len(k)]==k for t in touched):
            need(o==n,f'Bilinmeyen girdi değişti {k}');return
        oc,nc=wrap(o),wrap(n);need(oc is not None and nc is not None and len(oc)==len(nc),'Wrapper sayısı')
        for j,(x,y) in enumerate(zip(oc,nc)):compare(x,y,k+(j,),touched)
    for i,(before,after) in enumerate(zip(original,patched)):
        need(before.keys()==after.keys(),'DIG grup kimliği')
        for g,v in before.items():
            need(v.keys()==after[g].keys(),'DIG iç kimlik')
            for j,(t,z,b) in v.items():
                nt,nz,nb=after[g][j];need((t,z)==(nt,nz),'DIG iç metadata')
                compare(b,nb,(g,j),known_changes[i])
    need(count==manifest['covered'] and changed==manifest['changed'],'Manifest sayım farkı')
    print('HATA 0',count,'runtime kapsanan,',changed,'değişen,',fcount,'font; atlanan',len(manifest['skipped']),'; çözülmemiş',sum(x[2] for x in meta['unresolved']))
if __name__=='__main__':main()
