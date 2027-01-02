"""Yaz0 açıcı."""
import struct


def yaz0_ac(b: bytes) -> bytes:
    n = struct.unpack_from(">I", b, 4)[0]
    o, p, kod, bit = bytearray(), 16, 0, 0
    while len(o) < n:
        if not bit:
            kod, p, bit = b[p], p + 1, 8
        if kod & 0x80:
            o.append(b[p])
            p += 1
        else:
            b1, b2 = b[p], b[p + 1]
            p += 2
            uz, geri = b1 >> 4, ((b1 & 15) << 8 | b2) + 1
            if not uz:
                uz = b[p] + 0x12
                p += 1
            else:
                uz += 2
            for _ in range(uz):
                o.append(o[-geri])
        kod <<= 1
        bit -= 1
    return bytes(o)
