#!/usr/bin/env python3
"""Adds the characters the game fonts lack to the six glyph atlases.

An atlas is one row of equally wide cells, one per character of the list at 0x2BF2C8
of the executable (118 characters). The original cells stay as they are; the characters
of NEW follow in the same order as NEW_CHARACTERS in src/files/font.rs.

An accented letter is the original cell of its base letter plus the accent; the accent
and the other new characters are set in the TrueType fonts the atlases were made from,
which are in the archive too. The big El Greco has a colour gradient and a gold rim:
there the colours follow from the original glyphs with the same outline in the same row.

Usage:
  fonts.py --archive <p2arch0_eng.cpr> --atlases <folder> [--out data/fonts] [--preview x.png]

<folder> holds the archive's fonts/*.aim converted to BMP (aimcli of P3Modding/p3-lib).
Writes <out>/<atlas>.tga, run-length encoded; the DLL expands them (AIM.dll cannot).
"""
import argparse, io, mmap, os, re, struct, unicodedata
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

OLD = (''.join(map(chr, range(0x20, 0x7f))) + '°äöüÄÖÜßáéíóúàèìòùâêîôû')
NEW = 'åÅæÆøØñÑçÇãÃõÕëËïÏœŒÁÀÂÉÈÊÍÌÎÓÒÔÚÙÛ¡¿–—„“”‚‘’…'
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


def accented(font, c, cell, w, h, base):
    """Alpha of an accented letter: the original base letter plus the accent."""
    letter = unicodedata.normalize('NFD', c)[0]
    plain, full = draw(font, letter, w, h, base), draw(font, c, w, h, base)
    rows = np.where(plain.max(1) > 24)[0]
    accent = np.clip(full - plain, 0, 255)
    if c in 'çÇ':
        accent[:PAD + base - 1] = 0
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


def extend(name, w, h, ttf, size, base, atlas):
    font = ImageFont.truetype(io.BytesIO(ttf), size)
    if atlas.shape != (h, w * len(OLD), 4):
        raise SystemExit(f'{name}: unexpected size {atlas.shape}')
    coloured = name == 'elgreco72'
    colours = Colours(atlas, font, w, h, base) if coloured else None
    cells = [atlas]
    for c in NEW:
        parts = unicodedata.normalize('NFD', c)
        if coloured:
            cells.append(colours.paint(into_cell(draw(font, c, w, h, base), w, h, c)))
            continue
        # The dot of the i gives way to the accent, so i cannot be its own base.
        if len(parts) == 2 and parts[0] != 'i':
            i = OLD.index(parts[0])
            alpha = accented(font, c, atlas[:, i * w:(i + 1) * w, 3], w, h, base)
        else:
            alpha = into_cell(draw(font, c, w, h, base), w, h, c)
        cell = np.full((h, w, 4), 255, np.uint8)
        cell[..., 3] = alpha
        cell[alpha == 0] = 0
        cells.append(cell)
    return np.concatenate(cells, 1)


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
             'Français œuvre Écosse À Î', 'Opções São João Coração', '„Größe“ – ‚Köln‘ d’Arc … ”—']
    chars, rows = OLD + NEW, []
    for (name, w, h, *_), atlas in zip(FONTS, atlases):
        for line in lines if name != 'elgreco72' else ['ÅåÆæØøÑñÇçÃãÕõ', 'ËëÏïŒœÁÀÂÉÈÊÍ', 'ÌÎÓÒÔÚÙÛ¡¿–—„“', 'AÄOÖaäeéuü”‚‘’…']:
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
    ap.add_argument('--archive', required=True)
    ap.add_argument('--atlases', required=True)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'fonts'))
    ap.add_argument('--preview')
    a = ap.parse_args()
    cv2.setRNGSeed(1)       # the nearest-neighbour index is built at random
    ttf = read_archive(a.archive, sorted({f[3] for f in FONTS}))
    os.makedirs(a.out, exist_ok=True)
    atlases = []
    for name, w, h, file, size, base in FONTS:
        atlas = np.asarray(Image.open(os.path.join(a.atlases, name + '.bmp')).convert('RGBA'))
        atlases.append(extend(name, w, h, ttf[file], size, base, atlas))
        write_tga(os.path.join(a.out, name + '.tga'), atlases[-1])
        print(name, atlases[-1].shape[1], 'x', h)
    if a.preview:
        preview(a.preview, atlases)


if __name__ == '__main__':
    main()
