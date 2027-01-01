#!/usr/bin/env python3
"""Independent native LZ10/ARC/FST verification of source-bound runtime MSBIN copies."""
import csv,hashlib,json,struct,re,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
CACHE=Path.home()/"AppData/Local/Temp/opencode/wii/RSBP01/kaynak"
SOURCE=CACHE/"files"; OUT=ROOT/"yama/riivolution"; ID="RSBP01"
FST_SHA="eb812cb8aff32ec6845872ab12514f77e189d24efd7397b93b7999c01cf47f4a"

def sha(b):return hashlib.sha256(b).hexdigest()
def lz(b):
    if b[:4]==bytes((65,82,67,0)):return b
    assert b[0]==0x10;n=int.from_bytes(b[1:4],"little");r=bytearray();pos=4
    while len(r)<n:
        f=b[pos];pos+=1
        for bit in range(7,-1,-1):
            if len(r)==n: break
            if f&(1<<bit):
                q=b[pos]*256+b[pos+1];pos+=2;length=(q>>12)+3;back=(q&4095)+1;assert back<=len(r) and len(r)+length<=n
                for _ in range(length):r.append(r[-back])
            else:r.append(b[pos]);pos+=1
    assert len(r)==n;return bytes(r)
def arc(b):
    assert b[:4]==b"ARC\0"; n=struct.unpack_from(">H",b,6)[0];pos=64;out=[]
    for _ in range(n):
        head=b[pos:pos+32];assert len(head)==32;s=int.from_bytes(head[4:8],"big");p=pos+32+s;end=p+(-p&31);assert end<=len(b);out.append((head,b[pos+32:p],b[p:end]));pos=end
    assert pos==len(b);return b[:64],out

def leaves(b,key=()):
    if b[:4]!=b"ARC\0":return {key:b}
    h,m=arc(b);result={}
    for i,(_,v,_) in enumerate(m):result.update(leaves(v,key+(i,)))
    return result

def offsets(b):
    if len(b)<8:return None
    n=int.from_bytes(b[:4],"big")
    if n<8 or n%4 or n>len(b) or n//4>10000:return None
    o=[int.from_bytes(b[i:i+4],"big") for i in range(0,n,4)]
    if o[0]!=n or o[-1]!=len(b) or any(x>y for x,y in zip(o,o[1:])):return None
    return [b[x:y] for x,y in zip(o,o[1:])]
def verify(old,new,changes,path=()):
    if path in changes:assert new==changes[path];return 1
    if not any(k[:len(path)]==path for k in changes):assert old==new;return 0
    h,a=arc(old);H,b=arc(new);assert h==H and len(a)==len(b);c=0
    for i,((ah,av,ap),(bh,bv,bp)) in enumerate(zip(a,b)):
        assert ah[:4]==bh[:4] and ah[8:]==bh[8:]
        if len(av)==len(bv):assert ap==bp
        else:assert not any(ap) and not any(bp)
        c+=verify(av,bv,changes,path+(i,))
    return c

def fpaths(b):
    n=int.from_bytes(b[8:12],"big");start=12*n;stack=[("",n)];out={}
    for i in range(1,n):
        while i>=stack[-1][1]:stack.pop()
        t,o,z=struct.unpack_from(">3I",b,12*i);p=start+(t&0xffffff);name=b[p:b.index(0,p)].decode("latin1");path=stack[-1][0]+"/"+name
        if t>>24:stack.append((path,z))
        else:out[path]=z
    return out

def extra_groups():
    rows=list(csv.DictReader((ROOT/"ceviri/arc_extra.csv").open(encoding="utf-8-sig",newline="")))
    groups={}
    for r in rows:
        h=r["Bank"];i=int(r["Sira"])
        assert re.fullmatch("[a-f0-9]{64}",h) and i not in groups.setdefault(h,{})
        groups[h][i]=r
    return groups

def enc_text(s):
    parts=re.split(r'(⟦[0-9A-F]+⟧)',s)
    return b"".join(bytes.fromhex(p[1:-1]) if j%2 else p.encode("utf-8") for j,p in enumerate(parts))

def trophy_width_check(en,tr):
    from font_dogrula import parse
    if not hasattr(trophy_width_check,"font"):
        raw=lz((OUT/ID/"files/system/font/font_latin12.arc").read_bytes())
        _,cmap,_,metric=parse(raw)
        trophy_width_check.font=(cmap,metric)
    cmap,metric=trophy_width_check.font
    prefix="⟦12020CE6E6E6FF⟧";suffix="⟦13⟧"
    assert en.startswith(prefix) and en.endswith(suffix) and tr.startswith(prefix) and tr.endswith(suffix)
    old=en[len(prefix):-len(suffix)].split("\n");new=tr[len(prefix):-len(suffix)].split("\n")
    def width(text):
        return sum(metric[3*cmap[ord(c)]+2] for c in text)
    assert len(old)==len(new) and max(map(width,new))<=max(map(width,old))

def extra_expected(b,group):
    src=offsets(b);assert src is not None and set(group)==set(range(len(src)))
    out=[]
    for i,v in enumerate(src):
        en=group[i]["EN"];tr=group[i]["TR"]
        assert enc_text(en)==v
        assert re.findall(r'(?:⟦12020C⟧Z|⟦A2⟧L|⟦FFFFFF12020C⟧VTO|⟦[0-9A-F]+⟧(?:NN|cc|KK|MM|EE|GG|UU|44|::|\*\*|\]\]|\.{5}|ϴ|\)333|\))?)|%[sd]|\\n',en)==re.findall(r'(?:⟦12020C⟧Z|⟦A2⟧L|⟦FFFFFF12020C⟧VTO|⟦[0-9A-F]+⟧(?:NN|cc|KK|MM|EE|GG|UU|44|::|\*\*|\]\]|\.{5}|ϴ|\)333|\))?)|%[sd]|\\n',tr)
        assert en.count("\n")==tr.count("\n")
        assert bool(en)==bool(tr) and en.startswith("⟦")==tr.startswith("⟦") and en.endswith("⟧")==tr.endswith("⟧")
        # Preserve exact placeholders (source contains no visible text).
        visible=re.sub(r'(?:⟦12020C⟧Z|⟦A2⟧L|⟦FFFFFF12020C⟧VTO|⟦[0-9A-F]+⟧(?:NN|cc|KK|MM|EE|GG|UU|44|::|\*\*|\]\]|\.{5}|ϴ|\)333|\))?)','',en)
        if not visible.strip() or visible in (".","(",")"):assert tr==en
        if group[i]["Bank"].startswith("5909b46b") and tr!=en:trophy_width_check(en,tr)
        if group[i]["Bank"].startswith("bce19361"):
            assert len(group)==387
            # 128 triples: reward title and two challenge description variants; final 3 dialog labels.
            if (i<384 and i%3==0) or "♪" in en or "hidden songs" in en or en=="Collect all songs.":assert tr==en
            assert en.count("????")==tr.count("????")

        if group[i]["Bank"].startswith("5c58d765"):
            assert len(group)==799
            assert en.count("+")==tr.count("+") and en.count("-")==tr.count("-")
            # Source ordinal audit: 25 ordinary UI fields; all attack/item-specific and blank/control records exact.
            if i not in {2,3,30,32,33,34,35,36,37,38,39,40,43,44,45,78,85,89,92,93,94,95,96,97,98}:assert tr==en
            if i>=99:assert en==tr==""
        ordinary_only={"0f9c997063":(16,{5,7,8,10,11,12,13,14,15}),"bb8c26f930":(42,{41}),"14d781b9de":(8,{2,3,4,5,6,7}),"4e60ae352b":(3,{0}),"9b67f7064a":(33,{19,23,24,26,27,30,31,32})}
        for prefix,(count,editable) in ordinary_only.items():
            if group[i]["Bank"].startswith(prefix):
                assert len(group)==count
                if i not in editable:assert tr==en
        out.append(enc_text(tr))
    pos=4*(len(out)+1);table=[pos]
    for v in out:pos+=len(v);table.append(pos)
    return struct.pack(">"+str(len(table))+"I",*table)+b"".join(out),sum(a!=b for a,b in zip(src,out))

def main():
    inv=json.loads((ROOT/"ceviri/arc_inventory.json").read_text(encoding="utf-8"));assert len(inv["archives"])==62
    source_banks={p.name:p.read_bytes() for p in (SOURCE/"menu/msg").glob("*_en.msbin")};assert len(source_banks)==21
    song=source_banks["snd_title_en.msbin"]
    rows=list(csv.DictReader((ROOT/"ceviri/mensajes.csv").open(encoding="utf-8-sig",newline="")))
    assert len([r for r in rows if r["Dosya"]=="snd_title_en.msbin"])==265 and all(r["TR"]==r["EN"] for r in rows if r["Dosya"]=="snd_title_en.msbin")
    assert not (OUT/ID/"files/menu/msg/snd_title_en.msbin").exists()
    translated={p.name:p.read_bytes() for p in (OUT/ID/"files/menu/msg").glob("*_en.msbin")}
    xml=ET.parse(OUT/(ID+".xml"));nodes=xml.findall(".//file");fst=(CACHE/"sys/fst.bin").read_bytes();assert sha(fst)==FST_SHA;paths=fpaths(fst)
    assert all(n.attrib["disc"] in paths and n.attrib["external"]==ID+"/files"+n.attrib["disc"] for n in nodes)
    source_by_hash={sha(v):k for k,v in source_banks.items()}; assert len(source_by_hash)==21
    nbank=0;nrow=0;ncopy=0;nnew=0;nsong=0;npac=0;bytes_total=0;new_hashes=set();expected=set();extra=extra_groups();seen=set();excopy=exrows=exchanged=0;unique_changed={}
    for a in inv["archives"]:
        p=SOURCE/a["file"];native=p.read_bytes();assert sha(native)==a["sha256"];old=lz(native);assert sha(old)==a["raw_sha256"] and len(old)==a["raw_size"]
        m=leaves(old);found={k:(sha(v),len(offsets(v)),len(v),source_by_hash.get(sha(v))) for k,v in m.items() if offsets(v) is not None}
        expected_banks={tuple(r["path"]):(r["sha256"],r["rows"],r["size"],r["standalone"]) for r in a["banks"]};assert found==expected_banks
        changes={}
        for k,(h,count,size,source_name) in found.items():
            nbank+=1;nrow+=count
            if source_name is None:
                nnew+=1;new_hashes.add(h)
                if h in extra:
                    seen.add(h);b,kc=extra_expected(m[k],extra[h]);unique_changed[h]=kc
                    if b!=m[k]:changes[k]=b;excopy+=1;exrows+=count;exchanged+=kc
                continue
            if source_name=="snd_title_en.msbin":assert m[k]==song;nsong+=1;continue
            if source_name in translated:
                assert m[k]==source_banks[source_name];changes[k]=translated[source_name];ncopy+=1
        q=OUT/ID/"files"/a["file"]
        if changes:
            assert q.is_file();payload=q.read_bytes();new=lz(payload)
            if a["file"]=="menu2/sc_strap_en.pac":
                from strap_grafik_dogrula import verify_graphics
                changes.update(verify_graphics(m,leaves(new)))
            assert verify(old,new,changes)==len(changes);npac+=1;bytes_total+=len(payload);expected.add("/"+a["file"])
            final=leaves(new)
            for k,v in m.items():
                if v==song:assert final[k]==song
        else:assert not q.exists()
    assert expected=={n.attrib["disc"] for n in nodes if not n.attrib["disc"].startswith(("/menu/msg/","/system/font/","/system/homebutton/"))}
    assert nbank==136 and nrow==24982 and ncopy==22 and len(new_hashes)==44 and nnew==94 and seen==set(extra) and nsong==17
    print(f"ARC HATA 0 | {npac} native archives, {ncopy} changed exact copies, {nsong} source-exact song banks | {nbank} inspected physical banks/{nrow} rows | {len(new_hashes)-len(seen)} unique uncovered candidates/{nnew-excopy} copies | {bytes_total} B | extra {len(seen)} banks/{sum(len(x) for x in extra.values())} rows, {sum(unique_changed.values())} changed unique rows, {excopy} physical copies/{exrows} rows/{exchanged} changed rows")
if __name__=="__main__":main()
