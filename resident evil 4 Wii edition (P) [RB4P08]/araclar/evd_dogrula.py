"""Independent fixed-slot EVD verifier; parse original table and both MDTs separately."""
import csv
import hashlib
import re
from pathlib import Path
import xml.etree.ElementTree as ET
import extra_dogrula as D

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={"a228s02.evd": (13,12188,1184,8),
          "r204s00.evd": (39,1250076,576,8),
          "r228s02.evd": (57,2514812,1184,8),
          "r40es00.evd": (42,2846140,608,3),
          "s204s00.evd": (39,1248700,576,8)}

def sha(b):return hashlib.sha256(b).hexdigest()
def u(b,i,n=4):return int.from_bytes(b[i:i+n],"big")

def loc(b,i):
    table=u(b,76)
    count=u(b,72)
    assert i<count and table+64*count<=len(b)
    rows=[b[table+64*j:table+64*(j+1)] for j in range(count)]
    names=[e[:48].split(b"\0",1)[0].decode("ascii") for e in rows]
    offsets=[(u(e,48),u(e,52)) for e in rows]
    a,n=offsets[i]
    assert names[i].endswith(".mdt") and a+n<=len(b)
    data=b[a:a+n]
    assert u(data,0)==6
    offs=[u(data,4+j*4) for j in range(6)]
    assert offs[0]==28 and all(x<y for x,y in zip(offs,offs[1:])) and offs[-1]<len(data)
    languages=[data[o:offs[j+1] if j<5 else len(data)] for j,o in enumerate(offs)]
    return rows,names[i],a+offs[1],languages

def records(Y,b):
    magic,n=u(b,0),u(b,4)
    offs=[u(b,8+j*4) for j in range(n)]
    assert offs and offs[0]==8+4*n and all(x<y for x,y in zip(offs,offs[1:]))
    ret=[]
    for j,o in enumerate(offs):
        raw=b[o:offs[j+1] if j+1<n else len(b)]
        assert len(raw)%2==0
        v=[u(raw,k,2) for k in range(0,len(raw),2)]
        assert v[0]==0
        k=1
        while k<len(v) and v[k]!=1:
            k+=2 if v[k] in Y.CTRL else 1
        assert k<len(v) and v[k:k+3]==[1,8,1] and not any(v[k+3:])
        ret.append((raw,v[:k+1],v[k+1:k+3]))
    return magic,ret

def verify(Y,kay,root=ROOT):
    import evd_native as N
    src=N.source_dir(kay)
    rows=list(csv.DictReader((root/"ceviri/evd_dialog.csv").open(encoding="utf-8-sig",newline="")))
    xml=ET.parse(Y.YAMA.parent/(Y.ID6+".xml")).getroot()
    nodes=[e for e in xml.iter("file") if e.get("offset") is not None and e.get("disc","").startswith("/Evd/")]
    assert len(nodes)==len(EXPECTED)==5
    assert {e.get("disc") for e in nodes}=={"/Evd/"+n for n in EXPECTED}
    env=Y.riivolution_xml.disk_envanteri(Y.ID6)
    unique={}
    changed=0
    changed_bytes=0
    total=0
    for e in nodes:
        name=e.get("disc").rsplit("/",1)[1]
        i,off,n,count=EXPECTED[name]
        assert env[e.get("disc").casefold()]==e.get("disc")
        assert e.attrib=={"disc":"/Evd/"+name,"external":Y.ID6+"/overlays/"+name+".en.bin","offset":hex(off),"length":hex(n),"resize":"false"}
        original=(src/name).read_bytes()
        rr=[r for r in rows if r["file"]==name]
        assert len(rr)==count and all(sha(original)==r["source_sha256"] for r in rr)
        oldtable,mname,slot_off,oldlangs=loc(original,i)
        old=oldlangs[1]
        assert slot_off==off and len(old)==n and all(r["member"]==mname and r["slot_sha256"]==sha(old) for r in rr)
        data=(Y.YAMA/"overlays"/(name+".en.bin")).read_bytes()
        assert len(data)==n
        merged=original[:off]+data+original[off+n:]
        assert len(merged)==len(original) and merged[:off]==original[:off] and merged[off+n:]==original[off+n:]
        newtable,newname,newoff,newlangs=loc(merged,i)
        assert (newtable,newname,newoff)==(oldtable,mname,off) and all(a==b for j,(a,b) in enumerate(zip(oldlangs,newlangs)) if j!=1)
        ma,a=records(Y,old)
        mb,b=records(Y,data)
        assert ma==mb and len(a)==len(b)==count
        assert Y.metin_coz(old,0,count)==[r["EN"] for r in rr]
        target=Y.metin_coz(data,0,count)
        for j,(r,(ar,aw,at),(br,bw,bt)) in enumerate(zip(rr,a,b)):
            assert int(r["row"])==j and sha(ar)==r["raw_sha256"] and at==bt and r["TR"]
            assert D.nonline(r["EN"])==D.nonline(r["TR"])
            pair=(r["EN"],r["TR"])
            if r["EN"] in unique:
                assert unique[r["EN"]]==r["TR"]
            unique[r["EN"]]=r["TR"]
            if r["EN"]==r["TR"]:
                assert aw==bw and ar==br
            else:
                assert bw==D.expected(Y,r["TR"])
                assert target[j]==r["TR"].replace("'", chr(0x2019))
                changed+=1
        total+=n
        changed_bytes+=sum(a!=b for a,b in zip(old,data))
        print("EVD HATA 0",name,count,"rows",n,"bytes; all other bytes exact")
    assert len(rows)==35 and len(unique)==19 and changed==33 and total==4128
    return dict(physical_records=35,unique_records=19,changed=changed,unique_changed=sum(k!=v for k,v in unique.items()),overlay_bytes=total,changed_bytes=changed_bytes)
