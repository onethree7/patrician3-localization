#!/usr/bin/env python3
"""Adds the characters the game fonts lack to the six glyph atlases.

An atlas is one row of equally wide cells, one per character of the list at 0x2BF2C8
of the executable (118 characters). The original cells stay as they are, except for í in
the two El Greco fonts (see `tuck_accent`) and X in the small Tiepolo black (see `flush_left`); the characters
of NEW follow in the same order as NEW_CHARACTERS in src/files/font.rs.

An accented letter is the original cell of its base letter plus the accent; the accent
and the other new characters are set in the TrueType fonts the atlases were made from,
which are in the archive too. Those fonts have no letters of Central Europe; `add_letters`
builds them from the letters and the loose accents of the same font. The big El Greco has a colour gradient and a gold rim:
there the colours follow from the original glyphs with the same outline in the same row.

Usage:
  fonts.py --atlases <folder> [--archive <p2arch0_eng.cpr>] [--out data/fonts] [--redraw] [--preview x.png]

<folder> holds the archive's fonts/*.aim converted to BMP (aimcli of P3Modding/p3-lib) and,
without --archive, the TrueType fonts from the same place. Needs fontTools.
Adds the missing cells to <out>/<atlas>.tga, run-length encoded; the DLL expands them (AIM.dll cannot).
"""
import argparse, io, mmap, os, re, struct, unicodedata
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

OLD = (''.join(map(chr, range(0x20, 0x7f))) + '°äöüÄÖÜßáéíóúàèìòùâêîôû')
NEW = ('åÅæÆøØñÑçÇãÃõÕëËïÏœŒÁÀÂÉÈÊÍÌÎÓÒÔÚÙÛ¡¿–—„“”‚‘’…'
       'ĄĆĘŁŃŚŹŻąćęłńśźż'
       'ČĎĚŇŘŠŤŮÝŽčďěňřšťůýžĹĽŔĺľŕŐŰőűĐđĂŞŢăşţ')
BUILT = 'ĄĆĘŁŃŚŹŻąćęłńśźżČĎĚŇŘŠŤŮÝŽčďěňřšťůýžĹĽŔĺľŕŐŰőűĐđĂŞŢăşţ'
# atlas, cell width and height (scripts/fonts.ini), TrueType font, size and baseline that
# reproduce the original cells best (found by comparing renderings with the cells)
FONTS = [
    ('tiepolo_black16', 15, 16, 'Tiepolo_black.ttf', 12.55, 12),
    ('tiepolo_bold16', 15, 16, 'Tiepolo_bold.ttf', 12.55, 12),
    ('tiepolo_black20', 19, 20, 'Tiepolo_black.ttf', 16.25, 15),
    ('elgreco24', 26, 24, 'ELGRECO_.TTF', 19.20, 18),
    ('tiepolo_bold24', 25, 24, 'Tiepolo_bold.ttf', 20.45, 18),
    ('elgreco72', 80, 75, 'ELGRECO_.TTF', 61.0, 55),
]
PAD = 24    # room around a cell while drawing


def read_archive(path, names):
    out = {}
    with open(path, 'rb') as f:
        m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        for name in names:
            for x in re.finditer(rb'(?i)fonts[\\/]' + re.escape(name.encode()) + rb'\0', m):
                off, size, _ = struct.unpack_from('<3I', m, x.start() - 12)
                if 0 < size and off + size <= len(m):
                    out[name] = bytes(m[off:off + size])
                    break
            else:
                raise SystemExit(f'not in the archive: fonts/{name}')
    return out


def add_letters(ttf):
    """The font with the letters of BUILT, which it lacks."""
    font = TTFont(io.BytesIO(ttf))
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    tables = [t.cmap for t in font['cmap'].tables if t.isUnicode()]

    def outline(c, dx=0, dy=0):
        pen = DecomposingRecordingPen(glyphs)
        glyphs[cmap[ord(c)]].draw(TransformPen(pen, (1, 0, 0, 1, dx, dy)))
        return pen

    def box(c):
        xs, ys = zip(*(p for _, points in outline(c).value for p in points if p))
        return min(xs), min(ys), max(xs), max(ys)

    def stem(c, y):
        """Left and right edge of the first stroke of a letter at height y."""
        size = 1000
        k = size / font['head'].unitsPerEm
        im = Image.new('L', (3 * size, 3 * size))
        ImageDraw.Draw(im).text((size, 2 * size), c, font=ImageFont.truetype(io.BytesIO(ttf), size), fill=255, anchor='ls')
        ink = np.asarray(im)[round(2 * size - y * k)] > 127
        a = int(np.argmax(ink))
        return (a - size) / k, (a + int(np.argmin(ink[a:])) - size) / k

    def bar(x0, y0, x1, y1, t):
        """Stroke of the l, from (x0, y0) up to (x1, y1), `t` high; clockwise like the letters."""
        return [('moveTo', ((x0, y0),)), ('lineTo', ((x0, y0 + t),)), ('lineTo', ((x1, y1 + t),)),
                ('lineTo', ((x1, y1),)), ('closePath', ())]

    for c in BUILT:
        letter = base_letter(c)
        x0, y0, x1, y1 = box(letter)
        # The accented o of the font tells how far an accent is from its letter.
        o = 'O' if c.isupper() else 'o'
        gap = box({'O': 'Ö', 'o': 'ö'}[o])[3] - (box('¨')[3] - box('¨')[1]) - box(o)[3]
        if c in 'Łł':
            y = y0 + 0.52 * (y1 - y0)
            a, b = stem(letter, y)
            mid, half, t = (a + b) / 2, 1.05 * (b - a), 0.10 * (box('L')[3] - box('L')[1])
            mark = bar(mid - half, y - 0.45 * half - t / 2, mid + half, y + 0.45 * half - t / 2, t)
        elif c in 'Đđ':
            # Across the stem; the d has it at the height of an accent, through the ascender.
            y = y0 + (0.5 if c == 'Đ' else 0.80) * (y1 - y0)
            t = 0.09 * (box('L')[3] - box('L')[1])
            if c == 'Đ':
                a, b = stem(letter, y0 + 0.35 * (y1 - y0))
                mark = bar(a - 1.0 * (b - a), y - t / 2, b + 1.2 * (b - a), y - t / 2, t)
            else:
                a, b = stem(letter, y)
                mark = bar(a - 1.9 * (b - a), y - t / 2, b + 0.9 * (b - a), y - t / 2, t)
        elif c in 'ďťľĽ':       # the caron of a tall letter is an apostrophe beside it
            m = box('’')
            # The slanted El Greco leans towards the mark.
            b = max(stem(letter, y1 - k * (m[3] - m[1]))[1] for k in (0.05, 0.3, 0.6, 0.9))
            gap = 0.35 * (m[2] - m[0])
            mark = outline('’', b + gap - m[0], y1 - m[3]).value
        elif c in 'ŐőŰű':       # two acutes
            m = box('´')
            step = 0.62 * (m[2] - m[0])
            x = (x0 + x1 - m[0] - m[2] - step) / 2
            mark = (outline('´', x, y1 + gap - m[1]).value
                    + outline('´', x + step, y1 + gap - m[1]).value)
        elif c in 'ŞşŢţ':       # Romanian: a comma, whatever Unicode calls it
            m = box(',')
            mark = outline(',', (x0 + x1 - m[0] - m[2]) / 2, y0 - 0.25 * gap - m[3]).value
        else:
            sign = {'\u0301': '´', '\u0307': '˙', '\u0328': '˛', '\u030c': 'ˇ', '\u030a': '˚',
                    '\u0306': '˘'}[unicodedata.normalize('NFD', c)[1]]
            m = box(sign)
            if sign == '˛':     # hangs from the right foot
                right = x1 - (0.12 * (x1 - x0) if letter in 'Ee' else 0)
                mark = outline(sign, right - m[2], 0).value
            else:
                # The A of El Greco has a long tail on the left: over its tip.
                mid = sum(stem(letter, y1 - 0.04 * (y1 - y0))) / 2 if c == 'Ă' else (x0 + x1) / 2
                mark = outline(sign, mid - (m[0] + m[2]) / 2, y1 + gap - m[1]).value
        pen = TTGlyphPen(None)
        for op, points in outline(letter).value + mark:
            getattr(pen, op)(*points)
        name = f'uni{ord(c):04X}'
        font['glyf'][name] = pen.glyph()
        font['glyf'][name].recalcBounds(font['glyf'])
        font['hmtx'][name] = (font['hmtx'][cmap[ord(letter)]][0], font['glyf'][name].xMin)
        for table in tables:
            table[ord(c)] = name
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


def draw(font, text, w, h, base):
    """Coverage of `text` with the pen at (PAD, base), on a cell with PAD pixels around."""
    im = Image.new('L', (w + 2 * PAD, h + 2 * PAD))
    ImageDraw.Draw(im).text((PAD, PAD + base), text, font=font, fill=255, anchor='ls')
    return np.asarray(im, np.int32)


def left(cover):
    return int(np.where(cover.max(0) > 0)[0][0])


def into_cell(cover, w, h, what):
    """Moves the glyph to the left edge, and down or up if it leaves the cell."""
    ys = np.where(cover.max(1) > 24)[0]
    dy = max(0, PAD - ys[0]) - max(0, ys[-1] - (PAD + h - 1))
    x = left(cover)
    out = np.roll(cover, dy, 0)[PAD:PAD + h, x:x + w]
    if np.where(cover.max(0) > 24)[0][-1] - x >= w:
        raise SystemExit(f'{what} is wider than its cell')
    return out


def base_letter(c):
    return {'Ł': 'L', 'ł': 'l', 'Đ': 'D', 'đ': 'd'}.get(c) or unicodedata.normalize('NFD', c)[0]


def accented(font, c, cell, w, h, base):
    """Alpha of an accented letter: the original base letter plus the accent."""
    letter = base_letter(c)
    plain, full = draw(font, letter, w, h, base), draw(font, c, w, h, base)
    rows = np.where(plain.max(1) > 24)[0]
    accent = np.clip(full - plain, 0, 255)
    if c in 'çÇĄąĘęŞşŢţ':
        accent[:PAD + base - 1] = 0
    elif c in 'ŁłĐđďťľĽ':
        pass
    else:
        accent[rows[0] + 1:] = 0
        top = np.where(accent.max(1) > 24)[0][0]
        if top < PAD:       # the accent leaves the cell: closer to the letter
            accent = np.roll(accent, PAD - top, 0)
    out = np.zeros_like(plain)
    x = left(plain)
    out[PAD:PAD + h, x:x + w] = cell
    out = np.maximum(out, accent)
    return into_cell(out, w, h, c)


class Colours:
    """RGBA of a pixel by the outline around it and its row, learnt from the original cells."""
    ROW = 6.0       # weight of one row against the coverage of one neighbour
    R = 2

    def __init__(self, atlas, font, w, h, base):
        self.h = h
        feats, vals = [], []
        for i, c in enumerate(OLD):
            if c == ' ':
                continue
            cell = atlas[:, i * w:(i + 1) * w]
            cover = draw(font, c, w, h, base)
            best = None
            for dx in range(-3, 4):
                for dy in (-1, 0, 1):
                    x = left(cover) + dx
                    g = np.roll(cover, dy, 0)[PAD:PAD + h, x:x + w]
                    e = np.abs(g - cell[..., 3].astype(int)).sum()
                    if best is None or e < best[0]:
                        best = (e, g)
            if best[0] > 0.45 * cell[..., 3].sum():
                continue    # drawn differently in the atlas
            f, mask = self.features(best[1])
            feats.append(f[mask]); vals.append(cell[mask])
        self.values = np.concatenate(vals).astype(np.float32)
        self.index = cv2.flann_Index(np.concatenate(feats), dict(algorithm=1, trees=4))

    def features(self, g):
        p = np.pad(g, self.R).astype(np.float32)
        h, w = g.shape
        k = 2 * self.R + 1
        f = [p[y:y + h, x:x + w] for y in range(k) for x in range(k)]
        f.append(np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1) * self.ROW)
        f = np.stack(f, -1)
        return f, f[..., :-1].max(-1) > 0

    def paint(self, g):
        f, mask = self.features(g)
        idx, dist = self.index.knnSearch(f[mask], 5, params=dict(checks=256))
        weight = 1 / (np.sqrt(dist) + 4)
        v = self.values[idx]
        a = v[..., 3] * weight
        alpha = a.sum(1) / weight.sum(1)
        rgb = (v[..., :3] * a[..., None]).sum(1) / np.maximum(a.sum(1), 1e-3)[:, None]
        out = np.zeros(g.shape + (4,), np.uint8)
        out[mask] = np.concatenate([rgb, alpha[:, None]], 1).round().astype(np.uint8)
        out[out[..., 3] < 4] = 0
        return out


def extend(name, w, h, ttf, size, base, atlas, done):
    font = ImageFont.truetype(io.BytesIO(ttf), size)
    if atlas.shape != (h, w * len(OLD), 4):
        raise SystemExit(f'{name}: unexpected size {atlas.shape}')
    coloured = name == 'elgreco72'
    colours = Colours(atlas, font, w, h, base) if coloured else None
    # The colours are found by an approximate search, so a second run differs a little.
    kept = 0 if done is None else done.shape[1] // w - len(OLD)
    cells = [atlas] if done is None else [done]
    for c in NEW[kept:]:
        if coloured:
            cells.append(colours.paint(into_cell(draw(font, c, w, h, base), w, h, c)))
            continue
        # The dot of the i gives way to the accent, so i cannot be its own base.
        if base_letter(c) not in (c, 'i'):
            i = OLD.index(base_letter(c))
            alpha = accented(font, c, atlas[:, i * w:(i + 1) * w, 3], w, h, base)
        else:
            alpha = into_cell(draw(font, c, w, h, base), w, h, c)
        cell = np.full((h, w, 4), 255, np.uint8)
        cell[..., 3] = alpha
        cell[alpha == 0] = 0
        cells.append(cell)
    return np.concatenate(cells, 1)


def tuck_accent(cells, w, h):
    """Moves the accent of í over its stem.

    The game advances by the width of the ink, and the slanted accent stood out to the right,
    so a gap followed every í ("zboží m")."""
    x = OLD.index('í') * w
    cell = cells[:, x:x + w].copy()
    ink = cell[..., 3] > 20
    gap = next(y for y in range(h) if ink[:y].any() and not ink[y].any())
    shift = min(int(np.nonzero(ink[:gap].any(0))[0].max() - np.nonzero(ink[gap:].any(0))[0].max()),
                int(np.nonzero(cell[:gap, :, 3].any(0))[0].min()))
    if shift > 0:
        cell[:gap] = np.concatenate([cell[:gap, shift:], np.zeros((gap, shift, 4), np.uint8)], 1)
        cells = cells.copy()
        cells[:, x:x + w] = cell
    return cells


def flush_left(cells, w, character):
    """Moves a character to the left edge of its cell, where the others start.

    X in tiepolo_black16 starts four pixels in, so a gap preceded every X ("E XPEDITION")."""
    x = OLD.index(character) * w
    cell = cells[:, x:x + w]
    shift = int(np.nonzero(cell[..., 3].any(0))[0].min())
    cells = cells.copy()
    cells[:, x:x + w] = np.concatenate([cell[:, shift:], np.zeros((len(cell), shift, 4), np.uint8)], 1)
    return cells


def write_tga(path, image):
    """32-bit TGA, run-length encoded, bottom row first (the order AIM.dll expects)."""
    h, w = image.shape[:2]
    out = bytearray(struct.pack('<BBB5xHHHHBB', 0, 0, 10, 0, 0, w, h, 32, 8))
    for row in image[::-1, :, [2, 1, 0, 3]]:
        px = [bytes(p) for p in row]
        x = 0
        while x < w:
            n = 1
            while x + n < w and n < 128 and px[x + n] == px[x]:
                n += 1
            if n > 1:
                out.append(127 + n); out += px[x]; x += n
                continue
            s = x; x += 1
            while x < w and x - s < 128 and not (x + 1 < w and px[x] == px[x + 1]):
                x += 1
            out.append(x - s - 1); out += b''.join(px[s:x])
    open(path, 'wb').write(out)


def preview(path, atlases):
    lines = ['Rådhus Målvillkor Åbo Århus', 'Søfart Øresund Ærø Færøerne', 'España señor ¿Cuántos? ¡Año!',
             'Français œuvre Écosse À Î', 'Opções São João Coração', '„Größe“ – ‚Köln‘ d’Arc … ”—',
             'Zażółć gęślą jaźń', 'ŻÓŁĆ GĘŚLĄ JAŹŃ', 'Łódź Gdańsk Świętość',
             'Příliš žluťoučký kůň úpěl ďábelské ódy', 'PŘÍLIŠ ŽLUŤOUČKÝ KŮŇ ÚPĚL ĎÁBELSKÉ ÓDY',
             'Kŕdeľ ďatľov učí koňa žrať kôru Ľubľana ĹŔĺŕ', 'Árvíztűrő tükörfúrógép ÁRVÍZTŰRŐ',
             'Đakovo đak čuđenje šćućurena Šibenik Žalec', 'Şase ţări în Bucureşti, Ţara Ăsta mătase']
    chars, rows = OLD + NEW, []
    for (name, w, h, *_), atlas in zip(FONTS, atlases):
        for line in lines if name != 'elgreco72' else ['ÅåÆæØøÑñÇçÃãÕõ', 'ËëÏïŒœÁÀÂÉÈÊÍ', 'ÌÎÓÒÔÚÙÛ¡¿–—„“', 'AÄOÖaäeéuü”‚‘’…',
                                                            'ĄĆĘŁŃÓŚŹŻ', 'ąćęłńóśźżalzo', 'ČĎĚŇŘŠŤŮÝŽĹĽŔŐŰĐ',
                                                            'čďěňřšťůýžĺľŕőűđ', 'ĂŞŢăşţasteldokč']:
            x, row = 4, np.zeros((h + 3, 1300, 4), np.float32)
            for c in line:
                if c == ' ':
                    x += w // 4 + 1; continue
                i = chars.index(c); g = atlas[:, i * w:(i + 1) * w]
                n = np.where(g[..., 3].max(0) > 0)[0][-1] + 1
                row[1:1 + h, x:x + n] = g[:, :n]; x += n + 1
            rows.append(row)
    im = np.concatenate(rows)
    a = im[..., 3:] / 255
    out = np.array([84, 96, 120.]) * (1 - a) + im[..., :3] * a
    Image.fromarray(out.astype(np.uint8)).save(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--archive')
    ap.add_argument('--atlases', required=True)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'fonts'))
    ap.add_argument('--redraw', action='store_true', help='also draw the added cells <out> already has')
    ap.add_argument('--preview')
    a = ap.parse_args()
    cv2.setRNGSeed(1)       # the nearest-neighbour index is built at random
    names = sorted({f[3] for f in FONTS})
    ttf = (read_archive(a.archive, names) if a.archive
           else {n: open(os.path.join(a.atlases, n), 'rb').read() for n in names})
    ttf = {n: add_letters(data) for n, data in ttf.items()}
    os.makedirs(a.out, exist_ok=True)
    atlases = []
    for name, w, h, file, size, base in FONTS:
        atlas = np.asarray(Image.open(os.path.join(a.atlases, name + '.bmp')).convert('RGBA'))
        path = os.path.join(a.out, name + '.tga')
        done = None if a.redraw else np.asarray(Image.open(path).convert('RGBA'))
        atlases.append(extend(name, w, h, ttf[file], size, base, atlas, done))
        if name.startswith('elgreco'):
            atlases[-1] = tuck_accent(atlases[-1], w, h)
        if name == 'tiepolo_black16':
            atlases[-1] = flush_left(atlases[-1], w, 'X')
        write_tga(path, atlases[-1])
        print(name, atlases[-1].shape[1], 'x', h)
    if a.preview:
        preview(a.preview, atlases)


if __name__ == '__main__':
    main()
