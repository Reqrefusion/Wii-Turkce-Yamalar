# -*- coding: utf-8 -*-
"""R6OP78 — Cars Race-O-Rama bağımsız yama doğrulaması."""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

import struct
import tempfile
OYUN = Path(__file__).resolve().parent.parent
KAYNAK_ARC = Path(tempfile.gettempdir()) / "opencode/wii/R6OP78/kaynak/DATA/files/E.arc"
RI = OYUN / "yama/riivolution"
RI_KLASOR = RI / "R6OP78"
TR_KODLAR = tuple(map(ord, "ğĞıİşŞ"))

class U8:
    def __init__(self, data):
        self.ham = data
        assert data[:4] == bytes.fromhex("55aa382d")
        self.root,self.hs,self.do = struct.unpack_from(">3I",data,4)
        self.n = struct.unpack_from(">I",data,self.root+8)[0]
        start=self.root+12*self.n
        assert start <= self.root+self.hs <= self.do <= len(data)
        self.strtab=data[start:self.root+self.hs]
        self.nodes=[];self.veriler={}; stack=[(0,self.n)]
        for i in range(self.n):
            word,off,size=struct.unpack_from(">3I",data,self.root+12*i)
            typ,nameoff=word>>24,word&0xffffff
            end=self.strtab.index(b"\0",nameoff)
            name=self.strtab[nameoff:end].decode("utf8")
            self.nodes.append((typ,name,off,size,nameoff))
            if i==0:assert typ==1 and off==0 and size==self.n;continue
            while i >= stack[-1][1]:stack.pop()
            if typ==1:
                assert off==stack[-1][0] and i<size<=stack[-1][1]
                stack.append((i,size))
            else:
                assert typ==0 and self.do<=off<=len(data) and off+size<=len(data)
                self.veriler[i]=data[off:off+size]

def loc_bin_coz(data):
    end=int.from_bytes(data[:4],"little")+4
    assert data[4:6]==b"\xff\xfe" and 6<=end<=len(data)
    raw=[];start=6
    for pos in range(6,end,2):
        if data[pos:pos+2]==b"\0\0":
            value=data[start:pos]
            raw.append(value.decode("ascii") if value and set(value)=={88} else value.decode("utf-16-le"))
            start=pos+2
    assert start==end
    p=end;results=[];si=0
    while p<len(data):
        dynamic,n=data[p:p+2];p+=2
        links=list(struct.unpack_from("<"+"I"*n,data,p));p+=4*n
        positions=list(struct.unpack_from("<"+"H"*n,data,p));p+=2*n
        m=data[p];p+=1
        backward=list(struct.unpack_from("<"+"I"*m,data,p));p+=4*m
        results.append(dict(Value=raw[si],IsDynamic=dynamic,Appends=links,AtPositions=positions,CopiedToEnd=raw[si+1] if n else None,IsAppendedTo=backward))
        si+=1+bool(n)
    assert p==len(data) and si==len(raw)
    for i,e in enumerate(results):
        for k in e["Appends"]:
            assert i in results[k]["IsAppendedTo"]
    return results

def cel_coz(data):
    n=int.from_bytes(data[8:12],"little"); p=46; records=[]
    while len(records)<n:
        c=int.from_bytes(data[p:p+2],"little")
        coords=struct.unpack_from("<4f",data,p+4)
        metrics=struct.unpack_from("<5H",data,p+24)
        records.append((p,c,coords,metrics))
        p+=34+4*metrics[-1]
    assert p<=len(data)
    return records,p

def gct_ci8_coz(data):
    assert int.from_bytes(data[4:8],"big")==0x3a
    n=int.from_bytes(data[8:12],"big")
    w,h=struct.unpack_from(">II",data,0x210)
    size=int.from_bytes(data[0x220:0x224],"big")
    assert size==w*h and 0x224+size<=len(data)
    # CI8 tile-order to scanline order, using reshape not producer indexing.
    img=np.frombuffer(data,dtype=np.uint8,count=size,offset=0x224)
    return img.reshape(h//4,w//8,4,8).transpose(0,2,1,3).reshape(h,w),w,h,n


hata = []
def chk(kosul, mesaj):
    if not kosul:
        hata.append(mesaj)

CSV = OYUN / "ceviri" / "metinler.csv"
YAMA_ARC = RI_KLASOR / "files" / "E.arc"
XML = RI / "R6OP78.xml"

with open(CSV, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
by = {}
for r in rows:
    by.setdefault(r["Dosya"], {})[int(r["Sira"])] = r

kay = U8(KAYNAK_ARC.read_bytes())
yam = U8(YAMA_ARC.read_bytes())
chk(kay.n == yam.n, f"düğüm sayısı {kay.n} != {yam.n}")
chk(kay.root == yam.root and kay.hs == yam.hs and kay.do == yam.do and kay.strtab == yam.strtab, "U8 başlık / isim tablosu")
chk(kay.root + kay.hs <= kay.do and yam.root + yam.hs <= yam.do, "U8 nispi başlık sınırı")
chk(kay.ham[:4] == yam.ham[:4] and kay.ham[:4] == b"U\xaa8-", "U8 sihri")
for i in range(min(kay.n, yam.n)):
    chk(kay.nodes[i][0] == yam.nodes[i][0] and kay.nodes[i][1] == yam.nodes[i][1] and (kay.nodes[i][0]==0 or kay.nodes[i]==yam.nodes[i]),
        f"düğüm {i} ad/tip değişti")

degisen = set()
# --- metinler ---
metin_dosya = 0
metin_giris = 0
for i in range(kay.n):
    typ, ad, off, size, noff = kay.nodes[i]
    if typ != 0 or not (ad.startswith("E_L_") and ad.endswith(".bin")):
        continue
    metin_dosya += 1
    degisen.add(i)
    base = ad[4:-4]
    src_e = loc_bin_coz(kay.veriler[i])
    dst_e = loc_bin_coz(yam.veriler[i])
    chk(len(src_e) == len(dst_e) == len(by.get(base, {})), f"{base}: giriş sayısı")
    chk(by.get(base) is not None, f"{base}: CSV yok")
    for si, (a, b) in enumerate(zip(src_e, dst_e)):
        r = by[base][si]
        metin_giris += 1
        chk(a["Value"] == r["EN"], f"{base}[{si}] kaynak EN")
        chk(b["Value"] == r["TR"], f"{base}[{si}] TR uyuşmazlığı")
        chk((a.get("CopiedToEnd") or "") == r["EkEN"], f"{base}[{si}] EkEN")
        chk((b.get("CopiedToEnd") or "") == r["EkTR"], f"{base}[{si}] EkTR uyuşmazlığı")
        for k in ("IsDynamic", "Appends", "IsAppendedTo"):
            chk(a.get(k) == b.get(k), f"{base}[{si}] {k} değişti")
        expected_pos = [int(x) for x in r["EkTRKonum"].split(";") if x]
        chk(b["AtPositions"] == expected_pos, f"{base}[{si}] dinamik ekleme konumu")
        chk(len(expected_pos) == len(a["Appends"]) and expected_pos == sorted(expected_pos) and all(0 <= v <= len(r["EkTR"].encode("utf-16-le"))//2 for v in expected_pos), f"{base}[{si}] dinamik konum sınırı")
        en, tr = r["EN"], r["TR"]
        if en and set(en)=={"X"}:
            if a["Appends"]:
                source_size=len(r["EkEN"].encode("utf-16-le"))+sum(len(src_e[k]["Value"]) for k in a["Appends"])
                target_size=len(r["EkTR"].encode("utf-16-le"))+sum(len(dst_e[k]["Value"]) for k in b["Appends"])
                chk(en=="X"*source_size and tr=="X"*target_size, f"{base}[{si}] dinamik tampon formülü")
            else:
                chk(en == tr, f"{base}[{si}] dinamik sabit tampon")
        chk(bool(en) == bool(tr) or not en, f"{base}[{si}] boş metin")
        tok = re.compile(r"\{\{[^{}]*\}\}|%[sdif]|%%")
        chk(sorted(tok.findall(en)) == sorted(tok.findall(tr)), f"{base}[{si}] Token farkı")
        chk(tok.findall(r["EkEN"]) == tok.findall(r["EkTR"]), f"{base}[{si}] eklenen token farkı")
        chk(r["EkEN"].count("\r") == r["EkTR"].count("\r") and r["EkEN"].count("\n") == r["EkTR"].count("\n"), f"{base}[{si}] eklenen satır sonu")
        chk(en.count("\r") == tr.count("\r") and en.count("\n") == tr.count("\n"),
            f"{base}[{si}] satır sonu farkı")
        chk(not any(ord(c) < 32 and c not in "\r\n\t" for c in tr), f"{base}[{si}] kontrol karakteri")

# --- fontlar ---
cel_esle = {
    "18_BodegaSans-Medium.cel": "18_BodegaSans-Medium.gct",
    "18_BodegaSans-Medium_3D.cel": "18_BodegaSans-Medium.gct",
    "18_BodegaSans-Medium_popup.cel": "18_BodegaSans-Medium.gct",
    "18_BodegaSans-Medium_trc.cel": "18_BodegaSans-Medium.gct",
    "FE_GarageGothicBlack.cel": "FE_GarageGothicBlack.gct",
    "FE_GarageGothicBlack_3D.cel": "FE_GarageGothicBlack.gct",
}
isim = {}
for i in range(kay.n):
    if kay.nodes[i][0] == 0:
        isim.setdefault(kay.nodes[i][1], []).append(i)
desteklenen = set()
font_dosya = 0
for cel_ad, gct_ad in cel_esle.items():
    ci, gi = isim[cel_ad][0], isim[gct_ad][0]
    degisen.add(ci); degisen.add(gi)
    font_dosya += 1
    sg, dg = kay.veriler[gi], yam.veriler[gi]
    sc, dc = kay.veriler[ci], yam.veriler[ci]
    import os
    if os.environ.get("R6OP78_FONT_MODE")!="generated":
        from font_work import validate
        validate(sg,sc,dg,dc)
    chk(len(sg) == len(dg), f"{gct_ad}: boyut değişti")
    chk(sg[:0x224] == dg[:0x224], f"{gct_ad}: başlık/palet değişti")
    chk(len(sc) == len(dc), f"{cel_ad}: boyut değişti")
    s_idx, W, H, _ = gct_ci8_coz(sg)
    d_idx, W2, H2, _ = gct_ci8_coz(dg)
    chk((W, H) == (W2, H2), f"{gct_ad}: ölçü")
    s_recs, s_son = cel_coz(sc)
    d_recs, d_son = cel_coz(dc)
    chk(len(s_recs) == len(d_recs) and s_son == d_son, f"{cel_ad}: kayıt sayısı/sonu")
    s_by = {r[1]: r for r in s_recs}
    d_by = {r[1]: r for r in d_recs}
    donors = {191, 193, 204, 161, 223, 245}
    for kod in donors:
        chk(kod not in d_by, f"{cel_ad}: eski bağış kodu {kod} hâlâ var")
        chk(kod in s_by, f"{cel_ad}: kaynakta bağış kodu {kod} yok")
    desteklenen = set(d_by.keys()) if not desteklenen else desteklenen & set(d_by.keys())
    for kod in TR_KODLAR:
        chk(kod in d_by, f"{cel_ad}: Türkçe kod U+{kod:04X} yok")
        if kod not in d_by:
            continue
        pos, _, fl, f = d_by[kod]
        x0, y0, x1, y1 = (int(round(v * 256)) for v in fl)
        chk(0 <= x0 < x1 <= W and 0 <= y0 < y1 <= H, f"{cel_ad}: U+{kod:04X} dikdörtgeni dışarıda")
        parca = d_idx[y0:y1, x0:x1]
        chk(int((parca > 0).sum()) > 20, f"{cel_ad}: U+{kod:04X} glifi boş ({int((parca>0).sum())})")
        if kod in (0x011F, 0x011E):
            satirlar = np.where((parca > 0).any(axis=1))[0]
            chk(len(satirlar) > 0 and int(satirlar[0]) <= 6, f"{cel_ad}: U+{kod:04X} breve üstte değil")
        # desteklenen kod kümesi
        desteklenen.add(kod)
    # eski kayıtlar korunmuş mu (bağışlar hariç)
    for kod, r in s_by.items():
        if kod in donors or kod == 0:
            continue
        chk(kod in d_by, f"{cel_ad}: eski kod U+{kod:04X} silinmiş")
        if kod in d_by:
            chk(r[2] == d_by[kod][2] and r[3][:4] == d_by[kod][3][:4], f"{cel_ad}: U+{kod:04X} metrik değişti")
            x0, y0, x1, y1 = (int(round(v * 256)) for v in r[2])
            chk(np.array_equal(s_idx[y0:y1, x0:x1], d_idx[y0:y1, x0:x1]),
                f"{cel_ad}: U+{kod:04X} bitmap değişti")
    # bağış kutuları dışında bitmap farkı olmamalı
    s2 = s_idx.copy()
    for kod in donors:
        _, _, fl, _ = s_by[kod]
        x0, y0, x1, y1 = (int(round(v * 256)) for v in fl)
        s2[y0:y1, x0:x1] = d_idx[y0:y1, x0:x1]
    chk(np.array_equal(s2, d_idx), f"{gct_ad}: bağış kutuları dışında piksel değişmiş")

# metinlerde kullanılan tüm karakterler fontta desteklenmeli
tr_karakter = set()
for r in rows:
    for s in (r["TR"], r["EkTR"]):
        tr_karakter |= set(s)
tr_karakter -= set("\r\n\t")
eksik = sorted(c for c in tr_karakter if ord(c) not in desteklenen)
chk(not eksik, f"fontta olmayan Türkçe/metin karakterleri: {[hex(ord(c)) for c in eksik[:20]]}")

# değişmeyen dosyalar bayt bayt aynı olmalı
for i in range(kay.n):
    if kay.nodes[i][0] != 0 or i in degisen:
        continue
    chk(kay.veriler[i] == yam.veriler[i], f"beklenmedik değişiklik: {kay.nodes[i][1]}")

# --- XML ---
chk(XML.exists(), "XML yok")
if XML.exists():
    kok = ET.parse(XML).getroot()
    chk(kok.tag == "wiidisc", "XML kökü")
    oid = kok.find("id")
    chk(oid is not None and oid.get("game") == "R6OP", "XML oyun kimliği")
    dosyalar = kok.findall("./patch/file")
    chk([x.get("disc") for x in dosyalar[1:]] == ["/Res/Data/E/UI/Tex/load_legal.gcn.res", "/Res/Data/E/UI/Tex/load_legal_w.gcn.res"], "yasal resim dosyaları (yasal_resim.py)")
    chk(len(dosyalar) == 3, f"XML dosya sayısı {len(dosyalar)}")
    if dosyalar:
        d = dosyalar[0]
        chk(d.get("disc") == "/E.arc", "XML disc yolu")
        chk(d.get("external") == "R6OP78/files/E.arc", "XML external yolu")
        chk((RI_KLASOR / d.get("external").split("/", 1)[1]).exists(), "XML hedef dosyası yok")

print(f"Metin dosyası: {metin_dosya}, giriş: {metin_giris}")
print(f"Font: {font_dosya} CEL + 2 GCT (6 Türkçe glif: ğ Ğ ı İ ş Ş)")
print(f"Yama: E.arc {len(yam.ham)} bayt, {len(rows)} CSV satırı, benzersiz EN: {len(set(r['EN'] for r in rows))}")
if hata:
    print("HATA", len(hata))
    for h in hata[:40]:
        print(" -", h)
    sys.exit(1)
print("HATA 0")
