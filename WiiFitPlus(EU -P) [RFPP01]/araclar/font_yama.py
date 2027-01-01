"""Game-local native font-only rebuilding; preserve original U8 hierarchy."""
from pathlib import Path
import struct
import brfnt_tr
from font_dogrula import members, node_paths, compare
SKIP={"fit_kakouG5_52_I4.brfnt","pac_nRodDb_200_IA4.brfnt"}
def u8_repack(original,replacements):
    root,_,dataoff=struct.unpack_from(">3I",original,4)
    count=struct.unpack_from(">I",original,root+8)[0]
    strbase=root+count*12
    prefix=bytearray(original[:dataoff]);body=bytearray();entries=[]
    for i in range(count):
        off=root+i*12
        if original[off]!=0:continue
        nameoff=int.from_bytes(original[off+1:off+4],"big")
        stop=original.index(0,strbase+nameoff)
        name=original[strbase+nameoff:stop].decode("latin1")
        at,n=struct.unpack_from(">II",original,off+4)
        entries.append((at,off,name,n))
    assert len({x[2] for x in entries})==len(entries)
    assert set(replacements)<={x[2] for x in entries}
    for at,off,name,n in sorted(entries):
        body.extend(b"\0"*((-(dataoff+len(body)))&31))
        data=replacements.get(name,original[at:at+n])
        struct.pack_into(">II",prefix,off+4,dataoff+len(body),len(data))
        body.extend(data)
    body.extend(b"\0"*((-(dataoff+len(body)))&31))
    result=bytes(prefix+body)
    assert node_paths(original).keys()==node_paths(result).keys()
    return result
def produce(original,used,baseline=None):
    a=members(original);b=members(baseline) if baseline is not None else a
    assert a.keys()<=b.keys()
    # Older RSPP01 patch treated directory nodes as stand-alone files.
    # Ignore those synthetic entries only and restore native directory tree.
    extra=b.keys()-a.keys()
    assert extra<= {p.rsplit("/",1)[-1] for p,d in node_paths(original).items() if d is None}
    out={}
    for name,blob in a.items():
        if name.endswith(".brfnt") and name not in SKIP:
            from font_varliklari import apply
            native,_=brfnt_tr.font_isle(blob,used)
            out[name]=apply(blob,native,name,used)
        elif name in SKIP:
            out[name]=blob
        else:
            out[name]=b[name]
    data=u8_repack(original,out)
    compare(original,data,used,SKIP,baseline)
    return data
def font_only(g,source,root,used):
    rel="SportsStatic/local.carc" if g.ID6=="RSPP01" else "Font/font.carc"
    original=g.yaz0_ac((source/rel).read_bytes())
    outputs={};cache={}
    for lang in g.DILLER:
        dest=root/"files"/lang/rel
        old=dest.read_bytes()
        if old not in cache:
            existing=g.yaz0_ac(old)
            # Use each current language clone as the source of all nonfont text data.
            new=produce(original,used,existing)
            pack=g.yaz0_literal_sik(new)
            assert g.yaz0_ac(pack)==new
            cache[old]=pack
        pack=cache[old]
        outputs[dest]=(old,pack)
    for dest,(old,pack) in outputs.items():
        assert dest.read_bytes()==old,"Concurrent patch change"
    for dest,(old,pack) in outputs.items():
        if old!=pack:dest.write_bytes(pack)
    print(len(outputs),"language archives; HATA0")
