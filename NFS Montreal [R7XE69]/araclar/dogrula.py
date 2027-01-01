# -*- coding: utf-8 -*-
"""R7XE69 — Need for Speed: Nitro bağımsız doğrulama."""
import csv
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
TEMP = Path.home() / "AppData/Local/Temp"
KOK = TEMP / "opencode" / "wii" / "R7XE69" / "kaynak" / "DATA" / "files"
SRC_EN = KOK / "LANGUAGES" / "English_Global.bin"
SRC_LB = KOK / "LANGUAGES" / "Labels_Global.bin"
SRC_BUN = KOK / "GLOBAL" / "GLOBALB.BUN"
RI = OYUN / "yama" / "riivolution" / "R7XE69"
XML = OYUN / "yama" / "riivolution" / "R7XE69.xml"
CSV = OYUN / "ceviri" / "English_Global.csv"
DST_EN = RI / "files" / "LANGUAGES" / "English_Global.bin"
DST_BUN = RI / "files" / "GLOBAL" / "GLOBALB.BUN"
DST_LZC = RI / "files" / "GLOBAL" / "GlobalB.lzc"
TR_KOD = {"ğ": 0x87, "Ğ": 0x88, "ı": 0x89, "İ": 0x8A, "ş": 0x8B, "Ş": 0x8C}
ATLAS_KAYMA = 0x4478

hata = []
def chk(cond, msg):
    if not cond:
        hata.append(msg)


def jdlz_ac(veri):
    if veri[:4] != b"JDLZ" or veri[4] != 2:
        raise ValueError("JDLZ başlığı")
    boyut, sik = struct.unpack_from("<II", veri, 8)
    chk(sik == len(veri), ("lzc paket boyu", sik, len(veri)))
    p = 16; out = bytearray(); f1 = f2 = 1
    while p < len(veri) and len(out) < boyut:
        if f1 == 1:
            f1 = veri[p] | 0x100; p += 1
        if f2 == 1:
            f2 = veri[p] | 0x100; p += 1
        if f1 & 1:
            if f2 & 1:
                ln = (((veri[p] & 0xF0) << 4) | veri[p + 1]) + 3
                dist = (veri[p] & 15) + 1
            else:
                ln = (veri[p] & 31) + 3
                dist = (((veri[p] & 0xE0) << 3) | veri[p + 1]) + 17
            p += 2
            for _ in range(ln):
                out.append(out[-dist])
            f2 >>= 1
        else:
            out.append(veri[p]); p += 1
        f1 >>= 1
    return bytes(out)


def g_oku(ham):
    magic, h1, n, h3, h4 = struct.unpack_from("<5I", ham, 0)
    base = 0x24 + n * 8
    ent = [struct.unpack_from("<II", ham, 0x24 + i * 8) for i in range(n)]
    return magic, h1, n, base, ent


def g_metin(ham, base, off):
    e = ham.find(b"\0", base + off)
    return ham[base + off:e]


def tr_bayt(metin):
    out = bytearray()
    for ch in metin:
        if ch in TR_KOD:
            out.append(TR_KOD[ch])
        else:
            out.extend(ch.encode("latin-1"))
    return bytes(out)


def gx_coz(ham):
    img = [[0] * 512 for _ in range(256)]
    for ty in range(32):
        for tx in range(64):
            blk = ham[(ty * 64 + tx) * 32:(ty * 64 + tx) * 32 + 32]
            for ry in range(8):
                for rx in range(0, 8, 2):
                    b = blk[ry * 4 + rx // 2]
                    img[ty * 8 + ry][tx * 8 + rx] = b >> 4
                    img[ty * 8 + ry][tx * 8 + rx + 1] = b & 15
    return img


def bun_parcala(ham):
    p = 0; out = []
    while p + 8 <= len(ham):
        a, c = struct.unpack_from("<II", ham, p)
        if p + 8 + c > len(ham):
            raise ValueError("BUN taşma")
        out.append((a, bytes(ham[p + 8:p + 8 + c])))
        p += 8 + c
    chk(p == len(ham), "BUN artık")
    return out


def fntg_oku(f):
    chk(f[:4] == b"FNTG", "FNTG imzası")
    cnt = struct.unpack_from(">H", f, 0x0A)[0]
    ct, kt = struct.unpack_from(">II", f, 0x14)
    recs = [struct.unpack_from(">HBBHHbbbBHH", f, ct + i * 16) for i in range(cnt)]
    return cnt, ct, kt, recs


# ---------------- 1) metin tablosu ----------------
rows = list(csv.DictReader(CSV.open(encoding="utf-8-sig", newline="")))
s = SRC_EN.read_bytes(); d = DST_EN.read_bytes()
sm, sh1, sn, sbase, sent = g_oku(s)
dm, dh1, dn, dbase, dent = g_oku(d)
chk(sm == dm == 0x39000 and sn == dn == len(rows) == 1402, "başlık/kayıt sayısı")
chk([h for h, _ in sent] == [h for h, _ in dent], "hash tablosu değişmemeli")
lb = SRC_LB.read_bytes(); _, _, _, lbase, lent = g_oku(lb)
chk([h for h, _ in lent] == [h for h, _ in sent], "Labels/metin hash sırası")

TOK = re.compile(r"%(?:\d+|[sdif]|%)|[\x01-\x1f\x7f-\x9f]|\^")
KOD = re.compile(r"[\x80-\x9f]")
font_kapsam = set(range(0x20, 0x7F)) | set(range(0xA0, 0x100)) | set(range(0x80, 0x100))
for i, r in enumerate(rows):
    chk(int(r["ID"]) == i, ("CSV ID", i))
    eski_b = g_metin(s, sbase, sent[i][1])
    yeni_b = g_metin(d, dbase, dent[i][1])
    chk(eski_b == r["EN"].encode("latin-1"), ("EN kaynak", i))
    chk(yeni_b == tr_bayt(r["TR"]), ("TR bayt", i))
    chk(TOK.findall(r["EN"]) == TOK.findall(r["TR"]), ("sıralı yer tutucu/kontrol", i, r["KEY"]))
    chk(g_metin(lb,lbase,lent[i][1]).decode("latin1")==r["KEY"],("CSV KEY",i))
    chk(r["EN"].startswith("*")==r["TR"].startswith("*"),("UI işareti",i))
    chk(re.findall(r"[\x80-\x9f]", r["EN"]) == re.findall(r"[\x80-\x9f]", r["TR"]), ("kontrol kodu", i, r["KEY"]))
    for ch in r["TR"]:
        chk(ord(ch) < 128 or ch in TR_KOD or ord(ch) in font_kapsam, ("TR karakter kapsam", i, ch))
# havuz: tüm işaretçiler kesintisiz yeni havuzu doldurmalı
sirasiz = sorted(set(off for _, off in dent))
beklenen = 0
for off in sirasiz:
    chk(off == beklenen, ("metin havuzu boşluk", hex(off), hex(beklenen)))
    beklenen = off + len(g_metin(d, dbase, off)) + 1
# kuyruk (gömülü font/veri) bayt bayt korunmalı
sm_end = max(sbase + off + len(g_metin(s, sbase, off)) + 1 for _, off in sent)
dm_end = max(dbase + off + len(g_metin(d, dbase, off)) + 1 for _, off in dent)
# First chunk size, native aligned following chunks and exact tail.
sc,dc=sh1+8,dh1+8
chk(sm_end<=sc<=len(s) and dm_end<=dc<=len(d), "Global metin sınırı")
chk(sc%32==dc%32==0 and not any(s[sm_end:sc]) and not any(d[dm_end:dc]),"Global hizalama/dolgu")
chk(s[sc:]==d[dc:], ("metin kuyruğu korunmadı",len(s)-sc,len(d)-dc))
def chunks(b):
    out=[];p=0
    while p+8<=len(b):
        tag,size=struct.unpack_from("<II",b,p)
        if p+8+size>len(b):raise ValueError("Global parça taşma")
        out.append((tag,b[p+8:p+8+size]));p+=8+size
    chk(p==len(b),"Global parça artığı")
    return out
chk(chunks(s)[1:]==chunks(d)[1:],"Global sonraki kaynak parçaları değişti")
chk(len({o for _,o in sent})==len({o for _,o in dent}),"Global paylaşılan metin ofsetleri")
chk(s[:4] == d[:4] and s[8:0x24] == d[8:0x24], "başlık/isim alanı")

# ---------------- 2) BUN / font ----------------
sb = SRC_BUN.read_bytes(); db = DST_BUN.read_bytes()
sp = bun_parcala(sb); dp = bun_parcala(db)
chk(len(sp) == len(dp), ("BUN parça sayısı", len(sp), len(dp)))
chk([a for a, _ in sp] == [a for a, _ in dp], "BUN parça kimlikleri")

# değişen parçaları bul
degisen = [i for i, ((a, x), (b2, y)) in enumerate(zip(sp, dp)) if x != y]
chk(len(degisen) == 4, ("değişen parça sayısı", len(degisen), [hex(sp[i][0]) for i in degisen]))
for i in degisen:
    a, x = sp[i]; _, y = dp[i]
    if a == 0x30201:
        chk(x[:0x200] == y[:0x200], ("font ad alanı değişti", i))
        chk(len(y) == len(x) + 0x60, ("font parça boyu", i, len(x), len(y)))
    elif a == 0xB3300000:
        chk(len(x) == len(y), ("TPK boyu değişti", i))

# TPK atlaslarında boş alana yazıldığını ve eski gliflerin bozulmadığını doğrula
tpk_si = max((i for i, (a, x) in enumerate(sp) if a == 0xB3300000), key=lambda i: len(sp[i][1]))
tpk_s = sp[tpk_si][1]; tpk_d = dp[tpk_si][1]
# eski atlas tabanları (kaynak TPK içi)
sfont = {}
for i, (a, x) in enumerate(sp):
    if a == 0x30201:
        ad = x[:x.find(b"\0")].decode().lstrip("_").lower().replace("nfs", "")
        sfont[ad] = x[0x200:]
FONT_POS = {}
# TPK metadata kayıtlarından offsetleri oku
md = None
p = 0x38
while p + 8 <= len(tpk_s):
    a, c = struct.unpack_from("<II", tpk_s, p)
    if a == 0xB3310000:
        q = p + 8
        while q + 8 <= p + 8 + c:
            aa, cc = struct.unpack_from("<II", tpk_s, q)
            if aa == 0x33310004:
                md = (q + 8, cc)
            q += 8 + cc
    p += 8 + c
q, end = md[0] + 4, md[0] + md[1]
while q + 0x54 <= end:
    rid, tm, off, prev, f1, f2 = struct.unpack_from("<6I", tpk_s, q + 8)
    w, h = struct.unpack_from("<HH", tpk_s, q + 0x24)
    ln = tpk_s[q + 0x54]
    ad = bytes(tpk_s[q + 0x55:q + 0x55 + ln]).decode("latin1").rstrip("\0").upper()
    FONT_POS[ad] = (off, w, h)
    q += (0x54 + 1 + ln + 1 + 3) & ~3

TR_SIRA = "ğĞıİşŞ"
TR_KODLAR = [0x87, 0x88, 0x89, 0x8A, 0x8B, 0x8C]
for ad, tpkad, bg in [("bold", "_NFSBOLD", 15), ("cond", "_NFSCONDENSED", 8), ("med", "_NFSMEDIUM", 8)]:
    off, w, h = FONT_POS[tpkad]
    konum = off + ATLAS_KAYMA
    sa = tpk_s[konum:konum + 0x10000]; da = tpk_d[konum:konum + 0x10000]
    _diger = [(FONT_POS[k][0] + ATLAS_KAYMA) for k in ("_NFSBOLD", "_NFSCONDENSED", "_NFSMEDIUM") if k != tpkad]
    for _p, (_a, _b) in enumerate(zip(tpk_s, tpk_d)):
        if _a != _b:
            if not (konum <= _p < konum + 0x10000 or any(o <= _p < o + 0x10000 for o in _diger)):
                chk(False, (ad, "atlas dışı değişti", hex(_p))); break
    chk(len(sa) == 0x10000 and len(da) == 0x10000, (ad, "atlas boyu"))
    simg = gx_coz(sa); dimg = gx_coz(da)
    # font parçasını bul (aynı sıradaki)
    si = next(i for i, (a, x) in enumerate(sp) if a == 0x30201 and x[:x.find(b"\0")].decode().lstrip("_").lower() == "nfs" + {"bold": "bold", "cond": "condensed", "med": "medium"}[ad])
    sf = sp[si][1][0x200:]; df = dp[si][1][0x200:]
    scnt, sct, skt, srecs = fntg_oku(sf)
    dcnt, dct, dkt, drecs = fntg_oku(df)
    chk(dcnt == scnt + 6 == 204, (ad, "glif sayısı", dcnt))
    chk(dkt == dct + dcnt * 16, (ad, "kern ofseti", hex(dkt)))
    chk(df[dkt:] == sf[skt:], (ad, "kern tablosu korunmadı"))
    chk(df[:0x0a] == sf[:0x0a] and df[0x0c:0x18] == sf[0x0c:0x18] and df[0x1c:0x80] == sf[0x1c:0x80], (ad, "FNTG başlık alanları"))
    chk([r[0] for r in drecs] == sorted(r[0] for r in drecs), (ad, "kod sırası"))
    eski_kod = {r[0]: r for r in srecs}; yeni_kod = {r[0]: r for r in drecs}
    used={c for row in rows for c in tr_bayt(row["TR"])}-set(range(0x81,0x87))-set(range(0x20))
    chk(used<=set(yeni_kod),(ad,"font kapsama",sorted(used-set(yeni_kod))))
    for k, r in eski_kod.items():
        chk(k in yeni_kod and yeni_kod[k][1:] == r[1:], (ad, "eski glif kaydı değişti", hex(k)))
    # eski atlas pikselleri korunmalı (glif kutularında)
    eski_maske = [[False] * 512 for _ in range(256)]
    for r in srecs:
        idx, ww, hh, u, v, *_ = r
        if ww and hh:
            for y in range(v, v + hh):
                for x in range(u, u + ww):
                    eski_maske[y][x] = True
    for y in range(256):
        for x in range(512):
            if eski_maske[y][x]:
                chk(simg[y][x] == dimg[y][x], (ad, "eski glif pikseli değişti", x, y))
                if simg[y][x] != dimg[y][x]:
                    break
    for harf, kod in zip(TR_SIRA, TR_KODLAR):
        chk(kod in yeni_kod, (ad, "TR kod yok", hex(kod)))
        r = yeni_kod[kod]
        idx, ww, hh, u, v, pad, xo, yo, z, k0, adv = r
        chk(0 < ww and 0 < hh and u + ww <= 512 and v + hh <= 256, (ad, "glif sınır dışı", harf, u, v, ww, hh))
        chk(adv > 0 and adv < 60, (ad, "advance", harf, adv))
        # komşu glif kutularıyla çakışmamalı
        for r2 in drecs:
            if r2[0] == kod or not r2[1] or not r2[2]:
                continue
            ox = min(u + ww, r2[3] + r2[1]) - max(u, r2[3])
            oy = min(v + hh, r2[4] + r2[2]) - max(v, r2[4])
            chk(not (ox > 0 and oy > 0), (ad, "glif çakışması", harf, hex(r2[0])))
        mat = [dimg[v + y][u:u + ww] for y in range(hh)]
        chk(any(v2 != bg for row in mat for v2 in row), (ad, "boş glif", harf))
        # kaynak harften farklı olmalı
        kay = {"ğ": "g", "Ğ": "G", "ı": "i", "İ": "I", "ş": "s", "Ş": "S"}[harf]
        rk = yeni_kod[ord(kay)]
        mk = [simg[rk[4] + y][rk[3]:rk[3] + rk[1]] for y in range(rk[2])]
        chk(mat != mk, (ad, "kaynakla aynı glif", harf))

from native_font_inputs import verify as verify_native_inputs
try:
    verify_native_inputs(sb,db)
except (AssertionError,ValueError,OSError) as exc:
    chk(False,('editable native I4',repr(exc)))

# ---------------- 3) LZC ----------------
lzc = DST_LZC.read_bytes()
chk(jdlz_ac(lzc) == db, "GlobalB.lzc açılımı GLOBALB.BUN ile uyuşmuyor")
chk(struct.unpack_from("<II", lzc, 8) == (len(db), len(lzc)), "LZC başlık boyutları")

# ---------------- 4) XML ----------------
root = ET.parse(XML).getroot()
chk(root.find(".//id").get("game") == "R7XE", "XML oyun kimliği")
dosyalar = sorted(p.relative_to(RI.parent).as_posix() for p in RI.rglob("*") if p.is_file())
xml_dosyalar = sorted(e.get("external") for e in root.findall(".//file"))
chk(dosyalar == xml_dosyalar, ("XML dosya listesi", dosyalar, xml_dosyalar))
chk(sorted(e.get("disc") for e in root.findall(".//file")) ==
    ["/GLOBAL/GLOBALB.BUN", "/GLOBAL/GlobalB.lzc", "/LANGUAGES/English_Global.bin"], "XML disc yolları")

print("English_Global.bin:", len(s), "->", len(d), "kayıt", dn, "çevrilen", sum(1 for r in rows if r["EN"] != r["TR"]))
print("GLOBALB.BUN:", len(sb), "->", len(db), "değişen parça:", [(hex(sp[i][0]), len(sp[i][1]), len(dp[i][1])) for i in degisen])
print("GlobalB.lzc:", len(lzc), "açılım", len(db))
print("Fontlar: bold/cond/med 198 -> 204 glif, TR kodları", [hex(k) for k in TR_KODLAR])
print("XML dosyalar:", xml_dosyalar)
print("HATA", len(hata))
for h in hata[:25]:
    print(" -", h)
sys.exit(1 if hata else 0)
