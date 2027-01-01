"""Independent RZDP01 BMG payload, record and archive checks."""
import csv
import struct
import xml.etree.ElementTree as ET
from yama_uret import KAYNAK, CSV, FILES, RI_KLASOR, yaz0_ac, rarc_ayir, disp_to_bytes

def records(bm):
    assert bm[:8] == b"MESGbmg1" and bm[32:36] == b"INF1"
    core = struct.unpack_from(">I", bm, 8)[0]
    infsize = struct.unpack_from(">I", bm, 36)[0]
    n, esz = struct.unpack_from(">HH", bm, 40)
    d = 32 + infsize
    assert bm[d:d+4] == b"DAT1"
    size = struct.unpack_from(">I", bm, d+4)[0]
    assert d + size <= len(bm)
    pay = bm[d+8:d+size]
    assert pay[0] == 0
    rows = []
    if esz == 20:
        assert d + size <= core <= len(bm)
        mid = bm[d+size:core]
        assert mid[:4] == b"MID1" and int.from_bytes(mid[4:8], "big") == len(mid)
        for i in range(n):
            line = bm[48+20*i:68+20*i]
            off = int.from_bytes(line[:4],"big")
            assert off < len(pay)
            t = off
            tags = []
            while t < len(pay) and pay[t] != 0:
                if pay[t] == 26:
                    num = pay[t+1]
                    assert num >= 3 and t+num <= len(pay)
                    tags.append(pay[t:t+num])
                    t += num
                else:
                    t += 1
            assert t < len(pay)
            rows.append((off, line[4:], pay[off:t], tags))
    return esz, core, rows, bm[d+size:]


def unit(bm):
    infsize = struct.unpack_from(">I",bm,36)[0]
    n, esz = struct.unpack_from(">HH",bm,40)
    assert esz == 8
    dat = 32+infsize
    s = dat + struct.unpack_from(">I",bm,dat+4)[0]
    assert bm[s:s+4] == b"STR1"
    size = struct.unpack_from(">I",bm,s+4)[0]
    payload = bm[s+8:s+size]
    assert payload[0] == 0
    assert s+size <= len(bm)
    rows=[]
    for i in range(n):
        a,b,c,d=struct.unpack_from(">HHHH",bm,48+i*8)
        def word(off):
            assert off<len(payload)
            return payload[off:payload.index(b"\0",off)]
        rows.append((a,b,word(c),word(d)))
    return rows


def archive(path):
    raw=path.read_bytes()
    data=yaz0_ac(raw) if raw[:4]==b"Yaz0" else raw
    assert data[:4]==b"RARC" and int.from_bytes(data[4:8],"big")==len(data)
    entries=rarc_ayir(data)[2]
    return {(x["i"], x["idx"], x["name"]):x["data"] for x in entries if x["idx"]!=0xffff}


def main():
    rows=list(csv.DictReader(CSV.open(encoding="utf-8-sig",newline="")))
    tr={disp_to_bytes(r["EN"],False):disp_to_bytes(r["TR"],True) for r in rows}
    assert len(tr)==len(rows)
    unique=set(); total=filled=controls=0
    units={"arrow":"ok","arrows":"ok","Rupee":"Rupi","Rupees":"Rupi","bug":"böcek","bugs":"böcek","hour":"saat","hours":"saat","minute":"dakika","minutes":"dakika","second":"saniye","seconds":"saniye","goat":"keçi","goats":"keçi","bomb":"bomba","bombs":"bomba","point":"puan","points":"puan","inch":"inç","inches":"inç","letter":"mektup","letters":"mektup","ghost":"hayalet","ghosts":"hayalet","fish":"balık"}
    for src in sorted((KAYNAK/"Msguk").glob("*.arc")):
        orig=archive(src); dst=archive(FILES/"res"/"Msguk"/src.name)
        assert orig.keys()==dst.keys()
        count=0
        for key,a in orig.items():
            b=dst[key]
            if not key[2].endswith(".bmg"):
                assert a==b
                continue
            s,core,old,tail=records(a)
            if s==8:
                expected=[(i,j,disp_to_bytes(units[x.decode("latin1")],True),disp_to_bytes(units[y.decode("latin1")],True)) for i,j,x,y in unit(a)]
                assert unit(b)==expected
                assert len(b)%32==0
                continue
            s2,core2,new,tail2=records(b)
            assert s==s2 and tail==tail2 and len(old)==len(new) and core2%32==0
            aliases={}
            for (off,att,msg,tags),(off2,att2,txt,tags2) in zip(old,new):
                assert att==att2 and tags==tags2
                assert (off==0)==(off2==0)
                assert aliases.setdefault(off,off2)==off2
                if msg:
                    unique.add(msg); filled+=1
                    assert txt==tr[msg]
                else:
                    assert not txt
                total+=1;controls+=len(tags);count+=1
        print(src.name, count, "kayıt doğrulandı")
    assert unique==set(tr)
    xml=ET.parse(RI_KLASOR.parent/"RZDP01.xml").getroot()
    filenames=sorted(x.relative_to(RI_KLASOR.parent).as_posix() for x in RI_KLASOR.rglob("*") if x.is_file())
    assert filenames==sorted(e.get("external") for e in xml.findall(".//file"))
    assert len(filenames)==12
    from font_assets_dogrula import FONTS, verify
    for arc, member in FONTS.items():
        old=archive(KAYNAK/'Fonteu'/arc);new=archive(FILES/'res'/'Fonteu'/arc)
        assert old.keys()==new.keys()
        for key, val in old.items():
            if key[2]==member:
                verify(arc,val,new[key])
            else:
                assert val==new[key]
        assert sum(k[2]==member for k in old)==1
    print("HATA 0 |",total,"INF1 kaydı |",filled,"dolu |",len(unique),"benzersiz |",controls,"tam kontrol komutu")

if __name__=="__main__":
    main()
