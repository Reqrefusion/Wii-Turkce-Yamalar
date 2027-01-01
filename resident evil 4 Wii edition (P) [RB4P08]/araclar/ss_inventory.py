"""Fixed TPL pixels in the already rebuilt SS text archives. No extra disc directives."""
import csv,struct
import ss_raster as S
TARGETS={('ss_cmmn.dat',2):12,('ss_item.dat',1):2}

def rows(root):
 rr=list(csv.DictReader((root/'ceviri/ss_inventory.csv').open(encoding='utf-8-sig',newline='')))
 assert len(rr)==14 and set((r['file'],int(r['member'])) for r in rr)==set(TARGETS)
 return rr

def build(Y,kay,root):
 rr=rows(root);outputs={}
 for (name,member),count in TARGETS.items():
  original=(kay/'files/SS/eng'/name).read_bytes();path=Y.HEDEF_FILES/'SS/eng'/name;current=path.read_bytes();out=bytearray(current)
  n0,t0,r0=Y.dat_coz(original);n1,t1,r1=Y.dat_coz(current);assert n0==n1 and t0==t1 and r0[member]==r1[member]
  selected=[r for r in rr if r['file']==name and int(r['member'])==member];assert len(selected)==count;spans=[]
  for r in selected:
   assert S.sha(original)==r['source_sha256'];t=S.parse(original,member,int(r['tpl_offset'],16));u=S.parse(current,member,int(r['tpl_offset'],16))
   assert all(t[k]==int(r[k]) for k in ('w','h','fmt','absolute','length')) and S.sha(t['header'])==r['header_sha256'] and S.sha(t['payload'])==r['payload_sha256']
   assert t['header']==u['header'] and t['payload']==u['payload'] and t['length']==u['length'];data=S.render(t,r['TR'],r['style']);assert len(data)==u['length'] and data!=u['payload']
   start=u['absolute'];end=start+len(data);spans.append((start,end));out[start:end]=data
  for a,b in zip(sorted(spans),sorted(spans)[1:]):assert a[1]<=b[0]
  assert len(out)==len(current);outputs[path]=bytes(out)
 for path,b in outputs.items():path.write_bytes(b)
 print('Inventory raster:',len(rr),'labels inside two existing whole DAT replacements')
