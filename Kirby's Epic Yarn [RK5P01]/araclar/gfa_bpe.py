# -*- coding: utf-8 -*-
"""Good-Feel GFA (GFAC/GFCP/BPE) okuyucu, yazıcı ve BPE sıkıştırıcı.

RK5P01 (Kirby's Epic Yarn) font arşivleri için yazıldı.
GFAC: küçük-endian başlık + 12 baytlık dosya girişi + GFCP (sıkıştırılmış veri).
GFCP tür 1: Nintendo BPE.
"""
from __future__ import annotations
import struct
from pathlib import Path

BLOCK = 20000


# ---------------------------------------------------------------- BPE çözücü
def bpe_decompress(data: bytes, expected: int | None = None) -> bytes:
    inp = data
    n = len(inp)
    pos = 0
    out = bytearray()

    def getc():
        nonlocal pos
        if pos >= n:
            return None
        c = inp[pos]
        pos += 1
        return c

    while pos < n:
        a = list(range(256))
        b = list(range(256))
        num3 = getc()
        if num3 is None:
            break
        idx = 0
        while True:
            if num3 > 127:
                idx += num3 - 127
                num3 = 0
            if idx >= 256:
                break
            cnt = 0
            while cnt <= num3:
                if idx >= 256:
                    break
                v = getc()
                if v is None:
                    return bytes(out)
                a[idx] = v
                if idx != v:
                    v2 = getc()
                    if v2 is None:
                        return bytes(out)
                    b[idx] = v2
                cnt += 1
                idx += 1
            if idx != 256:
                v = getc()
                if v is None:
                    return bytes(out)
                num3 = v
            else:
                break
        hi = getc()
        lo = getc()
        if hi is None or lo is None:
            break
        num5 = (hi << 8) | lo
        stack: list[int] = []
        while True:
            if stack:
                index2 = stack.pop()
            elif num5 > 0:
                num5 -= 1
                v = getc()
                if v is None:
                    return bytes(out)
                index2 = v
            else:
                break
            if index2 == a[index2]:
                out.append(index2)
            else:
                stack.append(b[index2])
                stack.append(a[index2])
        if expected is not None and len(out) >= expected:
            return bytes(out[:expected])
    return bytes(out)


# ---------------------------------------------------------------- BPE sıkıştırıcı
def _blok_sikistir(chunk: bytes) -> bytes:
    a = list(range(256))
    b = list(range(256))
    symbols = list(chunk)
    bos = [i for i in range(256) if i not in set(chunk)]
    # en sık çifti bul, boş yuva varsa değiştir
    while bos:
        say = {}
        onceki = -1
        for i in range(len(symbols) - 1):
            x, y = symbols[i], symbols[i + 1]
            if x == onceki:
                onceki = -1
                continue
            key = (x, y)
            say[key] = say.get(key, 0) + 1
            onceki = y
        if not say:
            break
        (ex, ey), ec = max(say.items(), key=lambda kv: (kv[1], -kv[0][0], -kv[0][1]))
        if ec < 3:
            break
        slot = bos.pop()  # yüksek bayt değerleri önce
        a[slot], b[slot] = ex, ey
        yeni = []
        i = 0
        L = len(symbols)
        while i < L:
            if i + 1 < L and symbols[i] == ex and symbols[i + 1] == ey:
                yeni.append(slot)
                i += 2
            else:
                yeni.append(symbols[i])
                i += 1
        symbols = yeni
        if len(symbols) > 65000:
            break
    # tablo kodla: iki parça, her biri 128 giriş (kontrol = 127)
    tab = bytearray()
    for bas in (0, 128):
        tab.append(127)
        for i in range(bas, bas + 128):
            tab.append(a[i])
            if a[i] != i:
                tab.append(b[i])
    n5 = len(symbols)
    return bytes(tab) + struct.pack(">H", n5) + bytes(symbols)


def bpe_compress(data: bytes) -> bytes:
    out = bytearray()
    for o in range(0, len(data), BLOCK):
        out += _blok_sikistir(data[o:o + BLOCK])
    return bytes(out)


# ---------------------------------------------------------------- GFAC
def gfa_oku(path_or_bytes) -> dict:
    raw = Path(path_or_bytes).read_bytes() if not isinstance(path_or_bytes, (bytes, bytearray)) else bytes(path_or_bytes)
    assert raw[:4] == b"GFAC", raw[:4]
    unknown1, version, info_off, info_size, data_off, data_size = struct.unpack_from("<6I", raw, 4)
    pad = raw[0x1c:0x1c + 16]
    p = info_off
    count = struct.unpack_from("<I", raw, p)[0]; p += 4
    entries = []
    for _ in range(count):
        h, nameoff, size, off = struct.unpack_from("<4I", raw, p); p += 16
        nstart = nameoff & 0x00ffffff
        name = raw[nstart:raw.find(b"\0", nstart)].decode("ascii", "replace")
        entries.append(dict(hash=h, nameoff=nameoff, name=name, size=size, off=off))
    assert raw[data_off:data_off + 4] == b"GFCP", raw[data_off:data_off + 4]
    gver, ctype, dec_size, comp_size = struct.unpack_from("<4I", raw, data_off + 4)
    comp = raw[data_off + 20:data_off + 20 + comp_size]
    if ctype == 1:
        dec = bpe_decompress(comp, dec_size)
    else:
        raise ValueError(f"desteklenmeyen GFCP türü {ctype}")
    assert len(dec) == dec_size, (len(dec), dec_size)
    return dict(unknown1=unknown1, version=version, info_off=info_off, info_size=info_size,
                data_off=data_off, data_size=data_size, pad=pad, entries=entries,
                gver=gver, ctype=ctype, dec=dec)


def gfa_yaz(gfa: dict, yeni_dec: bytes, sikistir=None) -> bytes:
    """Okunan GFAC başlığını koruyarak yeni açılmış veriyle yeni GFA üretir."""
    sikistir = sikistir or bpe_compress
    comp = sikistir(yeni_dec)
    head = bytearray()
    head += b"GFAC"
    data_off = gfa["data_off"]
    # başlık alanları
    head += struct.pack("<6I", gfa["unknown1"], gfa["version"], gfa["info_off"], gfa["info_size"],
                        data_off, len(comp) + 20)
    head += bytes(16)
    assert len(head) == 0x2c
    # orijinal giriş tablosu ve isim bölgesini koru, yalnız size/offset güncelle
    entries = gfa["entries"]
    head += struct.pack("<I", len(entries))
    for e in entries:
        head += struct.pack("<4I", e["hash"], e["nameoff"], len(yeni_dec), data_off)
    # isim bölgesi + dolgu: data_off'a kadar orijinal başlıktan kopyala
    # (orijinal dosyadan isim alanını yeniden kur)
    assert len(entries) == 1
    name = entries[0]["name"].encode("ascii") + b"\0"
    nstart = entries[0]["nameoff"] & 0x00ffffff
    assert len(head) == nstart, (hex(len(head)), hex(nstart))
    head += name
    while len(head) < data_off:
        head.append(0)
    assert len(head) == data_off
    head += b"GFCP" + struct.pack("<4I", gfa["gver"], gfa["ctype"], len(yeni_dec), len(comp))
    head += comp
    return bytes(head)
