"""Regenerate the four native HUD-only additions against the current verified manifest.
Full regeneration through yama_uret.py uses the same patch_pt hook."""
import hashlib,json
from pathlib import Path
from format import GAME,SOURCE,unpack,chunks,repack
from ui_hold import FILES,patch_pt
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    manifest=GAME/'yama/manifest.json';data=json.loads(manifest.read_text(encoding='utf-8'))
    root=GAME/'yama/riivolution/R3RP8P/files'
    pending=[]
    for path in sorted(FILES):
        full='Resource/SumoToolResources/'+path
        r=next(r for r in data['files'] if r['path']==full)
        out=root/full;old=out.read_bytes()
        assert sha(old)==r['output'] and sha((SOURCE/path).read_bytes())==r['source']
        blocks=unpack(old);changed=[]
        for block in blocks:
            bb=[]
            for m,o,d in chunks(block):
                bb.append(patch_pt(path,d) if m==b'PTEX' else d)
            changed.append(b''.join(bb))
        now=repack(old,changed);assert now!=old
        pending.append((out,now,r));print(path,len(old),'->',len(now))
    for out,now,r in pending:
        q=out.with_suffix('.tmp');q.write_bytes(now);q.replace(out)
        r['output']=sha(now);r['size']=len(now)
    manifest.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
