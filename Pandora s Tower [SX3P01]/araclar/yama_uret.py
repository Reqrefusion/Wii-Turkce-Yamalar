#!/usr/bin/env python3
"""Pandora's Tower [SX3P01] Türkçe yama üreticisi.

Akış:
1. Gerekirse WBFS imajından gereken dosyaları (ENG mesajlar + ana font) çıkarır.
2. `ceviri/msbt/SX3P01.csv` tablosundaki TR metnini 6 dil klasörüne de yazar.
3. `main/font.aft` içindeki ALFT tablosu + gömülü ALIG dokusunu kullanarak altı Türkçe
   harfi (ğ, Ğ, ı, İ, ş, Ş) nadir kullanılan Shift-JIS sembollerinin glif yuvalarına çizer
   (〆→ğ, 〇→Ğ, 々→ı, 〒→İ, →→ş, ←→Ş). MSBT metninde bu harfler ilgili sembollere dönüştürülür.
4. `yama/riivolution/SX3P01.xml` dosyasını üretir.

Kullanım:
    python "araclar/yama_uret.py"
"""

from __future__ import annotations

import csv
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(REPO / "araclar" / "msbt"))
sys.path.insert(0, str(REPO / "araclar"))
import msbt_arac  # noqa: E402
import riivolution_xml  # noqa: E402
from glif_varliklari import apply as glif_girdisi  # noqa: E402

ID6 = "SX3P01"
WBFS = Path(r"E:\wbfs\Pandora s Tower [SX3P01]\SX3P01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path.home() / "AppData/Local/Temp/opencode/wii" / ID6
KAYNAK = GECICI / "kaynak"
URETIM = OYUN / "calisma" / "uretim"
CEVIRI = OYUN / "ceviri" / "msbt"
YAMA = OYUN / "yama"
DILLER = ["ENG", "FRE", "GER", "ITA", "JPN", "SPA"]

# Türkçe harf -> ana fontun ALFT/ALIG atlasındaki yedek glif (Shift-JIS sembolü)
ALIAS = {"ğ": "〆", "Ğ": "〇", "ı": "々", "İ": "〒", "ş": "→", "Ş": "←"}
# ALFT tablosundaki glif indeksleri (yukarıdaki sırayla)
GID = {"ğ": 181, "Ğ": 182, "ı": 180, "İ": 258, "ş": 259, "Ş": 260}
# Yeni ilerleme genişlikleri (font.aft 0x160 + gid baytı)
GENISLIK = {"ğ": 22, "Ğ": 24, "ı": 11, "İ": 11, "ş": 18, "Ş": 22}
ALIG_OFF = 720          # main/font.aft içindeki ALIG başlangıcı
HUCRESI_X = 30          # 8 sütun, hücre adımı 30 px
HUCRESI_Y = 39          # satır adımı 39 px
HUCRE_W, HUCRE_H = 30, 39
FONT_TTF = r"C:\Windows\Fonts\georgia.ttf"
FONT_SIZE = 34
BASELINE = 31


def kaynak_cikar(yenile: bool = False) -> None:
    gerek = KAYNAK / "DATA" / "files" / "event" / "message" / "ENG" / "base_mfre_101.msbt"
    font = KAYNAK / "DATA" / "files" / "main" / "font.aft"
    pac = KAYNAK / 'DATA/files/pac'
    if gerek.is_file() and font.is_file() and all((pac / n).is_file() for n in ('pac_base.aar','pac_base_lang.aar')) and not yenile:
        return
    KAYNAK.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(WIT), "extract", str(WBFS),
         "--files", "+/files/event/message/ENG/*",
         "--files", "+/files/window/ENG/*",
         "--files", "+/files/main/font.aft",
         "--files", "+/files/pac/pac_base*.aar",
         "--dest", str(KAYNAK), "--overwrite"],
        check=True, capture_output=True,
    )


def alig_coz(b: bytes):
    o = ALIG_OFF
    if b[o:o + 4] != b"ALIG":
        raise RuntimeError("font.aft içinde ALIG bulunamadı")
    w, h = struct.unpack_from("<II", b, o + 16)
    if (w, h) != (256, 18213):
        raise RuntimeError(f"Beklenmeyen ALIG boyutu: {w}x{h}")
    ham = np.frombuffer(b[o + 0x60:o + 0x60 + w * h // 2], dtype=np.uint8).reshape(h, w // 2)
    img = np.empty((h, w), dtype=np.uint8)
    img[:, 0::2] = (ham >> 4) & 15
    img[:, 1::2] = ham & 15
    return img


def alig_yaz(orijinal: bytes, img: np.ndarray) -> bytes:
    o = ALIG_OFF
    w, h = img.shape[1], img.shape[0]
    ham = ((img[:, 0::2].astype(np.uint16) << 4) | img[:, 1::2].astype(np.uint16)).astype(np.uint8)
    b = bytearray(orijinal)
    b[o + 0x60:o + 0x60 + ham.size] = ham.tobytes()
    return bytes(b)


def glif_ciz(img: np.ndarray, gid: int, tr: str, genislik: int) -> None:
    font = ImageFont.truetype(FONT_TTF, FONT_SIZE)
    canvas = Image.new("L", (HUCRE_W, HUCRE_H), 0)
    d = ImageDraw.Draw(canvas)
    # metni hücreye sığdır: gerekirse yatay ölçekle
    b = font.getbbox(tr, anchor="ls")
    x0, y0, x1, y1 = b
    w_ink = x1 - x0
    max_w = HUCRE_W - 2
    if w_ink > max_w:
        tmp = Image.new("L", (w_ink + 8, HUCRE_H + 8), 0)
        ImageDraw.Draw(tmp).text((4 - x0, 4), tr, font=font, fill=255, anchor="ls")
        tmp = tmp.crop((4, 4, 4 + w_ink, 4 + HUCRE_H))
        tmp = tmp.resize((max_w, HUCRE_H), Image.Resampling.LANCZOS)
        canvas.paste(tmp, (1, 0))
    else:
        d.text((1 - x0, BASELINE), tr, font=font, fill=255, anchor="ls")
    # 0..255 -> 0..15 alfa
    a = np.array(canvas, dtype=np.uint16)
    a = ((a * 15 + 127) // 255).astype(np.uint8)
    r, c = divmod(gid, 8)
    x, y = 1 + c * HUCRESI_X, r * HUCRESI_Y
    img[y:y + HUCRE_H, x:x + HUCRE_W] = a


def font_yamala() -> int:
    kaynak = KAYNAK / "DATA" / "files" / "main" / "font.aft"
    # Consume the durable native 4-bit editable glyph masks, not system TTF rendering.
    yeni, degisen = glif_girdisi(kaynak.read_bytes())
    for tr, gid in GID.items():
        print(f"FONT gid={gid} {tr} <- {ALIAS[tr]} (genişlik {GENISLIK[tr]})")
    print(f"FONT editable input: {degisen} changed cells")
    hedef = YAMA / "riivolution" / ID6 / "files" / "main" / "font.aft"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_bytes(yeni)
    return len(GID)


def main() -> int:
    kaynak_cikar()
    URETIM.mkdir(parents=True, exist_ok=True)
    hedef_kok = YAMA / "riivolution" / ID6

    with (CEVIRI / "SX3P01.csv").open(encoding="utf-8-sig", newline="") as f:
        satirlar = list(csv.DictReader(f))
    gruplar: dict[str, list[dict]] = {}
    for s in satirlar:
        gruplar.setdefault(s["dosya"], []).append(s)

    # Validate every original record before touching any existing patch.
    for rel, rows in gruplar.items():
        rp = Path(rel)
        if rp.is_absolute() or ".." in rp.parts or "/ENG/" not in rel:
            raise RuntimeError(f"Beklenmeyen kaynak yolu: {rel}")
        source = KAYNAK / "DATA" / "files" / rp
        if not source.is_file():
            raise FileNotFoundError(source)
        original, _ = msbt_arac.dosya_oku(source)
        native = [(key, msbt_arac.ham_metin(raw, original.endian, original.kodlama)) for key,raw in zip(original.etiketler, original.metinler_ham)]
        if native != [(r["anahtar"], r["EN"]) for r in rows]:
            raise RuntimeError(f"Kaynak kayıt/anahtar/sıra uyuşmazlığı: {rel}")

    def cevir(metin: str) -> str:
        return "".join(ALIAS.get(c, c) for c in metin)

    kaynak_dosya = hedef_dosya = mesaj_sayisi = 0
    for rel, rows in sorted(gruplar.items()):
        if not any((r.get("TR") or "").strip() for r in rows):
            continue
        if "/ENG/" not in rel:
            raise RuntimeError(f"Beklenmeyen ENG dışı kaynak yolu: {rel}")
        sablon = KAYNAK / "DATA" / "files" / rel
        if not sablon.is_file():
            raise FileNotFoundError(sablon)
        m, _ = msbt_arac.dosya_oku(sablon)
        tr_map = {r["anahtar"]: r.get("TR") or "" for r in rows}
        yeni = []
        for etiket, ham in zip(m.etiketler, m.metinler_ham):
            orijinal = msbt_arac.ham_metin(ham, m.endian, m.kodlama)
            tr = tr_map.get(etiket, "")
            yeni.append(cevir(tr) if tr.strip() else orijinal)
        veri = msbt_arac.kur(m, yeni)
        ham_cikti = URETIM / Path(rel)
        ham_cikti.parent.mkdir(parents=True, exist_ok=True)
        ham_cikti.write_bytes(veri)
        # doğrula
        m2, _ = msbt_arac.dosya_oku(ham_cikti)
        if m2.etiketler != m.etiketler:
            raise RuntimeError(f"{rel}: etiket listesi değişti")
        for i, (e, ham2) in enumerate(zip(m2.etiketler, m2.metinler_ham)):
            bulunan = msbt_arac.ham_metin(ham2, m2.endian, m2.kodlama)
            if bulunan != yeni[i]:
                raise RuntimeError(f"{rel}/{e}: beklenen {yeni[i]!r}, bulunan {bulunan!r}")
        for dil in DILLER:
            d_rel = rel.replace("/ENG/", f"/{dil}/")
            hedef = hedef_kok / "files" / d_rel
            hedef.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ham_cikti, hedef)
            hedef_dosya += 1
        kaynak_dosya += 1
        mesaj_sayisi += len(yeni)

    font_sayisi = font_yamala()
    import sxbuild
    sxbuild.build(sys.modules[__name__], KAYNAK / 'DATA/files/pac', hedef_kok / 'files/pac', CEVIRI / 'PAC.csv')
    xml = riivolution_xml.uret(ID6, YAMA, "Pandora's Tower Türkçe Yama",
                              "araclar/yama_uret.py tarafından üretildi; ALFT/ALIG font yaması dahil")
    print(f"{kaynak_dosya} kaynak dosya x {len(DILLER)} dil = {hedef_dosya} MSBT, {mesaj_sayisi} mesaj; "
          f"{font_sayisi} glif yamalandı. XML: {xml}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
