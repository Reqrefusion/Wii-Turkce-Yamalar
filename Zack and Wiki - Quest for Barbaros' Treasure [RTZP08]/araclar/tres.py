#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zack & Wiki [RTZP08] TRES mesaj konteyneri okuyucu/yazıcı.

Yapı (büyük-endian):
  0x00 'TRES', u32 ?, u32 tablo_sonu(=0x120a0), u32 aynı, ... (0x20 başlık)
  0x20: N x 16 bayt giriş: u32 metin_ofseti (metin havuzu başına göre),
        kalan 12 bayt korunur.
  havuz_başı = header[0x08] + 0x10; başta 16 baytlık sabit ön ek
  ('In Progress\\0...'), ardından 16 bayta hizalanmış NUL sonlu UTF-8 dizeler.
"""
from __future__ import annotations

BASE_EK = 0x10


def oku(b: bytes) -> dict:
    if b[:4] != b"TRES":
        raise ValueError("TRES değil")
    base = int.from_bytes(b[8:12], "big") + BASE_EK
    if not 32<=base<=len(b)-16 or len(b)%16:
        raise ValueError("TRES sınır/hizalama hatası")
    n = (base - 0x20) // 16
    if int.from_bytes(b[4:8],"big") != n+1 or int.from_bytes(b[12:16],"big")!=base-16:
        raise ValueError("TRES kayıt sayısı/başlık uyuşmuyor")
    if 0x20 + n * 16 != base:
        raise ValueError("TRES tablo boyu uyuşmuyor")
    kayitlar = []
    for i in range(n):
        o = 0x20 + 16 * i
        off = int.from_bytes(b[o:o + 4], "big")
        p = base + off
        if off%16 or off<16 or not base+16<=p<len(b):
            raise ValueError("TRES dize ofseti")
        q = b.find(b"\0", p)
        if q < 0:
            raise ValueError(f"dize sonu yok: giriş {i}")
        kayitlar.append(dict(rec=bytes(b[o:o + 16]), off=off, metin=b[p:q].decode("utf-8")))
    offsets=[k["off"] for k in kayitlar]
    if offsets!=sorted(set(offsets)) or offsets[0]<16:
        raise ValueError("TRES kaynak ofset sırası")
    for i,k in enumerate(kayitlar):
        p=base+k["off"];end=b.index(0,p)+1
        stop=base+offsets[i+1] if i+1<n else len(b)
        if stop!=(end+15)&~15 or any(b[end:stop]):
            raise ValueError(f"TRES padding: {i}")
    return dict(header=bytes(b[:0x20]), onek=bytes(b[base:base + offsets[0]]), kayitlar=kayitlar,
                tablo_sonu=int.from_bytes(b[8:12], "big"), ham=b)


def kur(g: dict, yeni_metinler: list[str]) -> bytes:
    """yeni_metinler: giriş sırasıyla yeni dizeler (UTF-8 yazılır)."""
    kayitlar = g["kayitlar"]
    if len(yeni_metinler) != len(kayitlar):
        raise ValueError("giriş sayısı uyuşmuyor")
    # ofset sırası tablo sırasıyla aynı olmalı
    eski_off = [k["off"] for k in kayitlar]
    if eski_off != sorted(eski_off) or len(set(eski_off)) != len(eski_off):
        raise ValueError("TRES ofsetleri artan/tekil değil")
    havuz = bytearray(g["onek"])
    yeni_off = []
    for s in yeni_metinler:
        yeni_off.append(len(havuz))
        ham = s.encode("utf-8") + b"\0"
        havuz += ham
        kalan = (-len(havuz)) % 16
        if kalan:
            havuz += b"\0" * kalan
    tablo = bytearray()
    for k, off in zip(kayitlar, yeni_off):
        rec = bytearray(k["rec"])
        rec[0:4] = off.to_bytes(4, "big")
        tablo += rec
    base = g["tablo_sonu"] + BASE_EK
    govde = g["header"] + bytes(tablo)
    if len(govde) != base:
        raise ValueError("başlık/tablo hizalama hatası")
    return govde + bytes(havuz)
