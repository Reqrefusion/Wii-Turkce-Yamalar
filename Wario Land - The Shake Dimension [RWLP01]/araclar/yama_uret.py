#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wario Land: The Shake Dimension [RWLP01] Türkçe yama üreticisi.

Kaynak (gerekirse wit ile WBFS'den çıkarılır):
  files/env/Message/English_EUR/__PACK__.gfa      6 BMG
  files/env/Common/Common/__PACK__.gfa            common.arc + menu_bar.arc içinde GameFont.brfnt
  files/env/Common/Ending/__PACK__.gfa            Ending.arc içinde StaffRollFont.brfnt
  files/env/Common/Movie/__PACK__.gfa             movie.arc içinde movieFont.brfnt
GFAC/GFCP(BPE) açılır; BMG'ler çeviri CSV'sinden yeniden yazılır; U8 içindeki
BRFNT fontlara Türkçe glifler eklenir (I8/IA8 destekli brfnt_tr).
Çıktı: yama/riivolution/RWLP01/files/... + yama/riivolution/RWLP01.xml
"""
from __future__ import annotations

import csv
import re
import struct
import subprocess
import sys
from pathlib import Path

OYUN = Path(__file__).resolve().parent.parent
REPO = OYUN.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(REPO / "araclar"))
import bmg_gfac as B  # noqa: E402
import brfnt_tr  # noqa: E402
import font_arama_dogrula  # noqa: E402
import riivolution_xml  # noqa: E402
from glif_varliklari import Inputs  # noqa: E402
import kayis  # noqa: E402

ID6 = "RWLP01"
WBFS = Path(r"E:\wbfs\Wario Land - The Shake Dimension [RWLP01]\RWLP01.wbfs")
WIT = REPO / "araclar" / "wit" / "wit.exe"
GECICI = Path(r"C:\Users\furka\AppData\Local\Temp\opencode\wii") / ID6
K = GECICI / "kaynak" / "DATA" / "files"
CEVIRI = OYUN / "ceviri" / "msbt" / "RWLP01.csv"
YAMA = OYUN / "yama"
FONT_PACKETLERI = ["env/Common/Common/__PACK__.gfa", "env/Common/Ending/__PACK__.gfa", "env/Common/Movie/__PACK__.gfa"]
_ESC = re.compile(r"\[\[(\d+)\]\]")


def kaynak_cikar():
    if all((K / p).is_file() for p in ["env/Message/English_EUR/__PACK__.gfa", "env/Common/Movie/__PACK__.gfa", *kayis.PAKETLER]):
        return
    K.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(WIT), "extract", str(WBFS), "--dest", str(GECICI / "kaynak"), "--overwrite",
                    "--files", "+/files/env/Message/English_EUR/*",
                    "--files", "+/files/env/Common/Common/*",
                    "--files", "+/files/env/Common/Ending/*",
                    "--files", "+/files/env/Common/Movie/*",
                    *(x for p in kayis.PAKETLER for x in ("--files", "+/files/" + p))], check=False, capture_output=True)


def main() -> int:
    kaynak_cikar()
    with CEVIRI.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    tr_map = {r["anahtar"]: r for r in rows}
    assert len(tr_map)==len(rows)
    seen=set()
    token=re.compile(r"\[\[\d+\]\]|<[^<>]+>")
    kul = set()
    for r in rows:
        if r["TR"].strip():
            kul.update(r["TR"])
    kul.update(chr(c) for c in range(0x20, 0x7F))

    hedef_kok = YAMA / "riivolution" / ID6
    yazilan = hedef_kok / "files"

    # ---- 1) Mesaj paketi ------------------------------------------------------
    msg_path = K / "env/Message/English_EUR/__PACK__.gfa"
    g = B.gfa_oku(msg_path)
    yeni_msg = {}
    toplam = cevrilen = 0
    for e in g["entries"]:
        kind = e["name"].replace("message_english_EUR_", "").replace(".bmg", "")
        v = B.bmg_oku(e["data"])
        tr_tokens = []
        for i, en in enumerate(v["mesajlar"]):
            key=f"{kind}_{i}"; r=tr_map[key]; assert r["EN"]==en; seen.add(key)
            tr = r["TR"]
            tok = tr if tr.strip() else en
            assert token.findall(tok)==token.findall(en) and tok.count("\n")==en.count("\n"),key
            if tok != en:
                cevrilen += 1
                if _ESC.findall(en) != _ESC.findall(tok):
                    raise RuntimeError(f"{kind}_{i}: escape yer tutucuları uyuşmuyor")
            tr_tokens.append(tok)
            toplam += 1
        yeni = B.bmg_yaz(v, tr_tokens)
        v2 = B.bmg_oku(yeni)
        if v2["mesajlar"] != tr_tokens or v2["escapes"] != v["escapes"]:
            raise RuntimeError(f"{e['name']}: BMG doğrulama hatası")
        yeni_msg[e["name"]] = yeni
        print(f"BMG {e['name']}: {v['count']} mesaj")
    assert seen==set(tr_map)
    msg_gfa = B.gfa_yaz(g, yeni_msg)
    out = yazilan / "env/Message/English_EUR/__PACK__.gfa"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(msg_gfa)

    # ---- 2) Font paketleri ----------------------------------------------------
    glyph_inputs = Inputs()
    font_sayisi = 0
    for rel in FONT_PACKETLERI:
        gp = B.gfa_oku(K / rel)
        yeni_girdiler = {}
        for e in gp["entries"]:
            veri = e["data"]
            if veri[:4] != b"U\xaa8-":
                continue
            replacements={}
            for ad, (node, off, length) in B.u8_members(veri).items():
                if not ad.lower().endswith(".brfnt"):
                    continue
                icerik=veri[off:off+length]
                f0=brfnt_tr.Font(icerik)
                # Protect every original Unicode mapping; use free cells or
                # extend the atlas instead of repurposing a mapped glyph.
                yeni, rapor=glyph_inputs.apply(rel,e["name"],ad,icerik,kul|{chr(c) for c in f0.cmap})
                # oyun koda uyan ilk CMAP bloğuna bakar; ek blok gölgede kalmasın
                if font_arama_dogrula.golgede(yeni):
                    yeni=font_arama_dogrula.onar(yeni)
                yeni=font_arama_dogrula.cizgi_onar(yeni)
                f2=brfnt_tr.Font(yeni)
                assert all(f2.cmap.get(c)==gid for c,gid in f0.cmap.items())
                assert all(ord(c) in f2.cmap for c in "\u011f\u011e\u0131\u0130\u015f\u015e\u00e7\u00c7\u00f6\u00d6\u00fc\u00dc")
                if yeni!=icerik:
                    replacements[ad]=yeni; font_sayisi+=1
                    print(f"FONT {rel} / {ad}: fmt {f0.fmt}, {len(icerik)} -> {len(yeni)} bytes")
            if replacements:
                yeni_girdiler[e["name"]]=B.u8_replace(veri,replacements)
        if yeni_girdiler:
            yeni_pack = B.gfa_yaz(gp, yeni_girdiler)
            out = yazilan / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(yeni_pack)

    glyph_inputs.finish()
    for rel in kayis.PAKETLER:
        out = yazilan / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(kayis.uygula((K / rel).read_bytes()))
    xml = riivolution_xml.uret(ID6, YAMA, "Wario Land: The Shake Dimension Türkçe Yama",
                               "BMG mesaj çevirisi + I8/IA8 BRFNT fontlara Türkçe glifler")
    dosyalar = [q for q in hedef_kok.rglob("*") if q.is_file()]
    boyut = sum(q.stat().st_size for q in dosyalar) / 1048576
    print(f"Mesaj: {toplam} kayıt, çevrilen {cevrilen}; font: {font_sayisi}; toplam {len(dosyalar)} dosya, {boyut:.2f} MB")
    print("XML:", xml)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
