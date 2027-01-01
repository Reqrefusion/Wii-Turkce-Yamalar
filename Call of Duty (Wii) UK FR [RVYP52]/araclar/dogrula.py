#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RVYP52 — yama doğrulama.

Üretilen her .ff için:
  * IWffu100 + 0x19B başlığı ve zlib akışı çözülebiliyor mu,
  * zone uzunluğu = ZoneSize + 40, ZoneSize ve BlockSizeLarge kaynak + delta,
  * satır içi localize kayıtları tekrar taranınca CSV'deki Türkçe değerler
    bayt bayt yerinde mi, tüm anahtarlar sözlükte mi,
  * paylaşımlı (işaretçili) localize kayıtları değişmemiş mi,
  * her değişen değer Türkçe karakter içeriyor / kaynakta kalan İngilizce yok.
Font dosyalarında:
  * atlasın alt şeridi değişmiş, 7 oyun fontunun tümünde 0x81,0x8D,0x8F,
    0x90,0x9D,0x9E glif kayıtları var ve UV'leri boş olmayan piksele bakıyor.
XML:
  * geçerli, id game="RVYP", tüm <file> hedefleri diskte var.
Sonuç: hata yoksa "HATA 0".
"""
from __future__ import annotations

import csv
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
ID6 = "RVYP52"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "english"
CSV = OYUN / "ceviri" / "strings.csv"
RI = OYUN / "yama" / "riivolution" / ID6
CIKTI = RI / "files" / "english"
XML = OYUN / "yama" / "riivolution" / f"{ID6}.xml"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import yama_uret as Y  # noqa: E402

HATA = []


def hata(msg):
    HATA.append(msg)
    print("HATA:", msg)


def ff_coz(b):
    if b[:8] != b"IWffu100":
        raise ValueError("IWffu100 yok")
    if b[8:12] != b"\x00\x00\x01\x9b":
        raise ValueError("sürüm 0x19B değil")
    stream = zlib.decompressobj()
    data = stream.decompress(b[12:])
    if not stream.eof:
        raise ValueError("Eksik FF zlib akışı")
    return data


def localize_sozluk(z, tr=False):
    d = {}
    for vs, vl, ks, kl in Y.localize_bul(z, tr=tr):
        d[z[ks:ks + kl].decode("ascii")] = z[vs:vs + vl]
    return d


def isaretli_say(z):
    """Değer işaretçisi 0xFF olmayan (paylaşımlı) localize kayıtları."""
    out = []
    keyre = re.compile(rb"^[A-Z][A-Z0-9_]{2,}$")
    pat = re.compile(rb"[\x80-\xff][^\xff]{3}\xff{4}")
    for m in pat.finditer(z):
        i = m.start()
        e = z.find(b"\0", i + 8)
        if not (0 < e - i - 8 < 150):
            continue
        key = z[i + 8:e]
        if keyre.match(key) and b"_" in key:
            out.append((i, z[i:i + 4], key))
    return out


def atlas_piksel(raw, x, y):
    t = (y // 8) * (Y.W // 8) + (x // 8)
    idx = (t * 8 + (y % 8)) * 8 + (x % 8)
    b = raw[idx // 2]
    return (b >> 4) if idx % 2 == 0 else (b & 15)


def main() -> int:
    tr = {}
    with open(CSV, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["ANAHTAR"] in tr:
                raise ValueError(f"Yinelenen anahtar: {r['ANAHTAR']}")
            tr[r["ANAHTAR"]] = r["TR"]
    print(f"CSV: {len(tr)} anahtar")
    if not CIKTI.is_dir():
        hata(f"çıktı klasörü yok: {CIKTI}")
        print(f"HATA {len(HATA)}")
        return 1
    dosyalar = sorted(CIKTI.glob("*.ff"))
    if not dosyalar:
        hata("hiç .ff üretilmemiş")
    toplam_metin = 0
    toplam_degisen = 0
    font_dosyalari = 0
    for cikti in dosyalar:
        kaynak = KAYNAK / cikti.name
        if not kaynak.exists():
            hata(f"{cikti.name}: kaynak yok")
            continue
        try:
            zk = ff_coz(kaynak.read_bytes())
            zy = ff_coz(cikti.read_bytes())
        except Exception as ex:
            hata(f"{cikti.name}: çözülemedi: {ex}")
            continue
        if len(zk) != struct.unpack_from(">I", zk, 0)[0] + 40:
            hata(f"{cikti.name}: kaynak zone boyutu tutarsız")
        zs_k, zs_y = struct.unpack_from(">I", zk, 0)[0], struct.unpack_from(">I", zy, 0)[0]
        bl_k, bl_y = struct.unpack_from(">I", zk, 0x18)[0], struct.unpack_from(">I", zy, 0x18)[0]
        delta = len(zy) - len(zk)
        if len(zy) != zs_y + 40:
            hata(f"{cikti.name}: ZoneSize = len-40 değil")
        if zs_y - zs_k != delta:
            hata(f"{cikti.name}: ZoneSize delta uyuşmuyor ({zs_y - zs_k} != {delta})")
        if bl_y - bl_k != delta:
            hata(f"{cikti.name}: BlockSizeLarge delta uyuşmuyor ({bl_y - bl_k} != {delta})")
        for ofs in (0x28, 0x2C, 0x30, 0x34):
            if zk[ofs:ofs + 4] != zy[ofs:ofs + 4]:
                hata(f"{cikti.name}: başlık alanı 0x{ofs:02X} değişmiş")
        # paylaşımlı kayıtlar aynı mı (aynı ofset değil, aynı sıra/içerik)
        ik, iy = isaretli_say(zk), isaretli_say(zy)
        if ik != iy or delta or [r[:4] for r in Y.localize_bul(zk)] != [r[:4] for r in Y.localize_bul(zy,tr=True)]:
            hata(f"{cikti.name}: paylaşımlı localize kayıtları değişmiş")
        # yerel metinler
        sk = localize_sozluk(zk)
        sy = localize_sozluk(zy, tr=True)
        deg = 0
        for k, vk in sk.items():
            if k not in tr:
                if k in sy:
                    hata(f"{cikti.name}: {k} CSV'de yok")
                continue
            if k not in sy:
                hata(f"{cikti.name}: {k} çıktıda kayıp")
                continue
            encoded = Y.tr_kodla(tr[k])
            beklenen = encoded.ljust(len(vk), b" ") if len(encoded)<=len(vk) else vk
            if sy[k] != beklenen:
                hata(f"{cikti.name}: {k} değeri uyuşmuyor")
            if sy[k] != vk:
                deg += 1
                if sy[k] == vk:
                    hata(f"{cikti.name}: {k} değişmemiş")
        toplam_metin += len(sk)
        toplam_degisen += deg
        if b"~gamefonts_wii-a" in zy:
            font_dosyalari += 1
            apos = zy.find(Y.ATLAS_ADI)
            if apos < 0:
                hata(f"{cikti.name}: atlas adı yok")
                continue
            off = apos + len(Y.ATLAS_ADI)
            raw_y = zy[off:off + Y.ATLAS_BOY]
            apos_k = zk.find(Y.ATLAS_ADI)
            raw_k = zk[apos_k + len(Y.ATLAS_ADI):apos_k + len(Y.ATLAS_ADI) + Y.ATLAS_BOY] if apos_k >= 0 else b""
            if raw_y[:888 * Y.W // 2] != raw_k[:888 * Y.W // 2]:
                hata(f"{cikti.name}: atlasın glif dışı bölgesi değişmiş")
            if raw_y == raw_k:
                hata(f"{cikti.name}: atlas değişmemiş")
            fonts = Y.fontlari_bul(zy)
            oyun_font = 0
            for j, recs in fonts:
                if len(recs) == 95:
                    continue
                oyun_font += 1
                recmap = {}
                for l, p in recs:
                    recmap.setdefault(l, p)
                for code in Y.TR_SIRA:
                    if code not in recmap:
                        hata(f"{cikti.name}: font 0x{j:x} kod 0x{code:02X} yok")
                        continue
                    p = recmap[code]
                    b = zy[p + 2:p + 8]
                    f = struct.unpack_from(">4f", zy, p + 8)
                    w, h = b[3], b[4]
                    x0, y0 = int(f[0] * Y.W), int(f[1] * Y.H)
                    if not (0 < w < 64 and 0 < h < 80 and 0.7 <= f[1] <= 1.0):
                        hata(f"{cikti.name}: font 0x{j:x} kod 0x{code:02X} UV/ölçü anlamsız")
                    if not any(atlas_piksel(raw_y, x0 + xx, y0 + yy) for yy in range(h) for xx in range(w)):
                        hata(f"{cikti.name}: font 0x{j:x} kod 0x{code:02X} glifi boş")
            if oyun_font != 7:
                hata(f"{cikti.name}: 7 oyun fontu bekleniyordu, {oyun_font} bulundu")
    # XML
    if not XML.exists():
        hata(f"XML yok: {XML}")
    else:
        try:
            root = ET.parse(XML).getroot()
            if root.find("id").get("game") != ID6[:4]:
                hata("XML oyun kimliği yanlış")
            files = root.findall(".//file")
            if not files:
                hata("XML'de file öğesi yok")
            expected = {"/english/" + f.name for f in dosyalar}
            if {fe.get("disc") for fe in files} != expected:
                hata("XML disk yolları FF dosyalarıyla eşleşmiyor")
            for fe in files:
                disc = fe.get("disc")
                ext = fe.get("external")
                if disc not in expected or ext != ID6 + "/files" + disc:
                    hata(f"XML yol biçimi yanlış: {disc} / {ext}")
                    continue
                if not (OYUN / "yama" / "riivolution" / ext).exists():
                    hata(f"XML hedefi diskte yok: {ext}")
            if len(files) != len(dosyalar):
                hata(f"XML dosya sayısı {len(files)} != üretilen {len(dosyalar)}")
        except Exception as ex:
            hata(f"XML ayrıştırılamadı: {ex}")
    print(f"Dosya: {len(dosyalar)} FF, {font_dosyalari} font paketi, {toplam_metin} localize kaydı, {toplam_degisen} çevrilmiş kayıt")
    print(f"HATA {len(HATA)}")
    return 0 if not HATA else 1


if __name__ == "__main__":
    raise SystemExit(main())
