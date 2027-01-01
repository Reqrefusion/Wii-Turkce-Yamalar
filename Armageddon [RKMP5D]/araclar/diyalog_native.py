"""Bölüm arşivlerindeki metin tabloları (Konquest diyalogları, karakter yaratma menüsü,
bölümlere kopyalanmış arayüz tablosu) sabit ofsetli parça olarak Türkçeleştirilir.

Envanter: ceviri/diyalog_tablolar.csv; çeviri: ceviri/diyalog.csv + ceviri/metin.csv.

    python -X utf8 araclar/diyalog_native.py [--dogrula]
"""
import csv, re, struct, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from ssf_codec import ROOT, entries, u, put

REPO = ROOT.parent
WIT = REPO / 'araclar/wit/wit.exe'
OUT = ROOT / 'yama/riivolution'
PARTS = OUT / 'RKMP5D/parts'
ONEK = 'RKMP5D/parts/dlg_'


def oku(ad):
    with (ROOT / 'ceviri' / ad).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def ceviriler():
    m = {r['EN']: r['TR'] or r['EN'] for r in oku('metin.csv')}
    for r in oku('diyalog.csv'):
        m.setdefault(r['EN'], r['TR'])
    return m


def tablo(d, kod='cp1252'):
    """(satırlar, havuz başı, havuz boyu, kuyruk)"""
    assert d[:8] == bytes(8)
    uzun, havuz, n = u(d, 8), u(d, 12), u(d, 0x30)
    assert n == u(d, 0x34)
    bas = 0x38 + 4 * n + uzun
    ofs = struct.unpack_from('>%dI' % n, d, 0x38)
    satir = []
    for i, a in enumerate(ofs):
        b = ofs[i + 1] if i + 1 < n else havuz
        assert a < b <= havuz
        s = d[bas + a:bas + b]
        q = s.index(0)
        assert not any(s[q:])
        satir.append(s[:q].decode(kod))
    son = bas + havuz
    kuyruk = d[son:son + 12 + 4 * n]
    assert struct.unpack_from('>%dI' % n, kuyruk, 12) == tuple(range(1, n + 1))
    assert not any(d[son + len(kuyruk):])
    return satir, bas, havuz, kuyruk


def paketle(d, yeni):
    _, bas, _, kuyruk = tablo(d)
    cikti, havuz = bytearray(d[:bas]), bytearray()
    for i, s in enumerate(yeni):
        put(cikti, 0x38 + 4 * i, len(havuz))
        havuz += s.encode('cp1254') + b'\0'
        havuz += b'\0' * (-len(havuz) % 4)
    put(cikti, 12, len(havuz))
    cikti += havuz + kuyruk
    cikti += b'\0' * (-len(cikti) % 32)
    cikti += b'\0' * (len(d) - len(cikti))  # kısaysa özgün boyu koru
    assert tablo(bytes(cikti), 'cp1254')[0] == yeni
    return bytes(cikti)


def parcalar():
    """(disk yolu, ofset, parça adı, veri)"""
    m = ceviriler()
    imaj = next(Path('E:/wbfs').glob('*/RKMP5D.wbfs'))
    gruplar = {}
    for r in oku('diyalog_tablolar.csv'):
        gruplar.setdefault(r['dosya'], []).append(r)
    for dosya, satirlar in sorted(gruplar.items()):
        with tempfile.TemporaryDirectory() as g:
            subprocess.run([str(WIT), 'extract', str(imaj), '--psel', 'data', '--pmode', 'none',
                            '--files', '+/files/' + dosya, '--dest', g + '/x'], check=True, capture_output=True)
            d = next(Path(g).rglob(Path(dosya).name)).read_bytes()
        ee = entries(d)
        for r in satirlar:
            i, o, boy = int(r['uye']), int(r['ofset']), int(r['boy'])
            assert ee[i][1:3] == (o, boy), (dosya, i)
            eski = d[o:o + boy]
            en = tablo(eski)[0]
            assert len(en) == int(r['satir'])
            yeni = paketle(eski, [m[s] for s in en])
            if len(yeni) > boy:  # yuvadaki hizalama boşluğuna taşıyor: dizindeki boyu da güncelle
                sonraki = min([e[1] for e in ee if e[1] > o] + [len(d)])
                assert o + len(yeni) <= sonraki and not any(d[o + boy:o + len(yeni)])
                yield dosya, 28 + 16 * i + 8, f'dlg_{Path(dosya).stem}_{i}_boy.bin', struct.pack('>I', len(yeni))
            yield dosya, o, f'dlg_{Path(dosya).stem}_{i}.bin', yeni


def dugum(patch, dosya, ofset, ad, veri):
    ET.SubElement(patch, 'file', disc='/' + dosya, external='RKMP5D/parts/' + ad,
                  offset=f'0x{ofset:x}', length=f'0x{len(veri):x}', resize='false')


def build(patchroot, patch_node):
    yol = patchroot / 'RKMP5D/parts'
    yol.mkdir(parents=True, exist_ok=True)
    n = boy = 0
    for dosya, ofset, ad, veri in parcalar():
        (yol / ad).write_bytes(veri)
        dugum(patch_node, dosya, ofset, ad, veri)
        n += 1
        boy += len(veri)
    print('DIYALOG', n, 'parça', boy, 'bayt')


def main():
    xml = OUT / 'RKMP5D.xml'
    agac = ET.parse(xml)
    patch = agac.getroot().find('patch')
    eski = [e for e in patch if e.get('external', '').startswith(ONEK)]
    if '--dogrula' in sys.argv:
        beklenen = list(parcalar())
        assert len(eski) == len(beklenen)
        for e, (dosya, ofset, ad, veri) in zip(eski, beklenen):
            assert (e.get('disc'), int(e.get('offset'), 16), e.get('external')) == ('/' + dosya, ofset, 'RKMP5D/parts/' + ad)
            assert (PARTS / ad).read_bytes() == veri, ad
        print('DIYALOG HATA 0', len(beklenen), 'parça')
        return
    for e in eski:
        patch.remove(e)
    build(OUT, patch)
    ET.indent(agac)
    crlf = b'\r\n' in xml.read_bytes()
    agac.write(xml, encoding='utf-8', xml_declaration=True)
    if crlf:
        xml.write_bytes(xml.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    main()
