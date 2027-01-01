"""Append source-guarded UI-only GFX payloads after the previous verified Data.dat tail."""
import hashlib,json,mmap,struct,tempfile,os
from pathlib import Path
import xml.etree.ElementTree as ET
from format import SOURCE,index,asset,GAME
from yama_uret import assetpack
from gfx_ui_codec import load,patch,sha
from gfx_ui_dogrula import recover_base,MF,BASE,F,verify
def atom(p,data):
    if p.exists() and p.read_bytes()==data:return
    with tempfile.NamedTemporaryFile(dir=p.parent,prefix='gfxui-',suffix='.tmp',delete=False) as f:
        f.write(data);tmp=Path(f.name)
    try:os.replace(tmp,p)
    finally:tmp.unlink(missing_ok=True)
def apply():
    oldidx,oldtail,m=recover_base();rows=load()
    names={n for n,i in rows};ni=bytearray(oldidx);nt=bytearray(oldtail);manifest=[]
    orig=(SOURCE/'Data.pak').read_bytes();assert sha(orig)==m['source_index']
    prev={r[0]:r for r in index(oldidx)}
    with (SOURCE/'Data.dat').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        assert sha(d)==m['source_dat']
        for r in index(orig):
            name=r[0]
            if name not in names:continue
            assert r[1]=='Flash_Resource'
            p=prev[name];o=p[2]
            if o>=m['base']:
                q=list(p);q[2]-=m['base'];raw=asset(oldtail,q)[0][1]
            else:raw=asset(d,p)[0][1]
            new,count=patch(raw,name,rows);assert count>0
            # Preserve the source XML and other fields, replace only the native GFX binary.
            blob=assetpack(d,r,new);off=m['base']+len(nt)
            struct.pack_into('<I',ni,r[-1],off);nt+=blob
            manifest.append(dict(name=name,prior_offset=o,index_offset=r[-1],offset=off,size=len(blob),prior_binary=sha(raw),binary=sha(new),labels=count))
    assert len(manifest)==len(names) and sum(x['labels'] for x in manifest)==len(rows)
    ni,nt=bytes(ni),bytes(nt)
    record=dict(base_manifest_sha=sha(BASE.read_bytes()),base_index_sha=sha(oldidx),base_tail_sha=sha(oldtail),base_tail_size=len(oldtail),index_sha=sha(ni),tail_sha=sha(nt),labels=len(rows),assets=manifest)
    import gfx_static
    rr=gfx_static.row();source=next(r for r in index(orig) if r[0]==rr['asset'])
    previous=next(r for r in index(ni) if r[0]==rr['asset'])
    q=list(previous);q[2]-=m['base'];raw=asset(nt,q)[0][1]
    patched=gfx_static.patch(raw,rr)
    with (SOURCE/'Data.dat').open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as d:
        blob=assetpack(d,source,patched)
    final_i=bytearray(ni);off=m['base']+len(nt)
    struct.pack_into('<I',final_i,previous[-1],off)
    record['static']=dict(name=rr['asset'],prior_offset=previous[2],index_offset=previous[-1],offset=off,size=len(blob),prior_binary=sha(raw),binary=sha(patched),index_sha=sha(final_i),tail_sha=sha(nt+blob),prior_tail_size=len(nt))
    ni,nt=bytes(final_i),nt+blob
    xml=GAME/'yama/riivolution/SRXE52.xml';root=ET.parse(xml).getroot();node=next(e for e in root.findall('.//file') if e.get('disc')=='/Data.dat')
    assert int(node.get('offset'),16)==m['base'];node.set('length',hex(len(nt)))
    ET.indent(root);xd=b'<?xml version="1.0" encoding="utf-8"?>\n'+ET.tostring(root,encoding='utf-8')+b'\n'
    atom(F/'Data.pak',ni);atom(F/'Data.dat.tail',nt);atom(xml,xd);atom(MF,(json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    verify()
    print('Previous tail',len(oldtail),'new tail',len(nt),'append',len(nt)-len(oldtail),'index SHA',sha(ni),'tail SHA',sha(nt))
if __name__=='__main__':apply()
