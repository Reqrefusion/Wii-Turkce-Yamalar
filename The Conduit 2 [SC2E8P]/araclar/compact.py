"""Preserve unchanged original compressed prefix and emit only differing byte spans."""
from pathlib import Path
import struct,hashlib
import cikar,yama_uret as y

def common(a,b):
    lo=0;hi=min(len(a),len(b))
    while lo<hi:
        mid=(lo+hi+1)//2
        if a[:mid]==b[:mid]:lo=mid
        else:hi=mid-1
    return lo

def token_boundary(comp,limit):
    i=0;out=0
    while i<len(comp):
        x=comp[i]
        if x<0x40:n=x+1;consumed=1+n
        elif x<0x80:n=(x&63)+2;consumed=2
        else:n=(comp[i+1]&15)+2;consumed=2
        if out+n>limit:break
        out+=n;i+=consumed
    return i,out

def hybrid(oldraw,newraw,oldcomp):
    if oldraw==newraw:return oldcomp
    c=common(oldraw,newraw);pos,rawpos=token_boundary(oldcomp,c)
    result=oldcomp[:pos]+y.compress(newraw[rawpos:]) if rawpos<len(newraw) else oldcomp[:pos]
    assert cikar.decomp(result,0,len(newraw))==(newraw,len(result))
    return result

def build_prefix(source,baseline):
    with source.open("rb") as f:
        oldhdr=f.read(0x200);n,rn,c,rc=struct.unpack_from(">4I",oldhdr,0x84);oldc=f.read(c);oldrc=f.read(rc)
    oldraw,z=cikar.decomp(oldc,0,n);oldrel,z=cikar.decomp(oldrc,0,rn)
    n,rn,c,rc=struct.unpack_from(">4I",baseline,0x84);newc=baseline[0x200:0x200+c];newrc=baseline[0x200+c:0x200+c+rc]
    newraw,z=cikar.decomp(newc,0,n);newrel,z=cikar.decomp(newrc,0,rn)
    hc=hybrid(oldraw,newraw,oldc);hr=hybrid(oldrel,newrel,oldrc)
    limit=struct.unpack_from(">I",baseline,0x1fc)[0]*2048
    # Prefer the original-token hybrid since it allows compact byte overlays.
    combos=[(hc,hr),(hc,newrc),(newc,hr),(newc,newrc)]
    chosen=next((a for a in combos if 0x200+len(a[0])+len(a[1])<=limit),None)
    assert chosen
    comp,rel=chosen
    out=bytearray(baseline[:0x200]);struct.pack_into(">II",out,0x8c,len(comp),len(rel));out+=comp+rel
    out+=b"\0"*(len(baseline)-len(out))
    return bytes(out)

def spans(source,prefix):
    with source.open("rb") as f:orig=f.read(len(prefix))
    orig+=b"\0"*(len(prefix)-len(orig));out=[];start=None;end=None
    # Coarse scanning of equal blocks avoids per-byte large prefix loops.
    for i in range(0,len(prefix),4096):
        z=min(i+4096,len(prefix))
        if prefix[i:z]==orig[i:z]:
            if start is not None:out.append((start,end));start=end=None
            continue
        a=i
        while a<z and prefix[a]==orig[a]:a+=1
        a -= a % 4  # Include unchanged leading bytes for Riivolution.
        b=z
        while b>a and prefix[b-1]==orig[b-1]:b-=1
        if start is not None and a-end<=512:end=b
        else:
            if start is not None:out.append((start,end))
            start,end=a,b
    if start is not None:out.append((start,end))
    # If new file needs extension, include exact final padded byte even if zero.
    if len(prefix)>source.stat().st_size:
        if out and out[-1][1]>=source.stat().st_size:out[-1]=(out[-1][0],len(prefix))
        else:out.append((source.stat().st_size,len(prefix)))
    return [(a,prefix[a:b]) for a,b in out]


def release_existing(source,baseline_target,target):
    import json,xml.etree.ElementTree as ET
    m=json.loads((baseline_target.parent/'manifest.json').read_text(encoding='utf8'))
    tree=ET.parse(baseline_target/'SC2E8P.xml'); root=tree.getroot(); root.find('id').set('version','0'); patch=root.find('patch'); entries={e.get('disc').lstrip('/'):e for e in patch.findall('file')}
    for e in list(patch):patch.remove(e)
    total=0
    for a in m['archives']:
        f=source/a['name']; b=(baseline_target/a['file']).read_bytes(); assert y.sha(b)==a['patch']
        prefix=build_prefix(f,b); parts=[]
        for index,(off,data) in enumerate(spans(f,prefix)):
            rel=f"SC2E8P/files/{f.name}.part{index:03d}";resize=off+len(data)>f.stat().st_size
            rec=dict(file=rel,offset=off,length=len(data),sha=y.sha(data),resize=resize);parts.append(rec)
            y.atomic(target/rel,data);total+=len(data)
            ET.SubElement(patch,'file',dict(disc=entries[a['name']].get('disc'),external=rel,offset=hex(off),length=hex(len(data)),resize='true' if resize else 'false'))
        a.pop('file');a.update(parts=parts,patch=y.sha(prefix),patch_length=len(prefix))
        if len(parts)==0:raise ValueError(a['name']+' empty overlay')
        if m['archives'].index(a)%20==0:print('compact',m['archives'].index(a)+1,total,flush=True)
    m['bytes']=total
    ET.indent(root); y.atomic(target/'SC2E8P.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True));y.atomic(target.parent/'manifest.json',json.dumps(m,ensure_ascii=False,indent=2).encode('utf8'))
    print('compact complete',len(m['archives']),total,flush=True)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=cikar.SOURCE);ap.add_argument('--baseline',type=Path,default=cikar.GAME/'yama/riivolution');ap.add_argument('--target',type=Path,default=cikar.GAME/'calisma/compact/riivolution');a=ap.parse_args();release_existing(a.source,a.baseline,a.target)
