import sys, os, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx_font_lib import *
import numpy as np
import native_font_inputs as NI

# byte slots used in localize strings -> Turkish chars
TR_MAP = {0xC0: 'ğ', 0xC1: 'Ğ', 0xC2: 'ı', 0xC4: 'İ', 0xC8: 'ş', 0xC9: 'Ş'}
UNI = {'ğ': 0x011F, 'Ğ': 0x011E, 'ı': 0x0131, 'İ': 0x0130, 'ş': 0x015F, 'Ş': 0x015E}
BASE = {'ğ': 'g', 'Ğ': 'G', 'ı': 'i', 'İ': 'I', 'ş': 's', 'Ş': 'S'}

def load_font(path, dds_dir, selected_tids=None):
    hdr, raw = gfx_read(path)
    tags, endpos = parse_tags(raw)
    font = None; ftis = {}
    for pos, code, hl, body, tl in tags:
        if code == 75: font = parse_font_body(body)
        elif code == 1002:
            t = parse_fti(body); ftis[t.tid] = t
    pages = {}
    for tid, t in ftis.items():
        if selected_tids is not None and tid not in selected_tids: continue
        p = os.path.join(dds_dir, t.name.decode())
        h, w, hh, pix, tail = dds_read(p)
        pages[tid] = dict(hdr=h, w=w, h=hh, pix=np.frombuffer(bytes(pix), dtype=np.uint8).reshape(hh, w, 4).copy(), tail=tail, name=t.name.decode())
    return hdr, raw, tags, endpos, font, ftis, pages

def glyph_map(ftis):
    gmap = {}
    for tid, t in ftis.items():
        for fid, gl in t.maps:
            for gi, ts in gl: gmap[gi] = (tid, ts)
    return gmap

def cell_info(font, ftis, pages, gi):
    tid, ts = glyph_map(ftis)[gi]
    t = ftis[tid]; tg = t.tgs[ts]
    W, H = pages[tid]['w'], pages[tid]['h']
    x0, y0, x1, y1 = [int(round(v * 128)) for v in tg[:4]]
    ox, oy = int(round(tg[4] * 128)), int(round(tg[5] * 128))
    alpha = pages[tid]['pix'][y0:y1, x0:x1, 3].copy()
    return dict(tid=tid, ts=ts, rect=(x0, y0, x1, y1), origin=(ox, oy), ox_rel=ox - x0, oy_rel=oy - y0, alpha=alpha)

def bands(alpha):
    rows = (alpha > 20).any(axis=1)
    out = []; s = None
    for y, v in enumerate(rows):
        if v and s is None: s = y
        if not v and s is not None: out.append((s, y)); s = None
    if s is not None: out.append((s, len(rows)))
    return out

def ink_bbox(alpha, thresh=20):
    ys, xs = np.where(alpha > thresh)
    if len(xs) == 0: return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())

def draw_breve(canvas, cx, ytop, w, h):
    # shallow arc: ends high, middle low, thickness 2
    for i in range(w):
        t = 2.0 * i / (w - 1) - 1.0
        depth = 1.0 - t * t
        yy = ytop + int(round(depth * (h - 1)))
        x = cx - w // 2 + i
        for k in range(2):
            y = yy + k
            if 0 <= y < canvas.shape[0] and 0 <= x < canvas.shape[1]:
                # soften ends slightly
                a = 255 if 0.15 <= i / (w - 1) <= 0.85 or k == 0 else 200
                canvas[y, x] = max(canvas[y, x], a)

def compose_glyph(font, ftis, pages, target_gi, base_gi, ch):
    tgt = cell_info(font, ftis, pages, target_gi)
    base = cell_info(font, ftis, pages, base_gi)
    tw = tgt['rect'][2] - tgt['rect'][0]; th = tgt['rect'][3] - tgt['rect'][1]
    canvas = np.zeros((th, tw), dtype=np.uint8)
    ba = base['alpha']; bh, bw = ba.shape
    extra_bottom = 7 if ch in ('ş', 'Ş') else 0
    new_ox = base['ox_rel']
    new_oy = th - extra_bottom - (bh - base['oy_rel'])
    # copy base pixels
    if ch == 'ı':
        # only stem band (last band)
        bs = bands(ba)
        y0b, y1b = bs[-1]
        src = np.zeros_like(ba); src[y0b:y1b] = ba[y0b:y1b]
    else:
        src = ba
    for y in range(bh):
        for x in range(bw):
            a = src[y, x]
            if a == 0: continue
            X = new_ox + (x - base['ox_rel']); Y = new_oy + (y - base['oy_rel'])
            if 0 <= X < tw and 0 <= Y < th:
                canvas[Y, X] = max(canvas[Y, X], a)
    bb = ink_bbox(canvas)
    ix0, iy0, ix1, iy1 = bb
    cx = (ix0 + ix1 + 1) // 2
    if ch in ('ğ', 'Ğ'):
        # breve above ink top, width ~ 60% ink width
        inkw = ix1 - ix0 + 1
        w = max(9, int(round(inkw * 0.60)))
        h = 4
        ytop = iy0 - 2 - (h - 1) - 1
        if ytop < 0: ytop = 0
        draw_breve(canvas, cx, ytop, w, h)
    elif ch == 'İ':
        # dot extracted from i
        bs = bands(ba)
        dy0, dy1 = bs[0]
        dot = ba[dy0:dy1]
        db = ink_bbox(dot)
        if db:
            dx0, dyy0, dx1, dyy1 = db
            dot = dot[dyy0:dyy1 + 1, dx0:dx1 + 1]
            dh, dw = dot.shape
            px = cx - dw // 2
            py = iy0 - 2 - dh
            if py < 0: py = 0
            for y in range(dh):
                for x in range(dw):
                    if dot[y, x]:
                        Y = py + y; X = px + x
                        if 0 <= Y < th and 0 <= X < tw:
                            canvas[Y, X] = max(canvas[Y, X], dot[y, x])
    elif ch in ('ş', 'Ş'):
        # cedilla from ç cell: pixels below baseline
        # find ç code index
        ci = font.codes.index(0xE7)
        cel = cell_info(font, ftis, pages, ci)
        ca = cel['alpha']; coy = cel['oy_rel']
        ced = np.zeros_like(ca)
        # cedilla starts at baseline row or below; c body ends just above/at baseline
        # isolate rows >= coy (row index relative to rect)
        ced[coy:] = ca[coy:]
        # Actually cedilla may start at row coy (row 18 in ç) - handled
        cb = ink_bbox(ced)
        if cb:
            cx0, cy0, cx1, cy1 = cb
            part = ced[cy0:cy1 + 1, cx0:cx1 + 1]
            ph, pw = part.shape
            px = cx - pw // 2
            base_y = new_oy  # baseline row: place cedilla starting at baseline relative row of ç
            # relative offset from ç baseline
            rel_start = cy0 - cel['oy_rel']
            py = new_oy + rel_start
            for y in range(ph):
                for x in range(pw):
                    if part[y, x]:
                        Y = py + y; X = px + x
                        if 0 <= Y < th and 0 <= X < tw:
                            canvas[Y, X] = max(canvas[Y, X], part[y, x])
    # write to page
    pg = pages[tgt['tid']]
    x0, y0, x1, y1 = tgt['rect']
    pg['pix'][y0:y1, x0:x1, 3] = canvas
    # update TEXGLYPH origin
    t = ftis[tgt['tid']]
    tg = t.tgs[tgt['ts']]
    tg[4] = (x0 + new_ox) / 128.0
    tg[5] = (y0 + new_oy) / 128.0
    # metrics from base glyph
    font.adv[target_gi] = font.adv[base_gi]
    font.bounds[target_gi] = list(font.bounds[base_gi])
    return canvas, new_ox, new_oy

def patch_subset_font(gfx_path, dds_dir, out_gfx=None, out_dds_dir=None, debug=False):
    name = os.path.basename(gfx_path)
    saved = not NI.generated()
    hdr, raw, tags, endpos, font, ftis, pages = load_font(gfx_path, dds_dir, NI.target_pages(name) if saved else None)
    if saved:
        for r in NI.plan()['subset'][name]['glyphs'].values():
            pg=pages[r['source_cell']['tid']]
            assert NI.sha(pg['hdr']+pg['pix'].tobytes()+pg['tail'])==r['source_page_sha256']
    gmap = glyph_map(ftis)
    idx = {c: i for i, c in enumerate(font.codes)}
    new_entries = []  # (unicode_code, target_gi)
    touched = set()
    for bytecode, ch in TR_MAP.items():
        if bytecode not in idx:
            raise RuntimeError(f'{gfx_path}: kod {hex(bytecode)} yok')
        target_gi = idx[bytecode]
        base_gi = idx[ord(BASE[ch])]
        # copy vector shape from base
        if saved:
            r, canvas, outline = NI.read_asset(name, bytecode, font, ftis, pages, gfx_path)
            tid, ts = gmap[target_gi]
            x0,y0,x1,y1 = r['target_cell']['rect']
            ox,oy = r['target_cell']['origin']
            pages[tid]['pix'][y0:y1,x0:x1,3] = canvas
            ftis[tid].tgs[ts][4:] = [ox/128.0,oy/128.0]
            font.shapes[target_gi] = outline
            font.adv[target_gi] = r['target']['advance']
            font.bounds[target_gi] = list(r['target']['bounds'])
            nox,noy=ox-x0,oy-y0
        else:
            font.shapes[target_gi] = font.shapes[base_gi]
            canvas, nox, noy = compose_glyph(font, ftis, pages, target_gi, base_gi, ch)
        if bytecode == 0xC4:
            from font_dot_repair import repaired
            canvas = repaired(name, canvas, gfx_path)
            tid, ts = gmap[target_gi]
            x0,y0,x1,y1 = [int(round(v*128)) for v in ftis[tid].tgs[ts][:4]]
            pages[tid]['pix'][y0:y1,x0:x1,3] = canvas
        touched.add(cell_info(font, ftis, pages, target_gi)['tid'])
        if debug:
            print('==', ch, 'target', target_gi, 'base', base_gi)
            for row in canvas:
                print(''.join('#' if v > 160 else ('+' if v > 60 else '.') for v in row))
        new_entries.append((UNI[ch], target_gi, bytecode))
    # add unicode glyph entries
    for ucode, target_gi, bytecode in new_entries:
        new_gi = len(font.codes)
        font.codes.append(ucode)
        font.shapes.append(font.shapes[target_gi])
        font.adv.append(font.adv[target_gi])
        font.bounds.append(list(font.bounds[target_gi]))
        tid, ts = gmap[target_gi]
        t = ftis[tid]
        # find map for font
        assert len(t.maps) == 1
        t.maps[0][1].append([new_gi, ts])
        gmap[new_gi] = (tid, ts)
    font.ng = len(font.codes)
    # rebuild gfx
    newraw = bytearray(raw[:tags[0][0]])
    for pos, code, hl, body, tl in tags:
        if code == 75:
            nb = build_font_body(font)
            newraw += build_tag(code, nb, hl == 6)
        elif code == 1002:
            tid = struct.unpack_from('<H', body, 0)[0]
            nb = build_fti(ftis[tid])
            newraw += build_tag(code, nb, hl == 6)
        else:
            newraw += build_tag(code, body, hl == 6)
    if out_gfx:
        gfx_write(out_gfx, hdr, bytes(newraw))
    if out_dds_dir:
        os.makedirs(out_dds_dir, exist_ok=True)
        for tid, pg in pages.items():
            # write only pages whose file was modified? write all touched by comparing later; here write all
            pass
    return dict(hdr=hdr, raw=newraw, font=font, ftis=ftis, pages=pages, changed_tids=touched)

def patch_full_font(gfx_path, out_gfx=None):
    hdr, raw = gfx_read(gfx_path)
    tags, endpos = parse_tags(raw)
    font = None
    for pos, code, hl, body, tl in tags:
        if code == 75: font = parse_font_body(body)
    idx = {c: i for i, c in enumerate(font.codes)}
    if not NI.generated():
        proof=NI.plan()['full']
        assert NI.sha(open(gfx_path,'rb').read())==proof['source_gfx_sha256']
        for r in proof['swaps']:
            assert NI.glyph(font,idx[r['byte']])==r['source_byte'] and NI.glyph(font,idx[r['unicode']])==r['source_unicode']
    for bytecode, ch in TR_MAP.items():
        u = UNI[ch]
        assert bytecode in idx and u in idx, (bytecode, u)
        a, b = idx[bytecode], idx[u]
        font.codes[a], font.codes[b] = font.codes[b], font.codes[a]
    newraw = bytearray(raw[:tags[0][0]])
    for pos, code, hl, body, tl in tags:
        if code == 75:
            newraw += build_tag(code, build_font_body(font), hl == 6)
        else:
            newraw += build_tag(code, body, hl == 6)
    if out_gfx:
        gfx_write(out_gfx, hdr, bytes(newraw))
    return hdr, raw, newraw, font
