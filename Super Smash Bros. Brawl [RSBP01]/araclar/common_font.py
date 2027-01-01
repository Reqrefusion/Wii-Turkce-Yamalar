#!/usr/bin/env python3
"""system/common2.pac ve common3.pac içindeki ikinci font kopyalarını Türkçe harfli fontlarla değiştirir.

Oyun bazı ekranlarda `system/font` yerine bu kopyaları kullanır. Paketlerin tamamı LZ10
sıkıştırılmıştır; common3 içindeki font üyeleri ayrıca LZ10'dur.
"""
import native_arc

PAKETLER = {
    "system/common2.pac": ("font_hira.brfnt", "font_melee.brfnt"),
    "system/common3.pac": ("font_latin1.arc", "font_latin12.arc"),
}


def duz(b):
    return native_arc.dec(b) if b[:1] == b"\x10" else b


def outputs(base, fontlar):
    sonuc = {}
    for rel, adlar in PAKETLER.items():
        ham = native_arc.dec((base / rel).read_bytes())
        ozgun = {duz((base / "system/font" / ad).read_bytes()): duz(fontlar[ad]) for ad in adlar}
        degisen = {}
        for yol, v in native_arc.leaves(ham):
            d = duz(v)
            if d in ozgun:
                degisen[yol] = native_arc.enc10(ozgun[d]) if d is not v else ozgun[d]
        assert len(degisen) == len(adlar), f"{rel} içinde beklenen font kopyaları yok"
        yeni = native_arc.repack(ham, degisen)
        native_arc.prove(ham, yeni, degisen)
        sonuc[rel] = native_arc.enc10(yeni)
        assert native_arc.dec(sonuc[rel]) == yeni
    return sonuc
