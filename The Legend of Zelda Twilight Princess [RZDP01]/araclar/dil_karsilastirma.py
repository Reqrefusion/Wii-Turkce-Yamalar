"""Physical source BMG inventory; --write emits only the comparison CSV."""
from pathlib import Path
import argparse,csv,io,re,struct,collections
from yama_uret import OYUN,KAYNAK,CSV,bmg_layout,command_end,disp_to_bytes,bytes_to_disp
from dogrula import archive,records,unit
OUT=OYUN/"ceviri/dil_karsilastirma.csv"
LOCALE=Path.home()/"AppData/Local/Temp/opencode/wii/RZDP01/locale_source/files/res"
LANGS={"Msguk":"EN","Msgfr":"FR","Msgde":"DE","Msgit":"IT","Msgsp":"ES"}
ARCS={"bmgres.arc","bmgres99.arc",*(f"bmgres{i}.arc" for i in range(1,9))}
MARK=re.compile(r"⟦([0-9A-F]+)⟧")
def display(raw):
    # Western source glyphs use CP1252 (FR 0x8C/0x9C = Œ/œ). Never apply Turkish patched font mapping to originals.
    out=[];i=0
    while i<len(raw):
        b=raw[i]
        if b==26:
            j=command_end(raw,i);out.append("⟦"+raw[i:j].hex().upper()+"⟧");i=j;continue
        try:c=bytes([b]).decode("cp1252")
        except UnicodeDecodeError:c=""
        out.append(c if c and (c.isprintable() or c=="\n") else f"⟦{b:02X}⟧");i+=1
    return "".join(out)
def encode(text):
    out=bytearray();i=0
    for m in MARK.finditer(text):
        out+=text[i:m.start()].encode("cp1252");out+=bytes.fromhex(m.group(1));i=m.end()
    out+=text[i:].encode("cp1252");return bytes(out)
def collect(src):
    result={};count=units=0
    assert {p.name for p in src.glob("*.arc")}==ARCS
    for p in sorted(src.glob("*.arc")):
        for member,b in archive(p).items():
            if not member[2].endswith(".bmg"):continue
            size,core,rows,tail=records(b);enc=b[16]
            if size==8:
                assert member[2]=="zel_unit.bmg"
                for i,(a,c,sg,pl) in enumerate(unit(b)):
                    for form,raw in (("singular",sg),("plural",pl)):
                        k=("STR1",p.name,*member,i,"",f"{a:04X}:{c:04X}",form);assert k not in result
                        text=display(raw);assert encode(text)==raw;result[k]=(raw,text,enc,"");units+=1
                continue
            assert size==20
            inf,isz,n,e,dat,dsz=bmg_layout(b);mid=b[dat+dsz:core];assert mid[:4]==b"MID1" and struct.unpack_from(">H",mid,8)[0]==n==len(rows)
            ids=struct.unpack_from(">"+str(n)+"I",mid,16)
            for i,(midid,(off,attr,raw,tags)) in enumerate(zip(ids,rows)):
                infid=int.from_bytes(attr[:2],"big");assert midid==infid
                k=("BMG",p.name,*member,i,f"{midid:08X}",f"{infid:04X}","");assert k not in result
                text=display(raw);assert encode(text)==raw,(p.name,member,i)
                # Existing canonical escaped parser is independently reversible for all byte values.
                assert disp_to_bytes(bytes_to_disp(raw),False)==raw
                result[k]=(raw,text,enc,attr.hex().upper());count+=1
    assert (count,units)==(15592,30)
    return result

def build(loc):
    canonical=list(csv.DictReader(CSV.open(encoding="utf-8-sig",newline="")));lookup={disp_to_bytes(r["EN"],False):i for i,r in enumerate(canonical)};assert len(lookup)==len(canonical)==8556
    rows={c:collect((KAYNAK if c=="EN" else loc)/n) for n,c in LANGS.items()};en=rows["EN"];assert len(en)==15622
    for c,data in rows.items():
        assert set(data)==set(en) and all(data[k][3]==en[k][3] for k in en)
        print(c,15592,"BMG",30,"STR1 forms",sum(bool(v[0]) for k,v in data.items() if k[0]=="BMG"),"nonblank",flush=True)
    output=[];used=set()
    for k,(raw,text,enc,attrs) in en.items():
        kind,arc,member_index,member_id,bmg,i,mid,inf,form=k
        ci=""
        if raw and kind=="BMG":ci=lookup[raw];used.add(ci);assert canonical[ci]["EN"]==bytes_to_disp(raw)
        row=dict(TYPE=kind,ARC=arc,RARC_ENTRY=member_index,RARC_ID=member_id,BMG=bmg,IDX=i,MID1=mid,INF1_ID=inf,STR1_FORM=form,INF1_ATTR_HEX=attrs,EN_MASTER_IDX=ci)
        for c,data in rows.items():row[c]=data[k][1];row[c+"_ENC"]=f"{data[k][2]:02X}"
        output.append(row)
    assert len(used)==8556
    q=io.StringIO(newline="");w=csv.DictWriter(q,fieldnames=list(output[0]),lineterminator="\r\n");w.writeheader();w.writerows(output);b=q.getvalue().encode("utf-8-sig")
    readback=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"),newline="")));assert len(readback)==15622
    for a,z in zip(output,readback):assert {k:str(v) for k,v in a.items()}==z
    return b

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--locale-source",type=Path,default=LOCALE);ap.add_argument("--write",action="store_true");a=ap.parse_args();b=build(a.locale_source)
    if a.write:OUT.write_bytes(b)
    assert OUT.read_bytes()==b
    print("HATA 0: 15622 physical rows; 62488 additional source values; 8556 canonical source keys; all CP1252 and native control roundtrips exact")
if __name__=="__main__":main()
