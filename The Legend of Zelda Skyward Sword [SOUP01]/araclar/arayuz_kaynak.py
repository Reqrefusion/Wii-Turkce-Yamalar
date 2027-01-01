"""Skyward Sword PAL ek arayüz girdilerini eksikse özgün diskten çıkarır."""
from pathlib import Path
import tempfile
import subprocess
import hashlib

def ensure(y):
    import klavye_etiket as kb
    target = y.K.parents[3]/'arayuz'
    items = []
    if len(list((target/'files/EU/Layout').glob('*.arc'))) != 46:
        items.append('files/EU/Layout/*')
    if not (target/'files/SKB/sofkeybd.arc').exists():
        items.append('files/SKB/sofkeybd.arc')
    if not (target/'d_SoftwareKeyboardNP.rel').exists():
        items.append('files/rels.arc')
    if not items:
        return
    if not y.WBFS.is_file():
        raise FileNotFoundError(f'Gerekli arayüz kaynağı yok: {items}. Disk: {y.WBFS}')
    target.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=target) as tmp:
        dest = Path(tmp)/'data'
        subprocess.run([str(y.WIT),'extract',str(y.WBFS),'--dest',str(dest),'--psel','DATA',
                        *[arg for path in items for arg in ('--files','+/'+path)]],check=True)
        for src in dest.rglob('*.arc'):
            if src.name == 'rels.arc':
                with src.open('rb') as fp:
                    fp.seek(kb.BASE)
                    module = fp.read(374980)
                if hashlib.sha256(module).hexdigest()!=kb.HASH:
                    raise ValueError('Uyumsuz klavye modülü')
                with (target/'d_SoftwareKeyboardNP.rel').open('xb') as fp:
                    fp.write(module)
            else:
                dst = target/src.relative_to(dest)
                if not dst.exists():
                    dst.parent.mkdir(exist_ok=True,parents=True)
                    with dst.open('xb') as fp:
                        fp.write(src.read_bytes())
