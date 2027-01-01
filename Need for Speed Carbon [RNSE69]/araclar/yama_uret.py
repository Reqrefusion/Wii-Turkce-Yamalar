"""Build validated EA language chunks; does not release a Wii patch until fonts/archive are verified."""
from pathlib import Path
import argparse,collections,csv,hashlib,os,re,struct
import cikar,parcalar

GAME=Path(__file__).resolve().parent.parent
# Free high-byte codes in original English conversion table. Fonts require
# the corresponding Unicode glyphs before a release build can be used.
TR_MAP={"ğ":0xB7,"Ğ":0xB8,"ı":0xB9,"İ":0xBB,"ş":0xBC,"Ş":0xBD}
TOKEN=re.compile(r"%\$d|%[ds%]|%1(?![0-9])|\^+")
def tokens(s):return TOKEN.findall(s)
def charset(global_bin):
    maps=[b for t,b in cikar.chunks(global_bin) if t==0x39001]
    if len(maps)!=1:raise ValueError("expected one 39001 character map")
    b=maps[0]
    if struct.unpack_from("<I",b,8)[0]!=256:raise ValueError("charset length")
    return struct.unpack_from("<256H",b,12)
def encode(s, source, cmap):
    if s==source:
        return source.encode("latin-1")
    reverse={chr(v):i for i,v in enumerate(cmap) if v}
    reverse.update(TR_MAP)
    result=bytearray()
    for ch in s:
        if ch in reverse:
            result.append(reverse[ch])
        elif ord(ch)<=255 and ord(ch) not in TR_MAP.values():
            result.append(ord(ch))
        else:raise ValueError(f"unsupported text character {ch!r}")
    if 0 in result:raise ValueError("embedded NUL")
    # Byte 0x81 (TM) is directly represented in the source CSV. Count
    # its literal Unicode spelling equivalently when translated.
    if tokens(source)!=tokens(s):raise ValueError(f"format tokens changed: {source!r} -> {s!r}")
    return bytes(result)
def rebuild_chunk(orig, rows, cmap):
    section,source=cikar.parse_text(orig)
    if len(rows)!=len(source):raise ValueError(f"{section}: count")
    base=36+8*len(rows)
    old_offsets=list(struct.iter_unpack("<II",orig[36:base]))
    encoded=[]
    for i,((h,en),r) in enumerate(zip(source,rows)):
        if (int(r["ID"]),r["SECTION"],int(r["HASH"],16),r["EN"]) != (i,section,h,en):
            raise ValueError(f"source mismatch {section}:{i}")
        encoded.append(encode(r["TR"] or en,en,cmap))
    if all(z==en.encode("latin-1") for z,(_,en) in zip(encoded,source)):
        return orig
    pool=bytearray();new_off={}
    # Preserve original pool order; offsets all unique in this disc.
    if len({o for h,o in old_offsets})!=len(rows):raise ValueError("aliased source offset")
    for i in sorted(range(len(rows)),key=lambda i:old_offsets[i][1]):
        new_off[i]=len(pool);pool+=encoded[i]+b"\0"
    pool+=b"\0"*((len(orig)-base-len(pool))%16)
    out=bytearray(orig[:36])
    for i,(h,_) in enumerate(old_offsets):
        out+=struct.pack("<II",h,new_off[i])
    out+=pool; struct.pack_into("<I",out,4,len(out)-8)
    return bytes(out)
def patch_charset(b,cmap):
    out=bytearray(b)
    for ch,slot in TR_MAP.items():
        if cmap[slot]!=0:raise ValueError("chosen Turkish code in use")
        struct.pack_into("<H",out,12+slot*2,ord(ch))
    return bytes(out)
def build(root, complete):
    rows=parcalar.collect(require_complete=complete)
    by=collections.defaultdict(list)
    for r in rows:by[r["FILE"],r["SECTION"]].append(r)
    dr=cikar.directory(root)
    orig={kind:cikar.entry(root,dr,f"LANGUAGES\\ENGLISH_{kind}.BIN") for kind in cikar.KINDS}
    cm=charset(orig["GLOBAL"])
    out={}
    for kind,raw in orig.items():
        built=[]
        for tag,b in cikar.chunks(raw):
            if tag==0x39000:
                section,_=cikar.parse_text(b)
                built.append(rebuild_chunk(b,by[kind,section],cm))
            elif tag==0x39001:
                built.append(patch_charset(b,cm))
            else:built.append(b)
        out[kind]=b"".join(built)
    return orig,out,rows,cm
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,default=cikar.SOURCE);ap.add_argument("--complete",action="store_true",help="Uyumluluk için; varsayılan tam üretimdir");ap.add_argument("--development",action="store_true",help="Yalnız çalışma metin bloklarını üret");args=ap.parse_args()
    if not args.development:
        import arsiv_yama
        arsiv_yama.release(args.source,True)
        return
    orig,out,rows,cm=build(args.source,args.complete)
    # Text test products are deliberately not Riivolution files: font
    # textures and the archive checksum are still under investigation.
    target=GAME/"calisma/metin"; target.mkdir(parents=True,exist_ok=True)
    for kind,b in out.items():
        p=target/f"ENGLISH_{kind}.BIN"; p.write_bytes(b)
        print(kind,len(orig[kind]),len(b),hashlib.sha256(b).hexdigest())
    print("records",len(rows),"translated",sum(bool(r["TR"]) for r in rows))
    print("Development only: font and archive validation are pending.")
if __name__=="__main__":main()

