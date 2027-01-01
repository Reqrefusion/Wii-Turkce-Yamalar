"""Extend the five original I4 RFNTs via their existing terminal sparse CMAP."""
import struct, hashlib
from pathlib import Path
import native_arc
SOURCES={
"font_melee.brfnt":"09c3c9742589b2c4e7cb286043caa6b345e2bdcba29cfd29f00c0a8dd25df2c4",
"font_hira.brfnt":"3c7f345bc098439149ae70809e7a2478024635031c8133a58f50a5f7846a42b3",
"font_latin1.arc":"68a46efe4d65eaa4d5705d2ae620211ca185b38a1ff7ab43160813e3f7d6b38f",
"font_latin12.arc":"2e71fae24baad5913a2fc32c5557691e6d787fd95a73cf8954f6709185dcb3dc",
"font_watch.arc":"b723f0d8681e33951468a841c23f0cd49107818a210e2ea8172e6c531701e258"}
def outputs(base,expand):
    import brfnt_tr
    out={}
    for name,h in SOURCES.items():
        src=(base/"system/font"/name).read_bytes()
        assert hashlib.sha256(src).hexdigest()==h
        raw=native_arc.dec(src) if name.endswith(".arc") else src
        assert raw[:4]==b"RFNT"
        f=brfnt_tr.Font(raw)
        assert all(c not in f.cmap for c in map(ord,brfnt_tr.HEDEFLER))
        start=max(f.cmap.values())+1
        assert all(not any(v for row in f.matris(g) for v in row) for g in range(start,start+6))
        generated,report=expand(raw)
        # Old source terminal sparse map already covers 0000-FFFF. Add sorted
        # pairs there, rather than creating overlapping lookup ranges.
        gf=brfnt_tr.Font(generated)
        o,s=gf.cmap_bloklari[-2]
        old_o,old_s=f.cmap_bloklari[-1]
        assert struct.unpack_from(">HHH",raw,old_o+8)==(0,65535,2)
        n=struct.unpack_from(">H",raw,old_o+20)[0]
        pairs=[struct.unpack_from(">HH",raw,old_o+22+4*i) for i in range(n)]
        assert pairs==sorted(pairs) and raw[old_o+22+4*n:old_o+old_s]==bytes(2)
        pairs=sorted(pairs+[(ord(c),g) for c,g in report["gids"].items()])
        end=bytearray(raw[old_o:old_o+20])
        struct.pack_into(">I",end,4,old_s+24)
        end+=struct.pack(">H",len(pairs))+b"".join(struct.pack(">HH",*p) for p in pairs)+bytes(2)
        result=bytearray(generated[:o])+end
        struct.pack_into(">I",result,8,len(result))
        result=bytes(result)
        from font_varliklari import apply
        result=apply(raw,result,name)
        assert len(brfnt_tr.Font(result).cmap)==len(f.cmap)+6
        payload=native_arc.enc10(result) if name.endswith(".arc") else result
        assert (native_arc.dec(payload) if name.endswith(".arc") else payload)==result
        out[name]=payload
        print(name,len(src),"->",len(payload),"RFNT",len(raw),"->",len(result),"map",len(f.cmap),"->",len(f.cmap)+6)
    return out
