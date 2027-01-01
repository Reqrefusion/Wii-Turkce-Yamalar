# -*- coding: utf-8 -*-
"""RFNA (0x28 sıkıştırmalı sheet) -> RFNT (ham I4 veya IA4) dönüştürücü."""
import struct


def dec_0x28(inbuf: bytes, out_len: int) -> bytes:
    if inbuf[:1]!=b'\x28' or out_len%4 or int.from_bytes(inbuf[1:4],'little')!=out_len: raise ValueError('Invalid 0x28 header')
    out = bytearray(out_len); root = 5; symbol = 0; counter = 0; out_idx = 0
    in_idx = 0
    def u32(p):
        if p+4 > len(inbuf): raise ValueError('short Huffman stream')
        return int.from_bytes(inbuf[p:p + 4], "little")
    in32_off = 6 + (inbuf[4] << 1)
    p_rel = root
    out_len4 = out_len >> 2
    while out_len4:
        leaf0 = inbuf[p_rel]
        bits = u32(in32_off + in_idx * 4)
        for _ in range(32):
            if not out_len4: break
            top = bits >> 31
            leaf = inbuf[p_rel]
            d = 2 - (p_rel & 1)
            p_rel = p_rel + top + ((leaf << 1) & 0x7e) + d
            if ((leaf << top) & 0x80):
                symbol = ((inbuf[p_rel] << 24) | (symbol >> 8)) & 0xFFFFFFFF
                p_rel = root
                counter += 1
                if counter == 4:
                    out[out_idx * 4:out_idx * 4 + 4] = symbol.to_bytes(4, "little")
                    out_idx += 1; counter = 0; out_len4 -= 1
            bits = (bits << 1) & 0xFFFFFFFF
        in_idx += 1
    return bytes(out)


def rfna_to_rfnt(b: bytes) -> bytes:
    blocks = {}
    p = 0x10
    seq = []
    while p + 8 <= len(b):
        tag = b[p:p + 4]; sz = struct.unpack_from(">I", b, p + 4)[0]; seq.append((tag, p, sz)); blocks.setdefault(tag, []).append((p, sz)); p += sz
        if sz < 8 or p > len(b): raise ValueError('Invalid RFNA block')
    gl_p, gl_sz = blocks[b"GLGR"][0]; fin_p, fin_sz = blocks[b"FINF"][0]; tg_p, tg_sz = blocks[b"TGLP"][0]; cw_p, cw_sz = blocks[b"CWDH"][0]; cm_blocks = blocks[b"CMAP"]
    cw, ch, baseline, maxcw = b[tg_p + 8:tg_p + 12]
    tex_size = struct.unpack_from(">I", b, tg_p + 12)[0]
    tex_cnt, tex_type, char_cols, char_rows, width, height, data_off = struct.unpack_from(">HHHHHHI", b, tg_p + 16)
    if tex_type not in (0x8000, 0x8002): raise ValueError(f"Beklenmeyen texType {tex_type:#x}")
    # sheet'leri aç
    raw = bytearray(); off = 0
    for i in range(tex_cnt):
        csize = struct.unpack_from(">I", b, data_off + off)[0]
        comp = b[data_off + off + 4:data_off + off + 4 + csize]
        raw += dec_0x28(comp, tex_size)
        off += 4 + csize
    # yeni bloklar
    fin = bytearray(b[fin_p:fin_p + fin_sz])
    tglp = bytearray(b"TGLP") + struct.pack(">I", 0x20 + len(raw)) + bytes([cw, ch, baseline, maxcw]) + struct.pack(">I", tex_size)
    tglp += struct.pack(">HHHHHHI", tex_cnt, tex_type & 0x7fff, char_cols, char_rows, width, height, 0)
    tglp += raw
    cwdh = bytearray(b[cw_p:cw_p + cw_sz])
    cmap_start_old = cm_blocks[0][0]
    cmap_raw = bytearray(b[cmap_start_old:])
    new_fin_p = 0x10; new_tglp_p = 0x30; new_cwdh_p = new_tglp_p + len(tglp); new_cmap_p = new_cwdh_p + len(cwdh)
    struct.pack_into(">I", fin, 16, new_tglp_p + 8); struct.pack_into(">I", fin, 20, new_cwdh_p + 8); struct.pack_into(">I", fin, 24, new_cmap_p + 8)
    struct.pack_into(">I", tglp, 28, new_tglp_p + 0x20)
    delta = new_cmap_p - cmap_start_old
    # CMAP zincirindeki pos alanlarını kaydır
    q = 0
    while q + 8 <= len(cmap_raw):
        tag = cmap_raw[q:q + 4]; sz = struct.unpack_from(">I", cmap_raw, q + 4)[0]
        if tag != b"CMAP": break
        pos = struct.unpack_from(">I", cmap_raw, q + 16)[0]
        if pos: struct.pack_into(">I", cmap_raw, q + 16, pos + delta)
        if sz < 20 or q + sz > len(cmap_raw): raise ValueError('Invalid CMAP')
        q += sz
    total = 0x10 + len(fin) + len(tglp) + len(cwdh) + len(cmap_raw)
    hdr = b"RFNT" + b"\xfe\xff\x01\x04" + struct.pack(">I", total) + struct.pack(">HH", 0x10, 3 + len(cm_blocks))
    return hdr + bytes(fin) + bytes(tglp) + bytes(cwdh) + bytes(cmap_raw)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    R = Path(r"C:\Users\furka\Documents\GitHub\Wii-Türkçe-Yamalar\araclar"); sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "msbt")); import brfnt_tr
    p = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\R22P01\kaynak\DATA\files\event\font_ed\en\poko_0714.brfna")
    y = rfna_to_rfnt(p.read_bytes()); print("rfnt", len(y), y[:16])
    f = brfnt_tr.Font(y); print("fmt", f.fmt, "cw,ch", f.cw, f.ch, "sheets", f.sheets, "cmap", len(f.cmap), "TRonce", "".join(c for c in "çöüÇÖÜ" if ord(c) in f.cmap))
    z, rap = brfnt_tr.font_isle(y, set("ğĞıİşŞçöüÇÖÜabc")); f2 = brfnt_tr.Font(z); print("patched", len(y), "->", len(z), "TR", "".join(c for c in "ğĞıİşŞ" if ord(c) in f2.cmap))
    Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii\poko_test.rfnt").write_bytes(z)




