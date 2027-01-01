from pathlib import Path
import argparse,csv,hashlib,re,sys,collections
p=Path(__file__).resolve().parent.parent if '__file__' in globals() and __file__!='<stdin>' else next(x for x in Path.home().glob('Documents/GitHub/Wii-*/*') if 'SB4P01' in x.name)
source=Path.home()/'AppData/Local/Temp/opencode/wii/SB4P01/kaynak/files/LocalizeData'
dest=p/'yama/riivolution/SB4P01/files'
h=lambda x:hashlib.sha256(x).hexdigest()
def u16(b,p):return int.from_bytes(b[p:p+2],'big')
def u32(b,p):return int.from_bytes(b[p:p+4],'big')
def yaz(b):
 if b[:4]!=b'Yaz0':return b
 size=u32(b,4);out=bytearray();i=16
 while len(out)<size:
  flags=b[i];i+=1
  for bit in range(7,-1,-1):
   if len(out)==size:break
   if flags>>bit&1:out.append(b[i]);i+=1
   else:
    a,c=b[i:i+2];i+=2
    n=a>>4
    if n:n+=2
    else:n=b[i]+18;i+=1
    d=((a&15)<<8)+c+1
    assert d<=len(out) and len(out)+n<=size
    for _ in range(n):out.append(out[-d])
 return bytes(out)
def arc(b):
 b=yaz(b);assert b[:4]==b'RARC' and u32(b,4)==len(b)
 data=32+u32(b,12);assert u32(b,16)==len(b)-data
 entries=32+u32(b,44);strings=32+u32(b,52);out={};meta=[]
 for i in range(u32(b,40)):
  e=entries+i*20
  n=strings+u16(b,e+6);name=b[n:b.index(b'\0',n)].decode('latin1')
  if u16(b,e)==65535:meta.append((name,b[e:e+20]));continue
  off,sz=u32(b,e+8),u32(b,e+12)
  assert data+off+sz<=len(b) and name not in out
  out[name]=b[data+off:data+off+sz]
  meta.append((name,b[e:e+8],b[e+16:e+20]))
 return out,meta
def msbt(b):
 assert b[:10]==b'MsgStdBn\xfe\xff' and b[12]==1 and u32(b,18)==len(b)
 pos=32;meta=[b[:18]+b[22:32]];txt=None
 for _ in range(u16(b,14)):
  size=u32(b,pos+4);end=pos+16+size;aligned=(end+15)//16*16
  assert end<=len(b)
  if b[pos:pos+4]==b'TXT2':txt=b[pos+16:end]
  else:meta.append(b[pos:aligned])
  pos=aligned
 assert pos==len(b) and txt is not None
 n=u32(txt,0);offs=[u32(txt,4+4*i) for i in range(n)]+[len(txt)]
 assert offs==sorted(offs) and offs[0]>=4+4*n
 vals=[];controls=[]
 for i in range(n):
  start=offs[i];end=offs[i+1];q=start;esc=[]
  while True:
   assert q+2<=end
   v=u16(txt,q)
   if v==0:break
   if v==0xE:
    ln=8+u16(txt,q+6);assert q+ln<=end
    esc.append(txt[q:q+ln]);q+=ln
   elif v==0xF:
    assert q+6<=end;esc.append(txt[q:q+6]);q+=6
   else:q+=2
  assert q+2==end
  vals.append(txt[start:end]);controls.append(esc)
 return vals,meta,controls
tok=re.compile(r'⟦MSBT:([0-9A-F]+)⟧')
def expect(s):
 pos=0;out=bytearray()
 for m in tok.finditer(s):
  out+=s[pos:m.start()].replace('\\n','\n').replace('\\r','\r').encode('utf-16-be')
  out+=bytes.fromhex('00'+m[1]);pos=m.end()
 out+=s[pos:].replace('\\n','\n').replace('\\r','\r').encode('utf-16-be')
 return bytes(out)+b'\0\0'
def font(b):
 assert b[:4]==b'RFNT' and u32(b,8)==len(b)
 i=u16(b,12);blocks={};cm={};scans=[]
 for _ in range(u16(b,14)):
  tag=b[i:i+4];size=u32(b,i+4);assert size>=8 and i+size<=len(b)
  if tag==b'CMAP':
   lo,hi,method=u16(b,i+8),u16(b,i+10),u16(b,i+12)
   if method==0:
    start=u16(b,i+20);pairs=[(c,start+c-lo) for c in range(lo,hi+1)]
   elif method==1:
    pairs=[(c,u16(b,i+20+2*(c-lo))) for c in range(lo,hi+1)]
   elif method==2:
    n=u16(b,i+20);assert 22+4*n<=size
    pairs=[(u16(b,i+22+4*j),u16(b,i+24+4*j)) for j in range(n)]
    assert pairs==sorted(pairs) and len({c for c,g in pairs})==len(pairs)
    scans.append(n)
   else:raise AssertionError(method)
   for c,g in pairs:
    assert lo<=c<=hi
    if g!=65535:cm[c]=g
  else:blocks[tag]=i
  i+=size
 assert i==len(b)
 t=blocks[b'TGLP'];cw,ch=b[t+8:t+10];ss=u32(b,t+12)
 sheets,fmt,cols,rows,tw,th=[u16(b,t+x) for x in range(16,28,2)]
 assert fmt==0;ptr=u32(b,t+28);assert ptr+ss*sheets<=len(b)
 w=blocks[b'CWDH'];first,last=u16(b,w+8),u16(b,w+10)
 assert all(first<=g<=last and g<cols*rows*sheets for g in cm.values())
 def glyph(g):
  sh,rem=divmod(g,cols*rows);col,row=rem%cols,rem//cols
  ox,oy=1+col*(cw+1),1+row*(ch+1)
  pixels=[]
  for y in range(oy,oy+ch):
   for x in range(ox,ox+cw):
    a=ptr+sh*ss+((y//8)*(tw//8)+x//8)*32+(y%8)*4+(x%8)//2
    px=b[a];pixels.append(px&15 if x%2 else px>>4)
  return b[w+16+(g-first)*3:w+19+(g-first)*3],tuple(pixels)
 return cm,glyph,scans
def validate(root):
 rows=list(csv.DictReader((p/'ceviri/msbt_tr.csv').open(encoding='utf-8-sig',newline='')))
 idx=collections.defaultdict(dict)
 for r in rows:
  key=(r['ARC'],r['MSBT']);i=int(r['IDX']);assert i not in idx[key]
  assert tok.findall(r['EN'])==tok.findall(r['TR'])
  idx[key][i]=r
 required={ord(c) for r in rows for c in tok.sub('',r['TR']) if c not in '\r\n'}
 required.update(range(32,127));required.update(map(ord,'çÇğĞıİöÖşŞüÜ'))
 eng={};tot=0;ctrl=0;archives=0;fonts=0;msbts=0;nempty=0
 for path in sorted((source/'EuEnglish'/'MessageData').glob('*.arc')):
  a,_=arc(path.read_bytes())
  for n,b in a.items():
   if n.endswith('.msbt'):
    key=path.name,n;v,meta,esc=msbt(b);eng[key]=(v,meta,esc)
    assert len(v)==len(idx[key])
    for i,raw in enumerate(v):assert raw==expect(idx[key][i]['EN']),(key,i)
 for loc in ('EuEnglish','EuFrench','EuGerman','EuItalian','EuSpanish','EuDutch'):
  for path in sorted((source/loc/'MessageData').glob('*.arc')):
   target=root/loc/'MessageData'/path.name
   if not target.exists():
    a,_=arc(path.read_bytes());assert not any(n.endswith('.msbt') for n in a);continue
   a,am=arc(path.read_bytes());b,bm=arc(target.read_bytes())
   assert a.keys()==b.keys() and am==bm
   archives+=1
   for n,v in a.items():
    if not n.endswith('.msbt'):assert v==b[n];continue
    key=path.name,n;sv,sm,se=msbt(v);ov,om,oe=msbt(b[n]);ev,em,ee=eng[key]
    assert sm==om==em and len(sv)==len(ov)==len(ev)
    if not ev:assert v==b[n];nempty+=1
    for i,raw in enumerate(ov):
     assert raw==expect(idx[key][i]['TR']),(loc,key,i)
     assert oe[i]==ee[i]
     ctrl+=len(oe[i]);tot+=1
    msbts+=1
  f=source/loc/'LayoutData/Font.arc';t=root/loc/'LayoutData/Font.arc'
  a,am=arc(f.read_bytes());b,bm=arc(t.read_bytes());assert a.keys()==b.keys() and am==bm
  for n,d in a.items():
   if n!='MessageFont26.brfnt':assert d==b[n]
  n='MessageFont26.brfnt';old,og,os=font(a[n]);new,ng,ns=font(b[n])
  required.update(c for c in old if 0xE000<=c<=0xF8FF)
  assert required<=set(new) and os==ns
  added=set(new)-set(old);removed=set(old)-set(new)
  assert not required.intersection(removed)
  for c in required&set(old):assert old[c]==new[c] and og(old[c])==ng(new[c]),(loc,chr(c))
  for c in map(ord,'ğĞıİşŞ'):
   assert any(ng(new[c])[1])
   if c not in old:assert ng(new[c])!=og(old[ord({'ğ':'g','Ğ':'G','ı':'i','İ':'I','ş':'s','Ş':'S'}[chr(c)])])
  print(loc,'font',len(old),'->',len(new),'added',sorted(map(chr,added)),'removed',sorted(map(chr,removed)),'scan counts',ns)
  fonts+=1
 print('validated',archives,msbts,tot,'controls',ctrl,'empty MSBT',nempty,'fonts',fonts)
 print('aggregate sha256',h(b''.join(str(x.relative_to(root)).replace('\\','/').encode()+b'\0'+x.read_bytes() for x in sorted(root.rglob('*.arc')))))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,default=dest);args=ap.parse_args();validate(args.output)
