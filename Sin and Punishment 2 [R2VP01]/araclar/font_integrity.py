"""Independent RFNT physical block, finite linked CMAP and native atlas proof."""
import struct,hashlib,json
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];BASE=ROOT/'varliklar/native_editable'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(raw):
 assert raw[:4]==b'RFNT';size,start,count=struct.unpack_from('>IHH',raw,8);assert size==len(raw) and start==16
 pos=start;blocks={}
 while pos<len(raw):
  tag=raw[pos:pos+4];n=struct.unpack_from('>I',raw,pos+4)[0];assert n>=8 and pos+n<=len(raw);blocks[pos]=(tag,n);pos+=n
 assert pos==len(raw) and len(blocks)==count,('RFNT block count',count,len(blocks))
 assert list(v[0] for v in blocks.values())[:3]==[b'FINF',b'TGLP',b'CWDH']
 finf=next(p for p,v in blocks.items() if v[0]==b'FINF');ptr=struct.unpack_from('>3I',raw,finf+16);tg,cw,cm=map(lambda x:x-8,ptr);assert [blocks[p][0] for p in (tg,cw,cm)]==[b'TGLP',b'CWDH',b'CMAP']
 cwidth,cheight,baseline,maxcw,ss,sheets,fmt,rows,cols,tw,th,tptr=struct.unpack_from('>4BI6HI',raw,tg+8);assert (cwidth,cheight,fmt,rows,cols,tw,th,ss)==(30,29,2,1,1,32,32,1024) and tptr+ss*sheets==cw and tg+blocks[tg][1]==cw
 lo,hi,nxt=struct.unpack_from('>HHI',raw,cw+8);assert lo==0 and hi==sheets-1 and nxt==0 and cw+blocks[cw][1]==cm
 metrics={gid:struct.unpack_from('>bBB',raw,cw+16+3*gid) for gid in range(sheets)}
 cmaps={p for p,v in blocks.items() if v[0]==b'CMAP'};seen=[];cmap={};p=cm
 while p>=0:
  assert p in cmaps and p not in seen,('CMAP nonterminal or cycle',hex(p));seen.append(p);n=blocks[p][1];lo,hi,kind=struct.unpack_from('>HHH',raw,p+8)
  if kind==0:pairs=[(c,struct.unpack_from('>H',raw,p+20)[0]+c-lo) for c in range(lo,hi+1)]
  elif kind==1:
   assert 20+2*(hi-lo+1)<=n;pairs=[(c,struct.unpack_from('>H',raw,p+20+2*(c-lo))[0]) for c in range(lo,hi+1)]
  else:
   assert kind==2;nmap=struct.unpack_from('>H',raw,p+20)[0];assert 22+4*nmap<=n;pairs=[struct.unpack_from('>HH',raw,p+22+4*i) for i in range(nmap)];assert [c for c,g in pairs]==sorted({c for c,g in pairs}) and all(lo<=c<=hi for c,g in pairs)
  for cp,gid in pairs:
   if gid!=65535:assert cp not in cmap and gid<sheets;cmap[cp]=gid
  nxt=struct.unpack_from('>I',raw,p+16)[0];p=nxt-8 if nxt else -1
 assert set(seen)==cmaps and struct.unpack_from('>I',raw,seen[-1]+16)[0]==0
 return blocks,seen,finf,tg,cw,tptr,ss,sheets,metrics,cmap

def verify(src,out):
 a,ac,af,at,aw,ap,ss,ns,am,acm=read(src);b,bc,bf,bt,bw,bp,bs,nt,bm,bcm=read(out);assert len(ac)==3 and len(bc)==4 and ns==165 and nt==171 and ss==bs==1024 and acm|dict(zip(range(0x8540,0x8546),range(165,171)))==bcm and len(acm)==165 and len(bcm)==171
 # Source header / relocated native blocks: all fields except explicitly changed length, count and offsets remain byte-exact.
 assert src[:8]==out[:8] and src[12:14]==out[12:14]
 A=bytearray(src[af:af+a[af][1]]);B=bytearray(out[bf:bf+b[bf][1]]);A[16:28]=B[16:28]=bytes(12);assert A==B
 A=bytearray(src[at:ap]);B=bytearray(out[bt:bp]);A[4:8]=B[4:8]=bytes(4);A[16:18]=B[16:18]=bytes(2);assert A==B
 A=bytearray(src[aw:aw+16]);B=bytearray(out[bw:bw+16]);A[4:8]=B[4:8]=bytes(4);A[10:12]=B[10:12]=bytes(2);assert A==B
 for x,y in zip(ac,bc):
  A=bytearray(src[x:x+a[x][1]]);B=bytearray(out[y:y+b[y][1]]);A[16:20]=B[16:20]=bytes(4);assert A==B
 assert all(bm[gid]==m for gid,m in am.items())
 doc=json.loads((BASE/'manifest.json').read_text(encoding='utf-8'))['font'];assert doc['source_sha256']==sha(src) and doc['cell']==[30,29];assert doc['rfnt_repair']['declared_blocks']==len(b)==7 and doc['rfnt_repair']['terminal_next']==0
 # Reconstruct exact corrected raw atlas from original + seven actual editable masks.
 tex=bytearray(src[ap:ap+ss*ns])+bytearray(ss*(nt-ns));gids=set()
 for r in doc['glyphs']:
  gid=r['gid'];assert gid not in gids;gids.add(gid);assert bm[gid]==tuple(r['metrics']);im=Image.open(BASE/r['file']);assert im.mode=='L' and im.size==(30,29)
  for y in range(29):
   for x in range(30):
    v=im.getpixel((x,y));assert v%17==0;px=x+1;py=y+1;addr=gid*ss+((py//4)*4+px//8)*32+(py%4)*8+px%8;tex[addr]=v
 assert gids==set(range(165,171))|{acm[ord('i')]} and tex==out[bp:bp+ss*nt]
 print('RFNT HATA 0: 7 physical declared blocks; 4 acyclic CMAP blocks, terminal zero; original non-target data and all 7 editable masks exact')
