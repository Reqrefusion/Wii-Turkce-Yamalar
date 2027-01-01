"""Bağımsız DIG, U8, RFNT, UTF16 ve XML doğrulaması."""
from pathlib import Path
import argparse,csv,io,struct,hashlib,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path.home()/'AppData/Local/Temp/opencode/wii/RBBP99/digscan/DATA/files'
NAMES=('cddata.dig','cddata3.dig','cddata6.dig','cddata9.dig','cddata12.dig')
def need(ok,m):
    if not ok:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def word(d,p):return int.from_bytes(d[p:p+4],'big')
def half(d,p):return int.from_bytes(d[p:p+2],'big')
def group(d):
    off=word(d,256)*2048;n=word(d,260)*2048
    need(word(d,264)==9 and off+n<=len(d),'DIG grup sınırı')
    g=d[off:off+n];nodes=[];last=160
    for i in range(9):
        j=i*16;t,l,p,z=(word(g,j+k) for k in (0,4,8,12))
        need(p>=last and p%32==0 and p+l<=len(g) and not any(g[last:p]),'DIG alt girdi sınırı/padding')
        last=p+l;nodes.append((t,z,g[p:p+l]))
    need(not any(g[last:]),'DIG son padding')
    return off,n,nodes
def files(d):
    need(d[:4]==bytes.fromhex('55aa382d'),'U8 magic')
    root=word(d,4);count=word(d,root+8);pool=root+12*count
    out={};dirs=[];regions=[]
    for i in range(count):
        p=root+12*i;ty=d[p];nn=int.from_bytes(d[p+1:p+4],'big')
        q=pool+nn;end=d.index(0,q);name=d[q:end].decode('ascii')
        while dirs and dirs[-1][0]<=i:dirs.pop()
        path='/'.join([x[1] for x in dirs if x[1]]+[name])
        a,b=word(d,p+4),word(d,p+8)
        if ty==1:dirs.append((b,name))
        else:
            need(ty==0 and a+b<=len(d) and a%32==0,'U8 bounds')
            need(path not in out,'U8 duplicate')
            out[path]=d[a:a+b];regions.append((a,a+b))
    regions.sort();need(all(a[1]<=b[0] for a,b in zip(regions,regions[1:])),'U8 overlap')
    return out
def font(d):
    need(d[:4]==b'RFNT' and word(d,8)==len(d),'RFNT header')
    pos=16; blocks={}
    for _ in range(half(d,14)):
        ty=d[pos:pos+4];n=word(d,pos+4)
        need(n>=8 and pos+n<=len(d),'RFNT bounds')
        blocks.setdefault(ty,[]).append((pos,n));pos+=n
    need(pos==len(d),'RFNT total')
    t=blocks[b'TGLP'][0][0];c=blocks[b'CWDH'][0][0];p=blocks[b'CMAP']
    need(word(d,32)==t+8 and word(d,36)==c+8 and word(d,40)==p[0][0]+8,'FINF pointer')
    need(word(d,p[0][0]+16)==p[1][0]+8 and word(d,p[1][0]+16)==0,'CMAP pointer')
    cmap={}
    for o,n in p:
        lo,hi,mode=half(d,o+8),half(d,o+10),half(d,o+12)
        if mode==1:
            for j in range(hi-lo+1):
                gid=half(d,o+20+2*j)
                if gid!=65535:cmap[lo+j]=gid
        elif mode==2:
            count=half(d,o+20);need(o+22+4*count<=o+n,'CMAP count')
            for j in range(count):
                ch,gid=half(d,o+22+4*j),half(d,o+24+4*j);need(ch not in cmap,'CMAP duplicate');cmap[ch]=gid
        else:raise ValueError('CMAP mode')
    cw,ch=d[t+8],d[t+9];sheet=word(d,t+12);ns=half(d,t+16);fmt=half(d,t+18)
    cols,rows,tw,th=half(d,t+20),half(d,t+22),half(d,t+24),half(d,t+26);ptr=word(d,t+28)
    need(fmt==0 and max(cmap.values())<=half(d,c+10)<cols*rows*ns,'RFNT glyph bound')
    metrics={g:d[c+16+g*3:c+19+g*3] for g in cmap.values()}
    def pixels(g):
        sh,k=divmod(g,cols*rows);x0=1+(k%cols)*(cw+1);y0=1+(k//cols)*(ch+1)
        data=[]
        for y in range(y0,y0+ch):
            for x in range(x0,x0+cw):
                v=d[ptr+sh*sheet+((y//8)*(tw//8)+x//8)*32+(y%8)*4+(x%8)//2]
                data.append(v&15 if x%2 else v>>4)
        return tuple(data)
    return cmap,metrics,pixels
def texts(d):
    need(d[:2]==b'\xfe\xff','BOM')
    return [r for r in csv.reader(io.StringIO(d[2:].decode('utf-16be'),newline=''),delimiter='\t') if r]
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--kaynak',type=Path,default=SOURCE);ap.add_argument('--hedef',type=Path,default=ROOT/'yama/riivolution');a=ap.parse_args()
    with (ROOT/'ceviri/home.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    total=0;fonts=0
    xml=ET.parse(a.hedef/'RBBP99.xml').getroot()
    need(xml.find('id').attrib=={'game':'RBBP','developer':'99'},'XML Title ID')
    nodes=xml.findall('./patch/file')
    need(len(nodes)==len(NAMES) and {f.get('disc') for f in nodes}=={'/'+n for n in NAMES},'XML gerçek disk yolları')
    for name in NAMES:
        orig=(a.kaynak/name).read_bytes();x,n,before=group(orig)
        node=next(f for f in nodes if f.get('disc')=='/'+name)
        if node.get('offset') is not None:
            need(node.get('external')=='RBBP99/files/'+name+'.group16' and node.get('resize')=='false','XML sektör dosyası/resize')
            need(int(node.get('offset'),0)==x and int(node.get('length'),0)==n,'XML sektör offset/length yanlış')
            replacement=(a.hedef/node.get('external')).read_bytes()
            need(len(replacement)==n,'Sektör uzunluğu')
            patched=orig[:x]+replacement+orig[x+n:]
        else:
            need(node.get('external')=='RBBP99/files/'+name,'XML tam dosya yolu')
            patched=(a.hedef/node.get('external')).read_bytes()
        y,m,after=group(patched)
        need(x==y and n==m and len(orig)==len(patched) and orig[:x]==patched[:x] and orig[x+n:]==patched[x+n:],'DIG dış bölge değişti')
        for i,((t,z,b),(u,w,c)) in enumerate(zip(before,after)):
            need((t,z)==(u,w),'DIG giriş kimliği farkı')
            if i==3:
                en=texts(b);tr=texts(c)
                need(en==[[r[k] for k in ('JA','EN','DE','FR','ES','IT','NL')] for r in rows],'CSV kaynak farkı')
                need(tr==[[r[k] for k in ('JA','TR','DE','FR','ES','IT','NL')] for r in rows],'Metin farkı')
                for r in rows:
                    need(all(r['EN'].count(ch)==r['TR'].count(ch) for ch in ('\r','\n','①','②')),'Kontrol farkı')
                total+=len(tr)
            elif i in (0,8):
                old,new=files(b),files(c);need(old.keys()==new.keys(),'U8 dosya adı farkı')
                for k,ob in old.items():
                    nb=new[k]
                    if ob[:4]==b'RFNT':
                        om,omt,op=font(ob);nm,nmt,np=font(nb)
                        need(all(nm[k]==v and omt[v]==nmt[v] and op(v)==np(v) for k,v in om.items()),'Eski RFNT glif değişti')
                        need(all(ord(ch) in nm for r in rows for ch in r['TR'] if ch not in '\r\n'),'TR font glifi eksik')
                        for ch in set(nm)-set(om):need(any(np(nm[ch])),'Yeni glif boş')
                        fonts+=1
                    else:need(ob==nb,'U8 dil dışı dosya farkı: '+k)
            else:need(b==c,'DIG değişmemesi gereken alt girdi değişti')
        print(name,sha(patched))
    print(f'HATA 0 | {total} çalışma zamanı satırı, {fonts} RFNT; diğer diller, mevcut glifler ve tüm diğer kayıtlar birebir.')
if __name__=='__main__':main()
