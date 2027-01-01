#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ABBA: You Can Dance [S2EP41] Türkçe yama üreticisi.

Kaynak: %TEMP%\\opencode\\wii\\S2EP41\\kaynak\\DATA\\files\\EXP2.bf
  Ubisoft Magma "ABE" BigFile (ABE\\0, sürüm 5). 1098 kayıt; kayıt adları
  0x14d8'deki 200 baytlık tablodadır (+12 ad, +100 disk boyu, +120 ofset).
  Metin dosyaları 16304c48/63/6c/75.bin: DEAFBEEF imzalı, 24/28 bayt başlıklı
  "metin listesi" nesneleri; girdiler (u32 anahtar, u32 UTF-16 kod birimi
  ofseti, 20 bayt ek) ve sonunda u32 birim sayısı + UTF-16LE dizeler.
  Kaynakta bu kayıtlar tip 4 (LZO1X blokları) olarak sıkıştırılmıştır.

Çeviri: ceviri/metinler.csv (Dosya, Nesne, Sira, Key, EN, TR). TR dizeleri
  nesnelere uygulanır; her nesne kendi içinde yeniden kurulur (dize tablosu
  fiziksel sırası korunur, ofsetler/birim sayısı/boyut alanları güncellenir).
  Değişen dosyalar ABE içinde tip 2 (ham) olarak yeniden yazılır; diğer 1094
  kaydın disk baytları birebir korunur.

Font: ArialUnicodeMS_Latinfilter.brfnt, ArialUnicodeMS_JapFilter.brfnt ve
  WiiBitmapFontType1.brfnt dosyalarına araclar/brfnt_tr.py ile Türkçe
  glifler (ğĞıİşŞ) eklenir. WiiFontEU.brfnt ana DOL tarafından adıyla
  çağrılmaz ve CMAP method 2 tarama bloğu olmadığından değiştirilmez.

Çıktı: yama/riivolution/S2EP41.xml + files/EXP2.bf + 3 BRFNT = 4 dosya.
"""
from __future__ import annotations

import csv
import os
import tempfile
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402
import brfnt_tr  # noqa: E402

ID6 = "S2EP41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
if not (TEMP / "opencode" / "wii").is_dir():
    TEMP = Path.home() / "AppData" / "Local" / "Temp"
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "EXP2.bf"
CSV = OYUN / "ceviri" / "metinler.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"

# İngilizce metin kayıtları -> EXP2.bf içindeki ad
HEDEFLER = ["16304c48", "16304c63", "16304c6c", "16304c75"]
FONTLAR = ["ArialUnicodeMS_Latinfilter.brfnt", "ArialUnicodeMS_JapFilter.brfnt", "WiiBitmapFontType1.brfnt"]

NAME_TAB = 0x14D8
NAME_REC = 200
NAME_COUNT = 1098
DATA_START = 0x36FEC


# ---------------------------------------------------------------- LZO1X
def lzo1x_coz(src: bytes, beklenen: int | None = None) -> bytes:
    """LZO1X akışını açar (minilzo decompress_safe eşdeğeri)."""
    src = bytes(src)
    n = len(src)
    ip = 0
    out = bytearray()

    def need(k):
        if ip + k > n:
            raise ValueError("LZO: akış beklenmedik şekilde bitti")

    if n == 0:
        return b""
    if src[0] > 17:
        t = src[0] - 17
        ip = 1
        if t < 4:
            raise ValueError("LZO: kısa ilk literal desteklenmiyor")
        out += src[ip:ip + t]
        ip += t
        # first_literal_run
        t = src[ip]; ip += 1
        if t < 16:
            need(1)
            m = len(out) - (0x801 + (t >> 2) + (src[ip] << 2)); ip += 1
            if m < 0:
                raise ValueError("LZO: geçersiz geri referans")
            for _ in range(3):
                out.append(out[m]); m += 1
            ln = src[ip - 2] & 3
            if ln:
                out += src[ip:ip + ln]; ip += ln
    state_lit = True
    while True:
        if state_lit:
            if ip >= n:
                raise ValueError("LZO: beklenmedik son")
            t = src[ip]; ip += 1
            if t < 16:
                if t == 0:
                    while True:
                        need(1)
                        b = src[ip]; ip += 1
                        if b:
                            t += 15 + b
                            break
                        t += 255
                t += 3
                need(t)
                out += src[ip:ip + t]; ip += t
                # first_literal_run
                need(1)
                t = src[ip]; ip += 1
                if t < 16:
                    need(1)
                    m = len(out) - (0x801 + (t >> 2) + (src[ip] << 2)); ip += 1
                    if m < 0:
                        raise ValueError("LZO: geçersiz geri referans")
                    for _ in range(3):
                        out.append(out[m]); m += 1
                    ln = src[ip - 2] & 3
                    if ln:
                        need(ln)
                        out += src[ip:ip + ln]; ip += ln
                    continue
            # match
            if t >= 64:
                need(1)
                off = 1 + ((t >> 2) & 7) + (src[ip] << 3); ip += 1
                ln = (t >> 5) + 1
            elif t >= 32:
                ln = t & 31
                if ln == 0:
                    while True:
                        need(1)
                        b = src[ip]; ip += 1
                        if b:
                            ln += 31 + b
                            break
                        ln += 255
                need(2)
                off = 1 + (src[ip] >> 2) + (src[ip + 1] << 6); ip += 2
                ln += 2
            elif t >= 16:
                ln = t & 7
                high = (t & 8) << 11
                if ln == 0:
                    while True:
                        need(1)
                        b = src[ip]; ip += 1
                        if b:
                            ln += 7 + b
                            break
                        ln += 255
                need(2)
                off = high + (src[ip] >> 2) + (src[ip + 1] << 6); ip += 2
                ln += 2
                if off == 0:
                    break  # eof
                off += 0x4000
            else:
                need(1)
                off = 1 + (t >> 2) + (src[ip] << 2); ip += 1
                if len(out) < off:
                    raise ValueError("LZO: geçersiz ofset")
                m = len(out) - off
                out.append(out[m]); out.append(out[m + 1])
                ln = src[ip - 2] & 3
                if ln:
                    need(ln)
                    out += src[ip:ip + ln]; ip += ln
                continue
            if len(out) < off:
                raise ValueError(f"LZO: geçersiz ofset {off}")
            m = len(out) - off
            for _ in range(ln):
                out.append(out[m]); m += 1
            ln = src[ip - 2] & 3
            if ln:
                need(ln)
                out += src[ip:ip + ln]; ip += ln
    if beklenen is not None and len(out) != beklenen:
        raise ValueError(f"LZO: boyut {len(out)} != beklenen {beklenen}")
    return bytes(out)


# ---------------------------------------------------------------- ABE
def abe_kayitlar(b: bytes):
    kayitlar = []
    for k in range(NAME_COUNT):
        r = b[NAME_TAB + NAME_REC * k: NAME_TAB + NAME_REC * (k + 1)]
        ad = r[12:92].split(b"\0")[0].decode("latin1")
        slot = struct.unpack_from("<I", r, 100)[0]
        off = struct.unpack_from("<I", r, 120)[0]
        kayitlar.append({"k": k, "ad": ad, "slot": slot, "off": off})
    return kayitlar


def abe_veri_oku(b: bytes, kayit: dict) -> bytes:
    off = kayit["off"]
    csize, usize, ref, typ = struct.unpack_from("<4I", b, off)
    if typ == 2:
        return b[off + 32: off + 32 + csize]
    if typ == 4:
        one, nblk = struct.unpack_from("<2I", b, off + 32)
        if one != 1:
            raise ValueError(("ABE tip4 başlığı", one, nblk))
        sizes = struct.unpack_from("<%dI" % nblk, b, off + 40)
        pos = off + 40 + 4 * nblk
        parcalar = []
        for s in sizes:
            parcalar.append(lzo1x_coz(b[pos:pos + s]))
            pos += s
        veri = b"".join(parcalar)
        if len(veri) != usize:
            raise ValueError(("ABE tip4 boyut", len(veri), usize))
        return veri
    raise ValueError(f"ABE kayıt tipi {typ} beklenmiyordu ({kayit['ad']})")


def abe_blok_ham(veri: bytes) -> bytes:
    """Değişen dosyayı tip 2 (ham) kayıt bloğu olarak paketler."""
    baslik = struct.pack("<4I", len(veri), len(veri), 0, 2) + b"\xaa" * 16
    return baslik + veri + b"\x00" * 64


def abe_yeniden_kur(b: bytes, kayitlar, degisen: dict[str, bytes]) -> bytes:
    ilk_off = kayitlar[0]["off"]
    if ilk_off != DATA_START:
        raise ValueError(("ABE veri başlangıcı", hex(ilk_off)))
    # kaynak kayıtlar ardışık mı?
    beklenen = DATA_START
    for kt in kayitlar:
        if kt["off"] != beklenen:
            raise ValueError(("ABE kayıt ofseti ardışık değil", kt["ad"], hex(kt["off"]), hex(beklenen)))
        beklenen += kt["slot"]
    if beklenen != len(b):
        raise ValueError(("ABE dosya sonu", hex(beklenen), hex(len(b))))
    out = bytearray(b[:DATA_START])
    pos = DATA_START
    for kt in kayitlar:
        ad = kt["ad"]
        if ad in degisen:
            blok = abe_blok_ham(degisen[ad])
        else:
            blok = b[kt["off"]: kt["off"] + kt["slot"]]
            if len(blok) != kt["slot"]:
                raise ValueError("ABE blok kısa")
        r = NAME_TAB + NAME_REC * kt["k"]
        struct.pack_into("<I", out, r + 100, len(blok))
        struct.pack_into("<I", out, r + 120, pos)
        if ad in degisen:
            struct.pack_into("<I", out, r + 128, len(degisen[ad]))
        out += blok
        pos += len(blok)
    return bytes(out)


# ---------------------------------------------------------------- metin listesi
def _dizeleri_oku(b, ent, cnt, base):
    entries = []
    phys = {}
    for i in range(cnt):
        k, val = struct.unpack_from("<II", b, ent + 28 * i)
        extra = b[ent + 28 * i + 8: ent + 28 * i + 28]
        p = base + val * 2
        e = p
        while b[e:e + 2] != b"\x00\x00":
            e += 2
        entries.append([k, val, extra])
        phys[val] = b[p:e].decode("utf-16le", "replace")
    return entries, phys


def metin_oku(b: bytes):
    objs = []
    pos = 0
    n = len(b)
    first = True
    while pos < n:
        if first:
            if struct.unpack_from("<I", b, pos + 4)[0] != 0xDEAFBEEF:
                raise ValueError("metin listesi imzası yok")
            key, fa, fb, ver, cnt = struct.unpack_from("<5I", b, pos + 8)
            ent = pos + 28
            units = struct.unpack_from("<I", b, ent + 28 * cnt)[0]
            entries, phys = _dizeleri_oku(b, ent, cnt, ent + 28 * cnt + 4)
            if fa != 16 + 28 * cnt + 2 * units or fb != fa + 8 * cnt - 4:
                raise ValueError("ABE kök kayıt uzunluğu hatalı")
            objs.append({"kind": "root", "key": key, "fa": fa, "fb": fb, "ver": ver,
                         "entries": entries, "phys": phys, "units": units})
            first = False
            pos = pos + 28 + 28 * cnt + 4 + 2 * units
            continue
        if struct.unpack_from("<I", b, pos)[0] != 0xDEAFBEEF:
            raise ValueError(("metin listesi imzası yok", hex(pos)))
        key, v = struct.unpack_from("<2I", b, pos + 4)
        if v == 0:
            objs.append({"kind": "stub", "key": key, "b": b[pos:pos + 12]})
            pos += 12
            continue
        szm12, fhash, ver, cnt = struct.unpack_from("<4I", b, pos + 8)
        ent = pos + 24
        units = struct.unpack_from("<I", b, ent + 28 * cnt)[0]
        entries, phys = _dizeleri_oku(b, ent, cnt, ent + 28 * cnt + 4)
        total = 24 + 28 * cnt + 4 + 2 * units
        if szm12 != total - 12:
            raise ValueError(("metin listesi boyut alanı", hex(pos), szm12, total - 12))
        objs.append({"kind": "obj", "key": key, "fhash": fhash, "ver": ver,
                     "entries": entries, "phys": phys, "units": units})
        pos += total
    if pos != n:
        raise ValueError(("metin listesi sonu", hex(pos), hex(n)))
    return objs


def metin_yaz(objs, ceviri: dict) -> bytes:
    """ceviri: (nesne_indeksi, eski_ofset) -> yeni metin"""
    out = bytearray()
    for oi, o in enumerate(objs):
        if o["kind"] == "stub":
            out += o["b"]
            continue
        phys = o["phys"]
        strs = bytearray()
        ents = bytearray()
        units = 0
        newoff = {}
        for oldoff in sorted(phys):
            txt = ceviri.get((oi, oldoff), phys[oldoff])
            newoff[oldoff] = units
            sb = txt.encode("utf-16le") + b"\x00\x00"
            strs += sb
            units += len(sb) // 2
        for k, oldoff, extra in o["entries"]:
            ents += struct.pack("<II", k, newoff[oldoff]) + extra
        body = ents + struct.pack("<I", units) + strs
        if o["kind"] == "root":
            out += b"\x00\x00\x00\x00" + struct.pack("<I", 0xDEAFBEEF)
            out += struct.pack("<5I", o["key"], len(body) + 12, len(body) + 8 + 8 * len(o["entries"]), o["ver"], len(o["entries"])) + body
        else:
            total = 24 + len(body)
            out += struct.pack("<I", 0xDEAFBEEF)
            out += struct.pack("<5I", o["key"], total - 12, o["fhash"], o["ver"], len(o["entries"])) + body
    struct.pack_into("<I", out, 0, len(out) - 4)
    return bytes(out)


def main():
    if not KAYNAK.is_file():
        raise SystemExit(f"Kaynak yok: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")
    by_dosya: dict[str, list[dict]] = {}
    for r in rows:
        if r["Dosya"] not in HEDEFLER or None in r or r["TR"] is None:
            raise ValueError(("CSV dosyası veya sütun hatası", r.get("Dosya")))
        by_dosya.setdefault(r["Dosya"], []).append(r)

    b = KAYNAK.read_bytes()
    kayitlar = abe_kayitlar(b)
    ad2kayit = {kt["ad"]: kt for kt in kayitlar if kt["slot"]}
    degisen: dict[str, bytes] = {}
    for dosya in HEDEFLER:
        ad = dosya + ".bin"
        kt = ad2kayit[ad]
        eski = abe_veri_oku(b, kt)
        objs = metin_oku(eski)
        ceviri = {}
        sira = {}
        for r in by_dosya.get(dosya, []):
            oi = int(r["Nesne"])
            s = sira.get(oi, 0)
            if not 0 <= oi < len(objs) or r["Sira"] != str(s):
                raise ValueError(("CSV nesne veya sıra hatası", dosya, oi, r["Sira"]))
            sira[oi] = s + 1
            objs_s = [o for o in objs if o["kind"] != "stub"]
            # objs içinde stub'lar da indekslenmiş; orijinal indeksle eşle
            o = objs[oi]
            if o["kind"] == "stub":
                raise ValueError(("stub nesneye çeviri", dosya, oi))
            if s >= len(o["entries"]):
                raise ValueError(("fazla satır", dosya, oi, s))
            k, oldoff, _ = o["entries"][s]
            if f"{k:08X}" != r["Key"]:
                raise ValueError(("anahtar uyuşmuyor", dosya, oi, s, r["Key"]))
            if o["phys"][oldoff] != r["EN"]:
                raise ValueError(("EN uyuşmuyor", dosya, oi, s, r["Key"]))
            if ceviri.get((oi, oldoff), r["TR"]) != r["TR"]:
                raise ValueError(("Aynı konuma farklı çeviri", dosya, oi, oldoff))
            ceviri[(oi, oldoff)] = r["TR"]
        beklenen = sum(len(o["entries"]) for o in objs if o["kind"] != "stub")
        if len(by_dosya.get(dosya, [])) != beklenen:
            raise ValueError(("CSV satır sayısı", dosya, len(by_dosya.get(dosya, [])), beklenen))
        yeni = metin_yaz(objs, ceviri)
        yeni_objs = metin_oku(yeni)  # sağlama
        if len(yeni_objs) != len(objs):
            raise ValueError(("nesne sayısı", dosya))
        degisen[ad] = yeni
        print(f"  {ad}: {len(eski)} -> {len(yeni)} bayt ({len(ceviri)} dize)")

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "araclar"))
    import jade_font_tr  # Ğ ğ İ ı Ş ş harfleri
    degisen.update(jade_font_tr.kayit_yamalari(b, kayitlar, abe_veri_oku))
    yeni_bf = abe_yeniden_kur(b, kayitlar, degisen)
    print(f"  EXP2.bf: {len(b)} -> {len(yeni_bf)} bayt")
    outputs = {FILES / "EXP2.bf": yeni_bf}

    # Fontlar
    kullanilan = set(ch for r in rows for ch in r["TR"]) - {"\n", "\r", "\t", " "}
    for fn in FONTLAR:
        kaynak_font = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / fn
        if not kaynak_font.is_file():
            raise SystemExit(f"Font kaynağı yok: {fn}")
        yeni_font, rapor = brfnt_tr.font_isle(kaynak_font.read_bytes(), kullanilan)
        if os.environ.get("S2EP41_FONT_MODE")!="generated":
            from font_work import apply
            yeni_font=apply(fn,kaynak_font.read_bytes(),yeni_font)
        outputs[FILES / fn] = yeni_font
        print(f"  {fn}: {len(yeni_font)} bayt, TR glifler {rapor['glifler']}")

    # Generate and validate every payload before updating any existing patch file.
    expected = set(outputs)
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    if any(f.is_file() and f not in expected and not strap_ortak.strap_mi(f) and "HomeButton2" not in f.parts
           for f in RI_KLASOR.rglob("*")):
        raise ValueError("Unexpected existing patch file; cannot delete it")
    FILES.mkdir(parents=True, exist_ok=True)
    for target, payload in outputs.items():
        if target.is_file() and target.read_bytes()==payload:continue
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix=".yama-",suffix=".tmp",delete=False) as fp:
            fp.write(payload);tmp=Path(fp.name)
        try:os.replace(tmp,target)
        finally:
            if tmp.exists():tmp.unlink()
    riivolution_xml.uret(ID6, YAMA, "ABBA: You Can Dance Türkçe Yama",
                         "Türkçe yerelleştirme: EXP2.bf içindeki 16304c48/63/6c/75.bin metin listeleri; ArialUnicodeMS ve WiiBitmapFontType1 BRFNT fontlarına Türkçe glifler eklendi")
    import strap_ortak  # ortak bilek kayışı ekranı (araclar/)
    strap_ortak.ekle("S2EP41")
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs)/1024/1024:.2f} MB -> {RI_KLASOR}")


# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "S2EP41")

if __name__ == "__main__":
    main()
