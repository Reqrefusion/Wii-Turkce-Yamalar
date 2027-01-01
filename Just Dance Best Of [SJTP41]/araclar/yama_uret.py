#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Just Dance: Best Of [SJTP41] Türkçe yama üreticisi.

Kaynak: %TEMP%\\opencode\\wii\\SJTP41\\kaynak\\DATA\\files\\JD3BESTOF.bf
  Ubisoft Magma "ABE" BigFile (ABE\\0, sürüm 5). 1299 kayıt; kayıt adları
  0x14d8'deki 200 baytlık tablodadır (+12 ad, +100 blok boyu, +120 ofset,
  +124 hizalama, +128 açılmış boy). Veri blokları 32 bayt başlıklıdır:
  (sıkıştırılmış boy, açılmış boy, 0, tip); tip 4 = LZO1X blokları,
  tip 2 = ham. Metin kayıtları 1730021a.bin / 1730021b.bin / 1730021f.bin
  (İngilizce varyantlar; 17300219 FR, 1730021c DE, 1730021d IT,
  1730021e ES olduğu gibi bırakılır).

Metin biçimi (LyN "Localisation" nesnesi): arka arkaya dizilmiş bölümler.
Her bölüm: başlık (20/24/28 bayt), N × 28 baytlık (u32 tag, u32 ofset)
kaydı, u32 birim sayısı, ardından UTF-16LE dizeler (NUL sonlandırılmış,
ofsetler dize havuzunun başından itibaren kod birimi cinsindendir).
Başlıktaki X = bölüm boyu - (başlık - 12), Y = X + 8*N - 4; kök bölümün
ilk alanı dosya boyu - 4'tür. Dizeler çevrilince havuz ve bölüm boyu
yeniden hesaplanır; ofsetler ve X/Y güncellenir.

Çeviri: ceviri/localisation.csv (ID, BOLUM, EN, TR) 3227 satır (21a),
  ceviri/ek_dosyalar.csv (Dosya, BOLUM, ID, EN, TR) 21b/21f farklı dizeleri.

Font: DATA/files/WiiBitmapFontType1.brfnt dosyasına araclar/brfnt_tr.py
  ile Türkçe glifler (ğĞıİşŞ) eklenir; dosya boyu değişmez.

Çıktı: yama/riivolution/SJTP41.xml + files/JD3BESTOF.bf +
  files/WiiBitmapFontType1.brfnt = 2 dosya.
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

ID6 = "SJTP41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
if not (TEMP / "opencode" / "wii").is_dir():
    TEMP = Path.home() / "AppData" / "Local" / "Temp"
KAYNAK_KLASOR = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files"
KAYNAK = KAYNAK_KLASOR / "JD3BESTOF.bf"
CSV = OYUN / "ceviri" / "localisation.csv"
EK_CSV = OYUN / "ceviri" / "ek_dosyalar.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
FILES = RI_KLASOR / "files"

NAME_TAB = 0x14D8
NAME_REC = 200
HEDEFLER = ["1730021a.bin", "1730021b.bin", "1730021f.bin"]
FONT = "WiiBitmapFontType1.brfnt"


# ---------------------------------------------------------------- LZO1X
def lzo1x_coz(src: bytes) -> bytes:
    """LZO1X akışını açar (minilzo decompress_safe eşdeğeri)."""
    src = bytes(src)
    n = len(src)
    ip = 0
    out = bytearray()
    if n == 0:
        return b""
    if src[0] > 17:
        t = src[0] - 17
        ip = 1
        out += src[ip:ip + t]
        ip += t
        t = src[ip]
        ip += 1
        if t < 16:
            m = len(out) - (0x801 + (t >> 2) + (src[ip] << 2))
            ip += 1
            for _ in range(3):
                out.append(out[m]); m += 1
            ln = src[ip - 2] & 3
            if ln:
                out += src[ip:ip + ln]; ip += ln
    while True:
        t = src[ip]; ip += 1
        if t < 16:
            if t == 0:
                while True:
                    b = src[ip]; ip += 1
                    if b:
                        t += 15 + b
                        break
                    t += 255
            t += 3
            out += src[ip:ip + t]; ip += t
            t = src[ip]; ip += 1
            if t < 16:
                m = len(out) - (0x801 + (t >> 2) + (src[ip] << 2))
                ip += 1
                for _ in range(3):
                    out.append(out[m]); m += 1
                ln = src[ip - 2] & 3
                if ln:
                    out += src[ip:ip + ln]; ip += ln
                continue
        if t >= 64:
            off = 1 + ((t >> 2) & 7) + (src[ip] << 3); ip += 1
            ln = (t >> 5) + 1
        elif t >= 32:
            ln = t & 31
            if ln == 0:
                while True:
                    b = src[ip]; ip += 1
                    if b:
                        ln += 31 + b
                        break
                    ln += 255
            off = 1 + (src[ip] >> 2) + (src[ip + 1] << 6); ip += 2
            ln += 2
        elif t >= 16:
            ln = t & 7
            high = (t & 8) << 11
            if ln == 0:
                while True:
                    b = src[ip]; ip += 1
                    if b:
                        ln += 7 + b
                        break
                    ln += 255
            off = high + (src[ip] >> 2) + (src[ip + 1] << 6); ip += 2
            ln += 2
            if off == 0:
                break
            off += 0x4000
        else:
            off = 1 + (t >> 2) + (src[ip] << 2); ip += 1
            m = len(out) - off
            out.append(out[m]); out.append(out[m + 1])
            ln = src[ip - 2] & 3
            if ln:
                out += src[ip:ip + ln]; ip += ln
            continue
        m = len(out) - off
        if off >= ln:
            out += out[m:m + ln]
        else:
            while ln > 0:
                k = min(ln, off)
                out += out[m:m + k]
                m += off
                ln -= k
        ln = src[ip - 2] & 3
        if ln:
            out += src[ip:ip + ln]; ip += ln
    return bytes(out)


# ---------------------------------------------------------------- ABE
def abe_kayitlar(b: bytes):
    if b[:4] != b"ABE\x00":
        raise ValueError("ABE değil")
    sayi = struct.unpack_from("<I", b, 0x24)[0]
    kayitlar = []
    for k in range(sayi):
        r = b[NAME_TAB + NAME_REC * k: NAME_TAB + NAME_REC * (k + 1)]
        ad = r[12:92].split(b"\0")[0].decode("latin1")
        off = struct.unpack_from("<I", r, 120)[0]
        if not ad and off == 0:
            continue  # sondaki boş kayıt
        kayitlar.append({
            "k": k, "ad": ad,
            "depo": struct.unpack_from("<I", r, 100)[0],
            "off": off,
            "hiza": struct.unpack_from("<I", r, 124)[0],
            "usize": struct.unpack_from("<I", r, 128)[0],
        })
    return kayitlar


def abe_veri_oku(b: bytes, kt: dict) -> bytes:
    off = kt["off"]
    csize, usize, _ref, typ = struct.unpack_from("<4I", b, off)
    if typ == 4:
        one, nblk = struct.unpack_from("<2I", b, off + 32)
        if one != 1:
            raise ValueError(("ABE tip4 başlığı", one, nblk, kt["ad"]))
        sizes = struct.unpack_from("<%dI" % nblk, b, off + 40)
        pos = off + 40 + 4 * nblk
        parcalar = []
        for s in sizes:
            parcalar.append(lzo1x_coz(b[pos:pos + s]))
            pos += s
        veri = b"".join(parcalar)
        if len(veri) != usize:
            raise ValueError(("ABE tip4 boyut", len(veri), usize, kt["ad"]))
        return veri
    if typ == 2:
        if csize != usize:
            raise ValueError(("ABE tip2 boyut", csize, usize, kt["ad"]))
        return b[off + 32: off + 32 + csize]
    raise ValueError(f"ABE kayıt tipi {typ} beklenmiyordu ({kt['ad']})")


def abe_blok_ham(veri: bytes) -> bytes:
    """Değişen dosyayı tip 2 (ham) kayıt bloğu olarak paketler."""
    baslik = struct.pack("<4I", len(veri), len(veri), 0, 2) + b"\xaa" * 16
    return baslik + veri + b"\x00" * 64


def abe_yeniden_kur(b: bytes, kayitlar, degisen: dict[str, bytes]) -> bytes:
    ilk = kayitlar[0]["off"]
    for i, kt in enumerate(kayitlar):
        if i and kt["off"] < kayitlar[i - 1]["off"] + kayitlar[i - 1]["depo"]:
            raise ValueError(("ABE kayıt sırası", kt["ad"], hex(kt["off"])))
    for kt in kayitlar[:-1]:
        pass
    if kayitlar[-1]["off"] + kayitlar[-1]["depo"] > len(b):
        raise ValueError(("ABE dosya sonu", hex(kayitlar[-1]["off"] + kayitlar[-1]["depo"]), hex(len(b))))
    out = bytearray(b[:ilk])
    pos = ilk
    n = len(kayitlar)
    for i, kt in enumerate(kayitlar):
        ad = kt["ad"]
        if ad in degisen:
            blok = abe_blok_ham(degisen[ad])
            yeni_off = pos
            out += blok
            pos += len(blok)
            yeni_depo, yeni_usize = len(blok), len(degisen[ad])
        else:
            son = kayitlar[i + 1]["off"] if i + 1 < n else len(b)
            ham = b[kt["off"]:son]
            if len(ham) != son - kt["off"]:
                raise ValueError("ABE blok kısa")
            yeni_off = pos
            out += ham
            pos += len(ham)
            yeni_depo, yeni_usize = kt["depo"], kt["usize"]
        r = NAME_TAB + NAME_REC * kt["k"]
        struct.pack_into("<I", out, r + 100, yeni_depo)
        struct.pack_into("<I", out, r + 120, yeni_off)
        struct.pack_into("<I", out, r + 128, yeni_usize)
    return bytes(out)


# ---------------------------------------------------------------- LyN localisation
def bolum_bul(d: bytes):
    n = len(d)

    def aday(p):
        c = []
        for h in range(12, 48, 4):
            if p + h > n:
                continue
            cnt = struct.unpack_from("<I", d, p + h - 4)[0]
            if not (1 <= cnt <= 5000):
                continue
            pp = p + h + cnt * 28
            if pp + 4 > n:
                continue
            units = struct.unpack_from("<I", d, pp)[0]
            end = pp + 4 + units * 2
            if end > n or units < 2:
                continue
            boy = end - p
            if h == 20:
                x = struct.unpack_from("<I", d, p + 4)[0]
                if x != boy - 8:
                    continue
            elif h == 24:
                x = struct.unpack_from("<I", d, p + 8)[0]
                if x != boy - 12:
                    continue
            elif h == 28:
                x = struct.unpack_from("<I", d, p + 12)[0]
                if x != boy - 16:
                    continue
            else:
                continue
            ok = sum(1 for i in range(min(cnt, 20))
                     if struct.unpack_from("<II", d, p + h + 28 * i)[1] < units)
            if ok < min(cnt, 20):
                continue
            c.append((h, cnt, pp, units, end))
        return c

    secs = []
    p = 0
    while p < n:
        c = aday(p)
        if not c:
            break
        h, cnt, pp, units, end = c[-1]
        secs.append({"start": p, "h": h, "cnt": cnt, "pp": pp, "units": units, "end": end})
        p = end
    if p != n:
        raise ValueError(("localisation sonu", hex(p), hex(n)))
    return secs


def loc_oku(b: bytes):
    secs = bolum_bul(b)
    out = []
    for s in secs:
        h = s["h"]
        hdr = list(struct.unpack_from("<%dI" % (h // 4), b, s["start"]))
        recs = []
        for i in range(s["cnt"]):
            o = s["start"] + h + 28 * i
            tag, val = struct.unpack_from("<II", b, o)
            recs.append((tag, val, b[o + 8:o + 28]))
        pool = b[s["pp"] + 4:s["pp"] + 4 + s["units"] * 2]
        segs = []
        p = 0
        while p < len(pool):
            e = p
            while e + 1 < len(pool) and pool[e:e + 2] != b"\x00\x00":
                e += 2
            segs.append(pool[p:e].decode("utf-16-le"))
            p = e + 2
        out.append({"hdr": hdr, "recs": recs, "segs": segs, "units": s["units"]})
    return out


def loc_yaz(b: bytes, secs, ceviri: dict[tuple[int, int], str]) -> bytes:
    """ceviri: (bolum_indeksi, tag) -> yeni metin. Bölüm boyları/ofsetler yeniden hesaplanır."""
    out = bytearray()
    for si, s in enumerate(secs):
        hdr = list(s["hdr"])
        h = len(hdr) * 4
        # eski birim ofseti -> segment indeksi
        seg_ind = {}
        u = 0
        for idx, txt in enumerate(s["segs"]):
            seg_ind[u] = idx
            u += len(txt) + 1
        if u != s["units"]:
            raise ValueError(("havuz birimi", si, u, s["units"]))
        yeni_seg = list(s["segs"])
        for tag, val, _rest in s["recs"]:
            if val == 0xFFFFFFFF:
                continue
            if val not in seg_ind:
                raise ValueError(("geçersiz dize ofseti", si, hex(tag), val))
            if (si, tag) in ceviri:
                idx = seg_ind[val]
                yeni_seg[idx] = ceviri[(si, tag)]
        pool = bytearray()
        newoff = {}
        u = 0
        for idx, txt in enumerate(yeni_seg):
            newoff[idx] = u
            sb = txt.encode("utf-16-le") + b"\x00\x00"
            pool += sb
            u += len(txt) + 1
        recs = bytearray()
        for tag, val, rest in s["recs"]:
            nv = 0xFFFFFFFF if val == 0xFFFFFFFF else newoff[seg_ind[val]]
            recs += struct.pack("<II", tag, nv) + rest
        yeni_boy = h + len(recs) + 4 + len(pool)
        cnt = len(s["recs"])
        if h == 24:
            hdr[2] = yeni_boy - 12
            hdr[3] = hdr[2] + 8 * cnt - 4
        elif h == 28:
            hdr[3] = yeni_boy - 16
            hdr[4] = hdr[3] + 8 * cnt - 4
        elif h == 20:
            hdr[1] = yeni_boy - 8
            hdr[2] = hdr[1] + 8 * cnt - 4
        else:
            raise ValueError(("beklenmeyen başlık", h))
        out += struct.pack("<%dI" % len(hdr), *hdr) + recs + struct.pack("<I", u) + pool
    if len(secs[0]["hdr"]) != 6:
        raise ValueError("kök bölüm 24 bayt değil")
    struct.pack_into("<I", out, 0, len(out) - 4)
    return bytes(out)


def main():
    import font_native, ui_native
    if "--ui-only" in sys.argv:
        ui_native.apply(FILES / "JD3BESTOF.bf", KAYNAK.read_bytes())
        return
    if "--font-only" in sys.argv:
        dst = FILES / "JD3BESTOF.bf"
        if dst.stat().st_size > ui_native.META["base_size"]:
            ui_native.verify(dst.read_bytes(), KAYNAK.read_bytes())
        else:
            font_native.font_only(dst)
        return
    if not KAYNAK.is_file():
        raise SystemExit(f"Kaynak yok: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    with EK_CSV.open(encoding="utf-8-sig", newline="") as fh:
        ek_rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} + {len(ek_rows)} ek kayıt")
    ana: dict[tuple[int, int], tuple[str, str]] = {}
    en2tr: dict[str, str] = {}
    for r in rows:
        tag = int(r["ID"], 16)
        si = int(r["BOLUM"])
        ana[(si, tag)] = (r["EN"], r["TR"])
        if r["EN"] and r["EN"] not in en2tr:
            en2tr[r["EN"]] = r["TR"]
    ek: dict[tuple[str, int, int], tuple[str, str]] = {}
    for r in ek_rows:
        ek[(r["Dosya"], int(r["BOLUM"]), int(r["ID"], 16))] = (r["EN"], r["TR"])

    b = KAYNAK.read_bytes()
    kayitlar = abe_kayitlar(b)
    ad2kayit = {kt["ad"]: kt for kt in kayitlar}
    degisen: dict[str, bytes] = {}
    tum_tr = []
    for ad in HEDEFLER:
        dosya = ad[:-4]
        kt = ad2kayit[ad]
        eski = abe_veri_oku(b, kt)
        secs = loc_oku(eski)
        ceviri: dict[tuple[int, int], str] = {}
        # segment tablosunu doğrudan kur
        for si, s in enumerate(secs):
            seg_ind = {}
            u = 0
            for idx, txt in enumerate(s["segs"]):
                seg_ind[u] = idx
                u += len(txt) + 1
            for tag, val, _rest in s["recs"]:
                if val == 0xFFFFFFFF:
                    continue
                src = s["segs"][seg_ind[val]]
                yeni = None
                if (dosya, si, tag) in ek:
                    if ek[(dosya, si, tag)][0] != src:
                        raise ValueError(("ek EN uyuşmuyor", dosya, si, hex(tag)))
                    yeni = ek[(dosya, si, tag)][1]
                elif (si, tag) in ana and ana[(si, tag)][0] == src:
                    yeni = ana[(si, tag)][1]
                elif src in en2tr:
                    yeni = en2tr[src]
                if yeni is not None and yeni != src:
                    ceviri[(si, tag)] = yeni
        yeni = loc_yaz(eski, secs, ceviri)
        yeni_secs = loc_oku(yeni)  # sağlama
        if len(yeni_secs) != len(secs):
            raise ValueError(("bölüm sayısı", dosya))
        for s0, s1 in zip(secs, yeni_secs):
            if [r[0] for r in s0["recs"]] != [r[0] for r in s1["recs"]]:
                raise ValueError(("kayıt yapısı", dosya))
            if [r[2] for r in s0["recs"]] != [r[2] for r in s1["recs"]]:
                raise ValueError(("kayıt ek alanları", dosya))
        degisen[ad] = yeni
        tum_tr += [t for s in yeni_secs for t in s["segs"]]
        print(f"  {ad}: {len(eski)} -> {len(yeni)} bayt ({len(ceviri)} dize değişti)")

    yeni_bf = font_native.patch_archive(abe_yeniden_kur(b, kayitlar, degisen))
    yeni_bf = ui_native.patch_archive(yeni_bf, b)
    print(f"  JD3BESTOF.bf: {len(b)} -> {len(yeni_bf)} bayt")
    outputs = {FILES / "JD3BESTOF.bf": yeni_bf}

    # Font: kullanılan tüm karakterler (boşluk hariç)
    kullanilan = set("".join(tum_tr)) - {"\n", "\r", "\t", " ", "\u00a0", "\u200b"}
    font_kaynak = KAYNAK_KLASOR / FONT
    if not font_kaynak.is_file():
        raise SystemExit(f"Font kaynağı yok: {font_kaynak}")
    from home_extra import standalone
    yeni_font=standalone(font_kaynak.read_bytes())
    rapor={"glifler": {c:g for c,g in brfnt_tr.Font(yeni_font).cmap.items() if c in map(ord,"ĞğİıŞş")}}
    from font_dogrula import META,sha
    assert sha(yeni_font)==META["other_sha"], "Unexpected standalone font rebuild"
    outputs[FILES / FONT] = yeni_font
    print(f"  {FONT}: {len(yeni_font)} bayt, TR glifler {rapor['glifler']}")

    from home_extra import build as build_extra
    outputs.update({FILES / path: payload for path,payload in build_extra().items()})

    # Generate and validate every payload before updating any existing patch file.
    expected = set(outputs)
    if any(f.is_file() and f not in expected and "strap" not in f.parts
           for f in RI_KLASOR.rglob("*")):
        raise ValueError("Unexpected existing patch file; cannot delete it")
    FILES.mkdir(parents=True, exist_ok=True)
    for target, payload in outputs.items():
        if target.is_file() and target.read_bytes()==payload:continue
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent,prefix=".yama-",suffix=".tmp",delete=False) as fp:
            fp.write(payload);tmp=Path(fp.name)
        try:os.replace(tmp,target)
        finally:
            if tmp.exists():tmp.unlink()
    riivolution_xml.uret(ID6, YAMA, "Just Dance: Best Of Türkçe Yama",
                         "Türkçe yerelleştirme: JD3BESTOF.bf içindeki 1730021a/1b/1f.bin LyN localisation kayıtları; WiiBitmapFontType1 BRFNT fontuna Türkçe glifler eklendi")
    import jd_strap  # ortak bilek kayışı ekranları (araclar/)
    jd_strap.ekle("SJTP41")
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs)/1024/1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main()
