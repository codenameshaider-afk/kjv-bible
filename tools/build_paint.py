#!/usr/bin/env python3
"""Draws the colour-by-number pictures for games/paint.html and writes games/paint-data.js.

Every picture is a small grid (16x16, 24x24 or 32x32) drawn from simple shapes with no smoothing, so each cell
is exactly one colour. The game finds the areas itself (a connected patch of one colour is one area to paint).

  python3 tools/build_paint.py                 check every picture and write games/paint-data.js
  python3 tools/build_paint.py --sheet out.png  also draw a contact sheet to look at (needs Pillow)
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'games' / 'paint-data.js'

# one shared set of colours, so the pictures look like they belong together
C = dict(
    sky='#a9d6f5', sky2='#d6ecfb', white='#ffffff', cream='#f6ecd0', yellow='#f7d046', gold='#e0a526',
    orange='#f08a24', red='#d83b3b', dred='#9e2a2a', pink='#f29cb5', purple='#8a5cc2', blue='#3f7fd1',
    dblue='#1f4e96', teal='#2aa6a0', green='#4fa84a', dgreen='#2f7a3a', lime='#a6cf55', brown='#8a5a35',
    dbrown='#5b3a22', tan='#d8b27a', grey='#9aa3a8', lgrey='#d3d9dc', dgrey='#555f66', black='#222222',
    sand='#efd9a0', sea='#3a9bc9', dusk='#f6b26b', peach='#f9d5b8',
)


class Pic:
    def __init__(s, w, h, bg):
        s.w, s.h = w, h
        s.g = np.full((h, w), C.get(bg, bg), dtype='<U7')
        s.xx, s.yy = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)

    def col(s, c):
        return C.get(c, c)

    def px(s, x, y, c):
        if 0 <= x < s.w and 0 <= y < s.h:
            s.g[y][x] = s.col(c)

    def rect(s, x0, y0, x1, y1, c):          # x1, y1 are not included
        s.g[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = s.col(c)

    def ell(s, cx, cy, rx, ry, c):
        s.g[((s.xx - cx) / rx) ** 2 + ((s.yy - cy) / ry) ** 2 <= 1] = s.col(c)

    def poly(s, pts, c):
        inside = np.zeros((s.h, s.w), bool)
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if y0 == y1:
                continue
            cond = (y0 > s.yy) != (y1 > s.yy)
            xint = (x1 - x0) * (s.yy - y0) / (y1 - y0) + x0
            inside ^= cond & (s.xx < xint)
        s.g[inside] = s.col(c)

    def line(s, x0, y0, x1, y1, c, t=1.0):
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy or 1
        u = np.clip(((s.xx - x0) * dx + (s.yy - y0) * dy) / L2, 0, 1)
        d = np.hypot(s.xx - (x0 + u * dx), s.yy - (y0 + u * dy))
        s.g[d <= t / 2] = s.col(c)

    def stamp(s, x, y, rows, legend):         # '.' leaves what is there
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.':
                    s.px(x + i, y + j, legend[ch])

    def hills(s, base, specs, c):             # a row of round hills standing on the line y = base
        for cx, rx, ry in specs:
            s.ell(cx, base, rx, ry, c)


PICS = []


def pic(pid, name, w, h, bg):
    def deco(fn):
        PICS.append((pid, name, w, h, bg, fn))
        return fn
    return deco


# ------------------------------------------------------------------ easy (16 x 16)

@pic('dove', 'Dove', 16, 16, 'sky')
def _(p):
    p.ell(12, 2.5, 4, 1.6, 'sky2')                                           # cloud
    p.poly([(4, 10), (0.3, 12.5), (0.8, 14), (5.5, 12.3)], 'white')          # tail
    p.ell(7.5, 9.5, 4.8, 3, 'white')                                         # body
    p.ell(11.6, 6.4, 2.2, 2.2, 'white')                                      # head
    p.poly([(4.5, 9), (6, 4), (8.5, 1.5), (10, 2), (8.5, 6), (10, 9)], 'white')   # raised wing
    p.poly([(6, 8), (7, 5), (8.5, 3), (8.6, 6), (8, 9)], 'lgrey')            # wing shade
    p.rect(13, 6, 15, 7, 'orange')                                           # beak
    p.px(12, 5, 'black')                                                     # eye
    p.line(14.5, 7.5, 15, 11, 'dgreen', 1)                                   # olive branch
    p.px(14, 9, 'green'); p.px(15, 9, 'green'); p.px(13, 10, 'green'); p.px(14, 11, 'green'); p.px(15, 13, 'green')


@pic('lamb', 'Lamb', 16, 16, 'sky')
def _(p):
    p.rect(0, 11, 16, 16, 'green')
    p.ell(13, 2.5, 2, 2, 'yellow')                                           # sun
    p.ell(4, 3, 3, 1.4, 'sky2')
    for x in (4, 6, 10, 12):                                                 # legs
        p.rect(x, 12, x + 1, 15, 'dgrey')
    p.ell(7.5, 9.5, 5, 3.4, 'white')                                         # wool body
    p.ell(4.5, 7.5, 2, 1.8, 'white'); p.ell(8, 6.6, 2.5, 1.8, 'white'); p.ell(10.8, 7.4, 1.8, 1.7, 'white')
    p.ell(13, 8.6, 1.9, 2.3, 'dgrey')                                        # head
    p.poly([(11.3, 7.2), (9.8, 8.8), (11.3, 8.8)], 'dgrey')                  # ear
    p.px(13, 7, 'white')                                                     # eye shine
    p.px(14, 10, 'pink')                                                     # nose


@pic('cross', 'Cross at sunrise', 16, 16, 'sky')
def _(p):
    p.rect(0, 0, 16, 4, '#6fa8dc'); p.rect(0, 4, 16, 7, 'pink'); p.rect(0, 7, 16, 10, 'dusk')
    p.ell(8, 11, 4.5, 4.5, 'yellow')                                         # sun rising
    p.ell(8, 17, 12, 6.5, 'dgreen')                                          # hill
    p.rect(7, 3, 9, 13, 'dbrown'); p.rect(4, 5, 12, 7, 'dbrown')             # cross
    p.px(1, 2, 'white'); p.px(13, 1, 'white'); p.px(14, 3, 'white')


@pic('flower', 'Sampaguita', 16, 16, '#bfe3f2')
def _(p):
    p.poly([(8, 9), (2, 12), (0.5, 15.5), (5, 15), (8, 11)], 'green')        # leaves
    p.poly([(8, 9), (14, 12), (15.5, 15.5), (11, 15), (8, 11)], 'green')
    p.line(8, 9, 8, 16, 'dgreen', 1)
    for ang in range(5):
        import math
        a = math.radians(-90 + ang * 72)
        p.ell(8 + 3.3 * math.cos(a), 6.5 + 3.3 * math.sin(a), 2.2, 2.2, 'white')
    p.ell(8, 6.5, 1.5, 1.5, 'yellow')


@pic('bible', 'Open Bible', 16, 16, 'sky2')
def _(p):
    p.rect(1, 4, 15, 14, 'brown')                                            # cover
    p.rect(2, 2, 8, 12, 'cream'); p.rect(8, 2, 14, 12, 'cream')              # pages
    p.rect(7, 2, 9, 12, 'tan')                                               # fold
    for y in (4, 6, 8, 10):
        p.rect(3, y, 7, y + 1, 'grey'); p.rect(9, y, 13, y + 1, 'grey')
    p.rect(7, 12, 9, 16, 'red')                                              # ribbon
    p.px(7, 15, 'sky2'); p.px(8, 14, 'red')


@pic('fish', 'Fish', 16, 16, 'sea')
def _(p):
    p.poly([(11, 8), (15.5, 3.5), (15.5, 12.5)], 'orange')                   # tail
    p.ell(7, 8, 6, 3.6, 'orange')                                            # body
    p.poly([(5, 5), (7, 1.5), (10, 5)], 'gold')                              # fin on top
    p.poly([(6, 11), (8, 14.5), (10, 11)], 'gold')
    p.rect(8, 5, 9, 11, 'yellow'); p.rect(5, 6, 6, 10, 'yellow')             # stripes
    p.ell(3.5, 7.3, 1.1, 1.1, 'white'); p.px(3, 7, 'black')                  # eye
    p.px(1, 9, 'dred')
    p.rect(12, 1, 14, 2, 'sky'); p.rect(1, 3, 2, 5, 'sky')                   # bubbles


import math


def star(p, cx, cy, r1, r2, c, n=5):
    pts = []
    for k in range(n * 2):
        r = r1 if k % 2 == 0 else r2
        a = math.radians(-90 + k * 180 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    p.poly(pts, c)


def mirror(p):                                    # draw the left half, then call this for the right half
    half = p.w // 2
    p.g[:, p.w - half:] = p.g[:, :half][:, ::-1]


C.update(night='#1b2f5e', glow='#fff3b0', dsea='#2d5f8a', dsky='#6b5b95')

# ------------------------------------------------------------------ medium (24 x 24)

@pic('ark', "Noah's ark", 24, 24, 'sky')
def _(p):
    for i, c in enumerate(['red', 'orange', 'yellow', 'green', 'blue', 'purple']):
        p.ell(12, 17, 11.7 - i * 1.0, 13.4 - i * 1.2, c)                     # rainbow
    p.ell(12, 17, 5.4, 6.8, 'sky')
    p.ell(2.5, 17.5, 3.6, 2.4, 'white'); p.ell(21.5, 17.5, 3.6, 2.4, 'white')
    p.rect(0, 18, 24, 24, 'sea')
    for x in (1, 7, 13, 19):
        p.rect(x, 21, x + 3, 22, 'sky'); p.rect(x + 3, 23, x + 6, 24, 'sky')
    p.poly([(3, 15), (21, 15), (18.5, 21), (5.5, 21)], 'dbrown')              # hull
    p.rect(3, 15, 21, 16, 'brown')
    p.rect(8, 11, 16, 15, 'tan')                                              # cabin
    p.poly([(7, 11), (12, 7.5), (17, 11)], 'brown')
    for x in (9, 11, 13):
        p.rect(x, 12, x + 1, 14, 'dbrown')


@pic('nativity', 'Star over the manger', 24, 24, 'night')
def _(p):
    for x, y in ((2, 2), (6, 6), (18, 2), (21, 7), (3, 10), (9, 1), (22, 12), (15, 7)):
        p.px(x, y, 'white')
    p.poly([(11, 9), (13, 9), (17, 16), (7, 16)], 'glow')                      # beam of light
    star(p, 12, 5, 4.6, 1.9, 'yellow')
    p.ell(12, 27, 17, 9, 'dgreen')                                            # hill
    p.rect(4, 13, 20, 21, 'dbrown')                                           # stable
    p.poly([(2, 14), (12, 9.5), (22, 14)], 'brown')
    p.rect(6, 15, 18, 21, 'gold')                                             # lit inside
    p.rect(4, 14, 6, 21, 'brown'); p.rect(18, 14, 20, 21, 'brown')
    p.poly([(8, 19), (16, 19), (15, 21), (9, 21)], 'brown')                    # manger
    p.rect(8, 18, 16, 19, 'yellow')
    p.ell(12, 17.6, 1.9, 1.1, 'white')                                        # baby
    p.ell(2.5, 21, 2, 1.4, 'white'); p.px(4, 20, 'black')                      # sheep
    p.ell(21.5, 21, 2, 1.4, 'white'); p.px(19, 20, 'black')


@pic('church', 'Church on a hill', 24, 24, 'sky')
def _(p):
    p.ell(20, 4, 2.6, 2.6, 'yellow')
    p.ell(5, 4, 3.6, 1.6, 'white'); p.ell(8, 5, 3, 1.3, 'white')
    p.ell(12, 31, 22, 14, 'green')                                            # hill
    p.rect(5, 13, 19, 22, 'white')                                            # church
    p.poly([(4, 13), (8, 10), (16, 10), (20, 13)], 'dred')
    p.rect(10, 6, 14, 13, 'white')                                            # tower
    p.poly([(9.5, 6), (12, 2.5), (14.5, 6)], 'red')
    p.rect(12, 0, 13, 3, 'dbrown'); p.rect(11, 1, 14, 2, 'dbrown')            # cross
    p.rect(12, 8, 13, 11, 'blue')
    p.rect(7, 15, 9, 18, 'blue'); p.rect(15, 15, 17, 18, 'blue')
    p.rect(11, 17, 13, 22, 'brown'); p.px(11, 17, 'white'); p.px(12, 17, 'white')
    p.poly([(11, 22), (13, 22), (18, 24), (6, 24)], 'sand')                    # path
    p.ell(2, 18, 2.4, 3.2, 'dgreen'); p.rect(2, 20, 3, 23, 'brown')
    p.ell(22, 19, 2.4, 3.2, 'dgreen'); p.rect(22, 21, 23, 24, 'brown')


@pic('lighthouse', 'Lighthouse', 24, 24, '#7a8fd1')
def _(p):
    p.rect(0, 5, 24, 9, 'pink'); p.rect(0, 9, 24, 14, 'dusk')
    p.ell(4, 14, 3.2, 3.2, 'yellow')
    p.rect(0, 14, 24, 24, 'sea')
    for y in (16, 19, 22):
        p.rect(0, y, 24, y + 1, 'blue')
    p.poly([(10, 4), (0, 1), (0, 7)], 'glow'); p.poly([(14, 4), (24, 1), (24, 7)], 'glow')
    p.poly([(5, 24), (8, 19), (11, 17), (15, 17), (18, 19), (21, 24)], 'dgrey')   # rocks
    hw = lambda y: 1.5 + (y - 7) * 0.1
    p.poly([(12 - hw(7), 7), (12 + hw(7), 7), (12 + hw(17), 17), (12 - hw(17), 17)], 'white')
    for a, b in ((9, 11), (13, 15)):
        p.poly([(12 - hw(a), a), (12 + hw(a), a), (12 + hw(b), b), (12 - hw(b), b)], 'red')
    p.rect(9, 6, 15, 7, 'dgrey')
    p.rect(10, 3, 14, 6, 'yellow')
    p.poly([(9.5, 3), (12, 0.5), (14.5, 3)], 'dgrey')
    p.rect(11, 14, 13, 17, 'dgrey')


@pic('hut', 'Bahay kubo', 24, 24, 'sky')
def _(p):
    p.ell(20, 3.5, 2.6, 2.6, 'yellow')
    p.rect(0, 19, 24, 24, 'green')
    for x0, y0, tx, ty, dirs in ((3.5, 22, 4, 9, 1), (21, 22, 20, 10, -1)):
        p.line(x0, 22, tx, ty, 'brown', 1.6)
        for ex, ey in ((-4, -2.5), (-3, 3), (4.5, -2.5), (4, 3), (0, -4)):
            p.line(tx, ty, tx + ex, ty + ey, 'dgreen', 1.6)
        p.px(int(tx) - 1, int(ty) + 1, 'dbrown'); p.px(int(tx) + 1, int(ty) + 1, 'dbrown')
    for x in (8, 10, 13, 15):
        p.rect(x, 17, x + 1, 21, 'brown')                                     # stilts
    p.rect(7, 16, 17, 17, 'dbrown')
    p.rect(8, 12, 16, 16, 'tan')
    p.poly([(5, 13), (12, 6), (19, 13)], 'gold')                              # thatched roof
    p.poly([(7, 13), (12, 8.5), (17, 13)], 'sand')
    p.rect(11, 13, 13, 16, 'dbrown'); p.rect(9, 13, 10, 15, 'dbrown'); p.rect(14, 13, 15, 15, 'dbrown')
    p.rect(12, 17, 13, 21, 'tan')
    for x, y in ((1, 21), (6, 22), (17, 22), (22, 21)):
        p.px(x, y, 'red')


@pic('bangka', 'Boat at sunset', 24, 24, 'dsky')
def _(p):
    p.rect(0, 5, 24, 8, 'pink'); p.rect(0, 8, 24, 11, 'orange'); p.rect(0, 11, 24, 13, 'dusk')
    p.ell(12, 13, 4.6, 4.6, 'yellow')
    p.rect(0, 13, 24, 24, 'dsea')
    p.rect(10, 14, 14, 15, 'gold'); p.rect(9, 16, 15, 17, 'gold'); p.rect(10, 19, 14, 20, 'gold'); p.rect(11, 22, 13, 23, 'gold')
    p.poly([(12.5, 8), (12.5, 16.5), (18.5, 16.5)], 'red')                     # sail
    p.line(12, 7, 12, 17, 'black', 1)
    p.poly([(5, 17), (19, 17), (17, 19.8), (7, 19.8)], 'black')                # boat
    p.line(8, 17.5, 3.5, 19.5, 'black', 1); p.line(16, 17.5, 20.5, 19.5, 'black', 1)
    p.rect(1, 19, 6, 20, 'black'); p.rect(18, 19, 23, 20, 'black')            # outrigger floats
    for x, y in ((3, 3), (5, 4), (7, 3), (18, 2), (20, 3)):
        p.px(x, y, 'black')


@pic('butterfly', 'Butterfly', 24, 24, 'sky')
def _(p):
    p.ell(11, 7.5, 8, 6.5, 'orange'); p.ell(10, 8, 5.4, 4.2, 'yellow'); p.ell(9, 8, 2.4, 2.2, 'orange')   # upper wing
    p.ell(10.5, 16.5, 5.5, 4.8, 'purple'); p.ell(10, 17, 3, 2.6, 'pink')                                   # lower wing
    p.px(4, 5, 'white'); p.px(5, 5, 'white'); p.px(3, 9, 'white'); p.px(4, 9, 'white')
    p.rect(0, 21, 12, 24, 'green')
    mirror(p)
    p.rect(11, 5, 13, 20, 'dbrown')
    p.ell(12, 5, 1.6, 1.6, 'dbrown')
    p.line(11, 4, 8, 0.5, 'black', 1); p.line(13, 4, 16, 0.5, 'black', 1)
    p.ell(4, 4, 2.2, 1.4, 'white'); p.ell(20, 3, 2.2, 1.4, 'white')


@pic('mangoes', 'Basket of mangoes', 24, 24, 'peach')
def _(p):
    p.rect(0, 22, 24, 24, 'tan')
    p.ell(12, 10, 8.4, 8.4, 'dbrown'); p.ell(12, 10, 6.8, 6.8, 'peach')      # handle
    for cx, cy, c in ((7.5, 13, 'yellow'), (16.5, 13, 'orange'), (12, 11, 'gold')):
        p.ell(cx, cy, 4.4, 3.4, c)
    p.px(5, 12, 'white'); p.px(14, 12, 'peach'); p.px(10, 10, 'white')
    for x, y in ((7, 9), (17, 9), (12, 7)):
        p.ell(x + 1, y, 2.2, 1.1, 'green'); p.rect(x, y + 1, x + 1, y + 3, 'dgreen')
    p.rect(2, 14, 22, 16, 'dbrown')                                           # rim
    p.poly([(3, 16), (21, 16), (18.5, 22), (5.5, 22)], 'brown')
    for y in (18, 20):
        p.rect(4, y, 20, y + 1, 'tan')
    for x in (6, 9, 12, 15, 18):
        p.rect(x, 16, x + 1, 22, 'dbrown')


@pic('jeepney', 'Jeepney', 24, 24, 'sky')
def _(p):
    p.ell(4, 4, 3.4, 1.5, 'white'); p.ell(17, 3, 3, 1.3, 'white')
    p.rect(0, 17, 24, 20, 'green')
    p.rect(0, 20, 24, 24, 'dgrey')
    for x in (2, 10, 18):
        p.rect(x, 22, x + 4, 23, 'lgrey')
    p.rect(3, 5, 19, 8, 'yellow')                                              # roof rack
    for x in (4, 7, 10, 13, 16):
        p.px(x, 6, 'red')
    p.rect(2, 8, 20, 18, 'red'); p.rect(20, 12, 23, 18, 'red')                 # body and hood
    for x in (4, 9, 14, 18):
        p.rect(x, 9, x + 4 if x < 18 else x + 2, 12, 'sky2')
    p.rect(2, 13, 23, 14, 'yellow'); p.rect(2, 15, 23, 16, 'blue')
    p.rect(21, 11, 23, 12, 'black'); p.px(23, 13, 'yellow')
    p.rect(22, 17, 24, 18, 'grey')
    for cx in (6, 18):
        p.ell(cx, 18.5, 2.8, 2.8, 'black'); p.ell(cx, 18.5, 1.1, 1.1, 'lgrey')


@pic('candle', 'Candle', 24, 24, 'night')
def _(p):
    p.ell(12, 7, 9.5, 8.5, 'dsky'); p.ell(12, 7, 6, 5.6, 'dblue')
    for x, y in ((2, 2), (21, 3), (3, 15), (21, 14), (1, 9), (22, 9)):
        p.px(x, y, 'white')
    p.ell(12, 6.6, 2.1, 3.6, 'orange'); p.ell(12, 7.6, 1.1, 2, 'yellow')
    p.rect(12, 10, 13, 12, 'black')
    p.rect(9, 12, 15, 21, 'cream'); p.rect(9, 12, 10, 21, 'white')
    p.rect(14, 12, 15, 15, 'tan'); p.rect(14, 15, 15, 16, 'cream')
    p.rect(6, 21, 18, 22, 'gold'); p.rect(4, 22, 20, 24, 'gold')
    p.rect(7, 22, 8, 24, 'dbrown')


# ------------------------------------------------------------------ harder (32 x 32)

def palm(p, bx, by, tx, ty, s=1.0):
    p.line(bx, by, tx, ty, 'brown', 2)
    for dx, dy in ((-8, 0), (-6, 4), (-3, -3), (8, 0), (6, 4), (3, -3), (0, -4)):
        p.line(tx, ty, tx + dx * s, ty + dy * s, 'green', 1.7)
    p.px(int(tx) - 1, int(ty) + 1, 'dbrown'); p.px(int(tx) + 1, int(ty) + 1, 'dbrown')


def cloud(p, x, y, w=1.0):
    p.ell(x, y, 4 * w, 1.6, 'white'); p.ell(x + 2 * w, y - 1, 3 * w, 1.6, 'white')


@pic('chocolate', 'Chocolate Hills', 32, 32, 'sky')
def _(p):
    p.ell(26, 5, 3.2, 3.2, 'yellow')
    cloud(p, 6, 5); cloud(p, 18, 10, 0.8)
    for cx, rx, ry in ((4, 7, 7), (15, 7, 6), (25, 8, 8), (33, 6, 5)):          # far domes
        p.ell(cx, 19, rx, ry, 'sand'); p.ell(cx + 1.4, 19.8, rx - 1.2, ry - 1.0, 'tan')
    for cx, rx, ry in ((-1, 7, 8), (9, 8, 9), (21, 8, 7), (31, 8, 9)):          # near domes
        p.ell(cx, 25, rx, ry, 'tan'); p.ell(cx + 1.6, 25.8, rx - 1.3, ry - 1.1, 'brown')
    p.rect(0, 25, 32, 32, 'lime')
    p.rect(0, 25, 32, 26, 'green')
    for x0, x1 in ((2, 9), (18, 29)):
        p.rect(x0, 29, x1, 30, 'green')
    p.poly([(14, 32), (18, 32), (17, 26), (15, 26)], 'sand')
    p.line(26, 31, 27, 20, 'dbrown', 2)
    for dx, dy in ((-7, 0), (-5, 4), (-2, -3), (7, 0), (5, 4), (2, -3), (0, -4)):
        p.line(27, 20, 27 + dx, 20 + dy, 'dgreen', 1.7)
    p.px(26, 21, 'black'); p.px(28, 21, 'black')


@pic('mayon', 'Mayon volcano', 32, 32, 'sky')
def _(p):
    p.ell(5, 5, 3, 3, 'yellow'); cloud(p, 26, 6)
    p.poly([(-2, 26), (12, 10), (15, 7), (17, 7), (20, 10), (34, 26)], 'grey')
    p.poly([(16, 7), (17, 7), (20, 10), (34, 26), (18, 26)], 'dgrey')
    p.poly([(15, 7), (17, 7), (16, 12)], 'lgrey')
    p.poly([(-2, 26), (6, 18), (10, 26)], 'green'); p.poly([(34, 26), (26, 18), (22, 26)], 'dgreen')
    p.ell(16, 4, 3, 2, 'lgrey'); p.ell(19, 2, 3, 1.6, 'white'); p.ell(14, 6, 2.2, 1.4, 'white')
    p.rect(0, 26, 32, 32, 'lime')
    for y, c in ((27, 'green'), (29, 'gold'), (31, 'green')):
        p.rect(0, y, 32, y + 1, c)
    p.ell(8, 27, 7, 1.6, 'dgreen'); p.ell(26, 28, 8, 1.6, 'dgreen')
    palm(p, 28, 31, 27, 21, 0.9)


@pic('terraces', 'Rice terraces', 32, 32, 'sky')
def _(p):
    cloud(p, 8, 4); cloud(p, 24, 7, 0.9)
    p.ell(16, 40, 36, 30, 'dgreen')
    for i, c in enumerate(['lime', 'sky2', 'green', 'lime', 'sky2', 'green', 'lime', 'sky2']):
        p.ell(16, 40 - i * 0.2, 35 - i * 4.4, 29 - i * 3.3, c)
    p.rect(11, 12, 16, 15, 'dbrown'); p.poly([(10, 12), (13.5, 9), (17, 12)], 'gold')   # hut
    p.rect(13, 13, 14, 15, 'black')
    p.rect(0, 29, 32, 32, 'dgreen')
    p.rect(2, 28, 8, 29, 'green')


@pic('galilee', 'Boat on the lake', 32, 32, 'sky')
def _(p):
    p.poly([(4, 0), (9, 0), (15, 17), (11, 17)], 'glow'); p.poly([(14, 0), (20, 0), (21, 17), (17, 17)], 'glow')
    p.ell(26, 6, 3.4, 3.4, 'yellow')
    cloud(p, 6, 3); cloud(p, 18, 3, 1.1)
    p.hills(16, [(3, 9, 5), (29, 10, 6)], 'dusk')
    p.rect(0, 16, 32, 32, 'sea')
    for y, c in ((19, 'blue'), (22, 'dsea'), (25, 'blue'), (28, 'dsea'), (31, 'blue')):
        p.rect(0, y, 32, y + 1, c)
    p.rect(18, 20, 26, 21, 'white'); p.rect(6, 27, 14, 28, 'white')           # sparkle
    p.poly([(8, 20), (24, 20), (21, 25), (11, 25)], 'brown'); p.rect(8, 19, 24, 20, 'dbrown')
    p.line(16, 5, 16, 19, 'dbrown', 1.5)
    p.poly([(17, 5), (17, 18), (25, 18)], 'white'); p.poly([(15, 7), (15, 18), (9, 18)], 'cream')
    p.rect(15, 3, 18, 4, 'red')


@pic('sunflowers', 'Sunflowers', 32, 32, 'sky')
def _(p):
    p.ell(5, 4, 4, 1.7, 'white'); p.ell(26, 6, 4, 1.7, 'white')
    p.rect(0, 28, 32, 32, 'tan')
    for x, y in ((16, 9), (8, 14), (24, 14)):
        p.line(16, 24, x, y, 'green', 1.4)
    p.ell(11, 20, 3.4, 1.4, 'green'); p.ell(21, 20, 3.4, 1.4, 'green')
    for cx, cy, r in ((16, 9, 5.2), (8, 14, 4.2), (24, 14, 4.2)):
        p.ell(cx, cy, r, r, 'orange'); p.ell(cx, cy, r - 1.1, r - 1.1, 'yellow')
        p.ell(cx, cy, r * 0.5, r * 0.5, 'dbrown'); p.px(int(cx), int(cy), 'brown')
    p.poly([(10, 23), (22, 23), (20, 29), (12, 29)], 'blue')
    p.rect(9, 22, 23, 23, 'dblue'); p.rect(12, 24, 13, 28, 'sky2')
    p.rect(11, 29, 21, 30, 'dblue')


@pic('beach', 'Tropical beach', 32, 32, 'sky')
def _(p):
    p.ell(8, 8, 4.6, 4.6, 'yellow')
    cloud(p, 24, 5); cloud(p, 20, 10, 0.7)
    p.rect(0, 14, 32, 22, 'sea')
    for y, c in ((16, 'blue'), (18, 'dsea'), (20, 'blue')):
        p.rect(0, y, 32, y + 1, c)
    p.poly([(21, 14), (27, 14), (26, 12.5), (22, 12.5)], 'red')               # far boat
    p.rect(0, 22, 32, 23, 'white')
    p.poly([(0, 23), (32, 23), (32, 32), (0, 32)], 'sand')
    for x in (3, 10, 17, 24):
        p.rect(x, 22, x + 3, 23, 'sea')
    palm(p, 24, 31, 22, 12, 1.1)
    p.ell(7, 28, 2.6, 1.5, 'red'); p.rect(6, 27, 8, 28, 'pink')               # shell
    p.rect(13, 27, 16, 28, 'tan'); p.rect(14, 29, 18, 30, 'tan')
    p.ell(26, 29, 3, 1, 'dbrown')


@pic('tomb', 'The empty tomb', 32, 32, 'dsky')
def _(p):
    p.rect(0, 8, 32, 13, 'pink'); p.rect(0, 13, 32, 18, 'orange'); p.rect(0, 18, 32, 22, 'yellow')
    p.ell(22, 20, 6, 6, 'glow')
    for x in (4, 10, 16, 28):
        p.px(x, 3 + x % 5, 'white')
    p.ell(12, 36, 24, 20, 'grey')                                             # rock hill
    p.rect(0, 25, 32, 32, 'dgreen')
    p.poly([(0, 22), (4, 18), (8, 24)], 'dgrey')
    p.ell(11, 24, 4.6, 5.6, 'black')                                          # opening
    p.rect(7, 24, 16, 28, 'black')
    p.ell(21, 25, 4, 4, 'lgrey'); p.ell(22, 26, 3, 3, 'grey')                  # stone rolled aside
    p.rect(0, 28, 32, 32, 'green')
    for x, y in ((3, 30), (28, 30), (15, 30), (9, 29)):
        p.px(x, y, 'white'); p.px(x, y - 1, 'yellow')
    p.rect(28, 17, 29, 23, 'dbrown'); p.rect(27, 18, 30, 19, 'dbrown')       # a cross on the hill


@pic('stonechurch', 'Old stone church', 32, 32, 'sky')
def _(p):
    p.ell(27, 5, 3, 3, 'yellow'); cloud(p, 6, 5)
    p.rect(0, 26, 32, 32, 'green')
    p.rect(3, 15, 21, 27, 'sand')
    p.poly([(3, 15), (12, 8), (21, 15)], 'sand')
    p.line(3, 15, 12, 8, 'tan', 1); p.line(12, 8, 21, 15, 'tan', 1)
    p.rect(11, 3, 13, 8, 'dbrown'); p.rect(9, 4, 15, 5, 'dbrown')               # cross
    p.ell(12, 12, 1.9, 1.9, 'dbrown'); p.ell(12, 12, 0.9, 0.9, 'sky2')
    p.rect(21, 11, 29, 27, 'tan')                                              # bell tower
    p.poly([(20, 11), (25, 6), (30, 11)], 'dred')
    p.rect(24, 2, 26, 6, 'dbrown'); p.rect(23, 3, 27, 4, 'dbrown')
    p.ell(25, 16, 2, 2.6, 'black'); p.rect(23, 16, 27, 19, 'black'); p.ell(25, 17.5, 1, 1.2, 'gold')
    p.ell(25, 24, 1, 1.4, 'black'); p.rect(24, 24, 26, 27, 'black')
    p.ell(12, 22, 2.6, 3.4, 'dbrown'); p.rect(9, 22, 15, 27, 'dbrown')    # door
    for x in (5.5, 18.5):
        p.ell(x, 19, 1.3, 1.8, 'dbrown'); p.rect(int(x - 1), 19, int(x + 2), 22, 'dbrown')
    p.poly([(10, 32), (14, 32), (14, 27), (10, 27)], 'lgrey')
    palm(p, 1, 31, 2, 20, 0.8)


# ------------------------------------------------------------------ checking and writing (keep this at the end)

DIGITS = '0123456789abcdefghijklmnopqrstuvwxyz'


def regions(idx, w, h):
    """connected patches of one colour: returns a label grid and the number of patches"""
    lab = [[-1] * w for _ in range(h)]
    n = 0
    for y in range(h):
        for x in range(w):
            if lab[y][x] >= 0:
                continue
            stack = [(x, y)]
            lab[y][x] = n
            while stack:
                cx, cy = stack.pop()
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and lab[ny][nx] < 0 and idx[ny][nx] == idx[y][x]:
                        lab[ny][nx] = n
                        stack.append((nx, ny))
            n += 1
    return lab, n


def build():
    out, report = [], []
    seen = set()
    for pid, name, w, h, bg, fn in PICS:
        assert pid not in seen, pid
        seen.add(pid)
        p = Pic(w, h, bg)
        fn(p)
        order = []                                      # colour numbers in the order they first appear, top to bottom
        for y in range(h):
            for x in range(w):
                if p.g[y][x] not in order:
                    order.append(p.g[y][x])
        assert len(order) <= 14, '%s has %d colours' % (pid, len(order))
        idx = [[order.index(p.g[y][x]) for x in range(w)] for y in range(h)]
        lab, n = regions(idx, w, h)
        sizes = [0] * n
        for row in lab:
            for v in row:
                sizes[v] += 1
        single = sum(1 for s in sizes if s == 1)
        report.append((pid, name, w, h, len(order), n, single))
        out.append({'id': pid, 'name': name, 'w': w, 'h': h, 'c': order,
                    'r': [''.join(DIGITS[v] for v in row) for row in idx]})
    return out, report


def write(out):
    lines = ['/* Made by tools/build_paint.py. Do not edit by hand. Each row is one line of the picture; a letter or digit is a colour number. */',
             'window.PAINT = [']
    for i, o in enumerate(out):
        lines.append(' ' + __import__('json').dumps(o, separators=(',', ':')) + (',' if i < len(out) - 1 else ''))
    lines.append('];')
    OUT.write_text('\n'.join(lines) + '\n', 'utf-8')


def sheet(out, path, scale=10, cols=6):
    from PIL import Image, ImageDraw
    cell_w = max(o['w'] for o in out) * scale + 16
    cell_h = max(o['h'] for o in out) * scale + 34
    rows = (len(out) + cols - 1) // cols
    im = Image.new('RGB', (cols * cell_w, rows * cell_h), '#444444')
    dr = ImageDraw.Draw(im)
    for i, o in enumerate(out):
        ox, oy = (i % cols) * cell_w + 8, (i // cols) * cell_h + 22
        for y, row in enumerate(o['r']):
            for x, ch in enumerate(row):
                dr.rectangle([ox + x * scale, oy + y * scale, ox + (x + 1) * scale - 1, oy + (y + 1) * scale - 1], fill=o['c'][DIGITS.index(ch)])
        dr.text((ox, oy - 16), '%s  %dx%d' % (o['name'], o['w'], o['h']), fill='white')
    im.save(path)


if __name__ == '__main__':
    out, report = build()
    print('%-12s %-20s %7s %7s %8s %7s' % ('id', 'name', 'size', 'colours', 'areas', 'single'))
    for pid, name, w, h, nc, n, single in report:
        flag = '  <- many areas' if n > 110 else ''
        print('%-12s %-20s %3dx%-3d %7d %8d %7d%s' % (pid, name, w, h, nc, n, single, flag))
    write(out)
    print('wrote %s (%d pictures, %d bytes)' % (OUT.relative_to(ROOT), len(out), OUT.stat().st_size))
    if '--sheet' in sys.argv:
        path = sys.argv[sys.argv.index('--sheet') + 1]
        sheet(out, path)
        print('contact sheet:', path)
