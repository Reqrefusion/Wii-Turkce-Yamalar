"""Skyward Sword PAL — EU/Layout U8 mesajları ve dosya başlığı fontu."""
import csv
import re
import struct
from pathlib import Path
import msbt_arac as M
import brfnt_tr as B
from baslik_fontu import birlestir

def entries(b):
    if b[:4] != b'U\xaa8-':
        raise ValueError("Beklenmeyen U8 arşivi")
    root = struct.unpack_from('>I', b, 4)[0]
    n = struct.unpack_from('>I', b, root + 8)[0]
    stack = [('', n)]
    for i in range(1, n):
        while i >= stack[-1][1]:
            stack.pop()
        p = root + i * 12
        begin = root + n * 12 + int.from_bytes(b[p+1:p+4], 'big')
        name = stack[-1][0] + '/' + b[begin:b.index(0, begin)].decode('latin1')
        x, size = struct.unpack_from('>II', b, p+4)
        if b[p] == 1:
            stack.append((name, size))
        else:
            if x+size > len(b):
                raise ValueError(name)
            yield name, p, x, size

def special_font(source):
    raw, _ = B.font_isle(source, set(B.TAM_KAYNAK))
    result = birlestir(raw)
    verify_special(source, result)
    return result

def verify_special(source, result):
    a, b = B.Font(source), B.Font(result)
    for code, gid in a.cmap.items():
        assert b.cmap[code] == gid and a.metrik(gid) == b.metrik(gid)
        assert B.glyph_planes(a, gid) == B.glyph_planes(b, gid)
    for c, base in B.TAM_KAYNAK.items():
        i = b.gid(c)
        assert any(map(any, b.matris(i))) and B.glyph_planes(b, i) != B.glyph_planes(a, a.gid(base))
    for c in "AdınızMacera Kayıtları":
        assert ord(c) in b.cmap
    assert len(b.cmap) == len(a.cmap) + 12

def build(source, table, check_dir=None):
    with table.open(encoding='utf-8-sig', newline='') as fp:
        rows = list(csv.DictReader(fp))
    pending = {(r['arc'],r['dosya'],r['anahtar']):r for r in rows}
    if len(rows) != 93 or len(pending) != len(rows):
        raise ValueError("Arayüz tablosu eksik veya anahtarlar yineleniyor")
    outputs = {}
    fields = re.compile(r'⟦MSBT:[0-9A-F]+⟧|\\[nr]')
    files = sorted(source.glob('*.arc'))
    if len(files) != 46:
        raise ValueError(f"EU/Layout içinde 46 arşiv bekleniyor: {source}")
    for f in files:
        b = f.read_bytes()
        changed = {}
        nodes = list(entries(b))
        for name, _, x, size in nodes:
            if not name.endswith('.msbt') or 'en_GB' not in name:
                continue
            m = M.ayristir(b[x:x+size])
            tr = []
            for k, raw in zip(m.etiketler, m.metinler_ham, strict=True):
                r = pending.pop((f.name, name, k))
                en = M.ham_metin(raw, m.endian, m.kodlama)
                if r['EN'] != en or (en and not r['TR']) or fields.findall(en) != fields.findall(r['TR']):
                    raise ValueError((name,k))
                tr.append(r['TR'])
            payload = M.kur(m,tr)
            m2 = M.ayristir(payload)
            assert m2.etiketler == m.etiketler
            assert [M.ham_metin(v,m2.endian,m2.kodlama) for v in m2.metinler_ham] == tr
            changed[name] = payload
        if not changed:
            continue
        # Shift only when a slot overflows. Preserve 32-byte alignment and file order.
        out = bytearray(b)
        shift = 0
        ordered = sorted(nodes, key=lambda item:item[2])
        for j, (name,p,x,size) in enumerate(ordered):
            next_x = ordered[j+1][2] if j+1 < len(ordered) else len(b)
            if next_x < x + size:
                raise ValueError((f.name, name, "çakışan dosya"))
            start = x + shift
            blob = changed.get(name)
            if blob is not None:
                extra = max(0, (len(blob) - (next_x-x) + 31) // 32 * 32)
                if extra:
                    out[start+size:start+size] = bytes(extra)
                    shift += extra
                out[start:start+len(blob)] = blob
                size = len(blob)
            struct.pack_into('>II',out,p+4,start,size)
        if check_dir is not None:
            on_disk = (check_dir / f.name).read_bytes()
            assert on_disk == out, f.name
            out = on_disk
        for before, after in zip(nodes, entries(out), strict=True):
            name,p,x,size = before
            path,ptr,start,z = after
            assert (name,p)==(path,ptr)
            assert out[start:start+z] == changed.get(name,b[x:x+size])
        outputs[f.name] = bytes(out)
    if pending or len(outputs) != 13:
        raise ValueError(f"Eksik arayüz: {len(pending)} kayıt")
    return outputs

def keyboard(source):
    out = bytearray(source)
    name = '/arc/blyt/fs_VK_ascii_keytop_a.brlyt'
    nodes = sorted(entries(source),key=lambda r:r[2])
    j = next(i for i,r in enumerate(nodes) if r[0] == name)
    _, h, offset, size = nodes[j]
    layout = bytearray(source[offset:offset+size])
    labels = {'T_key_SHIFT':('Shift','Üst'), 'T_key_CAPS':('Caps','Büy.'),
              'T_key_SPACE':('Space','Boşluk'), 'T_USEU_Chng_sign':('others','Diğer')}
    pos = 16
    assert layout[:4] == b'RLYT'
    for _ in range(struct.unpack_from('>H',layout,14)[0]):
        tag, length = struct.unpack_from('>4sI', layout, pos)
        assert 8 <= length <= len(layout)-pos
        if tag == b'txt1':
            key = layout[pos+12:pos+28].split(b'\0')[0].decode('ascii')
            if key in labels:
                en,tr = labels.pop(key)
                at = struct.unpack_from('>I',layout,pos+88)[0]
                text = layout[pos+at:pos+length].decode('utf-16be').split('\0')[0]
                if text != en:
                    raise ValueError((name,key,text))
                data = (tr+'\0').encode('utf-16be')
                total = max(length, (at+len(data)+3)&~3)
                layout[pos+at:pos+length] = data+bytes(total-at-len(data))
                length = total
                struct.pack_into('>I',layout,pos+4,length)
                struct.pack_into('>HH',layout,pos+76,len(data),len(data))
        pos += length
    assert not labels and pos == len(layout) and offset+pos <= nodes[j+1][2]
    assert not any(source[offset+size:offset+pos])
    struct.pack_into('>I',layout,8,pos)
    struct.pack_into('>I',out,h+8,pos)
    out[offset:offset+pos] = layout
    assert len(out) == len(source)
    return bytes(out)

def generate(game, source, check_dir=None):
    ui = source.parents[3]/'arayuz/files'
    table = game/'ceviri/msbt/SOUP01_layout.csv'
    files = {'EU/Layout/'+k:v for k,v in build(ui/'EU/Layout',table,check_dir/'EU/Layout' if check_dir else None).items()}
    files['SKB/sofkeybd.arc'] = keyboard((ui/'SKB/sofkeybd.arc').read_bytes())
    files['EU/Font/en_GB/special_00.brfnt'] = special_font((source/'Font/en_GB/special_00.brfnt').read_bytes())
    if check_dir:
        for path, content in files.items():
            assert (check_dir/path).read_bytes()==content,path
    return files
