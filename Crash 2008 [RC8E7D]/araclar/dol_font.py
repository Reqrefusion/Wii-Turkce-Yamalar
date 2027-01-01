"""main.dol içine gömülü açılış fontuna Ğ ğ İ ı Ş ş ekler.

Açılış ekranları default.rcf'teki fontu değil, yürütülebilir dosyadaki kopyayı kullanır.
Dosya büyütülmez: hiçbir çeviri sütununda geçmeyen altı harfin yuvasına Türkçe glifler
yazılır ve yalnız değişen baytlar Riivolution <memory> yaması olarak üretilir.
"""
import csv, io, struct
from PIL import Image
from rcf_codec import G, SRC, walk
from font_native import glyphs, rect, NEW

DOL = SRC.parents[1] / 'sys/main.dol'


def _kullanilan():
    harfler = set()
    for ad in ('metin.csv', 'home.csv'):
        with (G / 'ceviri' / ad).open(encoding='utf-8-sig', newline='') as f:
            for satir in csv.reader(f):
                harfler.update(''.join(satir))
    return {ord(c) for c in harfler}


def _adres(dol, ofset, boy):
    for i in range(18):
        bas = struct.unpack_from('>I', dol, i * 4)[0]
        adres = struct.unpack_from('>I', dol, 0x48 + i * 4)[0]
        n = struct.unpack_from('>I', dol, 0x90 + i * 4)[0]
        if bas <= ofset and ofset + boy <= bas + n:
            return adres + ofset - bas
    raise ValueError(hex(ofset))


def yamalar(turkce_font):
    """turkce_font: Türkçe glifleri eklenmiş Titans_Large parçası. [(adres, bayt), ...] döndürür."""
    dol = DOL.read_bytes()
    bas = dol.find(struct.pack('<I', 0x22000))
    boy = struct.unpack_from('<I', dol, bas + 8)[0]
    assert dol.count(struct.pack('<I', 0x22000)) == 1
    font = bytearray(dol[bas:bas + boy])
    _, atlas, (gp, _, kayitlar) = glyphs(bytes(font))
    dokular = [q + 16 for cid, q, s, t in walk(font, struct.unpack_from('<I', font, 4)[0], boy) if cid == 0x19002]
    assert len(dokular) == len(atlas)
    _, yeni_atlas, (_, _, yeni) = glyphs(turkce_font)
    yeni = {g[-1]: g for g in yeni}
    var = {g[-1]: g for g in kayitlar}
    dolu = _kullanilan()
    bos = [g for g in kayitlar if 0xA0 < g[-1] < 0x250 and g[-1] not in dolu and g[0] < 4]
    secilen = {}
    # En büyük gliften başlayarak sığdığı en küçük boş yuvayı ver.
    # Gömülü font daha küçük: büyük fontun glifleri ve ölçüleri aynı oranda küçültülür.
    boyut = lambda g, a: rect(g, a[g[0]][-1])[3] - rect(g, a[g[0]][-1])[1]
    oran = boyut(var[ord('H')], atlas) / boyut(yeni[ord('H')], yeni_atlas)
    maskeler = {}
    for c in NEW:
        y = yeni[ord(c)]
        m = yeni_atlas[y[0]][-1].convert('RGBA').getchannel('A').crop(rect(y, yeni_atlas[y[0]][-1]))
        maskeler[c] = m.resize((round(m.width * oran), round(m.height * oran)), Image.LANCZOS)
    for c in sorted(NEW, key=lambda c: -maskeler[c].width):
        en, yuk = maskeler[c].size
        uygun = []
        for g in bos:
            x0, y0, x1, y1 = rect(g, atlas[g[0]][-1])
            if x1 - x0 >= en and y1 - y0 >= yuk:
                uygun.append((x1 - x0, g[-1], g))
        assert uygun, ('boş yuva yok', c)
        g = min(uygun)[2]
        bos.remove(g)
        secilen[g[-1]] = c
    for kod, c in secilen.items():
        g, y = var[kod], yeni[ord(c)]
        sayfa = g[0]
        w, h = atlas[sayfa][-1].size
        x0, y0, x1, y1 = rect(g, atlas[sayfa][-1])
        maske = maskeler[c]
        tga = dokular[sayfa]
        assert font[tga:tga + 3] == b'\x00\x01\x01' and font[tga + 16:tga + 18] == b'\x08\x20'
        alfa = list(font[tga + 18 + 3:tga + 18 + 1024:4])
        indeks = [min(range(256), key=lambda j: abs(alfa[j] - v)) for v in range(256)]
        pikseller = maske.load()
        for satir in range(y1 - y0):
            for sutun in range(x1 - x0):
                v = pikseller[sutun, satir] if sutun < maske.width and satir < maske.height else 0
                font[tga + 1042 + (y0 + satir) * w + x0 + sutun] = indeks[v]
        var[kod] = (sayfa, x0 / w, (h - y0 - maske.height) / h, (x0 + maske.width) / w, (h - y0) / h,
                    *(float(round(v * oran)) for v in y[5:-1]), ord(c))
    sirali = sorted(var.values(), key=lambda g: g[-1])
    assert len({g[-1] for g in sirali}) == len(kayitlar)
    tablo = b''.join(struct.pack('<I8fI', *g) for g in sirali)
    font[gp + 16:gp + 16 + len(tablo)] = tablo
    parcalar, i = [], 0
    while i < boy:
        if font[i] == dol[bas + i]:
            i += 1
            continue
        son = i + 1
        j = son
        while j < boy and j - son < 64:
            if font[j] != dol[bas + j]:
                son = j + 1
            j += 1
        parcalar.append((_adres(dol, bas + i, son - i), bytes(font[i:son])))
        i = son
    return parcalar


def xml_ekle(pg, ET, klasor, turkce_font):
    """Yama dosyalarını yazar ve <memory> öğelerini ekler."""
    parcalar = yamalar(turkce_font)
    veri = b''.join(v for _, v in parcalar)
    o = 0
    for i, (adres, v) in enumerate(parcalar):
        ad = f'dolfont_{i:03d}.bin'
        (klasor / ad).write_bytes(v)
        ET.SubElement(pg, 'memory', offset=f'0x{adres:08X}', valuefile=f'RC8E7D/files/{ad}')
        o += len(v)
    assert o == len(veri)
    return len(parcalar), len(veri)
