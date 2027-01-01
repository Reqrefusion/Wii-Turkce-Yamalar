"""Independent standalone font, English HOME message and native TPL verification."""
import csv,io,hashlib,struct
from home_extra import ROOT,SOURCE,HASHES,cmap_correct,decode,render,strings,labels
import brfnt_tr as gfx
def archive(b):
 assert b[:4]==bytes.fromhex('55aa382d');root=struct.unpack_from('>I',b,4)[0];count=struct.unpack_from('>I',b,root+8)[0];pool=root+12*count
 stack=[(count,'')];out={}
 for i in range(1,count):
  while i>=stack[-1][0]:stack.pop()
  t,o,n=struct.unpack_from('>III',b,root+i*12);pos=pool+(t&0xffffff);name=b[pos:b.index(0,pos)].decode('ascii');path=stack[-1][1]+'/'+name
  if t>>24:stack.append((n,path));continue
  assert o+n<=len(b) and path not in out;out[path]=b[o:o+n]
 return out

def table(b):
 assert b[:2] in (b'\xfe\xff',b'\xff\xfe');return list(csv.reader(io.StringIO(b.decode('utf-16'),newline=''),delimiter='\t'))
def verify(base):
 stats={'prompts':0,'labels':0,'home_glyphs':0,'eu_glyphs':0,'type1_glyphs':0};spec=strings();graphics={r['member']:r for r in labels()}
 for path,digest in HASHES.items():
  a=(SOURCE/path).read_bytes();b=(base/path).read_bytes();assert hashlib.sha256(a).hexdigest()==digest and a!=b
  if path.endswith('.csv'):
   assert a[:2]==b[:2];rr=[r for r in spec if r['path']==path];old,new=table(a),table(b);assert len(old)==len(new)==len(rr)==4
   for i,(x,y,r) in enumerate(zip(old,new,rr)):
    assert str(i)==r['idx'] and x[1]==r['EN'] and y==x[:1]+[r['TR']]+x[2:];stats['prompts']+=1
  elif path.endswith('.arc'):
   old,new=archive(a),archive(b);assert old.keys()==new.keys();seen=set()
   for k,v in old.items():
    z=new[k];n=k.rsplit('/',1)[-1]
    if n in graphics:
     r=graphics[n];assert hashlib.sha256(v).hexdigest()==r['sha'] and len(v)==len(z) and v[:64]==z[:64] and z==render(v,r['TR']) and z!=v;seen.add(n);stats['labels']+=1
    elif v[:4]==b'RFNT':
     ca,_=cmap_correct(v);cb,_=cmap_correct(z);fa,fb=gfx.Font(v),gfx.Font(z);fa.cmap=ca;fb.cmap=cb;assert all(cb[c]==g for c,g in ca.items())
     required={ord(c) for r in spec for c in r['TR'] if c not in '\r\n'};assert required<=set(cb)
     assert all(fa.matris(g)==fb.matris(g) and fa.metrik(g)==fb.metrik(g) for g in ca.values())
     assert all(any(map(any,fb.matris(g))) for c,g in cb.items() if c not in ca);stats['home_glyphs']+=len(cb)-len(ca)
    else:assert v==z,k
   assert seen==graphics.keys()
  else:
   fa,fb=gfx.Font(a),gfx.Font(b);assert len(fb.cmap)-len(fa.cmap)==6 and set(map(ord,'ğĞıİşŞçÇöÖüÜ'))<=set(fb.cmap)
   assert all(fb.cmap[c]==gid and fa.metrik(gid)==fb.metrik(gid) and gfx.glyph_planes(fa,gid)==gfx.glyph_planes(fb,gid) for c,gid in fa.cmap.items())
   added={g for c,g in fb.cmap.items() if c not in fa.cmap};assert len(added)==6 and all(any(map(any,fb.matris(g))) for g in added)
   if path=='WiiFontEU.brfnt':
    assert len(fa.cmap)==189 and len(fb.cmap)==195 and fb.tex[:len(fa.tex)]==fa.tex and fb.sheets==fa.sheets+1;stats['eu_glyphs']=6
   else:
    assert len(fa.cmap)==7361 and len(fb.cmap)==7367 and fb.sheets==fa.sheets==69 and len(fb.tex)==len(fa.tex)
    # Independent I4 tiled copy: changes only six unused native glyph cells.
    allowed={}
    for gid in added:
     sheet,x0,y0=fb.hucre(gid)
     for y in range(y0,y0+fb.ch):
      for x in range(x0,x0+fb.cw):
       off=sheet*fb.sheet_size+((y//8)*(fb.tw//8)+x//8)*32+(y%8)*4+(x%8)//2
       allowed[off]=allowed.get(off,0)|(15 if x%2 else 240)
    assert all(((v^w)&~allowed.get(i,0))==0 for i,(v,w) in enumerate(zip(fa.tex,fb.tex)));stats['type1_glyphs']=6
 assert stats=={'prompts':8,'labels':14,'home_glyphs':4,'eu_glyphs':6,'type1_glyphs':6};print('EXTRA HOME/EU HATA 0',stats);return stats
if __name__=='__main__':verify(ROOT/'yama/riivolution/SJDX41/files')
