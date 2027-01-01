# -*- coding: utf-8 -*-
"""Good-Feel GFMC mesaj konteyneri (Kirby's Epic Yarn) okuyucu/yazıcı.

Yapı (büyük-endian):
  0x00 'GFMC', 0x00010000, dosya boyu, sec1_off(0x1c), sec2_off(0x81c), sec3_off, text_off
  sec2: n x 12 bayt (mesaj kimliği/özet, 1, sec3 bayt ofseti)
  sec3: n x u32 metin ofseti (text_off'a göre)
  metin: kayıtlar: 00 0a 'PG' + bloklar + 00 0b 'PG'
         blok: 00 0a 'TX' + u32 karakter sayısı + UTF-16BE metin
"""
from __future__ import annotations
import struct
from pathlib import Path

PG_AC = b"\x00\x0aPG"
PG_KAP = b"\x00\x0bPG"
TX = b"\x00\x0aTX"


def coz(b: bytes) -> dict:
    assert b[:4] == b"GFMC", b[:4]
    magic, surum, boy, sec1, sec2, sec3, tb = struct.unpack_from(">7I", b, 0)
    assert sec2 == 0x81c
    n = (sec3 - sec2) // 12
    assert sec3 - sec2 == n * 12
    assert (tb - sec3) == n * 4
    sec2_ham = b[sec2:sec3]
    sec3_offsets = [struct.unpack_from(">I", b, sec3 + 4 * i)[0] for i in range(n)]
    text = b[tb:]
    uniq = sorted(set(sec3_offsets))
    assert uniq and uniq[0] == 0
    recs = {}
    for j, o in enumerate(uniq):
        e = uniq[j + 1] if j + 1 < len(uniq) else len(text)
        r = text[o:e]
        assert r[:4] == PG_AC and r[-4:] == PG_KAP, (o, r[:8], r[-8:])
        i = 4
        bloklar = []
        while i < len(r) - 4:
            assert r[i:i + 4] == TX, (o, i, r[i:i + 4])
            ln = struct.unpack_from(">I", r, i + 4)[0]
            body = r[i + 8:i + 8 + 2 * ln]
            assert len(body) == 2 * ln
            bloklar.append(body.decode("utf-16-be"))
            i += 8 + 2 * ln
        assert i == len(r) - 4
        recs[o] = bloklar
    # sec3'teki her ofset bir kayda işaret etmeli; sıra: sorted uniq
    return dict(boy=boy, sec1_ham=b[sec1:sec2], sec2_ham=sec2_ham, n=n,
                offsets=sec3_offsets, sira=uniq, recs=recs)


def kur(sec1_ham: bytes, sec2_ham: bytes, offsets: list[int], sira: list[int],
        recs: dict[int, list[str]]) -> bytes:
    """Kayıtları yeniden serileştirip GFMC dosyası üretir. offsets: eski ofsetler."""
    yeni_text = bytearray()
    eski_yeni = {}
    for o in sira:
        eski_yeni[o] = len(yeni_text)
        bloklar = recs[o]
        r = bytearray(PG_AC)
        for s in bloklar:
            ham = s.encode("utf-16-be")
            r += TX + struct.pack(">I", len(ham)//2) + ham
        r += PG_KAP
        yeni_text += r
    yeni_offsets = [eski_yeni[o] for o in offsets]
    n = len(offsets)
    sec1 = 0x1c
    sec2 = 0x81c
    sec3 = sec2 + n * 12
    tb = sec3 + n * 4
    boy = tb + len(yeni_text)
    out = bytearray()
    out += struct.pack(">7I", 0x47464D43, 0x00010000, boy, sec1, sec2, sec3, tb)
    out += sec1_ham
    out += sec2_ham
    for o in yeni_offsets:
        out += struct.pack(">I", o)
    out += yeni_text
    assert len(out) == boy
    return bytes(out)
