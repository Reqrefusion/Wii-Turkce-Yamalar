# -*- coding: utf-8 -*-
"""SUPP01 — Wii Party bağımsız doğrulama."""
import collections
import csv
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
import brfnt_kapsama as BK  # noqa: E402
import lz77  # noqa: E402
import brfnt_tr as BT  # noqa: E402
from font_dogrula import verify_archive

KOK = Path.home() / "AppData/Local/Temp/opencode/wii/SUPP01/kaynak/DATA/files"
SRC_MESS = KOK / "locale/en_EU/mess.bin"
SRC_TB = KOK / "system/window/text_box.arc.lz"
RI = OYUN / "yama" / "riivolution" / "SUPP01"
XML = OYUN / "yama" / "riivolution" / "SUPP01.xml"
CSV = OYUN / "ceviri" / "mess.csv"
DST_MESS = RI / "files" / "locale" / "en_EU" / "mess.bin"
DST_TB = RI / "files" / "system" / "window" / "text_box.arc.lz"
TEXT_BAS, BLOB_BAS = 0x1C430, 0x58050

hata = []
def chk(cond, msg):
    if not cond:
        hata.append(msg)

# ---- mess.bin
sb = SRC_MESS.read_bytes(); db = DST_MESS.read_bytes()
rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
n = struct.unpack_from(">I", sb, 8)[0]
chk(sb[:4] == b"XMSG" and db[:4] == b"XMSG", "XMSG imzası")
chk(struct.unpack_from(">I", sb, 8)[0] == struct.unpack_from(">I", db, 8)[0] == 4390, "kayıt sayısı")
chk(sb[:12] == db[:12], "başlık")
chk(sb[12 + 16 * n:TEXT_BAS] == db[12 + 16 * n:TEXT_BAS], "ASCII havuzu/tablo sonu")
sblob = sb[BLOB_BAS:]; dblob = db[len(db) - len(sblob):]
chk(sblob == dblob, "blob havuzu")
se = [struct.unpack_from(">4I", sb, 12 + 16 * i) for i in range(n)]
de = [struct.unpack_from(">4I", db, 12 + 16 * i) for i in range(n)]
def oku(b, ptr):
    end = BLOB_BAS if b is sb else len(db) - len(dblob)
    assert TEXT_BAS <= ptr < end and ptr % 2 == 0
    e = ptr
    while e + 2 <= end and b[e:e+2] != b"\0\0": e += 2
    assert e + 2 <= end
    return b[ptr:e].decode("utf-16-be")
order = []
seen = {}
for _, t, _, _ in se:
    if t not in seen:
        seen[t] = len(order); order.append(t)
chk(len(order) == len(rows) == 3449, ("CSV satır sayısı", len(order), len(rows)))
TOK = re.compile(r"\\\[[^\\]*\\\]|\\\[|\\\]|\[c:#[0-9a-fA-F]{8}\]|\[/r\]|\[r:[^\]]*\]|%[0-9.]*[a-zA-Z]|\{[^}]*\}")
JP = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
chk(len({e[0] for e in se}) == len(se), "ad işaretçileri")
for i,(name,text,key,blob) in enumerate(se):
    for ptr in (name,key):
        chk(12+16*n<=ptr<TEXT_BAS and sb.find(b"\0",ptr,TEXT_BAS)!=-1,("ASCII pointer",i))
    chk(TEXT_BAS<=text<BLOB_BAS and text%2==0,("source text pointer",i))
chk(len(set(e[1] for e in de))==len(order),"output alias count")
alias={};reverse={}
physical_changed=0;controls=0
for i, (s, d) in enumerate(zip(se, de)):
    chk(s[0] == d[0] and s[2] == d[2], ("kayıt alanları", i))
    delta = len(db) - len(sb)
    chk(BLOB_BAS <= s[3] < len(sb) and d[3] == s[3] + delta
        and len(db) - len(dblob) <= d[3] < len(db)
        and sb[s[3]:] == db[d[3]:], ("blob pointer", i))
    idx = seen[s[1]]
    r = rows[idx]
    chk(int(r["ID"]) == idx, ("CSV ID", idx))
    chk(oku(sb, s[1]) == r["EN"], ("EN", idx))
    chk(oku(db, d[1]) == r["TR"], ("TR", idx))
    chk(alias.setdefault(s[1],d[1])==d[1] and reverse.setdefault(d[1],s[1])==s[1],("alias mapping",i))
    physical_changed+=oku(sb,s[1])!=oku(db,d[1])
    japanese=bool(JP.search(r['EN']))
    def sig(t):return collections.Counter(x for x in TOK.findall(t) if not japanese or (not x.startswith('[r:') and x!='[/r]'))
    chk(sig(r['EN'])==sig(r['TR']),("belirteç",idx));controls+=sum(sig(r['EN']).values())
# yeni metin havuzu: tüm metin işaretçileri TEXT_BAS'tan başlayıp kesintisiz havuzu doldurmalı
sirasiz = sorted(set(d[1] for d in de))
beklenen = TEXT_BAS
for ptr in sirasiz:
    chk(ptr == beklenen, ("metin havuzu boşluk", hex(ptr), hex(beklenen)))
    beklenen = ptr + len(oku(db, ptr).encode("utf-16-be")) + 2
chk(beklenen == len(db) - len(dblob), ("metin havuzu sonu", hex(beklenen), hex(len(db) - len(dblob))))

# ---- font (text_box.arc.lz)
sraw = lz77.ac(SRC_TB.read_bytes())
draw = lz77.ac(DST_TB.read_bytes())
chk(len(sraw) == len(draw), "arc boyutu")
sboy = struct.unpack_from(">I", sraw, 0x64)[0]
dboy = struct.unpack_from(">I", draw, 0x64)[0]
chk(sboy == dboy == len(draw) - 0x240, "font node boyutu")
chk(draw[:0x240] == sraw[:0x240], "arc başlığı/brlyt")
sfont = sraw[0x240:0x240 + sboy]; dfont = draw[0x240:0x240 + dboy]
chk(sfont[:4] == dfont[:4] == b"RFNT", "RFNT imzası")
sbl = BK.bloklar(sfont); dbl = BK.bloklar(dfont)
chk([(t, b) for t, o, b in sbl] == [(t, b) for t, o, b in dbl], "RFNT blok düzeni")
scmap = BK.cmap_oku(sfont, sbl); dcmap = BK.cmap_oku(dfont, dbl)
kullanilan = set(ch for r in rows for ch in r["TR"]) - {"\n", "\r", "\t"}
verify_archive(sraw,draw,"wbf1.brfnt",kullanilan)
from font_varliklari import plans,sha
chk(sha(SRC_TB.read_bytes())==plans()["wbf1.brfnt"]["source_lz_sha256"],"native source archive hash")
eksik = sorted(ch for ch in kullanilan if ord(ch) not in dcmap)
chk(not eksik, ("font kapsamı eksik", "".join(eksik)))
for ch in "ğĞıİşŞ":
    chk(ord(ch) in dcmap, ("Türkçe kod yok", ch))
f = BT.Font(dfont)
chk(len(dfont) == len(sfont), "font boyu değişmedi")
# Türkçe gliflerin gerçekten çizilmiş (boş olmayan) matrisi olmalı ve kaynak harften farklı olmalı
for tr, kay in zip("ğĞıİşŞ", "gGiIsS"):
    gid = dcmap[ord(tr)]
    mat = f.matris(gid)
    chk(any(any(row) for row in mat), ("boş glif", tr))
    chk(mat != f.matris(dcmap[ord(kay)]), ("kaynakla aynı glif", tr))
    chk(gid not in [scmap[ord(c)] for c in kullanilan if ord(c) in scmap and scmap[ord(c)] == gid and c != tr], ("kullanılan karakterle aynı yuva", tr))

# ---- XML
root = ET.parse(XML).getroot()
__import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
import strap_ortak  # ortak bilek kayışı ekranı ayrı denetlenir
strap_ortak.dogrula("SUPP01")
for yama_dugumu in root.findall("patch"):
    for n in [n for n in yama_dugumu.findall("file") if strap_ortak.strap_mi(n.get("disc"))]:
        yama_dugumu.remove(n)
chk(root.find(".//id").get("game") == "SUPP", "XML game id")
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob("*") if p.is_file() and not strap_ortak.strap_mi(p))
xml_dosyalar = sorted(e.get("external") for e in root.findall(".//file"))
chk(dosyalar == xml_dosyalar == ["SUPP01/files/locale/en_EU/mess.bin", "SUPP01/files/system/window/text_box.arc.lz"], ("XML dosyalar", xml_dosyalar))
chk(sorted(e.get("disc") for e in root.findall(".//file")) == ["/locale/en_EU/mess.bin", "/system/window/text_box.arc.lz"], "XML disc")

print("mess.bin:", len(sb), "->", len(db), "kayıt", n, "benzersiz", len(order), "fiziksel fark", physical_changed, "EN!=TR",sum(r["EN"]!=r["TR"] for r in rows), "kontrol belirteci",controls)
print("font:", len(sfont), "bayt, cmap", len(scmap), "->", len(dcmap), "TR kapsam dışı:", "".join(eksik))
print("arc:", len(sraw), "lz", SRC_TB.stat().st_size, "->", DST_TB.stat().st_size)
print("XML dosyalar:", xml_dosyalar)
print("HATA", len(hata))
for h in hata[:20]:
    print(" -", h)
sys.exit(1 if hata else 0)
