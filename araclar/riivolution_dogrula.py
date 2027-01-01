#!/usr/bin/env python3
"""Read-only repository-wide Riivolution preflight, not a runtime test.

Checks case-exact disk FST paths from the recorded WIT lists, native external paths,
physical file existence, sparse lengths and non-overlapping offsets. --git additionally
compares indexed blob size to existing native payload size (not full content hashing);
payloads listed in buyuk-dosyalar/manifest.json are hosted on GitHub Releases, checked
against the manifest size, and not required in the Git index.
Per-game independent source/data validators remain required.
"""
from pathlib import Path
import argparse, collections, json, subprocess, xml.etree.ElementTree as ET
from riivolution_xml import disk_envanteri
ROOT=Path(__file__).resolve().parent.parent

def integer(s):
    try:return int(s,0)
    except ValueError:return int(s)

def git(*args,input=None):
    return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,input=input)

def oyun_kimligi(stem):
    """`SOUP01_sistem` gibi ek XML'ler ana oyunun disk envanterini kullanır."""
    return stem.split('_',1)[0]

def oyun_klasoru_mu(external,oyun):
    """Dış yol `ID6/...` ya da `ID6_ek/...` klasörünün içinde olmalı."""
    klasor,ayrac,_=external.lstrip('/').partition('/')
    return bool(ayrac) and oyun_kimligi(klasor)==oyun

def yayin_dosyalari():
    try:
        data=json.loads((ROOT/'buyuk-dosyalar/manifest.json').read_text(encoding='utf8'))
        return {d['yol']:{**d,'boyut':int(d['boyut'])} for d in data['dosyalar']}
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise SystemExit(f'HATA: büyük dosya manifesti okunamadı: {exc}')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--game',action='append',default=[]);ap.add_argument('--git',action='store_true',help='also compare tracked native payload size against Git index');args=ap.parse_args()
    problems=[];refs=set();counts=collections.Counter();yayin=yayin_dosyalari()
    found=set()
    for xml in sorted(ROOT.glob('*/yama/riivolution/*.xml')):
        id6=xml.stem;oyun=oyun_kimligi(id6)
        if args.game and id6 not in args.game and oyun not in args.game: continue
        if id6 in found:problems.append((id6,'duplicate XML'))
        found.update((id6,oyun))
        try:
            env=disk_envanteri(oyun,ROOT);r=ET.parse(xml).getroot()
            allowed=set(env.values()); inv=ROOT/'raporlar/dosya-listeleri'/f'{oyun}.txt'
            for line in inv.read_text(encoding='utf-8-sig').splitlines():
                line=line.strip()
                for prefix in ('DATA/sys/','./sys/','sys/'):
                    if line.startswith(prefix) and not line.endswith('/'):
                        allowed.add('/sys/'+line[len(prefix):])
                        if line.endswith('/main.dol'):allowed.update(('main.dol','/main.dol','/sys/main.dol'))
            counts['XML']+=1
            for patch in r.iter('patch'):
                ranges=collections.defaultdict(list)
                for n in patch.findall('file'):
                    counts['disk']+=1;d=n.get('disc');e=n.get('external');where=(id6,d,e)
                    if d not in allowed:problems.append((*where,'FST path absent or incorrect case'))
                    if not e or not oyun_klasoru_mu(e,oyun):
                        problems.append((*where,'external path not game-local'));continue
                    f=(xml.parent/e.lstrip('/')).resolve()
                    klasor=(xml.parent/e.lstrip('/').split('/',1)[0]).resolve()
                    if not f.is_relative_to(klasor) or not f.is_file():
                        problems.append((*where,'external missing or outside game-local dir'));continue
                    rel=f.relative_to(ROOT).as_posix();refs.add(rel);rec=yayin.get(rel)
                    if rec is not None and f.stat().st_size!=rec['boyut']:
                        problems.append((*where,'GitHub Releases dosya boyutu manifest ile uyuşmuyor'))
                    off,length=n.get('offset'),n.get('length')
                    if (off is None)!=(length is None):problems.append((*where,'partial sparse attributes'))
                    elif length is not None:
                        o,z=integer(off),integer(length)
                        if o%4:problems.append((*where, f'hizasız başlangıç {o:#x}, Dolphin {o & ~3:#x} uygular'))
                        if o<0 or z<=0 or f.stat().st_size!=z:problems.append((*where,'sparse size or offset invalid'))
                        ranges[d].append((o,o+z))
                for d,rr in ranges.items():
                    rr.sort()
                    if any(a[1]>b[0] for a,b in zip(rr,rr[1:])):problems.append((id6,d,'overlap in same patch'))
            counts['RAM']+=len(list(r.iter('memory')))
        except Exception as exc:problems.append((id6,str(exc)))
    for missing in sorted(set(args.game)-found):
        problems.append((missing,'XML bulunamadı'))
    if not found and not args.game:problems.append(('XML bulunamadı',))
    if args.git:
        entries=[]
        for row in git('ls-files','-s','-z').split(b'\0'):
            if not row:continue
            meta,path=row.split(b'\t',1);rel=path.decode('utf8');fields=meta.split()
            if rel in refs and fields[2]==b'0':entries.append((fields[1],rel))
        sizes=git('cat-file','--batch-check=%(objectname) %(objectsize)',input=b'\n'.join(z for z,_ in entries)+b'\n').splitlines() if entries else []
        seen=set()
        for (_,rel),line in zip(entries,sizes):
            seen.add(rel)
            if int(line.split()[1])!=(ROOT/rel).stat().st_size:problems.append((rel,'index/working native size mismatch, check staged change or EOL conversion'))
        for rel in sorted(refs-seen-set(yayin)):problems.append((rel,'native output not in index'))
    for problem in problems:print('HATA',*problem)
    print(f"{dict(counts)}; {len(refs)} distinct native files; HATA {len(problems)}")
    return bool(problems)

if __name__=='__main__':raise SystemExit(main())
