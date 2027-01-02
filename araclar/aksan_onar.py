"""Yamalı BRFNT'lerde kusurlu aksanlı harfleri aksan_kur ile yeniden kurar.

Kusur: nokta harfin genişliğinden taşıyor, işaretli büyük harf satır çizgisinin altına inmiş
ya da çengel harften kopuk. Özgün, sağlam harflere dokunulmaz. Dosya boyu değişmez;
sıkıştırılmış kaplar (LZ10/LZ11/Yaz0) aynı biçimde yeniden sıkıştırılır.

python aksan_onar.py <ID6> [--yaz]
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ARAC = Path(__file__).resolve().parent
sys.path.insert(0, str(ARAC))
import aksan_kur as A  # noqa: E402
import brfnt_tr as BT  # noqa: E402
import lz77  # noqa: E402
import strap_ortak as SO  # noqa: E402
from gorsel_yaz0 import yaz0_ac  # noqa: E402

REPO = ARAC.parent


def kusurlu(f: BT.Font, ch: str) -> bool:
    taban = BT.bbox(BT.glyph_planes(f, f.gid(A.KAYNAK[ch]))[0])
    duzlem = BT.glyph_planes(f, f.gid(ch))[0]
    kutu = BT.bbox(duzlem)
    if not taban or not kutu:
        return False
    _, genislik, _ = f.metrik(f.gid(ch))
    tabani = f.metrik(f.gid(A.KAYNAK[ch]))[1]
    if ch in "öÖüÜ" and kutu[2] > genislik + 1 and kutu[2] - genislik > taban[2] - tabani + 1:
        return True
    if ch in "İÖÜĞ" and kutu[3] - taban[3] >= max(3, round(f.ch * .06)):
        return True
    if ch in "çÇşŞ":
        bos = [y for y in range(taban[3] + 1, kutu[3] + 1) if not any(v > 4 for v in duzlem[y])]
        return bool(bos) and bos[0] < kutu[3]
    return False


def font_onar(veri: bytes) -> tuple[bytes, list[str]]:
    try:
        f = BT.Font(veri)
        adaylar = [c for c in A.KAYNAK if c != "ı" and ord(c) in f.cmap and ord(A.KAYNAK[c]) in f.cmap
                   and f.cmap[ord(c)] != f.cmap[ord(A.KAYNAK[c])]]
        bozuk = [c for c in adaylar if kusurlu(f, c)]
        if not bozuk:
            return veri, []
        # çengeller aynı biçimde görünsün
        # noktaları taşan fontta ö/ü'yü biz üretmişiz; ince çizgi çengellerini de yenile
        if any(c in bozuk for c in "çÇşŞ") or any(c in bozuk for c in "öü"):
            bozuk += [c for c in "çÇşŞ" if c in adaylar and c not in bozuk]
        yeni = {c: A.kur(f, c) for c in bozuk}
    except (ValueError, TypeError, IndexError, KeyError, StopIteration, struct.error) as e:
        print("  atlandı:", type(e).__name__, e)
        return veri, []
    for c, planes in yeni.items():
        BT.write_planes(f, f.gid(c), planes)
    f.f[f.ptr:f.ptr + len(f.tex)] = f.tex
    f.arc[f.off:f.off + f.font_boyutu] = f.f
    return bytes(f.arc), bozuk


def govde_onar(b: bytes) -> tuple[bytes, list[str]]:
    """Bayt bloğundaki her RFNT'yi yerinde onar."""
    out, hepsi = bytearray(b), []
    p = b.find(b"RFNT\xfe\xff")
    while p >= 0:
        boy = struct.unpack_from(">I", b, p + 8)[0]
        if 32 < boy <= len(b) - p:
            yeni, bozuk = font_onar(bytes(b[p:p + boy]))
            if bozuk:
                assert len(yeni) == boy
                out[p:p + boy] = yeni
                hepsi += bozuk
        p = b.find(b"RFNT\xfe\xff", p + 8)
    return bytes(out), hepsi


def oyun_onar(gid: str, yaz: bool) -> int:
    oyun = next(d for d in REPO.iterdir() if d.is_dir() and d.name.endswith(f"[{gid}]"))
    toplam = 0
    for p in sorted((oyun / "yama").rglob("*")):
        if not p.is_file() or p.suffix.lower() in (".xml", ".thp") or p.stat().st_size > 60_000_000:
            continue
        ham = p.read_bytes()
        sik = None
        if ham[:4] == b"Yaz0":
            b, sik = yaz0_ac(ham), "yaz0"
        elif ham[:1] in (b"\x10", b"\x11") and 0 < int.from_bytes(ham[1:4], "little") < 1 << 25:
            try:
                b, sik = lz77.ac(ham), ham[0]
            except Exception:
                b = ham
        else:
            b = ham
        yeni, bozuk = govde_onar(b)
        if not bozuk:
            continue
        if sik == "yaz0":
            yeni = SO.yaz0_sikistir(yeni, ham[:16])
            assert yaz0_ac(yeni)[:8] == b[:8]
        elif sik == 0x10:
            yeni = lz77.sikistir_lz10(yeni)
        elif sik == 0x11:
            yeni = lz77.sikistir_lz11(yeni)
        toplam += len(bozuk)
        print(" ", p.relative_to(oyun).as_posix(), "".join(sorted(set(bozuk))), "sıkıştırma", sik,
              "boy", len(ham), "->", len(yeni))
        if yaz:
            p.write_bytes(yeni)
    print(gid, "onarılan harf:", toplam, "(yazıldı)" if yaz else "(deneme)")
    return toplam


def main() -> None:
    oyun_onar(sys.argv[1], "--yaz" in sys.argv)


if __name__ == "__main__":
    main()
