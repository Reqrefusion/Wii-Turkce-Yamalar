#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wario Land: The Shake Dimension [RWLP01] biçim araçları.

- GFAC (çok girdili, küçük-endian başlık) + GFCP tür 1 (Nintendo BPE) okuyucu/yazıcı
- BMG (MESGbmg1, değişken giriş boylu INF1 + DAT1) okuyucu/yazıcı
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

# ------------------------------------------------------------------ BPE
BLOCK = 20000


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


def _blok_sikistir(chunk: bytes) -> bytes:
    a = list(range(256))
    b = list(range(256))
    symbols = list(chunk)
    kume = set(chunk)
    bos = [i for i in range(256) if i not in kume]
    while bos:
        say: dict[tuple[int, int], int] = {}
        onceki = -1
        for i in range(len(symbols) - 1):
            x, y = symbols[i], symbols[i + 1]
            if x == onceki:
                onceki = -1
                continue
            say[(x, y)] = say.get((x, y), 0) + 1
            onceki = y
        if not say:
            break
        (ex, ey), ec = max(say.items(), key=lambda kv: (kv[1], -kv[0][0], -kv[0][1]))
        if ec < 3:
            break
        slot = bos.pop()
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
    tab = bytearray()
    for bas in (0, 128):
        tab.append(127)
        for i in range(bas, bas + 128):
            tab.append(a[i])
            if a[i] != i:
                tab.append(b[i])
    return bytes(tab) + struct.pack(">H", len(symbols)) + bytes(symbols)


def bpe_compress(data: bytes) -> bytes:
    return b"".join(_blok_sikistir(data[o:o + BLOCK]) for o in range(0, len(data), BLOCK))


# ------------------------------------------------------------------ GFAC
def gfa_oku(path_or_bytes) -> dict:
    raw = Path(path_or_bytes).read_bytes() if not isinstance(path_or_bytes, (bytes, bytearray)) else bytes(path_or_bytes)
    assert raw[:4] == b"GFAC", raw[:4]
    unknown1, version, info_off, info_size, data_off, data_size = struct.unpack_from("<6I", raw, 4)
    count = struct.unpack_from("<I", raw, info_off)[0]
    entries = []
    for i in range(count):
        h, nameoff, size, off = struct.unpack_from("<4I", raw, info_off + 4 + 16 * i)
        nstart = nameoff & 0x00FFFFFF
        name = raw[nstart:raw.find(b"\0", nstart)].decode("ascii", "replace")
        entries.append(dict(hash=h, nameoff=nameoff, name=name, size=size, off=off))
    assert raw[data_off:data_off + 4] == b"GFCP", raw[data_off:data_off + 4]
    gver, ctype, dec_size, comp_size = struct.unpack_from("<4I", raw, data_off + 4)
    assert ctype == 1, ctype
    dec = bpe_decompress(raw[data_off + 20:data_off + 20 + comp_size], dec_size)
    assert len(dec) == dec_size
    for e in entries:
        rel = e["off"] - data_off
        e["rel"] = rel
        e["data"] = dec[rel:rel + e["size"]]
    return dict(raw=raw, unknown1=unknown1, version=version, info_off=info_off, info_size=info_size,
                data_off=data_off, data_size=data_size, entries=entries, gver=gver, ctype=ctype, dec=dec)


def gfa_yaz(g: dict, yeni_veriler: dict[str, bytes], sikistir=None) -> bytes:
    sikistir = sikistir or bpe_compress
    dec = bytearray()
    yeni_entries = []
    for e in g["entries"]:
        data = yeni_veriler.get(e["name"], e["data"])
        rel = len(dec)
        dec += data
        yeni_entries.append(dict(e, size=len(data), rel=rel, off=g["data_off"] + rel))
    comp = sikistir(bytes(dec))
    out = bytearray(g["raw"][:g["info_off"]])
    out += struct.pack("<I", len(yeni_entries))
    for e in yeni_entries:
        out += struct.pack("<4I", e["hash"], e["nameoff"], e["size"], e["off"])
    name_end = g["info_off"] + 4 + 16 * len(yeni_entries)
    out += g["raw"][name_end:g["data_off"]]
    assert len(out) == g["data_off"], (len(out), g["data_off"])
    out += b"GFCP" + struct.pack("<4I", g["gver"], g["ctype"], len(dec), len(comp)) + comp
    struct.pack_into("<I", out, 0x18, len(comp) + 20)
    return bytes(out)


# ------------------------------------------------------------------ U8 (iç arşiv)
def u8_ac(b: bytes):
    if b[:4] != b"U\xaa8-":
        raise ValueError("U8 değil")
    root_off, hdr_size, data_off = struct.unpack_from(">III", b, 4)
    n = struct.unpack_from(">I", b, root_off + 8)[0]
    base = root_off + n * 12
    entries = []
    for i in range(1, n):
        p = root_off + i * 12
        typ = b[p]
        no = int.from_bytes(b[p + 1:p + 4], "big")
        do, sz = struct.unpack_from(">II", b, p + 4)
        son = b.find(b"\x00", base + no)
        name = b[base + no:son].decode("latin1")
        entries.append((name, b[do:do + sz]))
    return entries


def u8_kur(entries: list[tuple[str, bytes]]) -> bytes:
    n = len(entries) + 1
    root_off = 0x20
    base = root_off + n * 12
    isimler = bytearray(b"\x00")
    nameoffs = []
    for name, _ in entries:
        nameoffs.append(len(isimler))
        isimler += name.encode("latin1") + b"\x00"
    data_off = (base + len(isimler) + 0x1F) & ~0x1F
    nodes = bytearray()
    nodes += bytes([1]) + b"\x00\x00\x00" + struct.pack(">II", 0, n)
    cur = data_off
    veriler = bytearray()
    for (name, data), no in zip(entries, nameoffs):
        nodes += bytes([0]) + no.to_bytes(3, "big") + struct.pack(">II", cur, len(data))
        veriler += data
        cur += len(data)
        pad = (-cur) & 0x1F
        if pad:
            veriler += b"\x00" * pad
            cur += pad
    hdr = b"U\xaa8-" + struct.pack(">III", root_off, base + len(isimler), data_off) + b"\x00" * 16
    govde = hdr + bytes(nodes) + bytes(isimler)
    govde += b"\x00" * (data_off - len(govde))
    return govde + bytes(veriler)


# ------------------------------------------------------------------ BMG
_ESC = re.compile(r"\[\[(\d+)\]\]")


def bmg_oku(b: bytes) -> dict:
    if b[:8] != b"MESGbmg1":
        raise ValueError("BMG değil")
    inf_p = 0x20
    inf_sz = struct.unpack_from(">I", b, inf_p + 4)[0]
    count, entsz = struct.unpack_from(">HH", b, inf_p + 8)
    dat_p = inf_p + inf_sz
    base = dat_p + 8
    offs = [struct.unpack_from(">I", b, inf_p + 16 + i * entsz)[0] for i in range(count)]
    mesajlar, escapes = [], []
    for off in offs:
        p = base + off
        parts, esc, metin = [], [], []
        while p + 2 <= len(b):
            if b[p:p + 2] == b"\x00\x1a":
                if metin:
                    parts.append("".join(metin)); metin = []
                size = b[p + 2]
                if size < 3:
                    raise ValueError(f"geçersiz escape boyutu {size}")
                esc.append(bytes(b[p:p + size]))
                parts.append(f"[[{len(esc) - 1}]]")
                p += size
            elif b[p:p + 2] == b"\x00\x00":
                break
            else:
                metin.append(b[p:p + 2].decode("utf-16-be"))
                p += 2
        if metin:
            parts.append("".join(metin))
        mesajlar.append("".join(parts))
        escapes.append(esc)
    return dict(count=count, entsz=entsz, mesajlar=mesajlar, escapes=escapes, ham=b, inf_p=inf_p, inf_sz=inf_sz)


def bmg_kodla(tokens: str, escapes: list[bytes]) -> bytes:
    out = bytearray()
    p = 0
    for m in _ESC.finditer(tokens):
        out += tokens[p:m.start()].encode("utf-16-be")
        out += escapes[int(m.group(1))]
        p = m.end()
    out += tokens[p:].encode("utf-16-be")
    return bytes(out)


def bmg_yaz(v: dict, tr_tokens: list[str]) -> bytes:
    ham = v["ham"]
    inf_p, inf_sz = v["inf_p"], v["inf_sz"]
    inf = bytearray(ham[inf_p:inf_p + inf_sz])
    dat_p = inf_p + inf_sz
    dat_sz = struct.unpack_from(">I", ham, dat_p + 4)[0]
    mid = ham[dat_p + dat_sz:]
    payload = bytearray(b"\x00\x00")
    for i, tok in enumerate(tr_tokens):
        off = len(payload)
        struct.pack_into(">I", inf, 16 + i * v["entsz"], off)
        payload += bmg_kodla(tok, v["escapes"][i]) + b"\x00\x00"
    payload += bytes((-(8 + len(payload))) & 31)
    dat_sz_yeni = 8 + len(payload)
    total = 0x20 + len(inf) + dat_sz_yeni + len(mid)
    header = bytearray(ham[:0x20])
    struct.pack_into(">I", header, 8, total)
    return bytes(header) + bytes(inf) + b"DAT1" + struct.pack(">I", dat_sz_yeni) + bytes(payload) + mid


def u8_members(raw: bytes):
    """Read native directory stack and files without conflating node types."""
    assert raw[:4] == b"U\xaa8-"
    root, hdr, dataoff = struct.unpack_from(">III", raw, 4)
    count = struct.unpack_from(">I", raw, root+8)[0]
    pool = root + count*12
    stack=[(count,"")]
    members={}
    for i in range(1,count):
        while i>=stack[-1][0]:stack.pop()
        pos=root+i*12; word,off,size=struct.unpack_from(">III",raw,pos)
        nameoff=pool+(word&0xffffff)
        assert nameoff<dataoff
        name=raw[nameoff:raw.index(0,nameoff)].decode("latin-1")
        path=stack[-1][1]+"/"+name
        if word>>24:
            assert word>>24==1 and i<size<=stack[-1][0]
            stack.append((size,path))
        else:
            assert off>=dataoff and off+size<=len(raw) and path not in members
            members[path]=(pos,off,size)
    return members

def u8_replace(raw: bytes, replacements: dict[str,bytes]):
    """Keep directory/index/name pool and all original bytes. Append changed
    file bodies at native 32-byte alignment; update only their file records."""
    members=u8_members(raw);assert replacements.keys()<=members.keys()
    out=bytearray(raw)
    for name in sorted(replacements,key=lambda n:members[n][0]):
        pos,off,size=members[name];data=replacements[name]
        assert raw[off:off+size]!=data
        out.extend(bytes((-len(out))&31));off=len(out);out.extend(data)
        struct.pack_into(">II",out,pos+4,off,len(data))
    out.extend(bytes((-len(out))&31))
    return bytes(out)
