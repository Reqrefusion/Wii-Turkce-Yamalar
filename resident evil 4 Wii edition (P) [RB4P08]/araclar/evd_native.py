"""Fixed-size English MDT slot overlays for five RB4P08 EVD files.

Every source file and member is guarded by SHA256 and native table metadata.
No other language, script, audio, image, or EVD member is rewritten.
"""
from __future__ import annotations
import csv
import hashlib
import os
import struct
from pathlib import Path
from xml.sax.saxutils import escape
import extra_native as N

ROOT = Path(__file__).resolve().parents[1]
# file length, file SHA, member index, offset, member size, EN offset, slot length,
# original member SHA and EN slot SHA
TARGETS = {
    "a228s02.evd": (14112, "25b4ed05dbfe78694f58bc452922a2310c44776d207d61fc482fba4260566475", 13, 12096, 2016, 12188, 1184, "c4c01ffb03990e34cd8993c83961ee1377614cb437e7e0237b84e3461e4ca302", "50302f4e83283c6a4448717fb4b2683f10121f8b32dc931ec0e3a18550308c88"),
    "r204s00.evd": (1755264, "e02de8d5e83b4177e9c0f4a44921994aa8ebe93f044534111fc02909d833b4cf", 39, 1249792, 2848, 1250076, 576, "f1c922f1c1487fb15026da0dcc2653c8e77d99280864e7b8471835f3ec831479", "3d37da77540b76c47b42caa722e7912e8e3d371f391ea3db0162b4c2f04193a7"),
    "r228s02.evd": (2898496, "669ed467c745a5d6824347fba4a1e7ae682adba52afb8a6626e2f5b6ecb468b5", 57, 2514720, 2016, 2514812, 1184, "c4c01ffb03990e34cd8993c83961ee1377614cb437e7e0237b84e3461e4ca302", "50302f4e83283c6a4448717fb4b2683f10121f8b32dc931ec0e3a18550308c88"),
    "r40es00.evd": (3142848, "93296080ac7ad53063c4107bf6f4f014e28073d2ab612bd641096c4255e74059", 42, 2845856, 3328, 2846140, 608, "b8a6cafff6a8f97e095b522bd8c28522bd10c58b130da0471b890293f7f3e0e0", "8f3c3aabc12005ecc33fccaf792c8a2185598b294d2cb4020c7d5aa7080ed1cc"),
    "s204s00.evd": (1753888, "3c1101beca3175c1a7b2bfd46168144e683ebd32196d1f133ff13c24ef19056b", 39, 1248416, 2848, 1248700, 576, "f1c922f1c1487fb15026da0dcc2653c8e77d99280864e7b8471835f3ec831479", "3d37da77540b76c47b42caa722e7912e8e3d371f391ea3db0162b4c2f04193a7"),
}
TAIL = b"\x00\x08\x00\x01"


def source_dir(kay):
    candidates = [kay / "files" / "Evd", kay.parent.parent / "evd" / "DATA" / "files" / "Evd",
                  Path.home() / "AppData/Local/Temp/opencode/wii/RB4P08/evd/DATA/files/Evd"]
    if os.getenv("RB4P08_EVD_SOURCE"):
        candidates.insert(0, Path(os.environ["RB4P08_EVD_SOURCE"]))
    for p in candidates:
        if all((p / fn).is_file() for fn in TARGETS):
            return p
    raise FileNotFoundError("Extract the five original EVD files listed in README from RB4P08.")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect_slot(name, b):
    length, file_sha, member, off, size, slot_off, slot_size, member_sha, slot_sha = TARGETS[name]
    assert len(b) == length and sha(b) == file_sha, name
    count, table = struct.unpack_from(">II", b, 0x48)
    assert member < count and table + count * 64 <= len(b)
    entry = b[table + member * 64:table + (member + 1) * 64]
    mname = entry[:48].split(b"\0", 1)[0].decode("ascii")
    assert mname.endswith(".mdt")
    assert struct.unpack_from(">II", entry, 48) == (off, size)
    assert off+size <= len(b)
    m = b[off:off+size]
    assert sha(m) == member_sha and struct.unpack_from(">I", m)[0] == 6
    offsets = struct.unpack_from(">6I", m, 4)
    assert offsets[0] == 28 and all(a<b for a,b in zip(offsets,offsets[1:])) and offsets[-1] < len(m)
    assert off+offsets[1] == slot_off and offsets[2]-offsets[1] == slot_size
    slot = m[offsets[1]:offsets[2]]
    assert sha(slot) == slot_sha
    return mname, slot


def parse_row(Y, raw):
    """The first 0001 terminates text; 0008 0001 after it is native metadata."""
    assert len(raw) % 2 == 0 and raw[:2] == b"\0\0"
    words = struct.unpack(">%dH" % (len(raw)//2), raw)
    pos = 1
    while pos < len(words) and words[pos] != 1:
        pos += 2 if words[pos] in Y.CTRL else 1
    assert pos < len(words)
    stop = (pos+1)*2
    assert raw[stop:stop+4] == TAIL and not any(raw[stop+4:])
    return raw[:stop], raw[stop:stop+4]


def catalog(root):
    rows = list(csv.DictReader((root/"ceviri/evd_dialog.csv").open(encoding="utf-8-sig", newline="")))
    groups = {}
    for r in rows:
        groups.setdefault(r["file"], []).append(r)
    assert set(groups) == set(TARGETS) and len(rows) == 35
    return groups


def overlay(Y, name, original, rr):
    mname, slot = inspect_slot(name, original)
    magic, raw_rows = N.split(slot)
    assert len(rr)==len(raw_rows) and Y.metin_coz(slot,0,len(rr))==[r["EN"] for r in rr]
    output, offsets = [], []
    pos = 8+4*len(rr)
    for i, (old,r) in enumerate(zip(raw_rows,rr)):
        assert int(r["row"])==i and r["member"]==mname and r["source_sha256"]==sha(original)
        assert r["slot_sha256"]==sha(slot) and r["raw_sha256"]==sha(old)
        assert r["TR"] and N.signatures(r["EN"]) == N.signatures(r["TR"])
        text,tail = parse_row(Y,old)
        if r["TR"] == r["EN"]:
            payload = text+tail
        else:
            payload = b"\0\0"+N.encode(Y,r["TR"])+b"\0\x01"+tail
        offsets.append(pos)
        pos+=len(payload)
        output.append(payload)
    result=struct.pack(">II",magic,len(rr))+struct.pack(">%dI"%len(rr),*offsets)+b"".join(output)
    assert len(result)<=len(slot)
    result+=bytes(len(slot)-len(result))
    expected=[r["TR"].replace("'",chr(0x2019)) if r["TR"]!=r["EN"] else r["TR"] for r in rr]
    assert Y.metin_coz(result,0,len(rr))==expected
    return result


def build(Y,kay,root=ROOT):
    src=source_dir(kay)
    rr=catalog(root)
    patches={}
    for name in TARGETS:
        patches[name]=overlay(Y,name,(src/name).read_bytes(),rr[name])
    out=Y.YAMA/"overlays"
    out.mkdir(parents=True,exist_ok=True)
    for name,data in patches.items():
        (out/(name+".en.bin")).write_bytes(data)
        print("EVD",name,"records",len(rr[name]),"changed",sum(r["EN"]!=r["TR"] for r in rr[name]),"overlay",len(data))
    return patches


def emit_xml(Y):
    """Generate existing whole-file directives and the fixed-length EVD overlays separately."""
    env=Y.riivolution_xml.disk_envanteri(Y.ID6)
    files=sorted(p for p in Y.YAMA.rglob("*") if p.is_file() and p.relative_to(Y.YAMA).parts[0]!="overlays")
    import das_native as das
    import ss_raster as ss
    ss_rows=ss.rows(Y.OYUN)
    expected_overlays={f+".en.bin" for f in TARGETS}|{das.filename(k) for k in das.TARGETS}|{ss.filename(r) for r in ss_rows}
    assert len(files)==24 and set(p.name for p in (Y.YAMA/"overlays").iterdir())==expected_overlays
    lines=['<?xml version="1.0" encoding="UTF-8"?>',
           '<wiidisc version="1" root="/riivolution">','  <id game="RB4P" />','  <options>',
           '    <section name="Resident Evil 4: Wii Edition Türkçe Yama">',
           '      <option name="Türkçe yama" id="tr_yama" default="1">',
           '        <choice name="Açık"><patch id="tr_patch" /></choice>','      </option>',
           '    </section>','  </options>','  <patch id="tr_patch">',
           '    <!-- SS/eng metinleri + _p fontları (Türkçe glifler) + Wii güvenlik ekranı -->']
    for p in files:
        if "HomeButton2" in p.parts:continue  # HOME aşağıda
        rel=p.relative_to(Y.YAMA).as_posix()
        disc=Y.riivolution_xml.disc_yolu(rel,env)
        lines.append(f'    <file disc="{escape(disc)}" external="{escape(Y.ID6+"/"+rel)}" />')
    for name,t in sorted(TARGETS.items()):
        disc=Y.riivolution_xml.disc_yolu("files/Evd/"+name,env)
        p=Y.YAMA/"overlays"/(name+".en.bin")
        assert p.stat().st_size==t[6]
        lines.append(f'    <file disc="{escape(disc)}" external="{Y.ID6}/overlays/{name}.en.bin" offset="{hex(t[5])}" length="{hex(t[6])}" resize="false" />')
    for key,t in sorted(das.TARGETS.items()):
        name,_=key
        disc=Y.riivolution_xml.disc_yolu("files/Etc/"+name,env)
        p=Y.YAMA/"overlays"/das.filename(key)
        assert p.stat().st_size==t[3]
        lines.append(f'    <file disc="{escape(disc)}" external="{Y.ID6}/overlays/{das.filename(key)}" offset="{hex(t[2])}" length="{hex(t[3])}" resize="false" />')
    for r in ss_rows:
        disc=Y.riivolution_xml.disc_yolu("files/SS/eng/"+r['file'],env)
        p=Y.YAMA/"overlays"/ss.filename(r);assert p.stat().st_size==int(r['length'])
        lines.append(f'    <file disc="{escape(disc)}" external="{Y.ID6}/overlays/{ss.filename(r)}" offset="{hex(int(r["absolute"]))}" length="{hex(int(r["length"]))}" resize="false" />')
    # HOME: arşiv özgün boyunda (büyüyünce belleğe sığmıyor), metinler ayrı csv dosyalarında
    for n,kaynak in (("homeBtn_ENG.arc","files"),("home.csv","files/DATA/files"),("home_nosave.csv","files/DATA/files")):
        lines.append(f'    <file disc="/Wii/HomeButton2/{n}" external="{Y.ID6}/{kaynak}/Wii/HomeButton2/{n}" />')
    lines+=["  </patch>","</wiidisc>"]
    path=Y.YAMA.parent/(Y.ID6+".xml")
    path.write_bytes(("\n".join(lines)+"\n").encode("utf-8"))
    return path
