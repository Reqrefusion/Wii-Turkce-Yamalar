"""Independently verify every localized graphical HUD/training sprite and untouched GVX bytes."""
import csv,hashlib
def sha(b):return hashlib.sha256(b).hexdigest()
def verify_gvx(root,source,manifest):
 table=root/'ceviri/gvx_labels.csv';m=manifest['gvx'];assert sha(table.read_bytes())==m['csv_sha256']
 rows=list(csv.DictReader(table.open(encoding='utf-8')));assert set(m['files'])=={r['file'] for r in rows}
 for file,entry in m['files'].items():
  p='spr/'+file;b=(source/'files'/p).read_bytes();out=(root/'yama/riivolution/RGSP8P/files'/p).read_bytes()
  assert len(b)==len(out)==entry['size'] and sha(b)==entry['source_sha256'] and sha(out)==entry['patched_sha256']
  read=lambda raw,o,k=4:int.from_bytes(raw[o:o+k],'big')
  n,idx,spritecount,sp=(read(b,o) for o in (0,4,8,12));base=idx+n*4
  allowed=set();seen=set();selected=[r for r in rows if r['file']==file]
  for row,record in zip(selected,entry['records'],strict=True):
   i,t,x,y,X,Y=map(lambda k:int(row[k]),('sprite','texture','x','y','X','Y'));assert i==record['sprite'] and row['TR']==record['TR'] and i not in seen and (len(row['EN'].splitlines())==len(row['TR'].splitlines()) or row['style'] in {'rank','rank_small','goldmulti','greenmulti','redtext','plainmulti','notavailable','whiteoutline','creamtext','outline_red','player1','player2','player3','player4','rank_badge','partyblue','partyred','tactical','circuit_on','circuit_off','anim_red','anim_blue','anim_green','anim_gold','outline_white','rot_rank'});seen.add(i)
   off=sp+i*32;assert read(b,off)==t and tuple(read(b,off+k,2) for k in (24,26,28,30))==(x,y,X,Y)
   for j in range(spritecount):
    if i==j:continue
    s=sp+j*32
    if read(b,s)!=t:continue
    u,v,U,V=(read(b,s+k,2) for k in (24,26,28,30));assert max(x,u)>=min(X,U) or max(y,v)>=min(Y,V)
   start=base+read(b,idx+4*t);assert b[start:start+4]==b'GCIX' and b[start+16:start+20]==b'GVRT' and b[start+27]==5
   w,h=read(b,start+28,2),read(b,start+30,2);assert 0<=x<X<=w and 0<=y<Y<=h
   regions=[]
   if row['style'].startswith('mixed@'):
    for part in row['style'][6:].split(';'):
     l,t0,r,b0,kind=part.split(',');l,t0,r,b0=map(int,(l,t0,r,b0));assert 0<=l<r<=X-x and 0<=t0<b0<=Y-y
     assert all(max(l,L)>=min(r,R) or max(t0,T)>=min(b0,B) for L,T,R,B in regions);regions.append((l,t0,r,b0))
    assert len(regions)==len(row['TR'].splitlines())
   before=bytearray();after=bytearray();ink=0
   for yy in range(y,Y):
    for xx in range(x,X):
     block=(yy//4)*(w//4)+xx//4;off=start+32+block*32+8*(yy%4)+2*(xx%4)
     assert off not in allowed;allowed.update((off,off+1));
     if regions and not any(l<=xx-x<r and t0<=yy-y<b0 for l,t0,r,b0 in regions):assert out[off:off+2]==b[off:off+2]
     if (row['style']=='bar_title' and yy-y>=20) or (row['style']=='rank_badge' and xx-x>=87) or (row['style'].startswith('credit_role_') and xx-x>=int(row['style'].rsplit('_',1)[1])):assert out[off:off+2]==b[off:off+2]
     before.extend(b[off:off+2]);after.extend(out[off:off+2]);v=read(out,off,2);ink+=bool(v&0x8000 or v&0x7000)
   assert before!=after and sha(before)==record['before_sha256'] and sha(after)==record['after_sha256'] and ink>12
  assert len(seen)==len(selected) and all(a==c or i in allowed for i,(a,c) in enumerate(zip(b,out)))
  print('GVX HATA 0:',file,len(seen),'localized native RGB5A3 sprite rectangles; all remaining bytes unchanged')
