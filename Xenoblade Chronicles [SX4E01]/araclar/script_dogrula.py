"""Independent source and output verification for fixed-size SB script replacement."""
import struct,re,csv,collections,hashlib
from pathlib import Path
from script_codec import ROOT,SOURCE,TARGET,translations,signature
def parse(d):
 # Independent parse via a direct sector scan. Decode unsigned BE32 words
 # with a byte shift/carry rather than calling builder rotate.
 starts=[i for i in range(0,len(d),2048) if d[i:i+4]==b'SB  ']
 assert len(d)%2048==0 and starts[0]==0
 for x,e in zip(starts,starts[1:]+[len(d)]):
  z=x+int.from_bytes(d[x+24:x+28],'big')
  end=x+int.from_bytes(d[x+28:x+32],'big')
  head,n,w=struct.unpack_from('>III',d,z)
  assert head==12 and w in (2,4)
  a=z+head+n*w
  b=d[a:end];p=bytearray(b)
  for j in range(0,len(b)-3,4):
   q=b[j:j+4]
   p[j:j+4]=bytes((q[k]>>2)|((q[k-1]&3)<<6) for k in range(4))
  offs=[int.from_bytes(d[z+head+i*w:z+head+(i+1)*w],'big')-n*w for i in range(n)]
  assert sorted(offs)==offs and (not offs or offs[0]==0)
  entries=[]
  for j,at in enumerate(offs):
   lim=offs[j+1] if j+1<n else len(p)
   assert 0<=at<lim<=len(p)
   raw=bytes(p[at:lim]);null=raw.index(b'\0')
   assert not any(raw[null+1:])
   entries.append((at,lim,raw[:null]))
  yield x,e,a,end,entries
def verify_script(root,source,outputs):
 d=(source/TARGET).read_bytes();q=outputs[TARGET];assert len(q)==len(d)
 tr=translations(root,source)
 a=list(parse(d));b=list(parse(q));assert len(a)==len(b)==670
 unique=set();changed=0;entries=0;blocks=0;cursor=0
 for old,new in zip(a,b):
  x,e,p,z,orig=old
  assert old[:4]==new[:4] and len(orig)==len(new[4])
  assert d[cursor:p]==q[cursor:p],hex(x)
  ch=0
  for before,after in zip(orig,new[4]):
   assert before[:2]==after[:2]
   raw=before[2];out=after[2];entries+=1
   try:s=raw.decode('utf8')
   except UnicodeDecodeError:s=None
   if s in tr:
    t=tr[s];assert out==t.encode('utf8') and len(out)<=len(raw) and signature(s)==signature(t)
    changed+=1;ch+=1;unique.add(s)
   else:assert raw==out,(hex(x),before[:2])
  if not ch:assert d[p:z]==q[p:z]
  else:blocks+=1
  cursor=z
 assert d[cursor:]==q[cursor:] and len(unique)==len(tr)
 return dict(blocks=len(a),entries=entries,changed_blocks=blocks,changed_uses=changed,changed_unique=len(unique),bytes=len(q),sha256=hashlib.sha256(q).hexdigest())
if __name__=='__main__':
 from script_codec import build_script
 print('SCRIPT HATA 0',verify_script(ROOT,SOURCE,build_script(ROOT,SOURCE)))
