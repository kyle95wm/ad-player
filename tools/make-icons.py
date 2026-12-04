#!/usr/bin/env python3
"""Draws the app icons in icons/ (a white play triangle on the accent blue).

Pure Python, no dependencies, so it runs anywhere:  python3 tools/make-icons.py
Not part of the site: _config.yml keeps tools/ off GitHub Pages.
"""
import os
import struct
import zlib

BLUE = (0x1F, 0x5F, 0xCC)
WHITE = (0xFF, 0xFF, 0xFF)
SS = 4  # samples per pixel along each axis, for smooth edges

# Play triangle in unit coordinates; its centroid is at the centre, and every
# corner is inside the maskable safe zone (a circle of radius 0.4).
TRI = ((0.38, 0.28), (0.38, 0.72), (0.74, 0.50))


def in_triangle(x, y):
    (ax, ay), (bx, by), (cx, cy) = TRI
    d1 = (x - bx) * (ay - by) - (ax - bx) * (y - by)
    d2 = (x - cx) * (by - cy) - (bx - cx) * (y - cy)
    d3 = (x - ax) * (cy - ay) - (cx - ax) * (y - ay)
    neg = d1 < 0 or d2 < 0 or d3 < 0
    pos = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg and pos)


def in_rounded_square(x, y, inset, radius):
    lo, hi = inset, 1 - inset
    if x < lo or x > hi or y < lo or y > hi:
        return False
    cx = min(max(x, lo + radius), hi - radius)
    cy = min(max(y, lo + radius), hi - radius)
    return (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2


def render(size, full_bleed):
    rows = []
    for py in range(size):
        row = bytearray([0])  # PNG filter type: none
        for px in range(size):
            bg = fg = 0
            for sy in range(SS):
                y = (py + (sy + 0.5) / SS) / size
                for sx in range(SS):
                    x = (px + (sx + 0.5) / SS) / size
                    if full_bleed or in_rounded_square(x, y, 0.08, 0.2):
                        bg += 1
                        if in_triangle(x, y):
                            fg += 1
            n = SS * SS
            if bg == 0:
                row += bytes((0, 0, 0, 0))
                continue
            # Colour among covered samples, alpha from coverage.
            t = fg / bg
            rgb = [round(BLUE[i] * (1 - t) + WHITE[i] * t) for i in range(3)]
            row += bytes(rgb + [round(255 * bg / n)])
        rows.append(bytes(row))
    return b''.join(rows)


def write_png(path, size, raw):
    def chunk(kind, data):
        body = kind + data
        return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0)  # 8-bit RGBA
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'icons')
    os.makedirs(out, exist_ok=True)
    for name, size, full in (
        ('icon-192.png', 192, False),
        ('icon-512.png', 512, False),
        ('maskable-192.png', 192, True),
        ('maskable-512.png', 512, True),
        ('apple-touch-icon.png', 180, True),
    ):
        write_png(os.path.join(out, name), size, render(size, full))
        print('wrote', name)


if __name__ == '__main__':
    main()
