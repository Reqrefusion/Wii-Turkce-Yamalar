"""Independent verification of Carbon development language chunks (not archive/font release)."""
from pathlib import Path
import struct,collections,argparse
import cikar,parcalar,yama_uret

def independent_parse(raw):
    pos=0; parts={}; others=[]
    while pos<len(raw):
        tag,size=struct.unpack_from("<II",raw,pos);end=pos+8+size
        assert end<=len(raw)
        if tag==0x39000:
            n,table,pool=struct.unpack_from("<III",raw,pos+8)
            assert table==0x1c and pool==0x1c+8*n
            name=raw[pos+20:pos+36].split(b"\0")[0].decode()
            assert name not in parts
            strings=[]
            for i in range(n):
                h,o=struct.unpack_from("<II",raw,pos+8+table+i*8)
                start=pos+8+pool+o; assert start<end
                stop=raw.index(0,start,end)
                strings.append((h,raw[start:stop]))
            parts[name]=strings
        else:others.append((tag,raw[pos:end]))
        pos=end
    assert pos==len(raw)
    return parts,others

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,default=cikar.SOURCE);ap.add_argument("--development",action="store_true");args=ap.parse_args()
    if not args.development:
        import arsiv_dogrula
        arsiv_dogrula.verify(args.source,cikar.GAME/"yama/riivolution",True)
        return
    root=args.source; dr=cikar.directory(root);rows=parcalar.collect()
    by=collections.defaultdict(list)
    for r in rows:by[r["FILE"],r["SECTION"]].append(r)
    orig={k:cikar.entry(root,dr,f"LANGUAGES\\ENGLISH_{k}.BIN") for k in cikar.KINDS}
    cmap=yama_uret.charset(orig["GLOBAL"])
    count=0
    for k,raw in orig.items():
        out=(cikar.GAME/"calisma/metin"/f"ENGLISH_{k}.BIN").read_bytes()
        a,ao=independent_parse(raw);b,bo=independent_parse(out)
        assert list(a)==list(b) and len(ao)==len(bo)
        for (ta,aa),(tb,bb) in zip(ao,bo):
            assert ta==tb
            if ta==0x39001:assert bb==yama_uret.patch_charset(aa,cmap)
            else:assert aa==bb
        for name,src in a.items():
            target=b[name]; rr=by[k,name]; assert len(src)==len(target)==len(rr)
            for (ha,sa),(hb,sb),r in zip(src,target,rr):
                assert ha==hb==int(r["HASH"],16) and sa==r["EN"].encode("latin-1")
                assert sb==yama_uret.encode(r["TR"] or r["EN"],r["EN"],cmap)
                count+=1
    assert count==5231
    print("METIN HATA 0 - 5231 kayıt; özgün metin anahtarları ve metin dışı bloklar doğrulandı.")
    print("DİKKAT: font ve arşiv dağıtım doğrulaması henüz tamamlanmadı.")
if __name__=="__main__":main()

