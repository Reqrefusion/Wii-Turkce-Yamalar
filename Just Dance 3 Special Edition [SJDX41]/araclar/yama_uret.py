#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Just Dance 3 Special Edition [SJDX41] Türkçe yama üreticisi.

Biçim (LyN motoru, ABE BigFile v5 + yerelleştirme tabloları):
  * DATA/files/JD3.bf: "ABE\\0" başlıklı BigFile. 2021 dosya; dosya tablosu
    0x14d8'de 12 baytlık başlık + 2021 × 200 baytlık kayıt (ad[0x40], 0x10 ek,
    klasör, önceki, encap, zaman, hash, ofset64, blok, boyut, ...).
    Sıkıştırılmış girdiler: 32 baytlık motor başlığı (c, o, r, tip);
    tip 4 = 0x3fffc'lik LZO1X parçalı akış ("\x01\0\0\0", parça sayısı,
    parça boyutları, parçalar), tip 2 = ham, tip 0 = tek LZO1X akışı,
    tip 3 = kısayol.
  * Yerelleştirme: BF içindeki 5ecab2f0..5ecab2f6.bin (7 dil sürümü:
    FR, EN, EN, DE, IT, ES, EN). 5ecab2f7.bin yalnızca 138 kayıtlık
    "BLOCKED" yedek tablosudur; çevrilmez. Dosya 9 bölümden oluşur:
      [başlık][kayıt tablosu: n × 28 bayt (tag u32, ofset u32, 16 sıfır)]
      [u32 havuz_birim][havuz: UTF-16LE dizeler, \\0 sonlu]
    Kayıtlardaki tag tüm dillerde aynıdır; ofset havuzdaki UTF-16 birimidir.
    Bölüm başlıklarındaki boyut alanları yeni bölüm boyutuna göre güncellenir:
      - 6 alanlı (bölüm 0): [0]=dosya_boyu-4, [2]=bölüm-12, [3]=bölüm+0x138
      - 5 alanlı: [1]=bölüm-8, [2]=[1]+8*n-4
      - 7 alanlı (bölüm 3): [3]=bölüm-0x10, [4]=[3]+3236
  * ceviri/localisation.csv (ID, BOLUM, EN, TR) 3157 tag'i kapsar; İngilizce
    kaynak 5ecab2f1.bin'dir. Şarkı adları (bölüm 1), sanatçılar (bölüm 2),
    tek karakterler (bölüm 7) ve kredilerdeki isim/şarkı satırları korunur.

Çıktı: yama/riivolution/SJDX41.xml + files/JD3.bf = 1 dosya. Değişen 7
yerelleştirme dosyası BF içine ham (tip 2) yazılır; diğer 2014 girdinin
sıkıştırılmış/bağlantılı baytları aynen korunur, yalnızca ofsetleri kayar.
"""
from __future__ import annotations

import csv
import os
import shutil
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import riivolution_xml  # noqa: E402

ID6 = "SJDX41"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files" / "JD3.bf"
# Sandbox TEMP may differ from the user's normal extraction directory.
if not KAYNAK.is_file():
    KAYNAK = Path.home() / "AppData/Local/Temp/opencode/wii" / ID6 / "kaynak/DATA/files/JD3.bf"
CSV = OYUN / "ceviri" / "localisation.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
HEDEF_BF = "JD3.bf"
LOC_DOSYALARI = ["5ecab2f0.bin", "5ecab2f1.bin", "5ecab2f2.bin", "5ecab2f3.bin",
                 "5ecab2f4.bin", "5ecab2f5.bin", "5ecab2f6.bin"]


# ---------------------------------------------------------------- LZO1X
def lzo1x_decompress(src: bytes, dst_len: int | None = None) -> bytes:
    """Saf Python LZO1X açıcı (python-lzo ile tüm tip-4 girdilerde doğrulandı)."""
    ip = 0
    out = bytearray()
    if src[0] > 17:
        t = src[0] - 17
        ip = 1
        if t < 4:
            out += src[ip:ip + t]; ip += t
            t = src[ip]; ip += 1
            state = "match"
        else:
            out += src[ip:ip + t]; ip += t
            state = "first"
    else:
        state = "loop"
    while True:
        if state == "loop":
            t = src[ip]; ip += 1
            if t < 16:
                if t == 0:
                    while src[ip] == 0:
                        t += 255; ip += 1
                    t += 15 + src[ip]; ip += 1
                t += 3
                out += src[ip:ip + t]; ip += t
                state = "first"
            else:
                state = "match"
            continue
        if state == "first":
            t = src[ip]; ip += 1
            if t < 16:
                m = len(out) - 0x801 - (t >> 2) - (src[ip] << 2); ip += 1
                if m < 0:
                    raise ValueError("LZO geri referansı negatif")
                out.append(out[m]); out.append(out[m + 1]); out.append(out[m + 2])
                t = src[ip - 2] & 3
                if t == 0:
                    state = "loop"; continue
                out += src[ip:ip + t]; ip += t
                t = src[ip]; ip += 1
                state = "match"; continue
            state = "match"; continue
        if t >= 64:
            m = len(out) - 1 - ((t >> 2) & 7) - (src[ip] << 3); ip += 1
            length = (t >> 5) + 1
        elif t >= 32:
            length = t & 31
            if length == 0:
                while src[ip] == 0:
                    length += 255; ip += 1
                length += 31 + src[ip]; ip += 1
            m = len(out) - 1 - ((src[ip] | (src[ip + 1] << 8)) >> 2); ip += 2
            length += 2
        elif t >= 16:
            m = len(out) - ((t & 8) << 11)
            length = t & 7
            if length == 0:
                while src[ip] == 0:
                    length += 255; ip += 1
                length += 7 + src[ip]; ip += 1
            m -= (src[ip] | (src[ip + 1] << 8)) >> 2; ip += 2
            if m == len(out):
                return bytes(out)
            m -= 0x4000
            length += 2
        else:
            m = len(out) - 1 - (t >> 2) - (src[ip] << 2); ip += 1
            if m < 0:
                raise ValueError("LZO geri referansı negatif")
            out.append(out[m]); out.append(out[m + 1])
            t = src[ip - 2] & 3
            if t == 0:
                state = "loop"; continue
            out += src[ip:ip + t]; ip += t
            t = src[ip]; ip += 1
            state = "match"; continue
        if m < 0:
            raise ValueError("LZO geri referansı negatif")
        if m + length <= len(out):
            out += out[m:m + length]
        else:
            for k in range(length):
                out.append(out[m + k])
        t = src[ip - 2] & 3
        if t == 0:
            state = "loop"; continue
        out += src[ip:ip + t]; ip += t
        t = src[ip]; ip += 1
        state = "match"; continue


# ---------------------------------------------------------------- BF
class BigFile:
    def __init__(self, b: bytes):
        self.b = b
        if b[:4] != b"ABE\x00":
            raise ValueError("ABE BigFile değil")
        (self.ver, abe02, self.file_tabs, self.folder_tabs, _u05, self.file_tab_off, _u07,
         self.folder_tab_off, self.files1, self.folders1, self.files2, self.folders2) = struct.unpack_from("<12I", b, 4)
        if self.ver != 5 or self.files2 >= 0x100000000:
            raise ValueError("beklenmeyen ABE sürümü")
        self.files = []
        p = self.file_tab_off
        while len(self.files) < self.files2:
            entries, tab02, tab03 = struct.unpack_from("<III", b, p); p += 12
            for _ in range(entries):
                o = p
                nm = b[o:o + 0x40].split(b"\0")[0].decode("latin1")
                folder, prev, encap = struct.unpack_from("<III", b, o + 0x50)
                h8, h9 = struct.unpack_from("<II", b, o + 0x68)
                size = struct.unpack_from("<I", b, o + 0x74)[0]
                self.files.append(dict(nm=nm, rec=o, folder=folder, encap=encap,
                                       off=(h8 << 32) | h9, size=size))
                p += 200
            if tab02 == 0:
                p = tab03
        self.data_start = min(f["off"] for f in self.files if f["encap"] > 0)

    def read(self, e):
        b = self.b
        if e["encap"] == e["size"]:
            return b[e["off"]:e["off"] + e["size"]]
        c, o, r, t = struct.unpack_from("<4I", b, e["off"])
        p = e["off"] + 32
        if t == 2:
            return b[p:p + o]
        if t == 0:
            return lzo1x_decompress(b[p:p + c], o)
        if t == 4:
            sig, chunks = struct.unpack_from("<II", b, p); p += 8
            if sig != 1:
                raise ValueError("parçalı akış imzası")
            sizes = struct.unpack_from("<%dI" % chunks, b, p); p += 4 * chunks
            out = bytearray()
            for sz in sizes:
                if sz:
                    out += lzo1x_decompress(b[p:p + sz]); p += sz
                else:
                    out += b[p:p + 0x3fffc]; p += 0x3fffc
            return bytes(out[:o])
        if t == 3:
            return None
        raise ValueError("bilinmeyen girdi tipi %d" % t)

    def build(self, replacements: dict[str, bytes]) -> bytes:
        """Değişen dosyaları ham (tip 2) yazar; diğer ham baytları korur."""
        b = self.b
        prefix = bytearray(b[:self.data_start])
        data = bytearray()
        for e in self.files:
            if e["nm"] in replacements:
                d = replacements[e["nm"]]
                payload = struct.pack("<4I", len(d), len(d), 0, 2) + b"\xaa" * 12 + b"\xff" * 4 + d
                encap = len(payload)
                size = len(d)
            else:
                payload = b[e["off"]:e["off"] + e["encap"]]
                encap = e["encap"]
                size = e["size"]
            while len(data) % 4:
                data.append(0)
            newoff = self.data_start + len(data)
            data += payload
            rec = e["rec"]
            struct.pack_into("<I", prefix, rec + 0x58, encap)
            struct.pack_into("<II", prefix, rec + 0x68, newoff >> 32, newoff & 0xffffffff)
            struct.pack_into("<I", prefix, rec + 0x74, size)
        return bytes(prefix) + bytes(data)


# ---------------------------------------------------------------- 5ecab2f* yerelleştirme
def loc_sec_parse(d: bytes):
    """9 bölümü ayrıştırır: start, hdr (u32 list), recs [(tag,val)], pool (str)."""
    n = len(d)
    secs = []
    p = 0

    def try_sec(p):
        cands = []
        for h in range(12, 48, 4):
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
            if d[pp + 4:pp + 6][1:2] != b"\0":
                continue
            ok = sum(1 for i in range(min(cnt, 20)) if struct.unpack_from("<II", d, p + h + 28 * i)[1] < units or
                     struct.unpack_from("<II", d, p + h + 28 * i)[1] == 0xffffffff)
            if ok < min(cnt, 20) * 0.8:
                continue
            cands.append((h, cnt, pp, units, end))
        return cands

    while p < n:
        c = try_sec(p)
        if not c:
            raise ValueError("bölüm ayrıştırılamadı: %x" % p)
        h, cnt, pp, units, end = c[-1]
        hdr = list(struct.unpack_from("<%dI" % (h // 4), d, p))
        recs = [struct.unpack_from("<II", d, p + h + 28 * i) for i in range(cnt)]
        pool = d[pp + 4:pp + 4 + units * 2].decode("utf-16le")
        secs.append(dict(start=p, end=end, hdr=hdr, recs=recs, pool=pool))
        p = end
    return secs


def loc_strings(secs):
    """{tag: str} (0xffffffff ofsetli kayıtlar None)."""
    out = {}
    for s in secs:
        pool = s["pool"]
        for tag, val in s["recs"]:
            out[tag] = None if val == 0xffffffff else pool[val:].split("\0")[0]
    return out


def loc_rebuild(d: bytes, tr: dict[int, str]) -> bytes:
    """Dosyayı çeviri sözlüğüyle (tag -> TR) yeniden kurar."""
    secs = loc_sec_parse(d)
    parts = []
    for si, s in enumerate(secs):
        cnt = len(s["recs"])
        pool = []
        recbytes = bytearray()
        off = 0
        for tag, val in s["recs"]:
            if val == 0xffffffff:
                recbytes += struct.pack("<II", tag, 0xffffffff) + b"\0" * 20
                continue
            old = s["pool"][val:].split("\0")[0]
            st = tr.get(tag, old)
            if st is None:
                raise ValueError("boş çeviri: %08x" % tag)
            recbytes += struct.pack("<II", tag, off) + b"\0" * 20
            pool.append(st)
            off += len(st) + 1
        poolb = ("\0".join(pool) + "\0").encode("utf-16le") if pool else b""
        if (len(poolb) // 2) != off:
            raise ValueError("havuz birimi tutarsız")
        hdr = list(s["hdr"])
        hlen = len(hdr) * 4
        size = hlen + len(recbytes) + 4 + len(poolb)
        if len(hdr) == 6:
            hdr[2] = size - 12
            hdr[3] = size + 0x138
        elif len(hdr) == 5:
            hdr[1] = size - 8
            hdr[2] = hdr[1] + 8 * cnt - 4
        elif len(hdr) == 7:
            hdr[3] = size - 0x10
            hdr[4] = hdr[3] + 3236
        else:
            raise ValueError("beklenmeyen bölüm başlığı")
        if si == 0:
            hdr[2] = size - 12
            hdr[3] = size + 0x138
        parts.append((hdr, bytes(recbytes) + struct.pack("<I", len(poolb) // 2) + poolb, size))
    out = bytearray()
    for si, (hdr, body, size) in enumerate(parts):
        if si == 0:
            total = sum(p[2] for p in parts)
            hdr[0] = total - 4
        out += struct.pack("<%dI" % len(hdr), *hdr) + body
    return bytes(out)


def write_home(base):
    from home_extra import build
    outputs=build()
    for path,payload in outputs.items():
        dst=base/path;dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists() or dst.read_bytes()!=payload:dst.write_bytes(payload)


def main():
    import font_native, ui_native
    if '--home-only' in sys.argv:
        import hashlib
        dst=RI_KLASOR/'files'/HEDEF_BF
        ui_native.verify(dst.read_bytes(),BigFile,loc_sec_parse,loc_strings)
        write_home(RI_KLASOR/'files')
        riivolution_xml.uret(ID6,YAMA,'Just Dance 3 Special Edition Türkçe Yama','Yerelleştirme, Türkçe font glifleri, Wii güvenlik ve HOME menüsü')
        return
    if "--ui-only" in sys.argv:
        ui_native.apply(RI_KLASOR / "files" / HEDEF_BF, BigFile, loc_sec_parse, loc_strings, loc_rebuild)
        return
    if "--font-only" in sys.argv:
        dst=RI_KLASOR / "files" / HEDEF_BF
        if dst.stat().st_size > ui_native.META["size"]:
            ui_native.verify(dst.read_bytes(),BigFile,loc_sec_parse,loc_strings)
        else:
            font_native.font_only(dst, BigFile)
        return
    if not KAYNAK.is_file():
        raise SystemExit(f"Kaynak yok: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")
    tag2tr = {}
    section_of = {}
    for r in rows:
        tag = int(r["ID"], 16)
        if tag in tag2tr:
            raise ValueError("yinelenen tag %08x" % tag)
        tag2tr[tag] = r["TR"]
        section_of[tag] = int(r["BOLUM"])
    bf = BigFile(KAYNAK.read_bytes())
    ent = {e["nm"]: e for e in bf.files}
    replacements = {}
    for fn in LOC_DOSYALARI:
        if fn not in ent:
            raise ValueError("BF içinde yok: " + fn)
        src = bf.read(ent[fn])
        secs = loc_sec_parse(src)
        if len(secs) != 9:
            raise ValueError((fn, "bölüm sayısı", len(secs)))
        for si, s in enumerate(secs):
            for tag, val in s["recs"]:
                if tag not in tag2tr:
                    raise ValueError("%s: CSV'de tag yok %08x" % (fn, tag))
                if section_of[tag] != si and fn == "5ecab2f1.bin":
                    raise ValueError("bölüm uyuşmuyor %08x" % tag)
        new = loc_rebuild(src, tag2tr)
        # doğrulama: yeniden ayrıştır
        chk = loc_sec_parse(new)
        oldmap = loc_strings(secs)
        newmap = loc_strings(chk)
        if set(oldmap) != set(newmap):
            raise ValueError("tag kümesi değişti")
        for tag, trs in tag2tr.items():
            if tag in newmap and oldmap[tag] is not None:
                if fn != "5ecab2f7.bin" and newmap[tag] != trs:
                    raise ValueError("çeviri yazılamadı %08x" % tag)
        replacements[fn] = new
        print(f"  {fn}: {len(src)} -> {len(new)} bayt, {len(oldmap)} dize")
    new_bf = font_native.patch_archive(bf.build(replacements), BigFile)
    new_bf = ui_native.patch(new_bf, BigFile, loc_sec_parse, loc_strings, loc_rebuild)
    _, corrections=ui_native.load()
    replacements={fn:loc_rebuild(raw,corrections) for fn,raw in replacements.items()}
    # doğrulama: yeni BF ayrıştır ve değişen dosyaları oku
    nb = BigFile(new_bf)
    nent = {e["nm"]: e for e in nb.files}
    if len(nb.files) != len(bf.files):
        raise ValueError("BF girdi sayısı")
    for fn in LOC_DOSYALARI:
        got = nb.read(nent[fn])
        if got != replacements[fn]:
            raise ValueError("BF içine yazılamadı: " + fn)
    # Replace only generated targets; do not recursively remove the patch folder.
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import strap
    from home_extra import HASHES as EXTRA_HASHES
    expected={"JD3.bf"}|{strap.PREFIX+n for n in strap.NAMES}|set(EXTRA_HASHES)
    if (RI_KLASOR/"files").exists():
        assert {f.relative_to(RI_KLASOR/"files").as_posix() for f in (RI_KLASOR/"files").rglob("*") if f.is_file()}<=expected
    hedef = RI_KLASOR / "files" / HEDEF_BF
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(new_bf)
    strap.build(RI_KLASOR / "files")
    write_home(RI_KLASOR / "files")
    print(f"  {HEDEF_BF}: {len(bf.b)} -> {len(new_bf)} bayt; {len(replacements)} dosya değişti")
    xml = riivolution_xml.uret(
        ID6, YAMA, "Just Dance 3 Special Edition Türkçe Yama",
        "Yerelleştirme tabloları, Türkçe font glifleri ve dört Wii güvenlik grafiği Türkçe")
    print(f"Yazıldı: {hedef}")
    print(f"Yazıldı: {xml}")


# Oyunun CMAP araması için yazılan fontları onar (araclar/font_arama_dogrula.py).
if __name__ == "__main__":
    __import__("sys").path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[2] / "araclar"))
    import atexit, font_arama_dogrula
    atexit.register(font_arama_dogrula.ekle, "SJDX41")

if __name__ == "__main__":
    main()
