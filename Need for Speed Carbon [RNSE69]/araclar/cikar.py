"""Extract RNSE69 EA language chunks from locally supplied archive (read-only)."""
import struct, csv, os, argparse, hashlib
from pathlib import Path

GAME=Path(__file__).resolve().parent.parent
SOURCE=(Path.home()/"AppData/Local")/"Temp/opencode/wii/RNSE69/kaynak/DATA/files/NFS"
LANGS=("ENGLISH","LABELS","FRENCH","GERMAN","ITALIAN","SPANISH")
KINDS=("GLOBAL","FRONTEND","INGAME")
ARCHIVE_SIZES=(873340928,828610560,836628480,965294080)
SOURCE_ZDIR_SHA="58e4c9ade8ac84896e5937bbbeb9b43ce974804a28378a0337c48ef3302ca36a"
def hash_name(name):
    v=0xffffffff
    for b in name.upper().encode("ascii"):
        v=(v*33+b)&0xffffffff
    return v
def directory(root):
    raw=(root/"ZDIR.BIN").read_bytes()
    if len(raw)%24: raise ValueError("ZDIR record size")
    rows=list(struct.iter_unpack("<6I",raw))
    # Other archives are not necessary for language/font/cache work; the
    # original ZDIR hash and known native FST sizes fix their bounds.
    if hashlib.sha256(raw).hexdigest()!=SOURCE_ZDIR_SHA:raise ValueError("unexpected source ZDIR")
    sizes=ARCHIVE_SIZES
    for i,size in enumerate(sizes):
        p=root/f"ZZDATA{i}.BIN"
        if p.exists() and p.stat().st_size!=size:raise ValueError(f"archive {i} size mismatch")
    if not (root/"ZZDATA2.BIN").is_file():raise ValueError("language archive ZZDATA2.BIN missing")
    if any(s%2048 for s in sizes): raise ValueError("archive sector alignment")
    for h,i,s,t,n,c in rows:
        if not (0<=i<4 and s*2048+n<=sizes[i] and t==s+sum(sizes[:i])//2048):
            raise ValueError(f"bad directory record {h:08x}")
    return rows
def entry(root,rows,name):
    matches=[v for v in rows if v[0]==hash_name(name)]
    if len(matches)!=1: raise ValueError(f"{name}: {len(matches)} entries")
    h,i,s,t,n,c=matches[0]
    with (root/f"ZZDATA{i}.BIN").open("rb") as f:
        f.seek(s*2048); raw=f.read(n)
    if len(raw)!=n: raise ValueError("short read")
    return raw
def chunks(raw):
    pos=0
    while pos<len(raw):
        if pos+8>len(raw): raise ValueError("short chunk header")
        tag,n=struct.unpack_from("<II",raw,pos)
        stop=pos+8+n
        if stop>len(raw): raise ValueError("chunk overrun")
        yield tag,raw[pos:stop]
        pos=stop
def parse_text(chunk):
    tag,n,count,rel,offset=struct.unpack_from("<5I",chunk)
    if tag!=0x39000 or n!=len(chunk)-8 or rel!=28 or offset!=28+8*count:
        raise ValueError("invalid language header")
    name=chunk[20:36].split(b"\0",1)[0].decode("ascii")
    base=8+offset
    found=[]
    for h,o in struct.iter_unpack("<II",chunk[36:base]):
        if base+o>=len(chunk): raise ValueError("string offset out of bounds")
        end=chunk.index(0,base+o)
        found.append((h,chunk[base+o:end].decode("latin-1")))
    return name,found
def text_parts(raw):
    return {name:rows for tag,b in chunks(raw) if tag==0x39000 for name,rows in [parse_text(b)]}
def extract(root):
    dr=directory(root)
    allrows=[]
    for kind in KINDS:
        sources={lang:text_parts(entry(root,dr,f"LANGUAGES\\{lang}_{kind}.BIN")) for lang in LANGS}
        for part,rows in sources["ENGLISH"].items():
            others={lang:dict(sources[lang].get(part,[])) for lang in LANGS[1:]}
            for idx,(h,en) in enumerate(rows):
                allrows.append([kind,part,idx,f"{h:08X}",others["LABELS"].get(h,""),en,*[others[lang].get(h,"") for lang in LANGS[2:]],""])
    return allrows
FIELDS=["FILE","SECTION","ID","HASH","KEY","EN","FR","DE","IT","ES","TR"]
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,default=SOURCE);ap.add_argument("--write",action="store_true")
    args=ap.parse_args();rows=extract(args.source)
    print("records",len(rows))
    p=GAME/"ceviri/RNSE69.csv"
    if args.write:
        p.parent.mkdir(exist_ok=True)
        with p.open("x",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows)
        print("sha256",hashlib.sha256(p.read_bytes()).hexdigest())
    return 0
if __name__=="__main__":raise SystemExit(main())

