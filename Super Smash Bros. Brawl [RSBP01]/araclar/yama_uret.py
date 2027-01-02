#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Super Smash Bros. Brawl [RSBP01] Türkçe yama üreticisi.

Metin: DATA/files/menu/msg/*_en.msbin (21 dosya). Biçim: (N+1) adet big-endian
  u32 ofset tablosu (ilk değer = tablo boyu = 4*(N+1), son değer = dosya boyu)
  ve ardından ofset aralıklarıyla sınırlanan N adet UTF-8 dizesi (NUL yok).
  ceviri/mensajes.csv (Dosya, Sira, EN, TR) ile yalnızca İngilizce (_en)
  dosyalar çevrilir; tablo/offets yeniden hesaplanır, diğer diller değişmez.

Font: Beş native RFNT; I4 boş glif yuvaları, özgün terminal sparse CMAP tablosunda altı yeni kayıt. LZ10 sıkıştırılmış fontlar özgün native biçiminde.
Çıktı: Riivolution XML, ayrı MSBIN, native ARC runtime kopyaları ve beş font.
"""
from __future__ import annotations

import csv
import hashlib
import os
import re
import struct
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar"))
import brfnt_tr  # noqa: E402
import brfnt_kapsama as BK  # noqa: E402
import riivolution_xml  # noqa: E402

ID6 = "RSBP01"
TEMP = Path(os.environ.get("TEMP", r"C:\Users\furka\AppData\Local\Temp"))
KAYNAK = Path(os.environ.get("RSBP01_SOURCE", str(TEMP / "opencode" / "wii" / ID6 / "kaynak" / "DATA" / "files")))
if "RSBP01_SOURCE" not in os.environ:
    base=Path.home()/"AppData"/"Local"/"Temp"/"opencode"/"wii"/ID6/"kaynak"
    KAYNAK=(base/"files") if (base/"files/menu/msg").is_dir() else base/"DATA/files"
MSG_KAYNAK = KAYNAK / "menu" / "msg"
FONT = KAYNAK / "system" / "font" / "font_melee.brfnt"
CSV = OYUN / "ceviri" / "mensajes.csv"
YAMA = OYUN / "yama"
RI_KLASOR = YAMA / "riivolution" / ID6
TOKRE = re.compile(rb"[\x20-\x7e]+|[\x00-\x09\x0b-\x1f\x7f-\xff]+|\n")
TR_HEDEF = ["ğ", "Ğ", "ı", "İ", "ş", "Ş"]
TR_KOD = {"ğ": 0x011F, "Ğ": 0x011E, "ı": 0x0131, "İ": 0x0130, "ş": 0x015F, "Ş": 0x015E}


# ---------------------------------------------------------------- MSBIN
def msbin_oku(b: bytes) -> list[bytes]:
    if len(b) < 8:
        raise ValueError("msbin başlığı eksik")
    first = struct.unpack_from(">I", b, 0)[0]
    if first % 4 or first > len(b) or first < 8:
        raise ValueError(("geçersiz msbin başlığı", hex(first)))
    n = first // 4
    offs = list(struct.unpack_from(">%dI" % n, b, 0))
    if offs[0] != first or offs[-1] != len(b):
        raise ValueError(("msbin sınırları", offs[0], offs[-1], len(b)))
    if any(offs[i] > offs[i + 1] for i in range(n - 1)):
        raise ValueError("msbin ofsetleri sıralı değil")
    return [b[offs[i]:offs[i + 1]] for i in range(n - 1)]


def msbin_yaz(strings: list[bytes]) -> bytes:
    off = 4 * (len(strings) + 1)
    offs = []
    for s in strings:
        offs.append(off)
        off += len(s)
    offs.append(off)
    return struct.pack(">%dI" % len(offs), *offs) + b"".join(strings)


def disp(raw: bytes) -> str:
    out = []
    i = 0
    n = len(raw)
    tok = bytearray()
    def flush():
        if tok:
            out.append("⟦" + tok.hex().upper() + "⟧")
            tok.clear()
    while i < n:
        b = raw[i]
        if b == 10:
            flush(); out.append("\n"); i += 1; continue
        if 32 <= b < 127:
            flush(); out.append(chr(b)); i += 1; continue
        if b >= 0xC2:
            k = 2 if b < 0xE0 else 3 if b < 0xF0 else 4 if b < 0xF8 else 0
            if k and i + k <= n:
                try:
                    c = raw[i:i + k].decode("utf-8")
                    if len(c) == 1 and c.isprintable() and not (ord(c) < 32 and c != "\n"):
                        flush(); out.append(c); i += k; continue
                except Exception:
                    pass
        tok.append(b); i += 1
    flush()
    return "".join(out)


def enc(s: str) -> bytes:
    out = bytearray(); i = 0
    while i < len(s):
        c = s[i]
        if c == "⟦":
            j = s.index("⟧", i)
            out += bytes.fromhex(s[i + 1:j]); i = j + 1
        else:
            out += c.encode("utf-8"); i += 1
    return bytes(out)



# The bytes immediately following these control prefixes are binary parameters,
# despite appearing as ASCII in disp(). Keep them with the original command.
CONTROL = re.compile(r'⟦[0-9A-F]+⟧(?:NN|333⟦FF⟧|88⟦0C⟧333⟦FF⟧|::|\\\\⟦0C000000FF⟧|"⟦B2E8FF⟧|\)333|\))?|%[sd]|\n')
def signature(s):
    return CONTROL.findall(s), s.startswith('⟦'), s.endswith('⟧'), bool(s)

def validate_translation(en, tr):
    if signature(en) != signature(tr):
        raise ValueError("çeviri kontrol kodu/parametresi, yer tutucu veya satır sonu değişti")
    if re.sub(r'⟦(?:[0-9A-F]{2})+⟧', '', tr).count('⟦') or re.sub(r'⟦(?:[0-9A-F]{2})+⟧', '', tr).count('⟧'):
        raise ValueError("geçersiz kontrol belirteci")

# ---------------------------------------------------------------- Font
def font_isle(b: bytes) -> tuple[bytes, dict]:
    f = brfnt_tr.Font(b)
    bl = BK.bloklar(b)
    finf = next(o for t, o, s in bl if t == "FINF")
    cwdh = next(o for t, o, s in bl if t == "CWDH")
    cwdh_size = next(s for t, o, s in bl if t == "CWDH")
    cmaps = [(o, s) for t, o, s in bl if t == "CMAP"]
    if cmaps[0][0] != cwdh + cwdh_size:
        raise ValueError("CWDH sonu CMAP başlangıcı değil")
    if f.fmt != 0:
        raise ValueError(("TGLP fmt 0 bekleniyordu", f.fmt))
    # mevcut en büyük glif kimliği ve boş yuvalar
    kullanilan = set(f.cmap.values())
    free = [g for g in range(f.sheets * f.per) if g not in kullanilan]
    if len(free) < len(TR_HEDEF):
        raise ValueError(("yeterli boş glif yuvası yok", len(free)))
    gids = free[:len(TR_HEDEF)]
    mats = brfnt_tr.turkce_glifler(f)
    metrikler = [f.metrik(f.gid(brfnt_tr.KAYNAK[tr])) for tr in TR_HEDEF]
    for tr, gid in zip(TR_HEDEF, gids):
        f.matris_yaz(gid, mats[tr])

    # CWDH: mevcut metrikler + 6 yeni metrik
    eski_gid_sayisi = max(kullanilan) + 1
    if gids[0] != eski_gid_sayisi or gids != list(range(eski_gid_sayisi, eski_gid_sayisi + len(TR_HEDEF))):
        raise ValueError(("boş yuvalar ardışık değil", gids, eski_gid_sayisi))
    cw_hdr = bytearray(b[cwdh:cwdh + 16])
    eski_payload = b[cwdh + 16: cwdh + 16 + eski_gid_sayisi * 3]
    yeni_payload = eski_payload + b"".join(struct.pack(">bBB", *m) for m in metrikler)
    yeni_payload += b"\x00" * ((4 - len(yeni_payload) % 4) % 4)
    yeni_cw_size = 16 + len(yeni_payload)
    struct.pack_into(">I", cw_hdr, 4, yeni_cw_size)
    struct.pack_into(">I", cw_hdr, 8, gids[-1])
    delta = yeni_cw_size - cwdh_size
    if delta % 4:
        raise ValueError("CWDH hizası")

    # önek: başlık + FINF + TGLP(+yeni glif dokusu) ; CWDH öncesi tüm baytlar
    onek = bytearray(b[:cwdh])
    if f.ptr + len(f.tex) > cwdh:
        raise ValueError("doku CWDH'ı aşıyor")
    onek[f.ptr:f.ptr + len(f.tex)] = f.tex
    # CMAP zinciri
    cmap1 = cmaps[0][0]
    cmap_end = cmaps[-1][0] + cmaps[-1][1]
    eski_cmaps = bytearray(b[cmap1:cmap_end])
    yeni_cmap1 = cmap1 + delta
    yeni_blok_off = yeni_cmap1 + len(eski_cmaps)
    hedef = dict(zip(TR_HEDEF, gids))
    first, last = min(TR_KOD.values()), max(TR_KOD.values())
    blok = bytearray(b"CMAP")
    blok += struct.pack(">I", 20 + 2 * (last - first + 1))
    blok += struct.pack(">HHHHI", first, last, 1, 0, 0)
    for code in range(first, last + 1):
        gid = None
        for tr in TR_HEDEF:
            if TR_KOD[tr] == code:
                gid = hedef[tr]; break
        blok += struct.pack(">H", gid if gid is not None else 0xFFFF)
    for i, (o, s) in enumerate(cmaps):
        rel = o - cmap1 + 16
        if i + 1 < len(cmaps):
            eski_next = struct.unpack_from(">I", eski_cmaps, rel)[0]
            struct.pack_into(">I", eski_cmaps, rel, eski_next + delta)
        else:
            struct.pack_into(">I", eski_cmaps, rel, yeni_blok_off + 8)
    # FINF işaretçileri (TGLP değişmedi, CWDH başlangıcı değişmedi, CMAP +delta)
    p_cmap = struct.unpack_from(">I", onek, finf + 0x18)[0]
    struct.pack_into(">I", onek, finf + 0x18, p_cmap + delta)
    # TGLP işaretçisi aynı kalır; CWDH başlangıcı aynı kalır
    yeni = bytes(onek) + bytes(cw_hdr) + yeni_payload + bytes(eski_cmaps) + bytes(blok)
    yeni = bytearray(yeni)
    struct.pack_into(">I", yeni, 8, len(yeni))
    yeni = bytes(yeni)
    rapor = {"gids": dict(zip(TR_HEDEF, gids)), "boyut": (len(b), len(yeni)),
             "cwdh": (cwdh_size, yeni_cw_size), "cmap_blok": len(blok)}
    return yeni, rapor


# ---------------------------------------------------------------- Ana
def main(check=False):
    if not MSG_KAYNAK.is_dir() or not FONT.is_file():
        raise SystemExit(f"Kaynak bulunamadı: {KAYNAK}")
    with CSV.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    print(f"CSV: {len(rows)} kayıt")

    # dosyalara göre grupla
    by_file = {}
    for r in rows:
        fn, i = r["Dosya"], int(r["Sira"])
        if not re.fullmatch(r"[A-Za-z0-9_]+_en\.msbin", fn) or i in by_file.setdefault(fn, {}):
            raise ValueError(("geçersiz/tekrarlı CSV kaydı", fn, i))
        by_file[fn][i] = r
    if set(by_file) != {x.name for x in MSG_KAYNAK.glob("*_en.msbin")}:
        raise ValueError("CSV dosya kümesi kaynak ile uyuşmuyor")
    dosyalar = {}
    for fn, rs in by_file.items():
        if fn=="snd_title_en.msbin" and any(r["TR"]!=r["EN"] for r in rs.values()):raise ValueError("Song title metadata must remain source exact")
        src = MSG_KAYNAK / fn
        if not src.is_file():
            raise FileNotFoundError(src)
        strings = msbin_oku(src.read_bytes())
        if set(rs) != set(range(len(strings))):
            raise ValueError(("CSV satır kümesi msbin ile uyuşmuyor", fn, len(strings), len(rs)))
        yeni = []
        for i, raw in enumerate(strings):
            r = rs[i]
            if disp(raw) != r["EN"]:
                raise ValueError(("EN uyuşmazlığı", fn, i, disp(raw)[:60], r["EN"][:60]))
            try:
                validate_translation(r["EN"], r["TR"])
            except ValueError as exc:
                raise ValueError((fn, i, str(exc))) from exc
            yeni.append(enc(r["TR"]))
        nb = msbin_yaz(yeni)
        if nb != src.read_bytes():
            dosyalar[fn] = nb

    msg_hedef = RI_KLASOR / "files" / "menu" / "msg"
    font_hedef = RI_KLASOR / "files" / "system" / "font"
    import native_arc
    from font_native import outputs as extra_fonts
    font_outputs=extra_fonts(KAYNAK,font_isle)
    arc_outputs=native_arc.outputs(KAYNAK,dosyalar)
    from strap_grafik import apply_graphics, REL as STRAP_REL
    arc_outputs[STRAP_REL]=apply_graphics(arc_outputs[STRAP_REL])
    from home_menu import build_home
    arc_outputs.update(build_home(KAYNAK))
    import common_font
    arc_outputs.update(common_font.outputs(KAYNAK, font_outputs))
    import menu_gorsel
    menu_gorsel.uygula_ciktilar(arc_outputs, KAYNAK)
    if check:
        payloads={msg_hedef/fn:b for fn,b in dosyalar.items()}
        payloads.update({RI_KLASOR/"files"/rel:b for rel,b in arc_outputs.items()})
        payloads.update({font_hedef/name:b for name,b in font_outputs.items()})
        assert set(payloads)=={p for p in RI_KLASOR.rglob("*") if p.is_file()}
        for p,b in payloads.items():assert p.read_bytes()==b,p
        import io,tempfile
        from unittest.mock import patch
        class Temp(io.BytesIO):
            name=str(OYUN/'no-write-xml.tmp')
            def __exit__(self,*a):self.payload=self.getvalue()
        t=Temp()
        def compare(old,new):
            expected=Path(new).read_bytes();actual=t.payload
            if b'\r\n' in expected:actual=actual.replace(b'\n',b'\r\n')
            assert expected==actual
        with patch.object(tempfile,'NamedTemporaryFile',lambda *a,**kw:t),patch.object(os,'replace',compare):
            riivolution_xml.uret(ID6,YAMA,"Super Smash Bros. Brawl Türkçe Yama","Türkçe yerelleştirme (menu/msg/*_en.msbin) + 5 native RFNT Türkçe glifleri")
        print('URETIM HATA 0',len(payloads),'payloads and XML byte exact')
        return
    # All generation/validation completes before any output write. Never delete
    # the whole patch tree; unexpected existing files require explicit review.
    existing = {x.name for x in msg_hedef.glob("*.msbin")}
    if (existing - set(dosyalar)) - {"snd_title_en.msbin"}:
        raise ValueError(("önceki yama dosyaları inceleme gerektiriyor", sorted(existing - set(dosyalar))))
    obsolete=msg_hedef/"snd_title_en.msbin"
    if obsolete.is_file() and "snd_title_en.msbin" not in dosyalar:
        assert obsolete.resolve().is_relative_to(RI_KLASOR.resolve()) and obsolete.resolve().parent==msg_hedef.resolve()
        obsolete.unlink()
    msg_hedef.mkdir(parents=True, exist_ok=True)
    font_hedef.mkdir(parents=True, exist_ok=True)
    for fn, nb in dosyalar.items():
        dest = msg_hedef / fn
        if not dest.exists() or dest.read_bytes() != nb:
            dest.write_bytes(nb)
    for rel,nb in arc_outputs.items():
        dst=RI_KLASOR/"files"/rel; assert dst.resolve().is_relative_to(RI_KLASOR.resolve())
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists() or dst.read_bytes()!=nb:dst.write_bytes(nb)
    print(f"  msbin: {len(dosyalar)} dosya, native ARC: {len(arc_outputs)}")
    for name,payload in font_outputs.items():
        dest=font_hedef/name
        if not dest.exists() or dest.read_bytes()!=payload:dest.write_bytes(payload)

    riivolution_xml.uret(
        ID6, YAMA, "Super Smash Bros. Brawl Türkçe Yama",
        "Türkçe yerelleştirme (menu/msg/*_en.msbin) + 5 native RFNT Türkçe glifleri",
    )
    import nokta_onar  # İ noktası (araclar/)
    nokta_onar.oyun(ID6)
    fs = sorted(x for x in RI_KLASOR.rglob("*") if x.is_file())
    print(f"{len(fs)} dosya, {sum(x.stat().st_size for x in fs) / 1024 / 1024:.2f} MB -> {RI_KLASOR}")


if __name__ == "__main__":
    main("--check" in sys.argv)
